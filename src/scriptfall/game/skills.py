"""The six MVP-1 actions and the targeting shapes they require."""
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
            resource_cost=self.resource_cost * self.rank_cost[i],
            cooldown=self.cooldown * self.rank_cooldown[i],
            passive_modifiers=tuple(StatModifier(m.stat, m.flat * rank, m.percent * rank)
                                    for m in self.passive_modifiers))

    @property
    def tags(self) -> tuple[str, ...]:
        tags = [str(self.damage_type)] if self.category == SkillCategory.ACTIVE else []
        if self.damage or self.damage_multiplier:
            tags.append('melee' if self.id in ('slash', 'whirlwind', 'charge') else 'ranged')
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
}


def _passive(id, name, modifiers, tags=()):
    return SkillDefinition(id, name, 0, 0, 0, 0, 0, 0, Targeting.SELF,
        category=SkillCategory.PASSIVE, passive_modifiers=modifiers, factual_tags=tags)


CLASS_PASSIVES = MappingProxyType({
    'warrior': ('battle_training', 'iron_skin', 'rage_flow', 'endurance'),
    'ranger': ('keen_eye', 'volley_training', 'fleet_foot', 'endurance'),
    'mage': ('burning_soul', 'frozen_heart', 'arcane_flow', 'endurance'),
})
SKILLS = MappingProxyType({**_ACTIVE_SKILLS,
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
