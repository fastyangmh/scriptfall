"""Level-five Resolve spender: Knight Strike / Judgment / Sanctuary / Resolve
Discipline equipped. Strength or Intelligence allocations are optional.
Hold Sanctuary for close combat, spend Resolve on Judgment. No build edits.
Load into the editor, then explicitly enable using the normal runtime controls.
"""
from scriptfall import player, world


def update():
    if not player.hp or (world.in_town() and not world.training_results().active):
        return
    enemy = world.nearest_enemy()
    if enemy:
        distance = world.distance(player.position, enemy)
        if distance <= 26:
            if player.skill_ready('sanctuary') and not any(e.id == 'sanctuary' for e in player.effects()):
                player.cast('sanctuary')
            elif player.skill_ready('judgment'):
                player.cast('judgment', target=enemy)
        player.attack(enemy)
        if player.hp_percent < 40 and any(
                p.definition.id == 'health_potion' and p.ready for p in player.consumables()):
            player.use_consumable()
        return
    for seal in world.seals():
        if seal.state != 'unused':
            continue
        if world.can_interact(seal):
            player.interact(seal)
            return
        path = world.path_to(*seal.position)
        if path:
            player.move_to(*path[-1])
            return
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
