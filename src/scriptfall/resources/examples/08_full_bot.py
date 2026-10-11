"""Trusted local combat and loot example for Warrior, Ranger and Mage. Enable with F5 or --auto."""
from math import dist
from scriptfall import EquipmentSlot, ObjectView, player, world

RUN_LIMIT = 3
COMBAT_SKILLS = {
    'Warrior': ('slash', 'whirlwind'),
    'Ranger': ('basic_shot', 'multishot'),
    'Mage': ('fireball', 'frost_nova'),
}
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


def update() -> None:
    global _starting_runs, _last_enemy_position
    if not player.hp:
        return
    if world.in_town():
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
    # Equipped observations omit empty slots and include passives. Resolve this
    # example's named policy independently of where the player puts each skill.
    skills = {skill.id: skill for skill in player.skills()}
    primary_id, secondary_id = COMBAT_SKILLS.get(player.class_name, (None, None))
    primary, secondary = skills.get(primary_id), skills.get(secondary_id)
    for skill in player.unlocked_skills():
        if not player.skill_ready(skill.id):
            continue
        if skill.id == 'war_cry':
            player.cast(skill.id, target_self=True)
            return
        if skill.id == 'chain_lightning':
            if dist(player.position, enemy.position) <= skill.definition.range:
                player.cast(skill.id, enemy)
                return
        if skill.id == 'rain_of_arrows' and dist(player.position, enemy.position) <= skill.definition.range:
            player.cast(skill.id, position=enemy.position)
            return
    if primary is None or dist(player.position, enemy.position) > primary.definition.range:
        if world.in_dungeon() and not world.path_to(*enemy.position):
            dungeon_activity(item, has_space)
            return
        player.attack(enemy)  # Shared basic action pursues, even when unequipped.
        return
    if secondary and player.skill_ready(secondary.id):
        radius = secondary.definition.area_of_effect or secondary.definition.range
        if len(world.enemies_in_range(radius)) >= 2:
            if secondary.definition.targeting == 'direction':
                player.cast(secondary.id, enemy)
            else:
                player.cast(secondary.id)
            return
    if player.skill_ready(primary.id):
        player.cast(primary.id, enemy)
