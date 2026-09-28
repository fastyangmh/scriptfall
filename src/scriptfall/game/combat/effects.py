"""Minimal refreshable movement slow; time is advanced by simulation ticks."""
from dataclasses import dataclass
from scriptfall.game.stats import StatModifier


@dataclass
class StatusEffect:
    id: str
    duration: float
    source: int | str
    remaining: float
    movement_multiplier: float
    stat_modifiers: tuple[StatModifier, ...] = ()


@dataclass(frozen=True)
class StatusView:
    id: str
    duration: float
    source: int | str
    remaining: float
    movement_multiplier: float
    stat_modifiers: tuple[StatModifier, ...] = ()
