"""Normal roles, composable elite modifiers and the two existing bosses."""
from dataclasses import dataclass
from types import MappingProxyType
from scriptfall.game.skills import DamageType
from scriptfall.game.stats import StatModifier, Stats


@dataclass(frozen=True)
class MonsterDefinition:
    id: str
    name: str
    stats: Stats
    attack_range: float
    detection_range: float
    damage_type: DamageType = DamageType.PHYSICAL
    ranged: bool = False
    preferred_distance: float = 0
    loot_profile: str = 'normal'
    boss: bool = False
    xp: int = 20
    summon_id: str = ''
    reposition_period: float = 0
    ground_period: float = 0
    ground_radius: float = 0
    slam_period: float = 0
    support_period: float = 0
    archetype: str = ''


MONSTERS = MappingProxyType({
    'bone_skirmisher': MonsterDefinition('bone_skirmisher', 'Bone Skirmisher', Stats(max_health=21, attack_power=1.5, movement_speed=30), 72, 112, ranged=True, preferred_distance=40, archetype='skirmisher'),
    'ossuary_brute': MonsterDefinition('ossuary_brute', 'Ossuary Brute', Stats(max_health=42, armor=6, attack_power=2, movement_speed=16), 24, 112, archetype='brute'),
    'cinder_hexer': MonsterDefinition('cinder_hexer', 'Cinder Hexer', Stats(max_health=23, attack_power=1.6, movement_speed=22), 80, 112, DamageType.FIRE, True, 48, archetype='hexer'),
    'crypt_keeper': MonsterDefinition('crypt_keeper', 'Crypt Keeper', Stats(max_health=28, armor=4, attack_power=1.5, movement_speed=22), 56, 112, ranged=True, preferred_distance=32, archetype='keeper'),
    'crypt_mauler': MonsterDefinition('crypt_mauler', 'Crypt Mauler', Stats(max_health=32, armor=3, attack_power=2, movement_speed=17), 26, 112, slam_period=4),
    'ember_cantor': MonsterDefinition('ember_cantor', 'Ember Cantor', Stats(max_health=20, attack_power=1.5, movement_speed=22), 64, 112, DamageType.FIRE, True, 48, support_period=6),
    'skeleton': MonsterDefinition('skeleton', 'Skeleton', Stats(max_health=20, attack_power=1.5, movement_speed=25), 18, 112),
    'fallen': MonsterDefinition('fallen', 'Fallen', Stats(max_health=16, attack_power=1, movement_speed=38), 18, 112),
    'zombie': MonsterDefinition('zombie', 'Zombie', Stats(max_health=32, armor=3, attack_power=2, movement_speed=17), 18, 112),
    'skeleton_archer': MonsterDefinition('skeleton_archer', 'Skeleton Archer', Stats(max_health=18, attack_power=1.5, movement_speed=24), 90, 112, ranged=True, preferred_distance=56),
    'cultist': MonsterDefinition('cultist', 'Cultist', Stats(max_health=22, attack_power=2, movement_speed=22), 80, 112, DamageType.FIRE, True, 48),
    'grave_warden': MonsterDefinition('grave_warden', 'Grave Warden', Stats(max_health=180, armor=8, attack_power=3, movement_speed=26), 20, 112, loot_profile='boss', boss=True, xp=200, summon_id='skeleton'),
    'imp': MonsterDefinition('imp', 'Imp', Stats(max_health=14, attack_power=1.2, movement_speed=45), 16, 112),
    'hellhound': MonsterDefinition('hellhound', 'Hellhound', Stats(max_health=23, attack_power=1.8, attack_speed=1.3, movement_speed=36, fire_resistance=25), 19, 112),
    'pyromancer': MonsterDefinition('pyromancer', 'Cultist Pyromancer', Stats(max_health=20, attack_power=2.2, movement_speed=22, fire_resistance=35), 95, 112, DamageType.FIRE, True, 64),
    'bone_knight': MonsterDefinition('bone_knight', 'Bone Knight', Stats(max_health=34, armor=20, attack_power=2.4, movement_speed=18), 22, 112),
    'wraith': MonsterDefinition('wraith', 'Wraith', Stats(max_health=19, attack_power=1.8, movement_speed=28, cold_resistance=35), 55, 112, DamageType.COLD, True, 32, reposition_period=4),
    'ash_tyrant': MonsterDefinition('ash_tyrant', 'Ash Tyrant', Stats(max_health=180, armor=6, attack_power=3, movement_speed=24, fire_resistance=30), 90, 112, DamageType.FIRE, True, 48, 'boss', True, 200, reposition_period=6, ground_period=5, ground_radius=32),
})


@dataclass(frozen=True)
class EliteDefinition:
    id: str
    modifiers: tuple[StatModifier, ...] = ()
    life_steal: float = 0
    bonus_fire: float = 0
    slow_duration: float = 0
    slow_multiplier: float = 1
    reposition_period: float = 0


ELITE_DEFINITIONS = MappingProxyType({e.id: e for e in (
    EliteDefinition('volatile'),
    EliteDefinition('warden'),
    EliteDefinition('pursuer'),
    EliteDefinition('arcane_zone'),
    EliteDefinition('fast', (StatModifier('movement_speed', percent=.5), StatModifier('attack_speed', percent=.4))),
    EliteDefinition('armored', (StatModifier('armor', flat=18), StatModifier('max_health', percent=.4))),
    EliteDefinition('vampiric', life_steal=.25),
    EliteDefinition('fire_enchanted', (StatModifier('fire_resistance', flat=30),), bonus_fire=.5),
    EliteDefinition('frozen', (StatModifier('cold_resistance', flat=30),), slow_duration=1.5, slow_multiplier=.65),
    EliteDefinition('teleporting', reposition_period=4),
)})
# Compatibility: existing consumers can still inspect passive modifier tuples.
ELITES = MappingProxyType({id: e.modifiers for id, e in ELITE_DEFINITIONS.items()})

# Preserve the historical selection stream and every retained legacy modifier.
# The fork starts at the current encounter RNG state, without consuming combat,
# population, or subsequent Trial eligibility draws.
F16_AFFIXES = ('volatile', 'warden', 'pursuer', 'arcane_zone')
LEGACY_ELITES = tuple(id for id in ELITE_DEFINITIONS if id not in F16_AFFIXES)


def select_elite_modifiers(rng, count):
    from random import Random
    if count not in (1, 2):
        raise ValueError('Elite modifier count must be one or two')
    selection = Random()
    selection.setstate(rng.getstate())
    legacy = rng.sample(LEGACY_ELITES, count)
    replacements = selection.sample(F16_AFFIXES, count)
    return tuple(new if selection.random() < .5 else old
                 for old, new in zip(legacy, replacements))
