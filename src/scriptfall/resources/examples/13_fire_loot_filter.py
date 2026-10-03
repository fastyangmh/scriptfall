"""Educational filter/pickup only; combine with a combat/exploration policy."""
from scriptfall import player, world


def useful_for_fire_mage(item):
    stats = item.stats
    return (stats.get('intelligence', 0) > 0 or stats.get('fire_damage', 0) > 0
            or bool(item.legendary_power and item.legendary_power.id == 'twin_flame'))


def update():
    item = next((item for item in world.items() if useful_for_fire_mage(item)), None)
    if item and len(player.inventory()) < player.inventory_capacity:
        if world.distance(player.position, item) <= player.pickup_range and world.is_visible(*item.position):
            player.pickup(item)
        elif world.path_to(*item.position):
            player.move_to(*item.position)
