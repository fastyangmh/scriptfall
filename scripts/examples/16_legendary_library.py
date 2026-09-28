"""Apply an already extracted Mage power once, through a normal town command."""
from scriptfall import player, world


def update():
    if not world.in_town():
        return
    library = {p.id for p in player.legendary_powers()}
    if 'twin_flame' not in library or player.materials()['legendary_essence'] < 1:
        return
    for item in player.inventory():
        if (item.rarity == 'Legendary' and item.item_type in ('staff', 'wand', 'focus')
                and (item.legendary_power is None or item.legendary_power.id != 'twin_flame')):
            player.apply_legendary_power(item, 'twin_flame')
            return
