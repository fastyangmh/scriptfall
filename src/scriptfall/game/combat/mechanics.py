"""Explicit class-mechanic hooks shared by manual and Python combat.

All clocks advance on simulation dt. No UI, strategy, or persistence owns combat
state. Passives contribute only while equipped; traps snapshot ranked cast facts.
"""
from dataclasses import dataclass, field, replace
from math import dist
from scriptfall.game.geometry import unit_direction
from scriptfall.game.classes import CLASSES
from scriptfall.game.combat.assassin import TargetMark
from scriptfall.game.combat.damage import DamageRequest
from scriptfall.game.combat.effects import StatusEffect
from scriptfall.game.combat.targeting import CastRejected
from scriptfall.game.skills import DamageType, F19_SKILLS, SKILLS, skill_resource_cost, skill_resource_efficiency
from scriptfall.game.stats import StatModifier


@dataclass(frozen=True)
class TrapView:
    position: tuple[float, float]
    radius: float
    remaining: float
    armed: bool


@dataclass
class Trap:
    position: tuple[float, float]
    skill: object
    damage: float
    poison_damage: float
    remaining: float
    arm_remaining: float = .5

    def view(self):
        return TrapView(self.position, self.skill.area_of_effect, self.remaining, self.arm_remaining <= 1e-9)


@dataclass
class CombatMechanics:
    class_id: str
    combo_points: int = 0
    flow: int = 0
    flow_remaining: float = 0
    last_technique: str = ''
    traps: list[Trap] = field(default_factory=list)
    last_fury_action: tuple | None = None
    mark: TargetMark | None = None
    talent_refund_remaining: float | None = None
    talent_previous: str = ''
    talent_sequence_remaining: float = 0
    talent_counter_remaining: float = 0
    talent_command_remaining: float = 0
    talent_command_cooldown: float = 0
    emit: object = None
    measure: object = None

    @property
    def definition(self):
        return CLASSES.get(self.class_id)

    @property
    def max_combo_points(self):
        return self.definition.mechanic_cap if self.definition and self.definition.mechanic == 'combo_points' else 0

    @property
    def max_flow(self):
        return self.definition.mechanic_cap if self.definition and self.definition.mechanic == 'flow' else 0

    def clear_talent_tokens(self):
        self.talent_previous = ''
        self.talent_sequence_remaining = self.talent_counter_remaining = 0
        self.talent_command_remaining = self.talent_command_cooldown = 0

    def reset(self):
        self.clear_talent_tokens()
        self.combo_points = self.flow = 0
        self.flow_remaining = 0
        self.last_technique = ''
        self.traps.clear()
        self.cancel_mark('owner reset')
        self.last_fury_action = None

    def fact(self, event, metric=None, count=1, **data):
        if self.emit:
            self.emit(event, 0, **data)
        if metric and self.measure:
            self.measure(metric, count)

    @staticmethod
    def value(book, hook):
        return sum(book.definition(s).passive_value for s in book.equipped_ids
                   if SKILLS[s].passive_hook == hook and book.level >= SKILLS[s].unlock_level)

    def prepare(self, skill, book, caster=None):
        factor = 1
        if skill.combo_spender:
            if not self.combo_points:
                raise CastRejected('finisher requires Combo Points')
            factor *= 1 + .75 * self.combo_points
        if skill.flow_spender:
            if not self.flow:
                raise CastRejected('skill requires Flow')
            factor *= 1 + .35 * self.flow
        tags = skill.tags
        if 'flow' in tags:
            factor *= 1 + self.flow * self.value(book, 'flow_damage')
        if 'multihit' in tags:
            factor *= 1 + .08 * self.flow
        venom = self.value(book, 'poison_mastery')
        traps = self.value(book, 'trap_mastery') if 'trap' in tags else 0
        counter = self.value(book, 'counter_mastery') if skill.counter_window else 0
        passives = tuple(book.definition(s) for s in book.equipped_ids
                         if SKILLS[s].passive_hook in ('tag_efficiency', 'spirit_efficiency')
                         and book.level >= SKILLS[s].unlock_level)
        conditional = self.conditional_efficiency(skill, book, caster) if caster is not None and any(pair[1] in book.equipped_ids for pair in F19_SKILLS.values()) else 0
        cost = skill_resource_cost(skill, passives)
        if conditional:
            # A single 50% ceiling includes ordinary tag discounts.
            ordinary = skill_resource_efficiency(skill, passives)
            cost *= (1 - min(.5, ordinary + conditional)) / (1 - min(.5, ordinary))
        changes = dict(damage=skill.damage * factor * (1 + traps),
            resource_cost=cost,
            damage_multiplier=skill.damage_multiplier * factor * (1 + traps),
            poison_duration=skill.poison_duration + (venom * 5 if skill.poison_duration else 0),
            poison_multiplier=skill.poison_multiplier * (1 + venom),
            area_of_effect=skill.area_of_effect + traps * 30,
            trap_lifetime=skill.trap_lifetime + traps * 5,
            counter_window=skill.counter_window + (counter * 1.25 if skill.counter_window else 0))
        # Public observations serialize integers and floats distinctly.
        for name, value in changes.items():
            old = getattr(skill, name)
            if old != value or type(old) is not type(value):
                return replace(skill, **changes)
        return skill

    def conditional_efficiency(self, skill, book, caster):
        def active(id):
            return any(e.id == id and e.source == caster.id and e.remaining > 1e-9 for e in caster.effects)
        contracts = (
            ('tempered_rhythm', ('heavy_strike', 'pressing_advance'), active('bulwark') or active('war_cry')),
            ('ranging_discipline', ('aimed_shot', 'spacing_shot'), active('reposition')),
            ('counter_cadence', ('flurry', 'turning_sweep'), active('counter_ready')),
            ('paired_binding', ('spirit_ward', 'directed_ward'), {'summon_guard', 'summon_spirit'} <= set(book.equipped_ids)),
            ('sanctuary_momentum', ('judgment', 'resolve_wave'), 'sanctuary' in book.equipped_ids and any(
                e.id == 'sanctuary' and e.source == caster.id and e.remaining > 1e-9 and e.position is not None
                and dist(e.position, (caster.x, caster.y)) <= e.radius for e in caster.effects)),
            ('mobile_preparation', ('patient_mark', 'prepared_dart'), active('passive:mobile_preparation')),
        )
        return sum(self.value(book, hook) for hook, ids, ready in contracts if ready and skill.id in ids)

    def target_factor(self, target, enemies, book, skill=None, caster=None):
        factor = 1
        if skill and caster and (skill.spacing_threshold or skill.close_range):
            distance = caster.distance(target)
            if ((skill.spacing_threshold and distance >= skill.spacing_threshold) or
                    (skill.close_range and distance <= skill.close_range)):
                factor *= 1 + skill.status_bonus
        if any(e.id in ('poison', 'burn', 'frost_slow') and e.remaining > 1e-9 for e in target.effects):
            status = self.value(book, 'status_damage')
            factor *= 1 + status
            if status:
                self.fact('passive_triggered', 'passive_triggers', hook='status_damage', target_id=target.id)
        if skill and skill.required_status:
            active = (any(e.stat_modifiers and not e.id.startswith(('power:', 'mobility_', 'passive:')) for e in caster.effects)
                if skill.required_status == 'buff' and caster else
                any(e.id == skill.required_status and e.remaining > 1e-9 for e in target.effects))
            if active:
                factor *= 1 + skill.status_bonus
        bonus = self.value(book, 'isolated')
        if bonus and not any(e.id != target.id and e.hp > 0 and e.distance(target) <= 45 for e in enemies):
            factor *= 1 + bonus
            self.fact('passive_triggered', 'passive_triggers', hook='isolated', target_id=target.id)
        if book.talent_allocations and skill is not None:
            from scriptfall.game.talents import target_factor
            factor *= target_factor(skill, book, caster, target)
        return factor

    def burn(self, target, caster, skill, damage):
        if not skill.burn_duration or target.hp <= 0:
            return
        old = next((e for e in target.effects if e.id == 'burn'), None)
        phase = old.tick_remaining if old else 1
        target.effects[:] = [e for e in target.effects if e.id != 'burn']
        target.effects.append(StatusEffect('burn', skill.burn_duration, caster.id,
            skill.burn_duration, 1, tick_interval=1, tick_remaining=phase, tick_damage=damage))
        self.fact('burn_applied', 'burn_applications', target_id=target.id,
                  duration=skill.burn_duration, tick_damage=damage)

    def bounded_refund(self, amount):
        if self.talent_refund_remaining is None:
            return amount
        accepted = min(max(0,amount),self.talent_refund_remaining)
        self.talent_refund_remaining -= accepted
        return accepted

    def restore_resource(self, caster, amount):
        before = caster.stats.resource
        caster.stats.resource = min(caster.stats.derived.max_resource, before + amount)
        if self.measure:
            self.measure('resource_generated', caster.stats.resource - before)

    def poison(self, target, caster, skill, damage):
        if not skill.poison_duration or target.hp <= 0:
            return
        old = next((e for e in target.effects if e.id == 'poison'), None)
        # Single stack, replace potency/duration; preserve tick phase on refresh.
        phase = old.tick_remaining if old else 1
        target.effects[:] = [e for e in target.effects if e.id != 'poison']
        target.effects.append(StatusEffect('poison', skill.poison_duration, caster.id,
            skill.poison_duration, 1, tick_interval=1, tick_remaining=phase, tick_damage=damage))
        self.fact('poison_applied', 'poison_applications', target_id=target.id,
                  duration=skill.poison_duration, tick_damage=damage)

    def after_cast(self, command, skill, caster, targets, events, book, poisoned, *, action_id=None):
        if skill.guard_duration:
            caster.effects[:] = [e for e in caster.effects if e.id != 'shield_guard']
            caster.effects.append(StatusEffect('shield_guard', skill.guard_duration, caster.id,
                skill.guard_duration, .5, direction=unit_direction(*command.direction), cone_cosine=skill.cone_cosine))
        if skill.zone_duration:
            caster.effects[:] = [e for e in caster.effects if e.id != 'sanctuary']
            caster.effects.append(StatusEffect('sanctuary', skill.zone_duration, caster.id,
                skill.zone_duration, 1, position=(caster.x, caster.y), radius=skill.area_of_effect))
        if skill.trap_lifetime:
            self.traps.append(Trap(command.position, skill,
                skill.damage + caster.damage * skill.damage_multiplier,
                caster.damage * skill.poison_multiplier, skill.trap_lifetime))
            self.traps[:] = self.traps[-2:]
            self.fact('trap_placed', position=command.position, radius=skill.area_of_effect, remaining=skill.trap_lifetime)
            return
        successful = bool(events)
        if self.class_id == 'barbarian':
            from scriptfall.game.combat.barbarian import FURY_GENERATORS, FURY_PER_ACTION_CAP
            identity = (caster.id, action_id)
            positive = any(e.source_id == caster.id and e.amount > 0 and
                           any(t.id == e.target_id for t in targets) for e in events)
            successful = (positive and skill.id in FURY_GENERATORS and action_id is not None
                          and (self.last_fury_action is None or action_id > self.last_fury_action[1]))
            if successful:
                self.last_fury_action = identity
        if successful and skill.combo_gain and self.max_combo_points:
            gained = min(self.max_combo_points - self.combo_points, skill.combo_gain)
            self.combo_points += gained
            if gained:
                self.fact('combo_point_gained', 'combo_generated', gained, points=self.combo_points, gained=gained)
        if skill.combo_spender and successful:
            spent = self.combo_points
            self.combo_points = 0
            self.fact('combo_finisher', 'combo_spent', spent, spent=spent)
        if skill.flow_spender and successful:
            spent = self.flow
            self.flow = 0
            self.flow_remaining = 0
            self.last_technique = ''
            self.fact('flow_changed', 'flow_consumed', spent, flow=0, reason='spent', amount=spent)
        elif successful and 'flow' in skill.tags and self.max_flow:
            gained = int(skill.id != self.last_technique and self.flow < self.max_flow)
            self.flow += gained
            self.last_technique = skill.id
            self.flow_remaining = 2.5 + self.value(book, 'flow_retention')
            if gained:
                self.fact('flow_changed', 'flow_gained', gained, flow=self.flow, reason='sequence')
                self.restore_resource(caster, 2)
        if successful:
            gain = skill.resource_gain
            if gain:
                gain += self.value(book, 'spirit_efficiency')
                gain += self.value(book, 'generator_gain')
                if self.value(book, 'generator_gain'):
                    self.fact('passive_triggered', 'passive_triggers', hook='generator_gain', skill_id=skill.id)
            if self.class_id == 'barbarian':
                gain = min(FURY_PER_ACTION_CAP, gain)
            refund = min(skill.resource_cost * .5, self.value(book, 'poison_refund')) if poisoned else 0
            if 'multihit' in skill.tags:
                refund += len(events) * self.value(book, 'multihit_refund')
                if self.measure:
                    self.measure('multihit_count', len(events))
            # High-rank refund investment must not turn paid multihits into generators.
            if any(book.ranks.get(s, 0) > 5 for s in book.equipped_ids if s and
                   book.definition(s).passive_hook == 'multihit_refund'):
                refund = min(refund, skill.resource_cost * .75)
            refund = self.bounded_refund(refund)
            before_resource = caster.stats.resource
            self.restore_resource(caster, gain + refund)
            if self.class_id == 'barbarian' and gain:
                self.fact('fury_generated', skill_id=skill.id, action_id=action_id,
                          budget=gain, stored=caster.stats.resource-before_resource)
            if refund:
                self.fact('passive_triggered', 'passive_triggers', resource_restored=refund)
        if skill.resource_restore:
            self.restore_resource(caster, skill.resource_restore)
        if skill.buff_duration:
            refund = self.bounded_refund(min(skill.resource_cost * .5, self.value(book, 'buff_refund')))
            if refund:
                self.restore_resource(caster, refund)
                self.fact('passive_triggered', 'passive_triggers', resource_restored=refund)
        if skill.counter_window:
            caster.effects[:] = [e for e in caster.effects if e.id != 'counter_ready']
            caster.effects.append(StatusEffect('counter_ready', skill.counter_window, caster.id, skill.counter_window, 1))
        if 'mobility' in skill.tags:
            modifiers = ()
            armor, speed = self.value(book, 'mobility_armor'), self.value(book, 'mobility_speed')
            if armor:
                modifiers += (StatModifier('armor', flat=armor),)
            if speed:
                modifiers += (StatModifier('movement_speed', percent=speed),)
            if modifiers:
                caster.effects[:] = [e for e in caster.effects if e.id != 'mobility_passive']
                caster.effects.append(StatusEffect('mobility_passive', 2, caster.id, 2, 1, modifiers))
                self.fact('passive_triggered', 'passive_triggers', modifiers=modifiers)

    def expansion_outcome(self, skill, caster, targets, events, book, burning_before, poison_before):
        """F19 primary outcomes only, before Legendary/Set secondary resolution.

        One committed action calls this boundary once. Effects retain no history
        or actor references; multi-hit victims collapse to IDs without RNG draws.
        """
        positive = {e.target_id for e in events if e.source_id == caster.id and e.amount > 0 and not e.legendary_power_id}
        def report(hook, **facts):
            self.fact('passive_triggered', 'passive_triggers', hook=hook, skill_id=skill.id,
                      action_id=book.action_sequence, **facts)
        value = self.value(book, 'spell_conservation')
        if value and skill.id in ('ice_lance', 'thermal_exchange') and positive & burning_before:
            refund = self.bounded_refund(min(value, skill.resource_cost * .5))
            self.restore_resource(caster, refund)
            report('spell_conservation', resource_restored=refund)
        value = self.value(book, 'poison_extension')
        if value and skill.id in ('finisher', 'venom_burst', 'venom_throw'):
            for target in targets:
                if target.hp <= 0 or target.id not in positive or target.id not in poison_before:
                    continue
                poison = next((e for e in target.effects if e.id == 'poison' and e.source == caster.id and e.remaining > 1e-9), None)
                if poison is not None:
                    extension = min(value, max(0, 6 - poison.remaining))
                    poison.remaining += extension
                    poison.duration = max(poison.duration, poison.remaining)
                    if extension:
                        report('poison_extension', target_id=target.id, extension=extension)
        def token(id):
            caster.effects[:] = [e for e in caster.effects if e.id != id]
            caster.effects.append(StatusEffect(id, 2, caster.id, 2, 1))
        if self.value(book, 'mobile_preparation') and skill.id == 'measured_step':
            token('passive:mobile_preparation')
            report('mobile_preparation', duration=2)
        value = self.value(book, 'calm_cycle')
        calm = not any(e.id == 'berserk' and e.remaining > 1e-9 for e in caster.effects)
        if value and calm and skill.id == 'fury_strike' and positive:
            token('passive:calm_cycle')
            report('calm_cycle', duration=2)
        elif value and calm and skill.id in ('heavy_swing', 'ground_slam', 'fury_surge') and skill.resource_cost > 0 and (positive or skill.id == 'fury_surge'):
            if any(e.id == 'passive:calm_cycle' and e.source == caster.id and e.remaining > 1e-9 for e in caster.effects):
                caster.effects[:] = [e for e in caster.effects if e.id != 'passive:calm_cycle']
                refund = self.bounded_refund(min(value, skill.resource_cost * .5))
                self.restore_resource(caster, refund)
                report('calm_cycle', resource_restored=refund)

    def cancel_mark(self, reason):
        if self.mark is not None:
            self.mark = None
            self.fact('mark_expired', 'marks_expired', reason=reason)

    def reconcile_mark(self, game):
        mark = self.mark
        if mark is None:
            return
        if (game.player.hp <= 0 or mark.owner_id != game.player.id or
                (mark.run is not None and mark.run != game.world.run) or
                'patient_mark' not in game.skills.equipped_ids or
                not any(e.id == mark.target_id and e.hp > 0 for e in game.enemies)):
            self.cancel_mark('owner, source, run or target invalid')

    def advance(self, dt, game):
        if game.skills.talent_allocations:
            self.talent_sequence_remaining = max(0, self.talent_sequence_remaining-dt)
            self.talent_counter_remaining = max(0, self.talent_counter_remaining-dt)
            self.talent_command_remaining = max(0, self.talent_command_remaining-dt)
            self.talent_command_cooldown = max(0, self.talent_command_cooldown-dt)
        self.reconcile_mark(game)
        if self.mark is not None:
            mark = self.mark
            if mark.run is None:
                mark.run = game.world.run
            preparing = mark.preparation_remaining > 1e-9
            elapsed = min(dt, mark.preparation_remaining)
            mark.preparation_remaining = max(0, mark.preparation_remaining - dt)
            mark.ready_remaining = max(0, mark.ready_remaining - (dt - elapsed))
            if preparing and mark.preparation_remaining <= 1e-9:
                self.fact('mark_ready', 'marks_matured')
            if mark.ready_remaining <= 1e-9:
                self.cancel_mark('window expired')
        if self.flow:
            self.flow_remaining = max(0, self.flow_remaining - dt)
            if self.flow_remaining <= 1e-9:
                expired = self.flow
                self.flow = 0
                self.last_technique = ''
                self.fact('flow_changed', 'flow_expired', expired, flow=0, reason='expired')
        for trap in tuple(self.traps):
            active_dt = min(dt, trap.remaining)
            trap.remaining -= dt
            trap.arm_remaining -= active_dt
            if trap.remaining < -1e-9:
                self.traps.remove(trap)
                continue
            victims = tuple(e for e in game._visible_enemies() if dist(trap.position, (e.x, e.y)) <= trap.skill.area_of_effect
                and (game.world.terrain is None or game.world.terrain.line_clear(game.world.terrain.cell(*trap.position),
                     game.world.terrain.cell(e.x, e.y), game.world.closed_doors)))
            if trap.arm_remaining <= 1e-9 and victims and game.player.hp > 0:
                self.traps.remove(trap)
                self.fact('trap_triggered', 'trap_triggers', position=trap.position, radius=trap.skill.area_of_effect,
                          targets=tuple(e.id for e in victims))
                from scriptfall.game.combat.actions import apply_damage
                for target in victims:
                    event = apply_damage(DamageRequest(0, target.id, DamageType.POISON, trap.damage, 0), game.player, target, game.rng)
                    self.poison(target, game.player, trap.skill, trap.poison_damage)
                    game._record_damage(event)
            elif trap.remaining <= 1e-9:
                self.traps.remove(trap)
