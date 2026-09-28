"""Immutable content definitions; classes use composition, not subclasses."""
from dataclasses import dataclass
from types import MappingProxyType
from scriptfall.game.stats import PrimaryStat, Stats


@dataclass(frozen=True)
class ClassDefinition:
    id: str
    name: str
    resource_name: str
    resource_regeneration: float
    primary_stat: PrimaryStat
    base_stats: Stats
    skills: tuple[str, ...]


CLASSES = MappingProxyType({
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
})
