"""Level-three+ Summoner: rank-one Bolt / Guard / Spirit / Spirit Training.
Learn Spirit and Training in town and equip all four yourself (two points).
No gear or Paragon required. One guard screens two ranged spirits; focus the
lowest visible HP target to finish threats. Below 35% HP, prefer a ready potion,
reachable healing shrine or open exit; resume at 60%. Without recovery, keep
fighting/exploring. Deaths free capacity for ordinary paid replacements.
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
    if not required <= set(player.gem_board().placed_skills):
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
    if _retreat:
        if recover():
            if minions and minions[0].order != 'regroup':
                player.regroup_minions()
            _last_target = None
            return
        # There is no passive HP regeneration. With no available recovery,
        # retain combat support and continue objectives instead of waiting forever.
        _retreat = False
    if target is None:
        if minions and minions[0].order != 'regroup':
            player.regroup_minions()
        _last_target = None
        if world.in_dungeon():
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


def recover():
    if any(p.definition.id == 'health_potion' and p.ready for p in player.consumables()):
        player.use_consumable()
        player.stop()
        return True
    for shrine in world.shrines():
        if shrine.effect != 'healing' or shrine.state != 'unused':
            continue
        if world.can_interact(shrine):
            player.interact(shrine)
            return True
        path = world.path_to(*shrine.position)
        if path:
            player.move_to(*path[-1])
            return True
    if world.exit_available():
        explore_or_return()
        return True
    return False


def explore_or_return():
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
        else:
            path = world.path_to(*exit.position)
            if path:
                player.move_to(*path[-1])
            else:
                player.explore()
    else:
        player.explore()
