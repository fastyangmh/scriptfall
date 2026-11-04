"""Reusable setup and drivers for f17 themes tests."""
from scriptfall.game.commands import (EnterDungeon)
from scriptfall.game.dungeon.generation import DungeonConfig
from scriptfall.game.progression import Progression
from scriptfall.game.simulation import Simulation


def entered(theme, seed=7, objective='boss_hunt', cls='warrior', tier=3):
    g=Simulation(cls, seed, start='town',progression=Progression(20),dungeon_config=DungeonConfig(objective=objective))
    g._command(EnterDungeon(seed=seed,tier=tier,theme=theme))
    assert g.world.layout.theme==theme
    return g
