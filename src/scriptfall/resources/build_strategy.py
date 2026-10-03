"""Player-authored build policies layered over example 08's navigation/loot loop.

These weights express preferences, not an engine recommendation. Modify them.
All reads/actions use the public API; the helper has no simulation access.
"""
from pathlib import Path
import runpy
from scriptfall import player, world, events


POLICIES = {
    'whirlwind': ({'attack_power': 2, 'physical_damage': 50, 'attack_speed': 40,
        'resource_regeneration': 5, 'cooldown_reduction': 40},
        {'whirlwind_echo', 'battle_cry'}),
    'tank': ({'armor': 2, 'max_health': .5, 'fire_resistance': 1, 'cold_resistance': 1},
        {'iron_fortress', 'battle_cry'}),
    'crit': ({'critical_chance': 500, 'critical_damage': 60, 'attack_speed': 60, 'dexterity': 1},
        {'splitting_arrows', 'shadow_step'}),
    'arrows': ({'physical_damage': 60, 'cooldown_reduction': 80, 'resource_regeneration': 8},
        {'endless_volley', 'storm_of_arrows'}),
    'fire': ({'intelligence': 2, 'fire_damage': 80, 'resource_regeneration': 8, 'attack_speed': 40},
        {'twin_flame', 'arcane_momentum'}),
    'frost': ({'cold_damage': 80, 'cooldown_reduction': 80, 'armor': 1, 'resource_regeneration': 8},
        {'frozen_heart', 'chain_reaction'}),
}


def make_update(style):
    bot = runpy.run_path(str(Path(__file__).parent / 'examples' / '08_full_bot.py'))
    # run_path returns a copy; obtain the actual functions' shared globals.
    bot = bot['update'].__globals__
    weights, desired = POLICIES[style]
    seen = set()
    hit_seen = set()
    last_event = 0

    def equip():
        gear = player.equipment()
        for item in player.inventory():
            slots = ('ring_1', 'ring_2') if item.item_type == 'ring' else (str(item.slot),)
            for slot in slots:
                changes = player.compare(item, slot)
                old = gear[slot]
                new_power = bool(item.legendary_power and item.legendary_power.id in desired)
                old_power = bool(old and old.legendary_power and old.legendary_power.id in desired)
                preference = sum(value * weights.get(stat, .15) for stat, value in changes.items())
                preference += 80 * (new_power - old_power)
                if preference > 1e-6:
                    player.equip(item, slot)
                    return True
        return False

    bot['equip_upgrade'] = equip

    def update():
        nonlocal last_event
        for event in events.after(last_event):
            last_event = event.id
            power = event.data.get('legendary_power_id')
            if power and power not in hit_seen:
                print('Power hit:', power)
                hit_seen.add(power)
        powers = {item.legendary_power.id for item in player.equipment().values()
                  if item and item.legendary_power}
        for id in sorted(powers - seen):
            print('Build power:', id)
            seen.add(id)
        if world.in_town():
            bot['update']()
            return
        # Dodge only visible ground warnings through known terrain and movement.
        for hazard in world.hazards():
            if world.distance(player.position, hazard.position) <= hazard.radius + 6:
                x, y = hazard.position
                step = hazard.radius + 16
                paths = [path for dx, dy in ((-step, 0), (step, 0), (0, -step), (0, step))
                         if world.is_walkable(x + dx, y + dy)
                         and (path := world.path_to(x + dx, y + dy))]
                if paths:
                    player.move_to(*min(paths, key=lambda path: (len(path), path))[-1])
                    return
        # Gear and nearby pickup decisions happen before combat, as in example 08.
        if equip():
            return
        item = world.nearest_item()
        if (item and len(player.inventory()) < player.inventory_capacity
                and world.distance(player.position, item) <= player.pickup_range
                and world.is_visible(*item.position)):
            player.pickup(item)
            return
        enemy = world.nearest_enemy()
        if not enemy:
            bot['update']()
            return
        bot['_last_enemy_position'] = enemy.position
        skills = {skill.id: skill for skill in player.skills()}
        distance = world.distance(player.position, enemy)
        preferred = {'whirlwind': 'whirlwind', 'tank': 'war_cry', 'crit': 'basic_shot',
                     'arrows': 'rain_of_arrows', 'fire': 'fireball', 'frost': 'frost_nova'}[style]
        skill = skills.get(preferred)
        if skill and player.skill_ready(preferred):
            definition = skill.definition
            if definition.targeting == 'self':
                player.cast(preferred, target_self=True)
                return
            if definition.targeting == 'around_player' and distance <= definition.area_of_effect:
                player.cast(preferred)
                return
            if distance <= definition.range:
                if definition.targeting == 'position':
                    player.cast(preferred, position=enemy.position)
                else:
                    player.cast(preferred, enemy)
                return
        if style == 'arrows' and player.skill_ready('multishot') and distance <= skills['multishot'].definition.range:
            player.cast('multishot', direction=(enemy.position[0] - player.position[0], enemy.position[1] - player.position[1]))
            return
        if style == 'frost' and player.skill_ready('chain_lightning') and distance <= skills['chain_lightning'].definition.range:
            player.cast('chain_lightning', enemy)
            return
        # The basic action handles ordinary pursuit, cooldown and resource checks.
        player.attack(enemy)

    return update
