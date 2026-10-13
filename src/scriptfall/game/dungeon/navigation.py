"""Cached tile-center navigation and a small deterministic exploration policy."""
from collections import deque
from dataclasses import dataclass
from math import dist
from weakref import ref
from typing import TYPE_CHECKING, Callable
from scriptfall.game.dungeon.pathfinding import NEIGHBORS, find_path
from scriptfall.game.dungeon.world import WorldState
from scriptfall.game.dungeon.maps import Cell

if TYPE_CHECKING:
    from scriptfall.game.models import Entity


@dataclass
class Route:
    goal: tuple[float, float]
    revision: int
    points: deque[tuple[float, float]]
    closed: frozenset[Cell]
    known: frozenset[Cell] | None
    player: bool
    position: tuple[float, float]
    failed: bool = False
    retry_remaining: float = 0


FAILED_RETRY_SECONDS = 0.25


class Navigator:
    def __init__(self) -> None:
        self.routes: dict[int, Route] = {}
        self._world = self._terrain = None
        self._run = None

    def reset(self) -> None:
        self.routes.clear()
        self._world = self._terrain = self._run = None

    def clear(self, entity_id: int) -> None:
        self.routes.pop(entity_id, None)

    def advance(self, entity: 'Entity', goal: tuple[float, float], dt: float, world: WorldState,
                move: Callable[['Entity', float, float, float], None], player: bool = False,
                chase: bool = False) -> bool:
        terrain = world.terrain
        # Weak identities prevent old worlds/maps being retained by navigation.
        if (self._world is None or self._world() is not world
                or (self._terrain() if self._terrain else None) is not terrain
                or self._run != world.run):
            self.reset()
            self._world, self._terrain, self._run = ref(world), ref(terrain) if terrain else None, world.run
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
        closed = world.closed_doors
        position = (entity.x, entity.y)
        knowledge_changed = route is not None and player and route.known is not None and (
            route.known != world.discovered if route.failed else not route.known <= world.discovered)
        invalid = (route is None or route.revision != world.revision or changed
                   or route.closed != closed or route.player != player or knowledge_changed
                   or (route.position != position and
                       (not route.failed or terrain.cell(*route.position) != terrain.cell(*position))))
        # Count active navigation simulation time, never wall-clock/render time.
        # Changed inputs retry immediately; an identical failure waits 0.25s.
        if route is not None and route.failed and not invalid:
            route.retry_remaining = max(0, route.retry_remaining - dt)
            if route.retry_remaining > 1e-9:
                return False
            invalid = True
        if invalid:
            allowed = frozenset(world.discovered) if player else None
            cells = find_path(terrain, terrain.cell(*position), goal_cell, closed, allowed)
            # A reachable tile does not guarantee room for the actor at the
            # exact endpoint. Use the same collision footprint as movement.
            if cells and not terrain.can_stand(*goal, closed):
                cells = ()
            # A failed replan replaces old waypoints, never leaves them active.
            route = Route(goal, world.revision, deque(terrain.center(cell) for cell in cells[1:]),
                          closed, (frozenset(cells) if cells else allowed) if player else None,
                          player, position, not bool(cells), FAILED_RETRY_SECONDS if not cells else 0)
            self.routes[entity.id] = route
            if route.failed:
                return False
        while route.points and dist((entity.x, entity.y), route.points[0]) < 0.01:
            route.points.popleft()
        destination = route.points[0] if route.points else goal
        move(entity, destination[0] - entity.x, destination[1] - entity.y, dt)
        route.position = (entity.x, entity.y)
        return True


def exploration_goal(world: WorldState, position: tuple[float, float]) -> tuple[float, float] | None:
    terrain = world.terrain
    if terrain is None:
        return None
    # Actual knowledge and ordered closed doors are the complete mutable inputs
    # to the search. Equal-size discovery edits must not reuse an old answer.
    previous = getattr(world, '_explore_context', None)
    known = previous[0] if previous is not None and world.discovered == previous[0] else frozenset(world.discovered)
    context = (known, tuple(o.cell for o in world.objects.values()
                if o.kind == 'door' and o.state == 'closed'))
    cache = getattr(world, '_explore_cache', None)
    if (cache is None or getattr(world, '_explore_terrain', None) is not terrain
            or context != previous):
        cache = world._explore_cache = {}
        world._explore_components = []
        world._explore_terrain, world._explore_context = terrain, context
    cell = terrain.cell(*position)
    if cell not in cache:
        if len(cache) >= 512:
            cache.clear()
        cache[cell] = _exploration_goal(world, position, world._explore_components)
    world._explore_signature = (cell, world.revision, len(world.discovered))
    world._explore_goal = cache[cell]
    return world._explore_goal


def _exploration_goal(world: WorldState, position: tuple[float, float], components=None) -> tuple[float, float] | None:
    terrain = world.terrain
    if terrain is None:
        return None
    start = terrain.cell(*position)
    closed = world.closed_doors
    if components is not None:
        for cells, goal in components:
            if start in cells:
                return goal
    # Flood only known traversable cells. Frontier tiles border unknown terrain.
    queue = deque([start])
    seen = {start}
    while queue:
        cell = queue.popleft()
        x, y = cell
        # Four fixed neighbors avoid allocating a generator at every BFS node.
        if cell != start and ((x, y - 1) not in world.discovered or
                              (x - 1, y) not in world.discovered or
                              (x + 1, y) not in world.discovered or
                              (x, y + 1) not in world.discovered):
            return terrain.center(cell)
        for neighbor in terrain.walkable_neighbors(cell):
            if neighbor not in seen and neighbor in world.discovered and neighbor not in closed:
                seen.add(neighbor)
                queue.append(neighbor)
    # A closed door is not traversable. Approach a reachable adjacent tile;
    # interaction remains a separate command and never auto-opens doors.
    goal = None
    for door in world.objects.values():
        if door.kind == 'door' and door.state == 'closed' and door.cell in world.discovered:
            for dx, dy in NEIGHBORS:
                neighbor = door.cell[0] + dx, door.cell[1] + dy
                if neighbor in seen:
                    goal = terrain.center(neighbor)
                    break
            if goal is not None:
                break
    # BFS excludes its origin as a frontier. Certify the component only when
    # that origin is also a known traversable non-frontier; then every other
    # origin in this component has the same exhausted search and door fallback.
    if (components is not None and start in world.discovered and terrain.walkable(start, closed)
            and all((start[0] + dx, start[1] + dy) in world.discovered for dx, dy in NEIGHBORS)):
        if len(components) >= 8:
            components.clear()
        components.append((frozenset(seen), goal))
    return goal
