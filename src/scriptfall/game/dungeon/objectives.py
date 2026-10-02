"""Run-local objective accounting; only detached aggregate facts are public."""
from dataclasses import dataclass
from random import Random


@dataclass(frozen=True)
class ObjectiveView:
    type: str
    name: str
    requirement: str
    progress: int
    required: int
    completed: bool
    boss_defeated: bool
    next_action: str


class DungeonObjective:
    def __init__(self, kind: str, run: int, required: int):
        self.kind, self.run, self.required = kind, run, required
        self.remaining: set[int] = set()
        self.boss_id: int | None = None
        self.progress = 0
        self.boss_defeated = False
        self.completed = False

    def view(self):
        names = {'boss_hunt': 'Boss Hunt', 'purge': 'Purge', 'seal_breaker': 'Seal Breaker'}
        requirements = {'boss_hunt': 'Defeat the boss', 'purge': 'Defeat the initial dungeon hostiles',
                        'seal_breaker': 'Activate all seals and defeat the boss'}
        action = ('Use the discovered exit' if self.completed else
                  'Find and defeat the boss' if self.kind == 'boss_hunt' or
                  (self.kind == 'seal_breaker' and self.progress == self.required) else
                  'Explore for remaining hostiles' if self.kind == 'purge' else 'Explore for seals')
        return ObjectiveView(self.kind, names[self.kind], requirements[self.kind], self.progress,
                             self.required, self.completed, self.boss_defeated, action)


def initialize(world, override=None):
    """Dedicated selection/placement stream, independent of every existing stream."""
    layout = world.layout
    if layout.challenge:
        world.objective = None
        return
    rng = Random(layout.seed ^ 0x0B1EC71 ^ (layout.tier << 16))
    roll = rng.randrange(100)
    kind = override or ('boss_hunt' if roll < 60 else 'purge' if roll < 85 else 'seal_breaker')
    world.objective = DungeonObjective(kind, world.run, 1 if kind == 'boss_hunt' else
                                       len(layout.monsters) if kind == 'purge' else 3)
    if kind == 'seal_breaker':
        from scriptfall.game.dungeon.world import WorldObject
        rooms = [room for room in layout.rooms if room.id not in (layout.start_room, layout.boss_room)]
        # Minimum four rooms means two ordinary rooms; small maps use two seals.
        selected = rng.sample(rooms, min(3, len(rooms)))
        world.objective.required = len(selected)
        occupied = {obj.cell for obj in world.objects.values()} | {m.cell for m in layout.monsters}
        for index, room in enumerate(selected):
            cells = [(x, y) for y in range(room.y + 1, room.y + room.height - 1)
                     for x in range(room.x + 1, room.x + room.width - 1)
                     if (x, y) not in occupied and layout.terrain.walkable((x, y))]
            cell = rng.choice(cells)
            occupied.add(cell)
            key = f'run{world.run}:seal:{index}'
            world.objects[key] = WorldObject(key, 'seal', 'Objective seal', cell, 'unused')


def refresh(game):
    world = game.world
    objective = world.objective
    if (world.kind != 'dungeon' or objective is None or objective.run != world.run
            or objective.completed or game.player.hp <= 0):
        return
    if objective.progress == objective.required and objective.boss_defeated:
        objective.completed = True
        next(obj for obj in world.objects.values() if obj.kind == 'exit').state = 'active'
        if objective.kind != 'boss_hunt':
            game.logs.append(f'[Objective] {objective.view().name} complete; exit unlocked')
        game.emit('objective_completed', 0, objective_type=objective.kind)


def enemy_died(game, enemy):
    objective = game.world.objective
    if objective is None or objective.run != game.world.run or game.player.hp <= 0:
        return
    if enemy.id == objective.boss_id:
        objective.boss_defeated = True
        if objective.kind == 'boss_hunt':
            objective.progress = 1
    if objective.kind == 'purge' and enemy.id in objective.remaining:
        objective.remaining.remove(enemy.id)
        objective.progress += 1
    refresh(game)


def activate_seal(game, obj):
    objective = game.world.objective
    if (objective is None or objective.run != game.world.run or objective.kind != 'seal_breaker'
            or obj.state != 'unused'):
        raise ValueError('seal already activated or objective unavailable')
    obj.state = 'used'
    objective.progress += 1
    game.world.changed()
    game.emit('seal_activated', 0, obj.id)
    refresh(game)
