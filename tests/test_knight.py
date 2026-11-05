"""F8 directional defenses through shared commands; disposable persistence only."""
from dataclasses import FrozenInstanceError, replace
from math import cos, sin, radians
from random import Random
from unittest.mock import patch
import pytest
from scriptfall.application import Application
from scriptfall.game.simulation import Simulation
from scriptfall.game.progression import Progression
from scriptfall.game.models import Entity
from scriptfall.game.stats import CharacterStats, Stats, StatModifier
from scriptfall.game.skills import DamageType, rank_point_cost
from scriptfall.game.commands import (CastSkill, LearnSkill, EquipSkill, UnequipSkill,
    UpgradeSkill, SaveBuildPreset, ApplyBuildPreset, RespecSkills, Move, Attack)
from scriptfall.game.combat.damage import DamageRequest, calculate_damage
from scriptfall.game.combat.effects import advance_effects
from scriptfall.game.combat.actions import prepare_skill
from scriptfall.scripting.api import PlayerAPI


def arena(level=40):
    g=Simulation('knight', seed=7, start='town', progression=Progression(level))
    g.world.visible=lambda *args: True
    g.enemies=[Entity(1,'Threat',g.player.x+16,g.player.y,CharacterStats(Stats(max_health=10000,attack_power=20,critical_chance=0,movement_speed=0)))]
    return g


def cast(g,skill='shield_guard',**kw):
    g._command(CastSkill(skill, **({'direction':(1,0)} if skill=='shield_guard' and not kw else kw)))


def learn(g,s,slot):
    g._command(LearnSkill(s));g._command(EquipSkill(s,slot))


def effect(g,s='shield_guard'):
    return next(e for e in g.player.effects if e.id==s)


def test_fresh_creation_save_reload_character_isolation(tmp_path):
    p=tmp_path/'knight.db'
    a=Application.open(p,class_id='knight',new=True)
    g=a.simulation;identity=g.character_id
    assert g.skills.ranks=={'knight_strike':1,'shield_guard':1}
    assert g.skills.slots==['knight_strike','shield_guard',None,None]
    assert g.skills.skill_points==2
    assert g.class_definition.resource_name=='Resolve'
    assert (g.player.stats.derived.max_resource,g.player.stats.derived.resource_regeneration)==(60,3)
    cast(g);assert effect(g).remaining>0
    assert a.save();a.close();assert not g.player.effects
    b=Application.open(p,character_id=identity);assert not b.simulation.player.effects
    assert b.simulation.skills.ranks==g.skills.ranks;b.close()
    other=Application.open(p,new=True,class_id='warrior');assert other.simulation.character_id!=identity
    assert 'shield_guard' not in other.simulation.skills.catalog;other.close()


@pytest.mark.parametrize('angle,guarded',[(0,True),(59.9,True),(60,True),(60.1,False),(90,False),(180,False),(-60,True)])
def test_frontal_contract_and_committed_direction(angle,guarded):
    g=arena();cast(g);g.player.stats.resource=0
    e=g.enemies[0];e.x=g.player.x+16*cos(radians(angle));e.y=g.player.y+16*sin(radians(angle))
    expected=calculate_damage(DamageRequest(e.id,0,DamageType.PHYSICAL,0),e.stats.derived,g.player.stats.derived,Random(7))
    hit=g.enemy_damage(e,DamageType.PHYSICAL)
    assert hit.amount==pytest.approx(expected.amount*(.5 if guarded else 1))
    assert (g.player.stats.resource>0)==guarded
    assert effect(g).direction==(1,0)


@pytest.mark.parametrize('mode',['fire','cold','lightning','poison','ground','hidden','zero','unknown','coincident'])
def test_ineligible_sources(mode):
    g=arena();cast(g);g.player.stats.resource=0;e=g.enemies[0]
    dtype=DamageType(mode) if mode in ('fire','cold','lightning','poison') else DamageType.PHYSICAL
    if mode=='hidden':g.world.visible=lambda *a:False
    if mode=='zero':e.stats=CharacterStats(Stats(attack_power=0,critical_chance=0))
    if mode=='unknown':g.enemies=[]
    if mode=='coincident':e.x,e.y=g.player.x,g.player.y
    g.enemy_damage(e,dtype,direct=mode!='ground')
    assert g.player.stats.resource==0
    assert effect(g).resolve_generated==0
    assert not g.events.count('knight_guarded')


def test_one_calculation_rng_no_retaliation_and_window_budget():
    g=arena();cast(g);g.player.stats.resource=0;e=g.enemies[0]
    with patch('scriptfall.game.combat.damage.calculate_damage',wraps=calculate_damage) as calculation:
        for _ in range(5):g.enemy_damage(e,DamageType.PHYSICAL)
        assert calculation.call_count==5
    rng=Random(7)
    for _ in range(5):rng.random()
    assert g.rng.getstate()==rng.getstate()
    assert e.hp==e.max_hp and g.events.count('knight_guarded')==5
    assert effect(g).resolve_generated==18 and g.player.stats.resource==18
    before=g.player.stats.resource
    for _ in range(10):g.snapshot()
    assert g.player.stats.resource==before


def test_health_payment_reads_and_resource_clamp():
    g=arena();cast(g);g.player.stats.resource=0
    g.player.hp-=10
    assert g.player.stats.resource==0
    g.player.stats.resource=g.player.stats.derived.max_resource-1;g.enemy_damage(g.enemies[0],DamageType.PHYSICAL)
    assert g.player.stats.resource==g.player.stats.derived.max_resource
    g.player.stats.resource=0;advance_effects(g.player,2)
    g.tick();assert g.player.stats.resource>0
    g._command(Attack(1));g.tick();assert g.enemies[0].hp<g.enemies[0].max_hp


@pytest.mark.parametrize('reason',['direction','cooldown','unequipped','resource','range','dead'])
def test_rejected_cast_preserves_state(reason):
    g=arena();skill='shield_guard';kw={'direction':(0,0)}
    if reason=='cooldown':g.skills.cooldowns[skill]=1;kw={'direction':(1,0)}
    if reason=='unequipped':g.skills.set_board(g.skills.board.remove('shield_guard'));kw={'direction':(1,0)}
    if reason in ('resource','range'):
        learn(g,'judgment',2);skill='judgment';kw={'target_id':1}
        if reason=='resource':g.player.stats.resource=0
        else:g.enemies[0].x=g.player.x+100
    if reason=='dead':g.player.hp=0;kw={'direction':(1,0)}
    before=(g.player.stats.resource,dict(g.skills.cooldowns),list(g.player.effects),g.rng.getstate())
    cast(g,skill,**kw)
    assert before==(g.player.stats.resource,g.skills.cooldowns,g.player.effects,g.rng.getstate())


def test_guard_target_cast_movement_and_immutable_public_facts():
    g=arena();cast(g,target_id=1)
    api=PlayerAPI(g.snapshot,g.commands.submit)
    v=api.effects()[0]
    with pytest.raises(FrozenInstanceError):v.direction=(0,1)
    y=g.player.y
    g._command(Move(0,1));g.tick()
    assert g.player.y>y and g.player.y<=y+g.player.speed/60*.5+1e-6
    assert effect(g).direction==(1,0)
    assert v.remaining>effect(g).remaining


@pytest.mark.parametrize('magnitude', [5e-324, 1.7e308])
def test_shield_guard_keeps_a_unit_facing_vector(magnitude):
    game = arena()
    cast(game, direction=(magnitude, magnitude))
    assert effect(game).direction == pytest.approx((2 ** -0.5, 2 ** -0.5))


@pytest.mark.parametrize('rank',[1,5,6,10])
@pytest.mark.parametrize('haste',[1,10,1000])
def test_rank_preview_effect_duration_cooldown_and_budget(rank,haste):
    g=arena();learn(g,'sanctuary',2)
    for s in ('shield_guard','sanctuary'):
        for _ in range(rank-1):g._command(UpgradeSkill(s))
    g.player.stats.set_equipment_modifiers((StatModifier('attack_speed',flat=haste-1),StatModifier('cooldown_reduction',flat=.75)))
    for s,field,cap in [('shield_guard','guard_duration',2),('sanctuary','zone_duration',4)]:
        prepared=prepare_skill(g.skills.definition(s),g.player,g.skills,g.powers,g.sets)
        view=next(v for v in g.snapshot().skill_catalog if v.id==s)
        assert view.effective_definition==prepared
        cast(g,s)
        assert effect(g,s).remaining==getattr(prepared,field)
        assert effect(g,s).remaining<=cap
        assert effect(g,s).remaining<=g.skills.cooldowns[s]*.6+1e-12
    g.skills.validate_build()
    assert sum(rank_point_cost(r) for r in range(2,11))==18


def test_sanctuary_position_replacement_stacking_and_passive():
    g=arena();learn(g,'sanctuary',2);learn(g,'steadfast',3);cast(g,'sanctuary')
    g.sync_effect_stats();armor=g.player.stats.derived.armor
    assert armor==30.5
    g.skills.cooldowns['sanctuary']=0;cast(g,'sanctuary')
    assert len([e for e in g.player.effects if e.id=='sanctuary'])==1
    cast(g);g.player.stats.resource=0
    expected=20*100/(100+armor)
    assert g.enemy_damage(g.enemies[0],DamageType.PHYSICAL).amount==pytest.approx(expected*.4)
    position=effect(g,'sanctuary').position
    g.player.x+=33;g.sync_effect_stats();assert g.player.stats.derived.armor==27.5
    assert effect(g,'sanctuary').position==position
    advance_effects(g.player,5);g.sync_effect_stats();assert not g.player.effects


def test_presets_save_only_success_and_failure_keep_effects_and_cooldowns():
    g=arena();cast(g);g.player.stats.resource=10
    g._command(SaveBuildPreset('A'));p=g.presets.records[0]
    state=(replace(effect(g)),dict(g.skills.cooldowns),g.player.stats.resource)
    g._command(ApplyBuildPreset(p.id))
    assert state==(effect(g),g.skills.cooldowns,g.player.stats.resource)
    g.skills.persist=lambda:False
    g._command(UnequipSkill(1));assert 'shield_guard' in g.skills.slots and effect(g)==state[0]
    g.presets.records=(replace(p,gem_layout=None,skill_slots=('knight_strike',None,None,None)),)
    g.presets.persist=lambda:False
    before=(list(g.skills.slots),g.player.stats.derived,g.player.hp,g.player.stats.resource,replace(effect(g)))
    g._command(ApplyBuildPreset(p.id));assert before==(g.skills.slots,g.player.stats.derived,g.player.hp,g.player.stats.resource,effect(g))
    g.presets.persist=lambda:True;g._command(ApplyBuildPreset(p.id))
    assert not g.player.effects and g.skills.cooldowns==state[1] and g.player.stats.resource==10
    g.presets.records=(p,);g._command(ApplyBuildPreset(p.id));assert not g.player.effects


def test_passives_efficiency_and_attributes_paragon():
    from scriptfall.game.attributes import allocation_modifiers
    g=arena();learn(g,'judgment',2);learn(g,'resolve_discipline',3)
    for _ in range(9):g._command(UpgradeSkill('resolve_discipline'))
    d=prepare_skill(g.skills.definition('judgment'),g.player,g.skills)
    assert d.resource_cost==pytest.approx(24*.7)
    mods=allocation_modifiers('knight',(('strength',10),('dexterity',0),('intelligence',0)))
    g.player.stats.set_allocation_modifiers(mods)
    assert g.player.stats.derived.armor==30 and g.player.stats.derived.max_health>100
    mods=allocation_modifiers('knight',(('strength',0),('dexterity',0),('intelligence',10)))
    g.player.stats.set_allocation_modifiers(mods)
    assert g.player.stats.derived.max_resource==109 and g.player.stats.derived.resource_regeneration==4
    from scriptfall.game.paragon import Paragon
    g.paragon=Paragon(4,0,(("max_health",1),("armor",1),("max_resource",1),("resource_regeneration",1)))
    g.player.stats.set_paragon_modifiers(g.paragon.modifiers())
    assert g.player.stats.derived.max_resource==111
    assert g.player.stats.derived.resource_regeneration==pytest.approx(4.2)
    assert g.skills.skill_points==60


def test_manual_python_cast_parity():
    a,b=arena(),arena();cast(a)
    api=PlayerAPI(b.snapshot,b.commands.submit);api.cast('shield_guard',direction=(1,0))
    for cmd in b.commands.drain():b._command(cmd)
    assert a.player.effects==b.player.effects and a.skills.cooldowns==b.skills.cooldowns
    assert a.enemy_damage(a.enemies[0],DamageType.PHYSICAL)==b.enemy_damage(b.enemies[0],DamageType.PHYSICAL)


def test_death_and_navigation_cleanup_no_reward_from_guard():
    g=arena();cast(g);xp=g.progression.xp
    g.enemy_damage(g.enemies[0],DamageType.PHYSICAL)
    assert g.progression.xp==xp and not g.events.count('enemy_died')
    g.player.hp=1;g.enemy_damage(g.enemies[0],DamageType.PHYSICAL)
    assert not g.player.effects
    g=arena();cast(g);g.reset_mechanics();assert not g.player.effects


def test_town_map_transition_clears_instances():
    from scriptfall.game.commands import EnterDungeon
    g=Simulation('knight',start='town');cast(g)
    entrance=next(o for o in g.world.object_views() if o.kind=='entrance')
    g.player.x,g.player.y=entrance.position;g._command(EnterDungeon(tier=1))
    assert g.world.kind=='dungeon' and not g.player.effects
    cast(g);g.player.hp=0;g.recover_from_death()
    assert g.world.kind=='town' and not g.player.effects


def test_dot_death_cancels_defenses():
    from scriptfall.game.combat.effects import StatusEffect
    g=arena();cast(g);g.player.hp=1
    g.player.effects.append(StatusEffect('burn',1,1,1,1,tick_interval=1,tick_remaining=.001,tick_damage=100))
    g.tick()
    assert g.player.hp==0
    assert not any(e.id in ('shield_guard','sanctuary') for e in g.player.effects)


def test_build_reset_failure_and_success_cancel_only_removed_skill():
    g=arena();learn(g,'sanctuary',2);cast(g);cast(g,'sanctuary')
    state=tuple(replace(e) for e in g.player.effects);cooldowns=dict(g.skills.cooldowns)
    g.skills.persist=lambda:False;g._command(RespecSkills())
    assert tuple(g.player.effects)==state and g.skills.cooldowns==cooldowns
    g.skills.persist=lambda:True;g._command(RespecSkills())
    assert [e.id for e in g.player.effects]==['shield_guard']
    assert effect(g)==state[0] and g.skills.cooldowns==cooldowns


def test_successful_kill_rewards_once_and_guard_never_advances_purge():
    from scriptfall.game.commands import EnterDungeon
    g=Simulation('knight',start='town')
    entrance=next(o for o in g.world.object_views() if o.kind=='entrance')
    g.player.x,g.player.y=entrance.position;g._command(EnterDungeon(seed=1,tier=1))
    e=next(e for e in g.enemies if not e.is_boss)
    g.player.x,g.player.y=e.x-10,e.y;g.world.discover((g.player.x,g.player.y))
    cast(g);xp=g.progression.xp
    g.enemy_damage(e,DamageType.PHYSICAL)
    assert g.progression.xp==xp
    e.hp=1;g._command(CastSkill('knight_strike',target_id=e.id))
    assert g.events.count('enemy_died')==1 and g.progression.xp>xp
    after=(g.progression.xp,len(g.items.ground))
    g._record_damage(g.damage_events[-1])
    assert (g.progression.xp,len(g.items.ground))==after


def test_persisted_preset_a_b_a_failed_transaction_pending_save(tmp_path):
    a=Application.open(tmp_path/'x.db',class_id='knight',new=True)
    g=a.simulation
    g.progression=Progression(5);g.skills.level=5;g.skills.skill_points=10
    g.player.stats.set_level_modifiers(g.progression.growth('knight'))
    learn(g,'sanctuary',2);learn(g,'judgment',3)
    g._command(SaveBuildPreset('A'));pa=g.presets.records[0]
    g._command(UnequipSkill(1));g._command(SaveBuildPreset('B'));pb=g.presets.records[1]
    g._command(ApplyBuildPreset(pa.id));cast(g);cast(g,'sanctuary')
    a._observe();a._revision+=1
    previous_pending=a.pending_save
    before=(list(g.skills.slots),g.player.hp,g.player.stats.resource,dict(g.skills.cooldowns),tuple(replace(e) for e in g.player.effects))
    with patch.object(a.repository,'save',side_effect=RuntimeError('isolated injected failure')):
        g._command(ApplyBuildPreset(pb.id))
    assert previous_pending and a.pending_save
    assert before==(g.skills.slots,g.player.hp,g.player.stats.resource,g.skills.cooldowns,tuple(g.player.effects))
    g._command(ApplyBuildPreset(pb.id));assert not any(e.id=='shield_guard' for e in g.player.effects)
    g._command(ApplyBuildPreset(pa.id));assert not any(e.id=='shield_guard' for e in g.player.effects)
    identity=g.character_id;assert a.save();a.close()
    b=Application.open(tmp_path/'x.db',character_id=identity)
    assert len(b.simulation.presets.records)==2 and not b.simulation.player.effects
    assert b.simulation.skills.ranks==g.skills.ranks;b.close()


def test_knight_rendering_coverage_and_asset_discovery(monkeypatch):
    import pygame
    from scriptfall.ui.presentation import Presentation
    from scriptfall.ui.world import draw_world
    monkeypatch.setenv('SDL_VIDEODRIVER','dummy');pygame.display.init();pygame.font.init()
    pygame.display.set_mode((360,210))
    g=arena();learn(g,'sanctuary',2);cast(g);cast(g,'sanctuary')
    state=g.snapshot();scene=Presentation(audio=False);scene.update(state)
    assert scene.actor_sprite(state.player,state).get_width()>0
    draw_world(pygame.Surface((360,210)),state,pygame.font.Font(None,12),scene)
    assert scene.assets.sprite('icon_shield_guard').get_width()>0
    pygame.display.quit()


def test_sanctuary_final_build_preset_and_rank_previews_match_action():
    from scriptfall.game.presets import preview_preset
    g=arena();learn(g,'sanctuary',2);learn(g,'steadfast',3);cast(g,'sanctuary')
    state=g.snapshot();view=next(v for v in state.skill_catalog if v.id=='steadfast')
    g._command(UpgradeSkill('steadfast'))
    assert g.player.stats.derived==view.next_effective_stats
    g._command(SaveBuildPreset('stance'));p=g.presets.records[0]
    g._command(UnequipSkill(3))
    preview=preview_preset(g.snapshot(),p.id)
    g._command(ApplyBuildPreset(p.id))
    assert preview.after==g.player.stats.derived
    g.presets.records=(replace(p,gem_layout=None,skill_slots=('knight_strike','shield_guard',None,'steadfast')),)
    preview=preview_preset(g.snapshot(),p.id);g._command(ApplyBuildPreset(p.id))
    assert preview.after==g.player.stats.derived and not g.player.effects


def test_restart_failure_preserves_and_success_cleans_old_runtime(tmp_path):
    from scriptfall.persistence import PersistenceError
    a=Application.open(tmp_path/'restart.db',class_id='knight',new=True)
    g=a.simulation;cast(g);before=replace(effect(g))
    with patch.object(a.repository,'save',side_effect=PersistenceError('isolated failure')):
        with pytest.raises(PersistenceError):a.restart()
    assert effect(g)==before and a.simulation is g
    a.restart();assert not g.player.effects and not a.simulation.player.effects
    a.close()
