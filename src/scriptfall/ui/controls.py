"""Settings-owned binding editor with shared drawing and pointer geometry."""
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
        self.focus = 0
        self.confirm_selected = 0
        self.hover = None
        self.preference_fields = ()

    @property
    def action(self):
        return self.actions[self.selected]

    @property
    def start(self):
        return max(0, min(self.selected - 4, len(self.actions) - 7))

    def row_rects(self):
        return tuple((index, pygame.Rect(12, 51 + row * 17, 452, 17))
                     for row, index in enumerate(range(self.start, min(len(self.actions), self.start + 7))))

    def buttons(self):
        names = ('Rebind', 'Reset one', 'Reset all', 'Back') if self.mode == 'list' else (
            ('Cancel',) if self.mode == 'capture' else ('Apply', 'Cancel'))
        width = 452 // len(names)
        return tuple((name, pygame.Rect(12 + i * width, 176, width - 4, 21)) for i, name in enumerate(names))

    def _begin(self, action):
        self.focus = 0
        if action == 'Back':
            return True
        if action in ('Rebind', 'Reset one') and not ACTION_REGISTRY[self.action].remappable:
            self.message = 'Fixed control: arrow movement, recovery and Programming keys cannot be rebound.'
        elif action == 'Rebind':
            self.mode = 'capture'; self.message = 'Press an unmodified key or Mouse 2/3. Esc or Cancel returns.'
        elif action in ('Reset one', 'Reset all'):
            self.mode = 'reset_one' if action == 'Reset one' else 'reset_all'
            self.confirm_selected = 0
            self.message = ('Reset ' + ACTION_REGISTRY[self.action].name + '?' if action == 'Reset one' else
                            'Reset ALL custom controls to defaults?')
        return False

    def _cancel(self):
        self.mode = 'list'; self.proposed = None; self.message = 'Cancelled'; self.focus = 0

    def _apply(self, preferences):
        try:
            stored = () if self.mode == 'reset_all' else KEYMAP.rebind(self.action,
                DEFAULT_BINDINGS[self.action] if self.mode == 'reset_one' else self.proposed)
            preferences = replace(preferences, control_bindings=stored)
            KEYMAP.configure(stored)
            self.preference_fields = ('control_bindings',)
            self.message = 'Saved controls'; self.mode = 'list'; self.proposed = None; self.focus = 0
        except ValueError as error:
            self.message = f'Conflict: {error}. Reset all restores defaults.'
        return preferences

    def handle(self, event, preferences):
        """Return close request and preferences; an initiating click cannot confirm."""
        self.preference_fields = ()
        if event.type == pygame.MOUSEMOTION:
            self.hover = event.pos
        if event.type == pygame.MOUSEWHEEL and self.mode == 'list':
            self.selected = max(0, min(len(self.actions)-1, self.selected - event.y))
            self.focus = 0
        if event.type not in (pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN):
            return False, preferences
        key = getattr(event, 'key', None)
        clicked = None
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            clicked = next((name for name, rect in self.buttons() if rect.collidepoint(event.pos)), None)
        if key == pygame.K_ESCAPE or clicked == 'Cancel':
            if self.mode == 'list':
                return True, preferences
            self._cancel()
            return False, preferences
        if self.mode == 'capture':
            if event.type == pygame.KEYDOWN:
                if getattr(event, 'mod', 0) & (pygame.KMOD_CTRL | pygame.KMOD_GUI | pygame.KMOD_ALT | pygame.KMOD_SHIFT):
                    self.message = 'Use an unmodified key; Shift is reserved for aiming and reverse focus.'
                    return False, preferences
                candidate = (pygame.key.name(key),)
            else:
                candidate = (f'mouse {event.button}',)
            try:
                KEYMAP.rebind(self.action, candidate)
            except ValueError as error:
                self.message = f'Conflict / unsupported: {error}'
                return False, preferences
            self.proposed = candidate; self.mode = 'confirm'; self.confirm_selected = 0
            self.message = f'Change {ACTION_REGISTRY[self.action].name} to {candidate[0].upper()}? Enter / Apply saves; Esc cancels.'
        elif self.mode in ('confirm', 'reset_one', 'reset_all'):
            if key in (pygame.K_TAB, pygame.K_LEFT, pygame.K_RIGHT):
                self.confirm_selected = 1 - self.confirm_selected
            elif clicked == 'Apply' or key == pygame.K_RETURN and self.confirm_selected == 0:
                preferences = self._apply(preferences)
            elif key == pygame.K_RETURN:
                self._cancel()
        elif clicked:
            return self._begin(clicked), preferences
        elif event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1:
                for index, rect in self.row_rects():
                    if rect.collidepoint(event.pos):
                        self.selected = index; self.focus = 0; self.message = ''
                        break
        elif key == pygame.K_TAB:
            self.focus = (self.focus + (-1 if getattr(event, 'mod', 0) & pygame.KMOD_SHIFT else 1)) % 5
        elif key in (pygame.K_UP, pygame.K_DOWN):
            self.selected = (self.selected + (-1 if key == pygame.K_UP else 1)) % len(self.actions)
            self.focus = 0; self.message = ''
        elif key in (pygame.K_PAGEUP, pygame.K_PAGEDOWN, pygame.K_HOME, pygame.K_END):
            self.selected = (0 if key == pygame.K_HOME else len(self.actions)-1 if key == pygame.K_END else
                             max(0, min(len(self.actions)-1, self.selected + (-7 if key == pygame.K_PAGEUP else 7))))
            self.focus = 0
        elif key == pygame.K_RETURN:
            return self._begin(('Rebind', 'Rebind', 'Reset one', 'Reset all', 'Back')[self.focus]), preferences
        elif key == pygame.K_r:
            self._begin('Reset all')
        elif key == pygame.K_DELETE:
            self._begin('Reset one')
        return False, preferences

    def draw(self, surface, font):
        pygame.draw.rect(surface, (20, 23, 33), (5, 5, 470, 260))
        def text(value, x, y, color=(177, 183, 193)):
            surface.blit(font.render(value, False, color), (x, y))
        entry = ACTION_REGISTRY[self.action]
        text('CONTROLS  Arrows / wheel select | Tab focus | Esc back', 12, 12)
        text(f'{entry.category} | {entry.context} | {self.selected+1}/{len(self.actions)}', 12, 30)
        for index, rect in self.row_rects():
            action = self.actions[index]; item = ACTION_REGISTRY[action]
            selected = action == self.action
            if selected or self.hover and rect.collidepoint(self.hover):
                pygame.draw.rect(surface, (43, 45, 52), rect)
            color = (242, 220, 147) if selected else (177, 183, 193)
            text(('> ' if selected else '  ') + item.name, rect.x, rect.y+2, color)
            text(KEYMAP.label(action) + (' *' if KEYMAP.bindings[action] != item.default else '') +
                 ('' if item.remappable else ' fixed'), 275, rect.y+2, color)
        for index, (name, rect) in enumerate(self.buttons()):
            focused = self.focus == index + 1 if self.mode == 'list' else index == self.confirm_selected
            pygame.draw.rect(surface, (237, 215, 169) if focused else (100, 105, 120), rect, 1)
            text(name, rect.x+5, rect.y+4)
        message = self.message or 'Arrows are fixed. Enter rebinds. Delete resets one; R resets all.'
        words = message.split(); lines = []; line = ''
        for word in words:
            if font.size((line+' '+word).strip())[0] > 445:
                lines.append(line); line = word
            else:
                line = (line+' '+word).strip()
        lines.append(line)
        for index, line in enumerate(lines):
            text(line, 12, 205 + index * 13)
