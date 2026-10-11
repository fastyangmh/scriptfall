"""Explicit town salvage policy. Edit the policy before running on valued gear."""
from scriptfall import player, world
from scriptfall.resources.loot_filter import should_keep


def update():
    if world.in_town():
        smith = next(n for n in world.town_npcs() if n.role == 'blacksmith')
        if world.distance(player.position, smith.position) > smith.interaction_range:
            player.move_to(*smith.position)
            return
        for item in player.inventory():
            if not item.protected and not should_keep(item):
                print('Salvage:', item.name, dict(player.salvage_yield(item)))
                player.salvage(item)
                return  # Await command before making a dependent decision.
