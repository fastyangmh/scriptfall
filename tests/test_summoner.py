"""F4 authoritative minions; all saves are isolated pytest fixtures."""
from dataclasses import FrozenInstanceError
from unittest.mock import patch
import pytest
from scriptfall.application import Application
from scriptfall.game.simulation import Simulation
from scriptfall.game.progression import Progression
from scriptfall.game.commands import CastSkill, FocusMinions, RegroupMinions, UnequipSkill, LearnSkill, EquipSkill, UpgradeSkill, SaveBuildPreset, ApplyBuildPreset
from scriptfall.game.stats import StatModifier
from scriptfall.game.skills import SKILLS
from scriptfall.game.combat.actions import apply_damage
from scriptfall.game.combat.damage import DamageRequest
from scriptfall.game.skills import DamageType
from scriptfall.scripting.api import PlayerAPI
from scriptfall.ui.input import ManualCombat


def game(level=1, town=False):
    return Simulation('summoner', start='town' if town else 'training', progression=Progression(level))


def summon(g, skill='summon_guard'):
    previous_ids = {m.actor.id for m in g.minions.owned}
    g._command(CastSkill(skill))
    created = [m for m in g.minions.owned if m.actor.id not in previous_ids]
    assert len(created) == 1, tuple(g.logs)[-1:]
    assert created[0].type == {'summon_guard': 'guard', 'summon_spirit': 'spirit'}[skill]
    return created[0]


def test_summon_fixture_rejects_failed_cast_instead_of_returning_existing_guard():
    g = game(); guard = summon(g)
    with pytest.raises(AssertionError, match='unknown or unlearned skill'):
        summon(g, 'summon_spirit')
    with pytest.raises(AssertionError, match='cooldown'):
        summon(g)
    assert g.minions.owned == [guard]


def test_fresh_save_grants_growth_attributes(tmp_path):
    app=Application.open(tmp_path/'fresh.db', class_id='summoner')
    g=app.simulation
    assert g.skills.ranks=={'spirit_bolt':1,'summon_guard':1}
    assert g.skills.slots==['spirit_bolt','summon_guard',None,None]
    assert g.skills.skill_points==2 and g.class_definition.resource_name=='Mana'
    assert g.player.stats.derived.attack_power==14
    assert dict((m.stat,m.flat) for m in Progression(2).growth('summoner'))==dict(max_health=8,intelligence=3,max_resource=3,attack_power=1)
    from scriptfall.game.attributes import allocation_modifiers
    mods=allocation_modifiers('summoner',(('strength',1),('dexterity',1),('intelligence',1)))
    assert StatModifier('resource_regeneration',flat=.1) in mods
    summon(g); assert app.save();app.close()
    app=Application.open(tmp_path/'fresh.db');assert not app.simulation.minions.owned
    assert app.simulation.skills.ranks=={'spirit_bolt':1,'summon_guard':1}
    app.close()


@pytest.mark.parametrize('rank', [1,5,6,10])
def test_ranks_and_fixed_caps(rank):
    g=game(40,True)
    for _ in range(rank-1):g._command(UpgradeSkill('summon_guard'))
    g.skills.validate_build()
    before=g.player.stats.resource
    m=summon(g)
    assert before-g.player.stats.resource==pytest.approx(SKILLS['summon_guard'].at_rank(rank).resource_cost)
    assert g.skills.cooldowns['summon_guard']>0
    assert m.actor.id not in [e.id for e in g.enemies]
    g.skills.cooldowns.clear();g.player.stats.resource=100;summon(g)
    g.skills.cooldowns.clear();g.player.stats.resource=100
    g._command(CastSkill('summon_guard'))
    assert len(g.minions.owned)==2 and g.player.stats.resource==100
    assert 'type cap' in g.logs[-1]
    g._command(LearnSkill('summon_spirit'));g._command(EquipSkill('summon_spirit',2))
    summon(g,'summon_spirit');g.skills.cooldowns.clear();g.player.stats.resource=100
    g._command(CastSkill('summon_spirit'))
    assert len(g.minions.owned)==3 and g.player.stats.resource==100
    assert 'cap' in g.logs[-1]


@pytest.mark.parametrize('failure', ['blocked','unequipped','cooldown','resource','dead'])
def test_cast_rejection_atomic(failure):
    g=game()
    if failure=='unequipped':g.skills.slots[1]=None
    if failure=='cooldown':g.skills.cooldowns['summon_guard']=2
    if failure=='resource':g.player.stats.resource=0
    if failure=='dead':g.player.hp=0
    before=(g.player.stats.resource,dict(g.skills.cooldowns))
    from scriptfall.game.combat.targeting import CastRejected
    with patch.object(g,'_validate_skill_placement',side_effect=CastRejected('blocked')) if failure=='blocked' else patch.object(g,'sync_powers',wraps=g.sync_powers):
        g._command(CastSkill('summon_guard'))
    assert not g.minions.owned
    assert (g.player.stats.resource,g.skills.cooldowns)==before


def test_orders_public_manual_parity_and_no_instant_effect():
    g=game();m=summon(g);api=PlayerAPI(g.snapshot,g.commands.submit)
    before=(m.actor.hp,g.player.stats.resource,dict(g.skills.cooldowns),g.enemies[0].hp)
    target=g.snapshot().enemies[0]
    manual=ManualCombat();manual.select(g.snapshot(),target.id)
    api.focus_minions(target)
    cmd=g.commands.drain()[0]
    assert cmd==manual.order(g.snapshot(),'focus_minions')
    g._command(cmd);assert g.minions.focus==target.id
    assert before==(m.actor.hp,g.player.stats.resource,g.skills.cooldowns,g.enemies[0].hp)
    api.regroup_minions();assert g.commands.drain()[0]==manual.order(g.snapshot(),'regroup_minions')
    g._command(FocusMinions(m.actor.id));assert g.minions.focus==target.id
    with pytest.raises(TypeError):g.commands.submit(FocusMinions(True))
    view=api.minions()[0]
    with pytest.raises(FrozenInstanceError):view.hp=0


def test_live_stats_no_heal_temp_buff_or_duplicate_passives():
    g=game(40,True);m=summon(g);m.actor.hp=10
    old=m.actor.damage
    g.player.stats.set_equipment_modifiers((StatModifier('attack_power',flat=30),))
    g.minions.update(g,.01);assert m.actor.damage>old and m.actor.hp==10
    power=m.actor.damage;armor=m.actor.stats.derived.armor
    g._command(LearnSkill('spirit_ward'));g._command(EquipSkill('spirit_ward',2));g._command(CastSkill('spirit_ward'))
    g.minions.update(g,.01);assert m.actor.damage==power and m.actor.hp==10
    assert m.actor.stats.derived.armor==armor
    g._command(LearnSkill('spirit_training'));g._command(EquipSkill('spirit_training',2))
    g.minions.update(g,.01);enhanced=m.actor.damage;assert enhanced==pytest.approx(power*1.04)
    for _ in range(30):g.minions.update(g,.01)
    assert m.actor.damage==enhanced and m.actor.hp==10
    g._command(UnequipSkill(2));g.minions.update(g,.01);assert m.actor.damage==power
    refreshes=g.minions.stat_refreshes
    for _ in range(100):g.minions.update(g,.01)
    assert g.minions.stat_refreshes==refreshes
    assert g.minions.plans<=10


def test_preset_and_reset_failure_preserves_minions():
    g=game(40,True)
    g._command(UnequipSkill(1));g._command(SaveBuildPreset('empty'))
    preset=g.presets.records[0]
    g._command(EquipSkill('summon_guard',1));m=summon(g)
    g.presets.persist=lambda:False
    g._command(ApplyBuildPreset(preset.id));assert g.minions.owned==[m] and g.skills.slots[1]=='summon_guard'
    g.presets.persist=lambda:True
    g._command(SaveBuildPreset('guard'));assert g.minions.owned==[m]
    g._command(ApplyBuildPreset(preset.id));assert not g.minions.owned
    g._command(EquipSkill('summon_guard',1));m=summon_after_wait(g)
    g.skills.persist=lambda:False
    g._command(UnequipSkill(1));assert g.minions.owned==[m] and g.skills.slots[1]=='summon_guard'
    g.skills.persist=lambda:True
    g._command(UnequipSkill(1));assert not g.minions.owned


def summon_after_wait(g):
    g.skills.cooldowns.clear();g.player.stats.resource=100
    return summon(g)


@pytest.mark.parametrize('reason',['owner_death','map','detached','skill','clear'])
def test_cleanup(reason):
    g=game();m=summon(g)
    if reason=='owner_death':g.player.hp=0
    if reason=='map':g.world.run+=1
    if reason=='detached':m.owner_id='other'
    if reason=='skill':g.skills.slots[1]=None
    if reason=='clear':g.clear_navigation()
    g.minions.reconcile(g)
    assert not g.minions.owned and m.actor.id not in g.navigator.routes


def test_friendly_death_no_rewards_or_player_death():
    g=game();m=summon(g);before=(g.progression.xp,len(g.items.ground))
    event=apply_damage(DamageRequest(g.enemies[0].id,m.actor.id,DamageType.PHYSICAL,99999,0),g.enemies[0],m.actor,g.rng)
    g._record_damage(event)
    assert not g.minions.owned and before==(g.progression.xp,len(g.items.ground))
    assert not any(e.type=='player_died' for e in g.events.views())
    g._record_damage(event);assert before==(g.progression.xp,len(g.items.ground))


def test_minion_kill_rewards_paragon_exactly_once():
    from scriptfall.game.dungeon.generation import MonsterPlacement
    from scriptfall.game.monsters.spawning import spawn_monster
    g=game(40,True)
    g.world.enter(123,g.dungeon_config,1)
    g.player.x,g.player.y=g.world.terrain.center(g.world.layout.start)
    g.world.discover((g.player.x,g.player.y))
    g.enemies=[]
    m=summon(g)
    enemy=spawn_monster(1000,MonsterPlacement('skeleton',g.world.terrain.cell(m.actor.x,m.actor.y),-1,level=1,tier=1),g.world.terrain)
    g.enemies=[enemy]
    event=apply_damage(DamageRequest(m.actor.id,enemy.id,DamageType.PHYSICAL,99999,0),m.actor,enemy,g.rng)
    g._record_damage(event);xp=g.paragon.xp;loot=len(g.items.ground)
    assert xp>0 and loot>0
    g._record_damage(event);assert g.paragon.xp==xp and len(g.items.ground)==loot


def test_enemy_eligibility_regroup_and_bounded_ai():
    g=game();m=summon(g);enemy=g.enemies[0]
    enemy.x,enemy.y=m.actor.x+10,m.actor.y
    assert g.enemy_target(enemy) is m.actor
    hp=m.actor.hp;g._enemy_attack(enemy);assert m.actor.hp<hp
    g._command(RegroupMinions());target_hp=enemy.hp
    for _ in range(60):g.minions.update(g,1/60)
    assert enemy.hp==target_hp and len(g.minions.owned)<=3
    assert len(g.navigator.routes)<=3


def test_hidden_observations_and_no_discovery():
    g=game(40,True);m=summon(g)
    discovered=set(g.world.discovered)
    with patch.object(g.world,'visible',return_value=False):
        m.target_id=12345;g.minions.focus=12345
        view=g.snapshot()
        assert view.minions[0].position is None and view.minions[0].target_id is None and view.minion_focus is None
        g.minions.update(g,.1)
    assert g.world.discovered==discovered


def test_geometry_unreachable_paths_and_no_teleport():
    g=game(40,True);m=summon(g);g._command(RegroupMinions())
    m.actor.x,m.actor.y=g.player.x+64,g.player.y
    before=(m.actor.x,m.actor.y)
    with patch.object(g.navigator,'advance',return_value=False) as advance:
        for _ in range(60):g.minions.update(g,1/60)
        assert advance.call_count<=4
    assert (m.actor.x,m.actor.y)==before
    with patch.object(type(g.world.terrain),'line_clear',return_value=False):
        g.skills.cooldowns.clear();resource=g.player.stats.resource
        g._command(CastSkill('summon_guard'))
        assert len(g.minions.owned)==1 and g.player.stats.resource==resource


def test_real_reset_save_failure_and_runtime_cleanup(tmp_path):
    app=Application.open(tmp_path/'rollback.db',class_id='summoner',new=True)
    g=app.simulation;m=summon(g)
    g.skills.persist=lambda:False
    g._command(UnequipSkill(1))
    assert g.minions.owned==[m]
    g.skills.persist=lambda:app.save(transaction=True)
    app.restart()
    assert not g.minions.owned and not app.simulation.minions.owned
    current=app.simulation;summon(current);app.close()
    assert not current.minions.owned


def test_minion_hits_never_invoke_owner_procs_or_damage_friends():
    g=game();m=summon(g);enemy=g.enemies[0]
    enemy.x,enemy.y=m.actor.x+15,m.actor.y
    owner_hp=g.player.hp
    with patch.object(g.powers,'after_cast',side_effect=AssertionError('owner proc')):
        g.minions.update(g,.01)
    assert enemy.hp<enemy.max_hp and g.player.hp==owner_hp
    assert m.actor.hp==m.actor.max_hp


def test_attribute_paragon_rank_refresh_and_immutable_observation():
    from scriptfall.game.commands import AllocateAttribute, AllocateParagon
    from scriptfall.game.paragon import XP_TABLE
    g=game(40,True);m=summon(g);m.actor.hp=9;g.player.hp=11
    old=g.snapshot();base=m.actor.max_hp
    g._command(AllocateAttribute('strength',2))
    g._command(AllocateAttribute('intelligence',2))
    g.paragon.grant(XP_TABLE[0]);g._command(AllocateParagon('max_health'))
    g._command(UpgradeSkill('summon_guard'))
    g.minions.update(g,.01)
    owner=g.minions.owner_stats(g)
    assert m.actor.max_hp==pytest.approx((45+.45*owner.max_health)*1.08)
    assert m.actor.damage==pytest.approx((3+.45*owner.attack_power)*1.08)
    assert m.actor.max_hp>base and m.actor.hp==9 and g.player.hp==11
    assert old.minions[0].max_hp==base and old.minions[0].hp==9
    assert g.snapshot().minions[0].max_hp==m.actor.max_hp


def test_two_summon_presets_atomic_world_and_reconciliation():
    from scriptfall.game.commands import AllocateAttribute, AllocateParagon
    from scriptfall.game.paragon import XP_TABLE
    from scriptfall.game.presets import preview_preset
    def active(g):
        return (g.attributes.allocations,tuple(sorted(g.skills.ranks.items())),
                tuple(g.skills.slots),g.skills.skill_points,g.player.stats.derived)
    g=game(40,True)
    g.paragon.grant(XP_TABLE[0]);g._command(AllocateParagon('armor'))
    g._command(AllocateAttribute('intelligence',3))
    g._command(SaveBuildPreset('Guard'));a=g.presets.records[-1]
    g._command(LearnSkill('summon_spirit'));g._command(EquipSkill('summon_spirit',1))
    g._command(SaveBuildPreset('Spirit'));b=g.presets.records[-1]
    m=summon(g,'summon_spirit');m.actor.hp=7;g.player.hp=13
    def state():
        return (active(g),g.player.hp,g.player.stats.resource,g.paragon.view(),
                tuple(g.minions.views(g)),g.minions.order,g.minions.focus,
                dict(g.navigator.routes),g.rng.getstate(),tuple(g.items.ground))
    before=state();events=g.events.views()
    preview=preview_preset(g.snapshot(),a.id)
    assert preview.valid and state()==before and events==g.events.views()
    g._command(SaveBuildPreset('Spirit copy'));assert state()==before
    g.presets.persist=lambda:False
    g._command(ApplyBuildPreset(a.id));assert state()==before
    assert g.events.views()[-1].type=='preset_rejected'
    g.presets.persist=lambda:True
    paragon=g.paragon.view()
    g._command(ApplyBuildPreset(a.id))
    assert not g.minions.owned and m.actor.id not in g.navigator.routes
    assert g.player.stats.derived==preview.after and g.paragon.view()==paragon
    assert g.player.hp==13 and not g.minions.owned
    g._command(ApplyBuildPreset(b.id));assert not g.minions.owned
    # A successful build application never restores transient actors.
    assert g.skills.slots==list(b.skill_slots) and g.paragon.view()==paragon


@pytest.mark.parametrize('boundary',['normal','overflow','post_cap','paragon_cap'])
def test_minion_reward_arithmetic_through_authoritative_death(boundary):
    from scriptfall.game.dungeon.generation import MonsterPlacement
    from scriptfall.game.monsters.spawning import spawn_monster
    from scriptfall.game.monsters.definitions import MONSTERS
    from scriptfall.game.progression import XP_TABLE
    from scriptfall.game.paragon import Paragon, XP_TABLE as PARAGON_XP
    from scriptfall.game.difficulty import xp_reward
    g=game(39 if boundary=='overflow' else 1 if boundary=='normal' else 40,True)
    if boundary=='overflow':g.progression.xp=XP_TABLE[-1]-1
    if boundary=='paragon_cap':g.paragon.grant(sum(PARAGON_XP))
    g.world.enter(123,g.dungeon_config,1)
    g.player.x,g.player.y=g.world.terrain.center(g.world.layout.start)
    g.world.discover((g.player.x,g.player.y));g.enemies=[]
    m=summon(g)
    enemy=spawn_monster(1000,MonsterPlacement('skeleton',g.world.terrain.cell(m.actor.x,m.actor.y),-1,level=1,tier=1),g.world.terrain)
    g.enemies=[enemy]
    amount=xp_reward(MONSTERS['skeleton'].xp,1,1,False)
    event=apply_damage(DamageRequest(m.actor.id,enemy.id,DamageType.PHYSICAL,99999,0),m.actor,enemy,g.rng)
    g._record_damage(event)
    if boundary=='normal':assert g.progression.xp==amount and g.paragon.level==0 and g.paragon.xp==0
    else:
        expected=Paragon(20) if boundary=='paragon_cap' else Paragon()
        expected.grant(amount-1 if boundary=='overflow' else amount)
        assert g.progression.level==40 and g.progression.xp==0 and g.paragon.view()==expected.view()
    before=(g.progression.view(),g.paragon.view(),tuple(g.items.ground.values()),g.items._next_ground_id)
    g._record_damage(event)
    assert before==(g.progression.view(),g.paragon.view(),tuple(g.items.ground.values()),g.items._next_ground_id)
    assert len(g._rewarded_monsters)==1 and len(g._processed_deaths)==1


def test_summoner_fresh_process_continue_and_character_switch(tmp_path):
    import json, subprocess, sys
    from scriptfall.game.commands import AllocateAttribute
    path=tmp_path/'continue.db'
    app=Application.open(path,class_id='summoner',new=True,log=lambda _:None)
    g=app.simulation;g.grant_xp(240,'initialized level-three fixture')
    g._command(AllocateAttribute('intelligence',2))
    g._command(LearnSkill('summon_spirit'));g._command(EquipSkill('summon_spirit',2))
    g._command(SaveBuildPreset('Mixed'));summon(g)
    id=g.character_id
    assert app.close()
    code="""import sys,json
from scriptfall.application import Application
a=Application.open(sys.argv[1],character_id=sys.argv[2],log=lambda _:None)
g=a.simulation
print(json.dumps(dict(level=g.progression.level,allocations=g.attributes.allocations,slots=g.skills.slots,presets=len(g.presets.records),minions=len(g.minions.owned))))
a.close()
"""
    result=json.loads(subprocess.check_output([sys.executable,'-c',code,str(path),id],text=True))
    assert result==dict(level=3,allocations=[['strength',0],['dexterity',0],['intelligence',2]],slots=['spirit_bolt','summon_guard','summon_spirit',None],presets=1,minions=0)
    other=Application.open(path,class_id='warrior',new=True,log=lambda _:None)
    assert other.simulation.class_definition.id=='warrior' and not other.simulation.minions.owned
    assert other.close()
    old=Application.open(path,character_id=id,log=lambda _:None)
    assert old.simulation.class_definition.id=='summoner' and not old.simulation.minions.owned
    assert old.close()


def test_real_return_death_and_paid_replacement():
    from scriptfall.game.commands import EnterDungeon, ExitDungeon
    g=game(3,True)
    entrance=next(o for o in g.world.object_views() if o.kind=='entrance')
    g.player.x,g.player.y=entrance.position;g._command(EnterDungeon(tier=1,seed=123))
    m=summon(g);before=(g.progression.view(),g.paragon.view(),g.world.failed_run_number)
    m.actor.hp=0;g.minions.reconcile(g)
    replacement=summon_after_wait(g)
    assert replacement.actor.id!=m.actor.id and g.player.stats.resource==76
    assert before==(g.progression.view(),g.paragon.view(),g.world.failed_run_number)
    portal=next(o for o in g.world.objects.values() if o.kind=='exit')
    portal.state='active'  # Initialized completed-run fixture, not a natural kill.
    g.player.x,g.player.y=g.world.terrain.center(portal.cell)
    g._command(ExitDungeon())
    assert g.world.kind=='town' and g.world.completed_runs==1
    assert not g.minions.owned and replacement.actor.id not in g.navigator.routes
    entrance=next(o for o in g.world.object_views() if o.kind=='entrance')
    g.player.x,g.player.y=entrance.position;g._command(EnterDungeon(tier=1,seed=124))
    summon_after_wait(g);g.player.hp=0;g._record_player_death()
    assert not g.minions.owned
    assert any(e.type=='run_failed' for e in g.events.views())
    g.recover_from_death()
    assert g.world.failed_run_number
    assert any(e.type=='player_died' for e in g.events.views())
