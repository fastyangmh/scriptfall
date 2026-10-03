"""A sequence cursor consumes retained events once, including same-tick events."""
from scriptfall import events, player, world

last_id = 0


def update():
    global last_id
    for event in events.after(last_id):
        last_id = event.id
        if event.type == 'item_dropped':
            print('Discovered loot:', event.item.name, event.item.rarity)
        elif event.type == 'level_up':
            print('Reached level', event.data['level'])
    enemy = world.nearest_enemy()
    if enemy:
        player.attack(enemy)
