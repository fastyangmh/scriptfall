"""A visible target attack pursues until the basic action is in range."""
from scriptfall import player, world


def update():
    enemy = world.nearest_enemy()
    if enemy:
        player.attack(enemy)
