"""A bounded collection of individual immutable item instances."""
from scriptfall.game.items.models import ItemInstance


class ItemError(ValueError):
    pass


class Inventory:
    def __init__(self, capacity: int = 30) -> None:
        if capacity < 0:
            raise ValueError('Inventory capacity cannot be negative')
        self.capacity = capacity
        self._items: dict[str, ItemInstance] = {}
        self._positions: dict[str, int] = {}
        self._slot_cache = None
        self._item_cache = None

    @property
    def full(self) -> bool:
        return len(self._items) >= self.capacity

    def items(self) -> tuple[ItemInstance, ...]:
        if self._item_cache is None:
            self._item_cache = tuple(item for _, item in self.slots())
        return self._item_cache

    def slots(self) -> tuple[tuple[int, ItemInstance], ...]:
        """Occupied positions; absent positions are empty, including internal gaps."""
        if self._slot_cache is None:
            self._slot_cache = tuple(sorted((self._positions[item.id], item) for item in self._items.values()))
        return self._slot_cache

    def _invalidate(self):
        self._slot_cache = self._item_cache = None

    def get(self, item_id: str) -> ItemInstance:
        try:
            return self._items[item_id]
        except KeyError:
            raise ItemError('item is not in inventory') from None

    def add(self, item: ItemInstance, *, position: int | None = None) -> None:
        if item.id in self._items:
            raise ItemError('duplicate item instance')
        if self.full:
            raise ItemError('inventory is full')
        occupied = set(self._positions.values())
        if position is None:
            position = next(index for index in range(self.capacity) if index not in occupied)
        if type(position) is not int or not 0 <= position < self.capacity or position in occupied:
            raise ItemError('invalid or occupied inventory position')
        self._items[item.id] = item
        self._positions[item.id] = position
        self._invalidate()

    def restore_slots(self, slots):
        """Restore a validated transaction snapshot, retaining gaps and order."""
        restored = Inventory(self.capacity)
        for position, item in slots:
            restored.add(item, position=position)
        self._items, self._positions = restored._items, restored._positions
        self._invalidate()

    def replace(self, item: ItemInstance) -> None:
        """Replace an owned instance while retaining its occupied position."""
        self.get(item.id)
        self._items[item.id] = item
        self._invalidate()

    def remove(self, item_id: str) -> ItemInstance:
        item = self.get(item_id)
        del self._items[item_id]
        del self._positions[item_id]
        self._invalidate()
        return item
