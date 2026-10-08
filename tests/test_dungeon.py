"""MVP-3 geometry, visibility, interactions, AI and public-script run tests."""
from dataclasses import FrozenInstanceError
from random import Random
import pytest
from scriptfall.game.commands import Attack, CastSkill, EnterDungeon, ExitDungeon, Explore, Interact, Move, EquipItem
from scriptfall.game.dungeon.generation import DungeonConfig, DungeonGenerator, MonsterPlacement
from scriptfall.game.dungeon.maps import Tile, TileMap
from scriptfall.game.dungeon.pathfinding import find_path
from scriptfall.game.dungeon.world import WorldObject, WorldState
from scriptfall.game.items.generation import generate_item
from scriptfall.game.items.models import Rarity
from scriptfall.game.monsters.ai import MonsterAI
from scriptfall.game.monsters.definitions import ELITES, MONSTERS
from scriptfall.game.monsters.spawning import spawn_monster
from scriptfall.game.simulation import Simulation
from scriptfall.scripting.api import PlayerAPI, WorldAPI
from scriptfall.scripting.runner import run_dungeon
from scriptfall.ui.input import click, interact_nearest


def terrain(rows: tuple[str, ...]) -> TileMap:
    symbols = {'#': Tile.WALL, '.': Tile.FLOOR, 'D': Tile.DOOR}
    return TileMap(len(rows[0]), len(rows), 16, tuple(tuple(symbols[c] for c in row) for row in rows))


def test_discovery_revisits_follow_door_changes_reset_and_map_replacement():
    world = WorldState()
    world.kind = 'dungeon'
    world.terrain = terrain(('########', '#..D...#', '########'))
    door = WorldObject('door', 'door', 'Door', (3, 1), 'closed')
    world.objects[door.id] = door
    origin = world.terrain.center((1, 1))
    world.discover(origin)
    closed = frozenset(world.discovered)
    assert (3, 1) in closed and (4, 1) not in closed
    world.discover(world.terrain.center((2, 1)))
    world.discovered.clear()
    world.discover(origin)
    assert world.discovered == closed
    closed_view = world.map_view()
    door.state = 'open'
    world.discover(origin)
    assert (6, 1) in world.discovered
    assert closed_view.tiles[1][6] is None
    assert world.map_view().tiles[1][6] == Tile.FLOOR
    door.state = 'closed'
    world.discovered.clear()
    world.discover(origin)
    assert world.discovered == closed
    door.state = 'open'
    world.discovered.clear()
    world.terrain = terrain(('########', '#..#...#', '########'))
    world.discover(origin)
    assert (4, 1) not in world.discovered
    assert world.map_view().tiles[1][3] == Tile.WALL

    # Seeing each adjacent wall must not reveal the floor behind their corner.
    world.terrain = terrain(('#####', '#.#.#', '##..#', '#...#', '#####'))
    world.discovered.clear()
    world.objects.clear()
    world.discover(world.terrain.center((1, 1)))
    assert (2, 1) in world.discovered and (1, 2) in world.discovered
    assert (2, 2) not in world.discovered
    assert WorldState._discover_cells(world.terrain, (-1, 1), frozenset()) == frozenset({(-1, 1)})
    large_tiles = TileMap(3, 3, 128, ((Tile.FLOOR,) * 3,) * 3)
    assert WorldState._discover_cells(large_tiles, (1, 1), frozenset()) == frozenset({(1, 1)})


def test_campaign_stops_on_script_error_and_preserves_diagnostics(tmp_path):
    script = tmp_path / 'broken.py'
    script.write_text('def update():\n    raise RuntimeError("campaign callback failed")\n')
    result = run_dungeon('warrior', 123, max_ticks=30000, script=script)
    assert not result.completed and result.ticks == 1
    assert any('[Script Error]' in event and 'campaign callback failed' in event
               for event in result.events)
    assert not any('Entered Ashen Catacombs' in event for event in result.events)


def test_public_paths_and_visibility_follow_discovery_doors_and_map_replacement():
    game = Simulation(start='town')
    game.enemies.clear()
    game.world.kind = 'dungeon'
    game.world.terrain = terrain(('########', '#..D...#', '########'))
    game.world.discovered = {(x, y) for y in range(3) for x in range(8)}
    door = WorldObject('door', 'door', 'Door', (3, 1), 'closed')
    game.world.objects = {door.id: door}
    game.player.x, game.player.y = game.world.terrain.center((2, 1))
    game.world.changed()
    world = WorldAPI(game.snapshot)
    goal = game.world.terrain.center((6, 1))
    assert not world.path_to(*goal) and not world.is_visible(*goal)
    assert world.can_interact(door.id)
    assert world.path_to(*game.world.terrain.center(door.cell))[-1] == game.player.view().position
    door.state = 'open'
    game.world.changed()
    assert world.path_to(*goal)[-1] == goal and world.is_visible(*goal)
    game.world.discovered.remove((4, 1))
    game.world.changed()
    assert not world.path_to(*goal) and not world.is_visible(*goal)
    game.world.discovered.add((4, 1))
    game.world.changed()
    assert world.path_to(*goal)[-1] == goal
    game.world.terrain = terrain(('########', '#..D#..#', '########'))
    game.world.changed()
    assert not world.path_to(*goal) and not world.is_visible(*goal)


def path_query_game():
    game = Simulation(start='town')
    game.enemies.clear()
    game.world.kind = 'dungeon'
    game.world.terrain = terrain(('########', '#..D...#', '########'))
    game.world.objects = {'door': WorldObject('door', 'door', 'Door', (3, 1), 'open')}
    game.world.discovered = {(x, y) for y in range(3) for x in range(8)}
    game.player.x, game.player.y = game.world.terrain.center((1, 1))
    game.world.changed()
    return game


def test_public_path_cache_reuses_tiles_but_reads_fresh_state(monkeypatch):
    from unittest.mock import Mock

    game = path_query_game()
    read = Mock(wraps=game.snapshot)
    world = WorldAPI(read)
    search = Mock(wraps=find_path)
    monkeypatch.setattr('scriptfall.scripting.api.find_path', search)
    goal = game.world.terrain.center((6, 1))
    path = world.path_to(*goal)
    assert path[0] == game.world.terrain.center((1, 1)) and path[-1] == goal
    for _ in range(100):
        assert world.path_to(*goal) is path
    assert read.call_count == 101 and search.call_count == 1
    game.player.x += 1  # The returned path begins at a tile center.
    assert world.path_to(goal[0] + 1, goal[1]) is path
    game.player.x, game.player.y = game.world.terrain.center((2, 1))
    moved = world.path_to(*goal)
    assert moved[0] == game.player.view().position and search.call_count == 2
    shorter_goal = game.world.terrain.center((5, 1))
    assert world.path_to(*shorter_goal)[-1] == shorter_goal and search.call_count == 3
    # Only the latest query is retained, including unsuccessful searches.
    assert world.path_to(*goal) == moved and search.call_count == 4
    assert world.path_to(*game.world.terrain.center((0, 0))) == ()
    calls = search.call_count
    assert world.path_to(*game.world.terrain.center((0, 0))) == () and search.call_count == calls
    assert world.path_to(float('nan'), 24) == world.path_to(float('inf'), 24) == ()
    assert search.call_count == calls


@pytest.mark.parametrize('change', ['door', 'discovery', 'same_size_discovery', 'terrain', 'view_identity'])
def test_public_path_cache_invalidates_changed_map_inputs(monkeypatch, change):
    from unittest.mock import Mock

    game = path_query_game()
    world = WorldAPI(game.snapshot)
    search = Mock(wraps=find_path)
    monkeypatch.setattr('scriptfall.scripting.api.find_path', search)
    goal = game.world.terrain.center((6, 1))
    initial = world.path_to(*goal)
    assert initial and search.call_count == 1
    if change == 'door':
        game.world.objects['door'].state = 'closed'
    elif change in ('discovery', 'same_size_discovery'):
        if change == 'same_size_discovery':
            game.world.discovered.remove((0, 0))
            game.world.discovered.remove((4, 1))
            game.world.changed()
            assert world.path_to(*goal) == ()
            game.world.discovered.add((4, 1))
            game.world.discovered.remove((0, 1))  # Same size, newly reachable corridor.
        else:
            game.world.discovered.remove((4, 1))
    elif change == 'terrain':
        game.world.terrain = terrain(('########', '#..D#..#', '########'))
    # A new equal-valued immutable map view must replace the previous context too.
    game.world.changed()
    before = search.call_count
    current = world.path_to(*goal)
    assert search.call_count == before + 1
    assert current == (initial if change in ('same_size_discovery', 'view_identity') else ())
    assert world.path_to(*goal) is current and search.call_count == before + 1
    if change == 'door':
        # Negative results must invalidate immediately when the door opens.
        game.world.objects['door'].state = 'open'
        game.world.changed()
        assert world.path_to(*goal) == initial and search.call_count == before + 2


def test_public_paths_without_a_map_preserve_exact_positions():
    game = Simulation()
    world = WorldAPI(game.snapshot)
    goal = (100.25, 88.75)
    assert world.path_to(*goal) == (game.player.view().position, goal)
    game.player.x += .5
    assert world.path_to(*goal) == (game.player.view().position, goal)


@pytest.mark.parametrize('cache', ['_path_cache', '_terrain_cache'])
def test_interrupted_query_cache_publication_never_pairs_old_keys_with_new_values(cache):
    from dataclasses import replace

    class InterruptedWorldAPI(WorldAPI):
        interrupt = None
        def __setattr__(self, name, value):
            super().__setattr__(name, value)
            if name == self.interrupt:
                self.interrupt = None
                raise RuntimeError('interrupted cache publication')

    game = path_query_game()
    initial = game.snapshot()
    current = [initial]
    world = InterruptedWorldAPI(lambda: current[0])
    goal = game.world.terrain.center((6, 1))
    expected = world.path_to(*goal)
    world.interrupt = cache
    if cache == '_terrain_cache':
        current[0] = replace(initial, map_view=replace(initial.map_view, closed_doors=frozenset({(3, 1)})))
        query = goal
    else:
        query = game.world.terrain.center((5, 1))
    with pytest.raises(RuntimeError, match='interrupted cache publication'):
        world.path_to(*query)
    current[0] = initial
    assert world.path_to(*goal) == expected


def test_object_views_follow_mutation_and_remain_detached():
    grid = terrain(('#####', '#...#', '#####'))
    obj = WorldObject('door', 'door', 'Door', (1, 1), 'closed')
    original = obj.view(grid)
    obj.id, obj.kind, obj.name = 'shrine', 'shrine', 'Blessed Shrine'
    obj.cell, obj.state, obj.effect = (3, 1), 'unused', 'blessing'
    current = obj.view(grid)
    assert (current.id, current.kind, current.name, current.position, current.state, current.effect) == (
        'shrine', 'shrine', 'Blessed Shrine', grid.center((3, 1)), 'unused', 'blessing')
    assert (original.id, original.kind, original.name, original.position, original.state, original.effect) == (
        'door', 'door', 'Door', grid.center((1, 1)), 'closed', '')
    bigger = TileMap(grid.width, grid.height, 32, grid.tiles)
    assert obj.view(bigger).position == bigger.center((3, 1))
    assert obj.view(grid) == current


def test_cached_visibility_tracks_doors_and_map_identity():
    grid = terrain(('#####', '#.D.#', '#####'))
    wall = terrain(('#####', '#.#.#', '#####'))
    closed = frozenset({(2, 1)})
    for _ in range(2):
        assert not grid.line_clear((1, 1), (3, 1), closed)
        assert grid.line_clear((1, 1), (3, 1), frozenset())
        assert not wall.line_clear((1, 1), (3, 1), frozenset())
    assert not grid.line_clear((1, 1), (3, 1), closed)


def test_exploration_cache_tracks_discovery_and_door_changes():
    from scriptfall.game.dungeon.navigation import exploration_goal
    world = WorldState()
    world.terrain = terrain(('######', '#....#', '######'))
    world.discovered = {(x, y) for y in range(3) for x in range(6)} - {(4, 1)}
    world.objects = {'door': WorldObject('door', 'door', 'Door', (2, 1), 'open')}
    first, second = world.terrain.center((1, 1)), world.terrain.center((2, 1))
    expected = world.terrain.center((3, 1))
    assert exploration_goal(world, first) == expected
    assert exploration_goal(world, second) == expected
    assert exploration_goal(world, first) == expected
    world.objects['door'].state = 'closed'
    world.changed()
    assert exploration_goal(world, first) == first
    world.objects['door'].state = 'open'
    world.changed()
    assert exploration_goal(world, first) == expected
    world.discovered.add((4, 1))
    assert exploration_goal(world, first) is None


def test_exploration_tracks_same_size_discovery_changes_and_frontier_origins():
    from scriptfall.game.dungeon.navigation import exploration_goal
    world = WorldState()
    world.terrain = terrain(('########', '#......#', '#......#', '########'))
    world.discovered = {(x, y) for y in range(4) for x in range(8)} - {(6, 1)}
    first = world.terrain.center((1, 1))
    assert exploration_goal(world, first) == world.terrain.center((5, 1))
    world.discovered.remove((2, 1))
    world.discovered.add((6, 1))
    assert exploration_goal(world, first) == world.terrain.center((2, 2))
    world.discovered.add((2, 1))
    assert exploration_goal(world, first) is None
    assert exploration_goal(world, world.terrain.center((6, 2))) is None
    world.terrain = terrain(('####', '#..#', '####'))
    world.discovered = {(x, y) for y in range(3) for x in range(4)} - {(1, 0)}
    # The current cell is excluded as a frontier. From the other cell it is
    # a frontier, so a completed search must not certify this entire region.
    first, second = world.terrain.center((1, 1)), world.terrain.center((2, 1))
    assert exploration_goal(world, first) is None
    assert exploration_goal(world, second) == first


def arena(class_id: str = 'warrior') -> Simulation:
    game = Simulation(class_id)
    game.world = WorldState()
    game.world.kind, game.world.name = 'dungeon', 'Test dungeon'
    game.world.terrain = terrain(('########', '#......#', '#......#', '#......#', '#......#', '########'))
    game.world.discovered = {(x, y) for y in range(6) for x in range(8)}
    game.width, game.height = 128, 96
    game.player.x, game.player.y = game.world.terrain.center((2, 2))
    game.enemies.clear()
    game.ai = MonsterAI()
    return game


def apis(game: Simulation) -> tuple[PlayerAPI, WorldAPI]:
    return PlayerAPI(game.snapshot, game.commands.submit), WorldAPI(game.snapshot, game.commands.submit)


def test_legendary_audit_all_four_affixes_reach_api():
    game = Simulation()
    rng = Random(12345)
    for base, rarity in zip(('iron_sword', 'short_bow', 'oak_staff', 'copper_ring'), Rarity):
        item = generate_item(base, rarity, 12, rng)
    game.items.place(item, (65, 105))
    view = apis(game)[1].nearest_item()
    assert item == generate_item('copper_ring', Rarity.LEGENDARY, 12, replay_legendary_rng())
    assert len(item.affixes) == len(view.affixes) == 4
    assert {a.family for a in view.affixes} == {'armor', 'attack_speed', 'dexterity', 'strength'}
    assert dict(view.stats) == {'max_health': 5, 'armor': 7, 'dexterity': 8, 'attack_speed_percent': .0942, 'strength': 6}


def replay_legendary_rng() -> Random:
    rng = Random(12345)
    for base, rarity in zip(('iron_sword', 'short_bow', 'oak_staff'), tuple(Rarity)[:3]):
        generate_item(base, rarity, 12, rng)
    return rng


@pytest.mark.parametrize('seed', [7, 123, 12345])
def test_generation_determinism_constraints_connectivity(seed):
    config = DungeonConfig()
    layout = DungeonGenerator(seed, config).generate()
    assert layout == DungeonGenerator(seed, config).generate()
    assert config.min_rooms <= len(layout.rooms) <= config.max_rooms
    for index, room in enumerate(layout.rooms):
        assert room.x >= 2 and room.y >= 2
        assert room.x + room.width <= config.width - 2
        assert room.y + room.height <= config.height - 2
        assert not any(room.overlaps(other) for other in layout.rooms[index + 1:])
        assert find_path(layout.terrain, layout.start, room.center)
    assert find_path(layout.terrain, layout.start, layout.rooms[layout.boss_room].center)
    assert find_path(layout.terrain, layout.rooms[layout.boss_room].center, layout.exit)
    distances = {room.id: len(find_path(layout.terrain, layout.start, room.center)) for room in layout.rooms}
    assert distances[layout.boss_room] == max(distances.values())
    assert {'door', 'chest', 'shrine', 'exit'} <= {o.kind for o in layout.objects}
    assert {'healing', 'power'} <= {o.effect for o in layout.objects if o.kind == 'shrine'}
    assert {m.elite for m in layout.monsters if m.elite} == {'fast', 'armored'}
    from scriptfall.game.dungeon.themes import DUNGEON_THEMES
    theme = DUNGEON_THEMES[layout.theme]
    from unittest.mock import patch
    with patch('scriptfall.game.monsters.archetypes.compose', side_effect=lambda x:x):
        legacy = DungeonGenerator(seed, config).generate()
    assert {m.monster_id for m in legacy.monsters} == set(theme.monster_pool) | {theme.boss_id}
    assert {m.monster_id for m in layout.monsters} <= set(theme.spawn_pool) | {theme.boss_id}
    assert len(layout.monsters) == len(legacy.monsters)
    for monster in layout.monsters:
        assert layout.rooms[monster.room_id].contains(monster.cell)
        assert monster.room_id != layout.start_room
    boss = next(m for m in layout.monsters if m.monster_id == 'grave_warden')
    assert boss.room_id == layout.boss_room


def test_seeds_differ_and_generation_owns_rng():
    first, second = DungeonGenerator(7).generate(), DungeonGenerator(123).generate()
    assert first.terrain != second.terrain
    assert first.monsters != second.monsters
    with pytest.raises(FrozenInstanceError):
        first.rooms[0].x = 100
    with pytest.raises(TypeError):
        first.terrain.tiles[0][0] = Tile.FLOOR


@pytest.mark.parametrize('config', [dict(min_rooms=1), dict(max_rooms=3), dict(tile_size=0), dict(width=4)])
def test_bad_generation_config(config):
    with pytest.raises(ValueError):
        DungeonConfig(**config)


def test_impossible_room_constraints_fail_explicitly():
    with pytest.raises(ValueError, match='Cannot fit'):
        DungeonGenerator(123, DungeonConfig(width=18, height=18, min_rooms=8, max_rooms=8, attempts=20)).generate()


def test_pathfinding_closed_doors_unreachable_and_stable():
    grid = terrain(('#######', '#..D..#', '#######'))
    assert find_path(grid, (1, 1), (5, 1)) == ((1, 1), (2, 1), (3, 1), (4, 1), (5, 1))
    assert find_path(grid, (1, 1), (5, 1), frozenset({(3, 1)})) == ()
    assert find_path(grid, (1, 1), (0, 0)) == ()
    assert find_path(grid, (0, 0), (1, 1)) == ()
    assert find_path(grid, (1, 1), (1, 1)) == ((1, 1),)
    assert not grid.walkable((-1, 1))
    assert grid.walkable((3, 1))
    assert not grid.walkable((3, 1), frozenset({(3, 1)}))


def test_astar_routes_around_wall_deterministically():
    grid = terrain(('#######', '#..#..#', '#.....#', '#######'))
    path = find_path(grid, (1, 1), (5, 1))
    assert path == find_path(grid, (1, 1), (5, 1))
    assert (3, 1) not in path
    assert (3, 2) in path
    assert all(grid.walkable(cell) for cell in path)


def test_corner_visibility_does_not_see_or_shoot_through_walls():
    grid = terrain(('####', '#.##', '##.#', '####'))
    assert not grid.line_clear((1, 1), (2, 2), frozenset())
    game = arena('mage')
    game.world.terrain = terrain(('########', '#..#...#', '#..#...#', '#..#...#', '#..#...#', '########'))
    enemy = spawn_monster(101, MonsterPlacement('skeleton', (5, 2), 0), game.world.terrain)
    game.enemies.append(enemy)
    assert not apis(game)[1].enemies()
    game.commands.submit(CastSkill('fireball', enemy.id))
    game.tick()
    assert enemy.hp == enemy.max_hp
    assert 'invalid target' in game.logs[-1]


def test_keyboard_collision_and_door_interaction_match_navigation_rules():
    game = arena()
    grid = terrain(('#######', '#..D..#', '#######'))
    game.world.terrain = grid
    game.world.discovered = {(x, y) for y in range(3) for x in range(7)}
    game.world.objects['door'] = WorldObject('door', 'door', 'Door', (3, 1), 'closed')
    game.player.x, game.player.y = grid.center((1, 1))
    game.commands.submit(Move(1, 0))
    for _ in range(60):
        game.tick()
    assert game.player.x < 48 - 2
    assert game.world.closed_doors == frozenset({(3, 1)})
    player, world = apis(game)
    assert not world.is_walkable(*grid.center((3, 1)))
    old = world.doors()[0]
    player.interact(old)
    game.tick()
    assert old.state == 'closed'
    assert world.doors()[0].state == 'open'
    assert world.is_walkable(*grid.center((3, 1)))
    for _ in range(60):
        game.tick()
    assert game.player.x > 80
    assert game.player.x < 96  # Outer wall still blocks.


def test_move_to_paths_without_teleport_and_does_not_auto_open():
    game = arena()
    grid = terrain(('#######', '#..D..#', '#######'))
    game.world.terrain = grid
    game.world.objects['door'] = WorldObject('door', 'door', 'Door', (3, 1), 'closed')
    game.world.discovered = {(x, y) for y in range(3) for x in range(7)}
    game.player.x, game.player.y = grid.center((1, 1))
    player, world = apis(game)
    before = player.position
    player.move_to(*grid.center((5, 1)))
    assert player.position == before
    game.tick()
    assert player.position == before
    assert game.world.objects['door'].state == 'closed'
    assert 'unreachable' in game.logs[-1]
    game.world.objects['door'].state = 'open'
    game.world.changed()
    player.move_to(*grid.center((5, 1)))
    game.tick()
    assert player.position != grid.center((5, 1))
    for _ in range(90):
        game.tick()
    assert player.position == pytest.approx(grid.center((5, 1)))
    assert world.path_to(*grid.center((0, 0))) == ()


def test_navigation_does_not_reverse_for_target_tile_boundary_jitter():
    game = arena()
    for tick in range(80):
        goal = (90, 47.99 if tick % 2 else 48.01)
        assert game.navigator.advance(game.player, goal, 1 / 60, game.world, game._move, player=True, chase=True)
    assert game.player.x > 75


def test_town_entry_commands_and_hidden_content():
    game = Simulation(start='town', seed=123)
    player, world = apis(game)
    assert world.in_town()
    assert world.current_map() == 'Town'
    assert all(e.monster_id == "training_dummy" for e in world.enemies())
    world.enter_dungeon()
    assert game.world.kind == 'town'
    assert game.commands.drain() == (EnterDungeon(),)
    world.enter_dungeon()
    game.tick()
    assert world.in_dungeon()
    assert world.current_map() == 'Ashen Catacombs'
    assert not any(e.is_boss for e in world.enemies())
    assert world.exit() is None
    assert not world.exit_available()
    boss = next(e for e in game.enemies if e.is_boss)
    assert not world.is_walkable(boss.x, boss.y)
    assert not world.path_to(boss.x, boss.y)
    assert len(game.world.discovered) < game.world.terrain.width * game.world.terrain.height
    view = game.snapshot().map_view
    with pytest.raises(FrozenInstanceError):
        view.kind = 'town'
    with pytest.raises(TypeError):
        view.tiles[0][0] = Tile.FLOOR
    assert player.position == game.world.terrain.center(game.world.layout.start)


def test_entry_requires_nearby_portal_and_dead_actor_is_rejected():
    game = Simulation(start='town')
    game.commands.submit(EnterDungeon('bad seed'))
    game.tick()
    assert game.world.kind == 'town'
    assert 'seed must be an integer' in game.logs[-1]
    game.player.x, game.player.y = 40, 40
    game.commands.submit(EnterDungeon())
    game.tick()
    assert game.world.kind == 'town'
    assert 'out of interaction range' in game.logs[-1]
    game.player.hp = 0
    game.commands.submit(EnterDungeon())
    game.tick()
    assert 'player is dead' in game.logs[-1]


def test_interaction_manual_api_parity_and_immutability():
    game = Simulation(start='town')
    player, world = apis(game)
    portal = world.entrance()
    player.interact(portal)
    assert game.commands.drain() == (interact_nearest(game.snapshot()),)
    assert click(game.snapshot(), *portal.position) == Interact(portal.id)
    assert world.can_interact(portal)
    with pytest.raises(FrozenInstanceError):
        portal.state = 'used'
    player.explore()
    world.exit_dungeon()
    assert game.commands.drain() == (Explore(), ExitDungeon())
    player.interact('undiscovered')
    game.tick()
    assert 'unknown or undiscovered' in game.logs[-1]


def test_exploration_moves_with_normal_speed_and_pauses_for_enemies():
    game = Simulation(start='town', seed=123)
    game.commands.submit(EnterDungeon())
    game.tick()
    game.enemies.clear()
    before = game.player.view().position
    game.commands.submit(Explore())
    game.tick()
    after = game.player.view().position
    assert 0 < ((before[0] - after[0]) ** 2 + (before[1] - after[1]) ** 2) ** 0.5 <= game.player.speed / 60 + 1e-9
    assert game._exploring
    cell = game.world.terrain.cell(*after)
    enemy = spawn_monster(999, MonsterPlacement('skeleton', cell, 0), game.world.terrain)
    game.enemies.append(enemy)
    game.tick()
    assert not game._exploring
    assert game._destination is None


def test_discovery_hides_objects_items_and_guessed_interactions():
    game = Simulation(start='town', seed=123)
    game.commands.submit(EnterDungeon())
    game.tick()
    player, world = apis(game)
    hidden = next(o for o in game.world.objects.values() if o.cell not in game.world.discovered)
    player.interact(hidden.id)
    game.tick()
    assert 'undiscovered' in game.logs[-1]
    item = generate_item('iron_sword', Rarity.COMMON, 1, Random(0))
    boss = next(e for e in game.enemies if e.is_boss)
    game.items.place(item, (boss.x, boss.y))
    assert world.items() == ()
    old = game.snapshot().map_view
    game.player.x, game.player.y = boss.x, boss.y
    game.world.discover((boss.x, boss.y))
    assert world.nearest_item().id == item.id
    assert game.snapshot().map_view != old
    assert not old.is_walkable(boss.x, boss.y)


def test_five_monsters_and_elite_modifiers_use_existing_stats():
    assert len([m for m in MONSTERS.values() if not m.boss]) == 16
    assert set(ELITES) == {'fast', 'armored', 'vampiric', 'fire_enchanted', 'frozen', 'teleporting',
                           'volatile', 'warden', 'pursuer', 'arcane_zone'}
    grid = arena().world.terrain
    plain = spawn_monster(1, MonsterPlacement('skeleton', (2, 2), 0), grid)
    fast = spawn_monster(2, MonsterPlacement('skeleton', (2, 2), 0, 'fast'), grid)
    armored = spawn_monster(3, MonsterPlacement('skeleton', (2, 2), 0, 'armored'), grid)
    assert fast.speed == plain.speed * 1.5
    assert fast.stats.derived.attack_speed == 1.4
    assert armored.stats.derived.armor == plain.stats.derived.armor + 18
    assert armored.max_hp == plain.max_hp * 1.4
    assert armored.hp == armored.max_hp
    assert fast.name == 'Fast Skeleton'


def test_melee_ai_chases_attacks_and_returns():
    game = arena()
    enemy = spawn_monster(101, MonsterPlacement('skeleton', (5, 2), 0), game.world.terrain)
    game.enemies.append(enemy)
    x = enemy.x
    game.tick()
    assert enemy.x < x
    assert game.ai.brains[101].state == 'chase'
    enemy.x, enemy.y = game.player.x + 10, game.player.y
    game.tick()
    assert game.player.hp < game.player.max_hp
    assert game.ai.brains[101].state == 'attack'
    game.player.x = 500
    game.tick()
    assert game.ai.brains[101].state in ('return', 'idle')


def test_ranged_ai_repositions_and_elemental_attack_uses_pipeline():
    game = arena()
    enemy = spawn_monster(101, MonsterPlacement('cultist', (3, 2), 0), game.world.terrain)
    game.enemies.append(enemy)
    distance = enemy.distance(game.player)
    game.tick()
    assert enemy.distance(game.player) > distance
    assert game.ai.brains[101].state == 'reposition'
    assert game.player.hp == 98  # Fire ignores warrior armor.
    assert game.damage_events[-1].damage_type == 'fire'


def test_monster_cannot_move_or_attack_through_closed_door():
    game = arena()
    game.world.terrain = terrain(('########', '#..D...#', '########'))
    game.world.objects['door'] = WorldObject('door', 'door', 'Door', (3, 1), 'closed')
    game.player.x, game.player.y = game.world.terrain.center((1, 1))
    enemy = spawn_monster(101, MonsterPlacement('skeleton_archer', (5, 1), 0), game.world.terrain)
    game.enemies.append(enemy)
    for _ in range(180):
        game.tick()
    assert game.player.hp == game.player.max_hp
    assert (enemy.x, enemy.y) == game.world.terrain.center((5, 1))


def test_boss_special_behavior_summons_on_simulation_time():
    game = arena()
    boss = spawn_monster(101, MonsterPlacement('grave_warden', (5, 3), 0), game.world.terrain)
    game.enemies.append(boss)
    for _ in range(119):
        game.tick()
    assert len(game.enemies) == 1
    game.tick()
    assert len(game.enemies) == 3
    assert all(e.monster_id == 'skeleton' for e in game.enemies[1:])
    assert '[Boss] Grave Warden summons Skeletons' in game.logs


def test_boss_defeat_unlocks_exit_and_returns_with_equipment():
    game = arena()
    game.world.objects['exit'] = WorldObject('exit', 'exit', 'Exit', (3, 2), 'locked')
    game.commands.submit(ExitDungeon())
    game.tick()
    assert 'exit locked' in game.logs[-1]
    boss = spawn_monster(101, MonsterPlacement('grave_warden', (3, 2), 0), game.world.terrain)
    boss.hp = 1
    game.enemies.append(boss)
    sword = generate_item('iron_sword', Rarity.COMMON, 1, Random(0))
    game.items.inventory.add(sword)
    game.commands.submit(EquipItem(sword.id))
    game.commands.submit(Attack(boss.id))
    game.tick()
    assert boss.hp == 0
    assert game.world.objects['exit'].state == 'active'
    assert sum(isinstance(g.item, type(sword)) for g in game.items.ground.values()) == 3
    assert sum(hasattr(g.item, "amount") for g in game.items.ground.values()) == 1
    assert any('exit unlocked' in e for e in game.logs)
    game.commands.submit(ExitDungeon())
    game.tick()
    assert game.world.kind == 'town'
    assert game.world.completed_runs == 1
    assert game.player.damage == 23 + 1.5 * (game.progression.level - 1)
    assert not game.items.ground


def test_chest_once_and_deterministic_existing_loot():
    games = [arena(), arena()]
    for game in games:
        game.world.objects['chest'] = WorldObject('chest', 'chest', 'Chest', (3, 2), 'unused')
        game.commands.submit(Interact('chest'))
        game.tick()
        assert len(game.items.ground) == 2
        old = game.items.ground_views()
        game.commands.submit(Interact('chest'))
        game.tick()
        assert game.items.ground_views() == old
        assert 'already opened' in game.logs[-1]
    assert games[0].items.ground_views() == games[1].items.ground_views()


@pytest.mark.parametrize('effect', ['healing', 'power'])
def test_shrine_once_and_temporary_expiration_preserves_equipment(effect):
    game = arena()
    game.world.objects['shrine'] = WorldObject('shrine', 'shrine', 'Shrine', (3, 2), 'unused', effect)
    game.player.hp = 10
    sword = generate_item('iron_sword', Rarity.COMMON, 1, Random(0))
    game.items.inventory.add(sword)
    game.commands.submit(Interact('shrine'))
    game.commands.submit(EquipItem(sword.id))
    game.tick()
    assert game.world.objects['shrine'].state == 'used'
    if effect == 'healing':
        assert game.player.hp == game.player.max_hp
    else:
        assert game.player.damage == 33
        assert game.player.effects[0].remaining == 12
        for _ in range(120):
            game.tick(0.1)
        assert game.player.damage == 23
        assert not game.player.effects
    game.commands.submit(Interact('shrine'))
    game.tick()
    assert 'already used' in game.logs[-1]


def test_full_public_script_deterministic_replay():
    first = run_dungeon('warrior', 123)
    assert run_dungeon('warrior', 123) == first
