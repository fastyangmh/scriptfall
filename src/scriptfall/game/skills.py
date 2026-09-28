"""The six MVP-1 actions and the targeting shapes they require."""
from dataclasses import dataclass
from enum import StrEnum
from types import MappingProxyType
from scriptfall.game.stats import StatModifier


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

    @property
    def tags(self) -> tuple[str, ...]:
        tags = [str(self.damage_type)]
        if self.damage or self.damage_multiplier:
            tags.append('melee' if self.id in ('slash', 'whirlwind', 'charge') else 'ranged')
        if self.area_of_effect or self.targeting == Targeting.DIRECTION:
            tags.append('aoe')
        if self.movement_distance:
            tags.append('movement')
        return tuple(tags)


SKILLS = MappingProxyType({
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
})


@dataclass(frozen=True)
class SkillView:
    definition: SkillDefinition
    remaining_cooldown: float
    unlocked: bool = True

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
