"""Universal action authority, timing, category and ownership regressions."""
from dataclasses import FrozenInstanceError
from math import hypot
import pytest
from scriptfall.game.commands import (Evade, Move, Attack, CastSkill, CommandQueue,
    EnterDungeon, ExitDungeon, ResetAttributes, ResetParagon, SaveBuildPreset, ApplyBuildPreset)
from scriptfall.game.simulation import Simulation
from scriptfall.game.evade import DISTANCE
from scriptfall.game.skills import DamageType
from scriptfall.game.combat.effects import StatusEffect
from scriptfall.game.dungeon.maps import TileMap, Tile
from scriptfall.game.classes import CLASSES
from scriptfall.scripting.api import PlayerAPI


def arena(class_id='warrior'):
    g = Simulation(class_id)
    g.enemies[:] = g.enemies[:1]
    g.enemies[0].x, g.enemies[0].y = g.player.x+12, g.player.y
    g.enemies[0].reach = 100
    return g


@pytest.mark.parametrize('class_id', CLASSES)
def test_universal_full_pool_no_skill_slot(class_id):
    g = arena(class_id)
    slots = tuple(g.skills.slots)
    g._command(Evade(1, 0))
    assert g.evade.charges == 1 and g.evade.active
    assert tuple(g.skills.slots) == slots and len(slots) == 4
    assert not any('evade' in k for k in g.skills.cooldowns)


@pytest.mark.parametrize('direction', [(1,0),(-1,0),(0,1),(0,-1),(1,1),(100,-100),(1.7e308,1.7e308),(1e-300,1e-300)])
def test_normalized_cardinal_diagonal(direction):
    g=arena(); before=(g.player.x,g.player.y)
    g._command(Evade(*direction))
    assert hypot(g.player.x-before[0],g.player.y-before[1]) == pytest.approx(DISTANCE)
    assert g.evade.charges == 1


@pytest.mark.parametrize('direction', [(0,0),(float('nan'),1),(float('inf'),1)])
def test_invalid_direction_no_cost(direction):
    g=arena(); before=(g.player.x,g.player.y)
    g._command(Evade(*direction))
    assert g.evade.charges == 2 and not g.evade.active
    assert before == (g.player.x,g.player.y)


@pytest.mark.parametrize('value', ['x',True,None])
def test_transport_shape(value):
    with pytest.raises(TypeError): CommandQueue().submit(Evade(value,1))


def test_sequential_recharge_exact_boundaries_and_zero_no_spam():
    g=arena(); g._command(Evade(1,0)); g.evade.advance(.2)
    g._command(Evade(1,0)); g.evade.advance(.2)
    assert g.evade.charges == 0
    before=(g.player.x,g.player.y)
    for _ in range(100): g._command(Evade(1,0))
    assert g.evade.status == 'no charges' and before==(g.player.x,g.player.y)
    assert g.events.count('evade_rejected') == 1
    g.evade.advance(3.59999); assert g.evade.charges == 0
    g.evade.advance(.00001); assert g.evade.charges == 1
    assert g.evade.recharge == pytest.approx(4)
    g.evade.advance(3.99999); assert g.evade.charges == 1
    g.evade.advance(.00001); assert g.evade.charges == 2 and g.evade.recharge == 0


def test_simulation_recharge_and_window_at_fixed_tick_boundary():
    g=arena(); g.enemies.clear(); g.commands.submit(Evade(1,0)); g.tick()
    for _ in range(11): g.tick()
    assert g.evade.active
    g.tick(); assert not g.evade.active
    for _ in range(228): g.tick()
    assert g.evade.charges == 2


@pytest.mark.parametrize('elapsed,dodged',[(0,True),(.19999,True),(.2,False),(.20001,False)])
def test_start_inclusive_end_exclusive(elapsed,dodged):
    g=arena(); enemy=g.enemies[0]; hp=g.player.hp
    g._command(Evade(1,0)); g.evade.advance(elapsed)
    event=g.enemy_damage(enemy,DamageType.PHYSICAL)
    assert event.dodged is dodged
    assert (g.player.hp == hp) is dodged


def test_before_start_not_retroactive_two_hits_no_cost_per_hit():
    g=arena(); enemy=g.enemies[0]
    first=g.enemy_damage(enemy,DamageType.PHYSICAL); hp=g.player.hp
    g._command(Evade(1,0))
    for _ in range(2): assert g.enemy_damage(enemy,DamageType.FIRE).dodged
    assert first.amount>0 and g.player.hp==hp and g.evade.charges==1
    assert g.events.count('evade_dodged')==2 and len(g.damage_events)==1


def test_same_tick_evade_precedes_enemy_hit_and_consumes_enemy_attack():
    g=arena(); enemy=g.enemies[0]; hp=g.player.hp
    g.commands.submit(Evade(1,0)); g.tick()
    assert g.player.hp==hp and g.events.count('evade_dodged')==1
    assert enemy.cooldown>0


@pytest.mark.parametrize('category', ['hazard','invalid','dead_source','self'])
def test_excluded_sources_and_ground_hazard(category):
    g=arena(); enemy=g.enemies[0];g._command(Evade(1,0));hp=g.player.hp
    if category=='invalid': g.enemies.clear()
    if category=='dead_source': enemy.hp=0
    if category=='self': enemy=g.player
    event=g.enemy_damage(enemy,DamageType.FIRE,direct=category!='hazard')
    assert not event.dodged and g.player.hp<hp


def test_dot_and_scripted_costs_remain_live():
    g=arena();g.enemies.clear();g._command(Evade(1,0));hp=g.player.hp
    g.player.effects.append(StatusEffect('poison',1,1,1,1,tick_interval=.1,tick_remaining=.1,tick_damage=10))
    g.tick(.1)
    assert g.player.hp<hp and g.events.count('evade_dodged')==0
    hp=g.player.hp;g.player.hp-=5  # world-event/scripted changes use ordinary direct health mutation
    assert g.player.hp==hp-5 and g.evade.active


def terrain_arena():
    g=arena();g.enemies.clear()
    tiles=tuple(tuple(Tile.WALL if x in (0,4,7) or y in (0,4) else Tile.FLOOR for x in range(8)) for y in range(5))
    g.world.terrain=TileMap(8,5,16,tiles)
    g.world.discovered={(x,y) for y in range(5) for x in range(8)}
    g.player.x,g.player.y=40,40
    return g


def test_sweep_wall_sliding_narrow_passage_and_blocked_destination():
    g=terrain_arena();g._command(Evade(1,0))
    assert 40<g.player.x<=61 and g.player.y==40 and g.evade.charges==1
    g.evade.advance(.2);g._command(Evade(1,0))
    assert g.evade.charges==1 and not g.evade.active
    g._command(Evade(1,-1));assert g.player.y<40 and g.player.x<=61
    assert g.world.terrain.can_stand(g.player.x,g.player.y,g.world.closed_doors)


def test_known_terrain_stops_sweep_before_fog_without_revealing_hidden_enemies():
    g=terrain_arena();g.world.discovered={(2,2)}
    # Discovery occurs only via the existing world routine after movement.
    g.world.discover=lambda pos: None
    g._command(Evade(1,0));assert g.player.x<48
    assert g.world.discovered=={(2,2)} and not g.snapshot().enemies


def test_map_boundary_partial_then_blocked():
    g=arena();g.player.x=g.width-10
    g._command(Evade(1,0));assert g.player.x==g.width-8 and g.evade.charges==1
    g.evade.advance(.2);g._command(Evade(1,0));assert g.evade.charges==1


def test_fixed_distance_ignores_haste_slow_and_reduction():
    from scriptfall.game.stats import StatModifier
    g=arena();g.player.effects.append(StatusEffect('slow',1,1,1,.1))
    g.player.stats.set_effect_modifiers((StatModifier('cooldown_reduction',flat=.5),StatModifier('movement_speed',percent=1)))
    before=g.player.x;g._command(Evade(1,0))
    assert g.player.x-before==40 and g.evade.recharge==4


def test_movement_attack_and_instant_cast_allowed_without_refund():
    g=arena();g._command(Move(1,0));g._command(Attack(g.enemies[0].id))
    g._cast(CastSkill('slash',target_id=g.enemies[0].id));cooldowns=dict(g.skills.cooldowns)
    g._command(Evade(1,0))
    assert g.evade.charges==1 and g._target is None and g._direction==(0,0)
    assert g.skills.cooldowns==cooldowns
    g._command(Move(0,1));assert g._direction==(0,1) # later explicit movement may resume


def test_knight_guard_no_resolve_or_guard_procs():
    g=arena('knight');enemy=g.enemies[0]
    g._cast(CastSkill('shield_guard',direction=(1,0)))
    guard=next(e for e in g.player.effects if e.id=='shield_guard');resource=g.player.stats.resource
    g._command(Evade(1,0));g.enemy_damage(enemy,DamageType.PHYSICAL)
    assert guard in g.player.effects and guard.resolve_generated==0
    assert g.player.stats.resource==resource and g.events.count('knight_guarded')==0


def test_counter_not_consumed_triggered_or_resource_generated():
    g=arena('martial_artist');enemy=g.enemies[0]
    effect=StatusEffect('counter_ready',1,0,1,1);g.player.effects.append(effect)
    resource=g.player.stats.resource;hp=enemy.hp
    g._command(Evade(1,0));g.enemy_damage(enemy,DamageType.PHYSICAL)
    assert effect in g.player.effects and enemy.hp==hp and g.player.stats.resource==resource
    assert g.events.count('counter_triggered')==0


def test_berserk_persists_and_drawback_returns_after_window():
    g=arena('barbarian');g.player.effects.append(StatusEffect('berserk',5,0,5,1))
    g._command(Evade(1,0));enemy=g.enemies[0];g.enemy_damage(enemy,DamageType.PHYSICAL)
    assert any(e.id=='berserk' for e in g.player.effects)
    g.evade.advance(.2);state=g.rng.getstate();event=g.enemy_damage(enemy,DamageType.PHYSICAL)
    g.player.effects.clear();g.rng.setstate(state);plain=g.enemy_damage(enemy,DamageType.PHYSICAL)
    assert event.amount==pytest.approx(plain.amount*1.2)


def test_assassin_mark_preserved_and_not_measured_step():
    g=arena('assassin');g._cast(CastSkill('patient_mark',target_id=g.enemies[0].id))
    mark=g.skills.mechanics.mark;cooldowns=dict(g.skills.cooldowns)
    g._command(Evade(1,0))
    assert g.skills.mechanics.mark is mark and g.skills.cooldowns==cooldowns
    assert g.events.count('skill_cast')==1


def test_summoner_ownership_and_enemy_brains_survive():
    g=arena('summoner');marker=object();g.ai.brains[123]=marker
    # No global navigation cleanup: that also clears minions/brains.
    g._cast(CastSkill('summon_guard'))
    assert g.minions.owned
    owned=list(g.minions.owned);order=g.minions.order
    positions=[(m.actor.x,m.actor.y) for m in owned]
    g._command(Evade(1,0))
    assert g.ai.brains[123] is marker and g.minions.owned==owned and g.minions.order==order
    assert [(m.actor.x,m.actor.y) for m in owned]==positions


def test_elite_hit_effects_are_suppressed():
    from scriptfall.game.monsters.elite import on_hit
    g=arena();enemy=g.enemies[0];enemy.elite_modifiers=('frozen','vampiric')
    hp=g.player.hp;g._command(Evade(1,0));event=g.enemy_damage(enemy,DamageType.PHYSICAL)
    on_hit(g,enemy,event)
    assert g.player.hp==hp and not g.player.effects


def test_dead_attempt_and_cleanup_never_refill():
    g=arena();g._command(Evade(1,0));g.player.hp=0;g._command(Evade(1,0))
    g._record_player_death();assert not g.evade.active and g.evade.charges==1
    g._record_player_death();assert g.evade.charges==1
    assert g.evade.status=='ready'


def test_town_recharge_build_resets_presets_never_refill():
    g=Simulation(start='town');g._command(Evade(1,0));g.evade.advance(.2)
    before=(g.evade.charges,g.evade.recharge)
    for cmd in (ResetAttributes(),ResetParagon(),SaveBuildPreset('fixture')):g._command(cmd)
    g._command(ApplyBuildPreset(g.presets.records[0].id))
    assert (g.evade.charges,g.evade.recharge)==before and not g.evade.active


def test_invalid_map_transition_clears_window_only():
    g=arena();g._command(Evade(1,0));before=(g.evade.charges,g.evade.recharge)
    g._command(ExitDungeon());assert not g.evade.active
    assert (g.evade.charges,g.evade.recharge)==before


def test_manual_python_parity_immutable_and_no_prediction():
    from scriptfall.ui.input import ManualCombat
    from scriptfall.game.commands import Move
    g=arena();api=PlayerAPI(g.snapshot,g.commands.submit)
    manual = ManualCombat()
    manual.update_movement(Move(3, -4))
    api.evade(manual.move_direction);assert g.commands.drain()==(manual.evade(),)
    api.evade('east');assert g.commands.drain()==(Evade(1,0),)
    view=api.evade_state
    with pytest.raises(FrozenInstanceError):view.charges=50
    g._command(Evade(1,0));assert view.charges==2 and api.evade_state.charges==1
    assert not hasattr(api,'incoming_attack_prediction')


def test_hidden_source_redacted(monkeypatch):
    g=arena();g._command(Evade(1,0));monkeypatch.setattr(g.world,'visible',lambda *args:False)
    assert g.enemy_damage(g.enemies[0],DamageType.PHYSICAL).dodged
    fact=g.events.views()[-1];assert fact.source_id is None and not g.snapshot().enemies


def test_fresh_load_and_shutdown_with_isolated_data(tmp_path):
    from scriptfall.application import Application
    a=Application.open(tmp_path/'fixture.db',class_id='warrior',name='fixture',log=lambda _:None);g=a.simulation
    g._command(Evade(1,0));assert a.save();a.restart()
    assert not g.evade.active and g.evade.charges==1
    assert a.simulation.evade.charges==2 and not a.simulation.evade.active
    a.simulation._command(Evade(1,0));new=a.simulation;a.close()
    assert not new.evade.active and new.evade.charges==1
    b=Application.open(tmp_path/'fixture.db',log=lambda _:None);assert b.simulation.evade.charges==2;b.close()


def test_valid_enter_exit_transition_preserves_recharge():
    g=Simulation(start='town')
    portal=next(o for o in g.world.objects.values() if o.kind=='entrance')
    g.player.x,g.player.y=g.world.terrain.center(portal.cell)
    g._command(Evade(-1,0));g.player.x,g.player.y=g.world.terrain.center(portal.cell)
    before=(g.evade.charges,g.evade.recharge)
    g._command(EnterDungeon(seed=7))
    assert g.world.kind=='dungeon' and not g.evade.active
    assert (g.evade.charges,g.evade.recharge)==before
    exit=next(o for o in g.world.objects.values() if o.kind=='exit');exit.state='active'
    g.player.x,g.player.y=g.world.terrain.center(exit.cell)
    g.evade.window=.2;g._command(ExitDungeon())
    assert g.world.kind=='town' and not g.evade.active
    assert (g.evade.charges,g.evade.recharge)==before


def test_blood_altar_actual_hp_cost_not_avoided():
    from scriptfall.game.dungeon.events import choose_event
    from types import SimpleNamespace
    g=arena();g._command(Evade(1,0));hp=g.player.hp
    g.world.enter(7,g.dungeon_config)
    obj=SimpleNamespace(state='available',effect='blood_altar',id='fixture',name='fixture',kind='event',cell=g.world.terrain.cell(g.player.x,g.player.y))
    choose_event(g,obj,'accept')
    assert g.player.hp<hp and g.evade.active and g.events.count('evade_dodged')==0


def test_active_attempt_rejected_without_refresh():
    g=arena();g._command(Evade(1,0));g.evade.advance(.1)
    before=(g.evade.charges,g.evade.window,g.evade.recharge,g.player.x,g.player.y)
    g._command(Evade(1,0))
    assert before==(g.evade.charges,g.evade.window,g.evade.recharge,g.player.x,g.player.y)
    assert g.evade.status=='Evade already active'


def test_no_evade_direct_hit_exact_rng_and_damage_against_calculator():
    from random import Random
    from scriptfall.game.combat.damage import calculate_damage,DamageRequest
    g=arena();e=g.enemies[0];hp=g.player.hp;rng=Random();rng.setstate(g.rng.getstate())
    expected=calculate_damage(DamageRequest(e.id,0,DamageType.PHYSICAL,0,1),e.stats.derived,g.player.stats.derived,rng)
    event=g.enemy_damage(e,DamageType.PHYSICAL)
    assert event==expected and hp-g.player.hp==pytest.approx(expected.amount)
    assert g.rng.getstate()==rng.getstate()


def test_character_binding_switch_clears_old_window_without_refill():
    import scriptfall
    g=arena();scriptfall.bind(g);g._command(Evade(1,0))
    scriptfall.bind(g);assert g.evade.active
    new=arena('mage');scriptfall.bind(new)
    assert not g.evade.active and g.evade.charges==1 and new.evade.charges==2


def test_public_script_executes_same_domain_command(tmp_path):
    import scriptfall
    from scriptfall.scripting.runtime import ScriptRuntime
    g=arena();scriptfall.bind(g)
    path=tmp_path/'fixture.py';path.write_text('from scriptfall import player\ndef update():\n    player.evade((1, -1))\n')
    runtime=ScriptRuntime(path,g.logs.append);runtime.update()
    assert g.commands.pending()==(Evade(1,-1),)
    g.tick();assert g.evade.charges==1 and g.evade.active
    runtime.stop()


def test_training_reset_clears_window_without_charge_refill():
    g=Simulation(start='town');g._command(Evade(1,0));before=(g.evade.charges,g.evade.recharge)
    g.start_training();g.start_training()
    assert not g.evade.active and (g.evade.charges,g.evade.recharge)==before


def test_interact_portal_rejection_also_clears_window():
    from scriptfall.game.commands import Interact
    g=Simulation(start='town');g._command(Evade(1,0));before=(g.evade.charges,g.evade.recharge)
    portal=next(o for o in g.world.objects.values() if o.kind=='entrance')
    g.player.x,g.player.y=g.world.terrain.center((2,2))  # deliberately outside interaction range
    g._command(Interact(portal.id))
    assert g.world.kind=='town' and not g.evade.active
    assert (g.evade.charges,g.evade.recharge)==before
