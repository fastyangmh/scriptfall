"""Example Mage policy: favor Intelligence/attack/resource and preserve health."""
from scriptfall import player, world


def update():
    for item in player.inventory():
        slots = ('ring_1', 'ring_2') if item.item_type == 'ring' else (None,)
        for slot in slots:
            deltas = player.compare(item, slot)
            benefit = deltas.get('intelligence', 0) + deltas.get('attack_power', 0) + 0.2 * deltas.get('max_resource', 0)
            if benefit > 0 and deltas.get('max_health', 0) >= 0:
                player.equip(item, slot)
                return
    enemy = world.nearest_enemy()
    if enemy:
        player.attack(enemy)
