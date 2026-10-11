"""Pickup lessons use reachable loot and current pickup authority."""
from pathlib import Path
from random import Random

import pytest
import scriptfall

from scriptfall.game.commands import MoveTo
from scriptfall.game.dungeon.maps import Tile, TileMap
from scriptfall.game.items.generation import generate_item
from scriptfall.game.items.models import Rarity
from scriptfall.game.simulation import Simulation
from scriptfall.scripting.runtime import ScriptRuntime
from scriptfall.scripting.templates import TEMPLATES

PICKUP_LESSONS = (None, '04_loot_pickup.py', '13_fire_loot_filter.py')


def loot_game():
    game = Simulation(start='town')
    game.enemies.clear()
    game.width, game.height = 72, 56
    game.world.terrain = TileMap(9, 7, 8, tuple(tuple(
        Tile.WALL if x in (0, 4, 8) or y in (0, 6) else Tile.FLOOR
        for x in range(9)) for y in range(7)))
    game.world.objects.clear()
    game.world.discovered = {(x, y) for x in range(9) for y in range(7)}
    game.world.changed()
    game.player.x, game.player.y = game.world.terrain.center((3, 2))
    return game


def place(game, seed, cell):
    # Magic and base Intelligence satisfy both snippets' independent filters.
    item = generate_item('oak_staff', Rarity.MAGIC, 1, Random(seed))
    game.items.place(item, game.world.terrain.center(cell))
    return item


def lesson_runtime(game, tmp_path, lesson):
    if lesson is None:
        path = tmp_path / 'loot_hunter.py'
        path.write_text(TEMPLATES['Loot Hunter'])
    else:
        path = Path(__file__).resolve().parents[1] / 'scripts/examples' / lesson
    scriptfall.bind(game)
    return ScriptRuntime(path, game.logs.append)


@pytest.mark.parametrize('lesson', PICKUP_LESSONS)
def test_pickup_lesson_skips_blocked_nearest_and_reaches_legal_pickup(tmp_path, lesson):
    game = loot_game()
    blocked = place(game, 1, (5, 2))
    reachable = place(game, 2, (1, 5))
    runtime = lesson_runtime(game, tmp_path, lesson)
    assert scriptfall.world.nearest_item().id == blocked.id
    assert not scriptfall.world.is_visible(*game.items.ground[blocked.id].position)
    assert not scriptfall.world.path_to(*game.items.ground[blocked.id].position)
    runtime.update(0)
    assert not runtime.last_error, runtime.last_error
    assert game.commands.pending() == (MoveTo(*game.items.ground[reachable.id].position),)
    for tick in range(90):
        game.tick()
        if tick % 6 == 5:
            runtime.update(game.ticks)
            assert not runtime.last_error, runtime.last_error
    assert game.items.inventory.items() == (reachable,)
    assert blocked.id in game.items.ground
    assert not any(event.type == 'pickup_rejected' for event in game.events.views())


@pytest.mark.parametrize('lesson', PICKUP_LESSONS)
def test_pickup_lesson_leaves_full_inventory_and_ground_untouched(tmp_path, lesson):
    game = loot_game()
    ground = place(game, 1, (3, 2))
    for seed in range(game.items.inventory.capacity):
        game.items.inventory.add(generate_item('iron_sword', Rarity.COMMON, 1, Random(seed + 100)))
    before = game.items.inventory.items()
    runtime = lesson_runtime(game, tmp_path, lesson)
    runtime.update(0)
    assert not runtime.last_error, runtime.last_error
    assert not game.commands.pending()
    assert game.items.inventory.items() == before
    assert game.items.ground[ground.id].item == ground
