"""Level-one Knight: Knight Strike / Shield Guard equipped. No build edits.
Guard toward the nearest visible threat; attack normally between windows.
Load into the editor, then explicitly enable using the normal runtime controls.
"""
from scriptfall import player, world


def update():
    if not player.hp or (world.in_town() and not world.training_results().active):
        return
    enemy = world.nearest_enemy()
    if enemy:
        if world.distance(player.position, enemy) <= 35 and player.skill_ready('shield_guard'):
            player.cast('shield_guard', target=enemy)
        player.attack(enemy)
        if player.hp_percent < 40 and player.potion_count():
            player.use_consumable()
        return
    navigate()


def navigate():
    for door in world.doors():
        if door.state == 'closed' and world.can_interact(door):
            player.interact(door)
            return
    if world.exit_available():
        exit = world.exit()
        if world.can_interact(exit):
            world.exit_dungeon()
        elif world.path_to(*exit.position):
            player.move_to(*exit.position)
        else:
            player.explore()
    else:
        player.explore()
