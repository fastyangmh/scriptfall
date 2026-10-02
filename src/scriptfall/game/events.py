"""Bounded historical facts, detached from mutable game state."""
from collections import Counter, deque
from dataclasses import dataclass, fields, is_dataclass, replace
from types import MappingProxyType
from typing import Mapping
from scriptfall.game.items.models import ItemView


def freeze(value):
    if isinstance(value, Mapping):
        return MappingProxyType({freeze(key): freeze(item) for key, item in value.items()})
    if isinstance(value, (tuple, list)):
        return tuple(freeze(item) for item in value)
    if isinstance(value, (set, frozenset)):
        return frozenset(freeze(item) for item in value)
    if value is None or isinstance(value, (str, bytes, int, float, bool)):
        return value
    if is_dataclass(value) and value.__dataclass_params__.frozen:
        return replace(value, **{field.name: freeze(getattr(value, field.name)) for field in fields(value) if field.init})
    raise TypeError('Event payloads must contain immutable values or frozen views')


@dataclass(frozen=True)
class EventView:
    id: int
    type: str
    tick: int
    source_id: int | str | None
    target_id: int | str | None
    data: Mapping[str, object]

    @property
    def item(self) -> ItemView | None:
        return self.data.get('item')


class EventBuffer:
    def __init__(self, capacity: int = 512) -> None:
        if capacity < 1:
            raise ValueError('Event capacity must be positive')
        self._events: deque[EventView] = deque(maxlen=capacity)
        self._next_id = 1
        self._counts = Counter()

    def emit(self, type: str, tick: int, source_id=None, target_id=None, **data) -> EventView:
        if any(value is not None and not isinstance(value, (str, int)) for value in (source_id, target_id)):
            raise TypeError('Event source/target must be IDs, not entities')
        event = EventView(self._next_id, type, tick, source_id, target_id, freeze(data))
        self._next_id += 1
        self._events.append(event)
        self._counts[type] += 1
        return event

    def views(self) -> tuple[EventView, ...]:
        return tuple(self._events)

    def count(self, type: str) -> int:
        """Lifetime count survives bounded detail eviction; reset with simulation."""
        return self._counts[type]
