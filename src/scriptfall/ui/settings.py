"""Small keyboard-driven comfort panel, persisted by the application host."""
from dataclasses import replace
import pygame

OPTIONS = (('master_volume', 'Master volume'), ('music_volume', 'Music volume'),
           ('effects_volume', 'Effects volume'), ('ui_volume', 'UI volume'),
           ('screen_shake', 'Screen shake'), ('damage_numbers', 'Damage numbers'),
           ('reduced_flashes', 'Reduced flashes'), ('smooth_camera', 'Smooth camera'),
           ('ui_scale', 'Window / UI scale'), ('fullscreen', 'Fullscreen'))


class SettingsPanel:
    def __init__(self):
        self.open = False
        self.selected = 0

    def handle(self, event, preferences):
        if event.type == pygame.KEYDOWN and event.key == pygame.K_F3:
            self.open = not self.open
            return True, preferences
        if not self.open:
            return False, preferences
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.open = False
            elif event.key in (pygame.K_UP, pygame.K_DOWN):
                self.selected = (self.selected + (-1 if event.key == pygame.K_UP else 1)) % len(OPTIONS)
            elif event.key in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_RETURN):
                name = OPTIONS[self.selected][0]
                value = getattr(preferences, name)
                delta = -1 if event.key == pygame.K_LEFT else 1
                if type(value) is bool:
                    value = not value
                elif name == 'ui_scale':
                    value = max(1, min(3, value + delta))
                else:
                    value = round(max(0, min(1, value + delta * .1)), 2)
                preferences = replace(preferences, **{name: value})
        return True, preferences

    def draw(self, surface, font, preferences):
        pygame.draw.rect(surface, (20, 23, 33), (65, 25, 350, 210))
        pygame.draw.rect(surface, (127, 112, 87), (65, 25, 350, 210), 1)
        surface.blit(font.render('COMFORT / AUDIO   F3 close', False, (237, 215, 169)), (80, 36))
        for row, (name, label) in enumerate(OPTIONS):
            value = getattr(preferences, name)
            value = ('On' if value else 'Off') if type(value) is bool else f'{value:g}x' if name == 'ui_scale' else f'{value:.0%}'
            color = (242, 220, 147) if row == self.selected else (177, 183, 193)
            surface.blit(font.render(f'{">" if row == self.selected else " "} {label}: {value}', False, color), (80, 60 + row * 16))
        surface.blit(font.render('Up/Down select | Left/Right change', False, (177, 183, 193)), (80, 226))
