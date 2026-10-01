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


@dataclass(frozen=True)
class EncounterDefinition:
    id: str
    theme: str
    minimum_tier: int
    members: tuple[str, str]


# Exactly two substitutions per ordinary room; the existing elite slot is separate.
ENCOUNTERS = (
    EncounterDefinition('catacomb_frontline', DEFAULT_THEME, 2, ('skeleton', 'zombie')),
    EncounterDefinition('catacomb_archer', DEFAULT_THEME, 2, ('fallen', 'skeleton_archer')),
    EncounterDefinition('catacomb_cultist', DEFAULT_THEME, 2, ('zombie', 'cultist')),
    EncounterDefinition('catacomb_slam', DEFAULT_THEME, 2, ('crypt_mauler', 'skeleton')),
    EncounterDefinition('infernal_frontline', 'infernal_crypt', 2, ('imp', 'hellhound')),
    EncounterDefinition('infernal_fire', 'infernal_crypt', 2, ('bone_knight', 'pyromancer')),
    EncounterDefinition('infernal_cold', 'infernal_crypt', 2, ('hellhound', 'wraith')),
    EncounterDefinition('infernal_support', 'infernal_crypt', 3, ('ember_cantor', 'imp')),
)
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
