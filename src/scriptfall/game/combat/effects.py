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
    direction: tuple[float, float] | None = None
    position: tuple[float, float] | None = None
    radius: float = 0
    cone_cosine: float = .5
    resolve_generated: float = 0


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
    direction: tuple[float, float] | None = None
    position: tuple[float, float] | None = None
    radius: float = 0
    cone_cosine: float = .5
    resolve_generated: float = 0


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


def knight_position_modifiers(effects, position, slots, ranks):
    """Pure final-build armor contribution, shared by stats and build previews."""
    from math import dist
    if 'sanctuary' not in slots or 'steadfast' not in slots:
        return ()
    zone = next((e for e in effects if e.id == 'sanctuary' and e.remaining > 1e-9
                 and dist(e.position, position) <= e.radius), None)
    if zone is None:
        return ()
    from scriptfall.game.skills import SKILLS
    return (StatModifier('armor', flat=SKILLS['steadfast'].at_rank(ranks.get('steadfast', 1)).passive_value),)
