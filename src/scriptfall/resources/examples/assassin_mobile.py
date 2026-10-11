"""Level-five Assassin: explicitly enable; free Cut and normal-slot Patient Mark.
Equip Mark / Precision Strike / Measured Step / Energy Reserve in town. Basic attack uses rank-one fallback.
"""
from scriptfall import player, world


def update():
    if not player.hp or (world.in_town() and not world.training_results().active):
        return
    enemy = world.nearest_enemy()
    if enemy:
        if player.mark is None and world.distance(player.position, enemy) <= 100 and player.skill_ready('patient_mark'):
            player.cast('patient_mark', target=enemy)
        mark = player.mark
        distance = world.distance(player.position, enemy)
        if distance <= 24 and player.skill_ready('precision_strike') and (mark is None or mark.ready):
            player.cast('precision_strike', target=enemy)
        if mark and not mark.ready and distance <= 20 and player.skill_ready('measured_step'):
            x, y = player.position
            ex, ey = enemy.position
            length = max(1, distance)
            destination = (x + (x-ex)/length*30, y + (y-ey)/length*30)
            # Measured Step needs clear direct geometry, even when a walking route exists.
            if world.is_visible(*destination) and world.is_walkable(*destination):
                player.cast('measured_step', position=destination)
                return
        player.attack(enemy)
        if player.hp_percent < 40 and any(
                p.definition.id == 'health_potion' and p.ready for p in player.consumables()):
            player.use_consumable()
        return
    navigate()


def navigate():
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
