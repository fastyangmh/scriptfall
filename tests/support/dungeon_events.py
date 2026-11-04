"""Reusable setup and drivers for dungeon events tests."""
from scriptfall.game.commands import ChooseDungeonEvent, EnterDungeon
from scriptfall.game.dungeon.events import DUNGEON_EVENTS
from scriptfall.game.simulation import Simulation


def event_game(effect='blood_altar', seed=123):
    game = Simulation(start='town', seed=seed)
    game.commands.submit(EnterDungeon(seed=seed))
    game.tick()
    obj = next(o for o in game.world.objects.values() if o.kind == 'event')
    obj.effect = effect
    obj.name = DUNGEON_EVENTS[effect].name
    game.enemies.clear()
    game.player.x, game.player.y = game.world.terrain.center(obj.cell)
    game.world.discovered.add(obj.cell)
    game.world.changed()
    return game, obj


def decide(game, obj, choice):
    # Exercise authoritative world routing without advancing buff/combat time.
    game._command(ChooseDungeonEvent(obj.id, choice))
