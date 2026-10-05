"""Static, typed legendary content; instances store only an ID."""
from dataclasses import dataclass
from enum import StrEnum
from types import MappingProxyType
from scriptfall.game.items.slots import ACCESSORIES, ARMOR, ItemType
from scriptfall.game.stats import StatModifier


class PowerHook(StrEnum):
    GUARD_PRIME = 'guard_prime'
    MARK_PRIME = 'mark_prime'
    BERSERK_COST = 'berserk_cost'
    CALM_COST = 'calm_cost'
    MINION_PAIR = 'minion_pair'
    ORDER_BUFF = 'order_buff'
    ECHO = 'echo'
    SPLIT = 'split'
    KILL_REFUND = 'kill_refund'
    NEARBY_ARMOR = 'nearby_armor'
    BUFF = 'buff'
    MULTI_BUFF = 'multi_buff'
    FROST = 'frost'
    PRIME = 'prime'
    CHAIN = 'chain'
    TAG_DAMAGE = 'tag_damage'
    POISON_DURATION = 'poison_duration'
    EXTRA_HIT = 'extra_hit'
    TRAP_RADIUS = 'trap_radius'
    BURN_DURATION = 'burn_duration'


@dataclass(frozen=True)
class LegendaryPowerView:
    id: str
    name: str
    description: str
    class_id: str


@dataclass(frozen=True)
class LegendaryPowerDefinition:
    id: str
    name: str
    description: str
    class_id: str
    allowed_item_types: frozenset[ItemType]
    hook: PowerHook
    skill_id: str = ''
    value: float = 0
    radius: float = 0
    duration: float = 0
    modifiers: tuple[StatModifier, ...] = ()
    min_item_level: int = 1
    weight: float = 1
    required_tag: str = ''

    def view(self) -> LegendaryPowerView:
        return LegendaryPowerView(self.id, self.name, self.description, self.class_id)

    def eligible(self, item_type: ItemType, level: int, class_id: str | None = None) -> bool:
        return (item_type in self.allowed_item_types and level >= self.min_item_level
                and (class_id is None or class_id == self.class_id))


W = ARMOR | ACCESSORIES | frozenset((ItemType.SWORD, ItemType.AXE, ItemType.SHIELD))
R = ARMOR | ACCESSORIES | frozenset((ItemType.BOW,))
M = ARMOR | ACCESSORIES | frozenset((ItemType.STAFF, ItemType.WAND, ItemType.FOCUS))
H = PowerHook
LEGENDARY_POWERS = MappingProxyType({p.id: p for p in (
    LegendaryPowerDefinition('bound_concord', 'Bound Concord',
        'Summoner: positive Spirit hit within 2s of an owned Guard hit on the same enemy grants +4 Mana regen/s for 2s. Once per 4s; no stacking.',
        'summoner', M, H.MINION_PAIR, duration=2,
        modifiers=(StatModifier('resource_regeneration', flat=4),)),
    LegendaryPowerDefinition('regrouping_stride', 'Regrouping Stride',
        'Summoner: accepted Regroup grants existing owned minions +50% movement speed for 2s. Once per 6s; no stacking or new summons.',
        'summoner', M, H.ORDER_BUFF, duration=2,
        modifiers=(StatModifier('movement_speed', percent=.5),)),
    LegendaryPowerDefinition('guarded_rebuke', 'Guarded Rebuke',
        'Knight: first positive frontal Shield Guard prevention per guard primes the next damaging cast: +35% damage within 2s. One opportunity; no stacking.',
        'knight', W, H.GUARD_PRIME, 'shield_guard', .35, duration=2),
    LegendaryPowerDefinition('sanctified_advance', 'Sanctified Advance',
        'Knight: Sanctuary primes the next damaging cast: +30% damage within 3s. One opportunity per cast; no stacking.',
        'knight', W, H.PRIME, 'sanctuary', .3, duration=3),
    LegendaryPowerDefinition('berserk_economy', 'Berserk Economy',
        'Barbarian: each accepted Heavy Swing costs 50% less Fury during Berserk. No stacking. Berserk duration, recovery and +20% incoming damage remain.',
        'barbarian', W, H.BERSERK_COST, 'heavy_swing', .5),
    LegendaryPowerDefinition('measured_slam', 'Measured Slam',
        'Barbarian: each accepted Ground Slam costs 25% less Fury outside Berserk. No stacking; normal cooldown.',
        'barbarian', W, H.CALM_COST, 'ground_slam', .25),
    LegendaryPowerDefinition('patient_followthrough', 'Patient Followthrough',
        'Assassin: positive primary consumption of a ready owned Mark primes the next damaging cast: +25% damage within 2s. One opportunity; no stacking or secondary triggers.',
        'assassin', W, H.MARK_PRIME, 'patient_mark', .25, duration=2),
    LegendaryPowerDefinition('measured_reserves', 'Measured Reserves',
        'Assassin: accepted Measured Step grants +4 Energy regen/s for 2s. One refreshable effect per cast; normal Step cost and cooldown; no stacking.',
        'assassin', W, H.BUFF, 'measured_step', duration=2,
        modifiers=(StatModifier('resource_regeneration', flat=4),)),
    LegendaryPowerDefinition('binding_cover', 'Binding Cover',
        'Binding Arrow hitting at least two visible enemies grants 25 armor for two seconds.',
        'ranger', R, H.MULTI_BUFF, 'binding_arrow', duration=2,
        modifiers=(StatModifier('armor', flat=25),)),
    LegendaryPowerDefinition('pulse_reserves', 'Pulse Reserves',
        'Arcane Pulse hitting at least two visible enemies grants 5 Mana regeneration per second for three seconds.',
        'mage', M, H.MULTI_BUFF, 'arcane_pulse', duration=3,
        modifiers=(StatModifier('resource_regeneration', flat=5),)),
    LegendaryPowerDefinition('rallied_impact', 'Rallied Impact',
        'Rally primes the next damaging cast within three seconds for 40% more damage.',
        'warrior', W, H.PRIME, 'rally', .4, duration=3),
    LegendaryPowerDefinition('moving_sights', 'Moving Sights',
        'Reposition primes the next damaging cast within three seconds for 35% more damage.',
        'ranger', R, H.PRIME, 'reposition', .35, duration=3),
    LegendaryPowerDefinition('lasting_embers', 'Lasting Embers',
        'Burn applications last two additional seconds.',
        'mage', M, H.BURN_DURATION, value=2, required_tag='fire'),
    LegendaryPowerDefinition('shadow_opportunity', 'Shadow Opportunity',
        'Shadowstep primes the next damaging cast within three seconds for 35% more damage.',
        'rogue', W, H.PRIME, 'shadowstep', .35, duration=3),
    LegendaryPowerDefinition('centered_force', 'Centered Force',
        'Centering primes the next damaging cast within three seconds for 40% more damage.',
        'martial_artist', W, H.PRIME, 'centering', .4, duration=3),
    LegendaryPowerDefinition('assassins_edge', "Assassin's Edge",
        'Combo finishers deal 25% more damage.', 'rogue', W, H.TAG_DAMAGE, value=.25, required_tag='combo_finisher'),
    LegendaryPowerDefinition('lingering_venom', 'Lingering Venom',
        'Poison applications last two additional seconds.', 'rogue', W, H.POISON_DURATION, value=2, required_tag='poison'),
    LegendaryPowerDefinition('prepared_ambush', 'Prepared Ambush',
        'Traps gain 12 radius and two seconds of lifetime.', 'rogue', W, H.TRAP_RADIUS, value=12, required_tag='trap'),
    LegendaryPowerDefinition('flowing_fists', 'Flowing Fists',
        'Multihit techniques resolve one additional hit.', 'martial_artist', W, H.EXTRA_HIT, value=1, required_tag='multihit'),
    LegendaryPowerDefinition('counter_rhythm', 'Counter Rhythm',
        'Counter grants 20 armor for one second.', 'martial_artist', W, H.BUFF, 'counter', duration=1,
        modifiers=(StatModifier('armor', flat=20),)),
    LegendaryPowerDefinition('spirit_crescendo', 'Spirit Crescendo',
        'Spirit techniques deal 20% more damage.', 'martial_artist', W, H.TAG_DAMAGE, value=.2, required_tag='spirit'),
    LegendaryPowerDefinition('whirlwind_echo', 'Echoing Blades',
        'Whirlwind immediately echoes each surviving victim for 50% skill damage.',
        'warrior', W, H.ECHO, 'whirlwind', .5),
    LegendaryPowerDefinition('blood_rush', 'Blood Rush',
        'A Charge kill refunds 75% of its remaining cooldown.',
        'warrior', W, H.KILL_REFUND, 'charge', .75, min_item_level=10),
    LegendaryPowerDefinition('iron_fortress', 'Iron Fortress',
        'Gain 35 armor while at least two visible enemies are within 60 units.',
        'warrior', W, H.NEARBY_ARMOR, value=35, radius=60),
    LegendaryPowerDefinition('battle_cry', 'Battle Rhythm',
        'War Cry also grants 40% attack speed for six seconds.',
        'warrior', W, H.BUFF, 'war_cry', duration=6,
        modifiers=(StatModifier('attack_speed', percent=.4),), min_item_level=10),
    LegendaryPowerDefinition('splitting_arrows', 'Splitting Arrows',
        'Basic Shot hits one additional visible enemy within 40 units of its target for 60% damage.',
        'ranger', R, H.SPLIT, 'basic_shot', .6, 40),
    LegendaryPowerDefinition('endless_volley', 'Endless Volley',
        'Multishot hitting two enemies grants 35% attack speed for three seconds.',
        'ranger', R, H.MULTI_BUFF, 'multishot', duration=3,
        modifiers=(StatModifier('attack_speed', percent=.35),)),
    LegendaryPowerDefinition('shadow_step', 'Shadow Step',
        'Dash grants 30 percentage points of critical chance for three seconds.',
        'ranger', R, H.BUFF, 'dash', duration=3,
        modifiers=(StatModifier('critical_chance', flat=.3),), min_item_level=10),
    LegendaryPowerDefinition('storm_of_arrows', 'Storm of Arrows',
        'Rain of Arrows immediately strikes surviving victims again for 50% skill damage.',
        'ranger', R, H.ECHO, 'rain_of_arrows', .5, min_item_level=10),
    LegendaryPowerDefinition('twin_flame', 'Twin Flame',
        'Fireball creates a second explosion of radius 24 for 40% skill damage, centered on its aim.',
        'mage', M, H.ECHO, 'fireball', .4, 24),
    LegendaryPowerDefinition('frozen_heart', 'Frozen Heart',
        'Frost Nova slows to 25% speed for 3.5 seconds and grants 20 armor and 25 cold resistance for four seconds.',
        'mage', M, H.FROST, 'frost_nova', duration=4,
        modifiers=(StatModifier('armor', flat=20), StatModifier('cold_resistance', flat=25))),
    LegendaryPowerDefinition('arcane_momentum', 'Arcane Momentum',
        'Teleport primes the next damaging cast within five seconds for 50% more skill damage.',
        'mage', M, H.PRIME, 'teleport', .5, duration=5, min_item_level=10),
    LegendaryPowerDefinition('chain_reaction', 'Chain Reaction',
        'Chain Lightning can bounce to one additional visible enemy.',
        'mage', M, H.CHAIN, 'chain_lightning', 1, min_item_level=10),
)})
