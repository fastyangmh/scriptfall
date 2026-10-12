"""Small keyboard-driven comfort panel, persisted by the application host."""
from dataclasses import replace
import pygame
from scriptfall.ui.bindings import KEYMAP
from scriptfall.ui.display import game_window_size

OPTIONS = (('master_volume', 'Master volume'), ('music_volume', 'Music volume'),
           ('effects_volume', 'Effects volume'), ('ui_volume', 'UI volume'),
           ('screen_shake', 'Screen shake'), ('damage_numbers', 'Damage numbers'),
           ('reduced_flashes', 'Reduced flashes'), ('smooth_camera', 'Smooth camera'),
           ('ui_scale', 'Window size'), ('fullscreen', 'Fullscreen'))

from scriptfall.game.loot_policy import CATEGORIES
OPTIONS += (('auto_loot', 'Auto-Loot (pickup only)'),) + tuple(
    (prefix + c, label + c.title()) for prefix, label in
    (('loot_show_', 'Show ground '), ('loot_auto_', 'Auto-Loot ')) for c in CATEGORIES)

SETTINGS_ROWS = OPTIONS + (('controls', 'Controls / key bindings'),)

class SettingsPanel:
    def __init__(self):
        self.open = False
        self.selected = 0
        from scriptfall.ui.controls import ControlsPanel
        self.controls = ControlsPanel()
        self.controls_open = False
        self._controls_return_to_settings = False
        self.hover = None
        self.preference_fields = ()

    def show_controls(self, preferences, *, return_to_settings=False):
        """Remember whether Controls was opened from Settings or an outer menu."""
        self._controls_return_to_settings = return_to_settings
        self.open = self.controls_open = True
        if preferences.control_notices:
            self.controls.message = 'Old controls repaired. ' + preferences.control_notices[0]

    @property
    def start(self):
        return max(0, min(self.selected - 8, len(SETTINGS_ROWS)-10))

    def row_rects(self):
        return tuple((index, pygame.Rect(28, 57 + offset * 17, 424, 17))
                     for offset, index in enumerate(range(self.start, min(len(SETTINGS_ROWS), self.start+10))))

    @staticmethod
    def adjustment_rects(row):
        return pygame.Rect(367, row.y, 36, row.height), pygame.Rect(410, row.y, 36, row.height)

    def value_rect(self, row, font, display):
        """Right-align measured values with a real gap before the minus button."""
        minus, _ = self.adjustment_rects(row)
        width, height = font.size(display)
        return pygame.Rect(minus.left-8-width, row.y+2, width, height)

    @property
    def back_rect(self):
        return pygame.Rect(381, 238, 66, 19)

    def _change(self, preferences, delta, *, toggle=False):
        name = SETTINGS_ROWS[self.selected][0]
        if name == 'controls':
            self.show_controls(preferences, return_to_settings=True)
            return preferences
        # An explicit On/Off or capped adjustment remains an edit even when the
        # value equals this window's cached preference. Another session may have
        # changed that field; navigation alone must never write cached values.
        self.preference_fields = (name,)
        value = getattr(preferences, name)
        if type(value) is bool:
            value = not value if toggle else delta > 0
        elif name == 'ui_scale':
            value = max(1, min(3, value + delta))
        else:
            value = round(max(0, min(1, value + delta * .1)), 2)
        return replace(preferences, **{name: value})

    def handle(self, event, preferences, transform=None):
        self.preference_fields = ()
        if transform and hasattr(event, 'pos'):
            point = transform.point(event.pos)
            if point is None:
                return self.open, preferences
            event = pygame.event.Event(event.type, {**event.dict, 'pos': point})
        if self.open and self.controls_open:
            close, preferences = self.controls.handle(event, preferences)
            self.preference_fields = self.controls.preference_fields
            if close:
                self.controls_open = False
                self.open = self._controls_return_to_settings
                self._controls_return_to_settings = False
            return True, preferences
        if event.type == pygame.KEYDOWN and event.key == KEYMAP.key('settings'):
            self.open = not self.open
            return True, preferences
        if not self.open:
            return False, preferences
        if event.type == pygame.KEYDOWN:
            if event.key == KEYMAP.key('back'):
                self.open = False
            elif event.key in (pygame.K_UP, pygame.K_DOWN, pygame.K_TAB):
                delta = -1 if event.key == pygame.K_UP or event.key == pygame.K_TAB and getattr(event, 'mod', 0) & pygame.KMOD_SHIFT else 1
                self.selected = (self.selected + delta) % len(SETTINGS_ROWS)
            elif event.key in (pygame.K_HOME, pygame.K_END):
                self.selected = 0 if event.key == pygame.K_HOME else len(SETTINGS_ROWS)-1
            elif event.key in (pygame.K_PAGEUP, pygame.K_PAGEDOWN):
                self.selected = max(0, min(len(SETTINGS_ROWS)-1, self.selected + (-10 if event.key == pygame.K_PAGEUP else 10)))
            elif event.key in (*KEYMAP.keys('decrease', 'settings'), *KEYMAP.keys('increase', 'settings')):
                preferences = self._change(preferences, -1 if event.key == pygame.K_LEFT else 1, toggle=event.key == pygame.K_RETURN)
        elif event.type == pygame.MOUSEMOTION:
            self.hover = event.pos
        elif event.type == pygame.MOUSEWHEEL:
            self.selected = max(0, min(len(SETTINGS_ROWS)-1, self.selected-event.y))
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.back_rect.collidepoint(event.pos):
                self.open = False
            else:
                for index, rect in self.row_rects():
                    if rect.collidepoint(event.pos):
                        self.selected = index
                        minus, plus = self.adjustment_rects(rect)
                        name = SETTINGS_ROWS[index][0]
                        if minus.collidepoint(event.pos):
                            preferences = self._change(preferences, -1)
                        elif plus.collidepoint(event.pos) or name == 'controls':
                            preferences = self._change(preferences, 1)
                        elif type(getattr(preferences, name)) is bool:
                            preferences = self._change(preferences, 1, toggle=True)
                        break
        return True, preferences

    def draw(self, surface, font, preferences):
        if self.controls_open:
            self.controls.draw(surface, font)
            return
        pygame.draw.rect(surface, (20, 23, 33), (18, 20, 444, 243))
        pygame.draw.rect(surface, (127, 112, 87), (18, 20, 444, 243), 1)
        def text(value, x, y, color=(177, 183, 193)):
            surface.blit(font.render(value, False, color), (x, y))
        text(f'SETTINGS / LOOT  {self.selected+1}/{len(SETTINGS_ROWS)}  PAUSED', 28, 29, (237, 215, 169))
        text('Show ground: visibility. Auto-Loot: nearby pickup only.', 28, 43)
        for index, rect in self.row_rects():
            name, label = SETTINGS_ROWS[index]
            value = getattr(preferences, name, None)
            display = 'Open' if name == 'controls' else (('On' if value else 'Off') if type(value) is bool else '×'.join(str(size) for size in game_window_size(value)) if name == 'ui_scale' else f'{value:.0%}')
            color = (242, 220, 147) if index == self.selected else (177, 183, 193)
            if index == self.selected or self.hover and rect.collidepoint(self.hover):
                pygame.draw.rect(surface, (43, 45, 52), rect)
            text(('> ' if index == self.selected else '  ') + label, rect.x, rect.y+2, color)
            value_rect = self.value_rect(rect, font, display)
            text(display, value_rect.x, value_rect.y, color)
            signs = ('Open', 'Open') if name == 'controls' else ('Off', 'On') if type(value) is bool else ('-', '+')
            for sign, button in zip(signs, self.adjustment_rects(rect)):
                pygame.draw.rect(surface, (95, 97, 108), button, 1)
                text(sign, button.x+6, button.y+2, color)
        text('Arrows/Tab select | Left/Right change | Esc back', 28, 240)
        pygame.draw.rect(surface, (127, 112, 87), self.back_rect, 1)
        text('Back', self.back_rect.x+10, self.back_rect.y+3)
