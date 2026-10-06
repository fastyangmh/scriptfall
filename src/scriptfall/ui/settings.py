"""Small keyboard-driven comfort panel, persisted by the application host."""
from dataclasses import replace
import pygame
from scriptfall.ui.bindings import KEYMAP

OPTIONS = (('master_volume', 'Master volume'), ('music_volume', 'Music volume'),
           ('effects_volume', 'Effects volume'), ('ui_volume', 'UI volume'),
           ('screen_shake', 'Screen shake'), ('damage_numbers', 'Damage numbers'),
           ('reduced_flashes', 'Reduced flashes'), ('smooth_camera', 'Smooth camera'),
           ('ui_scale', 'Window / UI scale'), ('fullscreen', 'Fullscreen'))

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

    def handle(self, event, preferences):
        if self.open and self.controls_open:
            close, preferences = self.controls.handle(event, preferences)
            if close:
                self.controls_open = False
            return True, preferences
        if event.type == pygame.KEYDOWN and event.key == KEYMAP.key('settings'):
            self.open = not self.open
            return True, preferences
        if not self.open:
            return False, preferences
        if event.type == pygame.KEYDOWN:
            if event.key == KEYMAP.key('back'):
                self.open = False
            elif event.key in (KEYMAP.key('previous', 'settings'), KEYMAP.key('next', 'settings')):
                self.selected = (self.selected + (-1 if event.key == KEYMAP.key('previous', 'settings') else 1)) % len(SETTINGS_ROWS)
            elif event.key in (*KEYMAP.keys('decrease', 'settings'), *KEYMAP.keys('increase', 'settings')):
                name = SETTINGS_ROWS[self.selected][0]
                if name == 'controls':
                    self.controls_open = True
                    return True, preferences
                value = getattr(preferences, name)
                delta = -1 if event.key == KEYMAP.key('decrease', 'settings') else 1
                if type(value) is bool:
                    value = not value
                elif name == 'ui_scale':
                    value = max(1, min(3, value + delta))
                else:
                    value = round(max(0, min(1, value + delta * .1)), 2)
                preferences = replace(preferences, **{name: value})
        return True, preferences

    def draw(self, surface, font, preferences):
        if self.controls_open:
            self.controls.draw(surface, font)
            return
        pygame.draw.rect(surface, (20, 23, 33), (65, 25, 350, 210))
        pygame.draw.rect(surface, (127, 112, 87), (65, 25, 350, 210), 1)
        surface.blit(font.render(KEYMAP.hint('SETTINGS / LOOT   {settings} close', 'settings'), False, (237, 215, 169)), (80, 36))
        for row, (name, label) in enumerate(SETTINGS_ROWS[max(0, self.selected - 8):max(0, self.selected - 8) + 10], start=max(0, self.selected - 8)):
            value = getattr(preferences, name, None)
            value = 'Enter to open' if name == 'controls' else (('On' if value else 'Off') if type(value) is bool else f'{value:g}x' if name == 'ui_scale' else f'{value:.0%}')
            color = (242, 220, 147) if row == self.selected else (177, 183, 193)
            surface.blit(font.render(f'{">" if row == self.selected else " "} {label}: {value}', False, color), (80, 60 + (row - max(0, self.selected - 8)) * 16))
        surface.blit(font.render(KEYMAP.hint('{previous}/{next} select | {decrease}/{increase} change', 'settings'), False, (177, 183, 193)), (80, 226))
