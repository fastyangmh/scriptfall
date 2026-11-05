"""F5.2 bounded optional combat through the shared event authority."""
from dataclasses import FrozenInstanceError
from random import Random
from unittest.mock import patch

import pytest

from scriptfall.application import Application
from scriptfall.game.commands import CastSkill, ChooseDungeonEvent, EnterDungeon, ExitDungeon, Interact
from scriptfall.game.dungeon.events import (DANGEROUS_EVENTS, DUNGEON_EVENTS, add_events,
                                          update_events)
from scriptfall.game.dungeon.generation import DungeonGenerator
from scriptfall.game.dungeon.world import WorldObject
from scriptfall.game.simulation import Simulation
from scriptfall.scripting.api import PlayerAPI, WorldAPI
from scriptfall.ui.dungeon_events import ACCEPT, LEAVE, event_click

CLASSES = ('warrior', 'ranger', 'mage', 'rogue', 'martial_artist', 'summoner')


def encounter(effect='elite_hunt', seed=123, class_id='warrior', game=None):
    game = game or Simulation(class_id, seed=seed, start='town')
    game._command(EnterDungeon(seed=seed))
    room = next(r for r in game.world.layout.rooms
                if r.id not in (game.world.layout.start_room, game.world.layout.boss_room))
    cell = (room.x + 2, room.y + 2)
    obj = WorldObject(f'run{game.world.run}:event:fixture', 'event', DUNGEON_EVENTS[effect].name,
                      cell, 'available', effect)
    game.world.objects[obj.id] = obj
    game.enemies.clear()
    game.player.x, game.player.y = game.world.terrain.center(cell)
    game.world.discover((game.player.x, game.player.y))
    return game, obj


def decide(game, obj, choice='accept'):
    game._command(ChooseDungeonEvent(obj.id, choice))


def defeat_wave(game, obj):
    for enemy in game.enemies:
        if enemy.id in obj.guardian_ids:
            enemy.hp = 0
    update_events(game)


def test_generation_stream_preserves_legacy_geometry_content_and_rng():
    seen, present = set(), 0
    for seed in range(100):
        layout = DungeonGenerator(seed).generate()
        added = add_events(layout)
        assert added == add_events(layout)
        assert (added.terrain, added.rooms, added.monsters) == (layout.terrain, layout.rooms, layout.monsters)
        assert added.objects[:len(layout.objects)] == layout.objects
        optional = [o for o in added.objects if o.effect in DANGEROUS_EVENTS]
        assert len(optional) <= 1
        present += bool(optional)
        seen.update(o.effect for o in optional)
        occupied = {o.cell for o in added.objects if o.effect not in DANGEROUS_EVENTS} | {m.cell for m in layout.monsters}
        for obj in optional:
            assert obj.cell not in occupied
            room = next(r for r in layout.rooms if r.contains(obj.cell))
            assert room.id not in (layout.start_room, layout.boss_room)
            assert not any(o.kind == 'event' and o.effect not in DANGEROUS_EVENTS and room.contains(o.cell) for o in added.objects)
        # Removing F5.2 leaves the exact pre-batch F5.1 layout.
        with patch('scriptfall.game.dungeon.events.Random') as random:
            legacy_rng = Random(seed ^ 0xF501 ^ (layout.tier << 16))
            absent_rng = Random(0)
            absent_rng.random = lambda: 1
            random.side_effect = [legacy_rng, absent_rng]
            legacy = add_events(layout)
        assert tuple(o for o in added.objects if o.effect not in DANGEROUS_EVENTS) == legacy.objects
    assert seen == set(DANGEROUS_EVENTS) and 20 <= present <= 60


@pytest.mark.parametrize('effect', DANGEROUS_EVENTS)
def test_fog_safe_immutable_views_explicit_activation_and_manual_python_parity(effect):
    game, obj = encounter(effect)
    api = WorldAPI(game.snapshot, game.commands.submit)
    game.world.discovered.remove(obj.cell)
    assert obj.id not in {v.id for v in api.dungeon_events()}
    assert not game.snapshot().enemies
    decide(game, obj)
    assert obj.state == 'available' and not game.enemies
    game.world.discovered.add(obj.cell)
    view = next(v for v in api.dungeon_events() if v.id == obj.id)
    assert view.state == 'available' and 'Optional:' in view.description
    assert view.wave == 0 and not hasattr(view, 'guardian_ids')
    with pytest.raises(FrozenInstanceError):
        view.wave = 2
    game._command(Interact(obj.id))
    assert obj.state == 'available' and not game.enemies
    PlayerAPI(game.snapshot, game.commands.submit).choose_event(view, 'accept')
    assert event_click(game.snapshot(), *ACCEPT.center) == (True, game.commands.drain()[0])
    assert event_click(game.snapshot(), *LEAVE.center)[1] == ChooseDungeonEvent(obj.id, 'leave')
    decide(game, obj)
    assert obj.state == 'active' and view.state == 'available'
    active = next(v for v in api.dungeon_events() if v.id == obj.id)
    assert active.wave == 1 and not active.choices
    assert event_click(game.snapshot(), *ACCEPT.center) == (True, None)


@pytest.mark.parametrize('effect', (*DANGEROUS_EVENTS, 'cursed_cache'))
@pytest.mark.parametrize('large_room', [False, True])
def test_started_event_only_identifies_visible_guardians(effect, large_room):
    from scriptfall.game.progression import Progression
    from scriptfall.scripting.api import EventsAPI
    if large_room:
        game = Simulation('warrior', 0, start='town', progression=Progression(10))
        game._command(EnterDungeon(seed=0, theme='ember_halls'))
        obj = next(o for o in game.world.objects.values() if o.effect == 'trial_chamber')
        obj.effect = effect
        game.player.x, game.player.y = game.world.terrain.center(obj.cell)
        game.world.discover((game.player.x, game.player.y))
    else:
        game, obj = encounter(effect)
    events = EventsAPI(game.snapshot)
    cursor = events.recent()[-1].id if events.recent() else 0
    decide(game, obj)
    assert obj.state == 'active'
    visible = {e.id for e in game.snapshot().enemies}
    expected = tuple(id for id in obj.guardian_ids if id in visible)
    if large_room:
        assert set(obj.guardian_ids) - visible  # Exercise real fog/range exclusion.
    else:
        assert expected  # Preserve usable IDs in smaller visible encounters.
    started = next(e for e in events.after(cursor) if e.type == 'dungeon_event_started')
    assert started.data['guardian_ids'] == expected
    assert started.data['guardian_count'] == len(obj.guardian_ids)
    assert next(e for e in events.recent() if e.id == started.id) == started
    game.player.x, game.player.y = 0, 0
    assert next(e for e in events.after(cursor) if e.id == started.id) == started


@pytest.mark.parametrize('effect', DANGEROUS_EVENTS)
def test_optional_refusal_and_duplicate_commands_never_spawn_or_reward(effect):
    game, obj = encounter(effect)
    decide(game, obj, 'leave')
    assert obj.state == 'expired'
    decide(game, obj)
    decide(game, obj, 'leave')
    assert not game.enemies and not game.items.ground
    assert game.events.count('dungeon_event_declined') == 1


@pytest.mark.parametrize('effect', DANGEROUS_EVENTS)
def test_activation_completion_all_required_simultaneous_deaths_and_exactly_once(effect):
    game, obj = encounter(effect)
    combat_rng, loot_rng = game.rng.getstate(), game.items.rng.getstate()
    decide(game, obj)
    assert len(game.enemies) == 2 and not game.items.ground
    assert len(set(obj.guardian_ids)) == 2
    first = tuple(obj.guardian_ids)
    decide(game, obj)
    assert obj.guardian_ids == first
    game.enemies[0].hp = 0
    update_events(game)
    assert obj.state == 'active' and not game.items.ground
    defeat_wave(game, obj)
    if effect == 'trial_chamber':
        assert obj.state == 'active' and obj.wave == 2 and len(game.enemies) == 4
        assert set(first).isdisjoint(obj.guardian_ids) and not game.items.ground
        defeat_wave(game, obj)
    assert obj.state == 'completed'
    from scriptfall.game.difficulty import DUNGEON_TIERS, progression_loot
    from scriptfall.game.dungeon.events import event_rng
    from scriptfall.game.items.loot import roll_loot
    level = DUNGEON_TIERS[game.world.layout.tier].monster_levels[1]
    table = progression_loot(game.loot_profiles['elite'][0], level)
    rng = event_rng(game, obj, 'reward')
    expected = [item for _ in range(2 if effect == 'elite_hunt' else 3)
                if (item := roll_loot(table, rng, class_id=game.items.class_id))]
    from scriptfall.game.items.currency import Gold
    assert tuple(g.item for g in game.items.ground.values() if not isinstance(g.item, Gold)) == tuple(expected)
    assert [g.item.amount for g in game.items.ground.values() if isinstance(g.item, Gold)] == [10]
    drops = tuple(game.items.ground)
    for _ in range(3):
        update_events(game)
        decide(game, obj)
    assert tuple(game.items.ground) == drops
    assert game.events.count('dungeon_event_completed') == 1
    assert game.rng.getstate() == combat_rng and game.items.rng.getstate() == loot_rng
    if effect == 'elite_hunt':
        assert all(e.elite for e in game.enemies)
        from scriptfall.game.monsters.definitions import MONSTERS
        assert any(MONSTERS[e.monster_id].ranged for e in game.enemies)
        assert any(not MONSTERS[e.monster_id].ranged for e in game.enemies)


def test_trial_room_abandonment_wins_over_simultaneous_final_kills():
    game, obj = encounter('trial_chamber')
    decide(game, obj)
    defeat_wave(game, obj)
    for e in game.enemies:
        e.hp = 0
    game.player.x, game.player.y = game.world.terrain.center(game.world.layout.start)
    update_events(game)
    assert obj.state == 'failed' and not game.items.ground
    assert game.events.count('dungeon_event_failed') == 1
    update_events(game)
    assert game.events.count('dungeon_event_completed') == 0


def test_trial_abandonment_removes_only_live_encounter_members():
    game, obj = encounter('trial_chamber')
    decide(game, obj)
    game.player.x, game.player.y = game.world.terrain.center(game.world.layout.start)
    update_events(game)
    assert obj.state == 'failed' and not game.enemies and not game.items.ground
    decide(game, obj)
    assert not game.enemies


@pytest.mark.parametrize('reason', ['death', 'missing', 'second_wave_space'])
def test_failure_never_grants_completion_reward(reason):
    game, obj = encounter('trial_chamber')
    decide(game, obj)
    if reason == 'death':
        game.player.hp = 0
    elif reason == 'missing':
        game.enemies.clear()
    else:
        for e in game.enemies:
            e.hp = 0
    with patch('scriptfall.game.dungeon.events.prepare_guardians', side_effect=ValueError('no space')):
        update_events(game)
    assert obj.state == 'failed' and not game.items.ground
    assert game.events.count('dungeon_event_completed') == 0


@pytest.mark.parametrize('effect', DANGEROUS_EVENTS)
@pytest.mark.parametrize('class_id', CLASSES)
def test_six_class_seeded_combat_owner_rewards_and_lifecycle(effect, class_id):
    from scriptfall.game.combat.actions import apply_damage
    from scriptfall.game.combat.damage import DamageRequest
    from scriptfall.game.skills import DamageType
    game, obj = encounter(effect, seed=CLASSES.index(class_id) + 100, class_id=class_id)
    attacker = game.player
    if class_id == 'summoner':
        game._command(CastSkill('summon_guard'))
        attacker = game.minions.owned[0].actor
        assert obj.state == 'available'  # Friendly actors do not activate events.
    decide(game, obj)
    waves = 2 if effect == 'trial_chamber' else 1
    defeated_guardians = []
    for _ in range(waves):
        for enemy in list(game.enemies):
            if enemy.id not in obj.guardian_ids:
                continue
            damage = apply_damage(DamageRequest(attacker.id, enemy.id, DamageType.PHYSICAL, 99999, 0),
                                  attacker, enemy, game.rng)
            prior_xp = game.world.mutator_base_xp
            game._record_damage(damage)
            awarded_xp = game.world.mutator_base_xp
            assert awarded_xp > prior_xp
            rewarded = game.progression.xp, tuple(game.items.ground)
            game._record_damage(damage)
            assert game.world.mutator_base_xp == awarded_xp
            assert (game.progression.xp, tuple(game.items.ground)) == rewarded
            defeated_guardians.append(enemy.id)
        update_events(game)
    assert obj.state == 'completed' and game.events.count('dungeon_event_completed') == 1
    deaths = [event for event in game.events.views() if event.type == 'enemy_died']
    assert defeated_guardians
    assert sorted(event.target_id for event in deaths) == sorted(defeated_guardians)
    assert all(event.source_id == attacker.id for event in deaths)
    game.player.hp = 0
    game.tick()
    assert game.world.kind == 'town' and not game.minions.owned and not game.enemies
    assert not any(o.kind == 'event' for o in game.world.objects.values())


@pytest.mark.parametrize('state', ['available', 'active', 'completed', 'failed'])
def test_save_reload_starts_in_town_and_does_not_resume_or_regrant(tmp_path, state):
    path = tmp_path / 'isolated.db'
    app = Application.open(path, class_id='summoner')
    game, obj = encounter('trial_chamber', game=app.simulation)
    if state != 'available':
        decide(game, obj)
    if state == 'completed':
        defeat_wave(game, obj)
        defeat_wave(game, obj)
        from scriptfall.game.commands import PickupItem
        from scriptfall.game.items.models import ItemInstance
        earned = tuple(g.item for g in game.items.ground.values() if isinstance(g.item, ItemInstance))
        assert earned
        for item in list(game.items.ground):
            game._command(PickupItem(item))
        assert game.items.inventory.items() == earned
    elif state == 'failed':
        game.player.hp = 0
        update_events(game)
        game.player.hp = game.player.max_hp
    inventory = game.items.inventory.items()
    gold = game.economy.wallet.gold
    assert app.save()
    app.close()
    app = Application.open(path)
    restored = app.simulation
    assert restored.world.kind == 'town' and all(e.monster_id == 'training_dummy' for e in restored.enemies) and not restored.minions.owned
    assert restored.items.inventory.items() == inventory and not restored.items.ground
    assert restored.economy.wallet.gold == gold
    restored._command(ChooseDungeonEvent(obj.id, 'accept'))
    assert all(e.monster_id == 'training_dummy' for e in restored.enemies) and not restored.items.ground
    app.close()


@pytest.mark.parametrize('activate', [False, True])
def test_normal_exit_independent_of_optional_completion_and_cleans_run(activate):
    game, obj = encounter()
    if activate:
        decide(game, obj)
    exit = next(o for o in game.world.objects.values() if o.kind == 'exit')
    exit.state = 'active'  # Existing boss authority remains the only exit condition.
    game.player.x, game.player.y = game.world.terrain.center(exit.cell)
    game.world.discovered.add(exit.cell)
    game._command(ExitDungeon())
    assert game.world.kind == 'town' and game.world.completed_runs == 1
    assert not game.enemies and not game.items.ground
    if activate:
        assert obj.state == 'failed' and game.events.count('dungeon_event_failed') == 1
    game._command(EnterDungeon(seed=123))
    assert obj.id not in game.world.objects
    decide(game, obj)
    assert game.events.count('dungeon_event_completed') == 0


def test_rejected_activation_is_atomic_and_allocates_no_ids():
    game, obj = encounter()
    with patch('scriptfall.game.dungeon.events.prepare_guardians', side_effect=ValueError('no space')):
        decide(game, obj)
    assert obj.state == 'available' and not game.enemies and not obj.guardian_ids
    assert not game.items.ground
