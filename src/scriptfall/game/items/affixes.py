"""Forty-eight affix definitions; families exclude duplicate stats."""
from dataclasses import dataclass, fields
from enum import StrEnum
from math import isfinite
from types import MappingProxyType
from scriptfall.game.items.slots import ACCESSORIES, ARMOR, OFFHANDS, WEAPONS, ItemType
from scriptfall.game.stats import Stats


class AffixKind(StrEnum):
    PREFIX = 'prefix'
    SUFFIX = 'suffix'


@dataclass(frozen=True)
class AffixTier:
    min_item_level: int
    min_value: float
    max_value: float


@dataclass(frozen=True)
class AffixDefinition:
    id: str
    name: str
    kind: AffixKind
    family: str
    stat: str
    allowed_item_types: frozenset[ItemType]
    weight: float
    tiers: tuple[AffixTier, ...]
    percent: bool = False

    def __post_init__(self) -> None:
        if self.stat not in {f.name for f in fields(Stats)}:
            raise ValueError(f'Unknown affix stat: {self.stat}')
        if not isfinite(self.weight) or self.weight <= 0 or not self.allowed_item_types or not self.tiers:
            raise ValueError('Affixes require types, positive weight and tiers')
        if tuple(t.min_item_level for t in self.tiers) != tuple(sorted({t.min_item_level for t in self.tiers})):
            raise ValueError('Tier levels must be unique and increasing')
        for tier in self.tiers:
            if tier.min_item_level < 1 or not all(isfinite(v) for v in (tier.min_value, tier.max_value)) or tier.min_value > tier.max_value:
                raise ValueError('Invalid affix tier')

    @property
    def min_item_level(self) -> int:
        return self.tiers[0].min_item_level

    @property
    def min_value(self) -> float:
        return self.tiers[0].min_value

    @property
    def max_value(self) -> float:
        return self.tiers[0].max_value

    def eligible_tier(self, item_level: int) -> tuple[int, AffixTier]:
        candidates = [(index + 1, tier) for index, tier in enumerate(self.tiers) if tier.min_item_level <= item_level]
        if not candidates:
            raise ValueError('No eligible affix tier')
        return candidates[-1]  # Strongest eligible tier; no additional tier roll.


ALL = frozenset(ItemType)
DEFENSE = ARMOR | ACCESSORIES | frozenset((ItemType.SHIELD,))
OFFENSE = WEAPONS | OFFHANDS | ACCESSORIES
STRENGTH = ARMOR | ACCESSORIES | frozenset((ItemType.SWORD, ItemType.AXE, ItemType.SHIELD))
DEXTERITY = ARMOR | ACCESSORIES | frozenset((ItemType.BOW,))
INTELLIGENCE = ARMOR | ACCESSORIES | frozenset((ItemType.STAFF, ItemType.WAND, ItemType.FOCUS))
SPEED = OFFENSE | frozenset((ItemType.GLOVES,))
TRAVEL = ACCESSORIES | frozenset((ItemType.BOOTS,))


def affix(id: str, name: str, kind: AffixKind, stat: str, allowed: frozenset[ItemType],
          weight: float, low: float, high: float, *, percent: bool = False,
          minimum: int = 1) -> AffixDefinition:
    middle, highest = (10, 20) if minimum == 1 else (minimum + 10, minimum + 20)
    return AffixDefinition(id, name, kind, stat, stat, allowed, weight,
        (AffixTier(minimum, low, high), AffixTier(middle, low * 2, high * 2),
         AffixTier(highest, low * 3, high * 3)) +
        ((AffixTier(40, low * 4, high * 4),) if minimum == 10 else ()), percent)


P, S = AffixKind.PREFIX, AffixKind.SUFFIX
AFFIXES = MappingProxyType({a.id: a for a in (
    affix('strong', 'Strong', P, 'strength', STRENGTH, 100, 2, 5),
    affix('agile', 'Agile', P, 'dexterity', DEXTERITY, 100, 2, 5),
    affix('arcane', 'Arcane', P, 'intelligence', INTELLIGENCE, 100, 2, 5),
    affix('brutal', 'Brutal', P, 'attack_power', OFFENSE, 80, 2, 6),
    affix('precise', 'Precise', P, 'critical_chance', OFFENSE, 40, 0.01, 0.03),
    affix('swift', 'Swift', P, 'attack_speed', SPEED, 60, 0.03, 0.08, percent=True),
    affix('stalwart', 'Stalwart', P, 'armor', DEFENSE, 100, 3, 8),
    affix('vital', 'Vital', P, 'max_health', ALL, 100, 5, 15),
    affix('resolute', 'Resolute', P, 'max_resource', ALL, 80, 5, 12),
    affix('fleet', 'Fleet', P, 'movement_speed', TRAVEL, 60, 3, 8),
    affix('savage', 'Savage', P, 'critical_damage', OFFENSE, 40, 0.05, 0.15),
    affix('mighty', 'Mighty', P, 'strength', STRENGTH, 30, 5, 10, minimum=10),
    affix('nimble', 'Nimble', P, 'dexterity', DEXTERITY, 30, 5, 10, minimum=10),
    affix('learned', 'Learned', P, 'intelligence', INTELLIGENCE, 30, 5, 10, minimum=10),
    affix('reinforced', 'Reinforced', P, 'armor', DEFENSE, 30, 8, 15, minimum=10),
    affix('of_strength', 'of Strength', S, 'strength', STRENGTH, 100, 2, 5),
    affix('of_dexterity', 'of Dexterity', S, 'dexterity', DEXTERITY, 100, 2, 5),
    affix('of_intelligence', 'of Intelligence', S, 'intelligence', INTELLIGENCE, 100, 2, 5),
    affix('of_precision', 'of Precision', S, 'critical_chance', OFFENSE, 40, 0.01, 0.03),
    affix('of_haste', 'of Haste', S, 'attack_speed', SPEED, 60, 0.03, 0.08, percent=True),
    affix('of_vitality', 'of Vitality', S, 'max_health', ALL, 100, 5, 15),
    affix('of_protection', 'of Protection', S, 'armor', DEFENSE, 100, 3, 8),
    affix('of_focus', 'of Focus', S, 'max_resource', ALL, 80, 5, 12),
    affix('of_travel', 'of Travel', S, 'movement_speed', TRAVEL, 60, 3, 8),
    affix('of_ruin', 'of Ruin', S, 'attack_power', OFFENSE, 80, 2, 6),
    affix('of_ferocity', 'of Ferocity', S, 'critical_damage', OFFENSE, 40, 0.05, 0.15),
    affix('of_endurance', 'of Endurance', S, 'max_health', ALL, 30, 15, 25, minimum=10),
    affix('of_discipline', 'of Discipline', S, 'max_resource', ALL, 30, 12, 20, minimum=10),
    affix('of_celerity', 'of Celerity', S, 'movement_speed', TRAVEL, 30, 8, 12, minimum=10),
    affix('of_guarding', 'of Guarding', S, 'armor', DEFENSE, 30, 8, 15, minimum=10),
    affix('cleaving', 'Cleaving', P, 'physical_damage', OFFENSE, 35, .06, .12),
    affix('of_force', 'of Force', S, 'physical_damage', OFFENSE, 35, .06, .12),
    affix('searing', 'Searing', P, 'fire_damage', INTELLIGENCE, 35, .06, .12),
    affix('of_embers', 'of Embers', S, 'fire_damage', INTELLIGENCE, 35, .06, .12),
    affix('glacial', 'Glacial', P, 'cold_damage', INTELLIGENCE, 35, .06, .12),
    affix('of_winter', 'of Winter', S, 'cold_damage', INTELLIGENCE, 35, .06, .12),
    affix('focused', 'Focused', P, 'cooldown_reduction', ALL, 30, .04, .08),
    affix('of_renewal', 'of Renewal', S, 'resource_regeneration', ALL, 35, 1, 2),
    affix('flameward', 'Flameward', P, 'fire_resistance', DEFENSE, 35, 5, 12),
    affix('iceward', 'Iceward', P, 'cold_resistance', DEFENSE, 35, 5, 12),
    affix('of_flameward', 'of Flameward', S, 'fire_resistance', DEFENSE, 35, 5, 12),
    affix('of_iceward', 'of Iceward', S, 'cold_resistance', DEFENSE, 35, 5, 12),
    affix('relentless', 'Relentless', P, 'attack_speed', SPEED, 30, .05, .1, percent=True),
    affix('keen', 'Keen', P, 'critical_chance', OFFENSE, 30, .02, .04),
    affix('of_merciless_strikes', 'of Merciless Strikes', S, 'critical_damage', OFFENSE, 30, .08, .16),
    affix('grounded', 'Grounded', P, 'armor', DEFENSE, 30, 5, 10),
    affix('of_pilgrimage', 'of Pilgrimage', S, 'movement_speed', TRAVEL, 30, 4, 8),
    affix('abundant', 'Abundant', P, 'max_resource', ALL, 30, 8, 14),
    affix('venomous', 'Venomous', P, 'poison_damage', OFFENSE, 35, .06, .12),
    affix('charged', 'Charged', P, 'lightning_damage', INTELLIGENCE, 35, .06, .12),
)})
