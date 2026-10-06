"""Finite Abyss Trials; reuse Tier 7 geometry, monster stats, elites and loot."""
from dataclasses import dataclass, replace
from random import Random
from scriptfall.game.stats import StatModifier
from scriptfall.game.monsters.definitions import LEGACY_ELITES, MONSTERS, select_elite_modifiers

MAX_CHALLENGE = 15
MAX_ITEM_LEVEL = 67


@dataclass(frozen=True)
class ChallengeView:
    level: int
    completed: bool
    available: bool


def available_challenges(level, normal_completed, completed):
    if level < 20 or 7 not in normal_completed:
        return ()
    highest = max(completed, default=0)
    return tuple(range(1, min(MAX_CHALLENGE, highest + 1) + 1))


def challenge_modifiers(level, boss=False):
    if type(level) is not int or not 1 <= level <= MAX_CHALLENGE:
        raise ValueError(f'challenge must be between 1 and {MAX_CHALLENGE}')
    return (StatModifier('max_health', percent=.08 * level + (.04 * level if boss else 0)),
            StatModifier('attack_power', percent=.04 * level + (.02 * level if boss else 0)))


def modify_layout(layout, level):
    if not level:
        return layout
    challenge_modifiers(level)
    if level > 10:
        from scriptfall.game.dungeon.density import expand_population
        layout = expand_population(layout)
    rng = Random(layout.seed ^ 0xAB755 ^ (level << 24))
    monsters = []
    for placement in layout.monsters:
        elite = placement.elite_modifiers
        boss = MONSTERS[placement.monster_id].boss
        if not boss and not elite and level >= 4 and rng.random() < .1 * (min(level, 10) - 3):
            elite = (rng.choice(LEGACY_ELITES),)
        if elite:
            count = 2 if level >= 7 else 1
            elite = select_elite_modifiers(rng, count)
        if MONSTERS[placement.monster_id].archetype == 'skirmisher' and 'teleporting' in elite:
            # Preserve draws and affix count, replacing the incompatible legacy
            # jump with a legal existing finite F16 modifier (never a new affix).
            replacement = next(id for id in ('pursuer', 'warden', 'arcane_zone', 'volatile') if id not in elite)
            elite = tuple(replacement if id == 'teleporting' else id for id in elite)
        monsters.append(replace(placement, level=placement.level + 2 * level,
            elite='+'.join(elite), elite_modifiers=elite, challenge=level))
    objects = layout.objects
    if level >= 5:
        shrines = [o for o in objects if o.kind == 'shrine']
        if shrines:
            removed = rng.choice(shrines)
            objects = tuple(o for o in objects if o != removed)
    return replace(layout, monsters=tuple(monsters), objects=objects, challenge=level)


def modifier_labels(level):
    if not level:
        return ()
    return (f'Monster health +{8 * level}%', f'Monster damage +{4 * level}%',
            f'Boss health extra +{4 * level}%; damage extra +{2 * level}%',
            'More elites' if level >= 4 else 'Normal elite frequency',
            'Two elite modifiers' if level >= 7 else 'One elite modifier',
            'One fewer shrine' if level >= 5 else 'Normal shrines')
