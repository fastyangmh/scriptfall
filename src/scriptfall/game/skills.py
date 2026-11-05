"""Immutable ranked active/passive content and factual targeting metadata."""
from scriptfall.game.combat.assassin import MARK_RANGE, MARK_PREPARATION, MARK_WINDOW, MARK_BONUS
from scriptfall.game.combat.barbarian import FURY_STRIKE_GAIN, HEAVY_SWING_COST, GROUND_SLAM_COST, BERSERK_COST
from dataclasses import dataclass, replace
from enum import StrEnum
from types import MappingProxyType
from scriptfall.game.stats import StatModifier, Stats


# Historical ranks retain their exact costs/effects. New gates are character levels.
RANK_POINT_COSTS = (1, 1, 1, 1, 1, 2, 2, 3, 3, 4)
RANK_LEVELS = (1, 1, 1, 1, 1, 21, 25, 30, 35, 40)
MAX_SKILL_RANK = 10


def rank_requirement(skill, rank):
    if type(rank) is not int or not 1 <= rank <= MAX_SKILL_RANK:
        raise ValueError('Invalid skill rank')
    return max(skill.unlock_level, RANK_LEVELS[rank - 1])


def rank_point_cost(rank):
    if type(rank) is not int or not 1 <= rank <= MAX_SKILL_RANK:
        raise ValueError('Invalid skill rank')
    return RANK_POINT_COSTS[rank - 1]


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
    guard_duration: float = 0
    zone_duration: float = 0
    counter_window: float = 0
    passive_hook: str = ''
    passive_value: float = 0
    description: str = ''
    burn_duration: float = 0
    burn_multiplier: float = 0
    resource_restore: float = 0
    required_status: str = ''
    status_bonus: float = 0
    passive_tag: str = ''
    summon_type: str = ''
    summon_power: float = 1
    spacing_threshold: float = 0
    rank_hits: tuple[int, ...] = (0, 0, 0, 0, 0)
    rank_area: tuple[float, ...] = (1, 1, 1, 1, 1)
    rank_radius: tuple[float, ...] = (0, 0, 0, 0, 0)
    rank_chain: tuple[int, ...] = (0, 0, 0, 0, 0)
    rank_combo: tuple[int, ...] = (0, 0, 0, 0, 0)
    rank_damage: tuple[float, ...] = (1, 1.1, 1.2, 1.35, 1.5)
    rank_duration: tuple[float, ...] = (1, 1.1, 1.2, 1.3, 1.5)
    rank_cost: tuple[float, ...] = (1, 1, .95, .9, .85)
    rank_cooldown: tuple[float, ...] = (1, 1, .95, .9, .85)

    extra_projectiles: int = 0
    inner_radius_ratio: float = 0.0
    close_range: float = 0.0

    @property
    def max_rank(self) -> int:
        return MAX_SKILL_RANK

    def at_rank(self, rank: int) -> 'SkillDefinition':
        if type(rank) is not int or not 1 <= rank <= self.max_rank:
            raise ValueError('Invalid skill rank')
        i = min(rank, 5) - 1
        extra = max(0, rank - 5)
        # Extend continuous effects explicitly; discrete milestones stop at rank five.
        damage_scale = self.rank_damage[i]
        duration_scale = self.rank_duration[i]
        cost_scale = self.rank_cost[i]
        cooldown_scale = self.rank_cooldown[i]
        passive_scale = rank
        if extra:
            damage_scale += .1 * extra
            duration_scale += .05 * extra
            cost_scale -= .02 * extra
            cooldown_scale -= .02 * extra
            passive_scale = 5 + .5 * extra
        return replace(self, summon_power=1 + .08 * (rank - 1) if self.summon_type else 1, damage=self.damage * damage_scale,
            hits=self.hits + self.rank_hits[i],
            area_of_effect=self.area_of_effect * self.rank_area[i] + self.rank_radius[i],
            chain_jumps=self.chain_jumps + self.rank_chain[i],
            combo_gain=self.combo_gain + self.rank_combo[i],
            burn_duration=self.burn_duration * duration_scale,
            burn_multiplier=self.burn_multiplier * damage_scale,
            resource_restore=self.resource_restore * duration_scale,
            damage_multiplier=self.damage_multiplier * damage_scale,
            buff_duration=self.buff_duration if self.id == 'patient_mark' else self.buff_duration * duration_scale,
            slow_duration=self.slow_duration if self.id == 'patient_mark' else self.slow_duration * duration_scale,
            poison_duration=self.poison_duration * duration_scale,
            trap_lifetime=self.trap_lifetime * duration_scale,
            guard_duration=min(2, self.guard_duration * duration_scale),
            zone_duration=min(4, self.zone_duration * duration_scale),
            counter_window=self.counter_window * duration_scale,
            resource_gain=self.resource_gain * (1 + .05 * (rank - 1)),
            poison_multiplier=self.poison_multiplier * damage_scale,
            passive_value=self.passive_value * passive_scale,
            resource_cost=self.resource_cost * cost_scale,
            cooldown=self.cooldown * cooldown_scale,
            passive_modifiers=tuple(StatModifier(m.stat, m.flat * passive_scale, m.percent * passive_scale)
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
        if any(m.stat in ('armor', 'max_health', 'fire_resistance', 'cold_resistance') for m in self.buff_modifiers):
            tags.append('defensive')
        return tuple(dict.fromkeys(tags + list(self.factual_tags)))


# New actives cost a point to learn. Original starter grants remain unchanged.
CLASS_ACTIVES = MappingProxyType({
    'assassin': ('precision_strike', 'measured_step'),
    'barbarian': ('ground_slam', 'berserk'),
    'knight': ('judgment', 'sanctuary'),
    'summoner': ('summon_spirit', 'spirit_ward'),
    'warrior': ('cleave', 'heavy_strike', 'bulwark', 'rally'),
    'ranger': ('aimed_shot', 'piercing_shot', 'binding_arrow', 'reposition'),
    'mage': ('flame_wave', 'ice_lance', 'lightning_orb', 'arcane_pulse'),
    'rogue': ('crippling_cut', 'venom_burst'),
    'martial_artist': ('palm_strike', 'centering'),
})

# F19 content is additive: no starter grants, slots or rank economics change.
F19_SKILLS = MappingProxyType({
    'warrior': ('pressing_advance', 'tempered_rhythm'),
    'ranger': ('spacing_shot', 'ranging_discipline'),
    'mage': ('thermal_exchange', 'spell_conservation'),
    'rogue': ('venom_throw', 'poison_extension'),
    'martial_artist': ('turning_sweep', 'counter_cadence'),
    'summoner': ('directed_ward', 'paired_binding'),
    'knight': ('resolve_wave', 'sanctuary_momentum'),
    'barbarian': ('fury_surge', 'calm_cycle'),
    'assassin': ('prepared_dart', 'mobile_preparation'),
})
EXPANSION_ACTIVES = MappingProxyType({
    'warrior': 'cinder_reach',
    'ranger': 'shatterline_arrow',
    'mage': 'rime_halo',
    'rogue': 'gall_bloom',
    'martial_artist': 'thunder_relay',
    'summoner': 'lantern_concord',
    'knight': 'vesper_ring',
    'barbarian': 'crater_fist',
    'assassin': 'veil_needle',
})
CLASS_ACTIVES = MappingProxyType({
    c: ids + (F19_SKILLS[c][0], EXPANSION_ACTIVES[c]) for c, ids in CLASS_ACTIVES.items()
})

_ACTIVE_SKILLS = {
    'cinder_reach': SkillDefinition('cinder_reach', 'Cinder Reach', 4, 20, 0, .95, 24, 0, Targeting.SINGLE,
        DamageType.FIRE, unlock_level=10, chain_jumps=2, chain_range=34, burn_duration=2, burn_multiplier=.18,
        factual_tags=('melee', 'chain', 'status'),
        description='Strike within 24 units. Fire jumps to up to two new enemies within 34 units of the last. '
                    'At base rank, each survivor burns for 2s at 18% attack damage per second.'),
    'shatterline_arrow': SkillDefinition('shatterline_arrow', 'Shatterline Arrow', 3.8, 17, 0, .95, 150, 0,
        Targeting.SINGLE, DamageType.COLD, unlock_level=10, chain_jumps=1, chain_range=45,
        required_status='frost_slow', status_bonus=.55, factual_tags=('projectile', 'chain'),
        description='Shoot within 150 units. The arrow jumps once to a new enemy within 45 units of the first. '
                    'Each hit deals 55% more damage if its own target was already slowed.'),
    'rime_halo': SkillDefinition('rime_halo', 'Rime Halo', 4.8, 22, 0, 1.20, 0, 48, Targeting.AROUND_PLAYER,
        DamageType.COLD, unlock_level=10, inner_radius_ratio=.5, slow_duration=2, slow_multiplier=.65,
        factual_tags=('ring', 'status'), description='A cold ring around you hits enemies 24–48 units away at '
                    'base size and slows survivors by 35% for 2s. Area links scale both edges.'),
    'gall_bloom': SkillDefinition('gall_bloom', 'Gall Bloom', 7, 28, 0, .65, 90, 44, Targeting.POSITION,
        DamageType.POISON, unlock_level=10, trap_lifetime=7, poison_duration=4, poison_multiplier=.32,
        factual_tags=('trap', 'area', 'status'),
        description='Plant within 90 units. At base rank it arms in 0.5s and lasts 7s. An enemy entering '
                    'its 44-unit radius triggers one burst. Survivors take poison for 4s at 32% attack per second.'),
    'thunder_relay': SkillDefinition('thunder_relay', 'Thunder Relay', 4.5, 18, 0, .80, 24, 0, Targeting.SINGLE,
        DamageType.LIGHTNING, unlock_level=10, chain_jumps=2, chain_range=38, flow_spender=True,
        factual_tags=('melee', 'flow', 'spirit', 'chain'),
        description='Strike within 24 units, then relay lightning to up to two new enemies within 38 units '
                    'of the last. Spend Flow on a hit for 35% more damage per point.'),
    'lantern_concord': SkillDefinition('lantern_concord', 'Lantern Concord', 5, 21, 0, 1, 0, 34,
        Targeting.AROUND_PLAYER, DamageType.LIGHTNING, unlock_level=10, factual_tags=('summon', 'area'),
        description='Your living summons emit lightning pulses with a base radius of 34 units. '
                    'A visible enemy in overlapping pulses takes one hit.'),
    'vesper_ring': SkillDefinition('vesper_ring', 'Vesper Ring', 5, 22, 0, 1.65, 82, 32, Targeting.POSITION,
        unlock_level=10, inner_radius_ratio=.5, factual_tags=('resolve', 'ring'),
        description='Spend Resolve to strike a ring around a point within 82 units. The base ring hits '
                    '16–32 units from its center. Area links scale both edges.'),
    'crater_fist': SkillDefinition('crater_fist', 'Crater Fist', 3.5, 21, 0, 1.20, 40, 0, Targeting.DIRECTION,
        unlock_level=10, cone_cosine=.5, close_range=16, status_bonus=.45, factual_tags=('melee', 'spender'),
        description='Spend Fury to strike a 40-unit frontal cone. Enemies within 16 units take 45% more damage.'),
    'veil_needle': SkillDefinition('veil_needle', 'Veil Needle', 3.2, 16, 0, .65, 108, 0, Targeting.SINGLE,
        unlock_level=10, hits=2, close_range=22, status_bonus=.40, factual_tags=('projectile', 'multihit'),
        description='Strike a target within 108 units with two needles. Each hit gains 40% damage '
                    'if the victim is within 22 units of you.'),
    'pressing_advance': SkillDefinition('pressing_advance', 'Pressing Advance', 5, 18, 0, .65, 35, 0, Targeting.SINGLE,
        unlock_level=8, movement_distance=35, hits=2, factual_tags=('melee', 'mobility', 'multihit'),
        description='Validated short approach and two physical hits. Bulwark or War Cry enables Tempered Rhythm cost relief.'),
    'spacing_shot': SkillDefinition('spacing_shot', 'Spacing Shot', 2.5, 16, 0, 1.1, 150, 0, Targeting.SINGLE,
        unlock_level=8, spacing_threshold=75, status_bonus=.5, factual_tags=('ranged', 'projectile'),
        description='One physical shot; +50% direct damage at least 75 units away. Reposition enables Ranging Discipline.'),
    'thermal_exchange': SkillDefinition('thermal_exchange', 'Thermal Exchange', 4, 20, 0, .8, 130, 0, Targeting.SINGLE,
        DamageType.COLD, unlock_level=8, required_status='burn', status_bonus=.8, slow_duration=1, slow_multiplier=.6,
        factual_tags=('projectile', 'frost', 'status'),
        description='Cold hit: +80% direct damage against an existing burn, then 40% slow. Sequence after Flame Wave.'),
    'venom_throw': SkillDefinition('venom_throw', 'Venom Throw', 4.5, 22, 0, .8, 80, 0, Targeting.SINGLE,
        DamageType.POISON, unlock_level=8, combo_spender=True, factual_tags=('ranged', 'combo_finisher', 'finisher'),
        description='Ranged Combo finisher; spends all points for +75% damage per point. Applies no poison; Poison Blade prepares it.'),
    'turning_sweep': SkillDefinition('turning_sweep', 'Turning Sweep', 4, 16, 0, .9, 40, 0, Targeting.DIRECTION,
        unlock_level=8, cone_cosine=.3, flow_spender=True, factual_tags=('melee', 'flow', 'spirit', 'area'),
        description='Forward physical cone; consumes Flow for +35% damage per point. Counter Cadence reduces cost during Counter readiness.'),
    'directed_ward': SkillDefinition('directed_ward', 'Directed Ward', 9, 20, 0, 0, 0, 0, Targeting.SELF,
        unlock_level=8, buff_duration=2, buff_modifiers=(StatModifier('attack_speed', percent=.25), StatModifier('movement_speed', percent=.2)),
        factual_tags=('support',), description='Existing living owned Guard/Spirit gain +25% attack speed and +20% movement speed for ranked duration; no owner buff, heal, summon or order change.'),
    'resolve_wave': SkillDefinition('resolve_wave', 'Resolve Wave', 5, 20, 0, 1.1, 40, 0, Targeting.DIRECTION,
        unlock_level=8, cone_cosine=.5, slow_duration=1, slow_multiplier=.7, factual_tags=('melee', 'resolve', 'area'),
        description='Forward Resolve-funded physical cone and 30% slow; no Guard or zone. Sanctuary Momentum rewards staying inside Sanctuary.'),
    'fury_surge': SkillDefinition('fury_surge', 'Fury Surge', 8, 20, 0, 0, 0, 0, Targeting.SELF,
        unlock_level=8, buff_duration=2, buff_modifiers=(StatModifier('attack_speed', percent=.2), StatModifier('movement_speed', percent=.2)),
        factual_tags=('support', 'spender'), description='Spend Fury for a short +20% attack/movement speed window; no attack-power or mitigation bonus. Can consume Calm Cycle.'),
    'prepared_dart': SkillDefinition('prepared_dart', 'Prepared Dart', 3, 14, 0, .9, 90, 0, Targeting.SINGLE,
        unlock_level=8, factual_tags=('ranged', 'projectile'),
        description='Physical ranged preparation hit: requires the owned Mark target still preparing. Never consumes or extends Mark; Measured Step enables Mobile Preparation.'),
    'assassin_cut': SkillDefinition('assassin_cut', 'Assassin Cut', .65, 0, 0, .9, 20, 0, Targeting.SINGLE,
        factual_tags=('melee',), description='Free melee; first positive primary hit consumes a ready owned mark.'),
    'patient_mark': SkillDefinition('patient_mark', 'Patient Mark', 5, 8, 0, 0, MARK_RANGE, 0, Targeting.SINGLE,
        buff_duration=MARK_PREPARATION, slow_duration=MARK_WINDOW, status_bonus=MARK_BONUS, rank_cooldown=(1, .95, .9, .85, .8), factual_tags=('preparation',),
        description='One visible hostile or dummy. Prepare 1s, then 2s ready; +75% resolved direct damage once. Active recasts reject.'),
    'precision_strike': SkillDefinition('precision_strike', 'Precision Strike', 3, 18, 0, 1.8, 24, 0, Targeting.SINGLE,
        unlock_level=3, factual_tags=('melee', 'precision'), description='Ordinary Energy-funded hit; can consume a ready mark. No health execution.'),
    'measured_step': SkillDefinition('measured_step', 'Measured Step', 6, 10, 0, 0, 45, 0, Targeting.POSITION,
        unlock_level=5, movement_distance=45, rank_cooldown=(1, .975, .95, .9, .85), factual_tags=('mobility',), description='Short move over clear discovered floor; no invulnerability.'),
    'fury_strike': SkillDefinition('fury_strike', 'Fury Strike', .65, 0, 0, .9, 20, 0, Targeting.SINGLE,
        resource_gain=FURY_STRIKE_GAIN, factual_tags=('melee', 'generator'), description='Free melee. One positive direct hit grants ranked Fury once per cast; empty swings grant none.'),
    'heavy_swing': SkillDefinition('heavy_swing', 'Heavy Swing', 2, HEAVY_SWING_COST, 0, 2.2, 24, 0, Targeting.SINGLE,
        factual_tags=('melee', 'spender'), description='Spend Fury for one heavy physical blow.'),
    'ground_slam': SkillDefinition('ground_slam', 'Ground Slam', 6, GROUND_SLAM_COST, 0, 1.1, 0, 30, Targeting.AROUND_PLAYER,
        unlock_level=3, slow_duration=2, slow_multiplier=.65, factual_tags=('melee', 'area', 'spender'),
        description='Small physical area hit and a refreshable 35% movement slow; no knockback.'),
    'berserk': SkillDefinition('berserk', 'Berserk', 14, BERSERK_COST, 0, 0, 0, 0, Targeting.SELF,
        unlock_level=5, buff_duration=3, buff_modifiers=(StatModifier('attack_power', percent=.25),),
        factual_tags=('support', 'burst'), description='+25% attack power and +20% eligible incoming combat damage together. At least 4s recovery after the window; active recasts reject.'),
    'knight_strike': SkillDefinition('knight_strike', 'Knight Strike', .65, 0, 0, 1, 20, 0, Targeting.SINGLE,
        factual_tags=('melee',), description='Free ordinary melee attack; no Resolve required.'),
    'shield_guard': SkillDefinition('shield_guard', 'Shield Guard', 10, 0, 0, 0, 150, 0, Targeting.DIRECTION,
        guard_duration=1.2, cone_cosine=.5, factual_tags=('defensive', 'guard'),
        description='Instant committed 120-degree frontal guard; move at half speed. Visible direct physical attacks deal 50% damage. Gain up to 6 Resolve per hit, 18 per window. Duration capped at 2s.'),
    'judgment': SkillDefinition('judgment', 'Judgment', 4, 24, 0, 2.2, 26, 0, Targeting.SINGLE,
        unlock_level=3, factual_tags=('melee', 'resolve'), description='Resolve-funded melee burst; normal range and visibility rules.'),
    'sanctuary': SkillDefinition('sanctuary', 'Sanctuary', 20, 18, 0, 0, 0, 32, Targeting.SELF,
        unlock_level=5, zone_duration=2.5, factual_tags=('defensive', 'resolve'),
        description='One fixed owner-only zone, replaced on recast. Within 32 units direct damage is reduced 20%; leaving loses protection. Duration capped at 4s; combined reduction capped at 60%.'),
    'spirit_bolt': SkillDefinition('spirit_bolt', 'Spirit Bolt', .7, 0, 2, .8, 110, 0, Targeting.SINGLE,
        DamageType.LIGHTNING, description='Free direct lightning attack; damage scales with rank.'),
    'summon_guard': SkillDefinition('summon_guard', 'Summon Guard', 4, 24, 0, 0, 0, 0, Targeting.SELF,
        summon_type='guard', factual_tags=('summon',),
        description='Melee guard. Live permanent owner stats and rank; no temporary buffs. Three total, two per type; blocked placement rejects without cost.'),
    'summon_spirit': SkillDefinition('summon_spirit', 'Summon Spirit', 5, 30, 0, 0, 0, 0, Targeting.SELF,
        unlock_level=3, summon_type='spirit', factual_tags=('summon',),
        description='Ranged lightning spirit. Live permanent owner stats and rank; three total, two per type. Unequipping dismisses dependent summons.'),
    'spirit_ward': SkillDefinition('spirit_ward', 'Spirit Ward', 10, 18, 0, 0, 0, 0, Targeting.SELF,
        unlock_level=5, buff_duration=3, buff_modifiers=(StatModifier('armor', flat=14),),
        description='Owner-only armor ward for three seconds; ranks extend duration.'),
    'cleave': SkillDefinition('cleave', 'Cleave', 1.2, 0, 0, .7, 35, 0, Targeting.DIRECTION,
        cone_cosine=.3, resource_gain=5, factual_tags=('melee', 'generator'),
        description='Wide melee sweep; successful casts generate Rage once, regardless of victim count.'),
    'heavy_strike': SkillDefinition('heavy_strike', 'Heavy Strike', 4, 28, 0, 2.5, 24, 0, Targeting.SINGLE,
        required_status='buff', status_bonus=.35, factual_tags=('melee', 'burst'),
        description='35% more direct damage with a skill or environmental stat buff. Triggered legendary, mobility and passive effects are excluded. Rank 3/5 gain splash radius.',
        rank_radius=(0, 0, 12, 12, 20)),
    'bulwark': SkillDefinition('bulwark', 'Bulwark', 8, 16, 0, 0, 0, 0, Targeting.SELF,
        buff_duration=3, buff_modifiers=(StatModifier('armor', flat=35),),
        factual_tags=('defensive', 'retaliation'), description='Armor window; Retaliatory Guard responds to living attackers within physical sight and range.'),
    'rally': SkillDefinition('rally', 'Rally', 9, 0, 0, 0, 0, 0, Targeting.SELF,
        resource_restore=15, buff_duration=2, buff_modifiers=(StatModifier('attack_speed', percent=.15),),
        factual_tags=('support', 'generator'), description='Restore capped Rage and open a short attack-speed window.'),
    'aimed_shot': SkillDefinition('aimed_shot', 'Aimed Shot', 3.5, 24, 0, 2.2, 190, 0, Targeting.SINGLE,
        factual_tags=('ranged', 'projectile', 'precision'), description='Long-range burst rewards isolated targets through Lone Marksman.'),
    'piercing_shot': SkillDefinition('piercing_shot', 'Piercing Shot', 3, 18, 0, .65, 180, 0, Targeting.DIRECTION,
        cone_cosine=.97, hits=2, rank_hits=(0, 0, 1, 1, 2),
        factual_tags=('ranged', 'projectile', 'multihit'), description='Narrow corridor volley; rank 3/5 add a hit per victim.'),
    'binding_arrow': SkillDefinition('binding_arrow', 'Binding Arrow', 4, 12, 0, .7, 150, 14, Targeting.SINGLE,
        slow_duration=2, slow_multiplier=.45, rank_area=(1, 1, 1.5, 1.5, 2),
        factual_tags=('ranged', 'projectile', 'status'), description='Small slowing splash; rank 3/5 widen the control area.'),
    'reposition': SkillDefinition('reposition', 'Reposition', 6, 8, 0, 0, 55, 0, Targeting.POSITION,
        movement_distance=55, buff_duration=2, buff_modifiers=(StatModifier('attack_speed', percent=.2),),
        factual_tags=('mobility',), description='Move to clear discovered floor and open a brief firing window.'),
    'flame_wave': SkillDefinition('flame_wave', 'Flame Wave', 4, 22, 0, 1, 100, 0, Targeting.DIRECTION,
        DamageType.FIRE, cone_cosine=.5, burn_duration=4, burn_multiplier=.25,
        factual_tags=('fire', 'status'), description='Cone ignition; one refreshable burn ticks each second without critical strikes.'),
    'ice_lance': SkillDefinition('ice_lance', 'Ice Lance', 1.4, 12, 0, .9, 160, 0, Targeting.SINGLE,
        DamageType.COLD, required_status='frost_slow', status_bonus=.6,
        factual_tags=('projectile', 'frost'), description='60% more direct damage against already slowed targets.'),
    'lightning_orb': SkillDefinition('lightning_orb', 'Lightning Orb', 2.5, 18, 0, .4, 150, 0, Targeting.SINGLE,
        DamageType.LIGHTNING, hits=2, chain_jumps=1, chain_range=45,
        rank_hits=(0, 0, 1, 1, 1), rank_chain=(0, 0, 0, 0, 1),
        factual_tags=('lightning', 'multihit'), description='Repeated hits along a short chain; rank 3 adds a hit, rank 5 a bounce.'),
    'arcane_pulse': SkillDefinition('arcane_pulse', 'Arcane Pulse', 5, 0, 0, .55, 0, 38, Targeting.AROUND_PLAYER,
        DamageType.LIGHTNING, resource_gain=12, rank_area=(1, 1, 1.25, 1.25, 1.5),
        factual_tags=('generator', 'arcane'), description='Close-range Mana generation requires a hit; rank 3/5 widen its area.'),
    'crippling_cut': SkillDefinition('crippling_cut', 'Crippling Cut', 3, 10, 0, .7, 22, 0, Targeting.SINGLE,
        combo_gain=1, rank_combo=(0, 0, 1, 1, 1), slow_duration=2, slow_multiplier=.5,
        factual_tags=('melee', 'combo_generator', 'generator', 'status'), description='Slow a target and generate Combo; rank 3 generates two points.'),
    'venom_burst': SkillDefinition('venom_burst', 'Venom Burst', 4, 26, 0, .7, 0, 35, Targeting.AROUND_PLAYER,
        DamageType.POISON, combo_spender=True, poison_duration=3, poison_multiplier=.22,
        rank_area=(1, 1, 1.2, 1.2, 1.5), factual_tags=('melee', 'combo_finisher', 'finisher', 'poison'),
        description='Spend Combo Points on nearby targets and refresh poison; rank 3/5 widen the burst.'),
    'palm_strike': SkillDefinition('palm_strike', 'Palm Strike', 2, 0, 0, .6, 22, 0, Targeting.SINGLE,
        resource_gain=5, slow_duration=1.5, slow_multiplier=.5,
        factual_tags=('melee', 'flow', 'generator', 'status'), description='Control and Spirit generation; alternate with Jab to maintain Flow.'),
    'centering': SkillDefinition('centering', 'Centering', 8, 0, 0, 0, 0, 0, Targeting.SELF,
        resource_restore=12, buff_duration=2, buff_modifiers=(StatModifier('armor', flat=12),),
        factual_tags=('spirit', 'defensive', 'generator'), description='Capped Spirit restoration and a short defensive window; generates no Flow.'),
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
                            unlock_level=6, movement_distance=70,
                            rank_cooldown=(1, .975, .95, .9, .85)),
    'rain_of_arrows': SkillDefinition('rain_of_arrows', 'Rain of Arrows', 6, 25, 0, 1.8, 160, 48,
                                      Targeting.POSITION, unlock_level=10),
    'teleport': SkillDefinition('teleport', 'Teleport', 5, 15, 0, 0, 80, 0, Targeting.POSITION,
                                unlock_level=6, movement_distance=80,
                                rank_cooldown=(1, .975, .95, .9, .85)),
    'chain_lightning': SkillDefinition('chain_lightning', 'Chain Lightning', 5, 20, 0, 1.5, 160, 0,
                                       Targeting.SINGLE, DamageType.LIGHTNING, unlock_level=10,
                                       chain_jumps=3, chain_range=50),
    'quick_strike': SkillDefinition('quick_strike', 'Quick Strike', .5, 4, 0, .85, 20, 0, Targeting.SINGLE,
        combo_gain=1, factual_tags=('melee', 'combo_generator'), description='Successful hit generates one Combo Point (cap 3).'),
    'fan_of_knives': SkillDefinition('fan_of_knives', 'Fan of Knives', 3, 20, 0, 1.1, 0, 42, Targeting.AROUND_PLAYER,
        factual_tags=('melee', 'area'), description='Physical damage around the player.'),
    'shadowstep': SkillDefinition('shadowstep', 'Shadowstep', 5, 10, 0, 0, 70, 0, Targeting.SINGLE,
        movement_distance=70, unlock_level=6, rank_cooldown=(1, .975, .95, .9, .85), factual_tags=('mobility',), description='Approach a visible target along clear discovered geometry.'),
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
        counter_window=1, factual_tags=('counter', 'defensive'), description='Next incoming hit within the window deals 35% damage; surviving players retaliate against living attackers within physical sight and range.'),
    'flurry': SkillDefinition('flurry', 'Flurry', 2, 18, 0, .45, 22, 0, Targeting.SINGLE,
        hits=3, factual_tags=('melee', 'flow', 'multihit'), description='Three resolved hits; Flow adds 8% damage per point.'),
    'spirit_burst': SkillDefinition('spirit_burst', 'Spirit Burst', 4, 30, 0, 1.4, 0, 44, Targeting.AROUND_PLAYER,
        flow_spender=True, factual_tags=('melee', 'flow', 'spirit', 'area'), description='Requires Flow; consumes all Flow for +35% damage per point.'),
}


def _passive(id, name, modifiers=(), tags=(), *, hook="", value=0, description="", tag=""):
    return SkillDefinition(id, name, 0, 0, 0, 0, 0, 0, Targeting.SELF,
        category=SkillCategory.PASSIVE, passive_modifiers=modifiers, factual_tags=tags,
        passive_hook=hook, passive_value=value, description=description, passive_tag=tag)


CLASS_PASSIVES = MappingProxyType({
    'assassin': ('patient_focus', 'energy_reserve', 'light_footwork'),
    'barbarian': ('thick_hide', 'measured_fury', 'reckless_power'),
    'knight': ('tempered_blade', 'steadfast', 'resolve_discipline'),
    'summoner': ('mana_discipline', 'bound_vigor', 'spirit_training'),
    'warrior': ('battle_training', 'iron_skin', 'rage_flow', 'endurance', 'retaliatory_guard', 'battle_reserves', 'sweeping_discipline', 'cry_discipline'),
    'ranger': ('keen_eye', 'volley_training', 'fleet_foot', 'endurance', 'lone_marksman', 'efficient_volley', 'skirmisher', 'binding_focus'),
    'mage': ('burning_soul', 'frozen_heart', 'arcane_flow', 'endurance', 'elemental_exposure', 'storm_discipline', 'mana_recovery', 'blink_guard'),
    'rogue': ('deadly_precision', 'venom_mastery', 'toxic_momentum', 'energy_discipline', 'opportunist', 'prepared_traps', 'elusive_steps', 'endurance', 'control_exploit', 'finisher_discipline'),
    'martial_artist': ('swift_hands', 'flowing_form', 'spirit_discipline', 'measured_sequence', 'iron_counter', 'thousand_hands', 'fleet_stance', 'endurance', 'patient_guard', 'burst_discipline'),
})
CLASS_PASSIVES = MappingProxyType({c: ids + (F19_SKILLS[c][1],) for c, ids in CLASS_PASSIVES.items()})
SKILLS = MappingProxyType({**_ACTIVE_SKILLS,
    'tempered_rhythm': _passive('tempered_rhythm', 'Tempered Rhythm', hook='tempered_rhythm', value=.04,
        description='Heavy Strike / Pressing Advance cost 4% less per rank through five, 2% thereafter while owned Bulwark or War Cry is active. Shared discount cap 50%; other buffs/actions excluded.'),
    'ranging_discipline': _passive('ranging_discipline', 'Ranging Discipline', hook='ranging_discipline', value=.04,
        description='Aimed Shot / Spacing Shot cost 4% less per rank through five, 2% thereafter during owned Reposition firing window. Shared discount cap 50%; Dash, walking and Evade excluded.'),
    'spell_conservation': _passive('spell_conservation', 'Spell Conservation', hook='spell_conservation', value=1,
        description='Positive primary Ice Lance / Thermal Exchange hit on pre-existing burn refunds 1 Mana per rank through five, 0.5 thereafter, once per authoritative cast; cap half paid cost. No burn ticks, secondary procs or empty casts.'),
    'poison_extension': _passive('poison_extension', 'Poison Extension', hook='poison_extension', value=.2,
        description='Positive primary Finisher / Venom Burst / Venom Throw hit extends pre-existing owned poison by 0.2s per rank through five, 0.1s thereafter, only toward 6s remaining; longer poison is unchanged. Once per victim/cast. No new poison, ticks or secondary procs.'),
    'counter_cadence': _passive('counter_cadence', 'Counter Cadence', hook='counter_cadence', value=.04,
        description='Flurry / Turning Sweep cost 4% less per rank through five, 2% thereafter while owned Counter is ready. Shared discount cap 50%; no Counter refresh, retaliation or Evade trigger.'),
    'paired_binding': _passive('paired_binding', 'Paired Binding', hook='paired_binding', value=.04,
        description='Spirit Ward / Directed Ward cost 4% less per rank through five, 2% thereafter only with both learned Summon Guard and Summon Spirit equipped. Shared discount cap 50%; no summon discount or minion proc.'),
    'sanctuary_momentum': _passive('sanctuary_momentum', 'Sanctuary Momentum', hook='sanctuary_momentum', value=.04,
        description='Judgment / Resolve Wave cost 4% less per rank through five, 2% thereafter inside owned active Sanctuary with Sanctuary equipped. Shared discount cap 50%; outside zone, Guard and hazards excluded.'),
    'calm_cycle': _passive('calm_cycle', 'Calm Cycle', hook='calm_cycle', value=.8,
        description='Positive Fury Strike outside Berserk readies one 2s token. Next paid Heavy Swing / Ground Slam / Fury Surge outside Berserk consumes it, refunding 0.8 Fury per rank through five, 0.4 thereafter; cap half paid cost. Refresh replaces token; no secondary hit or Evade trigger.'),
    'mobile_preparation': _passive('mobile_preparation', 'Mobile Preparation', hook='mobile_preparation', value=.04,
        description='Successful Measured Step opens one refreshable 2s window: Patient Mark / Prepared Dart cost 4% less per rank through five, 2% thereafter. Shared discount cap 50%; no Mark duration change; walking and Evade excluded.'),
    'patient_focus': _passive('patient_focus', 'Patient Focus', hook='mark_window', value=.1,
        description='Ready window +0.1s per rank through five, +0.05s thereafter; preparation stays 1s.'),
    'energy_reserve': _passive('energy_reserve', 'Energy Reserve', (StatModifier('resource_regeneration', flat=.6),),
        description='Energy regeneration +0.6 per rank through five, +0.3 thereafter.'),
    'light_footwork': _passive('light_footwork', 'Light Footwork', (StatModifier('movement_speed', percent=.02),),
        description='Movement speed +2% per rank through five, +1% thereafter; uses the ordinary stat resolver.'),
    'steadfast': _passive('steadfast', 'Steadfast', hook='sanctuary_armor', value=3,
        description='Inside your Sanctuary: +3 armor per rank through five, +1.5 thereafter; no stacking.'),
    'resolve_discipline': _passive('resolve_discipline', 'Resolve Discipline', hook='tag_efficiency', tag='resolve', value=.04,
        description='Judgment and Sanctuary cost 4% less per rank through five, 2% thereafter; shared efficiency cap 50%.'),
    'tempered_blade': _passive('tempered_blade', 'Tempered Blade', (StatModifier('attack_power', flat=1),),
        description='Equipped: +1 attack power per rank through five, +0.5 thereafter.'),
    'bound_vigor': _passive('bound_vigor', 'Bound Vigor', hook='minion_health', value=.04,
        description='Equipped: minion maximum health +4% per rank through five, +2% thereafter; never heals.'),
    'spirit_training': _passive('spirit_training', 'Spirit Training', hook='minion_damage', value=.04,
        description='Equipped: minion attack power +4% per rank through five, +2% thereafter; no owner procs.'),
    'thick_hide': _passive('thick_hide', 'Thick Hide', (StatModifier('armor', flat=2),), description='Equipped: +2 armor per rank through five, +1 thereafter.'),
    'measured_fury': _passive('measured_fury', 'Measured Fury', tags=('spender',), hook='tag_efficiency', tag='spender', value=.04, description='Ordinary Fury spenders cost 4% less per rank through five; 2% thereafter. Berserk is excluded.'),
    'reckless_power': _passive('reckless_power', 'Reckless Power', (StatModifier('attack_power', flat=1),), description='Equipped: +1 attack power per rank through five, +0.5 thereafter. Supports committed offense.'),
    'mana_discipline': _passive('mana_discipline', 'Mana Discipline', (StatModifier('resource_regeneration', flat=.6),),
        description='Owner Mana regeneration +0.6 per rank through five, +0.3 thereafter.'),
    'retaliatory_guard': _passive('retaliatory_guard', 'Retaliatory Guard', tags=('defensive', 'retaliation'), hook='retaliation', value=.15, description='Per rank: retaliate for 15% attack damage during Bulwark or War Cry; living attackers within physical sight and range only.'),
    'battle_reserves': _passive('battle_reserves', 'Battle Reserves', tags=('generator',), hook='generator_gain', value=1, description='Per rank: hit generators restore 1 extra resource once per cast.'),
    'sweeping_discipline': _passive('sweeping_discipline', 'Sweeping Discipline', tags=('area',), hook='tag_efficiency', tag='area', value=.04, description='Per rank: area skills cost 4% less resource; total reduction capped at 50%.'),
    'cry_discipline': _passive('cry_discipline', 'Cry Discipline', tags=('support',), hook='buff_refund', value=1, description='Per rank: successful skill buffs refund 1 resource, capped at half paid cost.'),
    'lone_marksman': _passive('lone_marksman', 'Lone Marksman', tags=('precision',), hook='isolated', value=.05, description='Per rank: +5% direct damage when no other visible enemy is within 45 units of the target.'),
    'efficient_volley': _passive('efficient_volley', 'Efficient Volley', tags=('projectile',), hook='tag_efficiency', tag='area', value=.04, description='Per rank: area volleys cost 4% less resource; reduction capped at 50%.'),
    'skirmisher': _passive('skirmisher', 'Skirmisher', tags=('mobility',), hook='mobility_speed', value=.04, description='Per rank: mobility grants 4% movement speed for two seconds.'),
    'binding_focus': _passive('binding_focus', 'Binding Focus', tags=('status',), hook='status_damage', value=.06, description='Per rank: +6% direct damage against targets already poisoned, burning or slowed.'),
    'elemental_exposure': _passive('elemental_exposure', 'Elemental Exposure', tags=('status',), hook='status_damage', value=.06, description='Per rank: +6% direct damage against targets already poisoned, burning or slowed.'),
    'storm_discipline': _passive('storm_discipline', 'Storm Discipline', tags=('lightning',), hook='tag_efficiency', tag='lightning', value=.04, description='Per rank: lightning skills cost 4% less Mana; reduction capped at 50%.'),
    'mana_recovery': _passive('mana_recovery', 'Mana Recovery', tags=('generator',), hook='generator_gain', value=1, description='Per rank: hit generators restore 1 extra Mana once per cast.'),
    'blink_guard': _passive('blink_guard', 'Blink Guard', tags=('mobility', 'defensive'), hook='mobility_armor', value=4, description='Per rank: mobility grants 4 armor for two seconds.'),
    'control_exploit': _passive('control_exploit', 'Control Exploit', tags=('status',), hook='status_damage', value=.06, description='Per rank: +6% direct damage against targets already poisoned, burning or slowed.'),
    'finisher_discipline': _passive('finisher_discipline', 'Finisher Discipline', tags=('finisher',), hook='tag_efficiency', tag='combo_finisher', value=.04, description='Per rank: Combo finishers cost 4% less Energy; reduction capped at 50%.'),
    'patient_guard': _passive('patient_guard', 'Patient Guard', tags=('counter', 'defensive'), hook='counter_resource', value=1, description='Per rank: a successful Counter restores 1 extra capped Spirit.'),
    'burst_discipline': _passive('burst_discipline', 'Burst Discipline', tags=('spirit',), hook='tag_efficiency', tag='spirit', value=.04, description='Per rank: Spirit techniques cost 4% less resource; reduction capped at 50%.'),
    'deadly_precision': _passive('deadly_precision', 'Deadly Precision', (StatModifier('critical_chance', flat=.025), StatModifier('critical_damage', flat=.04)), ('crit',)),
    'venom_mastery': _passive('venom_mastery', 'Venom Mastery', tags=('poison',), hook='poison_mastery', value=.08, description='Per rank: +8% poison tick damage and +0.4s duration.'),
    'toxic_momentum': _passive('toxic_momentum', 'Toxic Momentum', tags=('poison',), hook='poison_refund', value=1, description='Refund 1 Energy per rank when hitting poison; capped at half the paid cost.'),
    'energy_discipline': _passive('energy_discipline', 'Energy Discipline', (StatModifier('resource_regeneration', flat=.8),)),
    'opportunist': _passive('opportunist', 'Opportunist', tags=('melee',), hook='isolated', value=.06, description='Per rank: +6% direct damage against a target with no other visible enemy within 45 units.'),
    'prepared_traps': _passive('prepared_traps', 'Prepared Traps', tags=('trap',), hook='trap_mastery', value=.1, description='Per rank: +10% trap damage, +3 radius and +0.5s lifetime.'),
    'elusive_steps': _passive('elusive_steps', 'Elusive Steps', tags=('mobility', 'defensive'), hook='mobility_armor', value=4, description='Mobility grants 4 armor per rank for 2 seconds.'),
    'swift_hands': _passive('swift_hands', 'Swift Hands', (StatModifier('attack_speed', percent=.035),), ('multihit',)),
    'flowing_form': _passive('flowing_form', 'Flowing Form', tags=('flow',), hook='flow_retention', value=.3, description='Per rank: Flow lasts 0.3s longer.'),
    'spirit_discipline': _passive('spirit_discipline', 'Spirit Discipline', tags=('spirit',), hook='spirit_efficiency', value=1, description='Jab / Palm Strike gain extra Spirit on positive hits; Spirit Burst / Turning Sweep cost less (minimum 1 before other discounts). Bonus: 1 per rank through five, +0.5 per later rank.'),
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


def skill_resource_efficiency(skill, passives):
    """Percentage discounts only; flat Spirit reductions precede this stage."""
    return sum(p.passive_value for p in passives
               if p.passive_hook == 'tag_efficiency' and p.passive_tag in skill.tags)


def skill_resource_cost(skill, passives):
    """Shared factual cost resolution for authoritative casts and readiness."""
    cost = skill.resource_cost
    if skill.flow_spender:
        cost = max(1, cost - sum(p.passive_value for p in passives if p.passive_hook == 'spirit_efficiency'))
    efficiency = skill_resource_efficiency(skill, passives)
    return cost * (1 - min(.5, efficiency))


@dataclass(frozen=True)
class SkillView:
    definition: SkillDefinition
    remaining_cooldown: float
    unlocked: bool = True
    rank: int = 1
    slot: int | None = None
    next_rank: SkillDefinition | None = None
    effective_definition: SkillDefinition | None = None
    effective_cooldown: float | None = None
    preview_reason: str = ''
    next_rank_level: int | None = None
    next_rank_cost: int | None = None
    upgrade_reason: str = ''
    next_effective_definition: SkillDefinition | None = None
    next_effective_cooldown: float | None = None
    next_effective_stats: Stats | None = None
    capped_stat_fields: tuple[str, ...] = ()
    active_remaining: float = 0
    recovery_remaining: float = 0
    socketed: bool = False

    @property
    def effective_resource_cost(self) -> float | None:
        return self.effective_definition.resource_cost if self.effective_definition else None

    @property
    def category(self) -> SkillCategory:
        return self.definition.category

    @property
    def learned(self) -> bool:
        return self.rank > 0

    @property
    def equipped(self) -> bool:
        return self.socketed or self.slot is not None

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
