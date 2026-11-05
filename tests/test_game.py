from dataclasses import FrozenInstanceError
from math import hypot
import pytest
from scriptfall.game.commands import Attack, Move, MoveTo, Stop, CommandQueue
from scriptfall.game.simulation import Simulation
from scriptfall.scripting.api import PlayerAPI, WorldAPI
from scriptfall.scripting.runtime import ScriptRuntime
from scriptfall.ui.input import click, movement
from scriptfall.game.stats import StatModifier


def test_api_preserves_navigation_and_manual_attack_disables_pursuit():
    game = Simulation()
    player = PlayerAPI(game.snapshot, game.commands.submit)
    enemy = WorldAPI(game.snapshot).nearest_enemy()
    player.move_to(100, 100)
    player.attack(enemy)
    assert game.player.x == 65
    assert game.commands.drain() == (MoveTo(100, 100), Attack(enemy.id))
    assert click(game.snapshot(), 100, 100) is None
    assert click(game.snapshot(), *enemy.position) == Attack(enemy.id, pursue=False)
    player.move('north')
    assert game.commands.drain() == (movement(False, False, True, False),)


def test_snapshot_is_detached_and_frozen():
    game = Simulation()
    view = game.snapshot().player
    with pytest.raises(FrozenInstanceError):
        view.hp = 0
    game.player.hp = 50
    assert view.hp == 100


def test_movement_normalized_bounded_and_stopped():
    straight, diagonal = Simulation(), Simulation()
    start = straight.player.x, straight.player.y
    straight.commands.submit(Move(1, 0))
    diagonal.commands.submit(Move(1, 1))
    straight.tick()
    diagonal.tick()
    assert hypot(diagonal.player.x - start[0], diagonal.player.y - start[1]) == pytest.approx(straight.player.x - start[0])
    diagonal.commands.submit(Stop())
    position = diagonal.snapshot().player.position
    diagonal.tick()
    assert diagonal.snapshot().player.position == position
    straight.enemies.clear()
    straight.commands.submit(MoveTo(9999, -9999))
    for _ in range(300):
        straight.tick()
    assert straight.snapshot().player.position == (352, 8)


def test_invalid_positions_and_stale_targets():
    game = Simulation()
    game.commands.submit(MoveTo(float('nan'), 0))
    game.commands.submit(Attack(999))
    game.tick()
    assert game.player.x == 65
    with pytest.raises(ValueError):
        game.tick(float('nan'))


def test_finite_diagonal_movement_is_independent_of_direction_magnitude():
    positions = []
    for magnitude in (1.0, 1.7e308):
        game = Simulation()
        game.commands.submit(Move(magnitude, magnitude))
        game.tick()
        positions.append(game.snapshot().player.position)
    assert positions[1] == pytest.approx(positions[0])


def test_attack_range_cooldown_damage_and_death():
    game = Simulation()
    enemy = game.enemies[0]
    enemy.x, enemy.y = 75, 105
    enemy.stats.recalculate((StatModifier('movement_speed', percent=-1),))
    game.enemies = [enemy]
    game.commands.submit(Attack(enemy.id))
    game.tick()
    assert enemy.hp == 25
    for _ in range(10):
        game.commands.submit(Attack(enemy.id))
        game.tick()
    assert enemy.hp == 25
    for _ in range(90):
        game.tick()
    assert enemy.hp == 0
    assert not game.snapshot().enemies
    game.player.hp = 0
    position = game.snapshot().player.position
    game.commands.submit(Move(1, 0))
    game.tick()
    assert game.snapshot().player.position == position


def test_attack_pursuit_and_manual_override():
    game = Simulation()
    game.commands.submit(Attack(1))
    game.tick()
    assert game.player.x > 65
    game.commands.submit(Move(-1, 0))
    x = game.player.x
    game.tick()
    assert game.player.x < x


def test_queue_is_bounded():
    queue = CommandQueue(1)
    queue.submit(Stop())
    with pytest.raises(OverflowError):
        queue.submit(Stop())
    assert queue.drain() == (Stop(),)
    assert not queue.drain()


def test_script_reload_errors_and_recovery(tmp_path):
    path = tmp_path / 'player.py'
    logs = []
    path.write_text('def update():\n    raise ValueError("broken")\n')
    runtime = ScriptRuntime(path, logs.append)
    runtime.update()
    assert 'broken' in logs[-1]
    count = len(logs)
    runtime.update()
    assert len(logs) == count
    path.write_text('count = 0\ndef update():\n    global count\n    count += 1\n')
    runtime.update()
    assert runtime._module.count == 1
    runtime.update()
    assert runtime._module.count == 2
    path.write_text('def update(:\n')
    runtime.update()
    assert 'SyntaxError' in logs[-1]
    path.write_text('def update():\n    pass\n')
    runtime.update()
    assert runtime._module is not None


def test_example_automation_clears_room():
    import scriptfall
    from pathlib import Path
    game = Simulation()
    scriptfall.bind(game)
    runtime = ScriptRuntime(Path('scripts/player.py'), game.logs.append)
    for tick in range(1800):
        if tick % 6 == 0:
            runtime.update()
        game.tick()
    assert game.player.hp > 0
    assert not game.snapshot().enemies


def test_enemy_damage_cooldown_and_player_death():
    game = Simulation()
    enemy = game.enemies[0]
    enemy.x, enemy.y = 70, 105
    game.enemies = [enemy]
    game.player.hp = 8
    game.tick()
    assert game.player.hp == pytest.approx(8 - 50 / 11)
    for _ in range(10):
        game.tick()
    assert game.player.hp == pytest.approx(8 - 50 / 11)
    for _ in range(60):
        game.tick()
    assert game.player.hp == 0
    game.commands.submit(Attack(enemy.id))
    for _ in range(100):
        game.tick()
    assert enemy.hp == enemy.max_hp
    assert game.player.hp == 0
