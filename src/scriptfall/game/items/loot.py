"""Configurable shared loot pipeline, including eligible legendary powers."""
from dataclasses import dataclass, replace
from types import MappingProxyType
from random import Random
from scriptfall.game.items.definitions import BASE_ITEMS
from scriptfall.game.items.generation import generate_item, weighted_choice
from scriptfall.game.items.models import ItemInstance, Rarity
from scriptfall.game.items.powers import LEGENDARY_POWERS

RARITY_WEIGHTS = ((Rarity.COMMON, 60), (Rarity.MAGIC, 28), (Rarity.RARE, 10), (Rarity.LEGENDARY, 2))


@dataclass(frozen=True)
class LootTable:
    drop_chance: float
    base_item_weights: tuple[tuple[str, float], ...]
    rarity_weights: tuple[tuple[Rarity, float], ...]
    item_level_range: tuple[int, int]
    legendary_power_weights: tuple[tuple[str, float], ...] | None = None

    def __post_init__(self) -> None:
        if not 0 <= self.drop_chance <= 1:
            raise ValueError('Invalid drop chance')
        low, high = self.item_level_range
        if low < 1 or high < low:
            raise ValueError('Invalid item level range')
        # Validate weights/content without consuming the caller's RNG.
        weighted_choice(self.base_item_weights, Random(0))
        weighted_choice(self.rarity_weights, Random(0))
        for base_id, _ in self.base_item_weights:
            if BASE_ITEMS[base_id].required_level > low:
                raise ValueError('Loot level range cannot generate this base')
        if any(rarity not in Rarity for rarity, _ in self.rarity_weights):
            raise ValueError('Unknown rarity')
        if self.legendary_power_weights is not None:
            weighted_choice(self.legendary_power_weights, Random(0))
            if any(id not in LEGENDARY_POWERS for id, _ in self.legendary_power_weights):
                raise ValueError('Unknown legendary power')


BASIC_LOOT = LootTable(1.0, tuple((base_id, 1) for base_id in BASE_ITEMS), RARITY_WEIGHTS, (1, 12))


def roll_loot(table: LootTable, rng: Random, *, class_id: str | None = None) -> ItemInstance | None:
    if rng.random() >= table.drop_chance:
        return None
    base_id = weighted_choice(table.base_item_weights, rng)
    rarity = weighted_choice(table.rarity_weights, rng)
    level = rng.randint(*table.item_level_range)
    if rarity == Rarity.LEGENDARY:
        power_ids = tuple(id for id, weight in table.legendary_power_weights if weight > 0) if table.legendary_power_weights is not None else tuple(LEGENDARY_POWERS)
        def eligible(id):
            return any(LEGENDARY_POWERS[p].eligible(BASE_ITEMS[id].item_type, level, class_id) for p in power_ids)
        if not eligible(base_id):
            base_id = weighted_choice(tuple((id, w) for id, w in table.base_item_weights if eligible(id)), rng)
    return generate_item(base_id, rarity, level, rng, class_id=class_id,
                         power_weights=table.legendary_power_weights)


# Training retains its original guaranteed drop; dungeon profiles are tuned data.
LOOT_PROFILES = MappingProxyType({
    'normal': (replace(BASIC_LOOT, drop_chance=0.35, item_level_range=(1, 5)), 1),
    'elite': (replace(BASIC_LOOT, drop_chance=0.9, rarity_weights=((Rarity.COMMON, 10), (Rarity.MAGIC, 55), (Rarity.RARE, 30), (Rarity.LEGENDARY, 5))), 1),
    'boss': (replace(BASIC_LOOT, rarity_weights=((Rarity.COMMON, 0), (Rarity.MAGIC, 25), (Rarity.RARE, 55), (Rarity.LEGENDARY, 20))), 3),
    'chest': (BASIC_LOOT, 2),
})
