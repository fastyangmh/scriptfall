"""Authoritative immutable terrain and detached discovered-map views."""
from dataclasses import dataclass, field
from functools import lru_cache
from enum import StrEnum
from math import floor, isfinite

Cell = tuple[int, int]


class Tile(StrEnum):
    WALL = 'wall'
    FLOOR = 'floor'
    DOOR = 'door'


@dataclass(frozen=True)
class TileMap:
    width: int
    height: int
    tile_size: int
    tiles: tuple[tuple[Tile, ...], ...]
    # Terrain is immutable. Include closed doors in each key so opening a door
    # immediately changes visibility; never share this cache between maps.
    _sight: dict = field(default_factory=dict, init=False, repr=False, compare=False)
    _neighbors: dict = field(default_factory=dict, init=False, repr=False, compare=False)
    _walls: frozenset[Cell] | None = field(default=None, init=False, repr=False, compare=False)

    def wall_cells(self) -> frozenset[Cell]:
        """Immutable obstruction geometry, built only when needed."""
        if self._walls is None:
            object.__setattr__(self, '_walls', frozenset((x, y)
                for y, row in enumerate(self.tiles) for x, tile in enumerate(row)
                if tile == Tile.WALL))
        return self._walls

    def cell(self, x: float, y: float) -> Cell:
        return floor(x / self.tile_size), floor(y / self.tile_size)

    def center(self, cell: Cell) -> tuple[float, float]:
        return ((cell[0] + 0.5) * self.tile_size, (cell[1] + 0.5) * self.tile_size)

    def walkable(self, cell: Cell, closed: frozenset[Cell] = frozenset()) -> bool:
        x, y = cell
        return (0 <= x < self.width and 0 <= y < self.height
                and self.tiles[y][x] != Tile.WALL and cell not in closed)

    def walkable_neighbors(self, cell: Cell) -> tuple[Cell, ...]:
        """Static four-neighbor geometry in navigation's deterministic order.

        Callers still filter current closed doors and discovery. Cache only
        in-bounds origins so arbitrary outside queries cannot grow the cache.
        """
        neighbors = self._neighbors.get(cell)
        if neighbors is None:
            x, y = cell
            neighbors = tuple(candidate for candidate in
                ((x, y - 1), (x - 1, y), (x + 1, y), (x, y + 1))
                if self.walkable(candidate))
            if 0 <= x < self.width and 0 <= y < self.height:
                self._neighbors[cell] = neighbors
        return neighbors

    def can_stand(self, x: float, y: float, closed: frozenset[Cell], radius: float = 3) -> bool:
        return all(self.walkable(self.cell(x + dx, y + dy), closed)
                   for dx, dy in ((-radius, -radius), (-radius, radius), (radius, -radius), (radius, radius)))

    def line_clear(self, start: Cell, goal: Cell, closed: frozenset[Cell]) -> bool:
        # Bresenham tie choices can differ when a ray is reversed. Both actors
        # must agree on blocked corners; reuse one cache entry for either query.
        if goal < start:
            start, goal = goal, start
        key = (start, goal, closed)
        if key not in self._sight:
            if len(self._sight) >= 4096:
                self._sight.clear()
            self._sight[key] = (self._line_clear(start, goal, closed)
                                and self._line_clear(goal, start, closed))
        return self._sight[key]

    def _line_clear(self, start: Cell, goal: Cell, closed: frozenset[Cell]) -> bool:
        cells = line_cells(start, goal)
        if not all(self.walkable(cell, closed) for cell in cells):
            return False
        # Do not see/shoot diagonally through two blocked tile corners.
        return all(first[0] == second[0] or first[1] == second[1] or
                   (self.walkable((first[0], second[1]), closed) and
                    self.walkable((second[0], first[1]), closed))
                   for first, second in zip(cells, cells[1:]))


@lru_cache(maxsize=8192)
def line_cells(start: Cell, goal: Cell) -> tuple[Cell, ...]:
    """Integer Bresenham line in stable order, including endpoints."""
    x, y = start
    gx, gy = goal
    dx, dy = abs(gx - x), -abs(gy - y)
    sx, sy = (1 if x < gx else -1), (1 if y < gy else -1)
    error = dx + dy
    cells = []
    while True:
        cells.append((x, y))
        if (x, y) == goal:
            return tuple(cells)
        twice = 2 * error
        if twice >= dy:
            error += dy
            x += sx
        if twice <= dx:
            error += dx
            y += sy


@dataclass(frozen=True)
class MapView:
    name: str
    kind: str
    width: int
    height: int
    tile_size: int
    tiles: tuple[tuple[Tile | None, ...], ...]
    closed_doors: frozenset[Cell]
    discovered: frozenset[Cell]

    def is_walkable(self, x: float, y: float) -> bool:
        if not all(isfinite(v) for v in (x, y)):
            return False
        cx, cy = floor(x / self.tile_size), floor(y / self.tile_size)
        return (0 <= cx < self.width and 0 <= cy < self.height
                and self.tiles[cy][cx] in (Tile.FLOOR, Tile.DOOR)
                and (cx, cy) not in self.closed_doors)
