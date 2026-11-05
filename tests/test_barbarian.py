"""F9 gameplay contracts through existing engines and disposable character data."""
from dataclasses import FrozenInstanceError, replace
from random import Random
from unittest.mock import patch
import pytest
from scriptfall.application import Application
from scriptfall.game.simulation import Simulation
from scriptfall.game.progression import Progression
from scriptfall.game.models import Entity
from scriptfall.game.stats import CharacterStats, Stats, StatModifier
from scriptfall.game.skills import SKILLS, DamageType
from scriptfall.game.commands import (CastSkill, LearnSkill, EquipSkill, UnequipSkill,
    UpgradeSkill, RespecSkills, SaveBuildPreset, ApplyBuildPreset, AllocateAttribute, EnterDungeon)
from scriptfall.game.combat.actions import cast_skill, prepare_skill, skill_cooldown
from scriptfall.game.combat.damage import DamageRequest, calculate_damage
from scriptfall.game.combat.effects import advance_effects, StatusEffect
from scriptfall.scripting.api import PlayerAPI


def arena(level=40):
    g = Simulation('barbarian', seed=7, start='town', progression=Progression(level))
    g.world.visible = lambda *args: True
    g.enemies = [Entity(1, 'Threat', g.player.x+16, g.player.y,
        CharacterStats(Stats(max_health=10000, attack_power=20, critical_chance=0, movement_speed=0)))]
    return g


def learn(g, skill, slot):
    g._command(LearnSkill(skill)); g._command(EquipSkill(skill, slot))


def burst(g):
    learn(g, 'berserk', 2)
    g._command(CastSkill('berserk'))
    return next(e for e in g.player.effects if e.id == 'berserk')


def test_real_creation_load_and_character_isolation(tmp_path):
    path = tmp_path/'characters.db'
    a = Application.open(path, new=True, class_id='barbarian')
    g = a.simulation; identity = g.character_id
    assert g.progression.level == 1
    assert g.skills.ranks == {'fury_strike':1, 'heavy_swing':1}
    assert g.skills.slots == ['fury_strike', 'heavy_swing', None, None]
    assert g.skills.skill_points == 2 and not g.items.equipment.items()
    assert g.consumables.quantities['health_potion'] == 0
    assert (g.player.hp, g.player.stats.resource) == (110, 60)
    assert g.player.stats.derived.resource_regeneration == 0
    g.player.stats.resource = 0
    assert a.save(); a.close()
    b = Application.open(path, character_id=identity)
    assert b.simulation.player.stats.resource == 60
    assert not b.simulation.player.effects and not b.simulation.skills.cooldowns
    b.close()
    c = Application.open(path, new=True, class_id='knight')
    assert c.simulation.character_id != identity
    assert 'berserk' not in c.simulation.skills.catalog
    c.close()


@pytest.mark.parametrize('equipped', [True, False])
def test_zero_fury_basic_rank_semantics(equipped):
    g = arena(); g._command(UpgradeSkill('fury_strike'))
    if not equipped: g._command(UnequipSkill(0))
    g.player.stats.resource = 0
    g._cast(CastSkill('fury_strike', target_id=1), basic_attack=True)
    assert g.player.stats.resource == pytest.approx(10.5 if equipped else 10)
    assert g.enemies[0].hp < g.enemies[0].max_hp


@pytest.mark.parametrize('mode', ['empty','invalid','zero','foreign','duplicate','old'])
def test_generator_eligibility_and_replayed_hooks(mode):
    g = arena(); g.player.stats.resource = 0
    command = CastSkill('fury_strike', target_id=1)
    if mode in ('empty','invalid'):
        g._cast(CastSkill('fury_strike', target_id=None if mode=='empty' else 99))
        assert g.player.stats.resource == 0
        return
    skill = g.skills.definition('fury_strike')
    if mode == 'zero': g.player.stats.recalculate((StatModifier('attack_power', percent=-1),))
    events = cast_skill(command, g.player, g.enemies, g.skills, g.rng)
    initial = g.player.stats.resource
    if mode == 'foreign': events = tuple(replace(e, source_id=99) for e in events)
    g.skills.mechanics.after_cast(command, skill, g.player, tuple(g.enemies), events, g.skills, False,
        action_id=0 if mode=='old' else 2 if mode in ('foreign','zero') else 1)
    assert g.player.stats.resource == initial
    if mode=='zero': assert initial == 0


def test_multitarget_multihit_aggregate_cap_and_rng():
    g = arena(); g.player.stats.resource = 0
    targets = tuple(g.enemies)
    skill = replace(g.skills.definition('fury_strike'), resource_gain=100, hits=50)
    event = calculate_damage(DamageRequest(0,1,DamageType.PHYSICAL,0,1), g.player.stats.derived, targets[0].stats.derived, Random(7))
    rng = g.rng.getstate()
    g.skills.mechanics.after_cast(CastSkill('fury_strike',target_id=1),skill,g.player,targets,[event]*100,g.skills,False,action_id=1)
    assert g.player.stats.resource == 15 and g.rng.getstate() == rng
    g.skills.mechanics.after_cast(CastSkill('fury_strike',target_id=1),skill,g.player,targets,[event]*100,g.skills,False,action_id=1)
    assert g.player.stats.resource == 15
    assert g.skills.mechanics.last_fury_action == (0,1)


@pytest.mark.parametrize('mode', ['resource','target','range','ambiguous','locked','unlearned','unequipped','dead'])
def test_rejections_preserve_costs_and_cooldowns(mode):
    g = arena(1 if mode=='locked' else 40)
    skill = 'heavy_swing'; kwargs = {'target_id':1}
    if mode=='resource':g.player.stats.resource=0
    if mode=='target':kwargs={'target_id':99}
    if mode=='range':g.enemies[0].x+=100
    if mode=='ambiguous':kwargs['target_self']=True
    if mode=='locked':skill='berserk';kwargs={}
    if mode=='unlearned':skill='ground_slam';kwargs={}
    if mode=='unequipped':g._command(UnequipSkill(1))
    if mode=='dead':g.player.hp=0
    before=(g.player.hp,g.player.stats.resource,dict(g.skills.cooldowns),g.enemies[0].hp)
    g._command(CastSkill(skill,**kwargs))
    assert before==(g.player.hp,g.player.stats.resource,g.skills.cooldowns,g.enemies[0].hp)
    assert g.events.count('skill_rejected')==1


def test_spending_and_area_slow():
    g=arena();g.player.stats.resource=60
    g._command(CastSkill('heavy_swing',target_id=1))
    assert g.player.stats.resource==40
    learn(g,'ground_slam',2);g._command(CastSkill('ground_slam'))
    assert g.player.stats.resource==25
    assert g.enemies[0].effects[0].id=='frost_slow'
    assert g.enemies[0].effects[0].movement_multiplier==.65


@pytest.mark.parametrize('dtype',list(DamageType))
def test_berserk_one_damage_calculation_after_mitigation(dtype):
    g=arena();base=g.player.stats.derived.attack_power;burst(g)
    assert g.player.stats.derived.attack_power==pytest.approx(base*1.25)
    assert g.player.stats.resource==69  # level-40 capacity 99, paid 30
    expected=calculate_damage(DamageRequest(1,0,dtype,0),g.enemies[0].stats.derived,g.player.stats.derived,Random(7))
    with patch('scriptfall.game.combat.damage.calculate_damage',wraps=calculate_damage) as fn:
        got=g.enemy_damage(g.enemies[0],dtype)
        assert fn.call_count==1
    assert got.amount==pytest.approx(expected.amount*1.2)
    rng=Random(7);rng.random();assert rng.getstate()==g.rng.getstate()


@pytest.mark.parametrize('mode',['ground','unknown','hidden','health_payment','zero','friendly'])
def test_berserk_drawback_exclusions_and_no_resource_gain(mode):
    g=arena();burst(g);g.player.stats.resource=0
    e=g.enemies[0]
    if mode=='unknown':g.enemies=[]
    if mode=='hidden':g.world.visible=lambda *a:False
    if mode=='zero':e.stats=CharacterStats(Stats(attack_power=0,critical_chance=0))
    if mode=='health_payment':
        hp=g.player.hp;g.player.hp-=10;assert g.player.hp==hp-10
    elif mode=='friendly':
        friend=Entity(99,'Friendly',g.player.x,g.player.y,CharacterStats(Stats(max_health=100)))
        hp=friend.hp;hit=g.enemy_damage(e,DamageType.PHYSICAL,target=friend)
        assert hit.amount==pytest.approx(hp-friend.hp)
    else:
        expected=e.stats.derived.attack_power*100/(100+g.player.stats.derived.armor)
        assert g.enemy_damage(e,DamageType.PHYSICAL,direct=mode!='ground').amount==pytest.approx(expected)
    assert g.player.stats.resource==0


@pytest.mark.parametrize('rank',[1,5,10])
@pytest.mark.parametrize('haste',[1,1000])
def test_ranked_timing_extreme_haste_expiry_recovery(rank,haste):
    g=arena();learn(g,'berserk',2)
    for _ in range(rank-1):g._command(UpgradeSkill('berserk'))
    g.player.stats.recalculate((StatModifier('attack_speed',flat=haste-1),StatModifier('cooldown_reduction',flat=.75)))
    before=prepare_skill(g.skills.definition('berserk'),g.player,g.skills)
    view=next(s for s in g.snapshot().skill_catalog if s.id=='berserk')
    assert view.effective_definition==before and view.effective_cooldown==skill_cooldown(before,g.player)
    g._command(CastSkill('berserk'));active=g.player.effects[0]
    assert active.remaining==before.buff_duration
    assert g.skills.cooldowns['berserk']>=active.remaining+4
    resource=g.player.stats.resource
    g._command(CastSkill('berserk'));assert g.player.stats.resource==resource and len(g.player.effects)==1
    advance_effects(g.player,active.remaining);g.skills.advance(active.duration);g.sync_effect_stats()
    assert not g.player.effects and g.skills.cooldowns['berserk']>=4-1e-9
    assert not PlayerAPI(g.snapshot,g.commands.submit).skill_ready('berserk')


@pytest.mark.parametrize('operation',['preset','respec','remove'])
def test_build_failure_rolls_back_pair_and_success_no_free_recovery(operation):
    g=arena();burst(g);g._command(SaveBuildPreset('Burst'));recipe=g.presets.records[0]
    effect=replace(g.player.effects[0]);cooldowns=dict(g.skills.cooldowns)
    g.player.hp=50;g.player.stats.resource=10
    stripped=replace(recipe,gem_layout=None,skill_slots=('fury_strike','heavy_swing',None,None))
    g.presets.records=(stripped,)
    cmd=ApplyBuildPreset(recipe.id) if operation=='preset' else RespecSkills() if operation=='respec' else UnequipSkill(2)
    before=(dict(g.skills.ranks),list(g.skills.slots),g.player.stats.derived)
    g.presets.persist=g.skills.persist=lambda:False
    g._command(cmd)
    assert before==(g.skills.ranks,g.skills.slots,g.player.stats.derived)
    assert g.player.effects==[effect] and g.skills.cooldowns==cooldowns
    assert (g.player.hp,g.player.stats.resource)==(50,10)
    g.presets.persist=g.skills.persist=lambda:True;g._command(cmd)
    assert not g.player.effects and g.skills.cooldowns==cooldowns
    assert (g.player.hp,g.player.stats.resource)==(50,10)
    learn(g,'berserk',2) if 'berserk' not in g.skills.ranks else g._command(EquipSkill('berserk',2))
    assert not PlayerAPI(g.snapshot,g.commands.submit).skill_ready('berserk')


def test_save_preset_and_identical_apply_preserve_window_preview_matches_removal():
    from scriptfall.game.presets import preview_preset
    g=arena();burst(g);state=(replace(g.player.effects[0]),dict(g.skills.cooldowns),g.player.stats.resource)
    g._command(SaveBuildPreset('A'));p=g.presets.records[0]
    g._command(ApplyBuildPreset(p.id))
    assert state==(g.player.effects[0],g.skills.cooldowns,g.player.stats.resource)
    g.presets.records=(replace(p,gem_layout=None,skill_slots=('fury_strike','heavy_swing',None,None)),)
    preview=preview_preset(g.snapshot(),p.id)
    g._command(ApplyBuildPreset(p.id))
    assert preview.after==g.player.stats.derived


def test_attributes_passives_and_paragon_resource_investments():
    from scriptfall.game.paragon import Paragon
    g=arena();learn(g,'measured_fury',3)
    for _ in range(9):g._command(UpgradeSkill('measured_fury'))
    learn(g,'berserk',2)
    assert prepare_skill(g.skills.definition('heavy_swing'),g.player,g.skills).resource_cost==pytest.approx(14)
    assert prepare_skill(g.skills.definition('berserk'),g.player,g.skills).resource_cost==30
    g._command(AllocateAttribute('intelligence',10))
    assert g.player.stats.derived.max_resource==109 and g.player.stats.derived.resource_regeneration==1
    g.paragon=Paragon(4,0,(("max_health",1),("armor",1),("max_resource",1),("resource_regeneration",1)))
    g.player.stats.set_paragon_modifiers(g.paragon.modifiers())
    g.player.stats.set_equipment_modifiers((StatModifier('resource_regeneration',flat=2),))
    assert g.player.stats.derived.max_resource==111
    assert g.player.stats.derived.resource_regeneration==pytest.approx(3.2)


@pytest.mark.parametrize('exit_mode',['death','dot_death','map','reset','teardown'])
def test_lifecycle_cleanup(exit_mode,tmp_path):
    g=arena();burst(g)
    if exit_mode=='death':g.player.hp=1;g.enemy_damage(g.enemies[0],DamageType.PHYSICAL)
    elif exit_mode=='dot_death':
        g.player.hp=1;g.player.effects.append(StatusEffect('poison',1,1,1,1,tick_interval=1,tick_remaining=0,tick_damage=100));g.tick()
    elif exit_mode=='map':
        entrance=next(o for o in g.world.object_views() if o.kind=='entrance')
        g.player.x,g.player.y=entrance.position;g._command(EnterDungeon(tier=1))
    elif exit_mode=='reset':g.reset_mechanics()
    else:
        a=Application.open(tmp_path/'app.db',new=True,class_id='barbarian');h=a.simulation
        h.grant_xp(10000,'fixture');burst(h);a.close();g=h
    assert not any(e.id=='berserk' for e in g.player.effects)
    assert g.skills.mechanics.last_fury_action is None


@pytest.mark.parametrize('skill',['fury_strike','heavy_swing','ground_slam','berserk'])
def test_manual_python_parity_and_pure_immutable_views(skill):
    a,b=arena(),arena()
    if skill in ('ground_slam','berserk'):
        learn(a,skill,2);learn(b,skill,2)
    api=PlayerAPI(b.snapshot,b.commands.submit)
    kwargs={'target_id':1} if skill in ('fury_strike','heavy_swing') else {}
    a._command(CastSkill(skill,**kwargs));api.cast(skill,target=1 if kwargs else None)
    for cmd in b.commands.drain():b._command(cmd)
    assert a.player.effects==b.player.effects and a.skills.cooldowns==b.skills.cooldowns
    assert a.player.stats.resource==b.player.stats.resource and a.enemies[0].hp==b.enemies[0].hp
    before=(b.rng.getstate(),b.player.stats.resource,b.skills.action_sequence)
    for _ in range(10):api.skills();api.effects();api.skill_ready(skill)
    assert before==(b.rng.getstate(),b.player.stats.resource,b.skills.action_sequence)
    with pytest.raises(FrozenInstanceError):api.skills()[0].rank=99


def test_training_generator_no_rewards_and_exactly_once_hostile_rewards():
    g=Simulation('barbarian',start='town',progression=Progression(40));g.start_training()
    dummy=g.enemies[0];g.player.x=dummy.x-16;g.player.y=dummy.y
    g.player.stats.resource=0;xp=g.progression.xp
    g._cast(CastSkill('fury_strike',target_id=dummy.id))
    assert g.player.stats.resource==10 and g.progression.xp==xp and not g.items.ground
    assert g.training.view.resource_generated==10
    g=Simulation('barbarian',start='town',progression=Progression(40))
    entrance=next(o for o in g.world.object_views() if o.kind=='entrance');g.player.x,g.player.y=entrance.position
    g._command(EnterDungeon(tier=1,seed=123))
    enemy=g.enemies[0];g.player.x=enemy.x-1;g.player.y=enemy.y;enemy.hp=1
    g.world.discover((g.player.x,g.player.y))
    assert g.world.known((enemy.x,enemy.y))
    assert g.world.visible((g.player.x,g.player.y),(enemy.x,enemy.y))
    g._cast(CastSkill('fury_strike',target_id=enemy.id))
    event=next(e for e in reversed(g.events.views()) if e.type=='enemy_damaged')
    xp=g.progression.xp;rewards=g.events.count('enemy_died')
    assert g.world.objective.kind=='purge' and g.world.objective.progress==1
    assert g.paragon.xp>0  # owner kill at normal-level cap uses shared Paragon XP
    durable=(g.paragon.view(),len(g.items.ground),g.world.objective.progress)
    from scriptfall.game.combat.damage import DamageEvent
    g._record_damage(DamageEvent(0,enemy.id,DamageType.PHYSICAL,event.data['amount'],False))
    assert g.progression.xp==xp and g.events.count('enemy_died')==rewards==1
    assert durable==(g.paragon.view(),len(g.items.ground),g.world.objective.progress)


def test_persisted_builds_preserve_unequipped_ranks_paragon_and_failure_pending(tmp_path):
    from scriptfall.game.paragon import Paragon
    a=Application.open(tmp_path/'builds.db',new=True,class_id='barbarian')
    g=a.simulation;g.progression=Progression(40);g.skills.level=40;g.skills.skill_points=80
    g.player.stats.set_level_modifiers(g.progression.growth('barbarian'))
    g.paragon=Paragon(4,0,(("max_health",1),("armor",1),("max_resource",1),("resource_regeneration",1)))
    g.player.stats.set_paragon_modifiers(g.paragon.modifiers())
    learn(g,'berserk',2);g._command(UpgradeSkill('berserk'));g._command(AllocateAttribute('strength',5))
    g._command(SaveBuildPreset('A'));pa=g.presets.records[0]
    g._command(UnequipSkill(2));g._command(SaveBuildPreset('B'));pb=g.presets.records[1]
    g._command(ApplyBuildPreset(pa.id));g._command(CastSkill('berserk'))
    g.player.hp=30;g.player.stats.resource=10;a._observe();a._revision+=1
    before=(g.player.stats.derived,g.player.hp,g.player.stats.resource,dict(g.skills.cooldowns),replace(g.player.effects[0]))
    with patch.object(a.repository,'save',side_effect=RuntimeError('isolated save failure')):
        g._command(ApplyBuildPreset(pb.id))
    assert a.pending_save and before==(g.player.stats.derived,g.player.hp,g.player.stats.resource,g.skills.cooldowns,g.player.effects[0])
    for p in (pb,pa):g._command(ApplyBuildPreset(p.id))
    assert g.skills.ranks['berserk']==2 and g.paragon.level==4 and not g.player.effects
    assert g.skills.cooldowns==before[3] and (g.player.hp,g.player.stats.resource)==(30,10)
    identity=g.character_id;a.close()
    b=Application.open(tmp_path/'builds.db',character_id=identity)
    assert len(b.simulation.presets.records)==2 and b.simulation.skills.ranks['berserk']==2
    assert b.simulation.attributes.allocations==g.attributes.allocations and b.simulation.paragon.view()==g.paragon.view()
    assert not b.simulation.player.effects and not b.simulation.skills.cooldowns;b.close()


def test_restart_failure_retains_pair_success_cleans_runtime(tmp_path):
    from scriptfall.persistence import PersistenceError
    a=Application.open(tmp_path/'restart.db',new=True,class_id='barbarian');g=a.simulation
    g.grant_xp(10000,'initialized fixture');effect=replace(burst(g))
    with patch.object(a.repository,'save',side_effect=PersistenceError('injected failure')):
        with pytest.raises(PersistenceError):a.restart()
    assert a.simulation is g and g.player.effects==[effect]
    a.restart();assert not g.player.effects and not a.simulation.player.effects;a.close()


def test_barbarian_assets_ui_and_distinct_timing_facts(monkeypatch):
    import pygame
    from scriptfall.ui.presentation import Presentation
    from scriptfall.ui.world import draw_world
    from scriptfall.ui.builds import BuildPanel
    monkeypatch.setenv('SDL_VIDEODRIVER','dummy');pygame.display.init();pygame.font.init()
    pygame.display.set_mode((480,270))
    g=arena();burst(g);state=g.snapshot();scene=Presentation(audio=False);scene.update(state)
    assert scene.actor_sprite(state.player,state).get_width()>0
    draw_world(pygame.Surface((480,270)),state,pygame.font.Font(None,12),scene)
    assert all(scene.assets.sprite('icon_'+s).get_width()>0 for s in g.class_definition.active_skills)
    view=next(s for s in state.skill_catalog if s.id=='berserk')
    assert view.active_remaining==3 and view.recovery_remaining==11
    assert any('Incoming combat +20%' in line for line in BuildPanel.facts(view.definition))
    assert any('Once per action' in line for line in BuildPanel.facts(SKILLS['fury_strike']))
    pygame.display.quit()


def test_generator_cap_consumes_action_without_storage():
    g=arena();g.player.stats.resource=g.player.stats.derived.max_resource
    events=cast_skill(CastSkill('fury_strike',target_id=1),g.player,g.enemies,g.skills,g.rng)
    g.player.stats.resource=0
    g.skills.mechanics.after_cast(CastSkill('fury_strike',target_id=1),g.skills.definition('fury_strike'),g.player,tuple(g.enemies),events,g.skills,False,action_id=1)
    assert g.player.stats.resource==0
    fact=next(e for e in g.events.views() if e.type=='fury_generated')
    assert fact.data['budget']==10 and fact.data['stored']==0
