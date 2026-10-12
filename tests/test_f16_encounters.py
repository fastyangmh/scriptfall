"""Bounded F16 encounter contracts on disposable deterministic combat state."""
from random import Random
from unittest.mock import patch

import pytest
from test_dungeon import arena, terrain, apis
from scriptfall.game.combat.actions import apply_damage
from scriptfall.game.combat.damage import DamageRequest
from scriptfall.game.combat.effects import advance_effects, StatusEffect
from scriptfall.game.dungeon.generation import DungeonGenerator, MonsterPlacement
from scriptfall.game.dungeon.world import WorldObject
from scriptfall.game.monsters.ai import Brain, GroundEffect
from scriptfall.game.monsters.definitions import ELITE_DEFINITIONS
from scriptfall.game.monsters.spawning import spawn_monster
from scriptfall.game.skills import DamageType

AFFIXES = ('volatile', 'warden', 'pursuer', 'arcane_zone')


def fixture(affixes=(), kind='skeleton', cls='warrior'):
    g = arena(cls)
    g.rng = Random(16)
    e = spawn_monster(101, MonsterPlacement(kind, (3, 2), 0, elite_modifiers=affixes), g.world.terrain)
    e.cooldown = 100
    g.enemies.append(e)
    g._enemy_id = e.id
    g.world.objects['exit'] = WorldObject('exit', 'exit', 'Exit', (6, 4), 'locked')
    b = Brain((e.x, e.y))
    g.ai.brains[e.id] = b
    return g, e, b


def step(g, n=1):
    for _ in range(n):
        for e in g.enemies:
            advance_effects(e, 1/60)
        g.ai.update(g, 1/60)


def kill(g, e, source=None):
    source = source or g.player
    event = apply_damage(DamageRequest(source.id, e.id, DamageType.PHYSICAL, 10000), source, e, g.rng)
    g._record_damage(event)
    return event


def test_assignment_seed_count_eligibility_and_plain_stats():
    assert set(AFFIXES) <= set(ELITE_DEFINITIONS)
    seen = set()
    for tier in (1, 3, 6):
        for seed in range(24):
            a = DungeonGenerator(seed, tier=tier).generate()
            assert a.monsters == DungeonGenerator(seed, tier=tier).generate().monsters
            for p in a.monsters:
                assert len(p.elite_modifiers) <= (2 if tier >= 6 else 1)
                assert len(p.elite_modifiers) == len(set(p.elite_modifiers))
                seen.update(p.elite_modifiers)
    assert set(AFFIXES) <= seen
    g, plain, _ = fixture()
    for id in AFFIXES:
        _, elite, _ = fixture((id,))
        assert plain.stats.derived == elite.stats.derived


@pytest.mark.parametrize('ids,kind', [(('volatile',)*2,'skeleton'), (AFFIXES,'skeleton'), (('pursuer',),'grave_warden')])
def test_reject_duplicate_unbounded_or_boss_affixes(ids, kind):
    with pytest.raises(ValueError, match='Invalid elite'):
        fixture(ids, kind)


def test_counter_kill_cancels_remaining_ordinary_hit_affixes():
    g,e,_=fixture(('fire_enchanted','frozen'),cls='martial_artist')
    e.hp=1
    e.cooldown=0
    g.player.effects.append(StatusEffect('counter_ready',2,0,2,1))
    step(g)
    assert e.hp==0 and g.events.count('counter_triggered')==1
    assert g.events.count('player_damaged')==1
    assert not any(effect.id=='elite_frozen' for effect in g.player.effects)


def test_living_vampiric_source_still_heals_from_a_lethal_hit():
    g,e,_=fixture(('vampiric',))
    e.hp=e.max_hp/2
    e.cooldown=0
    g.player.hp=1
    before=e.hp
    g._enemy_attack(e)
    assert g.player.hp==0
    expected=g.damage_events[-1].amount*ELITE_DEFINITIONS['vampiric'].life_steal
    assert e.hp==pytest.approx(before+expected)


def test_volatile_once_delayed_reward_and_no_brain_retention():
    g, e, b = fixture(('volatile',))
    g.player.x, g.player.y = e.x, e.y
    event = kill(g, e)
    xp, loot = g.progression.xp, tuple(g.items.ground)
    assert e.id not in g.ai.brains
    assert g.ai.ground_effects[e.id].source is not e
    assert apis(g)[1].hazards()[0].label == 'VOLATILE'
    g._record_damage(event)
    hp = g.player.hp
    step(g, 71)
    assert g.player.hp == hp
    step(g)
    assert g.player.hp < hp and not g.ai.ground_effects
    after = g.player.hp
    step(g, 120)
    assert g.player.hp == after
    assert (g.progression.xp, tuple(g.items.ground)) == (xp, loot)
    assert g.events.count('enemy_died') == 1
    g.enemies.clear(); step(g)
    assert not g.ai.brains and not g.navigator.routes


def test_volatile_survives_roster_removal_but_not_run_reset():
    g, e, _ = fixture(('volatile',))
    import gc
    import weakref
    original = weakref.ref(e)
    kill(g,e); g.enemies.clear(); del e
    gc.collect(); step(g,10)
    assert original() is None
    assert len(g.ai.ground_effects) == 1
    g.clear_navigation()
    assert not g.ai.ground_effects


def test_warden_warning_finite_mitigation_and_recovery():
    g,e,b = fixture(('warden',))
    b.warden_timer = 0
    step(g)
    assert e.effects[0].id == 'warden_warning'
    step(g,59)
    assert not any(x.id == 'warden_active' for x in e.effects)
    step(g)
    assert any(x.id == 'warden_active' for x in e.effects)
    e.hp = e.max_hp
    hit = apply_damage(DamageRequest(0,e.id,DamageType.PHYSICAL,4,0,can_crit=False),g.player,e,g.rng)
    assert hit.amount == 2
    step(g,120)
    assert not any(x.id == 'warden_active' for x in e.effects)
    hit = apply_damage(DamageRequest(0,e.id,DamageType.PHYSICAL,4,0,can_crit=False),g.player,e,g.rng)
    assert hit.amount == 4
    step(g,299)
    assert not any(x.id == 'warden_warning' for x in e.effects)
    step(g)
    assert any(x.id == 'warden_warning' for x in e.effects)
    kill(g,e)
    assert not e.effects


def test_pursuer_finite_speed_collision_retry_and_cleanup():
    g,e,b = fixture(('pursuer',))
    # Acquire before closing door: unchanged unreachable requests retain F15 retries.
    g.world.terrain = terrain(('########','#..D...#','########'))
    g.world.objects['door'] = WorldObject('door','door','Door',(3,1),'closed')
    e.x,e.y = g.world.terrain.center((2,1))
    g.player.x,g.player.y = g.world.terrain.center((5,1))
    b.state = 'chase'; b.pursuer_timer = 9
    g.ai.effect(e,'pursuer_warning',1)
    from scriptfall.game.dungeon.navigation import find_path
    with patch('scriptfall.game.dungeon.navigation.find_path', wraps=find_path) as search:
        step(g,240)
        assert search.call_count <= 16
    assert (e.x,e.y) == g.world.terrain.center((2,1))
    assert e.speed == 25
    assert not any(x.id == 'pursuer_active' for x in e.effects)
    g.ai.effect(e,'pursuer_active',3,1.6)
    kill(g,e)
    assert not e.effects and e.id not in g.ai.brains


def test_pursuer_uses_current_movement_multiplier_without_replan():
    g,e,b = fixture(('pursuer',))
    g.ai.effect(e,'pursuer_active',3,1.6)
    origin=e.x
    g._move(e,10,0,.1)
    assert e.x-origin == pytest.approx(4)
    assert e.speed == 25
    advance_effects(e,3)
    origin=e.x;g._move(e,10,0,.1)
    assert e.x-origin == pytest.approx(2.5)


def test_arcane_placement_warning_cap_ticks_and_source_cleanup():
    g,e,b = fixture(('arcane_zone',))
    b.zone_timer = 0
    step(g)
    zone = g.ai.ground_effects[e.id]
    assert zone.position == (g.player.x,g.player.y)
    assert g.world.terrain.can_stand(*zone.position,g.world.closed_doors)
    hp=g.player.hp
    step(g,71)
    assert g.player.hp == hp
    step(g)
    assert g.player.hp < hp
    assert apis(g)[1].hazards()[0].label == 'ARCANE ACTIVE'
    b.zone_timer=0;step(g,30)
    assert len(g.ai.ground_effects) == 1
    kill(g,e)
    assert not g.ai.ground_effects


def test_arcane_no_hidden_or_invalid_placement_and_expiration():
    g,e,b = fixture(('arcane_zone',))
    b.zone_timer=0
    g.player.x,g.player.y = 0,0
    step(g,100)
    assert not g.ai.ground_effects
    g.player.x,g.player.y=g.world.terrain.center((2,2))
    step(g); assert len(g.ai.ground_effects)==1
    step(g,252)
    assert not g.ai.ground_effects


@pytest.mark.parametrize('ids', [('volatile','pursuer'),('warden','arcane_zone'),('pursuer','arcane_zone')])
def test_supported_combinations_replay_and_bounded_cleanup(ids):
    receipts=[]
    for _ in range(2):
        g,e,b=fixture(ids)
        g.player.hp=g.player.max_hp
        step(g,480)
        assert len(g.ai.ground_effects)<=1
        receipts.append((g.player.hp,e.view(),tuple(g.damage_events)))
        kill(g,e);step(g,72);g.enemies.clear();step(g)
        assert not g.ai.ground_effects and not g.ai.brains
    assert receipts[0]==receipts[1]


@pytest.mark.parametrize('fraction,phase',[(.500001,1),(.5,2),(.499999,2)])
def test_boss_threshold_once_and_no_kill_or_mark_changes(fraction,phase):
    g,e,b=fixture(kind='grave_warden',cls='assassin')
    e.hp=e.max_hp*fraction
    before=g.progression.xp
    step(g)
    assert b.phase==phase
    step(g,180)
    assert g.events.count('enemy_died')==0 and g.progression.xp==before
    events=[x for x in g.events.views() if x.type=='boss_ability' and dict(x.data).get('ability')=='phase_2']
    assert len(events)==(phase==2)


def test_boss_transition_warning_resolution_and_recovery():
    g,e,b=fixture(kind='grave_warden')
    e.hp=e.max_hp/2
    step(g)
    assert b.phase_remaining==1.2 and not apis(g)[1].hazards()
    step(g,72)
    step(g)
    h=apis(g)[1].hazards()[0]
    assert (h.label,h.radius,h.duration,h.remaining)==('WARDEN CLEAVE',36,1.2,1.2)
    hp=g.player.hp
    step(g,71);assert g.player.hp==hp
    step(g);assert hp-g.player.hp==pytest.approx(2*e.damage*100/(100+g.player.stats.derived.armor))
    assert b.phase_strike_timer==6
    step(g,359);assert b.phase_strike_position is None
    step(g);assert b.phase_strike_position is not None


@pytest.mark.parametrize('during', ['transition','strike'])
def test_boss_death_cancels_phase_and_rewards_once(during):
    g,e,b=fixture(kind='grave_warden')
    e.hp=e.max_hp/2;step(g)
    if during=='strike':step(g,73)
    event=kill(g,e)
    xp,loot=g.progression.xp,tuple(g.items.ground)
    step(g,300);g._record_damage(event)
    assert not apis(g)[1].hazards() and not e.effects
    assert (g.progression.xp,tuple(g.items.ground))==(xp,loot)
    assert g.events.count('boss_killed')==1


@pytest.mark.parametrize('kind', ['volatile','arcane_zone','cleave'])
def test_evade_guard_damage_categories(kind):
    g,e,b=fixture(() if kind=='cleave' else (kind,),kind='grave_warden' if kind=='cleave' else 'skeleton',cls='knight')
    g.player.effects.append(StatusEffect('shield_guard',10,0,10,1,direction=(1,0)))
    g.evade.window=.2
    if kind=='volatile':
        g.player.x,g.player.y=e.x,e.y;kill(g,e);step(g,72)
    elif kind=='arcane_zone':
        b.zone_timer=0;step(g,73)
    else:
        e.hp=e.max_hp/2;step(g,146)
    assert g.events.count('evade_dodged')==(1 if kind=='cleave' else 0)
    guard=next(x for x in g.player.effects if x.id=='shield_guard')
    assert guard.resolve_generated==0


def test_selection_preserves_rng_and_non_f16_results():
    from scriptfall.game.monsters.definitions import LEGACY_ELITES, select_elite_modifiers
    for seed in range(100):
        a,b=Random(seed),Random(seed)
        old=tuple(a.sample(LEGACY_ELITES,2))
        new=select_elite_modifiers(b,2)
        assert a.getstate()==b.getstate()
        for prior,current in zip(old,new):
            assert current==prior or current in AFFIXES


def test_cleave_guard_resolve_and_berserk_are_ordinary_direct_hits():
    for cls in ('knight','barbarian'):
        g,e,b=fixture(kind='grave_warden',cls=cls)
        if cls=='knight':
            guard=StatusEffect('shield_guard',10,0,10,1,direction=(1,0))
            g.player.effects.append(guard)
        else:
            g.player.effects.append(StatusEffect('berserk',10,0,10,1))
        e.hp=e.max_hp/2
        hp=g.player.hp
        step(g,146)
        expected=2*e.damage*100/(100+g.player.stats.derived.armor)
        assert hp-g.player.hp==pytest.approx(expected*(.5 if cls=='knight' else 1.2))
        if cls=='knight':assert guard.resolve_generated>0


def test_phase_preserves_valid_assassin_mark():
    from scriptfall.game.commands import CastSkill
    g,e,b=fixture(kind='grave_warden',cls='assassin')
    g._cast(CastSkill('patient_mark',target_id=e.id))
    mark=g.skills.mechanics.mark
    assert mark is not None
    e.hp=e.max_hp/2
    step(g,146)
    assert g.skills.mechanics.mark is mark


def test_minion_hazard_and_owner_final_hit_purge_once():
    from scriptfall.game.commands import CastSkill
    from scriptfall.game.dungeon.objectives import DungeonObjective
    g,e,b=fixture(('volatile',),cls='summoner')
    g._command(CastSkill('summon_guard'))
    minion=g.minions.owned[0].actor
    minion.x,minion.y=e.x,e.y
    objective=g.world.objective=DungeonObjective('purge',g.world.run,1)
    objective.remaining={e.id}
    event=kill(g,e,minion)
    xp=g.progression.xp
    assert objective.progress==1 and xp>0
    hp=minion.hp
    step(g,72)
    assert minion.hp<hp
    g._record_damage(event)
    assert objective.progress==1 and g.progression.xp==xp
    assert g.events.count('enemy_died')==1


def test_removed_source_clears_hazard_and_brain_without_dead_references():
    g,e,b=fixture(('warden','arcane_zone'))
    b.zone_timer=0;step(g)
    g.enemies.clear();step(g)
    assert not g.ai.brains and not g.ai.ground_effects


def test_phase_and_hazards_are_transient_in_existing_save_policy(tmp_path):
    from scriptfall.application import Application
    from scriptfall.game.commands import EnterDungeon
    from scriptfall.persistence.migrations import CURRENT_VERSION
    app=Application.open(tmp_path/'f16.db')
    g=app.simulation
    g._command(EnterDungeon())
    g.ai.ground_effects[101]=GroundEffect(g.enemies[0],(g.player.x,g.player.y),'VOLATILE')
    assert app.save();app.close()
    restored=Application.open(tmp_path/'f16.db')
    assert CURRENT_VERSION==16
    assert not restored.simulation.ai.ground_effects
    assert not restored.simulation.ai.brains
    restored.close()


def test_optional_volatile_completion_and_rewards_once_excluded_from_purge():
    from test_dungeon_events import event_game, decide
    from scriptfall.game.dungeon.events import update_events
    g,obj=event_game('elite_hunt')
    before=g.world.objective.progress
    decide(g,obj,'accept')
    first=g.enemies[0]
    first.elite_modifiers=('volatile',)
    for e in tuple(g.enemies):kill(g,e)
    update_events(g)
    xp,loot=g.progression.xp,tuple(g.items.ground)
    assert obj.state=='completed'
    assert g.world.objective.progress==before
    step(g,72);update_events(g)
    assert (g.progression.xp,tuple(g.items.ground))==(xp,loot)
    assert g.events.count('dungeon_event_completed')==1


def test_volatile_paragon_at_cap_once():
    from scriptfall.game.progression import Progression
    g,e,_=fixture(('volatile',))
    g.progression=Progression(40)
    event=kill(g,e)
    xp=g.paragon.xp
    assert xp>0
    step(g,72);g._record_damage(event)
    assert g.paragon.xp==xp


def test_visible_observations_redact_hidden_pending_geometry():
    g,e,b=fixture(('arcane_zone',))
    b.zone_timer=0;step(g)
    assert apis(g)[1].hazards()
    g.world.visible=lambda *args:False
    assert apis(g)[1].hazards()==()
    assert apis(g)[1].enemies()==()


def test_arcane_expiry_counter_kill_preserves_new_volatile_warning():
    g,e,b=fixture(('arcane_zone','volatile'),cls='martial_artist')
    b.zone_timer=0;step(g)
    zone=g.ai.ground_effects[e.id]
    zone.warning=0;zone.active=1/60;zone.tick=1/60
    e.hp=1
    g.player.effects.append(StatusEffect('counter_ready',3,0,3,1))
    step(g)
    assert e.hp==0 and g.events.count('enemy_died')==1
    assert g.ai.ground_effects[e.id].label=='VOLATILE'
    xp,loot=g.progression.xp,tuple(g.items.ground)
    hp=g.player.hp
    step(g,71);assert g.player.hp==hp
    step(g);assert g.player.hp<hp and not g.ai.ground_effects
    assert (g.progression.xp,tuple(g.items.ground))==(xp,loot)


def test_arcane_nearby_minion_does_not_reveal_player_beyond_detection():
    from scriptfall.game.commands import CastSkill
    g,e,b=fixture(('arcane_zone',),cls='summoner')
    g.world.terrain=terrain(('####################',)+('#..................#',)*4+('####################',))
    e.x,e.y=g.world.terrain.center((12,2))
    g.player.x,g.player.y=g.world.terrain.center((6,2))
    e.detection_range=64
    g._command(CastSkill('summon_guard'))
    minion=g.minions.owned[0].actor
    minion.x,minion.y=e.x-16,e.y
    b.zone_timer=0
    assert g.world.visible((e.x,e.y),(g.player.x,g.player.y))
    assert e.distance(g.player)>e.detection_range
    step(g)
    assert not g.ai.ground_effects
    g.player.x=e.x-48
    step(g)
    assert len(g.ai.ground_effects)==1
