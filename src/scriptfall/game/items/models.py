"""Immutable static content, generated instances and detached presentation views."""
from __future__ import annotations
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from scriptfall.game.items.currency import Gold
    from scriptfall.game.items.materials import MaterialDrop
from dataclasses import dataclass
from enum import StrEnum
from types import MappingProxyType
from typing import Mapping
from scriptfall.game.items.slots import EquipmentSlot, ItemType, RING_SLOTS, SLOT_TYPES
from scriptfall.game.stats import StatModifier
from scriptfall.game.items.powers import LegendaryPowerView
from scriptfall.game.immutable import value_hash, value_state


class Rarity(StrEnum):
    COMMON = 'Common'
    MAGIC = 'Magic'
    RARE = 'Rare'
    LEGENDARY = 'Legendary'


@dataclass(frozen=True)
class BaseItem:
    id: str
    name: str
    item_type: ItemType
    equipment_slot: EquipmentSlot
    required_level: int
    base_stats: tuple[StatModifier, ...]

    def __post_init__(self) -> None:
        if self.item_type not in SLOT_TYPES[self.equipment_slot]:
            raise ValueError(f'Incompatible item type/slot: {self.id}')
        if self.required_level < 1:
            raise ValueError('Required level must be positive')

    @property
    def allowed_slots(self) -> tuple[EquipmentSlot, ...]:
        return RING_SLOTS if self.item_type == ItemType.RING else (self.equipment_slot,)


@dataclass(frozen=True)
class RolledAffix:
    definition_id: str
    tier: int
    value: float


@dataclass(frozen=True)
class ItemInstance:
    __hash__ = value_hash
    __getstate__ = value_state
    id: str
    base_id: str
    rarity: Rarity
    item_level: int
    affixes: tuple[RolledAffix, ...]
    modifiers: tuple[StatModifier, ...]
    legendary_power_id: str | None = None
    reroll_slot: int | None = None
    reroll_count: int = 0
    power_changed: bool = False
    enhancement_level: int = 0
    set_id: str | None = None
    set_piece_id: str | None = None
    protected: bool = False


@dataclass(frozen=True)
class AffixView:
    id: str
    name: str
    kind: str
    family: str
    tier: int
    stat: str
    value: float
    percent: bool


@dataclass(frozen=True)
class ItemView:
    __hash__ = value_hash
    __getstate__ = value_state
    id: str
    base_id: str
    name: str
    base_name: str
    rarity: Rarity
    item_level: int
    item_type: ItemType
    slot: EquipmentSlot
    affixes: tuple[AffixView, ...]
    base_stats: tuple[StatModifier, ...]
    modifiers: tuple[StatModifier, ...]
    position: tuple[float, float] | None = None
    ground_id: int | None = None
    legendary_power: LegendaryPowerView | None = None
    reroll_slot: int | None = None
    reroll_count: int = 0
    power_changed: bool = False
    enhancement_level: int = 0
    set_id: str | None = None
    set_piece_id: str | None = None
    set_name: str | None = None
    set_piece_name: str | None = None
    protected: bool = False

    @property
    def stats(self) -> Mapping[str, float]:
        """Aggregate flat values; fractional percentages use separate *_percent keys."""
        values: dict[str, float] = {}
        for modifier in self.modifiers:
            if modifier.flat:
                values[modifier.stat] = values.get(modifier.stat, 0) + modifier.flat
            if modifier.percent:
                key = modifier.stat + '_percent'
                values[key] = values.get(key, 0) + modifier.percent
        return MappingProxyType(values)


@dataclass(frozen=True)
class GroundItem:
    id: int
    item: ItemInstance | Gold | MaterialDrop
    position: tuple[float, float]


@dataclass(frozen=True)
class EquipmentView:
    __hash__ = value_hash
    __getstate__ = value_state
    slot: EquipmentSlot
    item: ItemView | None
