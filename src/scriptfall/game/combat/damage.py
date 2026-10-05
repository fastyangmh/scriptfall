"""One damage calculation for players, skills and monsters."""
from dataclasses import dataclass
from random import Random
from scriptfall.game.skills import DamageType
from scriptfall.game.stats import Stats


@dataclass(frozen=True)
class DamageRequest:
    source_id: int
    target_id: int
    damage_type: DamageType
    base_damage: float
    multiplier: float = 1
    legendary_power_id: str | None = None
    can_crit: bool = True


@dataclass(frozen=True)
class DamageEvent:
    source_id: int
    target_id: int
    damage_type: DamageType
    amount: float
    critical: bool
    # Attempt consumed, but no successful-hit effects may run.
    legendary_power_id: str | None = None
    dodged: bool = False


def calculate_damage(request: DamageRequest, attacker: Stats, defender: Stats,
                     rng: Random) -> DamageEvent:
    critical = request.can_crit and rng.random() < attacker.critical_chance
    amount = max(0, request.base_damage + attacker.attack_power * request.multiplier)
    amount *= 1 + getattr(attacker, f'{request.damage_type}_damage', 0)
    if critical:
        amount *= attacker.critical_damage
    if request.damage_type == DamageType.PHYSICAL:
        amount *= 100 / (100 + defender.armor)
    elif request.damage_type in (DamageType.FIRE, DamageType.COLD):
        amount *= 100 / (100 + getattr(defender, f'{request.damage_type}_resistance'))
    return DamageEvent(request.source_id, request.target_id, request.damage_type, amount, critical, request.legendary_power_id)
