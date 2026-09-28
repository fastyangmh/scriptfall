"""Example Ranger policy: favor Dexterity/speed/crit without losing attack."""
from scriptfall import player, world


def update():
    for item in player.inventory():
        slots = ('ring_1', 'ring_2') if item.item_type == 'ring' else (None,)
        for slot in slots:
            deltas = player.compare(item, slot)
            # Weights are this example's subjective policy, not engine item scores.
            benefit = deltas.get('dexterity', 0) + 10 * deltas.get('attack_speed', 0) + 100 * deltas.get('critical_chance', 0)
            if benefit > 0 and deltas.get('attack_power', 0) >= 0:
                player.equip(item, slot)
                return
    enemy = world.nearest_enemy()
    if enemy:
        player.attack(enemy)
