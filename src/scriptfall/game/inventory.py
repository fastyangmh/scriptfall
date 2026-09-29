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

    @property
    def full(self) -> bool:
        return len(self._items) >= self.capacity

    def items(self) -> tuple[ItemInstance, ...]:
        return tuple(item for _, item in self.slots())

    def slots(self) -> tuple[tuple[int, ItemInstance], ...]:
        """Occupied positions; absent positions are empty, including internal gaps."""
        return tuple(sorted((self._positions[item.id], item) for item in self._items.values()))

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

    def restore_slots(self, slots):
        """Restore a validated transaction snapshot, retaining gaps and order."""
        restored = Inventory(self.capacity)
        for position, item in slots:
            restored.add(item, position=position)
        self._items, self._positions = restored._items, restored._positions

    def replace(self, item: ItemInstance) -> None:
        """Replace an owned instance while retaining its occupied position."""
        self.get(item.id)
        self._items[item.id] = item

    def remove(self, item_id: str) -> ItemInstance:
        item = self.get(item_id)
        del self._items[item_id]
        del self._positions[item_id]
        return item
