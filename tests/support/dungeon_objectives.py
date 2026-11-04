"""Reusable setup and drivers for dungeon objectives tests."""
from scriptfall.game.commands import Interact
from scriptfall.game.combat.damage import DamageEvent
from scriptfall.game.skills import DamageType


def kill(game, enemy, source=0):
    enemy.hp = 0
    game._record_damage(DamageEvent(source, enemy.id, DamageType.PHYSICAL, 100, False))


def interact(game, obj):
    game.player.x, game.player.y = game.world.terrain.center(obj.cell)
    game.world.discover((game.player.x, game.player.y))
    game._command(Interact(obj.id))
