"""Example Warrior trade-offs, authored as player code; not an optimal build."""
from scriptfall import player, world


def update():
    for item in player.inventory():
        slots = ('ring_1', 'ring_2') if item.item_type == 'ring' else (None,)
        for slot in slots:
            deltas = player.compare(item, slot)
            if (deltas.get('strength', 0) + deltas.get('attack_power', 0) + deltas.get('armor', 0) > 0
                    and deltas.get('max_health', 0) >= 0 and deltas.get('armor', 0) >= 0):
                player.equip(item, slot)
                return
    enemy = world.nearest_enemy()
    if enemy:
        player.attack(enemy)
