"""Navigation lesson; enemies interrupt exploration, so add combat to continue."""
from scriptfall import player, world


def update():
    if world.in_town():
        entrance = world.entrance()
        if entrance and world.can_interact(entrance):
            world.enter_dungeon(tier=max(world.available_dungeon_tiers()))
        elif entrance:
            player.move_to(*entrance.position)
        return
    for door in world.doors():
        if door.state == 'closed' and world.can_interact(door):
            player.interact(door)
            return
    portal = world.exit()
    if portal and portal.state == 'active' and world.exploration_complete():
        if world.can_interact(portal):
            world.exit_dungeon()
        else:
            player.move_to(*portal.position)
        return
    player.explore()
