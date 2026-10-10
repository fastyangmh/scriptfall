"""Native presentation/input shell around the shared programming controller.

The display-module game window remains the release host's primary window. The
small from_display_module bridge is only used for its SDL identity and focus;
all secondary rendering uses the public Window surface API.
"""
from dataclasses import replace
import ctypes
from time import perf_counter
import warnings
import pygame
from scriptfall.ui.bindings import KEYMAP
from scriptfall.persistence.mappers import Preferences

from scriptfall.ui.programming import PANELS
INPUT_EVENTS = (pygame.KEYDOWN, pygame.KEYUP, pygame.TEXTINPUT, pygame.TEXTEDITING,
                pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP, pygame.MOUSEMOTION,
                pygame.MOUSEWHEEL)


def display_bounds():
    """Ask the loaded SDL for usable rectangles, including negative monitor origins.

    pygame exposes desktop sizes but not origins. Failure deliberately disables
    saved placement: SDL then chooses a visible position on the current desktop.
    No independent SDL library or native window manager is initialized.
    """
    class Rect(ctypes.Structure):
        _fields_ = [(name, ctypes.c_int) for name in ('x', 'y', 'w', 'h')]
    try:
        library = ctypes.CDLL(pygame.base.__file__)
        library.SDL_GetNumVideoDisplays.restype = ctypes.c_int
        library.SDL_GetDisplayUsableBounds.argtypes = [ctypes.c_int, ctypes.POINTER(Rect)]
        library.SDL_GetDisplayUsableBounds.restype = ctypes.c_int
        result = []
        for index in range(library.SDL_GetNumVideoDisplays()):
            rect = Rect()
            if library.SDL_GetDisplayUsableBounds(index, ctypes.byref(rect)) == 0:
                result.append(pygame.Rect(rect.x, rect.y, rect.w, rect.h))
        return result
    except (OSError, AttributeError):
        return []


def safe_geometry(preferences, bounds, main_rect=None):
    size = (preferences.programming_width, preferences.programming_height)
    position = (preferences.programming_x, preferences.programming_y)
    # Require the entire client area and a title-bar margin on one current display.
    if None not in position:
        rect = pygame.Rect(position, size).inflate(0, 48)
        if any(bound.contains(rect) for bound in bounds):
            return size, position
    if main_rect is not None:
        for bound in bounds:
            for x in (main_rect.right + 12, main_rect.left - size[0] - 12):
                candidate = pygame.Rect(x, max(bound.y + 24, main_rect.y), *size)
                if bound.contains(candidate.inflate(0, 48)):
                    return size, candidate.topleft
    if bounds:
        bound = bounds[0]
        size = (max(480, min(size[0], bound.w)), max(320, min(size[1], bound.h - 48)))
        return size, (bound.x + (bound.w - size[0]) // 2, bound.y + 24)
    return size, pygame.WINDOWPOS_UNDEFINED


class ProgrammingWindow:
    def __init__(self, ui, preferences=None):
        self.ui = ui
        self.preferences = preferences or Preferences()
        self.ui.editor.set_font_size(self.preferences.editor_font_size)
        self.window = None
        self.main = None
        self.visible = False
        self.minimized = False
        self.fallback = False
        self.focused_id = None
        self.panel = self.preferences.programming_panel
        self.last_draw = 0.0
        self.render_ms = 0.0
        self.redraw = True
        self.command_keys = set()
        self.ui.cancel_drag()
        self.ui.detached = True
        self.ui.focused = False
        try:
            self.refresh_main()
            self.focused_id = self.main.id if self.main.focused else None
        except (pygame.error, AttributeError) as error:
            self.fallback = True
            self.ui.detached = False
            self.failure = str(error)

    def refresh_main(self):
        # Compatibility bridge until title/recovery also migrate to Window.
        with warnings.catch_warnings():
            warnings.simplefilter('ignore', DeprecationWarning)
            self.main = pygame.Window.from_display_module()

    @property
    def game_focused(self):
        return self.focused_id == self.main.id if self.main else pygame.key.get_focused()

    def select(self, panel):
        self.ui.cancel_drag()
        self.ui.debug_menu = None
        self.panel = panel
        if panel not in PANELS:
            raise ValueError('Unknown programming panel')
        self.ui.examples_visible = panel == 'Examples'
        if panel != 'Examples' and self.ui.browser:
            self.ui.browser.cancel()
        self.ui.editor_visible = panel == 'Editor'
        self.ui.reference_visible = panel == 'API'
        self.ui.console_visible = panel in ('Console', 'Events')
        self.ui.event_mode = panel == 'Events'
        self.ui.focused = self.visible and self.focused_id == self.window.id
        self.redraw = True

    def remember(self, application=None):
        preferences = application.preferences if application else self.preferences
        fields = dict(editor_visible=self.visible, console_visible=self.visible,
                      programming_panel='Editor' if self.panel == 'Examples' else self.panel,
                      editor_font_size=self.ui.editor.font_size)
        if self.window:
            width, height = self.window.size
            x, y = self.window.position
            fields.update(programming_width=max(480, min(7680, width)),
                          programming_height=max(320, min(4320, height)),
                          programming_x=x, programming_y=y)
        updated = replace(preferences, **fields)
        self.preferences = updated
        if application and updated != application.preferences:
            application.set_preferences(presentation=updated)

    def open(self, game, application=None, panel=None):
        if self.fallback:
            return False
        try:
            if self.window is None:
                bounds = display_bounds()
                main_rect = pygame.Rect(self.main.position, self.main.size)
                size, position = safe_geometry(self.preferences, bounds, main_rect)
                self.window = pygame.Window('Scriptfall Programming', size=size,
                                            position=position, resizable=True, hidden=True)
                self.window.minimum_size = (480, 320)
                self.window.get_surface()  # Verify software rendering before choosing detached UX.
            self.window.show()
            if self.minimized:
                self.window.restore()
                self.minimized = False
            self.window.focus()
            self.visible = True
            self.focused_id = self.window.id
            self.ui.layout_size = self.window.size
            self.select(panel or self.panel)
            if self.panel == 'Examples':
                self.ui.open_examples(game)
            try:
                self.ui.editor.refresh()
            except OSError as error:
                game.logs.append(f'[Editor] {error}')
            self.ui.sync_text_input(reset=True)
            self.remember(application)
            return True
        except (pygame.error, AttributeError, ValueError) as error:
            if self.window:
                self.window.destroy()
                self.window = None
            self.fallback = True
            self.visible = False
            self.ui.detached = False
            self.ui.editor_visible = self.ui.console_visible = self.ui.focused = True
            game.logs.append(f'[Programming] Detached window unavailable: {error}. Using embedded editor.')
            return False

    def close(self, application=None):
        self.ui.cancel_drag()
        if self.window:
            self.window.hide()
        self.visible = False
        if self.ui.browser:
            self.ui.browser.cancel()
        self.focused_id = None
        self.ui.focused = False
        self.ui.sync_text_input()
        self.remember(application)

    def route(self, event, runtime, game, application=None):
        """Return game/programming/consumed/quit; no domain tick occurs here."""
        target = getattr(event, 'window', None)
        identity = getattr(target, 'id', target)
        # One physical press can cross windows when F4 transfers focus. Its
        # release must unlock the command regardless of the receiving window.
        token = getattr(event, 'key', None)
        self.ui.release_input(event)
        if event.type == pygame.KEYUP:
            self.command_keys.discard(token)
        elif event.type == pygame.KEYDOWN and event.key in tuple(KEYMAP.key(a) for a in (
                'programming_window', 'run_script', 'pause_script', 'pause_simulation',
                'step_simulation', 'stop_script', 'api_reference', 'template', 'events', 'console')):
            if token in self.command_keys or getattr(event, 'repeat', False):
                return 'consumed'
            self.command_keys.add(token)
        if event.type == pygame.QUIT:
            return 'quit'
        if event.type == pygame.WINDOWCLOSE:
            if self.window and identity == self.window.id:
                self.close(application)
                return 'consumed'
            if self.main and identity == self.main.id:
                return 'quit'
            return 'consumed'
        if event.type == pygame.WINDOWMINIMIZED:
            if self.main and identity in (None, self.main.id):
                self.focused_id = None
                self.ui.focused = False
                self.ui.sync_text_input(suspended=True, reset=True)
                return 'consumed'
            if self.window and identity == self.window.id:
                self.minimized = True
                self.focused_id = None
                self.ui.focused = False
                self.ui.sync_text_input(suspended=True, reset=True)
                return 'consumed'
        if self.fallback:
            if event.type == pygame.WINDOWFOCUSGAINED:
                self.focused_id = identity
                self.ui.sync_text_input(suspended=not self.game_focused, reset=True)
            elif event.type == pygame.WINDOWFOCUSLOST:
                if self.focused_id == identity:
                    self.focused_id = None
                self.ui.sync_text_input(suspended=True, reset=True)
            if event.type in INPUT_EVENTS and not self.game_focused:
                return 'consumed'
            return 'game'
        if event.type in (pygame.WINDOWFOCUSGAINED, pygame.WINDOWFOCUSLOST):
            if event.type == pygame.WINDOWFOCUSGAINED:
                self.focused_id = identity
            elif self.focused_id == identity:
                self.focused_id = None
            self.ui.focused = bool(self.visible and self.window and self.focused_id == self.window.id)
            self.ui.sync_text_input(reset=True)
            return 'consumed'
        if self.window and identity == self.window.id:
            if event.type == pygame.WINDOWMINIMIZED:
                self.minimized = True
            elif event.type in (pygame.WINDOWRESTORED, pygame.WINDOWMAXIMIZED):
                self.minimized = False
            if event.type in (pygame.WINDOWMOVED, pygame.WINDOWRESIZED, pygame.WINDOWSIZECHANGED):
                # Save geometry on close/quit, avoiding SQLite writes during dragging.
                self.redraw = True
            if event.type in INPUT_EVENTS:
                if not self.visible or self.focused_id != self.window.id:
                    return 'consumed'
                self.ui.layout_size = self.window.size
                previous_panel = self.panel
                if (event.type == pygame.KEYDOWN and event.key == KEYMAP.key('programming_window')
                        and not self.ui.examples_visible and self.ui.guard.action is None):
                    self.open(game, application)
                else:
                    self.ui.handle(event, runtime, game, application)
                if self.ui.hide_requested:
                    self.ui.hide_requested = False
                    self.close(application)
                else:
                    self.panel = self.ui.active_panel
                    if self.panel != previous_panel:
                        self.remember(application)
                self.redraw = True
                self.ui.sync_text_input()
                return 'programming'
            return 'consumed'
        if identity is not None and self.main and identity != self.main.id:
            return 'consumed'
        # Untagged synthetic input belongs to the primary window. Real SDL input
        # always carries a window; do not guess its destination from last focus.
        if event.type in INPUT_EVENTS and not self.game_focused:
            return 'consumed'
        if event.type == pygame.KEYDOWN and event.key in (KEYMAP.key('programming_window'), KEYMAP.key('api_reference'), KEYMAP.key('events'), KEYMAP.key('console')):
            panel = {KEYMAP.key('programming_window'): None, KEYMAP.key('api_reference'): 'API', KEYMAP.key('events'): 'Events', KEYMAP.key('console'): 'Console'}[event.key]
            self.open(game, application, panel)
            return 'consumed'
        return 'game'

    def draw(self, game, runtime, font):
        if not self.visible or self.window is None or self.minimized:
            return
        now = perf_counter()
        # 15 Hz for live tick/log data; immediate repaint for editing and resize.
        if not self.redraw and now - self.last_draw < 1 / 15:
            return
        start = perf_counter()
        surface = self.window.get_surface()
        surface.fill((15, 18, 27))
        self.ui.draw(surface, game, runtime, font, gameplay_hud=False, detached_layout=True)
        self.window.flip()
        self.last_draw = now
        self.redraw = False
        self.render_ms = (perf_counter() - start) * 1000

    def shutdown(self, application=None):
        self.ui.cancel_drag()
        self.remember(application)
        self.ui.focused = False
        self.ui.sync_text_input(suspended=True)
        if self.window:
            self.window.destroy()
            self.window = None
        self.visible = False
