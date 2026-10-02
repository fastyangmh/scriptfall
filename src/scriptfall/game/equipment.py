"""Slot transactions and objective final-stat comparison using the stat system."""
from dataclasses import fields
from functools import lru_cache
from types import MappingProxyType
from typing import Mapping
from scriptfall.game.inventory import Inventory, ItemError
from scriptfall.game.items.definitions import BASE_ITEMS
from scriptfall.game.items.models import BaseItem, EquipmentView, ItemInstance, ItemView
from scriptfall.game.items.slots import EquipmentSlot, ItemType
from scriptfall.game.items.views import item_view
from scriptfall.game.stats import PrimaryStat, StatModifier, Stats, calculate_stats


def resolve_slot(base: BaseItem, occupied: set[EquipmentSlot],
                 requested: EquipmentSlot | str | None = None) -> EquipmentSlot:
    if requested is not None:
        try:
            slot = EquipmentSlot(requested)
        except ValueError:
            raise ItemError('unknown equipment slot') from None
        if slot not in base.allowed_slots:
            raise ItemError('item is incompatible with slot')
        return slot
    if base.item_type == ItemType.RING:
        for slot in base.allowed_slots:
            if slot not in occupied:
                return slot
        raise ItemError('both ring slots are occupied; specify a slot')
    return base.equipment_slot


class Equipment:
    def __init__(self, class_id: str | None = None) -> None:
        self._slots: dict[EquipmentSlot, ItemInstance] = {}
        self.revision = 0
        self.class_id = class_id

    def items(self) -> tuple[tuple[EquipmentSlot, ItemInstance], ...]:
        return tuple((slot, self._slots[slot]) for slot in EquipmentSlot if slot in self._slots)

    def views(self) -> tuple[EquipmentView, ...]:
        items = self.items()
        # Compare actual contents: economy rollback can restore a prior revision.
        if items != getattr(self, '_view_items', None):
            self._view_cache = tuple(EquipmentView(slot, item_view(self._slots[slot]) if slot in self._slots else None)
                                     for slot in EquipmentSlot)
            self._view_items = items
        return self._view_cache

    def modifiers(self) -> tuple[StatModifier, ...]:
        from scriptfall.game.items.sets import set_modifiers
        return tuple(modifier for slot in EquipmentSlot for item in (self._slots.get(slot),)
                     if item is not None for modifier in item.modifiers) + set_modifiers(self.items(), self.class_id)

    def equip(self, inventory: Inventory, item_id: str,
              requested: EquipmentSlot | str | None = None) -> EquipmentSlot:
        item = inventory.get(item_id)
        from scriptfall.game.items.sets import validate_membership
        try:
            validate_membership(item)
        except ValueError as error:
            raise ItemError(str(error)) from error
        if any(other.id == item_id for other in self._slots.values()):
            raise ItemError('item is already equipped')
        slot = resolve_slot(BASE_ITEMS[item.base_id], set(self._slots), requested)
        previous = self._slots.get(slot)
        if previous and any(i.id == previous.id for i in inventory.items()):
            raise ItemError('duplicate replaced item')
        # Removing the incoming item guarantees room for the outgoing item, even
        # when inventory starts full. All validation precedes these mutations.
        inventory.remove(item_id)
        if previous:
            inventory.add(previous)
        self._slots[slot] = item
        self.revision += 1
        return slot

    def unequip(self, inventory: Inventory, slot: EquipmentSlot | str) -> ItemInstance:
        try:
            slot = EquipmentSlot(slot)
        except ValueError:
            raise ItemError('unknown equipment slot') from None
        if slot not in self._slots:
            raise ItemError('equipment slot is empty')
        item = self._slots[slot]
        inventory.add(item)  # Failure leaves the equipment slot untouched.
        del self._slots[slot]
        self.revision += 1
        return item


@lru_cache(maxsize=1024)
def compare_item(base: Stats, primary: PrimaryStat, intrinsic: tuple[StatModifier, ...],
                 equipment: tuple[EquipmentView, ...], candidate: ItemView,
                 requested: EquipmentSlot | str | None = None, *, class_id: str | None = None) -> Mapping[str, float]:
    occupied = {view.slot for view in equipment if view.item is not None}
    current_slot = next((view.slot for view in equipment if view.item and view.item.id == candidate.id), None)
    if current_slot is not None and requested is None:
        slot = current_slot
    else:
        slot = resolve_slot(BASE_ITEMS[candidate.base_id], occupied, requested)
    # Moving an already equipped ring to another slot also removes it from its
    # original slot, so comparison never counts the same instance twice.
    remaining = tuple(m for view in equipment if view.slot != slot and view.item
                      and view.item.id != candidate.id for m in view.item.modifiers)
    existing = tuple(m for view in equipment if view.item for m in view.item.modifiers)
    from scriptfall.game.items.sets import set_modifiers
    before_items = tuple((v.slot, v.item) for v in equipment if v.item)
    after_items = tuple((s, i) for s, i in before_items if s != slot and i.id != candidate.id) + ((slot, candidate),)
    before = calculate_stats(base, primary, intrinsic + existing + set_modifiers(before_items, class_id))
    after = calculate_stats(base, primary, intrinsic + remaining + candidate.modifiers + set_modifiers(after_items, class_id))
    return MappingProxyType({f.name: getattr(after, f.name) - getattr(before, f.name)
                             for f in fields(Stats)
                             if abs(getattr(after, f.name) - getattr(before, f.name)) > 1e-9})
