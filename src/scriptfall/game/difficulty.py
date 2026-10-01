"""One data-driven boundary for tier access, monster scaling, XP and loot levels."""
from dataclasses import dataclass, replace
from types import MappingProxyType
from scriptfall.game.items.loot import LootTable
from scriptfall.game.stats import StatModifier


@dataclass(frozen=True)
class DungeonTier:
    id: int
    unlock_level: int
    monster_levels: tuple[int, int]
    extra_elite_chance: float


DUNGEON_TIERS = MappingProxyType({tier.id: tier for tier in (
    DungeonTier(1, 1, (1, 3), 0), DungeonTier(2, 4, (9, 11), 0.15),
    DungeonTier(3, 8, (14, 16), 0.3), DungeonTier(4, 12, (19, 21), 0.45),
    DungeonTier(5, 16, (24, 26), 0.6),
    DungeonTier(6, 18, (29, 31), 0.7), DungeonTier(7, 20, (34, 36), 0.8),
    DungeonTier(8, 25, (39, 41), 0.8), DungeonTier(9, 30, (44, 46), 0.8),
    DungeonTier(10, 35, (49, 51), 0.8),
)})
HEALTH_PER_LEVEL = 0.07
HEALTH_PER_TIER = 0.12
DAMAGE_PER_LEVEL = 0.035
DAMAGE_PER_TIER = 0.08
ITEM_LEVEL_VARIANCE = 1
ELITE_XP_MULTIPLIER = 3


def available_tiers(level: int) -> tuple[int, ...]:
    return tuple(tier.id for tier in DUNGEON_TIERS.values() if level >= tier.unlock_level)


def monster_modifiers(level: int, tier: int) -> tuple[StatModifier, ...]:
    if type(level) is not int or level < 1 or tier not in DUNGEON_TIERS:
        raise ValueError('Invalid monster level/tier')
    return (StatModifier('max_health', percent=HEALTH_PER_LEVEL * (level - 1) + HEALTH_PER_TIER * (tier - 1)),
            StatModifier('attack_power', percent=DAMAGE_PER_LEVEL * (level - 1) + DAMAGE_PER_TIER * (tier - 1)))


def xp_reward(base: int, level: int, tier: int, elite: bool = False) -> int:
    return round(base * (1 + 0.1 * (level - 1)) * (1 + 0.15 * (tier - 1)) * (ELITE_XP_MULTIPLIER if elite else 1))


def progression_loot(table: LootTable, monster_level: int) -> LootTable:
    return replace(table, item_level_range=(max(1, monster_level - ITEM_LEVEL_VARIANCE), monster_level + ITEM_LEVEL_VARIANCE))
