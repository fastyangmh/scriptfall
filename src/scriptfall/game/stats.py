"""Base values, modifier calculation and current character vitals."""
from dataclasses import dataclass, field, fields
from functools import lru_cache
from math import isfinite
from typing import Literal
from scriptfall.game.immutable import value_hash, value_state

PrimaryStat = Literal['strength', 'dexterity', 'intelligence']


@dataclass(frozen=True)
class Stats:
    __hash__ = value_hash
    __getstate__ = value_state
    max_health: float = 40
    max_resource: float = 0
    strength: float = 0
    dexterity: float = 0
    intelligence: float = 0
    armor: float = 0
    attack_power: float = 5
    attack_speed: float = 1
    movement_speed: float = 24
    critical_chance: float = 0
    critical_damage: float = 1.5
    physical_damage: float = 0
    fire_damage: float = 0
    cold_damage: float = 0
    lightning_damage: float = 0
    poison_damage: float = 0
    cooldown_reduction: float = 0
    resource_regeneration: float = 0
    fire_resistance: float = 0
    cold_resistance: float = 0


@dataclass(frozen=True)
class StatModifier:
    __hash__ = value_hash
    __getstate__ = value_state
    stat: str
    flat: float = 0
    percent: float = 0


@lru_cache(maxsize=2048)
def calculate_stats(base: Stats, primary: PrimaryStat,
                    modifiers: tuple[StatModifier, ...] = ()) -> Stats:
    """(Base + flat + primary bonus for attack power) * (1 + percent sum)."""
    values = {field.name: getattr(base, field.name) for field in fields(base)}
    percentages = dict.fromkeys(values, 0.0)
    for modifier in modifiers:
        if modifier.stat not in values:
            raise ValueError(f'Unknown stat: {modifier.stat}')
        if not all(isfinite(v) for v in (modifier.flat, modifier.percent)):
            raise ValueError('Stat modifiers must be finite')
        values[modifier.stat] += modifier.flat
        percentages[modifier.stat] += modifier.percent
    for name in ('strength', 'dexterity', 'intelligence'):
        values[name] = max(0, values[name] * (1 + percentages[name]))
    values['attack_power'] += values[primary] * 0.5
    for name in values.keys() - {'strength', 'dexterity', 'intelligence'}:
        values[name] = max(0, values[name] * (1 + percentages[name]))
    if not all(isfinite(v) for v in values.values()):
        raise ValueError('Stats must be finite')
    values['max_health'] = max(1, values['max_health'])
    values['attack_speed'] = max(0.1, values['attack_speed'])
    values['critical_chance'] = min(1, values['critical_chance'])
    values['critical_damage'] = max(1, values['critical_damage'])
    values['cooldown_reduction'] = min(0.75, values['cooldown_reduction'])
    return Stats(**values)


@dataclass
class CharacterStats:
    base: Stats
    primary: PrimaryStat = 'strength'
    modifiers: tuple[StatModifier, ...] = ()
    equipment_modifiers: tuple[StatModifier, ...] = field(default=(), init=False)
    effect_modifiers: tuple[StatModifier, ...] = field(default=(), init=False)
    level_modifiers: tuple[StatModifier, ...] = field(default=(), init=False)
    allocation_modifiers: tuple[StatModifier, ...] = field(default=(), init=False)
    paragon_modifiers: tuple[StatModifier, ...] = field(default=(), init=False)
    derived: Stats = field(init=False)
    health: float = field(init=False)
    resource: float = field(init=False)

    def __post_init__(self) -> None:
        self.derived = calculate_stats(self.base, self.primary, self.modifiers)
        self.health = self.derived.max_health
        self.resource = self.derived.max_resource

    def recalculate(self, modifiers: tuple[StatModifier, ...]) -> None:
        self._recalculate(modifiers, self.equipment_modifiers)

    def set_equipment_modifiers(self, modifiers: tuple[StatModifier, ...]) -> None:
        self._recalculate(self.modifiers, modifiers)

    def set_effect_modifiers(self, modifiers: tuple[StatModifier, ...]) -> None:
        self._recalculate(self.modifiers, self.equipment_modifiers, modifiers)

    def set_level_modifiers(self, modifiers: tuple[StatModifier, ...]) -> None:
        self._recalculate(self.modifiers, self.equipment_modifiers, growth=modifiers)

    def set_allocation_modifiers(self, modifiers: tuple[StatModifier, ...]) -> None:
        old = self.allocation_modifiers
        self.allocation_modifiers = modifiers
        try:
            self._recalculate(self.modifiers, self.equipment_modifiers)
        except Exception:
            self.allocation_modifiers = old
            raise

    def set_paragon_modifiers(self, modifiers):
        old = self.paragon_modifiers
        self.paragon_modifiers = modifiers
        try:
            self._recalculate(self.modifiers, self.equipment_modifiers)
        except Exception:
            self.paragon_modifiers = old
            raise

    def set_build_modifiers(self, allocations: tuple[StatModifier, ...], effects: tuple[StatModifier, ...]) -> None:
        derived = calculate_stats(self.base, self.primary, self.modifiers + self.level_modifiers +
                                  self.equipment_modifiers + effects + allocations + self.paragon_modifiers)
        self.allocation_modifiers, self.effect_modifiers, self.derived = allocations, effects, derived
        self.health = max(0, min(self.health, derived.max_health))
        self.resource = max(0, min(self.resource, derived.max_resource))

    def _recalculate(self, intrinsic: tuple[StatModifier, ...],
                     equipment: tuple[StatModifier, ...],
                     effects: tuple[StatModifier, ...] | None = None,
                     growth: tuple[StatModifier, ...] | None = None) -> None:
        effects = self.effect_modifiers if effects is None else effects
        growth = self.level_modifiers if growth is None else growth
        derived = calculate_stats(self.base, self.primary, intrinsic + growth + equipment + effects + self.allocation_modifiers + self.paragon_modifiers)
        self.modifiers, self.equipment_modifiers, self.effect_modifiers = intrinsic, equipment, effects
        self.level_modifiers = growth
        self.derived = derived
        self.health = max(0, min(self.health, derived.max_health))
        self.resource = max(0, min(self.resource, derived.max_resource))
