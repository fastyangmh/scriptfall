"""Level-one Summoner: equip Spirit Bolt / Summon Guard in any two slots.
No gear, allocations, Paragon or purchases required. Does not change your build.
Enable in a dungeon or active training session. Orders keep two guards together.
"""
from scriptfall import player, world

_last_target = None
_retry = 0
_warned = False


def update():
    global _last_target, _retry, _warned
    if not player.hp:
        return
    if not {'spirit_bolt', 'summon_guard'} <= set(player.gem_board().placed_skills):
        if not _warned:
            print('Starter requires equipped Spirit Bolt and Summon Guard; configure in town.')
            _warned = True
        player.stop()
        return
    _warned = False
    if world.in_town() and not world.training_results().active:
        _last_target = None
        return
    _retry = max(0, _retry - 1)
    target = world.nearest_enemy()
    minions = player.minions()
    if target:
        # Readiness covers Mana/cooldown; count covers the cap. Placement can
        # still reject safely: wait ten callbacks before another attempt.
        if len(minions) < 2 and not _retry and player.skill_ready('summon_guard'):
            player.cast('summon_guard')
            _retry = 10
            return
        if minions and (target.id != _last_target or minions[0].order != 'focus'):
            player.focus_minions(target)
            _last_target = target.id
        player.attack(target)
    else:
        # Regroup once after combat; regroup suppresses attacks until next focus.
        if minions and minions[0].order != 'regroup':
            player.regroup_minions()
        _last_target = None
        if world.in_dungeon():
            explore_or_return()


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
