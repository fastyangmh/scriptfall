"""A readable game HUD, drawn separately from the pixel-art world.

World coordinates remain 360x210. HUD text is rendered at the 1280x720
presentation resolution; only sprites and scenery use nearest-neighbor zoom.
"""
from dataclasses import dataclass
import pygame

from scriptfall.ui.bindings import KEYMAP
from scriptfall.ui.display import DisplayTransform
from scriptfall.ui.fonts import ui_font
from scriptfall.ui.hud import slot_status
from scriptfall.ui.navigation import Control, elide, hit, pointer, wrapped_lines
from scriptfall.ui.world import VIEWPORT, draw_world, draw_world_labels, draw_minimap, world_label_layout
from scriptfall.ui.game_info import info_sections, interaction_line, combat_status_lines
from scriptfall.ui.ground_loot import GroundLoot
from scriptfall.game.dungeon.themes import DUNGEON_THEMES, DEFAULT_THEME

SIZE = (1280, 720)
WORLD_RECT = pygame.Rect(16, 16, 936, 546)
SIDEBAR = pygame.Rect(968, 16, 296, 546)
MINIMAP = pygame.Rect(984, 94, 264, 52)
CONTEXT = pygame.Rect(984, 218, 264, 88)
CLASS_STATUS = pygame.Rect(984, 154, 264, 62)
INFO = pygame.Rect(984, 318, 264, 120)
INFO_BODY = pygame.Rect(992, 344, 248, 70)
MESSAGE = pygame.Rect(16, 570, 936, 26)
TRAINING = pygame.Rect(576, 570, 376, 26)
HEALTH = pygame.Rect(16, 602, 456, 27)
RESOURCE = pygame.Rect(496, 602, 456, 27)
SKILLS = tuple(pygame.Rect(16 + i * 236, 638, 228, 66) for i in range(4))
POTION = pygame.Rect(984, 608, 132, 96)
EVADE = pygame.Rect(1128, 608, 136, 96)
TEXT = (232, 234, 239)
MUTED = (170, 186, 204)
GOLD = (240, 210, 151)
PANEL = (24, 31, 44)
ACCENT = (139, 223, 207)


def training_visible(state):
    return state.map_kind == 'town' and bool(state.training.active or state.training.duration)


def message_rect(state):
    return pygame.Rect(MESSAGE.x, MESSAGE.y, TRAINING.x-MESSAGE.x-8, MESSAGE.height) if training_visible(state) else MESSAGE


@dataclass(frozen=True)
class WorldTransform:
    window: tuple[int, int]

    def point(self, position):
        point = DisplayTransform(SIZE, self.window).point(position)
        if point is not None:
            point = tuple(round(value, 9) for value in point)
        if point is None or not WORLD_RECT.collidepoint(point):
            return None
        return ((point[0] - WORLD_RECT.x) * VIEWPORT[0] / WORLD_RECT.width,
                (point[1] - WORLD_RECT.y) * VIEWPORT[1] / WORLD_RECT.height)


class GameScreen:
    def __init__(self):
        self.font = self.small = self.heading = self.scene_font = None
        self.scroll = 0
        self.hover = None
        self._info_key = None
        self._information_wrap_key = None
        self._information_wrap = ()
        self.text_bounds = []
        self._binding_fonts = {}
        self.loot = GroundLoot()

    @staticmethod
    def world_transform(window):
        return WorldTransform(window)

    def controls(self, state):
        controls = [Control(action, KEYMAP.label(action)+' '+label, pygame.Rect(x, y, width, 28))
                    for action, label, x, y, width in (
                        ('inventory', 'Inventory', 984, 450, 128), ('build_panel', 'Skill gems', 1120, 450, 128),
                        ('programming_window', 'Code', 984, 486, 128), ('settings', 'Settings', 1120, 486, 128),
                        ('world_info', 'World details', 984, 524, 264))]
        controls += [Control(f'skill_slot_{i+1}', KEYMAP.label(f'skill_slot_{i+1}'), rect) for i, rect in enumerate(SKILLS)]
        controls += [Control('use_health_potion', KEYMAP.label('use_health_potion')+' Potion', POTION),
                     Control('evade', KEYMAP.label('evade')+' Evade', EVADE)]
        if state.map_kind == 'town':
            controls += [Control(action, label, pygame.Rect(x, y, width, 28))
                         for action, label, x, y, width in (
                             ('previous_tier', KEYMAP.label('previous_tier')+' Lower', 984, 244, 80),
                             ('next_tier', KEYMAP.label('next_tier')+' Higher', 1068, 244, 84),
                             ('trials', KEYMAP.label('trials')+' Trial', 1156, 244, 92),
                             ('theme', KEYMAP.label('theme')+' Theme', 984, 278, 264))]
        else:
            controls += [Control('target_next', KEYMAP.label('target_next')+' Next target', pygame.Rect(984, 278, 264, 28))]
        if interaction_line(state):
            controls.append(Control('interact', KEYMAP.label('interact')+' Interact', message_rect(state)))
        return tuple(controls)

    def action_at(self, state, position, window):
        point = DisplayTransform(SIZE, window).point(position)
        if self.loot.selected(state) and point and self.loot.panel.collidepoint(point):
            return None
        control = hit(self.controls(state), point)
        return control.action if control else None

    def handle(self, event, state, window, presentation=None, submit=None):
        point = pointer(event, DisplayTransform(SIZE, window))
        if presentation is not None:
            self._ensure_fonts()
            labels = world_label_layout(state, self.small, presentation, WORLD_RECT)
            self.loot.sync(state, self.small, presentation, WORLD_RECT,
                           reserved=tuple(label.rect for label in labels))
        if self.loot.handle(event, state, point, submit):
            return True
        if event.type == pygame.MOUSEMOTION:
            control = hit(self.controls(state), point)
            self.hover = control.action if control else None
        if event.type == pygame.MOUSEWHEEL and point is not None and INFO.collidepoint(point):
            self.scroll = max(0, self.scroll - event.y * 2)
            return True
        return False

    def _text(self, surface, text, rect, *, font=None, color=TEXT, max_lines=None):
        """Measured, clipped native-size text; full source stays in the info view."""
        font = font or self.font
        rect = pygame.Rect(rect)
        lines = wrapped_lines((str(text),), font, rect.width)
        spacing = font.get_linesize()
        count = max(0, rect.height // spacing)
        if max_lines is not None:
            count = min(count, max_lines)
        old = surface.get_clip()
        surface.set_clip(old.clip(rect))
        for index, line in enumerate(lines[:count]):
            label = font.render(line, True, color)
            at = pygame.Rect(rect.x, rect.y+index*spacing, label.get_width(), label.get_height())
            surface.blit(label, at)
            self.text_bounds.append((line, at.clip(rect)))
        surface.set_clip(old)
        return len(lines) > count

    def _box(self, surface, rect, *, hover=False):
        pygame.draw.rect(surface, PANEL, rect, border_radius=4)
        pygame.draw.rect(surface, (126, 168, 184) if hover else (61, 77, 96), rect, 1, border_radius=4)

    def _button(self, surface, control, label=None):
        self._box(surface, control.rect, hover=self.hover == control.action)
        self._text(surface, label or control.label, control.rect.inflate(-12, -4), font=self.small)

    def information(self, state, presentation=None, logs=(), show_log=False, **selection):
        sections = info_sections(state, presentation, logs, show_log, **selection)
        priority = {'feedback': 0, 'death': 1, 'objective': 2, 'class': 3, 'effects': 4,
                    'training': 5, 'rules': 6, 'journey': 2, 'briefing': 7}
        sections = sorted(sections, key=lambda section: priority.get(section.id, 10))
        result = []
        for section in sections:
            lines = section.lines[2:]+section.lines[:2] if section.id == 'class' else section.lines
            result.extend((section.title.upper(), *lines, ''))
        return tuple(result)

    def wrapped_information(self, lines):
        # Keep only the latest text layout. Cooldowns, feedback, selection and
        # rebinding still rebuild immediately when their displayed text changes.
        key = (tuple(lines), self.small, INFO_BODY.width,
               self.small.get_bold(), self.small.get_italic())
        if key != self._information_wrap_key:
            self._information_wrap = tuple(wrapped_lines(lines, self.small, INFO_BODY.width))
            self._information_wrap_key = key
        return self._information_wrap

    def draw(self, state, presentation, *, runtime_state='Stopped', logs=(), show_log=False,
             selected_tier=1, selected_theme=DEFAULT_THEME, selected_challenge=0,
             trial_rules=(), combat=None, aim_slot=None, pending_save=False, simulation_paused=False):
        self._ensure_fonts()
        self.text_bounds = []
        surface = pygame.Surface(SIZE)
        surface.fill((12, 17, 25))
        scene = pygame.Surface(VIEWPORT)
        draw_world(scene, state, self.scene_font, presentation, overlays=False, labels=False)
        pygame.transform.scale(scene, WORLD_RECT.size, surface.subsurface(WORLD_RECT))
        pygame.draw.rect(surface, (61, 77, 96), WORLD_RECT, 1)
        labels = world_label_layout(state, self.small, presentation, WORLD_RECT)
        self.loot.sync(state, self.small, presentation, WORLD_RECT,
                       reserved=tuple(label.rect for label in labels))
        self.loot.draw_labels(surface, self.small)
        draw_world_labels(surface, state, self.small, presentation, WORLD_RECT, layout=labels)
        if combat is not None and combat.selected_id is None:
            self.draw_aim(surface, state, presentation, combat, aim_slot)
        self._box(surface, SIDEBAR)
        self._text(surface, state.map_name, (984, 26, 264, 42), color=GOLD)
        level = f'{state.class_name} / Lv {state.progression.level}'
        self._text(surface, level, (984, 74, 264, 20), font=self.small, color=MUTED)
        draw_minimap(surface, state, presentation, area=MINIMAP)
        self._box(surface, CONTEXT)
        if state.map_kind == 'town':
            self._text(surface, f'Dungeon tier {selected_tier}' if not selected_challenge else f'Trial challenge {selected_challenge}',
                       (992, 218, 248, 24), color=GOLD)
        else:
            target = next((e for e in state.enemies if e.id == presentation.target_id and e.alive), None)
            target = target or next((e for e in state.enemies if e.is_boss and e.alive), None)
            self._text(surface, target.name if target else 'No target selected', (992, 220, 248, 38), font=self.small, max_lines=2)
            self._text(surface, f'{target.hp:g}/{target.max_hp:g} HP' if target else 'Select a visible enemy to attack.',
                       (992, 258, 248, 20), font=self.small, color=GOLD if target else MUTED)
        for control in self.controls(state):
            if control.action.startswith('skill_slot_') or control.action in ('evade', 'use_health_potion', 'interact'):
                continue
            label = (KEYMAP.label('theme')+' '+DUNGEON_THEMES[selected_theme].name) if control.action == 'theme' else None
            self._button(surface, control, label)
        lines = self.information(state, presentation, logs, show_log, selected_tier=selected_tier,
                                 selected_theme=selected_theme, selected_challenge=selected_challenge, trial_rules=trial_rules)
        # Preserve deliberate scrolling while cooldowns change. A new message or
        # map resets to the beginning so a rejection cannot remain out of view.
        key = self.information_key(state, presentation)
        if key != self._info_key:
            self.scroll, self._info_key = 0, key
        self._box(surface, INFO)
        self._box(surface, CLASS_STATUS)
        for index, message in enumerate(combat_status_lines(state)):
            self._text(surface, message, (992, CLASS_STATUS.y+2+index*self.small.get_linesize(), 248, self.small.get_linesize()), font=self.small, color=ACCENT)
        self._text(surface, 'STATUS / OBJECTIVE', (992, 321, 248, 21), font=self.small, color=GOLD)
        wrapped = self.wrapped_information(lines)
        count = max(1, INFO_BODY.height // self.small.get_linesize())
        self.scroll = min(self.scroll, max(0, len(wrapped)-count))
        for index, line in enumerate(wrapped[self.scroll:self.scroll+count]):
            self._text(surface, line, (INFO_BODY.x, INFO_BODY.y+index*self.small.get_linesize(), INFO_BODY.width, self.small.get_linesize()), font=self.small)
        self._text(surface, f'Wheel here {self.scroll+1}-{min(len(wrapped), self.scroll+count)}/{len(wrapped)} / {KEYMAP.label("world_info")} details',
                   (992, 415, 248, 20), font=self.small, color=MUTED)
        # Keep dummy DPS visible when new feedback resets the sidebar scroll.
        message = message_rect(state)
        self._box(surface, message, hover=self.hover == 'interact')
        if training_visible(state):
            self._box(surface, TRAINING)
            measurement = state.training
            self._text(surface, f'Dummy DPS {measurement.dps:,.1f} / {measurement.duration:.1f}s',
                       TRAINING.inflate(-16, -2), font=self.small, color=ACCENT)
        prompt = 'Save pending; retrying' if pending_save else interaction_line(state)
        if state.player.hp <= 0:
            prompt = KEYMAP.hint('YOU DIED / {restart} restart / {back} menu')
        elif simulation_paused:
            prompt = KEYMAP.hint('WORLD PAUSED / {pause_simulation} resume / {step_simulation} one step')
        elif not prompt and state.map_kind == 'dungeon':
            prompt = KEYMAP.hint('Arrows move / {target_next} target / {basic_attack} attack / {pickup} loot / {restart} town (no clear)')
        elif not prompt:
            prompt = KEYMAP.hint('Arrows move / {target_next} target / {basic_attack} attack / {pickup} loot / Shift+Enter inspect')
        self._text(surface, prompt, message.inflate(-16, -2), font=self.small, color=GOLD)
        gem_status = 'off'
        if state.gem_board.auto_cast:
            gem_status = 'held by Python' if runtime_state in ('Running', 'Error') else 'on'
        self._text(surface, f'Gold {state.gold}  /  Gem auto {gem_status}', (984, 568, 280, 20), font=self.small, color=GOLD)
        self._text(surface, f'{KEYMAP.label("run_script")} Run / {runtime_state}', (984, 588, 280, 20), font=self.small, color=MUTED)
        self.draw_vitals(surface, state)
        for index, rect in enumerate(SKILLS):
            skill = next((skill for skill in state.skills if skill.slot == index), None)
            self._box(surface, rect, hover=self.hover == f'skill_slot_{index+1}')
            # A full row also accommodates mouse names and two-key bindings.
            label = KEYMAP.label(f'skill_slot_{index+1}')
            key_font = self.small
            for size in (14, 12, 10):
                if key_font.size(label)[0] <= rect.width-16:
                    break
                if size not in self._binding_fonts:
                    self._binding_fonts[size] = ui_font(size)
                key_font = self._binding_fonts[size]
            self._text(surface, label, (rect.x+8, rect.y+2, rect.width-16, 20), font=key_font, color=GOLD)
            self._text(surface, skill.name if skill else 'Empty slot', (rect.x+8, rect.y+22, rect.width-16, 22))
            status = slot_status(skill, state)
            status_color = MUTED if not skill or not skill.unlocked or not state.player.alive else ACCENT if status.startswith(('Ready', 'Passive')) else GOLD
            short_status = 'Needs preparing Mark' if status.endswith('requires an owned preparing Mark') else status
            if self.small.size(short_status)[0] > rect.width-16:
                suffix = ' / '+KEYMAP.label('build_panel')+' Skills'
                short_status = elide(short_status, self.small, rect.width-16-self.small.size(suffix)[0])+suffix
            self._text(surface, short_status, (rect.x+8, rect.bottom-21, rect.width-16, 20), font=self.small, color=status_color)
            if skill and skill.remaining_cooldown > 0:
                fraction = min(1, skill.remaining_cooldown / max(.01, skill.definition.cooldown))
                pygame.draw.rect(surface, (132, 155, 200), (rect.x+1, rect.bottom-3, round((rect.width-2)*fraction), 2))
        self.draw_consumables(surface, state)
        self.loot.draw_inspection(surface, state, self.small)
        if self.hover and self.hover.startswith('skill_slot_'):
            index = int(self.hover.rsplit('_', 1)[1])-1
            skill = next((skill for skill in state.skills if skill.slot == index), None)
            lines = wrapped_lines((slot_status(skill, state), KEYMAP.label('build_panel')+' Skills: full details'), self.small, 340)
            height = min(200, len(lines)*self.small.get_linesize()+16)
            rect = pygame.Rect(min(SKILLS[index].x, SIZE[0]-372), SKILLS[index].y-height-8, 356, height)
            self._box(surface, rect)
            self._text(surface, '\n'.join(lines), rect.inflate(-16, -12), font=self.small, color=GOLD)
        pygame.draw.rect(surface, (43, 47, 65), (16, 711, 1248, 2))
        pygame.draw.rect(surface, (146, 134, 190), (16, 711, round(1248*state.progression.progress_to_next_level), 2))
        return surface

    def _ensure_fonts(self):
        if self.font is None:
            self.font, self.small, self.heading = ui_font(18), ui_font(16), ui_font(22)
            self.scene_font = ui_font(12)

    @staticmethod
    def information_key(state, presentation):
        event = next((event.id for event in reversed(state.events)
                      if event.type.endswith('_rejected') or event.type in
                      ('evade_dodged', 'mark_expired', 'mark_consumed')), None)
        notices = getattr(presentation, 'notices', ())
        return (state.map_name, getattr(presentation, 'input_feedback', None), state.level_notice,
                event, notices[-1] if notices else None, getattr(presentation, 'failure', None))

    def draw_vitals(self, surface, state):
        for rect, label, current, maximum, color in (
                (HEALTH, 'HP', state.player.hp, state.player.max_hp, (207, 103, 121)),
                (RESOURCE, state.resource_name, state.resource, state.max_resource, (112, 190, 225))):
            extra = ''
            if rect == RESOURCE:
                extra = f' / CP {state.combo_points}/{state.max_combo_points}' if state.max_combo_points else f' / Flow {state.flow}/{state.max_flow}' if state.max_flow else ''
            self._text(surface, f'{label} {current:g}/{maximum:g}'+extra, (rect.x, rect.y, rect.width, 22))
            pygame.draw.rect(surface, (39, 47, 62), (rect.x, rect.bottom-4, rect.width, 4))
            pygame.draw.rect(surface, color, (rect.x, rect.bottom-4, round(rect.width*max(0, min(1, current/max(1, maximum)))), 4))

    def draw_consumables(self, surface, state):
        potion = state.consumables[0] if state.consumables else None
        reason = (potion.rejection_reason if potion else 'Empty')
        reason = {'consumable not owned': 'Empty', 'health is full': 'Health full', 'player is dead': 'Dead'}.get(reason, reason)
        status = f'CD {potion.remaining_cooldown:.1f}s' if potion and potion.remaining_cooldown > 0 else 'Ready' if potion and potion.ready else reason
        evade = state.evade
        for rect, action, title, amount, status_line in (
                (POTION, 'use_health_potion', 'Potion', f'Owned {potion.quantity if potion else 0}', status),
                (EVADE, 'evade', 'Evade', f'{evade.charges}/{evade.max_charges} charges',
                 'Dead' if not state.player.alive else 'Evading' if evade.active else
                 f'+1 in {evade.next_charge_seconds:.1f}s' if evade.next_charge_seconds else 'Ready')):
            self._box(surface, rect, hover=self.hover == action)
            self._text(surface, KEYMAP.label(action)+' '+title, (rect.x+8, rect.y+9, rect.width-16, 25), color=GOLD)
            self._text(surface, amount, (rect.x+8, rect.y+39, rect.width-16, 22), font=self.small)
            self._text(surface, status_line, (rect.x+8, rect.y+65, rect.width-16, 24), font=self.small, color=ACCENT)

    @staticmethod
    def draw_aim(surface, state, presentation, combat, slot):
        ground = [s for s in state.skills if s.slot is not None and s.category == 'active' and s.definition.targeting == 'position']
        skill = next((s for s in ground if s.slot == slot), next(iter(ground), None))
        if skill is None:
            return
        aim = combat.aim_point(state, skill.definition.range)
        ox, oy = presentation.offset
        x = round(WORLD_RECT.x+(aim[0]-ox)*WORLD_RECT.width/VIEWPORT[0])
        y = round(WORLD_RECT.y+(aim[1]-oy)*WORLD_RECT.height/VIEWPORT[1])
        old = surface.get_clip()
        surface.set_clip(WORLD_RECT)
        pygame.draw.line(surface, ACCENT, (x-7, y), (x+7, y), 2)
        pygame.draw.line(surface, ACCENT, (x, y-7), (x, y+7), 2)
        surface.set_clip(old)
