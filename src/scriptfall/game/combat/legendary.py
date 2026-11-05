"""Small deterministic cast/kill/proximity hooks, cached by equipment revision."""
from dataclasses import replace
from collections import Counter
from math import hypot
from typing import TYPE_CHECKING
from scriptfall.game.combat.damage import DamageRequest
from scriptfall.game.combat.effects import StatusEffect
from scriptfall.game.items.powers import LEGENDARY_POWERS, LegendaryPowerDefinition, PowerHook
from scriptfall.game.skills import SkillDefinition
from scriptfall.game.stats import StatModifier

if TYPE_CHECKING:
    from scriptfall.game.equipment import Equipment
    from scriptfall.game.models import Entity
    from scriptfall.game.commands import CastSkill
    from scriptfall.game.combat.actions import SkillBook


def dedicated_effect(effect):
    """Committed F11/F12/F19 build transients, shared with final previews."""
    if effect.id in ('fury_surge', 'directed_ward', 'passive:calm_cycle', 'passive:mobile_preparation'):
        return True
    if effect.id.startswith('set:'):
        return True
    power = LEGENDARY_POWERS.get(effect.id.removeprefix('power:').removesuffix(':cooldown'))
    return effect.id.startswith('power:') and power is not None and power.class_id in (
        'summoner', 'knight', 'barbarian', 'assassin')


def without_dedicated_modifiers(effects):
    """Cancel committed build transients from an existing flat modifier tuple."""
    return tuple(StatModifier(m.stat, -m.flat, -m.percent)
                 for effect in effects if dedicated_effect(effect) for m in effect.stat_modifiers)


class LegendaryEffects:
    def __init__(self, class_id: str) -> None:
        self.class_id, self.revision = class_id, -1
        self.active: tuple[LegendaryPowerDefinition, ...] = ()

    def sync(self, equipment: 'Equipment', caster: 'Entity', enemies: list['Entity'], *,
             refresh_proximity=True, can_observe=None) -> None:
        if self.revision != equipment.revision:
            ids = {item.legendary_power_id for _, item in equipment.items() if item.legendary_power_id}
            self.active = tuple(p for p in LEGENDARY_POWERS.values() if p.id in ids and p.class_id == self.class_id)
            self.revision = equipment.revision
            active_effects = {'power:' + p.id for p in self.active}
            caster.effects[:] = [e for e in caster.effects if not e.id.startswith('power:') or e.id.removesuffix(':cooldown') in active_effects]
        if not refresh_proximity:
            return
        for power in self.active:
            if power.hook == PowerHook.NEARBY_ARMOR:
                nearby = 0
                for enemy in enemies:
                    if not (enemy.hp > 0 and caster.distance(enemy) <= power.radius):
                        continue
                    if can_observe is not None and not can_observe((enemy.x, enemy.y)):
                        continue
                    nearby += 1
                    if nearby == 2:
                        self._buff(caster, power, (StatModifier('armor', flat=power.value),), .2)
                        break
                else:
                    caster.effects[:] = [e for e in caster.effects if e.id != 'power:' + power.id]

    @staticmethod
    def _buff(caster: 'Entity', power: LegendaryPowerDefinition,
              modifiers: tuple[StatModifier, ...] | None = None, duration: float | None = None) -> None:
        id = 'power:' + power.id
        duration = power.duration if duration is None else duration
        caster.effects[:] = [e for e in caster.effects if e.id != id]
        caster.effects.append(StatusEffect(id, duration, caster.id, duration, 1,
                                          power.modifiers if modifiers is None else modifiers))

    def prepare(self, skill: SkillDefinition, caster: 'Entity') -> SkillDefinition:
        for power in self.active:
            if power.required_tag and power.required_tag in skill.tags:
                if power.hook == PowerHook.TAG_DAMAGE:
                    skill = replace(skill, damage=skill.damage * (1 + power.value),
                        damage_multiplier=skill.damage_multiplier * (1 + power.value))
                elif power.hook == PowerHook.POISON_DURATION and skill.poison_duration:
                    skill = replace(skill, poison_duration=skill.poison_duration + power.value)
                elif power.hook == PowerHook.EXTRA_HIT:
                    skill = replace(skill, hits=skill.hits + int(power.value))
                elif power.hook == PowerHook.TRAP_RADIUS:
                    skill = replace(skill, area_of_effect=skill.area_of_effect + power.value,
                        trap_lifetime=skill.trap_lifetime + 2)
                elif power.hook == PowerHook.BURN_DURATION and skill.burn_duration:
                    skill = replace(skill, burn_duration=skill.burn_duration + power.value)
            if power.skill_id == skill.id:
                berserk = any(e.id == 'berserk' and e.remaining > 1e-9 for e in caster.effects)
                if (power.hook == PowerHook.BERSERK_COST and berserk or
                        power.hook == PowerHook.CALM_COST and not berserk):
                    skill = replace(skill, resource_cost=skill.resource_cost * (1 - power.value))
                if power.hook == PowerHook.CHAIN:
                    skill = replace(skill, chain_jumps=skill.chain_jumps + int(power.value))
                elif power.hook == PowerHook.FROST:
                    skill = replace(skill, slow_duration=3.5, slow_multiplier=.25)
            if (power.hook in (PowerHook.PRIME, PowerHook.GUARD_PRIME, PowerHook.MARK_PRIME) and (skill.damage or skill.damage_multiplier)
                    and any(e.id == 'power:' + power.id and (power.hook == PowerHook.PRIME or e.remaining > 1e-9) for e in caster.effects)):
                skill = replace(skill, damage=skill.damage * (1 + power.value),
                                damage_multiplier=skill.damage_multiplier * (1 + power.value))
        return skill

    def after_cast(self, command: 'CastSkill', skill: SkillDefinition, caster: 'Entity',
                   targets: tuple['Entity', ...], enemies: list['Entity']) -> tuple[DamageRequest, ...]:
        requests = []
        for power in self.active:
            if power.hook in (PowerHook.PRIME, PowerHook.GUARD_PRIME, PowerHook.MARK_PRIME) and (skill.damage or skill.damage_multiplier):
                caster.effects[:] = [e for e in caster.effects if e.id != 'power:' + power.id]
            if power.skill_id != skill.id:
                continue
            if power.hook in (PowerHook.BUFF, PowerHook.FROST, PowerHook.PRIME):
                self._buff(caster, power)
            elif power.hook == PowerHook.MULTI_BUFF and len(targets) >= 2:
                self._buff(caster, power)
            elif power.hook in (PowerHook.ECHO, PowerHook.SPLIT):
                extra = targets
                if power.radius:
                    aim = command.position
                    original = next((e for e in enemies if e.id == command.target_id), None)
                    if original is not None:
                        aim = original.x, original.y
                    if aim is None:
                        continue
                    extra = tuple(e for e in enemies if e.hp > 0 and hypot(e.x - aim[0], e.y - aim[1]) <= power.radius)
                    if power.hook == PowerHook.SPLIT:
                        extra = tuple(sorted((e for e in extra if e not in targets),
                            key=lambda e: (hypot(e.x - aim[0], e.y - aim[1]), e.id)))[:1]
                requests.extend(DamageRequest(caster.id, e.id, skill.damage_type,
                    skill.damage * power.value, skill.damage_multiplier * power.value, power.id) for e in extra if e.hp > 0)
        return tuple(requests)

    def on_kills(self, skill: SkillDefinition, targets: tuple['Entity', ...], book: 'SkillBook') -> None:
        for power in self.active:
            if power.skill_id == skill.id and power.hook == PowerHook.KILL_REFUND and any(e.hp <= 0 for e in targets):
                book.cooldowns[skill.id] *= 1 - power.value

    def prepared_activations(self, skill, caster, events, enemies, before_effects):
        """Report prepared hooks only when their modified behavior resolves."""
        hits = Counter(e.target_id for e in events)
        victims = tuple(t for t in enemies if t.id in hits and t.hp > 0)
        activated = []
        for power in self.active:
            hook = power.hook
            berserk = any(e.id == 'berserk' and e.remaining > 1e-9 for e in caster.effects)
            if power.skill_id == skill.id and (hook == PowerHook.BERSERK_COST and berserk or
                    hook == PowerHook.CALM_COST and not berserk):
                activated.append(power.id)
            if (hook in (PowerHook.PRIME, PowerHook.GUARD_PRIME, PowerHook.MARK_PRIME)
                    and events and 'power:' + power.id in before_effects
                    and (not any(e.id == 'power:' + power.id for e in caster.effects)
                         if hook == PowerHook.PRIME else before_effects['power:' + power.id] > 1e-9)):
                activated.append(power.id)
            if not power.required_tag or power.required_tag not in skill.tags:
                continue
            if (hook == PowerHook.TAG_DAMAGE and events or
                hook == PowerHook.EXTRA_HIT and any(count > skill.hits for count in hits.values()) or
                hook == PowerHook.TRAP_RADIUS and skill.trap_lifetime or
                hook == PowerHook.POISON_DURATION and skill.poison_duration and
                    (skill.trap_lifetime or any(any(e.id == 'poison' for e in t.effects) for t in victims)) or
                hook == PowerHook.BURN_DURATION and skill.burn_duration and
                    any(any(e.id == 'burn' for e in t.effects) for t in victims)):
                activated.append(power.id)
        return tuple(activated)

    def trigger(self, hook, caster):
        """Called only by committed authoritative class outcomes, never observations."""
        triggered = []
        for power in self.active:
            if power.hook == hook and caster.hp > 0:
                self._buff(caster, power)
                triggered.append(power.id)
        return tuple(triggered)

    def clear_transients(self, caster):
        before = len(caster.effects)
        caster.effects[:] = [e for e in caster.effects if not dedicated_effect(e)]
        return len(caster.effects) != before

    def minion_hit(self, game, minion, target, event):
        """One owned attack outcome; marker holds an ID, never a discarded minion."""
        if minion.attack_sequence <= minion.legendary_sequence:
            return
        minion.legendary_sequence = minion.attack_sequence
        if (event.amount <= 0 or event.source_id != minion.actor.id or event.target_id != target.id
                or event.legendary_power_id or not any(m is minion for m in game.minions.owned)
                or minion.owner is not game.player or minion.owner_id != game.character_id):
            return
        power = next((p for p in self.active if p.hook == PowerHook.MINION_PAIR), None)
        if power is None:
            return
        marker = 'concord_guard'
        if minion.type == 'guard':
            target.effects[:] = [e for e in target.effects if e.id != marker or e.source != minion.actor.id]
            target.effects.append(StatusEffect(marker, 2, minion.actor.id, 2, 1))
        elif minion.type == 'spirit' and any(e.id == marker and e.source in
                {m.actor.id for m in game.minions.owned if m.type == 'guard' and m.actor.hp > 0}
                                           and e.remaining > 1e-9 for e in target.effects):
            target.effects[:] = [e for e in target.effects if e.id != marker]
            gate = 'power:' + power.id + ':cooldown'
            if not any(e.id == gate and e.remaining > 1e-9 for e in game.player.effects):
                self._buff(game.player, power)
                game.player.effects.append(StatusEffect(gate, 4, game.player.id, 4, 1))
                game.emit('legendary_triggered', game.player.id, power_id=power.id)
                game.training.mechanic('legendary_activations', 1)

    def regroup(self, game):
        for power in self.active:
            if power.hook != PowerHook.ORDER_BUFF:
                continue
            gate = 'power:' + power.id + ':cooldown'
            if any(e.id == gate and e.remaining > 1e-9 for e in game.player.effects):
                continue
            for minion in game.minions.owned:
                self._buff(minion.actor, power)
            game.player.effects.append(StatusEffect(gate, 6, game.player.id, 6, 1))
            game.emit('legendary_triggered', game.player.id, power_id=power.id)
            game.training.mechanic('legendary_activations', 1)
