"""Bounded additions to ordinary rooms, independent of geometry/content RNG."""
from dataclasses import dataclass, replace
from random import Random
from scriptfall.game.dungeon.themes import DUNGEON_THEMES

SPECIALS = frozenset(('crypt_mauler', 'ember_cantor'))


@dataclass(frozen=True)
class DensityProfile:
    extra_rooms: int = 0

    def __post_init__(self):
        if type(self.extra_rooms) is not int or not 0 <= self.extra_rooms <= 3:
            raise ValueError('Density additions must be between 0 and 3 rooms')

    @property
    def room_limit(self):
        return 4 if self.extra_rooms else 3


BASE_DENSITY = DensityProfile()
HIGH_DENSITY = DensityProfile(3)


def expand_population(layout, profile=HIGH_DENSITY):
    """One melee addition in up to three nonintroductory, nonspecial rooms.

    Original placements, objects and every generator RNG stream remain intact.
    No corridor, entrance or boss additions; candidates avoid occupied/object
    cells and doors. A small room can safely omit an addition.
    """
    if not profile.extra_rooms:
        return layout
    from scriptfall.game.dungeon.generation import MonsterPlacement
    from scriptfall.game.difficulty import DUNGEON_TIERS
    from scriptfall.game.monsters.definitions import MONSTERS
    rng = Random(layout.seed ^ 0xD3A517 ^ (layout.tier << 16))
    ordinary = [r for r in layout.rooms if r.id not in (layout.start_room, layout.boss_room)]
    occupied = {m.cell for m in layout.monsters} | {o.cell for o in layout.objects}
    pool = tuple(id for id in DUNGEON_THEMES[layout.theme].monster_pool if not MONSTERS[id].ranged)
    additions = []
    for room in ordinary[1:]:
        members = [m for m in layout.monsters if m.room_id == room.id]
        if any(m.monster_id in SPECIALS for m in members):
            continue
        cells = [(x, y) for y in range(room.y + 2, room.y + room.height - 2)
                 for x in range(room.x + 2, room.x + room.width - 2)
                 if (x, y) not in occupied and layout.terrain.can_stand(*layout.terrain.center((x, y)), frozenset())]
        if not cells:
            continue
        additions.append(MonsterPlacement(rng.choice(pool), rng.choice(cells), room.id,
            level=rng.randint(*DUNGEON_TIERS[layout.tier].monster_levels), tier=layout.tier))
        if len(additions) == profile.extra_rooms:
            break
    return replace(layout, monsters=layout.monsters + tuple(additions))
