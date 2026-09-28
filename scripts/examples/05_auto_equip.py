"""Conservative player policy: accept positive deltas with no stat losses."""
from scriptfall import EquipmentSlot, player


def update():
    for item in player.inventory():
        slots = (EquipmentSlot.RING_1, EquipmentSlot.RING_2) if item.item_type == 'ring' else (None,)
        for slot in slots:
            changes = player.compare(item, slot)
            if changes and all(value >= 0 for value in changes.values()):
                print('Equipping', item.name, dict(changes))
                player.equip(item, slot)
                return  # Commands affect the next tick, not the current snapshot.
