"""Pixel world rendering and fog-safe minimap from detached views."""
import pygame
from math import cos, sin
from scriptfall.game.dungeon.maps import Tile
from scriptfall.game.models import Snapshot
from scriptfall.ui.items import draw_ground_loot
from scriptfall.ui.bindings import KEYMAP
from scriptfall.game.dungeon.themes import DEFAULT_THEME, DUNGEON_THEMES

VIEWPORT = (360, 210)


def camera(state: Snapshot) -> tuple[int, int]:
    return (int(max(0, min(state.width - VIEWPORT[0], state.player.position[0] - VIEWPORT[0] / 2))),
            int(max(0, min(state.height - VIEWPORT[1], state.player.position[1] - VIEWPORT[1] / 2))))


def draw_world(surface: pygame.Surface, state: Snapshot, font: pygame.font.Font, presentation=None) -> None:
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
            surface.blit(font.render('!' if obj.state in ('unused', 'available') else '*', False, color), (x-2, y-12))
        elif obj.kind == 'seal':
            color = (100, 100, 120) if obj.state == 'used' else (110, 210, 240)
            pygame.draw.circle(surface, color, (x, y-8), 7, 2)
            surface.blit(font.render('SEAL', False, color), (x-10, y+7))
        elif obj.kind == 'npc' and obj.effect == 'stash':
            surface.blit(assets.sprite('chest_closed'), (x-8, y-18))
        elif obj.kind == 'npc':
            pygame.draw.rect(surface, (208, 175, 99), (x - 5, y - 13, 10, 14))
        else:
            surface.blit(assets.sprite(key), (x - 8, y - 18))
        if obj.kind == 'npc':
            name = {'forge': 'Blacksmith', 'merchant': 'Merchant',
                    'stash': 'Stash', 'training': 'Training'}.get(obj.effect, obj.name)
            label = font.render(name, False, (231, 202, 145))
            surface.blit(label, (x - label.get_width() // 2, y + 4))
        if obj.kind in ('entrance', 'exit') and obj.state == 'active':
            radius = 4 + (state.tick // 8) % 3
            pygame.draw.ellipse(surface, (121, 225, 216), (x - radius, y - 14, radius * 2, 10), 1)
        if obj.kind in ('entrance', 'exit'):
            surface.blit(font.render('EXIT' if obj.kind == 'exit' else 'ENTER', False,
                (142, 216, 200) if obj.state == 'active' else (131, 115, 143)), (x - 10, y + 7))
    for hazard in state.hazards:
        pos = round(hazard.position[0] - ox), round(hazard.position[1] - oy)
        radius = round(hazard.radius)
        pygame.draw.circle(surface, (247, 159, 77), pos, radius, 2)
        pygame.draw.circle(surface, (150, 67, 46), pos, max(1, round(radius * (1 - hazard.remaining / hazard.duration))), 1)
        pygame.draw.line(surface, (247, 159, 77), (pos[0] - 4, pos[1]), (pos[0] + 4, pos[1]))
        pygame.draw.line(surface, (247, 159, 77), (pos[0], pos[1] - 4), (pos[0], pos[1] + 4))
        surface.blit(font.render(hazard.label, False, (255, 211, 147)), (pos[0] - 12, pos[1] - 5))
    for minion in state.minions:
        if minion.position is None:
            continue
        x, y = round(minion.position[0] - ox), round(minion.position[1] - oy)
        color = (125, 221, 171) if minion.type == 'guard' else (153, 179, 255)
        pygame.draw.polygon(surface, color, ((x, y-15), (x-5, y-5), (x, y), (x+5, y-5)))
        pygame.draw.rect(surface, (28, 48, 44), (x-7, y-20, 14, 2))
        pygame.draw.rect(surface, color, (x-7, y-20, round(14*minion.hp/minion.max_hp), 2))
    if state.class_id == 'summoner':
        guards = sum(m.type == 'guard' for m in state.minions)
        surface.blit(font.render(f'Minions {len(state.minions)}/3 G {guards}/2 S {len(state.minions)-guards}/2 {state.minion_order}', False, (153, 221, 196)), (8, 8))
        surface.blit(font.render(KEYMAP.hint('{focus_minions}: focus pointer / {regroup_minions}: regroup'), False, (153, 221, 196)), (8, 20))
        rejection = next((e for e in reversed(state.events) if e.type in ('skill_rejected', 'minion_order_rejected') and state.tick-e.tick<180), None)
        if rejection:
            surface.blit(font.render(str(rejection.data['message'])[:55], False, (255, 189, 130)), (8, 32))
    if state.class_id == 'assassin':
        mark = state.mark
        label = ('Mark preparing %.1fs' % mark.preparation_remaining if mark and not mark.ready else
                 'Mark ready %.1fs (+%.0f%%)' % (mark.ready_remaining, mark.bonus*100) if mark else 'Mark: none')
        surface.blit(font.render(label, False, (220, 180, 240)), (8, 8))
        if mark and mark.target_id is not None:
            target = next((e for e in state.enemies if e.id == mark.target_id), None)
            if target:
                pygame.draw.circle(surface, (220, 180, 240), (round(target.position[0]-ox), round(target.position[1]-oy)), 13, 1)
        feedback = next((e for e in reversed(state.events) if e.type in ('skill_rejected', 'mark_expired', 'mark_consumed') and state.tick-e.tick<180), None)
        if feedback:
            surface.blit(font.render(str(feedback.data.get('message', feedback.type))[:55], False, (255, 189, 130)), (8, 20))
    if state.class_id == 'barbarian':
        burst = next(s for s in state.skill_catalog if s.id == 'berserk')
        text = (f'Berserk {burst.active_remaining:.1f}s AP +25% / incoming +20%' if burst.active_remaining else
                f'Berserk recovery {burst.recovery_remaining:.1f}s' if burst.recovery_remaining else 'Berserk ready' if burst.learned and burst.equipped and burst.unlocked and burst.effective_resource_cost is not None and state.resource >= burst.effective_resource_cost else 'Berserk: inspect Build requirements')
        surface.blit(font.render(text, False, (238, 153, 110)), (8, 8))
        rejection = next((e for e in reversed(state.events) if e.type == 'skill_rejected' and state.tick-e.tick<180), None)
        if rejection:
            surface.blit(font.render(str(rejection.data['message'])[:55], False, (255, 189, 130)), (8, 20))
    if state.class_id == 'knight':
        from math import atan2, acos
        guard = next((e for e in state.player.effects if e.id == 'shield_guard'), None)
        zone = next((e for e in state.player.effects if e.id == 'sanctuary'), None)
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
            surface.blit(font.render(f'Sanctuary {zone.remaining:.1f}s', False, (119, 211, 224)), (8, 20))
    evade = state.evade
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
        if entity.monster_id in ('bone_skirmisher', 'ossuary_brute', 'cinder_hexer', 'crypt_keeper'):
            colors = {'bone_skirmisher': (130, 220, 190), 'ossuary_brute': (220, 160, 120), 'cinder_hexer': (225, 130, 230), 'crypt_keeper': (130, 180, 255)}
            surface.blit(font.render(entity.monster_id.split('_')[-1].upper(), False, colors[entity.monster_id]), (x - 20, y - 44))
        if entity.monster_id == 'crypt_mauler':
            pygame.draw.rect(surface, (210, 180, 140), (x + 5, y - 18, 7, 8), 2)
        if entity.monster_id == 'ember_cantor':
            pygame.draw.circle(surface, (255, 189, 87), (x, y - 19), 6, 2)
        for effect in entity.effects:
            if effect.id.startswith(('warden_', 'pursuer_', 'boss_phase', 'boss_transition')):
                surface.blit(font.render(effect.id.replace('_', ' ').upper(), False, (255, 211, 147)), (x - 20, y - 44))
            if effect.id == 'keeper_cover':
                pygame.draw.circle(surface, (130, 180, 255), (x, y - 12), 10, 1)
            if effect.id in ('ember_chant', 'ember_haste'):
                text = 'CHANT' if effect.id == 'ember_chant' else 'HASTE'
                surface.blit(font.render(text, False, (255, 189, 87)), (x - 12, y - 32))
        if entity.alive and entity.id != 0:
            pygame.draw.rect(surface, (75, 38, 44), (x - 9, y - 24, 18, 2))
            pygame.draw.rect(surface, (144, 191, 135), (x - 9, y - 24, round(18 * entity.hp / entity.max_hp), 2))
        if modifiers and entity.alive:
            label = font.render(entity.name[:32], False, (235, 205, 133))
            surface.blit(label, (max(1, min(359 - label.get_width(), x - label.get_width() // 2)), y - 35))
    draw_ground_loot(surface, state, font, (ox, oy), assets=assets, visible=presentation.show_loot)
    presentation.draw_effects(surface, state, font)
    target = next((e for e in state.enemies if e.id == presentation.target_id and e.alive), None)
    if target:
        x, y = round(target.position[0] - ox), round(target.position[1] - oy)
        pygame.draw.circle(surface, (255, 245, 210), (x, y - 8), 16, 1)
        label = font.render('TARGET', False, (255, 245, 210))
        surface.blit(label, (max(1, min(359 - label.get_width(), x - label.get_width() // 2)), y + 9))
    boss = next((enemy for enemy in state.enemies if enemy.is_boss and enemy.alive), None)
    if boss:
        pygame.draw.rect(surface, (22, 22, 31), (67, 3, 226, 24))
        phase2 = any(e.id == 'boss_phase_2' for e in boss.effects)
        label = boss.name + (' / PHASE 2' if phase2 else ' / BLAST' if state.hazards else ' / ENGAGED')
        surface.blit(font.render(label, False, (237, 205, 155)), (80, 5))
        pygame.draw.rect(surface, (74, 35, 44), (72, 18, 216, 5))
        pygame.draw.rect(surface, (187, 82, 93), (72, 18, round(216 * boss.hp / boss.max_hp), 5))
    for index, (_, message) in enumerate(presentation.notices):
        label = font.render(message, False, (238, 214, 148))
        surface.blit(label, ((360 - label.get_width()) // 2, 32 + index * 12))
    if state.player.hp / state.player.max_hp < .25:
        pygame.draw.rect(surface, (119, 48, 52), (0, 0, *VIEWPORT), 2)
    if state.objective:
        objective = state.objective
        pygame.draw.rect(surface, (22, 22, 31), (4, 162, 300, 42))
        surface.blit(font.render(f'{objective.name} {objective.progress}/{objective.required}' +
                     (' Complete' if objective.completed else ''), False, (180, 230, 240)), (8, 166))
        surface.blit(font.render(objective.requirement, False, (180, 230, 240)), (8, 178))
        surface.blit(font.render(objective.next_action, False, (180, 230, 240)), (8, 190))
    surface.set_clip(old_clip)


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


def draw_minimap(surface: pygame.Surface, state: Snapshot, presentation=None) -> None:
    view = state.map_view
    area = pygame.Rect(374, 47, 95, 65)
    pygame.draw.rect(surface, (65, 60, 70), area, 1)
    if view is None:
        if presentation is not None:
            presentation.minimap_view = presentation.minimap_layer = None
        for entity in (state.player, *state.enemies):
            pygame.draw.rect(surface, (93, 184, 218) if entity.id == 0 else (205, 85, 70),
                             (375 + entity.position[0] / 4, 48 + entity.position[1] / 4, 2, 2))
        return
    scale = min((area.width - 2) / view.width, (area.height - 2) / view.height)
    if presentation is None:
        _draw_minimap_tiles(surface, view, area, scale)
    else:
        if presentation.minimap_view is not view:
            layer = pygame.Surface(area.size, pygame.SRCALPHA, 32)
            _draw_minimap_tiles(layer, view, area, scale, area.topleft)
            presentation.minimap_view, presentation.minimap_layer = view, layer
        surface.blit(presentation.minimap_layer, area.topleft)
    for obj in state.objects:
        if obj.kind in ('event', 'exit', 'entrance', 'chest', 'shrine', 'door', 'seal'):
            color = (80, 210, 150) if obj.kind in ('exit', 'entrance') and obj.state == 'active' else (
                (155, 75, 135) if obj.kind in ('exit', 'entrance') else
                (190, 150, 80) if obj.kind == 'chest' else (110, 193, 199) if obj.kind in ('shrine', 'seal') else (155, 120, 85))
            if obj.state in ('used', 'open'):
                color = (70, 79, 90)
            pygame.draw.rect(surface, color,
                             (area.x + 1 + obj.position[0] / view.tile_size * scale,
                              area.y + 1 + obj.position[1] / view.tile_size * scale, 2, 2))
    pygame.draw.rect(surface, (93, 210, 245), (area.x + 1 + state.player.position[0] / view.tile_size * scale,
                                           area.y + 1 + state.player.position[1] / view.tile_size * scale, 2, 2))
