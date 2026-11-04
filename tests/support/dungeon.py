"""Reusable setup and drivers for dungeon tests."""
from scriptfall.game.dungeon.maps import Tile, TileMap
from scriptfall.game.dungeon.world import WorldState
from scriptfall.game.monsters.ai import MonsterAI
from scriptfall.game.simulation import Simulation
from scriptfall.scripting.api import PlayerAPI, WorldAPI


def terrain(rows: tuple[str, ...]) -> TileMap:
    symbols = {'#': Tile.WALL, '.': Tile.FLOOR, 'D': Tile.DOOR}
    return TileMap(len(rows[0]), len(rows), 16, tuple(tuple(symbols[c] for c in row) for row in rows))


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
