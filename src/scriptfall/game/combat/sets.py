"""Bounded set hooks reuse ranked skills, statuses and class resource ownership."""
from dataclasses import replace
from scriptfall.game.items.sets import active_bonuses, set_resource_cost


class SetEffects:
    def __init__(self, equipment, class_id):
        self.equipment, self.class_id = equipment, class_id

    @property
    def active(self):
        # Nine equipment slots: deriving on demand avoids stale thresholds.
        return active_bonuses(self.equipment.items(), self.class_id)

    def prepare(self, skill, mechanics):
        bonuses = self.active
        skill = replace(skill, resource_cost=set_resource_cost(skill, skill.resource_cost, bonuses, mechanics.combo_points))
        for bonus in bonuses:
            hook, value = bonus.hook, bonus.value
            if hook == 'cleave_gain' and skill.id == 'cleave':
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
            if refund:
                before = caster.stats.resource
                mechanics.restore_resource(caster, refund)
                mechanics.fact('set_bonus_triggered', bonus_id=bonus.id,
                               resource_restored=caster.stats.resource - before)
