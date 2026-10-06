"""Content and bounded layout profiles for one procedural generator."""
from dataclasses import dataclass
from types import MappingProxyType


@dataclass(frozen=True)
class LayoutProfile:
    min_rooms: int
    max_rooms: int
    min_room_size: int
    max_room_size: int
    extra_connections: int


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
    layout: LayoutProfile | None = None
    tileset: str = ''

    @property
    def spawn_pool(self) -> tuple[str, ...]:
        """Eligible ordinary IDs, including the independent F18 substitutions."""
        from scriptfall.game.monsters.archetypes import IDS
        return self.monster_pool + IDS

    @property
    def archetype_weights(self) -> tuple[int, ...]:
        from scriptfall.game.monsters.archetypes import WEIGHTS
        return WEIGHTS[self.id]

    @property
    def asset_theme(self) -> str:
        """Existing tile/ambience family; no new art required by a layout."""
        return self.tileset or self.id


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
    DungeonTheme('winding_ossuary', 'Winding Ossuary', 10,
        ('skeleton', 'fallen', 'zombie', 'skeleton_archer', 'cultist'), 'grave_warden',
        (32, 34, 42), (65, 57, 65), (90, 77, 80), 'stone',
        LayoutProfile(10, 12, 6, 7, 1), tileset=DEFAULT_THEME),
    DungeonTheme('ember_halls', 'Ember Halls', 10,
        ('imp', 'hellhound', 'pyromancer', 'bone_knight', 'wraith'), 'ash_tyrant',
        (47, 24, 24), (89, 43, 33), (177, 80, 38), 'embers',
        LayoutProfile(7, 9, 9, 11, 4), tileset='infernal_crypt'),
)})


def available_themes(level: int) -> tuple[str, ...]:
    return tuple(t.id for t in DUNGEON_THEMES.values() if level >= t.unlock_level)
