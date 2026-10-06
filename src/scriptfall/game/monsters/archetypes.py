"""F18 bounded tactics on the existing AI, navigation and effect primitives."""
from dataclasses import replace
from math import dist
from random import Random
from scriptfall.game.combat.effects import StatusEffect

IDS = ('bone_skirmisher', 'ossuary_brute', 'cinder_hexer', 'crypt_keeper')
# Ticket weights out of ten; remaining tickets preserve the original member.
WEIGHTS = {'ashen_catacombs': (1, 1, 1, 1), 'infernal_crypt': (1, 1, 2, 1),
           'winding_ossuary': (2, 1, 1, 2), 'ember_halls': (1, 2, 2, 1)}
SUPPORT_RADIUS = 64
SUPPORT_CAP = 4


def compose(layout):
    """Replace at most one slot per nonintro room; preserve all other RNG draws.

    Eligible slot includes elites; counts/positions/stats/affixes are unchanged.
    Existing special rooms are retained verbatim. One old ordinary remains.
    """
    rng = Random(layout.seed ^ 0xF180 ^ (layout.tier << 16))
    rooms = [r.id for r in layout.rooms if r.id not in (layout.start_room, layout.boss_room)]
    # Density additions follow the original boss in placement order. Restrict
    # choice to original encounter slots so enabling density preserves their IDs.
    boundary = next(i for i, m in enumerate(layout.monsters) if m.room_id == layout.boss_room)
    replacements = {}
    tickets = tuple(id for id, weight in zip(IDS, WEIGHTS[layout.theme]) for _ in range(weight))
    for room in rooms[1:]:
        members = [i for i, m in enumerate(layout.monsters) if m.room_id == room and i < boundary]
        if any(layout.monsters[i].monster_id in ('crypt_mauler', 'ember_cantor') for i in members):
            continue
        draw = rng.randrange(10)
        if draw < len(tickets):
            kind = tickets[draw]
            legal = [i for i in members if kind != 'bone_skirmisher' or 'teleporting' not in (layout.monsters[i].elite_modifiers or tuple(layout.monsters[i].elite.split('+')))]
            replacements[rng.choice(legal)] = kind
    return replace(layout, monsters=tuple(replace(m, monster_id=replacements[i]) if i in replacements else m
                                          for i, m in enumerate(layout.monsters)))


def clear_support(game, source=None):
    for ally in game.enemies:
        ally.effects[:] = [e for e in ally.effects if not (e.id == 'keeper_cover' and
                              (source is None or e.source == source))]


def prune_support(ai, game, owned):
    # Visit only registered recipients (at most four per source), using the
    # existing AI roster index. No per-Keeper per-frame world/effect scan.
    terrain = game.world.terrain
    for source_id, recipients in tuple(ai.supported.items()):
        source = owned.get(source_id)
        for recipient in tuple(recipients):
            ally = owned.get(recipient)
            if ally is None:
                recipients.discard(recipient)
                continue
            valid = (source is not None and source.hp > 0 and ally.hp > 0
                     and source.distance(ally) <= SUPPORT_RADIUS
                     and terrain.line_clear(terrain.cell(source.x, source.y), terrain.cell(ally.x, ally.y), game.world.closed_doors))
            if not valid:
                ally.effects[:] = [e for e in ally.effects if not (e.id == 'keeper_cover' and e.source == source_id)]
            if not any(e.id == 'keeper_cover' and e.source == source_id for e in ally.effects):
                recipients.discard(recipient)
        if not recipients:
            ai.supported.pop(source_id, None)


def update_archetype(ai, game, enemy, brain, definition, target, dt, clear, distance):
    from scriptfall.game.monsters.ai import GroundEffect, SLAM_WARNING
    from scriptfall.game.monsters.elite import on_hit
    terrain = game.world.terrain
    perceived = clear and distance <= enemy.detection_range
    brain.special_cooldown = max(0, brain.special_cooldown - dt)
    brain.tactical_cooldown = max(0, brain.tactical_cooldown - dt)
    if definition.archetype == 'brute':
        if brain.special_position is not None:
            brain.special_remaining = max(0, brain.special_remaining - dt)
            if brain.special_remaining <= 1e-9:
                origin = brain.special_position
                brain.special_position = None
                brain.special_cooldown = 5
                brain.tactical_remaining = .6
                brain.state = 'recovery'
                for victim in (game.player, *(m.actor for m in tuple(game.minions.owned))):
                    if enemy.hp <= 0:
                        break
                    if victim.hp > 0 and dist(origin, (victim.x, victim.y)) <= enemy.reach and terrain.line_clear(terrain.cell(*origin), terrain.cell(victim.x, victim.y), game.world.closed_doors):
                        on_hit(game, enemy, game.enemy_damage(enemy, enemy.damage_type, 2, target=victim), victim)
            return
        if brain.tactical_remaining > 1e-9:
            brain.tactical_remaining = max(0, brain.tactical_remaining - dt)
            return
        if brain.special_cooldown <= 1e-9 and perceived and distance <= enemy.reach:
            brain.special_position = enemy.x, enemy.y
            brain.special_remaining = SLAM_WARNING
            brain.state = 'preparing'
            game.navigator.clear(enemy.id)
            return
    elif definition.archetype == 'hexer':
        # Shares the per-source one-zone cap with Arcane Zone. Whichever is
        # scheduled first owns the slot; no hidden extra zone is allocated.
        if brain.special_cooldown <= 1e-9 and perceived and enemy.id not in ai.ground_effects:
            position = target.x, target.y
            if game.world.visible((enemy.x, enemy.y), position) and terrain.can_stand(*position, game.world.closed_doors):
                ai.ground_effects[enemy.id] = GroundEffect(enemy, position, 'HEX WARNING', active=3, radius=20)
                brain.special_cooldown = 6 if 'restless_ground' in game.world.mutator_ids else 8
    elif definition.archetype == 'keeper':
        brain.support_timer = max(0, brain.support_timer - dt)
        if brain.support_timer <= 1e-9:
            brain.support_timer = .25
            # Cadenced query; only four recipients. Shared ID never stacks.
            allies = sorted((a for a in game.enemies if a.hp > 0 and a.id != enemy.id and not a.is_boss
                            and a.monster_id != 'crypt_keeper' and enemy.distance(a) <= SUPPORT_RADIUS
                            and terrain.line_clear(terrain.cell(enemy.x, enemy.y), terrain.cell(a.x, a.y), game.world.closed_doors)),
                            key=lambda a: (enemy.distance(a), a.id))[:SUPPORT_CAP]
            selected = {a.id for a in allies}
            for previous in ai.supported.get(enemy.id, set()) - selected:
                ally = next((a for a in game.enemies if a.id == previous), None)
                if ally is not None:
                    ally.effects[:] = [e for e in ally.effects if not (e.id == 'keeper_cover' and e.source == enemy.id)]
            ai.supported[enemy.id] = set()
            for ally in allies:
                current = next((e for e in ally.effects if e.id == 'keeper_cover'), None)
                if current is None:
                    ally.effects.append(StatusEffect('keeper_cover', .5, enemy.id, .5, 1))
                elif current.source == enemy.id:
                    current.remaining = .5
                if current is None or current.source == enemy.id:
                    ai.supported[enemy.id].add(ally.id)
    if not perceived:
        brain.tactical_goal = None
        brain.state = 'return'
        game.navigator.advance(enemy, brain.home, dt, game.world, game._move)
        return
    if definition.archetype == 'skirmisher':
        if brain.tactical_goal is not None:
            brain.tactical_remaining = max(0, brain.tactical_remaining - dt)
            if brain.tactical_remaining > 1e-9 and dist((enemy.x, enemy.y), brain.tactical_goal) > 1:
                brain.state = 'reposition'
                # A failed destination stays fixed for at most .75 seconds;
                # Navigator retains its .25s retry. No alternate-goal spin.
                game.navigator.advance(enemy, brain.tactical_goal, dt, game.world, game._move)
            else:
                brain.tactical_goal = None
                game.navigator.clear(enemy.id)
        elif brain.tactical_cooldown <= 1e-9 and brain.tactical_ready:
            brain.tactical_ready = False
            origin = terrain.cell(enemy.x, enemy.y)
            candidates = []
            for dx, dy in ((-1, 0), (0, -1), (0, 1), (1, 0)):
                point = terrain.center((origin[0] + dx, origin[1] + dy))
                if terrain.can_stand(*point, game.world.closed_doors) and terrain.line_clear(origin, terrain.cell(*point), game.world.closed_doors) and dist(point, (target.x, target.y)) <= enemy.reach:
                    candidates.append(point)
            brain.tactical_cooldown = 4
            if candidates:
                brain.tactical_goal = max(candidates, key=lambda p: (dist(p, (target.x, target.y)), p))
                brain.tactical_remaining = .75
    if 'teleporting' in enemy.elite_modifiers:
        # The retained legacy affix remains unchanged for its legal archetypes.
        # Brute preparation/recovery returns above, so its committed origin stays fixed.
        brain.reposition_timer -= dt
        if brain.reposition_timer <= 1e-9:
            ai.reposition(game, enemy)
            brain.reposition_timer = 4
            distance = enemy.distance(target)
            clear = terrain.line_clear(terrain.cell(enemy.x, enemy.y), terrain.cell(target.x, target.y), game.world.closed_doors)
    if brain.tactical_goal is None:
        approach_range = definition.preferred_distance if definition.ranged else enemy.reach
        if distance > approach_range:
            brain.state = 'chase'
            game.navigator.advance(enemy, (target.x, target.y), dt, game.world, game._move, chase=True)
        else:
            brain.state = 'attack'
    if clear and enemy.distance(target) <= enemy.reach:
        ready = enemy.cooldown <= 1e-9
        game._enemy_attack(enemy, target)
        if ready and enemy.cooldown > 0 and definition.archetype == 'skirmisher':
            brain.tactical_ready = True
