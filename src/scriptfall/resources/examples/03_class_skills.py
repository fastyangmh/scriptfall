"""Read equipped skill facts; area/direct attacks with a basic-action fallback."""
from scriptfall import player, world


def update():
    enemy = world.nearest_enemy()
    if not enemy:
        return
    # The board can hold unbound skills or passives. Readiness excludes passives.
    ready = [skill for skill in player.skills() if player.skill_ready(skill.id)]
    distance = world.distance(player.position, enemy)
    # Cones use range; nearby area skills use their radius. Reserve both for groups.
    area = next((skill for skill in ready
                 if skill.definition.targeting in ('around_player', 'direction')
                 and len(world.enemies_in_range(skill.definition.area_of_effect or skill.definition.range)) >= 2
                 and (skill.definition.targeting == 'around_player'
                      or distance <= skill.definition.range)), None)
    if area:
        if area.definition.targeting == 'direction':
            player.cast(area.id, enemy)
        else:
            player.cast(area.id)
        return
    direct = next((skill for skill in ready
                   if skill.definition.targeting == 'single'
                   and distance <= skill.definition.range), None)
    if direct:
        player.cast(direct.id, enemy)
    else:
        # Self/position skills need your own policy; the basic action pursues.
        player.attack(enemy)
