"""Reusable setup and drivers for return to town tests."""
from scriptfall.game.commands import (
    EnterDungeon,
)
from scriptfall.game.dungeon.generation import DungeonConfig
from scriptfall.game.progression import Progression
from scriptfall.game.simulation import Simulation


def entered(*, objective='boss_hunt', class_id='warrior', challenge=False):
    game = Simulation(class_id, start='town', progression=Progression(40 if challenge else 1),
                      dungeon_config=DungeonConfig(objective=objective))
    if challenge:
        game.world.normal_completed.add(7)
    game.commands.submit(EnterDungeon(seed=2, tier=7 if challenge else 1, challenge=int(challenge)))
    game.tick()
    assert game.world.kind == 'dungeon'
    return game
