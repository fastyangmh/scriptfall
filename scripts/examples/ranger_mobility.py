# ranger_mobility: Slow, reposition, then attack in a primed window. Uses four manual shortcuts.
"""Public combat, build and loot strategy. Enable with F5 or --auto."""
from math import dist
from scriptfall import EquipmentSlot, ObjectView, player, world

RUN_LIMIT = 3
_starting_runs = None
_last_enemy_position = None


def equip_upgrade() -> bool:
    for item in player.inventory():
        slots = (None,)
        if item.item_type == 'ring':
            slots = (EquipmentSlot.RING_1, EquipmentSlot.RING_2)
        for slot in slots:
            changes = player.compare(item, slot)
            # This example's policy is conservative: a positive stat difference
            # with no negative differences. Scripts can choose other trade-offs.
            if changes and all(value >= 0 for value in changes.values()):
                player.equip(item, slot)
                return True
    return False


def approach(entity: ObjectView) -> bool:
    if world.can_interact(entity):
        player.interact(entity)
        return True
    path = world.path_to(*entity.position)
    if path:
        player.move_to(*path[-1])
        return True
    return False


def dungeon_activity(item, has_space: bool) -> None:
    if item and has_space:
        path = world.path_to(*item.position)
        if path:
            player.move_to(*path[-1])
            return
    objective = world.objective()
    seals = world.seals() if objective and objective.type == 'seal_breaker' else ()
    for obj in (*seals, *world.chests(), *world.shrines()):
        if obj.state == 'unused' and approach(obj):
            return
    # Doors remain explicit interactions, including when exploration approaches
    # one. Prefer adjacent doors; defer distant doors to the frontier policy.
    for door in world.doors():
        if door.state == 'closed' and dist(player.position, door.position) <= player.interaction_range:
            if approach(door):
                return
    if world.exit_available() and world.exploration_complete():
        approach(world.exit())
        return
    player.explore()


BUILD = ('basic_shot', 'binding_arrow', 'reposition', 'skirmisher')


def configure_build():
    # Only available public facts; use starters until a level-gated skill opens.
    available = {skill.id: skill for skill in player.available_skills()}
    budget = player.skill_points
    changed = False
    for slot, skill_id in enumerate(BUILD):
        skill = available[skill_id]
        if not skill.unlocked:
            continue
        if not skill.learned:
            if budget < 1:
                continue
            player.learn_skill(skill_id)
            budget -= 1
            changed = True
        if player.skill_slots()[slot] != skill_id:
            player.equip_skill(skill_id, slot)
            changed = True
    return changed


def update() -> None:
    global _starting_runs, _last_enemy_position
    if not player.hp:
        return
    dummy = world.training_dummy()
    if dummy and world.training_results().active:
        combat(dummy)
        return
    if world.in_town():
        if configure_build():
            return
        _last_enemy_position = None
        if _starting_runs is None:
            _starting_runs = world.completed_runs
        if world.completed_runs - _starting_runs >= RUN_LIMIT:
            player.stop()
        else:
            entrance = world.entrance()
            if dist(player.position, entrance.position) <= player.interaction_range:
                world.enter_dungeon(tier=max(world.available_dungeon_tiers()))
            else:
                approach(entrance)
        return
    if equip_upgrade():
        return  # Commands take effect on the next simulation tick.
    item = world.nearest_item()
    has_space = len(player.inventory()) < player.inventory_capacity
    if item and has_space and dist(player.position, item.position) <= player.pickup_range and world.is_visible(*item.position):
        player.pickup(item)
        return
    enemy = world.nearest_enemy()
    if enemy is None:
        if world.in_dungeon():
            # Finish approaching a last-seen enemy around a corner before
            # changing to loot/exploration. Only public remembered facts are used.
            if _last_enemy_position is not None:
                if dist(player.position, _last_enemy_position) > 12 and world.path_to(*_last_enemy_position):
                    player.move_to(*_last_enemy_position)
                    return
                _last_enemy_position = None
            dungeon_activity(item, has_space)
            return
        if item and has_space:
            player.move_to(*item.position)
        else:
            player.stop()
        return
    _last_enemy_position = enemy.position
    combat(enemy)


def combat(enemy):
    distance = dist(player.position, enemy.position)
    if distance <= 150 and player.skill_ready('binding_arrow') and not any(e.id == 'frost_slow' for e in enemy.effects):
        player.cast('binding_arrow', enemy)
    elif distance < 45 and player.skill_ready('reposition'):
        x,y = player.position
        dx,dy = x-enemy.position[0],y-enemy.position[1]
        length = max(1, (dx*dx+dy*dy)**.5)
        position = (x+dx/length*30,y+dy/length*30)
        if world.is_visible(*position) and world.is_walkable(*position):
            player.stop()
            player.cast('reposition', position=position)
        else:
            player.attack(enemy)
    else:
        player.attack(enemy)
