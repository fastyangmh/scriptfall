"""Pure exact-item final ownership planning for optional preset equipment."""
from dataclasses import dataclass
from scriptfall.game.equipment import resolve_slot
from scriptfall.game.items.definitions import BASE_ITEMS
from scriptfall.game.items.models import ItemView
from scriptfall.game.items.slots import EquipmentSlot
from scriptfall.game.items.sets import validate_membership
from scriptfall.game.immutable import value_hash, value_state


@dataclass(frozen=True)
class EquipmentChange:
    __hash__ = value_hash
    __getstate__ = value_state
    slot: str
    item_id: str | None
    display_name: str
    current: ItemView | None
    target: ItemView | None
    source: str
    destination: str
    reason: str = ''


@dataclass(frozen=True)
class EquipmentPlan:
    inventory: tuple
    stash: tuple
    equipment: tuple
    changes: tuple[EquipmentChange, ...]
    reasons: tuple[str, ...]


def plan_equipment(captured, inventory, stash, equipment, inventory_capacity, stash_capacity):
    """Remove all incoming items first; displaced items prefer inventory then stash.

    Inputs are immutable instances or detached views. Positions of untouched
    items survive; new storage uses the lowest free position in slot order.
    No global item lookup, temporary ownership, mutation, save or RNG.
    """
    from scriptfall.game.items.views import item_view
    def view(item):
        return item if isinstance(item, ItemView) else item_view(item)
    owned, locations, reasons = {}, {}, []
    for location, pairs in (('inventory', inventory), ('stash', stash), ('equipped', equipment)):
        for position, item in pairs:
            if item.id in owned:
                reasons.append(f'Conflicting ownership for item {item.id}')
            owned[item.id] = item
            locations[item.id] = f'{location}:{position}'
    targets, changes = {}, []
    current = dict(equipment)
    for slot, item_id, name in captured:
        item = owned.get(item_id)
        reason = ''
        if item is None:
            reason = f'{slot}: missing exact item {name}'
        else:
            try:
                validate_membership(item)
                if item.base_id not in BASE_ITEMS:
                    raise ValueError('unknown equipment base')
                resolve_slot(BASE_ITEMS[item.base_id], set(), slot)
            except ValueError as error:
                reason = f'{slot}: {error}'
        if reason:
            reasons.append(reason)
        else:
            targets[EquipmentSlot(slot)] = item
        changes.append(EquipmentChange(slot, item_id, view(item).name if item else name,
            view(current[EquipmentSlot(slot)]) if EquipmentSlot(slot) in current else None,
            view(item) if item else None, locations.get(item_id, 'missing'), f'equipped:{slot}', reason))
    incoming = {item.id for item in targets.values()}
    carried = {position: item for position, item in inventory if item.id not in incoming}
    stored = {position: item for position, item in stash if item.id not in incoming}
    for slot in EquipmentSlot:
        item = current.get(slot)
        if item is None:
            continue
        if slot not in targets:
            changes.append(EquipmentChange(str(slot), None, 'Empty', view(item), None,
                                          'empty', f'equipped:{slot}'))
        if item.id in incoming:
            continue
        destination = ''
        for label, collection, capacity in (('inventory', carried, inventory_capacity), ('stash', stored, stash_capacity)):
            if len(collection) < capacity:
                position = next(p for p in range(capacity) if p not in collection)
                collection[position] = item
                destination = f'{label}:{position}'
                break
        reason = '' if destination else f'{slot}: no inventory or stash capacity for {view(item).name}'
        if reason:
            reasons.append(reason)
        changes.append(EquipmentChange(str(slot), item.id, view(item).name, view(item), None,
                                      f'equipped:{slot}', destination or 'unavailable', reason))
    return EquipmentPlan(tuple(sorted(carried.items())), tuple(sorted(stored.items())),
        tuple((slot, targets[slot]) for slot in EquipmentSlot if slot in targets), tuple(changes), tuple(reasons))
