"""Deterministic four-neighbor A*, shared by player navigation and monsters."""
from heapq import heappop, heappush
from math import inf
from scriptfall.game.dungeon.maps import Cell, TileMap

NEIGHBORS = ((0, -1), (-1, 0), (1, 0), (0, 1))


def find_path(terrain: TileMap, start: Cell, goal: Cell,
              closed: frozenset[Cell] = frozenset(),
              allowed: frozenset[Cell] | None = None) -> tuple[Cell, ...]:
    def valid(cell: Cell) -> bool:
        return terrain.walkable(cell, closed) and (allowed is None or cell in allowed)

    if not valid(start) or not valid(goal):
        return ()
    frontier = [(0, 0, start)]
    costs = {start: 0}
    previous: dict[Cell, Cell] = {}
    while frontier:
        _, cost, cell = heappop(frontier)
        if cost != costs[cell]:
            continue
        if cell == goal:
            path = [goal]
            while path[-1] != start:
                path.append(previous[path[-1]])
            return tuple(reversed(path))
        for neighbor in terrain.walkable_neighbors(cell):
            new_cost = cost + 1
            if (neighbor not in closed and (allowed is None or neighbor in allowed)
                    and new_cost < costs.get(neighbor, inf)):
                costs[neighbor] = new_cost
                previous[neighbor] = cell
                heuristic = abs(goal[0] - neighbor[0]) + abs(goal[1] - neighbor[1])
                heappush(frontier, (new_cost + heuristic, new_cost, neighbor))
    return ()
