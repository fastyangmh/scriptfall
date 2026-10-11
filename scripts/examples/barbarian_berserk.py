"""Level-five burst build: Fury Strike / Heavy Swing / Berserk / Reckless Power.
Learn/equip the last two in town (two Skill Points); no build edits here.
Commit Fury to vulnerable Berserk windows, then generate/spend in melee.
Enable explicitly; no gear required. Combat defeat is possible.
"""
from scriptfall import player, world


def update():
    if not player.hp or (world.in_town() and not world.training_results().active):
        return
    enemy = world.nearest_enemy()
    if enemy:
        if world.distance(player.position, enemy) <= 24:
            if player.skill_ready('berserk'):
                player.cast('berserk')
            elif player.skill_ready('heavy_swing'):
                player.cast('heavy_swing', target=enemy)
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
