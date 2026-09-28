"""Immutable ranked active/passive content and factual targeting metadata."""
from dataclasses import dataclass, replace
from enum import StrEnum
from types import MappingProxyType
from scriptfall.game.stats import StatModifier


class SkillCategory(StrEnum):
    ACTIVE = 'active'
    PASSIVE = 'passive'


class Targeting(StrEnum):
    SELF = 'self'
    SINGLE = 'single'
    DIRECTION = 'direction'
    POSITION = 'position'
    AROUND_PLAYER = 'around_player'


class DamageType(StrEnum):
    PHYSICAL = 'physical'
    FIRE = 'fire'
    COLD = 'cold'
    LIGHTNING = 'lightning'
    POISON = 'poison'


@dataclass(frozen=True)
class SkillDefinition:
    id: str
    name: str
    cooldown: float
    resource_cost: float
    damage: float
    damage_multiplier: float
    range: float
    area_of_effect: float
    targeting: Targeting
    damage_type: DamageType = DamageType.PHYSICAL
    alternate_targeting: tuple[Targeting, ...] = ()
    cone_cosine: float = 0.75
    slow_duration: float = 0
    slow_multiplier: float = 1
    unlock_level: int = 1
    movement_distance: float = 0
    buff_duration: float = 0
    buff_modifiers: tuple[StatModifier, ...] = ()
    chain_jumps: int = 0
    chain_range: float = 0
    category: SkillCategory = SkillCategory.ACTIVE
    passive_modifiers: tuple[StatModifier, ...] = ()
    factual_tags: tuple[str, ...] = ()
    combo_gain: int = 0
    combo_spender: bool = False
    flow_spender: bool = False
    resource_gain: float = 0
    hits: int = 1
    poison_duration: float = 0
    poison_multiplier: float = 0
    trap_lifetime: float = 0
    counter_window: float = 0
    passive_hook: str = ''
    passive_value: float = 0
    description: str = ''
    rank_damage: tuple[float, ...] = (1, 1.1, 1.2, 1.35, 1.5)
    rank_duration: tuple[float, ...] = (1, 1.1, 1.2, 1.3, 1.5)
    rank_cost: tuple[float, ...] = (1, 1, .95, .9, .85)
    rank_cooldown: tuple[float, ...] = (1, 1, .95, .9, .85)

    @property
    def max_rank(self) -> int:
        return len(self.rank_damage)

    def at_rank(self, rank: int) -> 'SkillDefinition':
        if type(rank) is not int or not 1 <= rank <= self.max_rank:
            raise ValueError('Invalid skill rank')
        i = rank - 1
        return replace(self, damage=self.damage * self.rank_damage[i],
            damage_multiplier=self.damage_multiplier * self.rank_damage[i],
            buff_duration=self.buff_duration * self.rank_duration[i],
            slow_duration=self.slow_duration * self.rank_duration[i],
            poison_duration=self.poison_duration * self.rank_duration[i],
            trap_lifetime=self.trap_lifetime * self.rank_duration[i],
            counter_window=self.counter_window * self.rank_duration[i],
            resource_gain=self.resource_gain * (1 + .05 * i),
            poison_multiplier=self.poison_multiplier * self.rank_damage[i],
            passive_value=self.passive_value * rank,
            resource_cost=self.resource_cost * self.rank_cost[i],
            cooldown=self.cooldown * self.rank_cooldown[i],
            passive_modifiers=tuple(StatModifier(m.stat, m.flat * rank, m.percent * rank)
                                    for m in self.passive_modifiers))

    @property
    def tags(self) -> tuple[str, ...]:
        tags = [str(self.damage_type)] if self.category == SkillCategory.ACTIVE else []
        if self.damage or self.damage_multiplier:
            tags.append('melee' if self.id in ('slash', 'whirlwind', 'charge') or 'melee' in self.factual_tags else 'ranged')
        if self.area_of_effect or self.targeting == Targeting.DIRECTION:
            tags.append('aoe')
        if self.movement_distance:
            tags.append('movement')
        if 'aoe' in tags:
            tags.append('area')
        if 'movement' in tags:
            tags.append('mobility')
        if self.damage_type == DamageType.COLD:
            tags.append('frost')
        if self.buff_modifiers:
            tags.append('defensive')
        return tuple(dict.fromkeys(tags + list(self.factual_tags)))


_ACTIVE_SKILLS = {
    'slash': SkillDefinition('slash', 'Slash', 0.6, 0, 0, 1, 18, 0, Targeting.SINGLE),
    'whirlwind': SkillDefinition('whirlwind', 'Whirlwind', 3, 20, 0, 1.5, 0, 45,
                                Targeting.AROUND_PLAYER),
    'basic_shot': SkillDefinition('basic_shot', 'Basic Shot', 0.6, 0, 0, 1, 160, 0, Targeting.SINGLE),
    'multishot': SkillDefinition('multishot', 'Multishot', 2, 20, 0, 0.8, 160, 0,
                                Targeting.DIRECTION),
    'fireball': SkillDefinition('fireball', 'Fireball', 0.6, 5, 0, 1, 160, 12,
                               Targeting.SINGLE, DamageType.FIRE, (Targeting.POSITION,)),
    'frost_nova': SkillDefinition('frost_nova', 'Frost Nova', 4, 25, 0, 0.8, 0, 55,
                                 Targeting.AROUND_PLAYER, DamageType.COLD,
                                 (Targeting.SELF,), slow_duration=2, slow_multiplier=0.4),
    'charge': SkillDefinition('charge', 'Charge', 5, 15, 0, 1.8, 80, 0, Targeting.SINGLE,
                              unlock_level=6, movement_distance=80),
    'war_cry': SkillDefinition('war_cry', 'War Cry', 10, 20, 0, 0, 0, 0, Targeting.SELF,
                               unlock_level=10, buff_duration=6,
                               buff_modifiers=(StatModifier('attack_power', percent=0.2), StatModifier('armor', flat=10))),
    'dash': SkillDefinition('dash', 'Dash', 4, 10, 0, 0, 70, 0, Targeting.POSITION,
                            unlock_level=6, movement_distance=70),
    'rain_of_arrows': SkillDefinition('rain_of_arrows', 'Rain of Arrows', 6, 25, 0, 1.8, 160, 48,
                                      Targeting.POSITION, unlock_level=10),
    'teleport': SkillDefinition('teleport', 'Teleport', 5, 15, 0, 0, 80, 0, Targeting.POSITION,
                                unlock_level=6, movement_distance=80),
    'chain_lightning': SkillDefinition('chain_lightning', 'Chain Lightning', 5, 20, 0, 1.5, 160, 0,
                                       Targeting.SINGLE, DamageType.LIGHTNING, unlock_level=10,
                                       chain_jumps=3, chain_range=50),
    'quick_strike': SkillDefinition('quick_strike', 'Quick Strike', .5, 4, 0, .85, 20, 0, Targeting.SINGLE,
        combo_gain=1, factual_tags=('melee', 'combo_generator'), description='Successful hit generates one Combo Point (cap 3).'),
    'fan_of_knives': SkillDefinition('fan_of_knives', 'Fan of Knives', 3, 20, 0, 1.1, 0, 42, Targeting.AROUND_PLAYER,
        factual_tags=('melee', 'area'), description='Physical damage around the player.'),
    'shadowstep': SkillDefinition('shadowstep', 'Shadowstep', 5, 10, 0, 0, 70, 0, Targeting.SINGLE,
        movement_distance=70, unlock_level=6, factual_tags=('mobility',), description='Approach a visible target along clear discovered geometry.'),
    'finisher': SkillDefinition('finisher', 'Finisher', 1.8, 18, 0, .8, 22, 0, Targeting.SINGLE,
        combo_spender=True, factual_tags=('melee', 'combo_finisher'), description='Requires and spends all Combo Points; +75% damage per point.'),
    'poison_blade': SkillDefinition('poison_blade', 'Poison Blade', 2, 14, 0, .65, 22, 0, Targeting.SINGLE,
        DamageType.POISON, combo_gain=1, poison_duration=4, poison_multiplier=.3,
        factual_tags=('melee', 'combo_generator'), description='Single poison effect; ticks each second, refreshes duration without stacking.'),
    'poison_trap': SkillDefinition('poison_trap', 'Poison Trap', 5, 24, 0, .9, 65, 36, Targeting.POSITION,
        DamageType.POISON, unlock_level=6, poison_duration=3, poison_multiplier=.2, trap_lifetime=6,
        factual_tags=('trap', 'area'), description='Place on visible discovered floor; arms in 0.5s; finite ranked lifetime; maximum two traps.'),
    'jab': SkillDefinition('jab', 'Jab', .45, 0, 0, .7, 20, 0, Targeting.SINGLE,
        resource_gain=7, factual_tags=('melee', 'flow', 'spirit'), description='Successful hit generates Spirit; alternate techniques to gain Flow.'),
    'roundhouse': SkillDefinition('roundhouse', 'Roundhouse Kick', 1.5, 10, 0, 1.15, 0, 32, Targeting.AROUND_PLAYER,
        factual_tags=('melee', 'flow', 'area'), description='Nearby enemies take physical damage; alternating hits build Flow.'),
    'dash_strike': SkillDefinition('dash_strike', 'Dash Strike', 4, 10, 0, .85, 65, 0, Targeting.SINGLE,
        movement_distance=65, unlock_level=6, factual_tags=('melee', 'flow', 'mobility'), description='Validated approach followed by a strike.'),
    'counter': SkillDefinition('counter', 'Counter', 5, 8, 0, 0, 0, 0, Targeting.SELF,
        counter_window=1, factual_tags=('counter', 'defensive'), description='Next incoming hit within the window deals 35% damage; retaliate against a visible attacker.'),
    'flurry': SkillDefinition('flurry', 'Flurry', 2, 18, 0, .45, 22, 0, Targeting.SINGLE,
        hits=3, factual_tags=('melee', 'flow', 'multihit'), description='Three resolved hits; Flow adds 8% damage per point.'),
    'spirit_burst': SkillDefinition('spirit_burst', 'Spirit Burst', 4, 30, 0, 1.4, 0, 44, Targeting.AROUND_PLAYER,
        flow_spender=True, factual_tags=('melee', 'flow', 'spirit', 'area'), description='Requires Flow; consumes all Flow for +35% damage per point.'),
}


def _passive(id, name, modifiers=(), tags=(), *, hook="", value=0, description=""):
    return SkillDefinition(id, name, 0, 0, 0, 0, 0, 0, Targeting.SELF,
        category=SkillCategory.PASSIVE, passive_modifiers=modifiers, factual_tags=tags,
        passive_hook=hook, passive_value=value, description=description)


CLASS_PASSIVES = MappingProxyType({
    'warrior': ('battle_training', 'iron_skin', 'rage_flow', 'endurance'),
    'ranger': ('keen_eye', 'volley_training', 'fleet_foot', 'endurance'),
    'mage': ('burning_soul', 'frozen_heart', 'arcane_flow', 'endurance'),
    'rogue': ('deadly_precision', 'venom_mastery', 'toxic_momentum', 'energy_discipline', 'opportunist', 'prepared_traps', 'elusive_steps', 'endurance'),
    'martial_artist': ('swift_hands', 'flowing_form', 'spirit_discipline', 'measured_sequence', 'iron_counter', 'thousand_hands', 'fleet_stance', 'endurance'),
})
SKILLS = MappingProxyType({**_ACTIVE_SKILLS,
    'deadly_precision': _passive('deadly_precision', 'Deadly Precision', (StatModifier('critical_chance', flat=.025), StatModifier('critical_damage', flat=.04)), ('crit',)),
    'venom_mastery': _passive('venom_mastery', 'Venom Mastery', tags=('poison',), hook='poison_mastery', value=.08, description='Per rank: +8% poison tick damage and +0.4s duration.'),
    'toxic_momentum': _passive('toxic_momentum', 'Toxic Momentum', tags=('poison',), hook='poison_refund', value=1, description='Refund 1 Energy per rank when hitting poison; capped at half the paid cost.'),
    'energy_discipline': _passive('energy_discipline', 'Energy Discipline', (StatModifier('resource_regeneration', flat=.8),)),
    'opportunist': _passive('opportunist', 'Opportunist', tags=('melee',), hook='isolated', value=.06, description='Per rank: +6% direct damage against a target with no other visible enemy within 45 units.'),
    'prepared_traps': _passive('prepared_traps', 'Prepared Traps', tags=('trap',), hook='trap_mastery', value=.1, description='Per rank: +10% trap damage, +3 radius and +0.5s lifetime.'),
    'elusive_steps': _passive('elusive_steps', 'Elusive Steps', tags=('mobility', 'defensive'), hook='mobility_armor', value=4, description='Mobility grants 4 armor per rank for 2 seconds.'),
    'swift_hands': _passive('swift_hands', 'Swift Hands', (StatModifier('attack_speed', percent=.035),), ('multihit',)),
    'flowing_form': _passive('flowing_form', 'Flowing Form', tags=('flow',), hook='flow_retention', value=.3, description='Per rank: Flow lasts 0.3s longer.'),
    'spirit_discipline': _passive('spirit_discipline', 'Spirit Discipline', tags=('spirit',), hook='spirit_efficiency', value=1, description='Per rank: Jab generates +1 Spirit; Spirit Burst costs 1 less.'),
    'measured_sequence': _passive('measured_sequence', 'Measured Sequence', tags=('flow',), hook='flow_damage', value=.02, description='Per rank: direct techniques deal +2% damage per current Flow.'),
    'iron_counter': _passive('iron_counter', 'Iron Counter', tags=('counter',), hook='counter_mastery', value=.08, description='Per rank: Counter lasts +0.1s and retaliates for +8% damage.'),
    'thousand_hands': _passive('thousand_hands', 'Thousand Hands', tags=('multihit',), hook='multihit_refund', value=.5, description='Multihit techniques refund 0.5 Spirit per rank per resolved hit.'),
    'fleet_stance': _passive('fleet_stance', 'Fleet Stance', tags=('mobility',), hook='mobility_speed', value=.04, description='Mobility grants +4% speed per rank for 2 seconds.'),
    'endurance': _passive('endurance', 'Endurance', (StatModifier('max_health', flat=5),), ('defensive',)),
    'battle_training': _passive('battle_training', 'Battle Training', (StatModifier('physical_damage', flat=.05),), ('physical', 'melee')),
    'iron_skin': _passive('iron_skin', 'Iron Skin', (StatModifier('armor', flat=3),), ('defensive',)),
    'rage_flow': _passive('rage_flow', 'Rage Flow', (StatModifier('resource_regeneration', flat=1),)),
    'keen_eye': _passive('keen_eye', 'Keen Eye', (StatModifier('critical_chance', flat=.025),), ('ranged',)),
    'volley_training': _passive('volley_training', 'Volley Training', (StatModifier('physical_damage', flat=.05),), ('physical', 'ranged', 'area')),
    'fleet_foot': _passive('fleet_foot', 'Fleet Foot', (StatModifier('movement_speed', percent=.03),), ('mobility',)),
    'burning_soul': _passive('burning_soul', 'Burning Soul', (StatModifier('fire_damage', flat=.06),), ('fire',)),
    'frozen_heart': _passive('frozen_heart', 'Frozen Heart', (StatModifier('cold_damage', flat=.06),), ('frost',)),
    'arcane_flow': _passive('arcane_flow', 'Arcane Flow', (StatModifier('resource_regeneration', flat=1), StatModifier('cooldown_reduction', flat=.01))),
})


@dataclass(frozen=True)
class SkillView:
    definition: SkillDefinition
    remaining_cooldown: float
    unlocked: bool = True
    rank: int = 1
    slot: int | None = None
    next_rank: SkillDefinition | None = None

    @property
    def category(self) -> SkillCategory:
        return self.definition.category

    @property
    def learned(self) -> bool:
        return self.rank > 0

    @property
    def equipped(self) -> bool:
        return self.slot is not None

    @property
    def id(self) -> str:
        return self.definition.id

    @property
    def name(self) -> str:
        return self.definition.name

    @property
    def unlock_level(self) -> int:
        return self.definition.unlock_level

    @property
    def cooldown(self) -> float:
        return self.definition.cooldown

    @property
    def resource_cost(self) -> float:
        return self.definition.resource_cost

    @property
    def damage_type(self) -> DamageType:
        return self.definition.damage_type

    @property
    def tags(self) -> tuple[str, ...]:
        return self.definition.tags
