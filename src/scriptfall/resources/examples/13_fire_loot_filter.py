"""Educational filter/pickup only; combine with a combat/exploration policy."""
from scriptfall import player, world


def useful_for_fire_mage(item):
    stats = item.stats
    return (stats.get('intelligence', 0) > 0 or stats.get('fire_damage', 0) > 0
            or bool(item.legendary_power and item.legendary_power.id == 'twin_flame'))


def update():
    if len(player.inventory()) >= player.inventory_capacity:
        return
    candidates = [item for item in world.items() if useful_for_fire_mage(item)]
    for item in sorted(candidates, key=lambda i: world.distance(player.position, i)):
        if world.distance(player.position, item) <= player.pickup_range and world.is_visible(*item.position):
            player.pickup(item)
            return
        path = world.path_to(*item.position)
        if path:
            player.move_to(*path[-1])
            return
