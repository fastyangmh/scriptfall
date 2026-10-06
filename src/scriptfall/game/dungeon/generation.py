"""Seeded rejected-room/L-corridor generator returns plain immutable map content."""
from dataclasses import dataclass, replace
from random import Random
from scriptfall.game.dungeon.maps import Cell, Tile, TileMap
from scriptfall.game.dungeon.pathfinding import find_path
from scriptfall.game.difficulty import DUNGEON_TIERS
from scriptfall.game.dungeon.themes import DEFAULT_THEME, DUNGEON_THEMES, ENCOUNTERS
from scriptfall.game.monsters.definitions import select_elite_modifiers


@dataclass(frozen=True)
class DungeonConfig:
    width: int = 64
    height: int = 48
    min_rooms: int = 8
    max_rooms: int = 10
    min_room_size: int = 6
    max_room_size: int = 9
    tile_size: int = 16
    attempts: int = 2000
    objective: str | None = None  # Host fixtures only; never a gameplay command.

    def __post_init__(self) -> None:
        if self.objective not in (None, 'boss_hunt', 'purge', 'seal_breaker'):
            raise ValueError('Unknown dungeon objective')
        if (self.min_rooms < 4 or self.max_rooms < self.min_rooms or self.min_room_size < 5
                or self.max_room_size < self.min_room_size or self.tile_size < 12
                or min(self.width, self.height) < self.max_room_size + 4 or self.attempts < 1):
            raise ValueError('Invalid dungeon configuration')


@dataclass(frozen=True)
class Room:
    id: int
    x: int
    y: int
    width: int
    height: int

    @property
    def center(self) -> Cell:
        return self.x + self.width // 2, self.y + self.height // 2

    def contains(self, cell: Cell) -> bool:
        return self.x <= cell[0] < self.x + self.width and self.y <= cell[1] < self.y + self.height

    def overlaps(self, other: 'Room', margin: int = 2) -> bool:
        return not (self.x + self.width + margin <= other.x or other.x + other.width + margin <= self.x
                    or self.y + self.height + margin <= other.y or other.y + other.height + margin <= self.y)


@dataclass(frozen=True)
class ObjectPlacement:
    kind: str
    cell: Cell
    effect: str = ''


@dataclass(frozen=True)
class MonsterPlacement:
    monster_id: str
    cell: Cell
    room_id: int
    elite: str = ''
    level: int = 1
    tier: int = 1
    elite_modifiers: tuple[str, ...] = ()
    challenge: int = 0


@dataclass(frozen=True)
class DungeonLayout:
    seed: int
    terrain: TileMap
    rooms: tuple[Room, ...]
    start_room: int
    boss_room: int
    start: Cell
    exit: Cell
    objects: tuple[ObjectPlacement, ...]
    monsters: tuple[MonsterPlacement, ...]
    tier: int = 1
    theme: str = DEFAULT_THEME
    challenge: int = 0


class DungeonGenerator:
    def __init__(self, seed: int, config: DungeonConfig = DungeonConfig(), tier: int = 1, *, theme: str = DEFAULT_THEME, density=None) -> None:
        self.seed, self.config = seed, config
        if type(tier) is not int or tier not in DUNGEON_TIERS:
            raise ValueError('Unknown dungeon tier')
        from scriptfall.game.dungeon.density import BASE_DENSITY, HIGH_DENSITY
        self.density = density if density is not None else (HIGH_DENSITY if tier >= 8 else BASE_DENSITY)
        self.tier = tier
        if theme not in DUNGEON_THEMES:
            raise ValueError('Unknown dungeon theme')
        self.theme = DUNGEON_THEMES[theme]
        # Theme defaults apply to default room constraints only. Host fixtures
        # retain explicit geometry, dimensions, attempt bounds and objectives.
        profile = self.theme.layout
        defaults = DungeonConfig()
        fields = ('min_rooms', 'max_rooms', 'min_room_size', 'max_room_size')
        if profile is not None and all(getattr(config, f) == getattr(defaults, f) for f in fields):
            self.config = replace(config, **{f: getattr(profile, f) for f in fields})

    def generate(self) -> DungeonLayout:
        config = self.config
        rng = Random(self.seed ^ 0xA11CE)
        desired = rng.randint(config.min_rooms, config.max_rooms)
        rooms: list[Room] = []
        for _ in range(config.attempts):
            width, height = rng.randint(config.min_room_size, config.max_room_size), rng.randint(config.min_room_size, config.max_room_size)
            room = Room(len(rooms), rng.randint(2, config.width - width - 2),
                        rng.randint(2, config.height - height - 2), width, height)
            if not any(room.overlaps(other) for other in rooms):
                rooms.append(room)
                if len(rooms) == desired:
                    break
        if len(rooms) < config.min_rooms:
            raise ValueError('Cannot fit minimum room count; enlarge map or reduce room constraints')
        tiles = [[Tile.WALL] * config.width for _ in range(config.height)]
        for room in rooms:
            for y in range(room.y, room.y + room.height):
                for x in range(room.x, room.x + room.width):
                    tiles[y][x] = Tile.FLOOR
        door_cells: set[Cell] = set()
        connections = list(zip(rooms, rooms[1:]))
        if self.theme.layout is not None:
            # Each room joins an earlier room: a connected tree by construction.
            # Stable distance/ID ordering needs no new RNG stream or hash order.
            distance = lambda a, b: abs(a.center[0] - b.center[0]) + abs(a.center[1] - b.center[1])
            connections = [(min(rooms[:room.id], key=lambda r: (distance(r, room), r.id)), room)
                           for room in rooms[1:]]
            linked = {(a.id, b.id) for a, b in connections}
            candidates = sorted(((a, b) for a in rooms for b in rooms[a.id + 1:]
                                 if (a.id, b.id) not in linked),
                                key=lambda pair: (distance(*pair), pair[0].id, pair[1].id))
            connections.extend(candidates[:self.theme.layout.extra_connections])
        for previous, room in connections:
            x, y = previous.center
            gx, gy = room.center
            route = [(x, y)]
            horizontal_first = rng.choice((True, False))
            for axis in ((0, 1) if horizontal_first else (1, 0)):
                while (x if axis == 0 else y) != (gx if axis == 0 else gy):
                    if axis == 0:
                        x += 1 if x < gx else -1
                    else:
                        y += 1 if y < gy else -1
                    route.append((x, y))
            for x, y in route:
                tiles[y][x] = Tile.FLOOR
            for first, second in zip(route, route[1:]):
                if previous.contains(first) and not previous.contains(second):
                    door_cells.add(first)
                if not room.contains(first) and room.contains(second):
                    door_cells.add(second)
        for x, y in door_cells:
            tiles[y][x] = Tile.DOOR
        terrain = TileMap(config.width, config.height, config.tile_size, tuple(tuple(row) for row in tiles))
        start = rooms[0].center
        boss = max(rooms[1:], key=lambda room: (len(find_path(terrain, start, room.center)), room.id))
        exit_cell = boss.x + boss.width - 2, boss.y + boss.height - 2
        objects = [ObjectPlacement('door', cell) for cell in sorted(door_cells)]
        normal_rooms = [room for room in rooms[1:] if room.id != boss.id]
        for index, room in enumerate(normal_rooms):
            if index % 2 == 0:
                objects.append(ObjectPlacement('chest', (room.x + 1, room.y + 1)))
            if index % 2 == 1:
                objects.append(ObjectPlacement('shrine', (room.x + room.width - 2, room.y + 1),
                                               'power' if index == 3 else 'healing'))
        objects.append(ObjectPlacement('exit', exit_cell))
        population = Random(self.seed ^ 0x5A0A)
        difficulty = DUNGEON_TIERS[self.tier]
        levels = Random(self.seed ^ 0x1E7E1 ^ (self.tier << 16))
        types = self.theme.monster_pool
        elite_rng = Random(self.seed ^ 0xE117E ^ (self.tier << 16))
        offset = population.randrange(len(types))
        encounters = tuple(e for e in ENCOUNTERS if e.theme == self.theme.id and e.minimum_tier <= self.tier)
        composition = Random(self.seed ^ 0xEC02 ^ (self.tier << 16))
        encounter_offset = composition.randrange(len(encounters)) if encounters else 0
        monsters = []
        for index, room in enumerate(normal_rooms):
            # Room encounters, not corridor scatter. Cycling guarantees all five
            # normal definitions appear while RNG chooses the group's offset.
            cells = [(room.x + 2, room.y + room.height - 2), (room.x + room.width - 2, room.y + room.height - 2)]
            members = encounters[(encounter_offset + index) % len(encounters)].members if encounters else tuple(
                types[(offset + index * 2 + member) % len(types)] for member in range(2))
            # The first room teaches ordinary roles; specials appear in later rooms.
            if index == 0 and any(id in ('crypt_mauler', 'ember_cantor') for id in members):
                members = encounters[0].members
            for member, cell in enumerate(cells):
                monsters.append(MonsterPlacement(members[member], cell, room.id,
                                                  level=levels.randint(*difficulty.monster_levels), tier=self.tier))
            if index in (1, len(normal_rooms) - 1) or levels.random() < difficulty.extra_elite_chance:
                modifiers = ('fast' if index == 1 else 'armored',)
                if self.tier >= 3:
                    modifiers = select_elite_modifiers(elite_rng, 2 if self.tier >= 6 else 1)
                monsters.append(MonsterPlacement(population.choice(types), room.center, room.id,
                                                  '+'.join(modifiers), difficulty.monster_levels[1], self.tier, modifiers))
        monsters.append(MonsterPlacement(self.theme.boss_id, boss.center, boss.id, level=difficulty.monster_levels[1], tier=self.tier))
        layout = DungeonLayout(self.seed, terrain, tuple(rooms), 0, boss.id, start, exit_cell,
                               tuple(objects), tuple(monsters), self.tier, self.theme.id)
        from scriptfall.game.dungeon.density import expand_population
        from scriptfall.game.monsters.archetypes import compose
        return compose(expand_population(layout, self.density))
