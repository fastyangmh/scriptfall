"""Two content configurations for one procedural generator."""
from dataclasses import dataclass
from types import MappingProxyType


@dataclass(frozen=True)
class DungeonTheme:
    id: str
    name: str
    unlock_level: int
    monster_pool: tuple[str, ...]
    boss_id: str
    floor_color: tuple[int, int, int]
    wall_color: tuple[int, int, int]
    edge_color: tuple[int, int, int]
    decoration: str


DEFAULT_THEME = 'ashen_catacombs'
DUNGEON_THEMES = MappingProxyType({t.id: t for t in (
    DungeonTheme(DEFAULT_THEME, 'Ashen Catacombs', 1,
        ('skeleton', 'fallen', 'zombie', 'skeleton_archer', 'cultist'), 'grave_warden',
        (32, 34, 42), (65, 57, 65), (90, 77, 80), 'stone'),
    DungeonTheme('infernal_crypt', 'Infernal Crypt', 10,
        ('imp', 'hellhound', 'pyromancer', 'bone_knight', 'wraith'), 'ash_tyrant',
        (47, 24, 24), (89, 43, 33), (177, 80, 38), 'embers'),
)})


def available_themes(level: int) -> tuple[str, ...]:
    return tuple(t.id for t in DUNGEON_THEMES.values() if level >= t.unlock_level)
