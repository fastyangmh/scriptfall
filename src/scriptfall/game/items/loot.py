"""Configurable shared loot pipeline, including eligible legendary powers."""
from dataclasses import dataclass, replace
from types import MappingProxyType
from random import Random
from hashlib import sha256
from math import isfinite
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
    set_weight: float = 0

    def __post_init__(self) -> None:
        if not isfinite(self.set_weight) or not 0 <= self.set_weight <= 100:
            raise ValueError('Set category weight must be between zero and 100')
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


# Split existing base intervals with same-type variants. Keeping each pair
# adjacent preserves every historical item-type boundary and downstream draws.
# Base identity changes, but affix RNG consumption and Legendary fallback do not.
BASE_VARIANTS = MappingProxyType({
    'iron_sword': 'balanced_sword', 'arcane_focus': 'warding_focus',
    'plate_chest': 'padded_chest', 'leather_gloves': 'duelist_gloves',
    'copper_ring': 'guard_ring', 'silver_amulet': 'flow_amulet',
})
BASE_WEIGHTS = tuple(entry for base_id in BASE_ITEMS if base_id not in BASE_VARIANTS.values()
                     for entry in (((base_id, .5), (BASE_VARIANTS[base_id], .5))
                                   if base_id in BASE_VARIANTS else ((base_id, 1),)))
BASIC_LOOT = LootTable(1.0, BASE_WEIGHTS, RARITY_WEIGHTS, (1, 12))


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
            candidates = tuple((id, w) for id, w in table.base_item_weights if w > 0 and eligible(id))
            if candidates:
                base_id = weighted_choice(candidates, rng)
            else:
                # Restricted tables can contain no eligible class/type/level.
                # Preserve the rolled base without inventing an off-class power.
                rarity = Rarity.RARE
    item = generate_item(base_id, rarity, level, rng, class_id=class_id,
                         power_weights=table.legendary_power_weights)
    return classify_set_drop(item, table, class_id)


def classify_set_drop(item, table, class_id):
    """Replace within the existing roll budget; preserve the ordinary RNG stream.

    Legendary rolls are reserved. Remaining results use explicit ordinary/Set
    weights on a detached stream seeded from the reproducible instance ID.
    """
    if not table.set_weight or item.rarity == Rarity.LEGENDARY:
        return item
    from scriptfall.game.items.sets import EQUIPMENT_SETS, generate_set_piece
    candidates = tuple((s, p) for s in EQUIPMENT_SETS.values()
        if class_id is None or s.class_id == class_id for p in s.pieces
        if any(base == p.base_id and weight > 0 for base, weight in table.base_item_weights)
        and BASE_ITEMS[p.base_id].required_level <= item.item_level)
    if not candidates:
        return item
    seed = sha256(f'{item.id}:{class_id}:equipment-set'.encode()).digest()
    rng = Random(int.from_bytes(seed, 'big'))
    category = weighted_choice((('ordinary', 100 - table.set_weight), ('set', table.set_weight)), rng)
    if category == 'ordinary':
        return item
    definition, piece = rng.choice(candidates)
    # Retain the original UUID/level, while Rare affixes use only this stream.
    return replace(generate_set_piece(definition.id, piece.id, item.item_level, rng), id=item.id)


# Training retains its original guaranteed drop; dungeon profiles are tuned data.
LOOT_PROFILES = MappingProxyType({
    'normal': (replace(BASIC_LOOT, drop_chance=0.35, item_level_range=(1, 5), set_weight=4), 1),
    'elite': (replace(BASIC_LOOT, drop_chance=0.9, rarity_weights=((Rarity.COMMON, 10), (Rarity.MAGIC, 55), (Rarity.RARE, 30), (Rarity.LEGENDARY, 5)), set_weight=4), 1),
    'boss': (replace(BASIC_LOOT, rarity_weights=((Rarity.COMMON, 0), (Rarity.MAGIC, 25), (Rarity.RARE, 55), (Rarity.LEGENDARY, 20)), set_weight=4), 3),
    'chest': (replace(BASIC_LOOT, set_weight=4), 2),
})
