"""Immutable content definitions; classes use composition, not subclasses."""
from dataclasses import dataclass
from types import MappingProxyType
from scriptfall.game.stats import PrimaryStat, Stats
from scriptfall.game.combat.barbarian import FURY_BASE_CAPACITY, FURY_BASE_REGENERATION


@dataclass(frozen=True)
class ClassDefinition:
    id: str
    name: str
    resource_name: str
    resource_regeneration: float
    primary_stat: PrimaryStat
    base_stats: Stats
    skills: tuple[str, ...]
    mechanic: str = ''
    mechanic_cap: int = 0
    description: str = ''
    growth: tuple[tuple[str, float], ...] = ()

    @property
    def passives(self):
        from scriptfall.game.skills import CLASS_PASSIVES
        return CLASS_PASSIVES[self.id]

    @property
    def active_skills(self):
        """Complete active roster; skills retains historical free starter IDs."""
        from scriptfall.game.skills import CLASS_ACTIVES
        return self.skills + CLASS_ACTIVES[self.id]


CLASSES = MappingProxyType({
    'assassin': ClassDefinition('assassin', 'Assassin', 'Energy', 7, 'dexterity',
        Stats(max_health=88, max_resource=70, dexterity=12, armor=5,
              attack_power=10, movement_speed=103, critical_chance=.12, resource_regeneration=7),
        ('assassin_cut', 'patient_mark'),
        description='Prepare one target, then deliberately consume a finite opportunity with a direct strike.',
        growth=(('max_health', 9), ('dexterity', 3), ('attack_power', 1))),
    'barbarian': ClassDefinition('barbarian', 'Barbarian', 'Fury', FURY_BASE_REGENERATION, 'strength',
        Stats(max_health=110, max_resource=FURY_BASE_CAPACITY, strength=10, armor=6,
              attack_power=10, movement_speed=90, resource_regeneration=FURY_BASE_REGENERATION),
        ('fury_strike', 'heavy_swing'),
        description='Generate Fury with deliberate melee hits; spend on heavy blows or commit to vulnerable Berserk windows.',
        growth=(('max_health', 10), ('strength', 3), ('armor', .5), ('max_resource', 1))),
    'knight': ClassDefinition('knight', 'Knight', 'Resolve', 3, 'strength',
        Stats(max_health=100, max_resource=60, strength=10, armor=8,
              attack_power=10, movement_speed=85, resource_regeneration=3),
        ('knight_strike', 'shield_guard'),
        description='Committed frontal guard and finite defensive positions; shield equipment is optional.',
        growth=(('max_health', 10), ('strength', 3), ('armor', .5), ('max_resource', 1))),
    'summoner': ClassDefinition('summoner', 'Summoner', 'Mana', 9, 'intelligence',
        Stats(max_health=80, max_resource=100, intelligence=12, armor=4,
              attack_power=8, movement_speed=85, critical_chance=.05, resource_regeneration=9),
        ('spirit_bolt', 'summon_guard'), description='Mana caster commanding transient guards and ranged spirits.',
        growth=(('max_health', 8), ('intelligence', 3), ('max_resource', 3), ('attack_power', 1))),
    'warrior': ClassDefinition('warrior', 'Warrior', 'Rage', 5, 'strength',
                             Stats(max_health=100, max_resource=60, strength=10, armor=10,
                                   attack_power=10, movement_speed=85, resource_regeneration=5), ('slash', 'whirlwind', 'charge', 'war_cry')),
    'ranger': ClassDefinition('ranger', 'Ranger', 'Energy', 8, 'dexterity',
                            Stats(max_health=85, max_resource=80, dexterity=12, armor=4,
                                  attack_power=9, movement_speed=100, critical_chance=0.15, resource_regeneration=8),
                            ('basic_shot', 'multishot', 'dash', 'rain_of_arrows')),
    'mage': ClassDefinition('mage', 'Mage', 'Mana', 10, 'intelligence',
                          Stats(max_health=70, max_resource=100, intelligence=14,
                                attack_power=8, movement_speed=85, critical_chance=0.05, resource_regeneration=10),
                          ('fireball', 'frost_nova', 'teleport', 'chain_lightning')),
    'rogue': ClassDefinition('rogue', 'Rogue', 'Energy', 9, 'dexterity',
        Stats(max_health=88, max_resource=70, dexterity=13, armor=5,
              attack_power=10, movement_speed=108, critical_chance=.18,
              resource_regeneration=9),
        ('quick_strike', 'fan_of_knives', 'shadowstep', 'finisher', 'poison_blade', 'poison_trap'),
        'combo_points', 3,
        'Fast melee specialist using Energy, poison and Combo Point finishers.',
        (('max_health', 9), ('dexterity', 3), ('attack_power', 1))),
    'martial_artist': ClassDefinition('martial_artist', 'Martial Artist', 'Spirit', 0, 'dexterity',
        Stats(max_health=105, max_resource=60, dexterity=12, armor=9,
              attack_power=11, movement_speed=103, critical_chance=.1),
        ('jab', 'roundhouse', 'dash_strike', 'counter', 'flurry', 'spirit_burst'),
        'flow', 3,
        'Rapid melee fighter using Spirit and Flow to chain attacks and defensive techniques.',
        (('max_health', 10), ('dexterity', 3), ('armor', .5), ('max_resource', 1))),
})
