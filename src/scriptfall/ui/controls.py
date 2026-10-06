"""Compact settings-owned binding editor; Enter/Esc/arrows always recover."""
from dataclasses import replace
import pygame
from scriptfall.ui.bindings import KEYMAP, ACTION_REGISTRY, DEFAULT_BINDINGS


class ControlsPanel:
    def __init__(self):
        self.selected = 0
        self.mode = 'list'
        self.proposed = None
        self.message = ''
        self.actions = tuple(ACTION_REGISTRY)

    @property
    def action(self):
        return self.actions[self.selected]

    def handle(self, event, preferences):
        """Return close request and new preferences. Every event is UI-owned."""
        if event.type == pygame.MOUSEWHEEL and self.mode == 'list':
            self.selected = max(0, min(len(self.actions)-1, self.selected - event.y))
        if event.type not in (pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN):
            return False, preferences
        key = getattr(event, 'key', None)
        if key == pygame.K_ESCAPE:
            if self.mode == 'list':
                return True, preferences
            self.mode = 'list'; self.proposed = None; self.message = 'Cancelled'
            return False, preferences
        if self.mode == 'capture':
            if event.type == pygame.KEYDOWN:
                if getattr(event, 'mod', 0) & (pygame.KMOD_CTRL | pygame.KMOD_GUI | pygame.KMOD_ALT | pygame.KMOD_SHIFT):
                    self.message = 'Use an unmodified key; Shift remains skill aiming'
                    return False, preferences
                candidate = (pygame.key.name(key),)
            else:
                candidate = (f'mouse {event.button}',)
            try:
                KEYMAP.rebind(self.action, candidate)
            except ValueError as error:
                self.message = f'Conflict / unsupported: {error}'
                return False, preferences
            self.proposed = candidate; self.mode = 'confirm'
            self.message = 'Enter applies; Esc cancels'
        elif self.mode in ('confirm', 'reset_one', 'reset_all'):
            if key == pygame.K_RETURN:
                try:
                    stored = () if self.mode == 'reset_all' else KEYMAP.rebind(self.action,
                        DEFAULT_BINDINGS[self.action] if self.mode == 'reset_one' else self.proposed)
                    preferences = replace(preferences, control_bindings=stored)
                    KEYMAP.configure(stored)
                    self.message = 'Saved controls'
                    self.mode = 'list'; self.proposed = None
                except ValueError as error:
                    self.message = f'Conflict: {error}; reset all to recover defaults'
        elif key in (pygame.K_UP, pygame.K_DOWN):
            self.selected = (self.selected + (-1 if key == pygame.K_UP else 1)) % len(self.actions)
            self.message = ''
        elif key == pygame.K_RETURN:
            if ACTION_REGISTRY[self.action].remappable:
                self.mode = 'capture'; self.message = 'Press key or Mouse 2/3; Esc cancels'
            else:
                self.message = 'Fixed navigation / Programming control'
        elif key == pygame.K_r:
            self.mode = 'reset_all'; self.message = 'Reset ALL controls? Enter confirms; Esc cancels'
        elif key == pygame.K_DELETE and ACTION_REGISTRY[self.action].remappable:
            self.mode = 'reset_one'; self.message = 'Reset selected? Enter confirms; Esc cancels'
        return False, preferences

    def draw(self, surface, font):
        pygame.draw.rect(surface, (20, 23, 33), (5, 5, 470, 260))
        def text(value, x, y, color=(177, 183, 193)):
            surface.blit(font.render(value, False, color), (x, y))
        entry = ACTION_REGISTRY[self.action]
        text('CONTROLS   Up/Down or wheel select | Esc back', 12, 12)
        text(f'{entry.category} | {entry.context} | {self.selected+1}/{len(self.actions)}', 12, 30)
        start = max(0, self.selected - 4)
        for row, action in enumerate(self.actions[start:start+8]):
            item = ACTION_REGISTRY[action]
            modified = KEYMAP.bindings[action] != item.default
            color = (242, 220, 147) if action == self.action else (177, 183, 193)
            text(('> ' if action == self.action else '  ') + item.name, 12, 52+row*17, color)
            text(KEYMAP.label(action) + (' *' if modified else '') + ('' if item.remappable else ' fixed'), 275, 52+row*17, color)
        text('Enter rebind | Delete reset one | R reset all', 12, 193)
        if self.proposed:
            text('Proposed: '+ ' / '.join(self.proposed), 12, 210)
        # Wrap status within existing font metrics rather than clipping conflict text.
        words = self.message.split(); line = ''; y = 229
        for word in words:
            if font.size(line+' '+word)[0] > 450:
                text(line, 12, y); y += 14; line = word
            else:
                line = (line+' '+word).strip()
        text(line, 12, y)
