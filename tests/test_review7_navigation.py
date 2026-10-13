"""Exact MoveTo endpoints obey the same collision footprint as movement."""
from math import dist
from unittest.mock import patch

import pytest

from scriptfall.game.dungeon.pathfinding import find_path
from scriptfall.game.dungeon.world import WorldObject
from scriptfall.game.simulation import Simulation, STEP
from scriptfall.scripting.api import PlayerAPI, WorldAPI


NAVIGATION_FAILURE = '[Navigation] destination unreachable or undiscovered'


def town_game(position=(20, 40)):
    game = Simulation(start='town')
    game.enemies.clear()
    game.player.x, game.player.y = position
    assert game.world.terrain.can_stand(*position, game.world.closed_doors)
    game.logs.clear()
    return game, PlayerAPI(game.snapshot, game.commands.submit)


def finish_navigation(game, player, goal):
    for _ in range(32):
        before = player.position
        game.tick()
        assert dist(before, player.position) <= game.player.speed * STEP + 1e-9
        if game._destination is None:
            break
    assert game._destination is None
    assert player.position == pytest.approx(goal, abs=1e-8)
    assert NAVIGATION_FAILURE not in game.logs


@pytest.mark.parametrize('start,goal', [
    ((20, 40), (17, 40)),
    ((40, 20), (40, 17)),
    ((20, 20), (17, 17)),
    ((364, 40), (365, 40)),
    ((40, 236), (40, 237)),
], ids=['left-wall', 'top-wall', 'corner', 'right-boundary', 'bottom-boundary'])
def test_public_move_to_rejects_floor_coordinate_with_blocked_footprint(start, goal):
    game, player = town_game(start)
    terrain = game.world.terrain
    world = WorldAPI(game.snapshot)
    assert world.is_walkable(*goal)
    assert not terrain.can_stand(*goal, game.world.closed_doors)
    # path_to describes reachable tile centers, not exact-coordinate clearance.
    assert world.path_to(*goal)[-1] == terrain.center(terrain.cell(*goal))

    player.move_to(*goal)
    game.tick()
    assert game._destination is None
    assert player.position == start
    assert list(game.logs) == [NAVIGATION_FAILURE]
    for _ in range(3):
        game.tick()
    assert player.position == start
    assert list(game.logs) == [NAVIGATION_FAILURE]


@pytest.mark.parametrize('start,goal', [
    ((20, 40), (19, 40)),
    ((40, 20), (40, 19)),
    ((20, 20), (19, 19)),
    ((364, 40), (364.999, 40)),
    ((24, 40), (37.25, 41.75)),
], ids=['left-touch', 'top-touch', 'corner-touch', 'right-inside', 'non-center'])
def test_public_move_to_reaches_legal_exact_coordinate_without_projection(start, goal):
    game, player = town_game(start)
    assert game.world.terrain.can_stand(*goal, game.world.closed_doors)
    player.move_to(*goal)
    finish_navigation(game, player, goal)


def test_closed_door_footprint_rejects_and_opening_allows_same_destination():
    game, player = town_game((40, 40))
    door = WorldObject('edge:door', 'door', 'Door', (1, 2), 'closed')
    game.world.objects[door.id] = door
    game.world.changed()
    goal = (34, 40)
    terrain = game.world.terrain
    assert terrain.walkable(terrain.cell(*goal), game.world.closed_doors)
    assert not terrain.can_stand(*goal, game.world.closed_doors)

    player.move_to(*goal)
    game.tick()
    assert game._destination is None and player.position == (40, 40)
    assert door.state == 'closed' and list(game.logs) == [NAVIGATION_FAILURE]

    door.state = 'open'
    game.world.changed()
    game.logs.clear()
    player.move_to(*goal)
    finish_navigation(game, player, goal)


def test_new_endpoint_obstruction_discards_active_waypoints_and_legal_goal_resumes():
    game, player = town_game((40, 40))
    goal = (78, 40)
    player.move_to(*goal)
    game.tick()
    assert game.navigator.routes[game.player.id].points
    before = player.position
    # This door overlaps the goal's footprint, but not its tile or tile route.
    door = WorldObject('edge:door', 'door', 'Door', (5, 2), 'closed')
    game.world.objects[door.id] = door
    game.world.changed()
    terrain = game.world.terrain
    assert find_path(terrain, terrain.cell(*before), terrain.cell(*goal),
                     game.world.closed_doors, game.world.discovered)
    assert not terrain.can_stand(*goal, game.world.closed_doors)

    game.tick()
    assert player.position == before and game._destination is None
    route = game.navigator.routes[game.player.id]
    assert route.failed and not route.points
    assert list(game.logs) == [NAVIGATION_FAILURE]

    # A legal point in the same tile immediately replaces the failed route.
    game.logs.clear()
    player.move_to(76, 40)
    game.tick()
    assert player.position != before and game._destination == (76, 40)
    assert not game.navigator.routes[game.player.id].failed
    finish_navigation(game, player, (76, 40))


def test_endpoint_failure_uses_bounded_retry_and_new_same_tile_goal_is_immediate():
    game, player = town_game()
    with patch('scriptfall.game.dungeon.navigation.find_path', wraps=find_path) as search:
        for _ in range(5):
            assert not game.navigator.advance(game.player, (17, 40), STEP,
                                              game.world, game._move, player=True)
        assert search.call_count == 1 and player.position == (20, 40)
        route = game.navigator.routes[game.player.id]
        assert route.failed and not route.points
        assert game.navigator.advance(game.player, (19, 40), STEP,
                                      game.world, game._move, player=True)
        assert search.call_count == 2 and player.position == (19, 40)


def test_public_move_to_still_rejects_unknown_legal_floor():
    game, player = town_game((24, 40))
    game.world.discovered = {(1, 2)}
    game.world.changed()
    assert game.world.terrain.can_stand(56, 40, game.world.closed_doors)
    assert not WorldAPI(game.snapshot).path_to(56, 40)
    player.move_to(56, 40)
    game.tick()
    assert player.position == (24, 40) and game._destination is None
    assert list(game.logs) == [NAVIGATION_FAILURE]


def test_mapless_move_to_preserves_existing_bounded_fallback():
    game = Simulation()
    game.enemies.clear()
    assert game.world.terrain is None
    game.player.x, game.player.y = 10, 40
    player = PlayerAPI(game.snapshot, game.commands.submit)
    player.move_to(-100, 40)
    finish_navigation(game, player, (8, 40))
    assert not game.navigator.routes
