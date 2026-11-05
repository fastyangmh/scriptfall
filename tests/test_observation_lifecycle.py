"""Observation lifecycle regressions supplement the public scripting tests."""
import gc
import weakref

import pytest
import scriptfall
from scriptfall.game.commands import EnterDungeon
from scriptfall.game.simulation import Simulation
from scriptfall.scripting.api import PlayerAPI
from scriptfall.scripting.observations import _observations, observation_batch, observed_read
from scriptfall.scripting.runtime import ScriptRuntime, ScriptState


def test_host_world_queries_use_the_position_and_entities_of_one_observation():
    from dataclasses import replace
    from scriptfall.game.dungeon.world import ObjectView
    from scriptfall.game.items.currency import GoldView
    from scriptfall.scripting.api import WorldAPI

    state = Simulation().snapshot()
    origin, destination = (20, 20), (80, 80)
    chest = ObjectView('first', 'chest', 'First', origin, 'closed')
    gold = GoldView('origin', 1, origin, 1)
    first = replace(state, player=replace(state.player, position=origin), ground_items=(gold,),
                    objects=(chest, replace(chest, id='second', position=destination)))
    later = replace(first, player=replace(first.player, position=destination), ground_items=(), width=8, height=8)

    def world():
        # Host queries outside a callback may see a different state on every read.
        return WorldAPI(iter((first, later, later)).__next__)

    assert world().nearest_chest() == chest
    assert world().nearest_gold() == gold
    assert world().path_to(*destination) == (origin, destination)


def test_host_health_and_crafting_queries_use_one_observation():
    from dataclasses import replace
    from random import Random
    from scriptfall.game.items.generation import generate_item
    from scriptfall.game.items.models import Rarity
    from scriptfall.game.items.views import item_view

    game = Simulation()
    state = game.snapshot()
    item = item_view(generate_item('iron_sword', Rarity.RARE, 1, Random(1)))
    first = replace(state, player=replace(state.player, hp=50, max_hp=100), inventory=(item,), crafting_sequence=7)
    later = replace(first, player=replace(first.player, max_hp=200), inventory=(), crafting_sequence=8)

    def player():
        return PlayerAPI(iter((first, later)).__next__, game.commands.submit)

    assert player().hp_percent == 50
    options = player().reroll_options(item, 0)
    assert options and all(option.sequence == 7 for option in options)


@pytest.mark.parametrize('class_id', ['assassin', 'summoner'])
def test_snapshot_shares_visibility_pass_for_enemy_mark_and_minion_views(monkeypatch, class_id):
    from scriptfall.game.combat.assassin import TargetMark
    from scriptfall.game.commands import CastSkill

    game = Simulation(class_id, 123, start='town')
    game._command(EnterDungeon(seed=123))
    hidden = next(enemy for enemy in game.enemies if enemy.is_boss)
    if class_id == 'summoner':
        game._command(CastSkill('summon_guard'))
        game.minions.owned[0].target_id = hidden.id
    game.skills.mechanics.mark = TargetMark(0, hidden.id, 0, 2, .75, 1)
    game.minions.focus = hidden.id
    calls = []
    visible = game._visible_enemies
    def read():
        calls.append(1)
        return visible()
    monkeypatch.setattr(game, '_visible_enemies', read)
    state = game.snapshot()
    assert len(calls) == 1
    assert hidden.id not in {enemy.id for enemy in state.enemies}
    assert state.mark.target_id is None and state.minion_focus is None
    assert all(minion.target_id is None for minion in state.minions)
    game.player.x, game.player.y = hidden.x, hidden.y
    game.world.discover((hidden.x, hidden.y))
    state = game.snapshot()
    assert len(calls) == 2
    assert state.mark.target_id == state.minion_focus == hidden.id
    assert all(minion.target_id == hidden.id for minion in state.minions)


def test_independent_providers_and_same_tick_host_changes():
    first, second = Simulation('warrior'), Simulation('mage')
    a = PlayerAPI(observed_read(first.snapshot), first.commands.submit)
    b = PlayerAPI(observed_read(second.snapshot), second.commands.submit)
    with observation_batch():
        old = a.hp
        assert b.hp == second.player.hp
        first.player.hp = 1  # Host mutation; public scripts only stage commands.
        assert a.hp == old
    with observation_batch():
        assert a.hp == 1
        assert b.hp == second.player.hp
    first.player.hp = 2
    assert a.hp == 2


@pytest.mark.parametrize('failure', ['raise RuntimeError("boom")', 'import time; time.sleep(1)'])
def test_failure_reload_stop_and_save_integrity(tmp_path, failure):
    from scriptfall.application import Application
    from scriptfall.persistence.mappers import logical_snapshot
    import sqlite3
    app = Application.open(tmp_path / 'isolated.db', new=True, log=lambda _: None)
    game = app.simulation
    scriptfall.bind(game)
    path = tmp_path / 'strategy.py'
    path.write_text('from scriptfall import player\ndef update():\n    _ = player.hp\n    player.move("east")\n    ' + failure + '\n')
    runtime = ScriptRuntime(path, game.logs.append)
    runtime.update()
    assert runtime.state == ScriptState.ERROR
    assert not game.commands.pending() and _observations.get() is None
    game.player.hp = 1
    assert scriptfall.player.hp == 1
    assert app.save()
    expected = app.repository.load()
    script_bytes = path.read_bytes()
    app.close()
    app = Application.open(tmp_path / 'isolated.db', log=lambda _: None)
    # close() saves again and updates last_played_at by design.
    assert logical_snapshot(app.state) == logical_snapshot(expected)
    assert path.read_bytes() == script_bytes
    with sqlite3.connect(tmp_path / 'isolated.db') as connection:
        assert connection.execute('PRAGMA integrity_check').fetchone() == ('ok',)
    scriptfall.bind(app.simulation)
    path.write_text('from scriptfall import player\ndef update():\n    print(player.hp)\n')
    assert runtime.run()
    runtime.update()
    assert runtime.state == ScriptState.RUNNING and not runtime.last_error
    runtime.stop()
    app.simulation.player.hp = 2
    runtime.update()
    assert scriptfall.player.hp == 2 and _observations.get() is None
    app.close()


def test_queued_commands_map_transition_and_retained_view(tmp_path):
    game = Simulation('warrior', 123, start='town')
    scriptfall.bind(game)
    path = tmp_path / 'strategy.py'
    path.write_text('from scriptfall import player, world\ndef update():\n    before = player.position\n    player.move("east")\n    assert player.position == before\n    assert world.in_town()\n')
    runtime = ScriptRuntime(path, game.logs.append)
    retained = game.snapshot()
    runtime.update()
    assert not runtime.last_error and game.commands.pending()
    game.tick()
    assert retained.player.position != game.snapshot().player.position
    game.player.x, game.player.y = 184, 136
    game.commands.submit(EnterDungeon(123, 1))
    game.tick()
    assert scriptfall.world.in_dungeon()
    assert retained.map_kind == 'town'
    assert _observations.get() is None


def test_completed_scope_releases_provider_and_cache():
    game = Simulation()
    reference = weakref.ref(game)
    read = observed_read(game.snapshot)
    for _ in range(100):
        with observation_batch():
            assert read() is read()
            assert len(_observations.get()) == 1
        assert _observations.get() is None
    del read, game
    gc.collect()
    assert reference() is None


def test_queued_equipment_change_refreshes_without_tick_key():
    from random import Random
    from scriptfall.game.commands import command_batch
    from scriptfall.game.items.generation import generate_item
    from scriptfall.game.items.models import Rarity
    game = Simulation('warrior', start='town')
    item = generate_item('iron_sword', Rarity.RARE, 1, Random(1))
    game.items.inventory.add(item)
    scriptfall.bind(game)
    read = observed_read(game.snapshot)
    with command_batch(), observation_batch():
        old = read()
        scriptfall.player.equip(item.id)
        assert read() is old
        assert not any(view.item and view.item.id == item.id for view in old.equipment)
    game.tick()
    with observation_batch():
        assert any(view.item and view.item.id == item.id for view in read().equipment)
    level = scriptfall.player.level
    ticks = game.ticks
    game.grant_xp(10000, 'same-tick host build fixture')
    assert game.ticks == ticks and scriptfall.player.level > level
    assert old.progression.level == level


def test_shared_observation_preserves_fog_and_detached_views():
    from dataclasses import FrozenInstanceError
    game = Simulation('warrior', 123, start='town')
    scriptfall.bind(game)
    scriptfall.world.enter_dungeon(seed=123)
    game.tick()
    boss = next(enemy for enemy in game.enemies if enemy.is_boss)
    read = observed_read(game.snapshot)
    with observation_batch():
        old = read()
        assert old is read()
        assert boss.id not in {enemy.id for enemy in scriptfall.world.enemies()}
        assert not scriptfall.world.path_to(boss.x, boss.y)
        assert not any(event.type == 'boss_spawned' for event in scriptfall.events.recent(512))
        with pytest.raises(FrozenInstanceError):
            old.player.hp = 1
    hp = old.player.hp
    game.player.hp = 1
    assert read().player.hp == 1 and old.player.hp == hp


def test_cold_host_observation_precedes_callback_budget_and_is_shared(tmp_path):
    from time import sleep
    game = Simulation('warrior')
    original = game.snapshot
    calls = []
    def cold_read():
        calls.append(1)
        sleep(0.08)  # Deliberate host preparation exceeds the script budget.
        return original()
    game.snapshot = cold_read
    scriptfall.bind(game)
    path = tmp_path / 'strategy.py'
    path.write_text('from scriptfall import player, world\ndef update():\n'
                    '    _ = player.hp, player.hp, world.in_town()\n    player.stop()\n')
    runtime = ScriptRuntime(path, game.logs.append, seconds=0.03)
    runtime.update()
    assert not runtime.last_error and runtime.state == ScriptState.RUNNING
    assert len(calls) == 1 and runtime.last_observation_ms >= 70
    assert len(game.commands.pending()) == 1
    assert _observations.get() is None
    # User blocking calls remain timed and discard their own staged commands.
    game.commands.drain()
    path.write_text('from scriptfall import player\nimport time\ndef update():\n'
                    '    player.stop()\n    time.sleep(1)\n')
    runtime.update()
    assert runtime.state == ScriptState.ERROR and not game.commands.pending()
    assert runtime.limit_diagnostic['seconds'] == 0.03
    assert runtime.limit_diagnostic['observation_ms'] >= 70
    assert _observations.get() is None


def test_host_observation_failure_never_runs_callback_or_leaks_scope(tmp_path):
    game = Simulation('warrior')
    def failing_read():
        raise ValueError('host observation failed')
    game.snapshot = failing_read
    scriptfall.bind(game)
    path = tmp_path / 'strategy.py'
    path.write_text('from scriptfall import player\ndef update():\n    player.stop()\n')
    runtime = ScriptRuntime(path, game.logs.append)
    runtime.update()
    assert runtime.state == ScriptState.ERROR
    assert 'host observation failed' in runtime.last_error
    assert not game.commands.pending() and _observations.get() is None
