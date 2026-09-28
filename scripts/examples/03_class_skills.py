"""Read skill facts; make your own targeting/resource policy."""
from scriptfall import player, world


def update():
    enemy = world.nearest_enemy()
    if not enemy:
        return
    primary, secondary = player.skills()[:2]
    distance = world.distance(player.position, enemy)
    if player.skill_ready(secondary.id) and len(world.enemies_in_range(secondary.definition.area_of_effect)) >= 2:
        if secondary.definition.targeting == 'direction':
            player.cast(secondary.id, enemy)
        else:
            player.cast(secondary.id)
    elif distance <= primary.definition.range and player.skill_ready(primary.id):
        player.cast(primary.id, enemy)
    else:
        player.attack(enemy)
