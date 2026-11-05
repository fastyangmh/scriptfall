"""Mutable world objects/discovery; snapshots reveal only discovered content."""
from dataclasses import dataclass
from functools import lru_cache
from math import dist
from scriptfall.game.dungeon.generation import DungeonConfig, DungeonGenerator, DungeonLayout
from scriptfall.game.dungeon.maps import Cell, MapView, Tile, TileMap, line_cells
from scriptfall.game.dungeon.themes import DEFAULT_THEME, DUNGEON_THEMES

INTERACTION_RANGE = 26
PERCEPTION_RANGE = 112


def visible_ground_placement(terrain, viewer, position, discovered, closed_doors):
    """A ground spell needs known floor, standing room and current sight from the hero."""
    cell = terrain.cell(*position)
    return (cell in discovered and dist(viewer, position) <= PERCEPTION_RANGE
            and terrain.can_stand(*position, closed_doors)
            and terrain.line_clear(terrain.cell(*viewer), cell, closed_doors))


@lru_cache(maxsize=16)
def _discovery_rays(radius: int):
    """Translation-invariant Bresenham geometry in the original scan order."""
    return tuple((x, y, line_cells((0, 0), (x, y)))
        for y in range(-radius, radius + 1)
        for x in range(-radius, radius + 1)
        if x * x + y * y <= radius * radius)


@dataclass(frozen=True)
class ObjectView:
    id: str
    kind: str
    name: str
    position: tuple[float, float]
    state: str
    effect: str = ''
    description: str = ''
    choices: tuple[tuple[str, str], ...] = ()
    wave: int = 0


@dataclass
class WorldObject:
    id: str
    kind: str
    name: str
    cell: Cell
    state: str
    effect: str = ''

    guardian_ids: tuple[int, ...] = ()
    wave: int = 0

    def view(self, terrain: TileMap) -> ObjectView:
        values = (self.id, self.kind, self.name, self.cell, self.state, self.effect, self.wave)
        if (terrain is not getattr(self, '_view_terrain', None)
                or values != getattr(self, '_view_values', None)):
            from scriptfall.game.dungeon.events import DUNGEON_EVENTS
            definition = DUNGEON_EVENTS.get(self.effect) if self.kind == 'event' else None
            self._view_cache = ObjectView(self.id, self.kind, self.name, terrain.center(self.cell), self.state, self.effect,
                definition.description if definition else '',
                (('accept', definition.accept_label), ('leave', 'Leave')) if definition and self.state in ('unused', 'available') else (), self.wave)
            self._view_values, self._view_terrain = values, terrain
        return self._view_cache


class WorldState:
    def __init__(self, kind: str = 'training') -> None:
        self.kind = kind
        self.name = 'Training room' if kind == 'training' else 'Town'
        self.terrain: TileMap | None = None
        self.layout: DungeonLayout | None = None
        self.objects: dict[str, WorldObject] = {}
        self.discovered: set[Cell] = set()
        self.revision = 0
        self._cached_view: MapView | None = None
        self._view_terrain: TileMap | None = None
        self._view_discovered: frozenset[Cell] = frozenset()
        self._view_tiles: tuple[tuple[Tile | None, ...], ...] = ()
        self._discovery_terrain: TileMap | None = None
        self._discovery_cache: dict[tuple[Cell, frozenset[Cell]], frozenset[Cell]] = {}
        self._explore_signature: tuple[Cell, int, int] | None = None
        self._explore_goal: tuple[float, float] | None = None
        self.mutator_ids = ()
        self.mutator_base_xp = 0
        self.run = 0
        self.objective = None
        self.completed_runs = 0
        self.failed_run_number: int | None = None
        self.boss_defeated_run: int | None = None
        self.normal_completed: set[int] = set()
        self.challenges_completed: set[int] = set()
        if kind == 'town':
            self.town()

    @property
    def closed_doors(self) -> frozenset[Cell]:
        return frozenset(o.cell for o in self.objects.values() if o.kind == 'door' and o.state == 'closed')

    def town(self) -> tuple[float, float]:
        self.objective = None
        self.mutator_ids = ()
        self.mutator_base_xp = 0
        self.kind, self.name, self.layout = 'town', 'Town', None
        self.terrain = TileMap(24, 16, 16, tuple(tuple(Tile.FLOOR if 0 < x < 23 and 0 < y < 15 else Tile.WALL
                                                   for x in range(24)) for y in range(16)))
        self.objects = {'town:entrance': WorldObject('town:entrance', 'entrance', 'Catacombs entrance', (12, 8), 'active')}
        from scriptfall.game.town import NPCS
        self.objects.update({n.id: WorldObject(n.id, 'npc', n.display_name, n.cell, 'active', n.role) for n in NPCS.values()})
        self.discovered = {(x, y) for y in range(16) for x in range(24)}
        self.changed()
        return self.terrain.center((11, 8))  # Within normal interaction distance.

    def enter(self, seed: int, config: DungeonConfig, tier: int = 1, *, theme: str = DEFAULT_THEME, challenge: int = 0) -> tuple[float, float]:
        layout = DungeonGenerator(seed, config, tier, theme=theme).generate()
        from scriptfall.game.challenges import modify_layout
        layout = modify_layout(layout, challenge)
        from scriptfall.game.dungeon.events import add_events
        layout = add_events(layout)
        from scriptfall.game.dungeon.mutators import select, prepare_layout
        self.mutator_ids = select(seed, tier, challenge)
        self.mutator_base_xp = 0
        layout = prepare_layout(layout, self.mutator_ids)
        self.layout, self.terrain = layout, layout.terrain
        self.kind, self.name = 'dungeon', DUNGEON_THEMES[theme].name
        self.run += 1
        self.failed_run_number = None
        self.boss_defeated_run = None
        self.objects = {}
        for index, placement in enumerate(layout.objects):
            kind = placement.kind
            name = placement.effect.title() + ' Shrine' if kind == 'shrine' else kind.title()
            if kind == 'event':
                from scriptfall.game.dungeon.events import DUNGEON_EVENTS
                name = DUNGEON_EVENTS[placement.effect].name
            state = 'closed' if kind == 'door' else 'locked' if kind == 'exit' else 'unused'
            if kind == 'event' and placement.effect in ('elite_hunt', 'trial_chamber'):
                state = 'available'
            key = f'run{self.run}:{kind}:{index}'
            self.objects[key] = WorldObject(key, kind, name, placement.cell, state, placement.effect)
        from scriptfall.game.dungeon.objectives import initialize
        initialize(self, config.objective)
        self.discovered = set()
        self.changed()
        return layout.terrain.center(layout.start)

    def changed(self) -> None:
        self.revision += 1
        self._cached_view = None

    def discover(self, position: tuple[float, float]) -> None:
        terrain = self.terrain
        if terrain is None or self.kind != 'dungeon':
            return
        px, py = terrain.cell(*position)
        if self._discovery_terrain is not terrain:
            self._discovery_cache.clear()
            self._discovery_terrain = terrain
        closed = self.closed_doors
        signature = ((px, py), closed)
        added = self._discovery_cache.get(signature)
        if added is None:
            added = self._discover_cells(terrain, (px, py), closed)
            if len(self._discovery_cache) >= 512:
                self._discovery_cache.clear()
            self._discovery_cache[signature] = added
        if not added <= self.discovered:
            self.discovered.update(added)
            self._cached_view = None

    @staticmethod
    def _discover_cells(terrain: TileMap, origin: Cell, closed: frozenset[Cell]) -> frozenset[Cell]:
        px, py = origin
        radius = int(PERCEPTION_RANGE / terrain.tile_size)
        added: set[Cell] = set()
        blocked = terrain.wall_cells() | closed
        inside = 0 <= px < terrain.width and 0 <= py < terrain.height
        # With both endpoints in bounds, every ray cell and diagonal corner is
        # in bounds too. Outside origins retain the original bounds checks.
        for dx, dy, ray in _discovery_rays(radius):
            if not (0 <= px + dx < terrain.width and 0 <= py + dy < terrain.height):
                continue
            previous = origin
            for rx, ry in ray:
                cell = (px + rx, py + ry)
                if cell[0] != previous[0] and cell[1] != previous[1]:
                    first, second = (cell[0], previous[1]), (previous[0], cell[1])
                    if ((first in blocked or second in blocked) if inside else
                            (not terrain.walkable(first, closed) or not terrain.walkable(second, closed))):
                        break
                added.add(cell)
                previous = cell
                if (cell in blocked if inside else not terrain.walkable(cell, closed)):
                    break
        return frozenset(added)

    def visible(self, viewer: tuple[float, float], position: tuple[float, float]) -> bool:
        terrain = self.terrain
        return (terrain is None or (dist(viewer, position) <= PERCEPTION_RANGE and
                terrain.line_clear(terrain.cell(*viewer), terrain.cell(*position), self.closed_doors)))

    def known(self, position: tuple[float, float]) -> bool:
        return self.terrain is None or self.terrain.cell(*position) in self.discovered

    def object_views(self) -> tuple[ObjectView, ...]:
        if self.terrain is None:
            return ()
        return tuple(o.view(self.terrain) for o in self.objects.values() if o.cell in self.discovered)

    def map_view(self) -> MapView | None:
        terrain = self.terrain
        if terrain is None:
            return None
        if self._cached_view is None:
            discovered = frozenset(self.discovered)
            if self._view_terrain is terrain:
                rows = list(self._view_tiles)
                changed_rows = {y for x, y in discovered ^ self._view_discovered
                                if 0 <= y < terrain.height}
                for y in changed_rows:
                    rows[y] = tuple(tile if (x, y) in discovered else None
                                    for x, tile in enumerate(terrain.tiles[y]))
                tiles = tuple(rows)
            else:
                tiles = tuple(tuple(tile if (x, y) in discovered else None for x, tile in enumerate(row))
                              for y, row in enumerate(terrain.tiles))
            self._view_terrain, self._view_discovered, self._view_tiles = terrain, discovered, tiles
            self._cached_view = MapView(self.name, self.kind, terrain.width, terrain.height,
                                       terrain.tile_size, tiles, self.closed_doors & self.discovered,
                                       discovered)
        return self._cached_view
