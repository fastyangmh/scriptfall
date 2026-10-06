"""F23 run-local rules. Independent streams preserve layout/combat/loot draws."""
from dataclasses import dataclass, replace
from random import Random
from types import MappingProxyType


@dataclass(frozen=True)
class Mutator:
    id: str
    name: str
    description: str
    challenge: int


MUTATORS = MappingProxyType({m.id: m for m in (
    Mutator('relentless', 'Relentless', 'Ordinary enemy attack recovery -20%; floor 0.4s. Warnings unchanged.', 2),
    Mutator('drought', 'Drought', 'Effective resource regeneration x0.8; hit generation unchanged.', 1),
    Mutator('thin_vials', 'Thin Vials', 'Potions heal 24% maximum HP instead of 30% in this run.', 1),
    Mutator('elite_vanguard', 'Elite Vanguard', 'Up to 15% of ordinary enemies become Elites; Elites have two affixes maximum.', 2),
    Mutator('restless_ground', 'Restless Ground', 'Arcane Zone and Hexer activation recovery 6s instead of 8s; one zone/source.', 2),
    Mutator('ironclad', 'Ironclad', 'Enemies gain 15 armor; health and finite defensive windows unchanged.', 1),
)})
MAX_COUNT = 3
MAX_CHALLENGE = 6


def validate(ids):
    ids = tuple(ids)
    if len(ids) > MAX_COUNT or len(set(ids)) != len(ids) or any(id not in MUTATORS for id in ids):
        raise ValueError('invalid dungeon mutators')
    if sum(MUTATORS[id].challenge for id in ids) > MAX_CHALLENGE:
        raise ValueError('mutator challenge budget exceeded')
    return ids


def select(seed, tier, trial):
    if not trial or tier != 7:
        return ()
    rng = Random(seed ^ 0xF230D ^ (tier << 16) ^ (trial << 24))
    count = rng.randrange(MAX_COUNT + 1)
    candidates = list(MUTATORS)
    rng.shuffle(candidates)
    return validate(candidates[:count])


def views(ids):
    return tuple(MUTATORS[id] for id in ids)


def challenge_value(ids):
    return sum(MUTATORS[id].challenge for id in ids)


def reward_percent(ids):
    return 100 + 5 * challenge_value(ids)


def reward_bonus(base, ids):
    """One completion XP bonus; integer floor, never multiply kill grants."""
    if type(base) is not int or base < 0:
        raise ValueError('invalid base reward')
    return base * (reward_percent(ids) - 100) // 100


def recovery(seconds, ids):
    return max(.4, seconds * .8) if 'relentless' in ids else seconds


def prepare_layout(layout, ids):
    if 'elite_vanguard' not in ids:
        return layout
    from scriptfall.game.monsters.definitions import MONSTERS, select_elite_modifiers
    rng = Random(layout.seed ^ 0xF23E11 ^ (layout.challenge << 24))
    ordinary = [i for i, m in enumerate(layout.monsters)
                if not MONSTERS[m.monster_id].boss and not m.elite and not m.elite_modifiers]
    promoted = set(rng.sample(ordinary, len(ordinary) * 15 // 100))
    members = []
    for index, m in enumerate(layout.monsters):
        elite = m.elite_modifiers or tuple(filter(None, m.elite.split('+')))
        if index in promoted:
            elite = ('warden',)
        if len(elite) == 1 and not MONSTERS[m.monster_id].boss:
            candidates = list(select_elite_modifiers(rng, 2))
            # Retain the first affix's identity, and the Skirmisher movement contract.
            additions = [id for id in candidates if id not in elite and
                         not (MONSTERS[m.monster_id].archetype == 'skirmisher' and id == 'teleporting')]
            addition = additions[0] if additions else next(id for id in ('warden', 'pursuer') if id not in elite)
            elite += (addition,)
            m = replace(m, elite='+'.join(elite), elite_modifiers=elite)
        members.append(m)
    return replace(layout, monsters=tuple(members))


def apply_enemy(enemy, ids):
    from scriptfall.game.stats import StatModifier
    if 'ironclad' in ids:
        enemy.stats.recalculate(enemy.stats.modifiers + (StatModifier('armor', flat=15),))
    return enemy
