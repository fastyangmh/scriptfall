"""Select victims without changing state; reject invalid targeting intentions."""
from math import hypot, isfinite
from scriptfall.game.commands import CastSkill
from scriptfall.game.geometry import unit_direction
from scriptfall.game.models import Entity
from scriptfall.game.skills import SkillDefinition, Targeting


class CastRejected(ValueError):
    pass


def _radial_targets(skill, enemies, x, y):
    outer = skill.area_of_effect
    inner = outer * skill.inner_radius_ratio
    return tuple(enemy for enemy in enemies if inner <= hypot(enemy.x - x, enemy.y - y) <= outer)


def select_targets(skill: SkillDefinition, command: CastSkill, caster: Entity,
                   enemies: list[Entity]) -> tuple[Entity, ...]:
    selectors = sum((command.target_id is not None, command.position is not None,
                     command.direction is not None, command.target_self))
    if selectors > 1:
        raise CastRejected('ambiguous targeting')
    alive = [enemy for enemy in enemies if enemy.hp > 0]
    target = None
    if command.target_id is not None:
        target = next((e for e in alive if e.id == command.target_id), None)
        if target is None:
            raise CastRejected('invalid target: target must be alive and visible')
        mode = Targeting.DIRECTION if skill.targeting == Targeting.DIRECTION else Targeting.SINGLE
    elif command.position is not None:
        mode = Targeting.POSITION
    elif command.direction is not None:
        mode = Targeting.DIRECTION
    elif command.target_self:
        mode = Targeting.SELF
    else:
        mode = skill.targeting
        if mode in (Targeting.SINGLE, Targeting.DIRECTION, Targeting.POSITION):
            raise CastRejected('target required')
    if mode not in (skill.targeting, *skill.alternate_targeting):
        raise CastRejected('unsupported targeting mode')
    if mode == Targeting.SELF:
        return tuple(e for e in alive if caster.distance(e) <= skill.area_of_effect)
    if mode == Targeting.AROUND_PLAYER:
        return _radial_targets(skill, alive, caster.x, caster.y)
    if mode == Targeting.SINGLE:
        assert target is not None
        if caster.distance(target) > skill.range:
            raise CastRejected('target out of range')
        if not skill.area_of_effect:
            if skill.chain_jumps:
                chosen = [target]
                for _ in range(skill.chain_jumps):
                    nearby = [e for e in alive if e not in chosen and chosen[-1].distance(e) <= skill.chain_range]
                    if not nearby:
                        break
                    chosen.append(min(nearby, key=lambda e: (chosen[-1].distance(e), e.id)))
                return tuple(chosen)
            return (target,)
        return tuple(e for e in alive if target.distance(e) <= skill.area_of_effect)
    if mode == Targeting.POSITION:
        assert command.position is not None
        x, y = command.position
        if not all(isfinite(v) for v in (x, y)):
            raise CastRejected('invalid position')
        if hypot(x - caster.x, y - caster.y) > skill.range:
            raise CastRejected('position out of range')
        return _radial_targets(skill, alive, x, y)
    if target:
        if caster.distance(target) > skill.range:
            raise CastRejected('target out of range')
        dx, dy = target.x - caster.x, target.y - caster.y
    else:
        assert command.direction is not None
        dx, dy = command.direction
    direction = unit_direction(dx, dy)
    if direction is None:
        raise CastRejected('invalid direction')
    ux, uy = direction
    targets = []
    for enemy in alive:
        distance = caster.distance(enemy)
        projection = (enemy.x - caster.x) * ux + (enemy.y - caster.y) * uy
        if distance <= skill.range and projection >= distance * skill.cone_cosine:
            targets.append(enemy)
    return tuple(targets)


def fork_targets(skill, command, caster, enemies, primary):
    """An additional bolt can hit a different visible target once; it cannot fork again."""
    if not primary:
        return primary
    hit = {target.id for target in primary}
    aim = command.position
    if aim is None:
        target = next((enemy for enemy in primary if enemy.id == command.target_id), primary[0])
        aim = target.x, target.y
    candidates = (enemy for enemy in enemies if enemy.id not in hit and enemy.hp > 0
                  and caster.distance(enemy) <= skill.range)
    extra = sorted(candidates, key=lambda enemy: (hypot(enemy.x - aim[0], enemy.y - aim[1]), enemy.id))
    return primary + tuple(extra[:skill.extra_projectiles])
