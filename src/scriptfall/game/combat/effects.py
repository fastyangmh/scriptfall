"""Refreshable effects and deterministic periodic ticks on simulation time."""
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
    tick_interval: float = 0
    tick_remaining: float = 0
    tick_damage: float = 0


@dataclass(frozen=True)
class StatusView:
    id: str
    duration: float
    source: int | str
    remaining: float
    movement_multiplier: float
    stat_modifiers: tuple[StatModifier, ...] = ()
    tick_interval: float = 0
    tick_remaining: float = 0
    tick_damage: float = 0


def advance_effects(entity, dt):
    """Expire effects and resolve fixed periodic ticks, including the final tick."""
    if not entity.effects:
        return ()
    from scriptfall.game.combat.damage import DamageRequest
    from scriptfall.game.skills import DamageType
    requests = []
    for effect in entity.effects:
        active_dt = min(dt, effect.remaining)
        if effect.tick_interval and entity.hp > 0:
            effect.tick_remaining -= active_dt
            while effect.tick_remaining <= 1e-9:
                requests.append(DamageRequest(effect.source, entity.id, DamageType.FIRE if effect.id == 'burn' else DamageType.POISON,
                    effect.tick_damage, 0, can_crit=False))
                effect.tick_remaining += effect.tick_interval
        effect.remaining -= dt
    entity.effects[:] = [e for e in entity.effects if e.remaining > 1e-9]
    return tuple(requests)
