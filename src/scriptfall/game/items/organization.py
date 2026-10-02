"""Deterministic presentation operations; never changes ownership or saves."""
from scriptfall.game.items.models import Rarity
from scriptfall.game.items.definitions import BASE_ITEMS


def organized_items(items, *, sort=None, descending=False, text='', rarity=None, slot=None):
    """Primary sort direction applies only to the primary key; ties use name then ID.

    No sort preserves authoritative slot iteration. Slot filters include both ring slots.
    """
    if sort not in (None, 'name', 'rarity', 'level'):
        raise ValueError('unknown item sort')
    query = text.casefold().strip()
    rows = tuple(item for item in items if
                 (not query or query in item.name.casefold()) and
                 (rarity is None or item.rarity == rarity) and
                 (slot is None or slot in BASE_ITEMS[item.base_id].allowed_slots))
    if sort is None:
        return rows
    ordered = sorted(rows, key=lambda item: (item.name.casefold(), item.id))
    key = {'name': lambda item: item.name.casefold(),
           'rarity': lambda item: list(Rarity).index(item.rarity),
           'level': lambda item: item.item_level}[sort]
    return tuple(sorted(ordered, key=key, reverse=descending))
