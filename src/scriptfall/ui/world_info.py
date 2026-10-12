"""Read-only, paused inspection of complete world and combat information."""
from dataclasses import dataclass
import pygame
from scriptfall.ui.bindings import KEYMAP
from scriptfall.ui.navigation import buttons, draw_text_view, focus_step, hit, paint_controls, pointer, tab_step


@dataclass
class WorldInfoPanel:
    open: bool = False
    page: int = 0
    scroll: int = 0
    focus: str = 'details'

    def controls(self):
        return buttons((('details', 'World details'), ('map', 'Discovered map')), y=5, width=420, height=19) + buttons((('close', 'Esc Close'),), y=243)

    def lines(self, state, target_id=None, *, additional_lines=None):
        enemies = [f'{"TARGET " if e.id == target_id else ""}{e.name}: {e.hp:g}/{e.max_hp:g} HP'
                   for e in state.enemies] or ['None visible']
        controls = ['CONTROLS', KEYMAP.hint('Arrows walk; {basic_attack} attacks in place. {target_next} / {target_previous} selects targets.'),
                    KEYMAP.hint('{clear_target} clears target; {aim_nearer}/{aim_farther} adjusts facing ground aim. Shift+skill explicitly aims at the pointer.'),
                    'Ground labels and Auto-Loot are separate settings. Management panels pause world and Python.']
        if additional_lines is not None:
            # Share the complete native HUD source with paused keyboard reading;
            # retain the broader observed enemy roster and inspection controls.
            return [*additional_lines, '', 'TARGET / VISIBLE ENEMIES', *enemies, '', *controls]
        result = [state.map_name, f'{state.class_name} / level {state.progression.level}',
                  f'HP {state.player.hp:g}/{state.player.max_hp:g}',
                  f'{state.resource_name} {state.resource:g}/{state.max_resource:g}', 'STATUS EFFECTS']
        result += [f'{e.id.removeprefix("power:").replace("_", " ")}: {e.remaining:.1f}s' for e in state.player.effects] or ['None']
        result += ['TARGET / VISIBLE ENEMIES']
        result += enemies
        if state.objective:
            o = state.objective
            result += ['OBJECTIVE', f'{o.name}: {o.progress}/{o.required}', o.requirement, o.next_action]
        if state.mutators:
            result += [f'TRIAL: Challenge {state.mutator_challenge} / completion XP x{state.mutator_reward_percent/100:.2f}']
            for m in state.mutators:
                result += [m.name, m.description]
        result += ['FOUR SKILL SLOTS / full rank details in Skills']
        from scriptfall.ui.hud import slot_status
        for slot in range(4):
            skill = next((s for s in state.skills if s.slot == slot), None)
            result += [f'{KEYMAP.label(f"skill_slot_{slot+1}")}: {skill.name if skill else "Empty"} / {slot_status(skill, state)}']
        result += controls
        return result

    def handle(self, event, state, transform=None):
        if not self.open:
            return False
        action = None
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE or KEYMAP.matches(event, 'world_info'):
                action = 'close'
            elif tab_step(event):
                self.page = (self.page + tab_step(event)) % 2
                self.scroll = 0
            elif focus_step(event):
                self.focus = 'close' if self.focus == 'details' else 'details'
            elif event.key == pygame.K_RETURN and self.focus == 'close':
                action = 'close'
            elif event.key in (pygame.K_UP, pygame.K_DOWN, pygame.K_PAGEUP, pygame.K_PAGEDOWN):
                self.scroll = max(0, self.scroll + {pygame.K_UP: -1, pygame.K_DOWN: 1,
                                  pygame.K_PAGEUP: -10, pygame.K_PAGEDOWN: 10}[event.key])
        elif event.type == pygame.MOUSEWHEEL:
            pos = pointer(event, transform)
            if pos is not None and pygame.Rect(8, 42, 464, 194).collidepoint(pos):
                self.scroll = max(0, self.scroll-event.y*3)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            control = hit(self.controls(), pointer(event, transform))
            if control:
                action = control.action
        if action == 'close':
            self.open = False
        elif action in ('details', 'map'):
            self.page = int(action == 'map')
            self.scroll = 0
            self.focus = 'details'
        return True

    def draw(self, surface, state, font, target_id=None, *, additional_lines=None):
        if not self.open:
            return
        pygame.draw.rect(surface, (19, 21, 30), (4, 2, 472, 266))
        controls = self.controls()
        paint_controls(surface, font, controls, selected='close' if self.focus == 'close' else 'map' if self.page else 'details')
        surface.blit(font.render('[ / ] pages / Tab focus / world + Python PAUSED', False, (232, 213, 170)), (10, 29))
        if not self.page:
            self.scroll = draw_text_view(surface, font, pygame.Rect(8, 44, 464, 192),
                                         self.lines(state, target_id, additional_lines=additional_lines), self.scroll)
            return
        view = state.map_view
        if view is None:
            surface.blit(font.render('Training room: no dungeon map.', False, (220, 215, 199)), (12, 50))
            return
        from scriptfall.game.dungeon.maps import Tile
        scale = min(448/view.width, 168/view.height)
        left, top = 240-view.width*scale/2, 52
        for x, y in view.discovered:
            tile = view.tiles[y][x]
            color = (112, 115, 128) if tile == Tile.WALL else (48, 62, 74)
            pygame.draw.rect(surface, color, (left+x*scale, top+y*scale, max(1, scale), max(1, scale)))
        for obj in state.objects:
            x, y = obj.position
            pygame.draw.circle(surface, (233, 201, 143), (round(left+x/view.tile_size*scale), round(top+y/view.tile_size*scale)), 2)
        x, y = state.player.position
        px, py = round(left+x/view.tile_size*scale), round(top+y/view.tile_size*scale)
        pygame.draw.line(surface, (110, 237, 220), (px-3, py), (px+3, py))
        pygame.draw.line(surface, (110, 237, 220), (px, py-3), (px, py+3))
        surface.blit(font.render('+ You / dots: known objects / undiscovered space stays hidden', False, (220, 215, 199)), (10, 225))
