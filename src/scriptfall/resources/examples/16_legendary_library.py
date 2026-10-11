"""Apply extracted Twin Flame to eligible carried Mage gear, one item per callback."""
from scriptfall import player, world


def update():
    if not world.in_town():
        return
    smith = next(n for n in world.town_npcs() if n.role == 'blacksmith')
    if world.distance(player.position, smith.position) > smith.interaction_range:
        player.move_to(*smith.position)
        return
    library = {p.id for p in player.legendary_powers()}
    if 'twin_flame' not in library or player.materials()['legendary_essence'] < 1:
        return
    for item in player.inventory():
        if (item.rarity == 'Legendary' and item.item_type in ('staff', 'wand', 'focus')
                and (item.legendary_power is None or item.legendary_power.id != 'twin_flame')):
            player.apply_legendary_power(item, 'twin_flame')
            return
