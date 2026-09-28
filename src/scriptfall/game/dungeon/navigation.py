"""Cached tile-center navigation and a small deterministic exploration policy."""
from collections import deque
from dataclasses import dataclass
from math import dist
from typing import TYPE_CHECKING, Callable
from scriptfall.game.dungeon.maps import Cell
from scriptfall.game.dungeon.pathfinding import NEIGHBORS, find_path
from scriptfall.game.dungeon.world import WorldState

if TYPE_CHECKING:
    from scriptfall.game.models import Entity


@dataclass
class Route:
    goal: tuple[float, float]
    revision: int
    points: deque[tuple[float, float]]


class Navigator:
    def __init__(self) -> None:
        self.routes: dict[int, Route] = {}

    def clear(self, entity_id: int) -> None:
        self.routes.pop(entity_id, None)

    def advance(self, entity: 'Entity', goal: tuple[float, float], dt: float, world: WorldState,
                move: Callable[['Entity', float, float, float], None], player: bool = False,
                chase: bool = False) -> bool:
        terrain = world.terrain
        if terrain is None:
            move(entity, goal[0] - entity.x, goal[1] - entity.y, dt)
            return True
        route = self.routes.get(entity.id)
        # Pursuit tolerates one-cell target jitter while finishing waypoints;
        # explicit navigation immediately honors a changed destination.
        goal_cell = terrain.cell(*goal)
        old_cell = terrain.cell(*route.goal) if route else goal_cell
        shifted = max(abs(goal_cell[0] - old_cell[0]), abs(goal_cell[1] - old_cell[1]))
        changed = shifted > 1 if chase and route and route.points else route is not None and route.goal != goal
        if route is None or route.revision != world.revision or changed:
            allowed = frozenset(world.discovered) if player else None
            cells = find_path(terrain, terrain.cell(entity.x, entity.y), terrain.cell(*goal), world.closed_doors, allowed)
            if not cells:
                return False
            points = deque(terrain.center(cell) for cell in cells[1:])
            route = Route(goal, world.revision, points)
            self.routes[entity.id] = route
        while route.points and dist((entity.x, entity.y), route.points[0]) < 0.01:
            route.points.popleft()
        destination = route.points[0] if route.points else goal
        move(entity, destination[0] - entity.x, destination[1] - entity.y, dt)
        return True


def exploration_goal(world: WorldState, position: tuple[float, float]) -> tuple[float, float] | None:
    if world.terrain is None:
        return None
    signature = (world.terrain.cell(*position), world.revision, len(world.discovered))
    if getattr(world, '_explore_signature', None) != signature:
        world._explore_signature = signature
        world._explore_goal = _exploration_goal(world, position)
    return world._explore_goal


def _exploration_goal(world: WorldState, position: tuple[float, float]) -> tuple[float, float] | None:
    terrain = world.terrain
    if terrain is None:
        return None
    start = terrain.cell(*position)
    closed = world.closed_doors
    # Flood only known traversable cells. Frontier tiles border unknown terrain.
    queue = deque([start])
    seen = {start}
    while queue:
        cell = queue.popleft()
        if cell != start and any((cell[0] + dx, cell[1] + dy) not in world.discovered
                                 for dx, dy in NEIGHBORS):
            return terrain.center(cell)
        for dx, dy in NEIGHBORS:
            neighbor = cell[0] + dx, cell[1] + dy
            if neighbor not in seen and neighbor in world.discovered and terrain.walkable(neighbor, closed):
                seen.add(neighbor)
                queue.append(neighbor)
    # A closed door is not traversable. Approach a reachable adjacent tile;
    # interaction remains a separate command and never auto-opens doors.
    for door in world.objects.values():
        if door.kind == 'door' and door.state == 'closed' and door.cell in world.discovered:
            for dx, dy in NEIGHBORS:
                neighbor = door.cell[0] + dx, door.cell[1] + dy
                if neighbor in seen:
                    return terrain.center(neighbor)
    return None
