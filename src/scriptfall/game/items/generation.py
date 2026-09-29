"""All randomness is provided by the caller, including reproducible instance IDs."""
from math import isfinite
from random import Random
from typing import TypeVar
from types import MappingProxyType
from uuid import UUID
from scriptfall.game.items.affixes import AFFIXES
from scriptfall.game.items.definitions import BASE_ITEMS
from scriptfall.game.items.models import ItemInstance, Rarity, RolledAffix
from scriptfall.game.stats import StatModifier
from scriptfall.game.items.powers import LEGENDARY_POWERS

T = TypeVar('T')
AFFIX_COUNTS = MappingProxyType({Rarity.COMMON: (0, 0), Rarity.MAGIC: (1, 2), Rarity.RARE: (3, 4), Rarity.LEGENDARY: (4, 4)})


def eligible_affixes(item_type, item_level, excluded_families=(), kind=None):
    return tuple(a for a in AFFIXES.values() if item_type in a.allowed_item_types
                 and a.min_item_level <= item_level and a.family not in excluded_families
                 and (kind is None or a.kind == kind))


def roll_affix(definition, item_level, rng):
    tier_index, tier = definition.eligible_tier(item_level)
    value = (rng.randint(int(tier.min_value), int(tier.max_value))
             if float(tier.min_value).is_integer() and float(tier.max_value).is_integer()
             else round(rng.uniform(tier.min_value, tier.max_value), 4))
    return RolledAffix(definition.id, tier_index, value)


def item_modifiers(base_id, affixes, enhancement_level=0):
    from scriptfall.game.enhancement import enhanced_base_stats
    return enhanced_base_stats(base_id, enhancement_level) + tuple(
        StatModifier(a.stat, percent=roll.value) if a.percent else StatModifier(a.stat, flat=roll.value)
        for roll in affixes for a in (AFFIXES[roll.definition_id],))


def weighted_choice(weights: tuple[tuple[T, float], ...], rng: Random) -> T:
    if not weights or any(not isfinite(w) or w < 0 for _, w in weights):
        raise ValueError('Weights must be finite, nonnegative and nonempty')
    total = sum(w for _, w in weights)
    if not isfinite(total) or total <= 0:
        raise ValueError('Weights must have a positive finite total')
    roll = rng.random() * total
    last = next(value for value, weight in reversed(weights) if weight > 0)
    for value, weight in weights:
        if weight > 0 and roll < weight:
            return value
        roll -= weight
    return last  # Floating-point boundary only; zero weights never win.


def generate_item(base_id: str, rarity: Rarity, item_level: int, rng: Random, *,
                  class_id: str | None = None,
                  power_weights: tuple[tuple[str, float], ...] | None = None) -> ItemInstance:
    base = BASE_ITEMS[base_id]
    if item_level < base.required_level:
        raise ValueError('Item level is below the base requirement')
    minimum, maximum = AFFIX_COUNTS[rarity]
    count = rng.randint(minimum, maximum)
    eligible = eligible_affixes(base.item_type, item_level)
    if len({a.family for a in eligible}) < count:
        raise ValueError('Not enough eligible affix families for rarity')
    rolled = []
    modifiers = list(base.base_stats)
    for _ in range(count):
        definition = weighted_choice(tuple((a, a.weight) for a in eligible), rng)
        roll = roll_affix(definition, item_level, rng)
        value = roll.value
        rolled.append(roll)
        modifiers.append(StatModifier(definition.stat, percent=value) if definition.percent
                         else StatModifier(definition.stat, flat=value))
        eligible = [a for a in eligible if a.family != definition.family]
    item_id = str(UUID(int=rng.getrandbits(128), version=4))
    power_id = None
    if rarity == Rarity.LEGENDARY:
        weights = power_weights if power_weights is not None else tuple((p.id, p.weight) for p in LEGENDARY_POWERS.values())
        weighted_choice(weights, Random(0))
        if any(id not in LEGENDARY_POWERS for id, _ in weights):
            raise ValueError('Unknown legendary power')
        candidates = tuple((id, weight) for id, weight in weights
                           if LEGENDARY_POWERS[id].eligible(base.item_type, item_level, class_id))
        if not candidates:
            raise ValueError('No eligible legendary power for item/class/level')
        power_id = weighted_choice(candidates, rng)
    return ItemInstance(item_id, base.id, rarity, item_level, tuple(rolled), tuple(modifiers), power_id)
