"""Skill state and execution; all victims go through the damage pipeline."""
from dataclasses import dataclass, field
from random import Random
from scriptfall.game.commands import CastSkill
from scriptfall.game.combat.damage import DamageEvent, DamageRequest, calculate_damage
from scriptfall.game.combat.effects import StatusEffect
from scriptfall.game.combat.targeting import CastRejected, select_targets
from scriptfall.game.models import Entity
from scriptfall.game.skills import SKILLS, SkillView
from scriptfall.game.combat.legendary import LegendaryEffects


@dataclass
class SkillBook:
    skill_ids: tuple[str, ...]
    cooldowns: dict[str, float] = field(default_factory=dict)
    level: int = 20

    def advance(self, dt: float) -> None:
        for skill_id in self.cooldowns:
            self.cooldowns[skill_id] = max(0, self.cooldowns[skill_id] - dt)

    def views(self) -> tuple[SkillView, ...]:
        return tuple(SkillView(SKILLS[s], self.cooldowns.get(s, 0), self.level >= SKILLS[s].unlock_level) for s in self.skill_ids)


def apply_damage(request: DamageRequest, attacker: Entity, target: Entity,
                 rng: Random) -> DamageEvent:
    event = calculate_damage(request, attacker.stats.derived, target.stats.derived, rng)
    target.hp -= event.amount
    return event


def cast_skill(command: CastSkill, caster: Entity, enemies: list[Entity],
               book: SkillBook, rng: Random, prepare_movement=None,
               powers: LegendaryEffects | None = None) -> tuple[DamageEvent, ...]:
    if caster.hp <= 0:
        raise CastRejected('player is dead')
    if command.skill_id not in book.skill_ids:
        raise CastRejected('unknown or unlearned skill')
    skill = SKILLS[command.skill_id]
    if book.level < skill.unlock_level:
        raise CastRejected(f'{skill.name} requires level {skill.unlock_level}')
    if book.cooldowns.get(skill.id, 0) > 1e-9:
        raise CastRejected('skill on cooldown')
    if caster.stats.resource < skill.resource_cost:
        raise CastRejected('insufficient resource')
    if powers is not None:
        skill = powers.prepare(skill, caster)
    targets = select_targets(skill, command, caster, enemies)
    movement = None
    if skill.movement_distance:
        if prepare_movement is None:
            raise CastRejected('movement skill requires map validation')
        movement = prepare_movement(skill, command, targets)
    caster.stats.resource -= skill.resource_cost
    book.cooldowns[skill.id] = skill.cooldown * (1 - caster.stats.derived.cooldown_reduction) / caster.stats.derived.attack_speed
    if movement:
        movement()
    if skill.buff_duration:
        caster.effects[:] = [e for e in caster.effects if e.id != skill.id]
        caster.effects.append(StatusEffect(skill.id, skill.buff_duration, caster.id, skill.buff_duration, 1, skill.buff_modifiers))
    events = []
    for target in targets:
        if skill.damage == 0 and skill.damage_multiplier == 0:
            continue
        request = DamageRequest(caster.id, target.id, skill.damage_type,
                                skill.damage, skill.damage_multiplier)
        events.append(apply_damage(request, caster, target, rng))
        if skill.slow_duration and target.hp > 0:
            # Refresh this effect rather than multiplying slows indefinitely.
            target.effects[:] = [e for e in target.effects if e.id != 'frost_slow']
            target.effects.append(StatusEffect('frost_slow', skill.slow_duration, caster.id,
                                               skill.slow_duration, skill.slow_multiplier))
    if powers is not None:
        for request in powers.after_cast(command, skill, caster, targets, enemies):
            target = next(e for e in enemies if e.id == request.target_id)
            if target.hp > 0:
                events.append(apply_damage(request, caster, target, rng))
        powers.on_kills(skill, targets, book)
    return tuple(events)


def heal(target: Entity, amount: float) -> float:
    """Healing uses the same clamped vitals ownership as damage."""
    if target.hp <= 0:
        return 0
    before = target.hp
    target.hp += max(0, amount)
    return target.hp - before
