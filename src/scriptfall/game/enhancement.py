"""Guaranteed base progression; shared factual formulas for domain and clients."""
from dataclasses import dataclass, replace
from functools import lru_cache
from scriptfall.game.inventory import ItemError
from scriptfall.game.items.definitions import BASE_ITEMS
from scriptfall.game.items.models import Rarity
from scriptfall.game.stats import StatModifier

ENHANCEMENT_CAP = 5
BASE_STEP = .10


def enhanced_base_stats(base_id, level=0):
    if type(level) is not int or not 0 <= level <= ENHANCEMENT_CAP:
        raise ValueError('invalid enhancement level')
    factor = 1 + BASE_STEP * level
    return tuple(StatModifier(m.stat, flat=round(m.flat * factor, 8),
                              percent=round(m.percent * factor, 8))
                 for m in BASE_ITEMS[base_id].base_stats)


@dataclass(frozen=True)
class EnhancementCost:
    gold: int
    materials: tuple[tuple[str, int], ...]


@lru_cache(maxsize=None)
def enhancement_pricing_ceiling(base_id, rarity):
    """Last attainable-power/eligibility boundary for this base and rarity.

    Consider the full category, including future rerolls/power replacements,
    rather than the current owner's build or this instance's selected rolls.
    Stored item level and sale/salvage rules are independent of this ceiling.
    """
    from scriptfall.game.items.affixes import AFFIXES
    from scriptfall.game.items.powers import LEGENDARY_POWERS
    base = BASE_ITEMS[base_id]
    thresholds = [base.required_level]
    if rarity != Rarity.COMMON:
        thresholds.extend(t.min_item_level for a in AFFIXES.values()
                          if base.item_type in a.allowed_item_types for t in a.tiers)
    if rarity == Rarity.LEGENDARY:
        thresholds.extend(p.min_item_level for p in LEGENDARY_POWERS.values()
                          if base.item_type in p.allowed_item_types)
    return max(thresholds)


def enhancement_cost(item):
    if item.enhancement_level >= ENHANCEMENT_CAP:
        raise ItemError('maximum enhancement +5')
    step = item.enhancement_level + 1
    rarity = {Rarity.COMMON: 1, Rarity.MAGIC: 2, Rarity.RARE: 3, Rarity.LEGENDARY: 4}[item.rarity]
    pricing_level = min(item.item_level, enhancement_pricing_ceiling(item.base_id, item.rarity))
    band = 1 + (pricing_level - 1) // 5
    return EnhancementCost(10 * step * rarity * band,
        (('scrap', 2 * step), ('arcane_dust', step - 3 if step >= 4 else 0)))


def enhanced_item(item):
    enhancement_cost(item)
    from scriptfall.game.items.generation import item_modifiers
    level = item.enhancement_level + 1
    return replace(item, enhancement_level=level,
                   modifiers=item_modifiers(item.base_id, item.affixes, level))
