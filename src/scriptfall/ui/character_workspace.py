"""One character workspace: direct sections, persistent facts, no panel stack."""
from dataclasses import dataclass, field
import pygame

from scriptfall.ui.bindings import KEYMAP
from scriptfall.ui.display import DisplayTransform
from scriptfall.ui.fonts import ui_font
from scriptfall.ui.gem_board import GemBoardPanel
from scriptfall.ui.hud import slot_status
from scriptfall.ui.items import stat_value
from scriptfall.ui.navigation import Control, elide, hit, paint_controls, pointer, tab_step

SIZE = (1280, 720)
CONTENT = pygame.Rect(16, 88, 960, 540)
SIDEBAR = pygame.Rect(992, 88, 272, 540)
PAGES = ('Overview', 'Inventory', 'Skills', 'Attributes', 'Presets', 'Paragon', 'Talents')


@dataclass(frozen=True)
class ContentTransform:
    """Physical pointer -> workspace -> the exact displayed management pane."""
    window: tuple[int, int]

    def point(self, position):
        point = DisplayTransform(SIZE, self.window).point(position)
        if point is None or not CONTENT.collidepoint(point):
            return None
        return ((point[0] - CONTENT.x) / 2, (point[1] - CONTENT.y) / 2)


@dataclass
class CharacterWorkspace:
    overview: bool = False
    hover: str | None = None
    _overview_panel: object = field(default=None, init=False, repr=False)
    _fonts: object = field(default=None, init=False, repr=False)
    gems: GemBoardPanel = field(default_factory=GemBoardPanel)

    @property
    def overview_panel(self):
        if self._overview_panel is None:
            from scriptfall.ui.character_overview import CharacterOverview
            self._overview_panel = CharacterOverview()
        return self._overview_panel

    @staticmethod
    def active(panel, builds):
        return panel.open or builds.open

    def page(self, panel, builds):
        return 0 if self.overview and panel.open else builds.tab_index + 2 if builds.open else 1

    def locked(self, panel, builds):
        return (panel.open and panel.organization.searching) or (builds.open and any(
            getattr(builds, name, None) for name in ('pending_skill', 'pending_attribute',
            'pending_paragon', 'pending_talent', 'pending_preset', 'name_action'))) or bool(
            builds.open and builds.tab_index == 0 and self.gems.confirming)

    def controls(self, panel, builds):
        locked = self.locked(panel, builds)
        return tuple(Control(str(index), 'Skill gems' if index == 2 else name, pygame.Rect(16 + index * 160, 44, 152, 30),
                             enabled=not locked) for index, name in enumerate(PAGES)) + (
            Control('close', 'Esc Close', pygame.Rect(1140, 44, 124, 30), enabled=not locked),)

    def select(self, index, panel, builds):
        if self.locked(panel, builds):
            return False
        self.gems.leave()
        self.overview = index == 0
        panel.open, builds.open = index < 2, index >= 2
        if builds.open:
            builds.select_tab(index - 2)
        return True

    @staticmethod
    def content_transform(window):
        return ContentTransform(window)

    def handle(self, event, state, submit, panel, builds, window):
        if not self.active(panel, builds):
            return False
        transform = DisplayTransform(SIZE, window)
        if builds.open and builds.tab_index == 0 and self.gems.confirming:
            self.gems.handle(event, state, submit, transform)
            return True
        # Search and transaction decisions retain ownership, including page keys.
        if self.locked(panel, builds):
            (builds if builds.open else panel).handle(event, state, submit, ContentTransform(window))
            return True
        point = pointer(event, transform)
        control = hit(self.controls(panel, builds), point)
        if event.type == pygame.MOUSEMOTION:
            self.hover = control.action if control else None
        if event.type == pygame.KEYDOWN and tab_step(event):
            self.select((self.page(panel, builds) + tab_step(event)) % len(PAGES), panel, builds)
            return True
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and control:
            if control.action == 'close':
                panel.open = builds.open = False
            else:
                self.select(int(control.action), panel, builds)
            return True
        if builds.open and builds.tab_index == 0:
            if not self.gems.mastery:
                result = self.gems.handle(event, state, submit, transform)
                if result == 'close':
                    builds.open = False
                if self.gems.mastery:
                    builds.selected = next((i for i, skill in enumerate(state.skill_catalog)
                                            if skill.id == self.gems.selected), 0)
                return True
            if (KEYMAP.matches(event, 'back') or KEYMAP.matches(event, 'mastery', 'gems') or
                    event.type == pygame.MOUSEBUTTONDOWN and event.button == 1
                    and point and self.board_return_control().rect.collidepoint(point)):
                self.gems.mastery = False
                return True
        if self.overview and panel.open:
            if KEYMAP.matches(event, 'back'):
                panel.open = False
                return True
            self.overview_panel.handle(event, state, submit, transform)
            requested = self.overview_panel.take_request()
            if requested:
                self.select({'inventory': 1, 'skills': 2, 'attributes': 3}[requested], panel, builds)
            return True
        # Blank workspace, chrome gaps and letterbox never reach a legacy pane.
        if event.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP, pygame.MOUSEMOTION, pygame.MOUSEWHEEL):
            if point is None or not CONTENT.collidepoint(point):
                return True
        (builds if builds.open else panel).handle(event, state, submit, ContentTransform(window))
        return True

    @staticmethod
    def board_return_control():
        return Control('gem_board', 'Back to gem board', pygame.Rect(16, 641, 200, 36))

    def draw(self, state, panel, builds, legacy_font):
        if self._fonts is None:
            self._fonts = (ui_font(18), ui_font(24), ui_font(16))
        font, heading, small = self._fonts
        surface = pygame.Surface(SIZE)
        surface.fill((15, 18, 27))
        surface.blit(heading.render('CHARACTER  /  ' + state.class_name + f'  /  Level {state.progression.level}', False,
                                    (240, 225, 190)), (16, 10))
        surface.blit(font.render('WORLD + PYTHON PAUSED', False, (153, 222, 197)), (1000, 12))
        paint_controls(surface, font, self.controls(panel, builds),
                       selected=str(self.page(panel, builds)), hover=self.hover)
        if self.overview and panel.open:
            self.overview_panel.draw(surface, state, font)
        elif builds.open and builds.tab_index == 0 and not self.gems.mastery:
            self.gems.draw(surface, state, font, heading, small)
            return surface
        else:
            content = pygame.Surface((480, 270))
            content.fill((19, 21, 30))
            (builds if builds.open else panel).draw(content, state, legacy_font)
            pygame.transform.scale(content, CONTENT.size, surface.subsurface(CONTENT))
            self.draw_sidebar(surface, state, builds.open, font, small)
            if self.gems.mastery and builds.open and builds.tab_index == 0:
                paint_controls(surface, font, (self.board_return_control(),))
            elif self.locked(panel, builds):
                surface.blit(font.render('Finish or cancel the current edit before changing sections.',
                                         False, (205, 213, 225)), (16, 650))
        hint = KEYMAP.hint('[ / ] sections   Tab / Shift+Tab focus   Arrows select   Enter action   Esc back   {inventory} inventory   {build_panel} skills')
        surface.blit(small.render(hint, False, (172, 182, 203)), (16, 696))
        return surface

    @staticmethod
    def draw_sidebar(surface, state, show_equipment, font, small):
        pygame.draw.rect(surface, (24, 29, 41), SIDEBAR)
        pygame.draw.rect(surface, (71, 84, 104), SIDEBAR, 1)
        x, y, width = SIDEBAR.x + 12, SIDEBAR.y + 12, SIDEBAR.width - 24

        def text(message, color=(213, 218, 230), used_font=small):
            nonlocal y
            surface.blit(used_font.render(elide(message, used_font, width), False, color), (x, y))
            y += 21

        text('EQUIPMENT' if show_equipment else 'ATTRIBUTES', (238, 209, 151), font)
        if show_equipment:
            for view in state.equipment:
                text(view.slot.value.replace('_', ' ').title(), (159, 174, 195))
                text(view.item.name if view.item else 'Empty', (219, 219, 210))
        else:
            for name, label in (('strength', 'Strength'), ('dexterity', 'Dexterity'), ('intelligence', 'Intelligence'),
                                ('max_health', 'Maximum health'), ('max_resource', 'Maximum resource'),
                                ('attack_power', 'Attack power'), ('armor', 'Armor'),
                                ('critical_chance', 'Critical chance'), ('movement_speed', 'Movement speed')):
                text(label + ': ' + stat_value(state.stats, name))
            y += 12
            text('MANUAL QUICK KEYS', (238, 209, 151), font)
            for index in range(4):
                skill = next((s for s in state.skills if s.slot == index), None)
                text(KEYMAP.label(f'skill_slot_{index+1}') + '  ' + (skill.name if skill else 'Empty'))
                text(slot_status(skill, state), (157, 207, 195))
        y = SIDEBAR.bottom - 52
        text('Full names and descriptions:', (159, 174, 195))
        text('Overview / select a row / scroll', (238, 209, 151))
