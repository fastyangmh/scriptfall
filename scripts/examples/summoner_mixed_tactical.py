"""Level-three+ Summoner: rank-one Bolt / Guard / Spirit / Spirit Training.
Learn Spirit and Training in town and equip all four yourself (two points).
No gear or Paragon required. One guard screens two ranged spirits; focus the
lowest visible HP target to finish threats. Regroup when owner HP falls below
35%, then resume at 60%. Deaths free capacity for ordinary paid replacements.
"""
from scriptfall import player, world

_retreat = False
_last_target = None
_retry = 0
_warned = False


def update():
    global _retreat, _last_target, _retry, _warned
    if not player.hp:
        return
    required = {'spirit_bolt', 'summon_guard', 'summon_spirit', 'spirit_training'}
    if not required <= set(player.skill_slots()):
        if not _warned:
            print('Mixed policy requires level 3+ and equipped Bolt, Guard, Spirit, Training; configure in town.')
            _warned = True
        player.stop()
        return
    _warned = False
    if world.in_town() and not world.training_results().active:
        _retreat, _last_target = False, None
        return
    _retry = max(0, _retry - 1)
    minions = player.minions()
    enemies = world.enemies()
    target = min(enemies, key=lambda e: (e.hp, e.id), default=None)
    _retreat = player.hp_percent < (60 if _retreat else 35)
    if _retreat or target is None:
        # Recall instead of leaving ranged actors engaged while recovering.
        if minions and minions[0].order != 'regroup':
            player.regroup_minions()
        _last_target = None
        if _retreat:
            if player.potion_count():
                player.use_consumable()
            player.stop()
        elif world.in_dungeon():
            explore_or_return()
        return
    if len(minions) < 3 and not _retry:
        for skill, kind, desired in (('summon_guard', 'guard', 1), ('summon_spirit', 'spirit', 2)):
            if sum(m.type == kind for m in minions) < desired and player.skill_ready(skill):
                player.cast(skill)
                _retry = 10  # Back off on rejected placement too; no hidden retry.
                return
    if minions and (_last_target != target.id or minions[0].order != 'focus'):
        player.focus_minions(target)
        _last_target = target.id
    player.attack(target)


def explore_or_return():
    for door in world.doors():
        if door.state == 'closed' and world.can_interact(door):
            player.interact(door)
            return
    if world.exit_available():
        exit = world.exit()
        if world.can_interact(exit):
            world.exit_dungeon()
        else:
            path = world.path_to(*exit.position)
            if path:
                player.move_to(*path[-1])
            else:
                player.explore()
    else:
        player.explore()
