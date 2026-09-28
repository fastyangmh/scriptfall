"""Authoritative immutable terrain and detached discovered-map views."""
from dataclasses import dataclass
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

    def cell(self, x: float, y: float) -> Cell:
        return floor(x / self.tile_size), floor(y / self.tile_size)

    def center(self, cell: Cell) -> tuple[float, float]:
        return ((cell[0] + 0.5) * self.tile_size, (cell[1] + 0.5) * self.tile_size)

    def walkable(self, cell: Cell, closed: frozenset[Cell] = frozenset()) -> bool:
        x, y = cell
        return (0 <= x < self.width and 0 <= y < self.height
                and self.tiles[y][x] != Tile.WALL and cell not in closed)

    def can_stand(self, x: float, y: float, closed: frozenset[Cell], radius: float = 3) -> bool:
        return all(self.walkable(self.cell(x + dx, y + dy), closed)
                   for dx, dy in ((-radius, -radius), (-radius, radius), (radius, -radius), (radius, radius)))

    def line_clear(self, start: Cell, goal: Cell, closed: frozenset[Cell]) -> bool:
        cells = line_cells(start, goal)
        if not all(self.walkable(cell, closed) for cell in cells):
            return False
        # Do not see/shoot diagonally through two blocked tile corners.
        return all(first[0] == second[0] or first[1] == second[1] or
                   (self.walkable((first[0], second[1]), closed) and
                    self.walkable((second[0], first[1]), closed))
                   for first, second in zip(cells, cells[1:]))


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
