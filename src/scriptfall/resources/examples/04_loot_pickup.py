"""Filter by objective rarity/level facts; no engine-defined power score."""
from scriptfall import player, world


def update():
    if len(player.inventory()) >= player.inventory_capacity:
        return
    candidates = [i for i in world.items() if i.rarity in {'Magic', 'Rare', 'Legendary'}]
    for item in sorted(candidates, key=lambda i: world.distance(player.position, i)):
        if world.distance(player.position, item) <= player.pickup_range and world.is_visible(*item.position):
            player.pickup(item)
            return
        path = world.path_to(*item.position)
        if path:
            player.move_to(*path[-1])
            return
