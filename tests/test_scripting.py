"""Public programming contracts, lifecycle failures and deterministic gameplay."""
import inspect
from pathlib import Path
import signal
import sys
from time import monotonic
from dataclasses import FrozenInstanceError
import pytest
import scriptfall
from scriptfall.game.commands import Attack, ExitDungeon, Explore, Move, MoveTo, Stop
from scriptfall.game.events import EventBuffer
from scriptfall.game.simulation import Simulation
from scriptfall.game.items.generation import generate_item
from scriptfall.game.items.models import Rarity
from scriptfall.scripting.runtime import ScriptRuntime, ScriptState
from scriptfall.scripting.templates import STARTER, ensure_starter
from scriptfall.scripting.reference import entries, markdown
from scriptfall.ui.input import click, skill_slot, pickup_nearest, equip_selected, drop_selected, unequip_selected, interact_nearest
from random import Random


@pytest.fixture
def script(tmp_path):
    game = Simulation()
    scriptfall.bind(game)
    path = tmp_path / 'player.py'
    path.write_text(STARTER)
    return game, path, ScriptRuntime(path, game.logs.append)


def test_lifecycle_stdout_and_scoped_host_stream(script):
    game, path, runtime = script
    path.write_text('from scriptfall import events\ndef update():\n    print("tick", events.tick)\n')
    stream, trace = sys.stdout, sys.gettrace()
    runtime.update(7)
    assert runtime.state == ScriptState.RUNNING
    assert '[Python] tick 0' in game.logs
    assert runtime.last_execution_tick == 7 and runtime.executions == 1
    assert sys.stdout is stream and sys.gettrace() is trace
    runtime.pause()
    runtime.update()
    assert runtime.executions == 1
    runtime.resume()
    runtime.update()
    assert runtime.executions == 2
    runtime.stop()
    runtime.update()
    assert runtime.executions == 2
    assert runtime.run()
    runtime.update()
    assert runtime.executions == 3


def test_callback_observations_are_shared_and_refresh_after_tick(script, monkeypatch):
    game, path, runtime = script
    snapshots = []
    original = game.snapshot
    def read():
        state = original()
        snapshots.append(state)
        return state
    monkeypatch.setattr(game, 'snapshot', read)
    scriptfall.bind(game)
    path.write_text('from scriptfall import player, world, events\n'
                    'def update():\n'
                    '    assert player.hp > 0\n'
                    '    assert world.enemies()\n'
                    '    assert events.tick >= 0\n'
                    '    player.move("east")\n')
    runtime.update()
    assert not runtime.last_error and len(snapshots) == 1
    before = snapshots[0].player.position
    game.tick()
    runtime.update()
    assert not runtime.last_error and len(snapshots) == 2
    assert snapshots[0].player.position == before
    assert snapshots[1].player.position[0] > before[0]
    game.player.hp = 1
    assert scriptfall.player.hp == 1
    game.player.hp = 2
    assert scriptfall.player.hp == 2


def test_failed_callback_clears_observations_and_staged_commands(script):
    game, path, runtime = script
    path.write_text('from scriptfall import player\n'
                    'def update():\n'
                    '    assert player.hp > 0\n'
                    '    player.move("east")\n'
                    '    raise RuntimeError("failed callback")\n')
    runtime.update()
    assert runtime.state == ScriptState.ERROR and not game.commands.pending()
    game.player.hp = 1
    assert scriptfall.player.hp == 1


def test_observations_follow_rebinding_and_restore_nested_scope():
    from scriptfall.scripting.observations import observation_batch
    first, second = Simulation('warrior'), Simulation('mage')
    scriptfall.bind(first)
    with observation_batch():
        frozen = scriptfall.player.hp
        first.player.hp = 1
        with observation_batch():
            assert scriptfall.player.hp == 1
        assert scriptfall.player.hp == frozen
        scriptfall.bind(second)
        assert scriptfall.player.hp == second.player.hp
    second.player.hp = 2
    assert scriptfall.player.hp == 2


@pytest.mark.parametrize('source,kind', [
    ('def update(:\n', 'SyntaxError'),
    ('def update():\n    unknown_name\n', 'NameError'),
    ('from scriptfall import player\ndef update():\n    player.nearest_enemy()\n', 'AttributeError'),
    ('from scriptfall import player\ndef update():\n    player.move_to(1)\n', 'TypeError'),
    ('from scriptfall import player\ndef update():\n    player.cooldown("missing")\n', 'ValueError'),
    ('def update():\n    raise RuntimeError("failure")\n', 'RuntimeError'),
    ('def update():\n    raise SystemExit(2)\n', 'SystemExit'),
    ('print("missing update")\n', 'ValueError'),
])
def test_errors_are_readable_and_game_survives(script, source, kind):
    game, path, runtime = script
    path.write_text(source)
    runtime.update()
    assert runtime.state == ScriptState.ERROR
    assert kind in runtime.last_error and 'player.py' in runtime.last_error
    game.tick()
    assert game.ticks == 1
    count = len(game.logs)
    runtime.update()
    assert len(game.logs) == count


def test_bad_external_reload_keeps_healthy_globals_until_explicit_resume(script):
    game, path, runtime = script
    path.write_text('count = 0\ndef update():\n    global count\n    count += 1\n    print(count)\n')
    runtime.update()
    assert '[Python] 1' in game.logs
    path.write_text('def update(:\n')
    runtime.update()
    assert runtime.state == ScriptState.ERROR
    assert runtime.resume()
    runtime.update()
    assert '[Python] 2' in game.logs
    path.write_text('def update():\n    print("new revision")\n')
    runtime.update()
    assert '[Python] new revision' in game.logs
    assert runtime.state == ScriptState.RUNNING


def test_failed_reload_after_unplayed_edit_resumes_last_successful_callback(script):
    game, path, runtime = script
    path.write_text('count = 0\ndef update():\n    global count\n    count += 1\n    print("healthy", count)\n')
    runtime.update()
    assert game.logs[-1] == '[Python] healthy 1'

    path.write_text('def update():\n    print("unplayed edit")\n')
    assert runtime.run()
    path.write_text('def update(:\n')
    assert not runtime.run() and runtime.state == ScriptState.ERROR
    assert runtime.resume()
    runtime.update()
    assert game.logs[-1] == '[Python] healthy 2'


@pytest.mark.parametrize(('replacement', 'expected_state'), [
    ('def update(:\n', ScriptState.ERROR),
    ('def update(): pass\n', ScriptState.RUNNING),
])
def test_limit_diagnostic_tracks_current_script_error(script, replacement, expected_state):
    _, path, runtime = script
    runtime.lines = 30
    path.write_text('def update():\n    while True:\n        pass\n')
    runtime.update(1)
    assert runtime.limit_diagnostic['limit_reason'] == 'line_budget'

    path.write_text(replacement)
    runtime.update(2)
    assert runtime.state == expected_state
    assert runtime.limit_diagnostic is None
    if expected_state == ScriptState.ERROR:
        assert 'SyntaxError' in runtime.last_error
    else:
        assert not runtime.last_error


@pytest.mark.parametrize('source', [
    'while True:\n    pass\n',
    'def update():\n    while True:\n        pass\n',
    'def spin():\n    while True:\n        pass\ndef update():\n    spin()\n',
    'def update():\n    print("x" * 9000)\n',
    'from scriptfall import player\ndef update():\n    while True:\n        player.move("east")\n',
])
def test_runaway_is_bounded_and_discards_script_commands(script, source):
    game, path, runtime = script
    path.write_text(source)
    started = monotonic()
    runtime.update()
    assert monotonic() - started < 1
    assert runtime.state == ScriptState.ERROR
    assert not game.commands.pending()
    assert 'ExecutionLimit' in runtime.last_error or 'OverflowError' in runtime.last_error
    game.tick()


@pytest.mark.skipif(not hasattr(signal, 'setitimer'), reason='POSIX timer required')
def test_blocking_sleep_is_interrupted_and_timer_restored(script):
    game, path, runtime = script
    before = signal.getsignal(signal.SIGALRM)
    path.write_text('import time\ndef update():\n    time.sleep(10)\n')
    started = monotonic()
    runtime.update()
    assert monotonic() - started < 1
    assert runtime.state == ScriptState.ERROR
    assert signal.getsignal(signal.SIGALRM) == before
    assert signal.getitimer(signal.ITIMER_REAL) == (0, 0)


def test_failed_module_execution_does_not_commit_commands(script):
    game, path, runtime = script
    runtime.update()
    game.commands.drain()
    path.write_text('from scriptfall import player\nplayer.move("east")\nraise ValueError("bad module")\n')
    runtime.update()
    assert not game.commands.pending()
    runtime.resume()
    runtime.update()
    assert isinstance(game.commands.pending()[0], Attack)


def test_explicit_stopped_runtime_and_missing_file_recovery(tmp_path):
    path = tmp_path / 'missing.py'
    logs = []
    runtime = ScriptRuntime(path, logs.append, auto_start=False)
    runtime.update()
    assert not logs and runtime.state == ScriptState.STOPPED
    assert not runtime.run()
    runtime.update()
    count = len(logs)
    runtime.update()
    assert len(logs) == count
    path.write_text('def update():\n    print("recovered")\n')
    runtime.update()
    assert runtime.state == ScriptState.RUNNING
    assert logs[-1] == '[Python] recovered'


def test_starter_preserves_existing_user_code(tmp_path):
    path = tmp_path / 'nested/player.py'
    assert ensure_starter(path)
    assert path.read_text() == STARTER
    path.write_text('# my own code')
    assert not ensure_starter(path)
    assert path.read_text() == '# my own code'


def test_event_history_is_bounded_recursive_immutable_and_ordered():
    buffer = EventBuffer(3)
    data = {'list': [1, {'nested': [2]}]}
    for tick in range(6):
        buffer.emit('test', tick, data=data)
    views = buffer.views()
    assert [e.id for e in views] == [4, 5, 6]
    data['list'].append(9)
    assert len(views[-1].data['data']['list']) == 2
    with pytest.raises(FrozenInstanceError):
        views[0].tick = 9
    with pytest.raises(TypeError):
        views[0].data['x'] = 1
    with pytest.raises(TypeError):
        views[0].data['data']['list'][1]['nested'] = ()
    with pytest.raises(TypeError):
        buffer.emit('bad', 0, entity=Simulation().player)


def test_event_cursor_contract(script):
    game, path, runtime = script
    game.emit('one')
    game.emit('two')
    assert [e.type for e in scriptfall.events.after(0)] == ['one', 'two']
    assert len(scriptfall.events.recent(1)) == 1
    assert not scriptfall.events.recent(0)
    assert not scriptfall.events.since(0)
    game.tick()
    assert all(e.tick > 0 for e in scriptfall.events.since(0))
    with pytest.raises(ValueError):
        scriptfall.events.recent(-1)


def test_real_combat_loot_pickup_equip_events(script):
    game, path, runtime = script
    game.enemies[0].hp = 1
    scriptfall.player.attack(scriptfall.world.nearest_enemy())
    for _ in range(120):
        game.tick()
        if any(e.type == 'enemy_died' for e in scriptfall.events.recent(512)):
            break
    facts = scriptfall.events.recent(512)
    assert any(e.type == 'enemy_spotted' for e in facts)
    assert any(e.type == 'enemy_died' for e in facts)
    # An explicit reproducible ordinary item makes this independent of loot chance.
    item = generate_item('iron_sword', Rarity.COMMON, 1, Random(1))
    game.items.place(item, scriptfall.player.position)
    game.tick()
    dropped = next(e for e in scriptfall.events.recent(512) if e.type == 'item_dropped' and e.target_id == item.id)
    assert dropped.item.id == item.id and dropped.item.position == scriptfall.player.position
    scriptfall.player.pickup(dropped.item)
    game.tick()
    scriptfall.player.equip(item.id)
    game.tick()
    assert any(e.type == 'item_picked_up' and e.target_id == item.id for e in scriptfall.events.recent(512))
    assert any(e.type == 'item_equipped' and e.target_id == item.id for e in scriptfall.events.recent(512))


def test_damage_level_unlock_events(script):
    game, path, runtime = script
    game.enemies[0].x, game.enemies[0].y = game.player.x + 1, game.player.y
    game.tick()
    assert any(e.type == 'player_damaged' and e.data['amount'] > 0 for e in scriptfall.events.recent(512))
    town = Simulation(start='town')
    scriptfall.bind(town)
    town.grant_xp(10000, 'test')
    facts = scriptfall.events.recent(512)
    assert any(e.type == 'level_up' for e in facts)
    assert any(e.type == 'skill_unlocked' for e in facts)
    assert any(e.type == 'dungeon_tier_unlocked' for e in facts)


def test_events_do_not_reveal_hidden_boss_or_loot():
    game = Simulation(seed=123, start='town')
    scriptfall.bind(game)
    scriptfall.world.enter_dungeon(seed=123)
    game.tick()
    boss = next(e for e in game.enemies if e.is_boss)
    assert not game.world.visible(scriptfall.player.position, (boss.x, boss.y))
    item = generate_item('iron_sword', Rarity.COMMON, 1, Random(1))
    game.items.place(item, (boss.x, boss.y))
    game.tick()
    assert not any(e.type == 'boss_spawned' or e.target_id in (boss.id, item.id) for e in scriptfall.events.recent(512))
    assert item.id not in {i.id for i in scriptfall.world.items()}
    assert not scriptfall.world.path_to(boss.x, boss.y)


def test_public_api_names_signatures_and_reference_are_stable():
    assert scriptfall.api_version == '1.0'
    expected = {
        'player': {'hp', 'max_hp', 'hp_percent', 'position', 'resource', 'max_resource', 'level', 'xp', 'xp_to_next_level',
                   'class_name', 'skills', 'skill_ready', 'cooldown', 'inventory', 'equipment', 'compare', 'move', 'move_to',
                   'stop', 'attack', 'cast', 'interact', 'explore', 'pickup', 'drop', 'equip', 'unequip'},
        'world': {'current_map', 'in_town', 'in_dungeon', 'enemies', 'nearest_enemy', 'enemies_in_range', 'items',
                  'nearest_item', 'chests', 'shrines', 'doors', 'available_dungeon_tiers', 'current_dungeon_tier',
                  'enter_dungeon', 'exit_dungeon', 'path_to', 'distance', 'nearest_chest'},
        'events': {'tick', 'recent', 'since', 'after'},
    }
    catalog = entries()
    for namespace, names in expected.items():
        cls = type(getattr(scriptfall, namespace))
        for name in names:
            assert name in vars(cls)
            assert any(e.name == f'{namespace}.{name}' and e.example and e.description for e in catalog)
    assert list(inspect.signature(scriptfall.player.cast).parameters) == ['skill_id', 'target', 'position', 'direction', 'target_self']
    assert inspect.signature(scriptfall.player.cast).parameters['position'].kind == inspect.Parameter.KEYWORD_ONLY
    assert list(inspect.signature(scriptfall.world.enter_dungeon).parameters) == ['seed', 'tier', 'theme']
    assert inspect.signature(scriptfall.world.enter_dungeon).parameters['tier'].kind == inspect.Parameter.KEYWORD_ONLY
    assert list(inspect.signature(scriptfall.events.recent).parameters) == ['limit']
    assert list(inspect.signature(scriptfall.events.since).parameters) == ['tick']
    assert list(inspect.signature(scriptfall.events.after).parameters) == ['event_id']
    assert Path('API_REFERENCE.md').read_text() == markdown()


def test_manual_python_commands_share_parity_and_readonly_views(script):
    game, path, runtime = script
    state = game.snapshot()
    enemy = scriptfall.world.nearest_enemy()
    scriptfall.player.move_to(100, 100)
    assert game.commands.drain() == (MoveTo(100, 100),)
    assert click(state, 100, 100) is None
    scriptfall.player.attack(enemy)
    assert game.commands.drain() == (Attack(enemy.id),)
    assert click(state, *enemy.position) == Attack(enemy.id, pursue=False)
    scriptfall.player.cast(state.skills[0].id, enemy)
    assert game.commands.drain() == (skill_slot(state, 0),)
    scriptfall.player.move('east')
    scriptfall.player.stop()
    scriptfall.player.explore()
    assert game.commands.drain() == (Move(1, 0), Stop(), Explore())
    with pytest.raises(FrozenInstanceError):
        enemy.hp = 1
    with pytest.raises(AttributeError):
        scriptfall.player.hp = 10000
    assert not hasattr(scriptfall.player, 'award_xp')
    assert not hasattr(scriptfall.player, 'use')
    assert scriptfall.world.distance((0, 0), (3, 4)) == 5
    with pytest.raises(ValueError):
        scriptfall.world.distance((0, 0), (float('nan'), 0))


def test_item_and_interaction_manual_python_parity(script):
    game, path, runtime = script
    item = generate_item('iron_sword', Rarity.COMMON, 1, Random(1))
    game.items.place(item, scriptfall.player.position)
    state = game.snapshot()
    view = scriptfall.world.nearest_item()
    scriptfall.player.pickup(view)
    assert game.commands.drain() == (pickup_nearest(state),)
    scriptfall.player.equip(view)
    assert game.commands.drain() == (equip_selected(view),)
    scriptfall.player.drop(view)
    assert game.commands.drain() == (drop_selected(view),)
    scriptfall.player.unequip('weapon')
    assert game.commands.drain() == (unequip_selected('weapon'),)
    town = Simulation(start='town')
    scriptfall.bind(town)
    scriptfall.world.enter_dungeon(tier=1)
    assert town.commands.drain() == (interact_nearest(town.snapshot(), 1),)
    scriptfall.player.interact(scriptfall.world.entrance())
    assert town.commands.drain() == (interact_nearest(town.snapshot()),)
    scriptfall.world.exit_dungeon()
    assert town.commands.drain() == (ExitDungeon(),)


def test_interaction_events_and_healing_without_log_parsing():
    from scriptfall.game.dungeon.world import WorldObject
    game = Simulation(start='town')
    scriptfall.bind(game)
    # Town geometry is known. Place test fixtures within normal interaction range.
    game.player.hp = 10
    game.world.objects['shrine'] = WorldObject('shrine', 'shrine', 'Healing Shrine', (11, 8), 'unused', 'healing')
    scriptfall.player.interact('shrine')
    game.tick()
    assert any(e.type == 'player_healed' and e.data['amount'] > 0 for e in scriptfall.events.recent())
    assert any(e.type == 'shrine_activated' for e in scriptfall.events.recent())
    game.world.objects['chest'] = WorldObject('chest', 'chest', 'Chest', (11, 8), 'unused')
    scriptfall.player.interact('chest')
    game.tick()
    assert any(e.type == 'chest_opened' for e in scriptfall.events.recent())
    scriptfall.world.enter_dungeon(seed=123)
    game.tick()
    assert any(e.type == 'dungeon_entered' and e.data['tier'] == 1 for e in scriptfall.events.recent())


def test_end_to_end_starter_edit_reload_events_loot_build_explore_boss_complete(tmp_path):
    """The scenario controls gameplay only through public APIs and normal scripts."""
    game = Simulation('warrior', 123, start='town')
    scriptfall.bind(game)
    path = tmp_path / 'player.py'
    ensure_starter(path)
    path.write_text(path.read_text() + '\n    print("Observing", world.current_map())\n')
    output = []
    runtime = ScriptRuntime(path, output.append)
    runtime.update(game.ticks)
    assert any('[Python] Observing Town' in line for line in output)
    scriptfall.world.enter_dungeon(seed=123)
    game.tick()
    seen, last_id = set(), 0
    for _ in range(3000):
        if game.ticks % 6 == 0:
            runtime.update(game.ticks)
            if not scriptfall.world.nearest_enemy():
                door = next((d for d in scriptfall.world.doors() if d.state == 'closed' and scriptfall.world.can_interact(d)), None)
                if door:
                    scriptfall.player.interact(door)
                else:
                    scriptfall.player.explore()
        game.tick()
        for event in scriptfall.events.after(last_id):
            seen.add(event.type)
            last_id = event.id
        if 'enemy_damaged' in seen:
            break
    assert 'enemy_spotted' in seen and 'enemy_damaged' in seen
    # External edit switches to a complete educational strategy, with event logs.
    source = Path('scripts/examples/08_full_bot.py').read_text()
    path.write_text(source + '''
from scriptfall import events
_strategy = update
_last_id = 0

def update():
    global _last_id
    for event in events.after(_last_id):
        _last_id = event.id
        if event.type == "item_dropped":
            print("Loot observed", event.item.name)
        elif event.type == "item_picked_up":
            changes = player.compare(event.item)
            print("Evaluated deltas", dict(changes))
        elif event.type == "item_equipped":
            print("Equipped upgrade", event.item.name)
    _strategy()
''')
    for _ in range(30000):
        if game.ticks % 6 == 0:
            runtime.update(game.ticks)
        game.tick()
        for event in scriptfall.events.after(last_id):
            seen.add(event.type)
            last_id = event.id
        if scriptfall.world.completed_runs:
            break
    assert runtime.state == ScriptState.RUNNING, runtime.last_error
    assert scriptfall.world.completed_runs == 1 and scriptfall.world.in_town()
    assert {'item_dropped', 'item_picked_up', 'item_equipped', 'boss_spawned', 'boss_killed', 'dungeon_completed',
            'chest_opened', 'shrine_activated', 'door_opened', 'level_up'} <= seen
    for marker in ('Loot observed', 'Evaluated deltas', 'Equipped upgrade'):
        assert any(marker in line for line in output)
    assert scriptfall.player.hp > 0


@pytest.mark.parametrize('path', sorted(Path('scripts/examples').glob('*.py')))
def test_educational_examples_load_and_execute_through_public_api(path):
    is_build = path.stem.endswith('_build')
    class_id = {'09': 'warrior', '10': 'ranger', '11': 'mage', '12': 'mage', '13': 'mage'}.get(path.stem.split('_')[0])
    game = Simulation(path.stem.split('_')[0] if path.stem.startswith(('knight_', 'barbarian_', 'assassin_')) else class_id or (path.stem.split('_')[0] if is_build else 'warrior'))
    scriptfall.bind(game)
    if is_build:
        # A continued character may already have both rings and another candidate.
        for index, slot in enumerate(('ring_1', 'ring_2')):
            ring = generate_item('copper_ring', Rarity.COMMON, 1, Random(index))
            game.items.inventory.add(ring)
            scriptfall.player.equip(ring.id, slot)
            game.tick()
        game.items.inventory.add(generate_item('copper_ring', Rarity.RARE, 20, Random(2)))
    runtime = ScriptRuntime(path, game.logs.append)
    runtime.update(game.ticks)
    game.tick()
    assert runtime.state == ScriptState.RUNNING, runtime.last_error


def test_previously_future_only_affix_tiers_are_now_reachable():
    from scriptfall.game.items.affixes import AFFIXES
    from scriptfall.game.difficulty import DUNGEON_TIERS, ITEM_LEVEL_VARIANCE
    reachable = max(t.monster_levels[1] for t in DUNGEON_TIERS.values()) + ITEM_LEVEL_VARIANCE
    assert all(t.min_item_level <= reachable for definition in AFFIXES.values() for t in definition.tiers)
    advanced = {'mighty', 'nimble', 'learned', 'reinforced', 'of_endurance', 'of_discipline', 'of_celerity', 'of_guarding'}
    assert all([tier.min_item_level for tier in AFFIXES[name].tiers] == [10, 20, 30, 40] for name in advanced)


def test_imported_python_runaway_is_traced_without_posix_timer(script, monkeypatch):
    from threading import Thread
    game, path, runtime = script
    helper = path.parent / 'runaway_helper.py'
    helper.write_text('def spin():\n    while True:\n        pass\n')
    monkeypatch.syspath_prepend(str(path.parent))
    path.write_text('__file__ = "script_modified_metadata.py"\n'
                    'from runaway_helper import spin\ndef update():\n    spin()\n')
    # A non-main-thread host deliberately exercises the portable trace fallback.
    thread = Thread(target=runtime.update, daemon=True)
    thread.start()
    thread.join(1)
    assert not thread.is_alive()
    assert runtime.state == ScriptState.ERROR
    assert 'ExecutionLimit' in runtime.last_error
    assert 'runaway_helper.py' in runtime.last_error


def test_automatic_reload_first_callback_failure_can_resume_previous_strategy(script):
    game, path, runtime = script
    path.write_text('count = 0\ndef update():\n    global count\n    count += 1\n    print("healthy", count)\n')
    runtime.update()
    path.write_text('def update():\n    missing_from_new_strategy\n')
    runtime.update()
    assert runtime.state == ScriptState.ERROR and 'NameError' in runtime.last_error
    assert runtime.resume()
    runtime.update()
    assert game.logs[-1] == '[Python] healthy 2'
    assert runtime.state == ScriptState.RUNNING

    replacement = path.with_name('replacement.py')
    replacement.write_text('def update():\n    missing_from_replacement\n')
    runtime.path = replacement
    runtime.update()
    assert runtime.state == ScriptState.ERROR and 'NameError' in runtime.last_error
    assert runtime.resume()
    # Resuming the older strategy must trace its compiled filename, even though
    # the watched file now has a different name and the newer callback failed.
    runtime.lines = 1
    runtime.update()
    assert runtime.state == ScriptState.ERROR
    assert 'execution budget exceeded (1 lines' in runtime.last_error


@pytest.mark.parametrize('call', [
    'player.move_to("east", 2)',
    'player.move_to(10 ** 1000, 2)',
    'player.cast("fireball", position=("bad", 2))',
    'player.cast("fireball", position=(1,))',
    'player.cast("multishot", direction={"x": 1, "y": 2})',
    'player.cast("frost_nova", target_self=[])',
    'player.pickup([])',
    'player.drop({})',
    'player.equip([], {})',
    'player.interact({})',
])
def test_invalid_api_payloads_cannot_crash_simulation(script, call):
    game, path, runtime = script
    path.write_text('from scriptfall import player\ndef update():\n    ' + call + '\n')
    runtime.update()
    assert runtime.state == ScriptState.ERROR
    assert 'TypeError' in runtime.last_error or 'ValueError' in runtime.last_error
    assert not game.commands.pending()
    game.tick()
    assert game.ticks == 1


def test_mutable_target_coordinates_are_detached_before_queueing(script):
    game, path, runtime = script
    coordinates = [120, 100]
    scriptfall.player.cast('fireball', position=coordinates)
    coordinates[0] = 'mutated after submission'
    command = game.commands.pending()[0]
    assert command.position == (120, 100)
    assert isinstance(command.position, tuple)
    game.tick()  # Warrior rejects unlearned Fireball through ordinary gameplay rules.


def test_execution_timer_is_removed_before_bounded_command_commit(script, monkeypatch):
    from time import sleep
    game, path, runtime = script
    runtime.seconds = 0.02
    original = game.commands.submit
    def slow_host_commit(command):
        sleep(0.03)
        original(command)
    monkeypatch.setattr(game.commands, 'submit', slow_host_commit)
    path.write_text('from scriptfall import player\ndef update():\n    player.stop()\n    player.stop()\n    player.stop()\n')
    runtime.update()
    assert runtime.state == ScriptState.RUNNING
    assert game.commands.pending() == (Stop(), Stop(), Stop())


def test_completed_budget_releases_tracer_without_cyclic_collection():
    import gc
    import weakref
    from scriptfall.scripting.runtime import execution_budget
    enabled = gc.isenabled()
    gc.disable()
    try:
        references = []
        for _ in range(100):
            with execution_budget('<host-test>', 0.1, 20000):
                references.append(weakref.ref(sys.gettrace()))
        assert all(reference() is None for reference in references)
    finally:
        if enabled:
            gc.enable()


def test_automatic_host_finalizers_run_after_timed_callback():
    import gc
    from scriptfall.scripting.runtime import execution_budget
    enabled, thresholds = gc.isenabled(), gc.get_threshold()
    during_callback = False
    finalized = []
    class HostCycle:
        def __del__(self):
            finalized.append(during_callback)
    gc.collect()
    gc.set_threshold(0)
    gc.enable()
    try:
        cycle = HostCycle()
        cycle.self = cycle
        del cycle
        with execution_budget('<host-test>', 0.1, 20000):
            during_callback = True
            gc.set_threshold(1, 1, 1)
            allocations = [{} for _ in range(32)]
            assert len(allocations) == 32
            during_callback = False
        assert gc.isenabled()
        gc.collect()
        assert finalized == [False]
    finally:
        during_callback = False
        gc.set_threshold(*thresholds)
        if enabled:
            gc.enable()
        else:
            gc.disable()


@pytest.mark.parametrize('enabled', [False, True])
@pytest.mark.parametrize('fails', [False, True])
def test_budget_restores_collection_policy_after_callback(enabled, fails):
    import gc
    from scriptfall.scripting.runtime import execution_budget
    original = gc.isenabled()
    (gc.enable if enabled else gc.disable)()
    try:
        try:
            with execution_budget('<host-test>', 0.1, 20000):
                if fails:
                    raise ValueError('callback failed')
        except ValueError:
            assert fails
        assert gc.isenabled() is enabled
    finally:
        (gc.enable if original else gc.disable)()


def test_budget_excludes_instrumentation_setup_delay(script, monkeypatch):
    import scriptfall.scripting.runtime as engine
    game, path, runtime = script
    path.write_text('from scriptfall import player\ndef update():\n    player.stop()\n')
    clock = [0.0]
    monkeypatch.setattr(engine, 'monotonic', lambda: clock[0])
    original = engine.sys.settrace
    def delayed_setup(trace):
        original(trace)
        if trace is not None:
            clock[0] += .2  # host was descheduled while installing instrumentation
    monkeypatch.setattr(engine.sys, 'settrace', delayed_setup)
    runtime.update()
    assert runtime.state == ScriptState.RUNNING
    assert game.commands.pending() == (Stop(),)


def test_late_untraced_callback_is_rejected_before_command_commit(script, monkeypatch):
    import scriptfall.scripting.runtime as engine
    game, path, runtime = script
    clock = [0.0]
    monkeypatch.setattr(engine, 'monotonic', lambda: clock[0])
    monkeypatch.setattr(engine, 'current_thread', lambda: None)  # no POSIX timer
    def callback():
        scriptfall.player.stop()
        clock[0] = .2  # stand-in for a blocking C call with no Python trace event
    with pytest.raises(engine.ExecutionLimit) as caught:
        runtime._execute(callback, filename='<untraced-builtin>')
    assert caught.value.reason == 'wall_deadline'
    assert caught.value.budget['wall_ms'] == 200
    assert caught.value.budget['line_events'] == 0
    assert game.commands.pending() == ()


def test_line_limit_has_distinct_budget_diagnostics(script):
    game, path, runtime = script
    runtime.lines = 100
    path.write_text('def update():\n    while True:\n        pass\n')
    runtime.update(19)
    diagnostic = runtime.limit_diagnostic
    assert diagnostic['limit_reason'] == 'line_budget'
    assert diagnostic['budget']['line_events'] == 100
    assert diagnostic['budget']['thread_cpu_ms'] >= 0
    assert diagnostic['budget']['non_cpu_ms'] >= 0
    assert runtime.state == ScriptState.ERROR


@pytest.mark.skipif(not hasattr(signal, 'setitimer'), reason='POSIX timer required')
def test_sleep_remains_a_wall_timeout_with_separate_callback_diagnostics(script):
    game, path, runtime = script
    runtime.seconds = .02
    path.write_text('from time import sleep\nfrom scriptfall import player\ndef update():\n    player.stop()\n    sleep(.2)\n')
    runtime.update()
    diagnostic = runtime.limit_diagnostic
    assert runtime.state == ScriptState.ERROR
    assert diagnostic['limit_reason'] == 'wall_deadline'
    assert diagnostic['budget']['wall_ms'] >= 19
    assert diagnostic['budget']['thread_cpu_ms'] < diagnostic['budget']['wall_ms']
    assert diagnostic['budget']['non_cpu_ms'] > 0
    assert game.commands.pending() == ()
