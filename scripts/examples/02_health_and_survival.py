"""Example threshold policy. There are no potions; healing shrines are real objects."""
from scriptfall import player, world


def update():
    if player.hp_percent < 30:
        healing = [s for s in world.shrines() if s.effect == 'healing' and s.state == 'unused']
        shrine = min(healing, key=lambda s: world.distance(player.position, s), default=None)
        if shrine:
            if world.can_interact(shrine):
                player.interact(shrine)
            else:
                path = world.path_to(*shrine.position)
                if path:
                    player.move_to(*path[-1])
            return
        print('Low HP; no discovered healing shrine. Add your retreat policy!')
    enemy = world.nearest_enemy()
    if enemy:
        player.attack(enemy)
