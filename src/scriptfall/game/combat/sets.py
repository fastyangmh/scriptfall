"""Bounded set hooks reuse ranked skills, statuses and class resource ownership."""
from dataclasses import replace
from scriptfall.game.items.sets import active_bonuses, set_resource_cost, SECOND_SET_ROUTES


class SetEffects:
    def __init__(self, equipment, class_id):
        self.equipment, self.class_id = equipment, class_id

    @property
    def active(self):
        # Compare contents, not revision: failed transactions can restore a
        # previous revision. Keep only one entry across repeated skill previews.
        signature = (self.equipment.items(), self.class_id)
        if signature != getattr(self, '_active_signature', None):
            self._active_bonuses = active_bonuses(*signature)
            self._active_signature = signature
        return self._active_bonuses

    def prepare(self, skill, mechanics, caster=None):
        bonuses = self.active
        if not bonuses:
            return skill
        cost = set_resource_cost(skill, skill.resource_cost, bonuses, mechanics.combo_points)
        if cost != skill.resource_cost or type(cost) is not type(skill.resource_cost):
            skill = replace(skill, resource_cost=cost)
        for bonus in bonuses:
            hook, value = bonus.hook, bonus.value
            primed = caster is not None and any(e.id == 'set:' + bonus.id and e.remaining > 1e-9 for e in caster.effects)
            if hook == 'second_utility':
                primer, followup, field = SECOND_SET_ROUTES[bonus.id.split(':')[0]]
                utility_skill = followup if bonus.id.startswith('wardcaller:') else primer
                if skill.id == utility_skill:
                    skill = replace(skill, **{field: getattr(skill, field) + value})
            elif hook == 'second_sequence' and primed:
                _, followup, _ = SECOND_SET_ROUTES[bonus.id.split(':')[0]]
                if skill.id == followup:
                    skill = replace(skill, resource_cost=skill.resource_cost * (1 - value))
            elif hook == 'sanctuary_radius' and skill.id == 'sanctuary':
                skill = replace(skill, area_of_effect=skill.area_of_effect + value)
            elif hook == 'slam_radius' and skill.id == 'ground_slam':
                skill = replace(skill, area_of_effect=skill.area_of_effect + value)
            elif hook == 'precision_range' and skill.id == 'precision_strike':
                skill = replace(skill, range=skill.range + value)
            elif hook == 'guard_sanctuary' and skill.id == 'sanctuary' and primed:
                skill = replace(skill, zone_duration=min(4, skill.zone_duration + value))
            elif hook == 'calm_berserk' and skill.id == 'berserk' and primed:
                skill = replace(skill, buff_duration=skill.buff_duration + value)
            elif hook == 'cleave_gain' and skill.id == 'cleave':
                skill = replace(skill, resource_gain=skill.resource_gain + value)
            elif hook == 'whirlwind_radius' and skill.id == 'whirlwind':
                skill = replace(skill, area_of_effect=skill.area_of_effect + value)
            elif hook == 'volley_cone' and skill.id == 'multishot':
                skill = replace(skill, cone_cosine=max(-1, skill.cone_cosine - value))
            elif hook == 'burn_duration' and 'fire' in skill.tags and skill.burn_duration:
                skill = replace(skill, burn_duration=skill.burn_duration + value)
            elif hook == 'combo_gain' and skill.combo_gain:
                skill = replace(skill, combo_gain=skill.combo_gain + int(value))
            elif hook == 'poison_duration' and skill.poison_duration:
                skill = replace(skill, poison_duration=skill.poison_duration + value)
            elif hook == 'spirit_gain' and skill.resource_gain:
                skill = replace(skill, resource_gain=skill.resource_gain + value)
            elif hook == 'flow_hit' and 'multihit' in skill.tags and mechanics.flow == 3:
                skill = replace(skill, hits=skill.hits + int(value))
        return skill

    def after_cast(self, skill, caster, events, mechanics, burning_before):
        if not events:
            return
        victims = {event.target_id for event in events}
        for bonus in self.active:
            refund = 0
            if bonus.hook == 'whirlwind_refund' and skill.id == 'whirlwind':
                refund = bonus.value * min(2, len(victims))
            elif bonus.hook == 'multishot_refund' and skill.id == 'multishot':
                refund = bonus.value * min(3, len(victims))
            elif bonus.hook == 'burn_refund' and 'fire' in skill.tags and victims & burning_before:
                refund = bonus.value
            elif (bonus.hook == 'flow_retention' and 'flow' in skill.tags
                  and not skill.flow_spender and mechanics.flow):
                mechanics.flow_remaining += bonus.value
                mechanics.fact('set_bonus_triggered', bonus_id=bonus.id, flow_remaining=mechanics.flow_remaining)
            refund = mechanics.bounded_refund(refund)
            if refund:
                before = caster.stats.resource
                mechanics.restore_resource(caster, refund)
                mechanics.fact('set_bonus_triggered', bonus_id=bonus.id,
                               resource_restored=caster.stats.resource - before)

    @staticmethod
    def _effect(actor, id, duration, modifiers=()):
        from scriptfall.game.combat.effects import StatusEffect
        actor.effects[:] = [e for e in actor.effects if e.id != id]
        actor.effects.append(StatusEffect(id, duration, actor.id, duration, 1, modifiers))

    def sync(self, game):
        for minion in game.minions.owned:
            game.minions.refresh(game, minion)
        ids = {'set:' + b.id for b in self.active}
        for actor in (game.player, *(m.actor for m in game.minions.owned)):
            actor.effects[:] = [e for e in actor.effects if not e.id.startswith('set:')
                                or e.id.removesuffix(':cooldown') in ids]

    def clear(self, game):
        for actor in (game.player, *(m.actor for m in game.minions.owned)):
            actor.effects[:] = [e for e in actor.effects if not e.id.startswith('set:')]

    def guarded(self, game):
        for bonus in self.active:
            if bonus.hook == 'guard_sanctuary' and game.player.hp > 0:
                self._effect(game.player, 'set:' + bonus.id, 2)
                game.skills.mechanics.fact('set_bonus_triggered', bonus_id=bonus.id)

    def focus(self, game):
        if not {'guard', 'spirit'} <= {m.type for m in game.minions.owned if m.actor.hp > 0}:
            return
        for bonus in self.active:
            if bonus.hook != 'focus_coordination':
                continue
            id = 'set:' + bonus.id
            if any(e.id == id + ':cooldown' and e.remaining > 1e-9 for e in game.player.effects):
                continue
            from scriptfall.game.stats import StatModifier
            for minion in game.minions.owned:
                self._effect(minion.actor, id, 2, (StatModifier('attack_speed', percent=bonus.value),))
            self._effect(game.player, id + ':cooldown', 6)
            game.skills.mechanics.fact('set_bonus_triggered', bonus_id=bonus.id)

    def committed(self, skill, caster, events, book, mark_consumed):
        for bonus in self.active:
            id = 'set:' + bonus.id
            if bonus.hook == 'second_sequence':
                primer, followup, _ = SECOND_SET_ROUTES[bonus.id.split(':')[0]]
                primed = any(e.id == id and e.remaining > 1e-9 for e in caster.effects)
                if skill.id == followup and primed:
                    caster.effects[:] = [e for e in caster.effects if e.id != id]
                    book.mechanics.fact('set_bonus_triggered', bonus_id=bonus.id, phase='consumed', action_id=book.action_sequence)
                positive = any(e.amount > 0 for e in events)
                support = skill.id in ('bulwark', 'counter', 'summon_guard')
                if (skill.id == primer and (positive or support)
                        and not any(e.id == id + ':cooldown' and e.remaining > 1e-9 for e in caster.effects)):
                    self._effect(caster, id, 3)
                    self._effect(caster, id + ':cooldown', 8)
                    book.mechanics.fact('set_bonus_triggered', bonus_id=bonus.id, phase='primed', action_id=book.action_sequence)
            if (bonus.hook == 'guard_sanctuary' and skill.id == 'sanctuary'
                    or bonus.hook == 'calm_berserk' and skill.id == 'berserk'):
                caster.effects[:] = [e for e in caster.effects if e.id != id]
            if (bonus.hook == 'calm_berserk' and skill.id in ('heavy_swing', 'ground_slam')
                    and skill.resource_cost > 0 and any(e.amount > 0 for e in events)
                    and not any(e.id == 'berserk' and e.remaining > 1e-9 for e in caster.effects)
                    and not any(e.id == id + ':cooldown' and e.remaining > 1e-9 for e in caster.effects)):
                self._effect(caster, id, 3)
                self._effect(caster, id + ':cooldown', 8)
                book.mechanics.fact('set_bonus_triggered', bonus_id=bonus.id)
            if bonus.hook == 'mark_step' and mark_consumed and 'measured_step' in book.equipped_ids:
                before = book.cooldowns.get('measured_step', 0)
                book.cooldowns['measured_step'] = max(0, before - bonus.value)
                book.mechanics.fact('set_bonus_triggered', bonus_id=bonus.id,
                                    cooldown_reduced=before-book.cooldowns['measured_step'])
