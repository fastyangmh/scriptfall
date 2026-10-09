"""Finite class recipes and pure event-bound modifiers; no world/history scans."""
from dataclasses import dataclass, replace
from math import dist
from types import MappingProxyType
from scriptfall.game.immutable import value_hash, value_state
from scriptfall.game.progression import Progression
from scriptfall.game.stats import StatModifier, Stats

GRANT_LEVELS = (20, 24, 28, 32, 36, 40)


@dataclass(frozen=True)
class TalentNode:
    __hash__ = value_hash
    __getstate__ = value_state
    id: str
    class_id: str
    path_id: str
    path_name: str
    name: str
    tier: int
    cost: int
    prerequisite: str | None
    skills: tuple[str, ...]
    condition: str
    field: str
    magnitude: float
    cap: float | None
    description: str


# Conditions observe existing class state or one finite committed-action token.
# Cost effects share a 50% ceiling with existing passive discounts (before Sets).
_ROWS = {
 'warrior': (
  ('vanguard', 'Vanguard', (
   ('measured_spending', 'Measured Spending', ('heavy_strike','pressing_advance'), 'always','discount', .1, .5, 'Heavy Strike and Pressing Advance cost 10% less Rage.'),
   ('cleaving_rhythm', 'Cleaving Rhythm', ('cleave',), 'always','resource_gain',2, None,'Successful Cleave generates 2 additional Rage once per action.'),
   ('advance_commitment','Advance Commitment',('heavy_strike','whirlwind'),'after:pressing_advance','discount',.3,.5,'Within 3s after Pressing Advance, the next Heavy Strike or Whirlwind costs 30% less Rage; any intervening cast ends the sequence.'))),
  ('juggernaut', 'Juggernaut', (
   ('stout_frame','Stout Frame',(), 'always','max_health',20,None,'Gain 20 maximum HP; allocation never heals.'),
   ('lasting_bulwark','Lasting Bulwark',('bulwark',),'always','buff_duration',.5,6,'Bulwark lasts 0.5s longer, capped at 6s.'),
   ('tempered_drive','Tempered Drive',('heavy_strike','pressing_advance'),'effect:bulwark|war_cry','discount',.3,.5,'While Bulwark or War Cry is active, Heavy Strike and Pressing Advance cost 30% less Rage.')))),
 'ranger': (
  ('marksman','Marksman',(
   ('patient_aim','Patient Aim',('aimed_shot','spacing_shot'),'always','discount',.1,.5,'Aimed Shot and Spacing Shot cost 10% less Energy.'),
   ('binding_patience','Binding Patience',('binding_arrow',),'always','slow_duration',.5,4,'Binding Arrow slow lasts 0.5s longer, capped at 4s.'),
   ('bound_sight','Bound Sight',('aimed_shot','spacing_shot'),'target:frost_slow','target_damage',.2,None,'Aimed Shot and Spacing Shot deal 20% more direct damage to already slowed targets; no extra attack.'))),
  ('pathfinder','Pathfinder',(
   ('light_step','Light Step',('dash','reposition'),'always','discount',.15,.5,'Dash and Reposition cost 15% less Energy.'),
   ('firing_window','Firing Window',('reposition',),'always','buff_duration',.5,4,'Reposition firing window lasts 0.5s longer, capped at 4s.'),
   ('distant_efficiency','Distant Efficiency',('aimed_shot','spacing_shot'),'effect:reposition','discount',.3,.5,'During Reposition, Aimed Shot and Spacing Shot cost 30% less Energy.')))),
 'mage': (
  ('arcanist','Arcanist',(
   ('mana_reserve','Mana Reserve',(), 'always','max_resource',10,None,'Gain 10 maximum Mana; allocation never refills it.'),
   ('pulse_economy','Pulse Economy',('arcane_pulse',),'always','resource_gain',2,None,'Successful Arcane Pulse generates 2 additional Mana once per action; empty pulses generate none.'),
   ('arcane_sequence','Arcane Sequence',('fireball','flame_wave','ice_lance','thermal_exchange'),'after:arcane_pulse','discount',.35,.5,'Within 3s after Arcane Pulse, the next Fireball, Flame Wave, Ice Lance or Thermal Exchange costs 35% less Mana; any intervening cast ends the sequence.'))),
  ('elementalist','Elementalist',(
   ('lingering_flame','Lingering Flame',('flame_wave',),'always','burn_duration',.5,8,'Flame Wave burn lasts 0.5s longer, capped at 8s.'),
   ('thermal_control','Thermal Control',('thermal_exchange',),'always','slow_duration',.5,3,'Thermal Exchange slow lasts 0.5s longer, capped at 3s.'),
   ('thermal_precision','Thermal Precision',('ice_lance','thermal_exchange'),'target:burn','target_damage',.2,None,'Ice Lance and Thermal Exchange deal 20% more direct damage to already burning targets; burn ticks do not trigger it.')))),
 'rogue': (
  ('venom','Venom',(
   ('lasting_venom','Lasting Venom',('poison_blade','poison_trap'),'always','poison_duration',.5,8,'Poison Blade and Poison Trap poison last 0.5s longer, capped at 8s.'),
   ('venom_economy','Venom Economy',('venom_burst','venom_throw'),'always','discount',.1,.5,'Venom Burst and Venom Throw cost 10% less Energy.'),
   ('toxic_finish','Toxic Finish',('finisher','venom_throw'),'target:poison','target_damage',.2,None,'Finisher and Venom Throw deal 20% more direct damage to already poisoned targets; no additional poison stack.'))),
  ('duelist','Duelist',(
   ('quick_economy','Quick Economy',('quick_strike','crippling_cut'),'always','discount',.15,.5,'Quick Strike and Crippling Cut cost 15% less Energy.'),
   ('close_finish','Close Finish',('finisher',),'always','cooldown',-.3,.5,'Finisher base cooldown is 0.3s shorter, minimum 0.5s.'),
   ('complete_cycle','Complete Cycle',('finisher','venom_throw'),'combo_full','discount',.3,.5,'At three Combo Points, Finisher and Venom Throw cost 30% less Energy; the ordinary finisher still spends all Combo Points.')))),
 'martial_artist': (
  ('flow','Flow',(
   ('flowing_flurry','Flowing Flurry',('flurry',),'always','discount',.1,.5,'Flurry costs 10% less Spirit.'),
   ('sweeping_arc','Sweeping Arc',('turning_sweep',),'always','cone_cosine',-.1,0,'Turning Sweep cone cosine falls by 0.1, minimum zero; geometry remains frontal.'),
   ('complete_flow','Complete Flow',('flurry','turning_sweep','spirit_burst'),'flow_full','discount',.3,.5,'At three Flow, Flurry, Turning Sweep and Spirit Burst cost 30% less Spirit; ordinary Flow consumption remains.'))),
  ('retaliation','Retaliation',(
   ('counter_patience','Counter Patience',('counter',),'always','counter_window',.15,2,'Counter readiness lasts 0.15s longer, capped at 2s.'),
   ('ready_sweep','Ready Sweep',('flurry','turning_sweep'),'effect:counter_ready','discount',.1,.5,'While Counter is ready, Flurry and Turning Sweep cost 10% less Spirit.'),
   ('counter_followthrough','Counter Followthrough',('flurry','turning_sweep'),'counter_followup','discount',.35,.5,'A successful class Counter opens 3s for the next Flurry or Turning Sweep to cost 35% less Spirit; consumed once, never triggered by Evade.')))),
 'summoner': (
  ('commander','Commander',(
   ('ward_orders','Ward Orders',('directed_ward',),'always','discount',.1,.5,'Directed Ward costs 10% less Mana.'),
   ('coordinated_ward','Coordinated Ward',('directed_ward',),'paired','buff_duration',.5,4,'With both summon skills slotted, Directed Ward lasts 0.5s longer, capped at 4s.'),
   ('command_window','Command Window',('directed_ward','spirit_ward'),'command_window','discount',.35,.5,'Focus or Regroup opens a 3s window, at most once per 6s; next Directed Ward or Spirit Ward costs 35% less Mana. No minion cap change.'))),
  ('binder','Binder',(
   ('guard_binding','Guard Binding',('summon_guard',),'always','discount',.15,.5,'Summon Guard costs 15% less Mana.'),
   ('spirit_binding','Spirit Binding',('summon_spirit',),'always','discount',.15,.5,'Summon Spirit costs 15% less Mana.'),
   ('paired_protection','Paired Protection',('spirit_ward','directed_ward'),'paired','discount',.3,.5,'With both summon skills slotted, Spirit Ward and Directed Ward cost 30% less Mana; no new summon or ward stack.')))),
 'knight': (
  ('bastion','Bastion',(
   ('guard_patience','Guard Patience',('shield_guard',),'always','cooldown',-.5,5,'Guard base cooldown is 0.5s shorter, minimum 5s; existing duration and frontal geometry limits remain.'),
   ('sanctuary_economy','Sanctuary Economy',('sanctuary',),'always','discount',.15,.5,'Sanctuary costs 15% less Resolve.'),
   ('anchored_resolve','Anchored Resolve',('shield_guard',),'in_sanctuary','cooldown',-2,5,'Casting Guard inside your Sanctuary shortens its base cooldown by 2s, minimum 5s; frontal geometry, duration limits, 6-per-hit and 18-per-window Resolve caps remain.'))),
  ('arbiter','Arbiter',(
   ('judgment_economy','Judgment Economy',('judgment',),'always','discount',.1,.5,'Judgment costs 10% less Resolve.'),
   ('wave_control','Wave Control',('resolve_wave',),'always','slow_duration',.5,3,'Resolve Wave slow lasts 0.5s longer, capped at 3s.'),
   ('sanctuary_sentence','Sanctuary Sentence',('judgment','resolve_wave'),'in_sanctuary','discount',.3,.5,'Inside your active Sanctuary, Judgment and Resolve Wave cost 30% less Resolve; leaving immediately loses the benefit.')))),
 'barbarian': (
  ('berserker','Berserker',(
   ('commitment_economy','Commitment Economy',('berserk',),'always','discount',.1,.5,'Berserk costs 10% less Fury; drawback and recovery remain.'),
   ('committed_swing','Committed Swing',('heavy_swing','ground_slam'),'effect:berserk','discount',.1,.5,'During Berserk, Heavy Swing and Ground Slam cost 10% less Fury.'),
   ('surging_commitment','Surging Commitment',('fury_surge',),'effect:berserk','buff_duration',1,4,'Casting Fury Surge during Berserk extends its speed window by 1s, capped at 4s; does not extend Berserk or remove its drawback.'))),
  ('ravager','Ravager',(
   ('controlled_swing','Controlled Swing',('heavy_swing',),'calm','discount',.1,.5,'Outside Berserk, Heavy Swing costs 10% less Fury.'),
   ('controlled_slam','Controlled Slam',('ground_slam','fury_surge'),'calm','discount',.1,.5,'Outside Berserk, Ground Slam and Fury Surge cost 10% less Fury.'),
   ('calm_commitment','Calm Commitment',('heavy_swing','ground_slam','fury_surge'),'calm_after_strike','discount',.3,.5,'Outside Berserk, within 3s after Fury Strike the next Heavy Swing, Ground Slam or Fury Surge costs 30% less Fury; any intervening cast ends the sequence.')))),
 'assassin': (
  ('precision','Precision',(
   ('patient_economy','Patient Economy',('patient_mark',),'always','discount',.1,.5,'Patient Mark costs 10% less Energy; one Mark remains one opportunity.'),
   ('prepared_economy','Prepared Economy',('prepared_dart',),'always','discount',.15,.5,'Prepared Dart costs 15% less Energy; preparing-owned-Mark requirements remain.'),
   ('ready_precision','Ready Precision',('precision_strike',),'mark_ready','discount',.35,.5,'While your single Mark is ready, Precision Strike costs 35% less Energy; ordinary positive-hit Mark consumption remains.'))),
  ('wayfarer','Wayfarer',(
   ('measured_economy','Measured Economy',('measured_step',),'always','discount',.15,.5,'Measured Step costs 15% less Energy.'),
   ('measured_recovery','Measured Recovery',('measured_step',),'always','cooldown',-.5,1,'Measured Step base cooldown is 0.5s shorter, minimum 1s; no cooldown refresh.'),
   ('travel_preparation','Travel Preparation',('patient_mark','prepared_dart','precision_strike'),'after:measured_step','discount',.35,.5,'Within 3s after Measured Step, the next Patient Mark, Prepared Dart or Precision Strike costs 35% less Energy; any intervening cast ends the sequence.')))),
}


def _catalog():
    result = {}
    for cls, paths in _ROWS.items():
        for path, name, rows in paths:
            path_id = f'{cls}.{path}'
            previous = None
            for tier, row in enumerate(rows, 1):
                key, label, skills, condition, field, magnitude, cap, description = row
                id = f'{path_id}.{key}'
                result[id] = TalentNode(id, cls, path_id, name, label, tier,
                    2 if tier == 3 else 1, previous, skills, condition, field, magnitude, cap, description)
                previous = id
    return MappingProxyType(result)


NODES = _catalog()


def earned_points(level):
    Progression(level)
    return sum(level >= boundary for boundary in GRANT_LEVELS)


def validate_allocations(class_id, level, allocations):
    earned = earned_points(level)
    if type(allocations) is not tuple or len(allocations) > 6:
        raise ValueError('Invalid Talent allocation map')
    seen = set()
    for entry in allocations:
        if type(entry) is not tuple or len(entry) != 2:
            raise ValueError('Invalid Talent allocation entry')
        id, amount = entry
        if type(id) is not str or id not in NODES or NODES[id].class_id != class_id:
            raise ValueError('Unknown or other-class Talent node')
        if id in seen or type(amount) is not int or amount != 1:
            raise ValueError('Talent nodes allocate once')
        seen.add(id)
    for id in seen:
        if NODES[id].prerequisite and NODES[id].prerequisite not in seen:
            raise ValueError('Talent prerequisite is missing')
    spent = sum(NODES[id].cost for id in seen)
    if spent > earned:
        raise ValueError('Insufficient Talent Points')
    return earned - spent


def proposed_allocation(class_id, level, allocations, node_id):
    validate_allocations(class_id, level, allocations)
    if type(node_id) is not str or node_id not in NODES or NODES[node_id].class_id != class_id:
        raise ValueError('Unknown or other-class Talent node')
    if node_id in dict(allocations):
        raise ValueError('Talent already allocated')
    proposed = tuple(sorted(allocations + ((node_id, 1),)))
    validate_allocations(class_id, level, proposed)
    return proposed


def modifiers(allocations):
    return tuple(StatModifier(NODES[id].field, flat=NODES[id].magnitude)
                 for id, _ in allocations if NODES[id].field in ('max_health','max_resource'))


def condition_ready(condition, book, caster, target=None):
    m = book.mechanics
    def active(ids):
        return caster is not None and any(e.id in ids and e.source == caster.id and e.remaining > 1e-9 for e in caster.effects)
    if condition == 'always': return True
    if condition.startswith('effect:'): return active(condition[7:].split('|'))
    if condition.startswith('after:'): return m.talent_sequence_remaining > 1e-9 and m.talent_previous == condition[6:]
    if condition.startswith('target:'):
        return target is not None and any(e.id == condition[7:] and e.remaining > 1e-9 for e in target.effects)
    if condition == 'combo_full': return m.combo_points == 3
    if condition == 'flow_full': return m.flow == 3
    if condition == 'paired': return {'summon_guard','summon_spirit'} <= set(book.slots)
    if condition == 'counter_followup': return m.talent_counter_remaining > 1e-9
    if condition == 'command_window': return m.talent_command_remaining > 1e-9
    if condition == 'calm': return not active(('berserk',))
    if condition == 'calm_after_strike': return not active(('berserk',)) and condition_ready('after:fury_strike', book, caster)
    if condition == 'mark_ready': return m.mark is not None and caster is not None and m.mark.owner_id == caster.id and m.mark.preparation_remaining <= 1e-9 and m.mark.ready_remaining > 1e-9
    if condition in ('in_sanctuary','guard_in_zone'):
        return caster is not None and any(e.id == 'sanctuary' and e.source == caster.id and e.remaining > 1e-9 and e.position is not None and dist(e.position,(caster.x,caster.y)) <= e.radius for e in caster.effects)
    raise ValueError('Unknown Talent condition')


def active_nodes(skill, book, caster, target=None):
    return tuple(NODES[id] for id, _ in book.talent_allocations
                 if skill.id in NODES[id].skills and condition_ready(NODES[id].condition, book, caster, target))


def prepare(skill, book, caster, *, ranked_skill=None):
    if not book.talent_allocations:
        return skill
    nodes = active_nodes(skill, book, caster)
    updates = {}
    discount = sum(n.magnitude for n in nodes if n.field == 'discount')
    if discount:
        # Original ranked cost includes all existing passive discounts. Talents
        # may only use the unspent portion of the shared 50% reduction budget.
        from scriptfall.game.skills import skill_resource_cost
        passives = tuple(book.definition(s) for s in book.slots if s and book.level >= book.definition(s).unlock_level)
        # A next-rank preview must retain its candidate, not reread the current
        # learned rank. Direct callers may omit it for current-rank preparation.
        ranked_skill = ranked_skill if ranked_skill is not None else book.definition(skill.id)
        original = ranked_skill.resource_cost
        existing_cost = skill_resource_cost(ranked_skill, passives)
        existing = 1 - existing_cost / original if original else 0
        existing += book.mechanics.conditional_efficiency(skill, book, caster) if caster is not None else 0
        remaining = max(0, .5 - min(.5, existing))
        used = min(discount, remaining)
        updates['resource_cost'] = max(0, skill.resource_cost * (1-min(.5,existing+used)) / (1-min(.5,existing)))
    for node in nodes:
        if node.field in ('discount','target_damage'): continue
        value = updates.get(node.field, getattr(skill,node.field)) + node.magnitude
        if node.cap is not None:
            value = max(node.cap,value) if node.magnitude < 0 else max(getattr(skill,node.field),min(node.cap,value))
        updates[node.field] = value
    return replace(skill, **updates) if updates else skill


def target_factor(skill, book, caster, target):
    nodes = tuple(n for n in active_nodes(skill,book,caster,target) if n.field == 'target_damage')
    for n in nodes:
        book.mechanics.fact('talent_triggered',node_id=n.id,skill_id=skill.id,target_id=target.id,action_id=book.action_sequence+1)
    return 1 + sum(n.magnitude for n in nodes)


def committed(skill, book, caster, nodes, events=()):
    if not book.talent_allocations: return
    for node in nodes:
        if node.field == 'resource_gain' and not events:
            continue
        if node.field != 'target_damage':
            book.mechanics.fact('talent_triggered', node_id=node.id, skill_id=skill.id, action_id=book.action_sequence)
    if any(n.condition == 'counter_followup' for n in nodes): book.mechanics.talent_counter_remaining = 0
    if any(n.condition == 'command_window' for n in nodes): book.mechanics.talent_command_remaining = 0
    book.mechanics.talent_previous = skill.id
    book.mechanics.talent_sequence_remaining = 3


def invalid_window_ids(old, new):
    lost = set(dict(old)) - set(dict(new))
    ids = {s for id in lost if NODES[id].field in ('buff_duration','guard_duration','counter_window') for s in NODES[id].skills}
    return ids | ({'counter_ready'} if 'counter' in ids else set())


def reconcile(game, old, new):
    """After durable success only. Drop finite tokens and invalid boosted windows.

    Already resolved damage/DoT snapshots remain cast-earned outcomes, as with
    ranked skills. Ordinary cooldown countdowns and unrelated effects survive.
    """
    game.skills.mechanics.clear_talent_tokens()
    ids = invalid_window_ids(old, new)
    game.player.effects[:] = [e for e in game.player.effects if e.id not in ids]
    for minion in game.minions.owned:
        minion.actor.effects[:] = [e for e in minion.actor.effects if e.id not in ids]
        minion.actor.stats.set_effect_modifiers(tuple(m for e in minion.actor.effects for m in e.stat_modifiers))
    game.sync_effect_stats()


@dataclass(frozen=True)
class TalentView:
    __hash__ = value_hash
    __getstate__ = value_state
    node: TalentNode
    allocated: bool
    state: str
    reason: str

    @property
    def id(self): return self.node.id


def views(class_id, level, allocations):
    result = []
    for node in NODES.values():
        if node.class_id != class_id: continue
        allocated = node.id in dict(allocations)
        reason = ''
        if not allocated:
            try: proposed_allocation(class_id,level,allocations,node.id)
            except ValueError as error: reason = str(error)
        result.append(TalentView(node,allocated,'allocated' if allocated else 'locked' if reason else 'available',reason))
    return tuple(result)


@dataclass(frozen=True)
class TalentPreview:
    __hash__ = value_hash
    __getstate__ = value_state
    allocations: tuple[tuple[str,int], ...]
    cost: int
    spent: int
    available: int
    effects: tuple[TalentNode, ...]
    before: Stats
    after: Stats


def preview_snapshot(state, node_id=None):
    from scriptfall.game.stats import calculate_stats
    allocation = proposed_allocation(state.class_id,state.progression.level,state.talent_allocations,node_id) if node_id is not None else ()
    remaining = validate_allocations(state.class_id,state.progression.level,allocation)
    ids = invalid_window_ids(state.talent_allocations, allocation)
    combined = list(state.talent_preview_modifiers)
    for effect in state.player.effects:
        if effect.id in ids:
            for modifier in effect.stat_modifiers: combined.remove(modifier)
    after = calculate_stats(state.base_stats,state.primary_stat,tuple(combined) + modifiers(allocation))
    return TalentPreview(allocation,NODES[node_id].cost if node_id else 0,earned_points(state.progression.level)-remaining,
        remaining,tuple(NODES[id] for id,_ in allocation),state.stats,after)


class Talents:
    def __init__(self):
        self.allocations = ()
        self.persist = lambda: True

    def execute(self,game,command):
        from scriptfall.game.commands import AllocateTalent
        book, stats = game.skills,game.player.stats
        old = self.allocations
        saved = stats.effect_modifiers,stats.derived,stats.health,stats.resource
        try:
            if game.world.kind != 'town' or game.player.hp <= 0:
                raise ValueError('Talent changes require a living character in town')
            proposed = proposed_allocation(game.class_definition.id,game.progression.level,old,command.node_id) if isinstance(command,AllocateTalent) else ()
            try:
                self.allocations = book.talent_allocations = proposed
                game.sync_effect_stats()
                if not self.persist(): raise ValueError('Talent save failed')
            except Exception as error:
                self.allocations = book.talent_allocations = old
                stats.effect_modifiers,stats.derived,stats.health,stats.resource = saved
                raise ValueError('Talent save failed') from error
            reconcile(game,old,proposed)
            game.emit('talents_changed',0,action=type(command).__name__)
            game.logs.append('[Talents] '+type(command).__name__)
        except ValueError as error:
            game.emit('talents_rejected',0,message=str(error))
            game.logs.append('[Talents] rejected: '+str(error))
