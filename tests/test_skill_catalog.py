"""Expanded content, rank breakpoints, shared costs, bounded effects and saves."""
from dataclasses import FrozenInstanceError
from random import Random
from pathlib import Path
import pytest
from scriptfall.application import Application
from scriptfall.game.classes import CLASSES
from scriptfall.game.skills import SKILLS, CLASS_ACTIVES, EXPANSION_ACTIVES, F19_SKILLS, skill_resource_cost
from scriptfall.game.commands import CastSkill, LearnSkill, EquipSkill, UpgradeSkill, RespecSkills, SalvageItem, ApplyLegendaryPower, EquipItem
from scriptfall.game.combat.actions import cast_skill
from scriptfall.game.combat.effects import advance_effects
from scriptfall.game.combat.targeting import CastRejected
from scriptfall.game.models import Entity
from scriptfall.game.stats import CharacterStats, Stats, StatModifier
from scriptfall.game.progression import Progression
from scriptfall.game.simulation import Simulation
from scriptfall.game.items.powers import LEGENDARY_POWERS
from scriptfall.game.items.generation import generate_item
from scriptfall.game.items.models import Rarity
from scriptfall.persistence.mappers import logical_snapshot
from scriptfall.scripting.api import PlayerAPI, WorldAPI
from scriptfall.ui.input import skill_slot
from tools.build_fixtures import BUILDS
from tools.strategy_measurements import measure

NEW_ACTIVE = tuple(s for skills in CLASS_ACTIVES.values() for s in skills if s not in {pair[0] for pair in F19_SKILLS.values()})
NEW_PASSIVE = ('retaliatory_guard','battle_reserves','sweeping_discipline','cry_discipline',
    'lone_marksman','efficient_volley','skirmisher','binding_focus','elemental_exposure',
    'storm_discipline','mana_recovery','blink_guard','control_exploit','finisher_discipline',
    'patient_guard','burst_discipline')


def arena(class_id):
    game = Simulation(class_id, seed=7, start='town', progression=Progression(20, 0))
    game.enemies = [Entity(1, 'Visible target', game.player.x+16, game.player.y,
        CharacterStats(Stats(max_health=10000, movement_speed=0, attack_power=10)))]
    return game


def equip(game, ids, rank=1):
    for slot, id in enumerate(ids):
        if id not in game.skills.ranks:
            game.skills.execute(LearnSkill(id), in_town=True)
        for _ in range(rank-game.skills.ranks[id]):
            game.skills.execute(UpgradeSkill(id), in_town=True)
        game.skills.execute(EquipSkill(id,slot), in_town=True)
    game.sync_effect_stats()


def command_for(game, id):
    d=game.skills.definition(id)
    if d.targeting in ('single','direction'):
        return CastSkill(id, target_id=1)
    if d.targeting=='position':
        if d.inner_radius_ratio:
            return CastSkill(id, position=(game.player.x, game.player.y))
        return CastSkill(id, position=game.enemies[0].view().position)
    return CastSkill(id)


def cast(game,id):
    return cast_skill(command_for(game,id), game.player,game._visible_enemies(),game.skills,
        game.rng,game._prepare_skill_movement,game.powers,prepare_placement=game._validate_skill_placement,
        prepare_summon=lambda skill: game.minions.prepare(game,skill),
        summon_centers=game.minions.pulse_centers(game))


@pytest.mark.parametrize('class_id', CLASSES)
def test_expanded_rosters_preserve_starters_points_and_four_slots(class_id):
    game=arena(class_id)
    definition=CLASSES[class_id]
    smaller_roster = class_id in ('summoner', 'knight', 'barbarian', 'assassin')
    assert len(definition.active_skills) == (6 if smaller_roster else 10)
    assert EXPANSION_ACTIVES[class_id] in definition.active_skills
    assert len(definition.passives) in ((4,) if class_id in ('summoner', 'knight', 'barbarian', 'assassin') else (9,11))
    assert set(game.skills.ranks)==set(definition.skills)
    assert game.skills.slots==list(definition.skills[:4])+[None]*max(0,4-len(definition.skills))
    assert game.skills.skill_points==40
    assert set(game.skills.catalog)==set(definition.active_skills+definition.passives)
    for id in CLASS_ACTIVES[class_id]:
        assert game.skills._view(id).rank==0
    game.skills.validate_build()


@pytest.mark.parametrize('class_id',CLASSES)
@pytest.mark.parametrize('active_count',range(5))
def test_every_active_passive_mix_retains_four_slots_and_rejects_fifth(class_id,active_count):
    game=arena(class_id)
    active_count=max(active_count, 4-len(CLASSES[class_id].passives))
    ids=CLASSES[class_id].active_skills[-4:][:active_count]+CLASSES[class_id].passives[:4-active_count]
    equip(game,ids)
    assert len(game.skills.slots)==4
    assert sum(s.category=='active' for s in game.skills.views())==active_count
    before=(list(game.skills.slots),dict(game.skills.ranks),game.skills.skill_points)
    with pytest.raises(ValueError,match='0 through 3'):
        game.skills.execute(EquipSkill(CLASSES[class_id].skills[0],4),in_town=True)
    assert before==(game.skills.slots,game.skills.ranks,game.skills.skill_points)
    from scriptfall.game.commands import Attack
    game.commands.submit(Attack(1));game.tick()
    assert game.enemies[0].hp < game.enemies[0].max_hp


@pytest.mark.parametrize('id', NEW_ACTIVE)
@pytest.mark.parametrize('rank',range(1,6))
def test_new_active_all_ranks_authoritative_cast_and_rejection_atomicity(id,rank):
    cls=next(c for c in CLASSES if id in CLASS_ACTIVES[c])
    game=arena(cls)
    equip(game,(id,),rank)
    game.skills.mechanics.combo_points=game.skills.mechanics.max_combo_points
    game.skills.mechanics.flow=game.skills.mechanics.max_flow
    game.skills.mechanics.flow_remaining=2.5
    definition=game.skills.definition(id)
    if definition.inner_radius_ratio:
        # The hitbox is an annulus, so place the target between its two edges.
        distance = definition.area_of_effect * (1 + definition.inner_radius_ratio) / 2
        game.enemies[0].x = game.player.x + distance
    if id == 'lantern_concord':
        cast(game, 'summon_guard')
    events=cast(game,id)
    if definition.trap_lifetime:
        assert not events and len(game.skills.mechanics.traps) == 1
        game.skills.mechanics.advance(.5, game)
        assert [event.target_id for event in game.damage_events] == [game.enemies[0].id]
        assert any(effect.id == 'poison' for effect in game.enemies[0].effects)
    else:
        assert len(events)==definition.hits if definition.damage_multiplier else not events
    assert 0 <= game.player.stats.resource <= game.player.stats.derived.max_resource
    assert game.skills.cooldowns[id]>0
    if definition.burn_duration:
        assert any(e.id=='burn' for e in game.enemies[0].effects)
    if definition.slow_duration:
        assert any(e.id=='frost_slow' for e in game.enemies[0].effects)
    before=(game.player.stats.resource,dict(game.skills.cooldowns),game.skills.mechanics.combo_points,
        game.skills.mechanics.flow,len(game.player.effects),len(game.enemies[0].effects),game.rng.getstate())
    with pytest.raises(CastRejected,match='cooldown'):
        cast(game,id)
    assert before==(game.player.stats.resource,dict(game.skills.cooldowns),game.skills.mechanics.combo_points,
        game.skills.mechanics.flow,len(game.player.effects),len(game.enemies[0].effects),game.rng.getstate())
    game.skills.validate_build()


@pytest.mark.parametrize('id', NEW_PASSIVE)
def test_new_passive_spending_equipping_and_respec(id):
    cls=next(c for c in CLASSES if id in CLASSES[c].passives)
    game=arena(cls)
    equip(game,(id,),5)
    assert game.skills.skill_points==35
    assert SKILLS[id].passive_hook
    game.skills.execute(RespecSkills(),in_town=True)
    assert id not in game.skills.ranks and game.skills.skill_points==40
    assert len(game.skills.slots)==4


@pytest.mark.parametrize('id,attribute,values',[
    ('heavy_strike','area_of_effect',(0,12,20)),
    ('piercing_shot','hits',(2,3,4)),
    ('lightning_orb','hits',(2,3,3)),
    ('lightning_orb','chain_jumps',(1,1,2)),
    ('crippling_cut','combo_gain',(1,2,2)),
    ('binding_arrow','area_of_effect',(14,21,28)),
    ('arcane_pulse','area_of_effect',(38,47.5,57)),
    ('venom_burst','area_of_effect',(35,42,52.5)),
])
def test_rank_three_five_mechanical_breakpoints(id,attribute,values):
    assert tuple(getattr(SKILLS[id].at_rank(rank),attribute) for rank in (1,3,5))==values
    assert SKILLS[id].at_rank(1)==SKILLS[id]


def test_burn_refresh_tick_phase_final_boundary_and_no_rng():
    game=arena('mage');equip(game,('flame_wave',))
    cast(game,'flame_wave')
    target=game.enemies[0]
    advance_effects(target,.4)
    phase=target.effects[0].tick_remaining
    game.skills.cooldowns.clear();cast(game,'flame_wave')
    assert len(target.effects)==1 and target.effects[0].tick_remaining==phase
    before=game.rng.getstate()
    ticks=advance_effects(target,4)
    assert len(ticks)==4 and all(t.damage_type=='fire' and not t.can_crit for t in ticks)
    assert not target.effects and game.rng.getstate()==before


def test_ice_lance_requires_prior_slow_for_payoff():
    game=arena('mage');equip(game,('ice_lance','frost_nova','elemental_exposure'))
    game.player.stats.recalculate((StatModifier('critical_chance',flat=-1),))
    plain=cast(game,'ice_lance')[0].amount
    cast(game,'frost_nova');game.skills.cooldowns.clear()
    enhanced=cast(game,'ice_lance')[0].amount
    assert enhanced==pytest.approx(plain*1.6*1.06)


def test_cost_readiness_and_authoritative_passive_resolution_match():
    game=arena('mage');equip(game,('lightning_orb','storm_discipline'),5)
    expected=skill_resource_cost(game.skills.definition('lightning_orb'),(game.skills.definition('storm_discipline'),))
    api=PlayerAPI(game.snapshot,game.commands.submit)
    game.player.stats.resource=expected-.01
    assert not api.skill_ready('lightning_orb')
    with pytest.raises(CastRejected,match='resource'):
        cast(game,'lightning_orb')
    game.player.stats.resource=expected
    assert api.skill_ready('lightning_orb')
    cast(game,'lightning_orb')
    assert game.player.stats.resource==pytest.approx(0)


def test_generators_once_per_cast_capped_and_empty_cast_gives_nothing():
    game=arena('warrior');equip(game,('cleave','battle_reserves'),5)
    game.enemies.append(Entity(2,'Second',game.player.x+17,game.player.y,CharacterStats(Stats(max_health=10000))))
    game.player.stats.resource=0
    cast(game,'cleave')
    assert game.player.stats.resource==pytest.approx(11) # ranked 6 + passive 5, not per victim
    game.skills.cooldowns.clear();game.enemies.clear()
    cast_skill(CastSkill('cleave',direction=(1,0)),game.player,[],game.skills,game.rng)
    assert game.player.stats.resource==pytest.approx(11)


def test_retaliation_is_once_per_hit_and_fog_safe():
    game=arena('warrior');equip(game,('bulwark','retaliatory_guard'))
    cast(game,'bulwark');game.sync_effect_stats();game.training.start()
    target=game.enemies[0];before=target.hp
    game.enemy_damage(target,'physical')
    assert target.hp < before and game.training.view.retaliations==1
    target.x+=1000;before=target.hp
    game.enemy_damage(target,'physical')
    assert target.hp==before and game.training.view.retaliations==1
    assert not any(e.type=='retaliation_triggered' and e.target_id==target.id and e.id>game.events.views()[-2].id for e in game.events.views())


@pytest.mark.parametrize('class_id',CLASSES)
def test_current_build_exact_reload_and_new_skills_unlearned(tmp_path,class_id):
    app=Application.open(tmp_path/'old.db',class_id=class_id,log=lambda _:None)
    game=app.simulation
    game.commands.submit(UpgradeSkill(CLASSES[class_id].skills[0]));app.tick()
    before=logical_snapshot(app.capture());app.close()
    app=Application.open(tmp_path/'old.db',log=lambda _:None)
    assert logical_snapshot(app.capture())==before
    assert not set(CLASS_ACTIVES[class_id]) & set(app.simulation.skills.ranks)
    app.close()


@pytest.mark.parametrize('id',NEW_ACTIVE)
def test_manual_python_command_and_complete_outcome_parity(id):
    cls=next(c for c in CLASSES if id in CLASS_ACTIVES[c])
    games=[arena(cls),arena(cls)]
    for game in games:
        equip(game,(id,),3)
        game.skills.mechanics.combo_points=game.skills.mechanics.max_combo_points
    api=PlayerAPI(games[0].snapshot,games[0].commands.submit)
    d=games[0].skills.definition(id)
    aim=games[0].enemies[0].view().position if d.targeting in ('position','direction') else None
    if d.targeting=='single':api.cast(id,1)
    elif d.targeting=='position':api.cast(id,position=aim)
    elif d.targeting=='direction':api.cast(id,direction=(16,0))
    else:api.cast(id)
    games[1].commands.submit(skill_slot(games[1].snapshot(),0,aim))
    assert games[0].commands.pending()==games[1].commands.pending()
    for game in games:game.tick()
    assert games[0].snapshot()==games[1].snapshot()


def test_visible_attack_timing_facts_are_frozen_and_hidden_enemies_absent():
    game=arena('martial_artist');world=WorldAPI(game.snapshot,game.commands.submit)
    game.enemies[0].reach=25;game.enemies[0].cooldown=.7
    view=world.enemies()[0]
    assert (view.reach,view.attack_cooldown)==(25,.7)
    with pytest.raises(FrozenInstanceError):view.attack_cooldown=0
    game.enemies[0].x+=1000
    assert not world.enemies()


@pytest.mark.parametrize('id',('rallied_impact','moving_sights','lasting_embers','shadow_opportunity','centered_force','binding_cover','pulse_reserves'))
def test_new_legendary_drop_extract_apply_equip_and_persist(tmp_path,id):
    power=LEGENDARY_POWERS[id]
    app=Application.open(tmp_path/'powers.db',class_id=power.class_id,log=lambda _:None)
    game=app.simulation
    source=generate_item('copper_ring',Rarity.LEGENDARY,20,Random(5),class_id=power.class_id,power_weights=((id,1),))
    game.items.inventory.add(source)
    app.simulation.player.x, app.simulation.player.y = (120, 104)
    game.commands.submit(SalvageItem(source.id));app.tick()
    assert id in game.crafting.unlocked
    other=next(p.id for p in LEGENDARY_POWERS.values() if p.class_id==power.class_id and p.id!=id)
    target=generate_item('copper_ring',Rarity.LEGENDARY,20,Random(6),class_id=power.class_id,power_weights=((other,1),))
    game.items.inventory.add(target)
    game.commands.submit(ApplyLegendaryPower(target.id,id));app.tick()
    assert game.items.inventory.get(target.id).legendary_power_id==id
    game.commands.submit(EquipItem(target.id,'ring_1'));app.tick()
    before=logical_snapshot(app.capture());app.close()
    app=Application.open(tmp_path/'powers.db',log=lambda _:None)
    assert logical_snapshot(app.capture())==before and id in {p.id for p in app.simulation.powers.active}
    app.close()


def test_buff_refund_and_counter_resource_are_conditional_and_capped():
    game=arena('warrior');equip(game,('war_cry','cry_discipline'),3)
    before=game.player.stats.resource
    cast(game,'war_cry')
    assert game.player.stats.resource==pytest.approx(before-SKILLS['war_cry'].at_rank(3).resource_cost+3)
    game=arena('martial_artist');equip(game,('counter','patient_guard'),3)
    game.player.stats.resource=20
    cast(game,'counter')
    before=game.player.stats.resource
    game.enemy_damage(game.enemies[0],'physical')
    assert game.player.stats.resource==pytest.approx(before+9)


def test_new_damage_affixes_apply_once_to_direct_and_periodic_damage():
    from scriptfall.game.combat.damage import DamageRequest,calculate_damage
    attacker=Stats(attack_power=100,poison_damage=.2,lightning_damage=.3)
    defender=Stats()
    assert calculate_damage(DamageRequest(0,1,'poison',0,1),attacker,defender,Random(1)).amount==120
    assert calculate_damage(DamageRequest(0,1,'lightning',0,1),attacker,defender,Random(1)).amount==130
    assert calculate_damage(DamageRequest(0,1,'poison',10,0,can_crit=False),attacker,defender,Random(1)).amount==12


def test_shipped_api_reference_contains_current_rank_and_attack_timing_facts():
    from scriptfall.scripting.reference import markdown
    assert Path('API_REFERENCE.md').read_text()==markdown()
    assert Path('src/scriptfall/resources/API_REFERENCE.md').read_text()==markdown()


@pytest.mark.parametrize('name',BUILDS)
def test_fifteen_build_measurements_replay_with_explicit_equipment_and_ranks(name):
    result=measure(name)
    assert result==measure(name)
    assert result['duration']==10 and result['damage']>0 and result['hits']>0
    assert len(result['slots'])==4 and len(result['equipment_items'])==9
    assert len({s for s in result['slots']})==4
    if name=='mage_fire':assert result['burn_applications']>0 and result['burn_seconds']>0
    if name=='warrior_defensive':assert result['retaliations']>0
    if name=='martial_counter':assert result['counters_triggered']>0
    if name.startswith('rogue'):assert result['combo_generated']>0
    if name.startswith('martial'):assert result['flow_gained']>0
