"""Explicit town salvage policy. Edit the policy before running on valued gear."""
from scriptfall import player, world
from scripts.loot_filter import should_keep


def update():
    if world.in_town():
        for item in player.inventory():
            if not should_keep(item):
                print('Salvage:', item.name, dict(player.salvage_yield(item)))
                player.salvage(item)
                return  # Await command before making a dependent decision.
