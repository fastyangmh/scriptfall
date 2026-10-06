"""F19 additive content, primary outcome contracts and transactional integration."""
from dataclasses import replace
from random import Random
import pytest
from scriptfall.game.classes import CLASSES
from scriptfall.game.skills import SKILLS, F19_SKILLS, rank_requirement, rank_point_cost
from scriptfall.game.combat.actions import cast_skill, prepare_skill
from scriptfall.game.combat.effects import StatusEffect, advance_effects
from scriptfall.game.combat.targeting import CastRejected
from scriptfall.game.commands import (CastSkill, LearnSkill, EquipSkill, UnequipSkill,
    UpgradeSkill, SaveBuildPreset, RenameBuildPreset, OverwriteBuildPreset,
    ApplyBuildPreset, DeleteBuildPreset, RespecSkills, Evade)
from scriptfall.game.models import Entity
from scriptfall.game.stats import CharacterStats, Stats, StatModifier
from scriptfall.game.progression import Progression
from scriptfall.game.simulation import Simulation
from scriptfall.scripting.api import PlayerAPI
from scriptfall.ui.builds import BuildPanel


def arena(cls, rank=1, passive=True):
    g = Simulation(cls, 19, start='town', progression=Progression(40))
    active, new_passive = F19_SKILLS[cls]
    ids = [active, new_passive] if passive else [active]
    for slot, id in enumerate(ids):
        g.skills.execute(LearnSkill(id), in_town=True)
        for _ in range(rank-1): g.skills.execute(UpgradeSkill(id), in_town=True)
        g.skills.execute(EquipSkill(id, slot), in_town=True)
    g.enemies = [Entity(1, 'Visible', g.player.x+16, g.player.y,
        CharacterStats(Stats(max_health=100000, armor=0, movement_speed=0, critical_chance=0)))]
    g.world.visible = lambda *a: True
    g.sync_effect_stats()
    g.skills.mechanics.measure = None
    return g


def equip(g, id, slot):
    if id not in g.skills.ranks: g.skills.execute(LearnSkill(id), in_town=True)
    g.skills.execute(EquipSkill(id, slot), in_town=True)


def cast(g, id, **selectors):
    d = g.skills.definition(id)
    if not selectors and d.targeting in ('single', 'direction'): selectors = dict(target_id=1)
    return cast_skill(CastSkill(id, **selectors), g.player, g._visible_enemies(), g.skills, g.rng,
        g._prepare_skill_movement, g.powers, prepare_placement=g._validate_skill_placement,
        sets=g.sets, prepare_summon=lambda s:g.minions.prepare(g,s))


def ready(g):
    g.skills.mechanics.combo_points = g.skills.mechanics.max_combo_points
    g.skills.mechanics.flow = g.skills.mechanics.max_flow
    g.skills.mechanics.flow_remaining = 2.5
    if g.class_definition.id == 'assassin':
        equip(g, 'patient_mark', 2); cast(g, 'patient_mark')
    if g.class_definition.id == 'summoner':
        equip(g, 'summon_guard', 2); cast(g, 'summon_guard')
    g.player.stats.resource = g.player.stats.derived.max_resource


def state(g):
    return (g.player.hp, g.player.stats.resource, dict(g.skills.cooldowns),
        g.skills.action_sequence, g.rng.getstate(), repr(g.skills.mechanics.mark),
        repr(g.player.effects), repr(g.enemies[0].effects), (g.player.x,g.player.y))


@pytest.mark.parametrize('cls', CLASSES)
@pytest.mark.parametrize('rank', range(1,11))
def test_definitions_ranked_cast_atomic_rejections_and_preview(cls, rank):
    a,p = F19_SKILLS[cls]
    assert a in CLASSES[cls].active_skills and p in CLASSES[cls].passives
    assert SKILLS[a].id == a and SKILLS[p].id == p
    assert SKILLS[a].category == 'active' and SKILLS[p].category == 'passive'
    assert len({s for pair in F19_SKILLS.values() for s in pair}) == 18
    assert rank_requirement(SKILLS[a], rank) >= 8
    assert rank_point_cost(rank) in (1,2,3,4)
    g = arena(cls, rank); ready(g)
    g.skills.validate_build()
    preview = prepare_skill(g.skills.definition(a), g.player,g.skills,g.powers,g.sets)
    before = g.player.stats.resource
    events = cast(g,a)
    assert before-g.player.stats.resource == pytest.approx(preview.resource_cost)
    assert g.skills.cooldowns[a] > 0
    if preview.damage_multiplier: assert len(events) == preview.hits
    previous = state(g)
    with pytest.raises(CastRejected, match='cooldown'): cast(g,a)
    assert previous == state(g)
    g.skills.cooldowns[a] = 0
    previous = state(g)
    with pytest.raises(CastRejected): cast(g,a,target_id=999)
    assert previous == state(g)
    g.skills.mechanics.combo_points = g.skills.mechanics.max_combo_points
    g.skills.mechanics.flow = g.skills.mechanics.max_flow
    g.player.stats.resource = 0
    previous = state(g)
    with pytest.raises(CastRejected, match='resource'): cast(g,a)
    assert previous == state(g)
    g.player.stats.resource = g.player.stats.derived.max_resource
    g.skills.execute(UnequipSkill(0),in_town=True)
    with pytest.raises(CastRejected, match='equipped'): cast(g,a)
    with pytest.raises(CastRejected, match='passive'): cast(g,p)
    assert BuildPanel.facts(SKILLS[a].at_rank(rank))
    assert BuildPanel.facts(SKILLS[p].at_rank(rank))


CONDITIONS = {
    'warrior': ('bulwark','heavy_strike'), 'ranger': ('reposition','aimed_shot'),
    'martial_artist': ('counter_ready','flurry'), 'knight': ('sanctuary','judgment'),
    'summoner': ('pair','spirit_ward'), 'assassin': ('passive:mobile_preparation','patient_mark'),
}

@pytest.mark.parametrize('cls', CONDITIONS)
@pytest.mark.parametrize('rank', (1,5,10))
def test_conditional_passives_share_previews_cap_remove_and_do_not_stack(cls, rank):
    g = arena(cls,rank)
    marker, existing = CONDITIONS[cls]
    equip(g, existing, 2)
    if cls == 'summoner':
        equip(g,'summon_guard',0);equip(g,'summon_spirit',3)
    elif cls == 'knight':
        equip(g,'sanctuary',3)
        g.player.effects.append(StatusEffect(marker,2,g.player.id,2,1,position=(g.player.x,g.player.y),radius=32))
    else: g.player.effects.append(StatusEffect(marker,2,g.player.id,2,1))
    base = g.skills.definition(existing).resource_cost
    expected = base*(1-SKILLS[F19_SKILLS[cls][1]].at_rank(rank).passive_value)
    assert prepare_skill(g.skills.definition(existing),g.player,g.skills).resource_cost == pytest.approx(expected)
    if cls == 'knight':
        inside=g.skills._view(existing,g.player)
        g.player.x += 33
        assert g.skills._view(existing,g.player).effective_resource_cost == base
        g.player.x -= 33
        assert inside.effective_resource_cost == pytest.approx(expected)
    for _ in range(3): g.sync_effect_stats()
    assert prepare_skill(g.skills.definition(existing),g.player,g.skills).resource_cost == pytest.approx(expected)
    g.skills.execute(UnequipSkill(1),in_town=True)
    assert prepare_skill(g.skills.definition(existing),g.player,g.skills).resource_cost == base


def test_ranger_spacing_and_mage_burn_bonus_have_exact_boundaries():
    g=arena('ranger',passive=False); target=g.enemies[0]
    target.x=g.player.x+74.999
    low=cast(g,'spacing_shot')[0].amount
    g.skills.cooldowns.clear();target.x=g.player.x+75;g.rng=Random(19)
    high=cast(g,'spacing_shot')[0].amount
    assert high==pytest.approx(low*1.5)
    g=arena('mage',passive=False)
    low=cast(g,'thermal_exchange')[0].amount
    g.skills.cooldowns.clear();g.rng=Random(19)
    g.enemies[0].effects.append(StatusEffect('burn',4,0,4,1))
    high=cast(g,'thermal_exchange')[0].amount
    assert high==pytest.approx(low*1.8)


def test_mage_refund_once_primary_only_capped_and_never_recursive():
    g=arena('mage',10);equip(g,'ice_lance',2)
    g.enemies[0].effects.append(StatusEffect('burn',4,0,4,1))
    counts=[];g.skills.mechanics.measure=lambda k,v:counts.append((k,v))
    before=g.player.stats.resource
    cost=prepare_skill(g.skills.definition('ice_lance'),g.player,g.skills).resource_cost
    cast(g,'ice_lance')
    assert before-g.player.stats.resource==pytest.approx(cost/2)
    assert sum(v for k,v in counts if k=='passive_triggers')==1
    g.skills.cooldowns.clear();g.enemies[0].effects.clear()
    before=g.player.stats.resource;cast(g,'ice_lance')
    assert before-g.player.stats.resource==cost
    # A secondary outcome is excluded even if explicitly presented at the boundary.
    event=replace(cast_without_cooldown(g,'ice_lance')[0],legendary_power_id='secondary')
    before=g.player.stats.resource
    g.skills.mechanics.expansion_outcome(g.skills.definition('ice_lance'),g.player,g.enemies,[event],g.skills,{1},set())
    assert g.player.stats.resource==before


def cast_without_cooldown(g,id):
    g.skills.cooldowns.clear();g.player.stats.resource=g.player.stats.derived.max_resource
    return cast(g,id)


def test_rogue_extends_only_owned_existing_poison_once_with_bounded_phase():
    g=arena('rogue',10);equip(g,'poison_blade',2)
    cast(g,'poison_blade');poison=g.enemies[0].effects[0]
    phase=poison.tick_remaining;before=poison.remaining
    g.skills.mechanics.combo_points=3
    cast(g,'venom_throw')
    assert poison.remaining==min(6,before+1.5)
    assert poison.tick_remaining==phase and g.skills.mechanics.combo_points==0
    poison.remaining=5.8;g.skills.mechanics.combo_points=3
    cast_without_cooldown(g,'venom_throw');assert poison.remaining==6
    poison.remaining=9;g.skills.mechanics.combo_points=3
    cast_without_cooldown(g,'venom_throw');assert poison.remaining==9
    poison.source=99;before=poison.remaining
    g.skills.mechanics.combo_points=3;cast_without_cooldown(g,'venom_throw')
    assert poison.remaining==before
    g.enemies[0].effects.clear();g.skills.mechanics.combo_points=3
    cast_without_cooldown(g,'venom_throw');assert not g.enemies[0].effects


def test_barbarian_cycle_one_token_no_fury_duplication_or_berserk_trigger():
    g=arena('barbarian',10);equip(g,'fury_strike',2);equip(g,'heavy_swing',3)
    g.player.stats.resource=30;cast(g,'fury_strike')
    assert sum(e.id=='passive:calm_cycle' for e in g.player.effects)==1
    g.skills.cooldowns.clear();cast(g,'fury_strike')
    assert sum(e.id=='passive:calm_cycle' for e in g.player.effects)==1
    before=g.player.stats.resource;cost=g.skills.definition('heavy_swing').resource_cost
    cast(g,'heavy_swing');assert before-g.player.stats.resource==pytest.approx(cost-6)
    assert not any(e.id=='passive:calm_cycle' for e in g.player.effects)
    g.player.effects.append(StatusEffect('berserk',2,0,2,1))
    cast_without_cooldown(g,'fury_strike')
    assert not any(e.id=='passive:calm_cycle' for e in g.player.effects)


def test_assassin_preparation_target_ready_boundary_and_step_window_evade_exclusion():
    g=arena('assassin',5);equip(g,'patient_mark',2);equip(g,'measured_step',3)
    with pytest.raises(CastRejected,match='preparing'):cast(g,'prepared_dart')
    cast(g,'patient_mark');mark=g.skills.mechanics.mark
    cast(g,'prepared_dart');assert g.skills.mechanics.mark is mark
    assert mark.preparation_remaining==1 and mark.ready_remaining==2
    g.skills.cooldowns.clear();mark.preparation_remaining=0
    with pytest.raises(CastRejected,match='preparing'):cast(g,'prepared_dart')
    mark.preparation_remaining=1;g.enemies.append(replace(g.enemies[0],id=2))
    with pytest.raises(CastRejected,match='target'):cast(g,'prepared_dart',target_id=2)
    g._command(Evade(1,0));assert not any(e.id=='passive:mobile_preparation' for e in g.player.effects)
    cast(g,'measured_step',position=(g.player.x+8,g.player.y))
    assert sum(e.id=='passive:mobile_preparation' for e in g.player.effects)==1
    assert prepare_skill(g.skills.definition('prepared_dart'),g.player,g.skills).resource_cost==pytest.approx(g.skills.definition('prepared_dart').resource_cost*.8)
    advance_effects(g.player,2)
    assert prepare_skill(g.skills.definition('prepared_dart'),g.player,g.skills).resource_cost==g.skills.definition('prepared_dart').resource_cost


def test_summoner_command_existing_only_no_order_triggers_and_clear():
    g=arena('summoner',5);previous=state(g)
    with pytest.raises(CastRejected,match='existing'):cast(g,'directed_ward')
    assert state(g)==previous
    ready(g);m=g.minions.owned[0];hp=m.actor.hp;speed=m.actor.stats.derived.attack_speed
    cast(g,'directed_ward')
    assert len(g.minions.owned)==1 and m.actor.hp==hp
    assert m.actor.stats.derived.attack_speed==pytest.approx(speed*1.25)
    assert not g.player.effects and g.minions.order=='follow'
    g.reset_mechanics();assert not m.actor.effects
    assert m.actor.stats.derived.attack_speed==speed


@pytest.mark.parametrize('cls',CLASSES)
def test_presets_transactions_lifecycle_and_generic_python_parity(cls):
    g=arena(cls);ready(g);a,p=F19_SKILLS[cls]
    cast(g,a)
    before=(g.player.hp,g.player.stats.resource,dict(g.skills.cooldowns))
    g._command(SaveBuildPreset('F19'))
    recipe=g.presets.records[0]
    assert dict(recipe.skill_ranks)[a]==1 and p in recipe.skill_slots
    g._command(RenameBuildPreset(recipe.id,'Synergy'))
    g._command(OverwriteBuildPreset(recipe.id))
    g.presets.persist=lambda:False
    effects=repr(g.player.effects);mark=repr(g.skills.mechanics.mark)
    g._command(ApplyBuildPreset(recipe.id))
    assert before==(g.player.hp,g.player.stats.resource,g.skills.cooldowns)
    assert repr(g.player.effects)==effects and repr(g.skills.mechanics.mark)==mark
    g.presets.persist=lambda:True
    g._command(ApplyBuildPreset(recipe.id))
    assert before==(g.player.hp,g.player.stats.resource,g.skills.cooldowns)
    assert not any(e.id.startswith('passive:') or e.id=='fury_surge' for e in g.player.effects)
    g._command(DeleteBuildPreset(recipe.id));assert not g.presets.records
    # Public API submits the same factual command as manual input.
    g.observe()
    api=PlayerAPI(g.snapshot,g.commands.submit)
    if SKILLS[a].targeting in ('single','direction'):api.cast(a,target=1)
    else:api.cast(a)
    commands=g.commands.drain();assert commands==(CastSkill(a,target_id=1),) if SKILLS[a].targeting in ('single','direction') else commands==(CastSkill(a),)
    g.reset_mechanics();assert not g.skills.mechanics.mark

@pytest.mark.parametrize('cls', CLASSES)
def test_new_builds_attributes_paragon_and_save_switch_roundtrip(tmp_path,cls):
    from scriptfall.application import Application
    from scriptfall.game.progression import XP_TABLE
    from scriptfall.game.commands import AllocateAttribute, AllocateParagon
    from scriptfall.game.paragon import XP_TABLE as PARAGON_XP
    app=Application.open(tmp_path/'fixture.db',new=True,class_id=cls,log=lambda _:None)
    g=app.simulation;g.grant_xp(sum(XP_TABLE),'initialized F19 fixture')
    a,p=F19_SKILLS[cls]
    for i,id in enumerate((a,p)):
        g._command(LearnSkill(id));g._command(EquipSkill(id,i))
        for _ in range(4):g._command(UpgradeSkill(id))
    for attribute in ('strength','dexterity','intelligence'):
        before=g.player.stats.derived
        g._command(AllocateAttribute(attribute,3))
        assert getattr(g.player.stats.derived,attribute)==getattr(before,attribute)+3
    g.paragon.grant(sum(PARAGON_XP));capacity=g.player.stats.derived.max_resource
    g.player.stats.resource=5
    g._command(AllocateParagon('max_resource',10));g._command(AllocateParagon('resource_regeneration',10))
    assert g.player.stats.derived.max_resource==capacity+20
    assert g.player.stats.resource==5
    g._command(SaveBuildPreset('Mixed F19'))
    ranks=dict(g.skills.ranks);slots=list(g.skills.slots);paragon=g.paragon.view()
    id=app.state.character_id
    assert app.save();app.close()
    assert not g.minions.owned and not g.skills.mechanics.mark
    app=Application.open(tmp_path/'fixture.db',character_id=id,log=lambda _:None)
    restored=app.simulation
    assert restored.skills.ranks==ranks and restored.skills.slots==slots
    assert restored.paragon.view()==paragon and restored.presets.records[0].skill_slots==tuple(slots)
    assert not restored.player.effects and not restored.minions.owned
    app.close()
    other=Application.open(tmp_path/'fixture.db',new=True,class_id=cls,log=lambda _:None)
    assert a not in other.simulation.skills.ranks and p not in other.simulation.skills.ranks
    other.close()


@pytest.mark.parametrize('cls',CLASSES)
def test_new_active_complete_python_manual_parity_and_ui_scroll(cls):
    import pygame
    from scriptfall.ui.input import skill_slot
    games=[arena(cls,3),arena(cls,3)]
    for g in games:ready(g)
    a=F19_SKILLS[cls][0];d=SKILLS[a]
    g=games[0];api=PlayerAPI(g.snapshot,g.commands.submit)
    if d.targeting=='single':api.cast(a,target=1)
    elif d.targeting=='direction':api.cast(a,direction=(16,0))
    else:api.cast(a)
    aim=games[1].enemies[0].view().position if d.targeting in ('direction','single') else None
    games[1].commands.submit(skill_slot(games[1].snapshot(),0,aim))
    assert games[0].commands.pending()==games[1].commands.pending()
    for g in games:g.tick()
    assert games[0].snapshot()==games[1].snapshot()
    pygame.font.init()
    try:
        panel=BuildPanel(open=True)
        for id in F19_SKILLS[cls]:
            panel.selected=g.skills.catalog.index(id)
            panel.draw(pygame.Surface((480,270)),g.snapshot(),pygame.font.Font(None,12))
            assert panel.scroll<=panel.selected<panel.scroll+7
            assert len(BuildPanel.facts(g.skills.definition(id)))<=6
    finally:pygame.font.quit()


@pytest.mark.parametrize('cls',CLASSES)
def test_new_actives_reject_out_of_range_ambiguous_and_death(cls):
    g=arena(cls);ready(g);a=F19_SKILLS[cls][0]
    previous=state(g)
    with pytest.raises(CastRejected,match='ambiguous'):cast(g,a,target_id=1,target_self=True)
    assert state(g)==previous
    if SKILLS[a].targeting in ('single','direction'):
        g.enemies[0].x=g.player.x+SKILLS[a].range+1
        previous=state(g)
        with pytest.raises(CastRejected,match='range'):cast(g,a)
        assert state(g)==previous
    g.player.hp=0
    with pytest.raises(CastRejected,match='dead'):cast(g,a)
    g.reset_mechanics();assert not g.skills.mechanics.mark
    assert not any(e.id.startswith('passive:') for e in g.player.effects)


@pytest.mark.parametrize('cls',CLASSES)
def test_f19_evade_is_not_a_passive_activation(cls):
    g=arena(cls);before=g.events.count('passive_triggered')
    g._command(Evade(1,0))
    assert g.events.count('passive_triggered')==before
    assert not any(e.id.startswith('passive:') for e in g.player.effects)


@pytest.mark.parametrize('cls',CLASSES)
def test_all_class_legendary_set_combinations_remain_bounded(cls):
    from scriptfall.game.items.powers import LEGENDARY_POWERS
    from scriptfall.game.items.sets import EQUIPMENT_SETS, generate_set_piece
    from scriptfall.game.commands import EquipItem
    for power in (None,*(p for p in LEGENDARY_POWERS.values() if p.class_id==cls)):
        g=arena(cls,5)
        definition=next(s for s in EQUIPMENT_SETS.values() if s.class_id==cls)
        for index,piece in enumerate(definition.pieces):
            item=generate_set_piece(definition.id,piece.id,20,Random(index))
            g.items.inventory.add(item);g._command(EquipItem(item.id,piece.slot))
        if power:g.powers.active=(power,)
        ready(g);g.player.stats.resource=g.player.stats.derived.max_resource
        a,p=F19_SKILLS[cls];before=g.skills.action_sequence
        events=cast(g,a)
        assert g.skills.action_sequence==before+1
        assert 0<=g.player.stats.resource<=g.player.stats.derived.max_resource
        assert len(events)<=g.skills.definition(a).hits
        assert len(g.player.effects)<10
        # New content never masquerades as another explicit action to trigger its power.
        if power and power.skill_id and power.skill_id!=a:
            assert not any(e.id=='power:'+power.id for e in g.player.effects)
        if cls=='assassin':assert g.skills.mechanics.mark is not None
        if cls=='knight':assert not any(e.id in ('shield_guard','sanctuary') for e in g.player.effects)
        if cls=='barbarian':assert not any(e.id=='berserk' for e in g.player.effects)

@pytest.mark.parametrize('cls',('warrior','ranger','martial_artist','knight','summoner','assassin'))
def test_python_readiness_uses_exact_conditional_cost(cls):
    g=arena(cls,5);marker,id=CONDITIONS[cls];equip(g,id,2)
    if cls=='summoner':equip(g,'summon_guard',0);equip(g,'summon_spirit',3)
    elif cls=='knight':
        equip(g,'sanctuary',3)
        g.player.effects.append(StatusEffect(marker,2,0,2,1,position=(g.player.x,g.player.y),radius=32))
    else:g.player.effects.append(StatusEffect(marker,2,0,2,1))
    g.skills.mechanics.flow=3
    cost=prepare_skill(g.skills.definition(id),g.player,g.skills,g.powers,g.sets).resource_cost
    g.player.stats.resource=cost
    api=PlayerAPI(g.snapshot,g.commands.submit)
    assert api.skill_ready(id)
    g.player.stats.resource=cost-.001
    assert not api.skill_ready(id)


def test_combined_discount_cap_and_passive_state_persistence_rollback():
    g=arena('knight',10);equip(g,'resolve_discipline',2);equip(g,'sanctuary',3)
    g.skills.ranks['resolve_discipline']=10
    g.skills.skill_points=80-g.skills.investment_cost(g.skills.ranks)
    g.player.effects.append(StatusEffect('sanctuary',2,0,2,1,position=(g.player.x,g.player.y),radius=32))
    assert prepare_skill(g.skills.definition('resolve_wave'),g.player,g.skills).resource_cost==pytest.approx(g.skills.definition('resolve_wave').resource_cost*.5)
    g=arena('barbarian');equip(g,'fury_strike',2);cast(g,'fury_strike')
    previous=state(g);slots=list(g.skills.slots)
    g.skills.persist=lambda:False
    g._command(UnequipSkill(1))
    assert g.skills.slots==slots and state(g)==previous
    g.skills.persist=lambda:True;g._command(UnequipSkill(1))
    assert not any(e.id=='passive:calm_cycle' for e in g.player.effects)

@pytest.mark.parametrize('cls',CLASSES)
@pytest.mark.parametrize('transition',('enter','death','return'))
def test_real_lifecycle_boundaries_remove_expansion_windows(cls,transition):
    from scriptfall.game.commands import EnterDungeon, ExitDungeon
    from tools.f16_measurements import fixture
    g=arena(cls) if transition=='enter' else fixture(cls)[0]
    g.player.effects.extend(StatusEffect(id,2,0,2,1) for id in ('fury_surge','passive:calm_cycle','passive:mobile_preparation'))
    if transition=='enter':
        entrance=next(o for o in g.world.objects.values() if o.kind=='entrance')
        g.player.x,g.player.y=entrance.view(g.world.terrain).position
        g._command(EnterDungeon(seed=19))
        assert g.world.kind=='dungeon'
    elif transition=='death':
        g.player.hp=0;g.recover_from_death();assert g.world.kind=='town'
    else:
        exit=next(o for o in g.world.objects.values() if o.kind=='exit');exit.state='active'
        g.player.x,g.player.y=exit.view(g.world.terrain).position
        g._command(ExitDungeon());assert g.world.kind=='town'
    assert not any(e.id.startswith('passive:') or e.id=='fury_surge' for e in g.player.effects)
    assert not g.skills.mechanics.mark and not g.minions.owned


def test_fury_surge_preset_attribute_paragon_previews_match_committed_cleanup():
    from scriptfall.game.presets import preview_preset
    from scriptfall.game.attributes import preview_snapshot as attribute_preview
    from scriptfall.game.paragon import preview_snapshot as paragon_preview, XP_TABLE
    from scriptfall.game.commands import AllocateAttribute, AllocateParagon
    g=arena('barbarian');g._command(SaveBuildPreset('F19'));recipe=g.presets.records[0]
    cast(g,'fury_surge');g.sync_effect_stats()
    before=g.player.stats.derived.attack_speed
    view=preview_preset(g.snapshot(),recipe.id)
    assert view.after.attack_speed<before
    g._command(ApplyBuildPreset(recipe.id));assert g.player.stats.derived==view.after
    cast_without_cooldown(g,'fury_surge');g.sync_effect_stats()
    view=attribute_preview(g.snapshot(),'strength',1)
    g._command(AllocateAttribute('strength',1));assert g.player.stats.derived==view.after
    cast_without_cooldown(g,'fury_surge');g.sync_effect_stats()
    g.paragon.grant(sum(XP_TABLE));view=paragon_preview(g.snapshot(),'max_resource',1)
    g._command(AllocateParagon('max_resource',1));assert g.player.stats.derived==view.after
    assert not any(e.id=='fury_surge' for e in g.player.effects)


def test_icon_catalog_and_old_spacing_metadata():
    from scriptfall.ui.assets import Assets
    assert all(SKILLS[s].spacing_threshold==0 for s in SKILLS if s not in {pair[0] for pair in F19_SKILLS.values()})
    assets=Assets()
    for a,p in F19_SKILLS.values():assert assets.sprite('icon_'+a).get_width()==16


def test_legacy_readiness_exact_without_new_equipped_content():
    from scriptfall.game.items.powers import LEGENDARY_POWERS
    g=Simulation('barbarian',19,start='town',progression=Progression(40))
    g.powers.active=(LEGENDARY_POWERS['berserk_economy'],)
    g.player.effects.append(StatusEffect('berserk',2,0,2,1))
    nominal=g.skills.definition('heavy_swing').resource_cost
    g.player.stats.resource=nominal*.75
    api=PlayerAPI(g.snapshot,g.commands.submit)
    assert prepare_skill(g.skills.definition('heavy_swing'),g.player,g.skills,g.powers,g.sets).resource_cost==nominal*.5
    assert not api.skill_ready('heavy_swing')  # Historical readiness uses nominal cost.
    g.skills.execute(LearnSkill('calm_cycle'),in_town=True)
    assert not api.skill_ready('heavy_swing')  # Learned alone does not change legacy behavior.
    g.skills.execute(EquipSkill('calm_cycle',2),in_town=True)
    assert api.skill_ready('heavy_swing')
    g.skills.execute(UnequipSkill(2),in_town=True)
    assert not api.skill_ready('heavy_swing')


def test_legacy_mark_readiness_rejection_reason_is_not_reinterpreted():
    g=Simulation('assassin',19,start='town',progression=Progression(40))
    g.enemies=[Entity(1,'Visible',g.player.x+16,g.player.y,CharacterStats(Stats(max_health=10000)))]
    g.world.visible=lambda *a:True
    cast(g,'patient_mark');g.skills.cooldowns.clear()
    api=PlayerAPI(g.snapshot,g.commands.submit)
    assert api.skill_ready('patient_mark')  # Existing UI reason does not change legacy API result.
    equip(g,'mobile_preparation',2)
    assert not api.skill_ready('patient_mark')
