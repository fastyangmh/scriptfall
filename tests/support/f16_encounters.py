"""Reusable setup and drivers for f16 encounters tests."""
from random import Random
from tests.support.dungeon import arena
from scriptfall.game.combat.actions import apply_damage
from scriptfall.game.combat.damage import DamageRequest
from scriptfall.game.combat.effects import advance_effects
from scriptfall.game.dungeon.generation import MonsterPlacement
from scriptfall.game.dungeon.world import WorldObject
from scriptfall.game.monsters.ai import Brain
from scriptfall.game.monsters.spawning import spawn_monster
from scriptfall.game.skills import DamageType


AFFIXES = ('volatile', 'warden', 'pursuer', 'arcane_zone')


def fixture(affixes=(), kind='skeleton', cls='warrior'):
    g = arena(cls)
    g.rng = Random(16)
    e = spawn_monster(101, MonsterPlacement(kind, (3, 2), 0, elite_modifiers=affixes), g.world.terrain)
    e.cooldown = 100
    g.enemies.append(e)
    g._enemy_id = e.id
    g.world.objects['exit'] = WorldObject('exit', 'exit', 'Exit', (6, 4), 'locked')
    b = Brain((e.x, e.y))
    g.ai.brains[e.id] = b
    return g, e, b


def step(g, n=1):
    for _ in range(n):
        for e in g.enemies:
            advance_effects(e, 1/60)
        g.ai.update(g, 1/60)


def kill(g, e, source=None):
    source = source or g.player
    event = apply_damage(DamageRequest(source.id, e.id, DamageType.PHYSICAL, 10000), source, e, g.rng)
    g._record_damage(event)
    return event
