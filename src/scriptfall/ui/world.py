"""Pixel world rendering and fog-safe minimap from detached views."""
import pygame
from dataclasses import dataclass
from math import cos, sin
from scriptfall.game.dungeon.maps import Tile
from scriptfall.game.models import Snapshot
from scriptfall.ui.items import draw_ground_loot
from scriptfall.ui.bindings import KEYMAP
from scriptfall.game.dungeon.themes import DEFAULT_THEME, DUNGEON_THEMES

VIEWPORT = (360, 210)
ROLE_LABELS = {'bone_skirmisher': 'SKIRMISHER', 'ossuary_brute': 'BRUTE',
               'cinder_hexer': 'HEXER', 'crypt_keeper': 'KEEPER',
               'crypt_mauler': 'MAULER', 'ember_cantor': 'CANTOR'}
COMBAT_STATUS_LABELS = {
    'warden_warning': 'WARDEN ARMING', 'warden_active': 'WARDEN GUARD',
    'pursuer_warning': 'PURSUER WINDUP', 'pursuer_active': 'PURSUER RUSH',
    'boss_transition': 'PHASE CHANGE', 'boss_phase_2': 'PHASE 2',
    'ember_chant': 'CHANT', 'ember_haste': 'HASTE', 'keeper_cover': 'GUARDED',
}


def combat_status_label(entity):
    """Short names for visible authoritative states, ordered before role names."""
    effects = {effect.id for effect in entity.effects if effect.remaining > 0}
    if 'boss_transition' in effects:
        effects.discard('boss_phase_2')
    return ' / '.join(label for key, label in COMBAT_STATUS_LABELS.items() if key in effects)


def draw_combat_cues(surface, entity, x, y):
    """Persistent shape cues remain visible when crowded text cannot be placed."""
    effects = {effect.id for effect in entity.effects if effect.remaining > 0}
    if effects & {'warden_warning', 'warden_active'}:
        color = (255, 211, 147) if 'warden_warning' in effects else (110, 190, 255)
        points = [(x-12, y-21), (x+12, y-21), (x+11, y-8), (x, y+3), (x-11, y-8)]
        pygame.draw.polygon(surface, color, points, 1)
        if 'warden_active' in effects:
            pygame.draw.line(surface, color, (x-8, y-17), (x+8, y-17), 2)
    if effects & {'pursuer_warning', 'pursuer_active'}:
        color = (255, 211, 147) if 'pursuer_warning' in effects else (245, 195, 95)
        for side in (-1, 1):
            for step in range(2 if 'pursuer_active' in effects else 1):
                edge = x + side*(13+step*4)
                pygame.draw.lines(surface, color, False, ((edge, y-16), (edge+side*3, y-11), (edge, y-6)), 1)
    if 'boss_transition' in effects:
        pygame.draw.circle(surface, (255, 211, 147), (x, y-10), 18, 1)
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            pygame.draw.line(surface, (255, 211, 147), (x+dx*15, y-10+dy*15),
                             (x+dx*21, y-10+dy*21), 2)
    if 'ember_chant' in effects:
        for radius in (11, 15):
            pygame.draw.arc(surface, (255, 189, 87), (x-radius, y-12-radius, radius*2, radius*2), .2, 2.9, 1)
    if 'ember_haste' in effects:
        for step in range(3):
            pygame.draw.line(surface, (255, 189, 87), (x-13-step, y-5-step*3), (x-8, y-5-step*3))


def draw_world(surface: pygame.Surface, state: Snapshot, font: pygame.font.Font, presentation=None,
               *, overlays: bool = True, labels: bool = True) -> None:
    """Draw the pixel scene, optionally retaining the legacy HUD and labels.

    Native-resolution hosts disable both text layers before enlarging this scene
    and call ``draw_world_labels`` on the final canvas. Spatial combat markers
    remain part of the scene regardless of either option.
    """
    from scriptfall.ui.presentation import Presentation, ELITE_COLORS
    if presentation is None:
        presentation = Presentation(audio=False)
        presentation.update(state)
    ox, oy = presentation.offset
    assets = presentation.assets
    old_clip = surface.get_clip()
    surface.set_clip((0, 0, *VIEWPORT))
    surface.fill((12, 13, 20), (0, 0, *VIEWPORT))
    view = state.map_view
    theme = DUNGEON_THEMES[state.dungeon_theme or DEFAULT_THEME].asset_theme
    if view is None:
        for y in range(0, state.height, 16):
            for x in range(0, state.width, 16):
                surface.blit(assets.sprite(f'{theme}_floor_{tile_variant(x // 16, y // 16)}'), (x - ox, y - oy))
    else:
        size = view.tile_size
        for y in range(max(0, oy // size), min(view.height, (oy + VIEWPORT[1]) // size + 1)):
            for x in range(max(0, ox // size), min(view.width, (ox + VIEWPORT[0]) // size + 1)):
                tile = view.tiles[y][x]
                if tile is None:
                    continue
                kind = 'wall' if tile == Tile.WALL else 'floor'
                surface.blit(assets.sprite(f'{theme}_{kind}_{tile_variant(x, y)}'), (x * size - ox, y * size - oy))
    for obj in state.objects:
        x, y = round(obj.position[0] - ox), round(obj.position[1] - oy)
        key = ('door_open' if obj.state == 'open' else 'door_closed') if obj.kind == 'door' else (
            'chest_open' if obj.state in ('open', 'used') else 'chest_closed') if obj.kind == 'chest' else (
            'shrine_used' if obj.state == 'used' else 'shrine_' + obj.effect) if obj.kind == 'shrine' else (
            'portal_active' if obj.state == 'active' else 'portal_locked')
        if obj.kind == 'event':
            color = (110, 100, 110) if obj.state in ('used', 'completed', 'failed', 'expired') else (220, 140, 210)
            pygame.draw.polygon(surface, color, ((x, y-18), (x+7, y-8), (x, y), (x-7, y-8)), 2)
            if labels:
                surface.blit(font.render('!' if obj.state in ('unused', 'available') else '*', False, color), (x-2, y-12))
        elif obj.kind == 'seal':
            color = (100, 100, 120) if obj.state == 'used' else (110, 210, 240)
            pygame.draw.circle(surface, color, (x, y-8), 7, 2)
            if labels:
                surface.blit(font.render('SEAL', False, color), (x-10, y+7))
        elif obj.kind == 'npc' and obj.effect == 'stash':
            surface.blit(assets.sprite('chest_closed'), (x-8, y-18))
        elif obj.kind == 'npc':
            pygame.draw.rect(surface, (208, 175, 99), (x - 5, y - 13, 10, 14))
        else:
            surface.blit(assets.sprite(key), (x - 8, y - 18))
        if labels and obj.kind == 'npc':
            name = {'forge': 'Blacksmith', 'merchant': 'Merchant',
                    'stash': 'Stash', 'training': 'Training'}.get(obj.effect, obj.name)
            label = font.render(name, False, (231, 202, 145))
            surface.blit(label, (x - label.get_width() // 2, y + 4))
        if obj.kind in ('entrance', 'exit') and obj.state == 'active':
            radius = 4 + (state.tick // 8) % 3
            pygame.draw.ellipse(surface, (121, 225, 216), (x - radius, y - 14, radius * 2, 10), 1)
        if labels and obj.kind in ('entrance', 'exit'):
            surface.blit(font.render('EXIT' if obj.kind == 'exit' else 'ENTER', False,
                (142, 216, 200) if obj.state == 'active' else (131, 115, 143)), (x - 10, y + 7))
    for hazard in state.hazards:
        pos = round(hazard.position[0] - ox), round(hazard.position[1] - oy)
        radius = round(hazard.radius)
        pygame.draw.circle(surface, (247, 159, 77), pos, radius, 2)
        pygame.draw.circle(surface, (150, 67, 46), pos, max(1, round(radius * (1 - hazard.remaining / hazard.duration))), 1)
        pygame.draw.line(surface, (247, 159, 77), (pos[0] - 4, pos[1]), (pos[0] + 4, pos[1]))
        pygame.draw.line(surface, (247, 159, 77), (pos[0], pos[1] - 4), (pos[0], pos[1] + 4))
        if labels:
            surface.blit(font.render(hazard.label, False, (255, 211, 147)), (pos[0] - 12, pos[1] - 5))
    for minion in state.minions:
        if minion.position is None:
            continue
        x, y = round(minion.position[0] - ox), round(minion.position[1] - oy)
        color = (125, 221, 171) if minion.type == 'guard' else (153, 179, 255)
        pygame.draw.polygon(surface, color, ((x, y-15), (x-5, y-5), (x, y), (x+5, y-5)))
        pygame.draw.rect(surface, (28, 48, 44), (x-7, y-20, 14, 2))
        pygame.draw.rect(surface, color, (x-7, y-20, round(14*minion.hp/minion.max_hp), 2))
    if overlays and state.class_id == 'summoner':
        guards = sum(m.type == 'guard' for m in state.minions)
        surface.blit(font.render(f'Minions {len(state.minions)}/3 G {guards}/2 S {len(state.minions)-guards}/2 {state.minion_order}', False, (153, 221, 196)), (8, 8))
        surface.blit(font.render(KEYMAP.hint('{focus_minions}: focus target / {regroup_minions}: regroup'), False, (153, 221, 196)), (8, 20))
        rejection = next((e for e in reversed(state.events) if e.type in ('skill_rejected', 'minion_order_rejected') and state.tick-e.tick<180), None)
        if rejection:
            surface.blit(font.render(str(rejection.data['message'])[:55], False, (255, 189, 130)), (8, 32))
    if state.class_id == 'assassin':
        mark = state.mark
        if overlays:
            label = ('Mark preparing %.1fs' % mark.preparation_remaining if mark and not mark.ready else
                     'Mark ready %.1fs (+%.0f%%)' % (mark.ready_remaining, mark.bonus*100) if mark else 'Mark: none')
            surface.blit(font.render(label, False, (220, 180, 240)), (8, 8))
        if mark and mark.target_id is not None:
            target = next((e for e in state.enemies if e.id == mark.target_id), None)
            if target:
                pygame.draw.circle(surface, (220, 180, 240), (round(target.position[0]-ox), round(target.position[1]-oy)), 13, 1)
        feedback = next((e for e in reversed(state.events) if e.type in ('skill_rejected', 'mark_expired', 'mark_consumed') and state.tick-e.tick<180), None)
        if overlays and feedback:
            surface.blit(font.render(str(feedback.data.get('message', feedback.type))[:55], False, (255, 189, 130)), (8, 20))
    if overlays and state.class_id == 'barbarian':
        burst = next(s for s in state.skill_catalog if s.id == 'berserk')
        text = (f'Berserk {burst.active_remaining:.1f}s AP +25% / incoming +20%' if burst.active_remaining else
                f'Berserk recovery {burst.recovery_remaining:.1f}s' if burst.recovery_remaining else 'Berserk ready' if burst.learned and burst.equipped and burst.unlocked and burst.effective_resource_cost is not None and state.resource >= burst.effective_resource_cost else 'Berserk: inspect Skills requirements')
        surface.blit(font.render(text, False, (238, 153, 110)), (8, 8))
        rejection = next((e for e in reversed(state.events) if e.type == 'skill_rejected' and state.tick-e.tick<180), None)
        if rejection:
            surface.blit(font.render(str(rejection.data['message'])[:55], False, (255, 189, 130)), (8, 20))
    if state.class_id == 'knight':
        from math import atan2, acos
        guard = next((e for e in state.player.effects if e.id == 'shield_guard'), None)
        zone = next((e for e in state.player.effects if e.id == 'sanctuary'), None)
        if overlays:
            readiness = next((s.remaining_cooldown for s in state.skill_catalog if s.id == 'shield_guard'), 0)
            surface.blit(font.render(f'Guard {guard.remaining:.1f}s' if guard else f'Guard PHYS 120deg CD {readiness:.1f}s', False, (119, 211, 224)), (8, 8))
        if guard:
            angle = atan2(guard.direction[1], guard.direction[0])
            half = acos(guard.cone_cosine)
            center = (round(state.player.position[0]-ox), round(state.player.position[1]-oy))
            points = [center] + [(round(center[0]+26*cos(angle-half+2*half*i/24)),
                                  round(center[1]+26*sin(angle-half+2*half*i/24))) for i in range(25)]
            pygame.draw.lines(surface, (119, 211, 224), False, points+[center], 1)
        if zone:
            pygame.draw.circle(surface, (119, 211, 224), (round(zone.position[0]-ox), round(zone.position[1]-oy)), round(zone.radius), 1)
            if overlays:
                surface.blit(font.render(f'Sanctuary {zone.remaining:.1f}s', False, (119, 211, 224)), (8, 20))
    evade = state.evade
    if overlays:
        label = f'Evade [{KEYMAP.label("evade")}] {evade.charges}/{evade.max_charges}'
        if evade.next_charge_seconds:
            label += f' +1 in {evade.next_charge_seconds:.1f}s'
        surface.blit(font.render(label, False, (119, 211, 224)), (8, 44))
        feedback = next((e for e in reversed(state.events) if e.type in ('evade_dodged', 'evade_rejected') and state.tick-e.tick < 60), None)
        if feedback:
            surface.blit(font.render('Dodged' if feedback.type == 'evade_dodged' else str(feedback.data['message']), False, (255, 189, 130)), (8, 56))
    if evade.active:
        pygame.draw.circle(surface, (119, 211, 224), (round(state.player.position[0]-ox), round(state.player.position[1]-oy)), 12, 1)
    live_ids = {e.id for e in state.enemies}
    for tick, entity in presentation.corpses:
        if entity.id in live_ids:
            continue
        sprite = assets.animation(entity.monster_id or 'skeleton', 'death', 'down', state.tick - tick)
        surface.blit(sprite, (round(entity.position[0] - ox) - sprite.get_width() // 2,
                              round(entity.position[1] - oy) - sprite.get_height() + 3))
    for entity in sorted((state.player, *state.enemies), key=lambda e: (e.position[1], e.id)):
        x, y = round(entity.position[0] - ox), round(entity.position[1] - oy)
        pygame.draw.ellipse(surface, (16, 18, 24), (x - 6, y - 2, 12, 5))
        modifiers = entity.elite_modifiers or ((entity.elite,) if entity.elite else ())
        for index, modifier in enumerate(modifiers):
            color = ELITE_COLORS[modifier]
            radius = 9 + index * 3
            if modifier == 'armored':
                pygame.draw.polygon(surface, color, [(x - 9, y - 18), (x - 4, y - 18), (x - 4, y - 12), (x - 7, y - 9), (x - 9, y - 12)], 1)
            elif modifier == 'fast':
                for i in range(3): pygame.draw.line(surface, color, (x - 12 - i * 2, y - 4 - i * 3), (x - 8, y - 4 - i * 3))
            else:
                pygame.draw.ellipse(surface, color, (x - radius, y - 4, radius * 2, 8), 1)
                angle = state.tick / 15 + index
                px, py = round(x + cos(angle) * radius), round(y - 4 + sin(angle) * 4)
                if modifier == 'frozen': pygame.draw.line(surface, color, (px - 2, py - 2), (px + 2, py + 2))
                elif modifier == 'fire_enchanted': pygame.draw.polygon(surface, color, [(px - 2, py), (px, py - 5), (px + 2, py)])
                else: pygame.draw.rect(surface, color, (px, py, 2, 2))
        sprite = presentation.actor_sprite(entity, state)
        surface.blit(sprite, (x - sprite.get_width() // 2, y - sprite.get_height() + 3))
        if entity.alive:
            draw_combat_cues(surface, entity, x, y)
        if labels and entity.alive and entity.monster_id in ROLE_LABELS:
            surface.blit(font.render(ROLE_LABELS[entity.monster_id], False, (227, 205, 173)), (x - 20, y - 44))
        if entity.monster_id == 'crypt_mauler':
            pygame.draw.rect(surface, (210, 180, 140), (x + 5, y - 18, 7, 8), 2)
        if entity.monster_id == 'ember_cantor':
            pygame.draw.circle(surface, (255, 189, 87), (x, y - 19), 6, 2)
        for effect in entity.effects:
            if effect.id == 'keeper_cover':
                pygame.draw.circle(surface, (130, 180, 255), (x, y - 12), 10, 1)
        if labels and entity.alive and (status_label := combat_status_label(entity)):
            surface.blit(font.render(status_label, False, (255, 211, 147)), (x-20, y-56))
        if entity.alive and entity.id != 0:
            pygame.draw.rect(surface, (75, 38, 44), (x - 9, y - 24, 18, 2))
            pygame.draw.rect(surface, (144, 191, 135), (x - 9, y - 24, round(18 * entity.hp / entity.max_hp), 2))
        if labels and modifiers and entity.alive:
            label = font.render(entity.name[:32], False, (235, 205, 133))
            surface.blit(label, (max(1, min(359 - label.get_width(), x - label.get_width() // 2)), y - 35))
    draw_ground_loot(surface, state, font, (ox, oy), assets=assets,
                     visible=presentation.show_loot and labels, show_status=overlays)
    presentation.draw_effects(surface, state, font)
    target = next((e for e in state.enemies if e.id == presentation.target_id and e.alive), None)
    if target:
        x, y = round(target.position[0] - ox), round(target.position[1] - oy)
        pygame.draw.circle(surface, (255, 245, 210), (x, y - 8), 16, 1)
        if labels:
            label = font.render('TARGET', False, (255, 245, 210))
            surface.blit(label, (max(1, min(359 - label.get_width(), x - label.get_width() // 2)), y + 9))
    from scriptfall.ui.hud import summary
    boss = next((enemy for enemy in state.enemies if enemy.is_boss and enemy.alive), None)
    if overlays and boss:
        pygame.draw.rect(surface, (22, 22, 31), (4, 67, 348, 18))
        phase2 = any(e.id == 'boss_phase_2' for e in boss.effects)
        # Hazard views omit source identity; unrelated ground effects cannot
        # establish that this boss is preparing a blast.
        label = ('TARGET / ' if target and target.id == boss.id else '') + boss.name + (' / PHASE 2' if phase2 else ' / ENGAGED')
        surface.blit(font.render(summary(label, font, 338), False, (237, 205, 155)), (8, 68))
        pygame.draw.rect(surface, (74, 35, 44), (8, 81, 340, 3))
        pygame.draw.rect(surface, (187, 82, 93), (8, 81, round(340 * boss.hp / boss.max_hp), 3))
    if overlays and target and (boss is None or target.id != boss.id):
        y = 85 if boss else 70
        pygame.draw.rect(surface, (22, 22, 31), (4, y, 348, 13))
        surface.blit(font.render(summary(f'TARGET: {target.name} / {target.hp:.0f}/{target.max_hp:.0f} HP', font, 338), False, (255, 245, 210)), (8, y+1))
    for index, (_, message) in enumerate(tuple(presentation.notices)[-2:] if overlays else ()):
        surface.blit(font.render(summary(message, font, 338), False, (238, 214, 148)), (8, 102 + index * 12))
    if overlays and state.player.hp / state.player.max_hp < .25:
        pygame.draw.rect(surface, (119, 48, 52), (0, 0, *VIEWPORT), 2)
    if overlays and state.objective:
        objective = state.objective
        pygame.draw.rect(surface, (22, 22, 31), (4, 162, 348, 42))
        surface.blit(font.render(f'{objective.name} {objective.progress}/{objective.required}' +
                     (' Complete' if objective.completed else ''), False, (180, 230, 240)), (8, 166))
        surface.blit(font.render(summary(objective.requirement, font, 338), False, (180, 230, 240)), (8, 178))
        from scriptfall.ui.input import interaction_prompt
        surface.blit(font.render(summary(interaction_prompt(state) or objective.next_action, font, 338), False, (180, 230, 240)), (8, 190))
    surface.set_clip(old_clip)


@dataclass(frozen=True)
class WorldLabel:
    image: pygame.Surface
    rect: pygame.Rect


def world_label_layout(state: Snapshot, font: pygame.font.Font, presentation, rect) -> tuple[WorldLabel, ...]:
    """Place spatial labels once for rendering and ground-label exclusion.

    Combat warnings, tactical roles, town services, the selected target, active
    hazards and one nearby usable object get short labels. Interaction details
    belong in the host's HUD. Labels
    never introduce objects absent from the detached observation, cross the
    world boundary or overlap one another. Ground labels reserve these same
    bounds so item names cannot cover a warning or an interaction prompt.
    """
    from scriptfall.ui.input import nearby_object

    rect = pygame.Rect(rect)
    area = rect.inflate(-8, -8)
    if area.width <= 0 or area.height <= 0:
        return ()
    ox, oy = presentation.offset
    candidates = []
    # Warnings take placement priority over target/role names. Spatial shapes
    # still show every warning if a crowded cluster cannot fit all its text.
    for hazard in state.hazards:
        candidates.append((hazard.label, hazard.position, -hazard.radius - 10, (255, 211, 147)))
    enemies = [enemy for enemy in state.enemies if enemy.alive]
    for enemy in enemies:
        if label := combat_status_label(enemy):
            candidates.append((label, enemy.position, -38, (255, 211, 147)))
    target = next((enemy for enemy in enemies if enemy.id == presentation.target_id), None)
    if target:
        candidates.append(('TARGET', target.position, 10, (255, 245, 210)))
    for enemy in enemies:
        modifiers = enemy.elite_modifiers or ((enemy.elite,) if enemy.elite else ())
        label = ' / '.join((ROLE_LABELS.get(enemy.monster_id, ''),
                            *[modifier.replace('_', ' ').upper() for modifier in modifiers])).strip(' /')
        if label:
            candidates.append((label, enemy.position, -28, (227, 205, 173)))
    obj = nearby_object(state)
    if state.map_kind == 'town':
        for service in state.objects:
            if service.kind == 'npc' and (obj is None or obj.id != service.id):
                name = {'forge': 'Blacksmith', 'merchant': 'Merchant', 'stash': 'Stash',
                        'training': 'Training'}.get(service.effect, service.name)
                candidates.append((name, service.position, 9, (231, 202, 145)))
    if obj:
        name = ({'forge': 'Blacksmith', 'merchant': 'Merchant', 'stash': 'Stash',
                 'training': 'Training'}.get(obj.effect, 'Talk') if obj.kind == 'npc' else
                {'entrance': 'Enter', 'exit': 'Exit', 'seal': 'Seal', 'chest': 'Chest',
                 'door': 'Door', 'shrine': 'Shrine', 'event': 'Event'}.get(obj.kind, 'Use'))
        message = name + ' locked' if obj.state == 'locked' else KEYMAP.label('interact') + ' ' + name
        candidates.append((message, obj.position, 9, (231, 202, 145)))

    labels = []
    for message, position, dy, color in candidates:
        local_x, local_y = position[0] - ox, position[1] - oy
        if not (0 <= local_x < VIEWPORT[0] and 0 <= local_y < VIEWPORT[1]):
            continue
        text = font.render(message, False, color)
        if text.get_width() + 8 > area.width or text.get_height() + 4 > area.height:
            continue
        x = rect.x + local_x * rect.width / VIEWPORT[0]
        y = rect.y + (local_y + dy) * rect.height / VIEWPORT[1]
        bounds = pygame.Rect(round(x - text.get_width() / 2) - 4, round(y) - 2,
                             text.get_width() + 8, text.get_height() + 4)
        bounds.clamp_ip(area)
        for displacement in (0, -bounds.height - 4, bounds.height + 4):
            placed = bounds.move(0, displacement)
            if area.contains(placed) and not any(placed.colliderect(other.rect.inflate(4, 4)) for other in labels):
                labels.append(WorldLabel(text, placed))
                break
    return tuple(labels)


def draw_world_labels(surface: pygame.Surface, state: Snapshot, font: pygame.font.Font,
                      presentation, rect, *, layout=None) -> tuple[pygame.Rect, ...]:
    """Paint native-size spatial labels while preserving the caller's clip."""
    labels = world_label_layout(state, font, presentation, rect) if layout is None else layout
    old_clip = surface.get_clip()
    surface.set_clip(old_clip.clip(rect))
    try:
        for label in labels:
            pygame.draw.rect(surface, (18, 21, 29), label.rect)
            surface.blit(label.image, (label.rect.x + 4, label.rect.y + 2))
    finally:
        surface.set_clip(old_clip)
    return tuple(label.rect for label in labels)


def tile_variant(x, y):
    """Presentation-only coordinate hash; never touches any simulation RNG."""
    return ((x * 73856093) ^ (y * 19349663)) % 4


def _draw_minimap_tiles(surface, view, area, scale, offset=(0, 0)):
    for x, y in sorted(view.discovered):
        tile = view.tiles[y][x]
        color = (75, 75, 85) if tile == Tile.WALL else (140, 125, 100) if (x, y) in view.closed_doors else (40, 46, 60)
        # Round in the original canvas coordinates before translating to a layer.
        rect = pygame.Rect(area.x + 1 + x * scale, area.y + 1 + y * scale, max(1, scale), max(1, scale))
        rect.move_ip(-offset[0], -offset[1])
        pygame.draw.rect(surface, color, rect)


def draw_minimap(surface: pygame.Surface, state: Snapshot, presentation=None, area=None) -> None:
    """Fog-safe map in a caller-owned rectangle; cache only static tile pixels.

    The default geometry retains the legacy canvas. Equal-size rectangles can
    share a local layer at different origins; a size change rebuilds that layer.
    Player/object markers always reflect the supplied detached snapshot.
    """
    legacy = area is None
    area = pygame.Rect(374, 47, 95, 65) if legacy else pygame.Rect(area)
    if area.width < 3 or area.height < 3:
        return
    old_clip = surface.get_clip()
    surface.set_clip(old_clip.clip(area))
    try:
        view = state.map_view
        pygame.draw.rect(surface, (65, 60, 70), area, 1)
        if view is None:
            if presentation is not None:
                presentation.minimap_view = presentation.minimap_layer = None
            scale = .25 if legacy else min((area.width-2)/max(1, state.width),
                                           (area.height-2)/max(1, state.height))
            content = area if legacy else area.move(
                round((area.width-2-state.width*scale)/2),
                round((area.height-2-state.height*scale)/2))
            for entity in (state.player, *state.enemies):
                pygame.draw.rect(surface, (93, 184, 218) if entity.id == 0 else (205, 85, 70),
                                 (content.x+1+entity.position[0]*scale, content.y+1+entity.position[1]*scale, 2, 2))
            return
        scale = min((area.width - 2) / view.width, (area.height - 2) / view.height)
        content = area if legacy else area.move(
            round((area.width-2-view.width*scale)/2),
            round((area.height-2-view.height*scale)/2))
        if presentation is None:
            _draw_minimap_tiles(surface, view, content, scale)
        else:
            layer = presentation.minimap_layer
            if (presentation.minimap_view is not view or layer is None or layer.get_size() != area.size
                    or getattr(presentation, 'minimap_centered', False) != (not legacy)):
                layer = pygame.Surface(area.size, pygame.SRCALPHA, 32)
                _draw_minimap_tiles(layer, view, content, scale, area.topleft)
                presentation.minimap_view, presentation.minimap_layer = view, layer
                presentation.minimap_centered = not legacy
            surface.blit(layer, area.topleft)
        for obj in state.objects:
            if obj.kind in ('event', 'exit', 'entrance', 'chest', 'shrine', 'door', 'seal'):
                color = (80, 210, 150) if obj.kind in ('exit', 'entrance') and obj.state == 'active' else (
                    (155, 75, 135) if obj.kind in ('exit', 'entrance') else
                    (190, 150, 80) if obj.kind == 'chest' else (110, 193, 199) if obj.kind in ('shrine', 'seal') else (155, 120, 85))
                if obj.state in ('used', 'open'):
                    color = (70, 79, 90)
                pygame.draw.rect(surface, color,
                                 (content.x + 1 + obj.position[0] / view.tile_size * scale,
                                  content.y + 1 + obj.position[1] / view.tile_size * scale, 2, 2))
        pygame.draw.rect(surface, (93, 210, 245), (content.x + 1 + state.player.position[0] / view.tile_size * scale,
                                               content.y + 1 + state.player.position[1] / view.tile_size * scale, 2, 2))
    finally:
        surface.set_clip(old_clip)
