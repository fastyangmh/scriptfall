"""Programming panels and controls, independent of the persistent game host."""
from pathlib import Path
from dataclasses import replace
import textwrap
import re
import pygame
from scriptfall.ui.bindings import KEYMAP, shortcut_key
from scriptfall.scripting.reference import CATEGORIES, entries
from scriptfall.scripting.runtime import ScriptRuntime, ScriptState
from scriptfall.scripting.templates import TEMPLATES, ensure_starter
from scriptfall.ui.editor import CodeEditor
from scriptfall.game.commands import Stop

PANELS = ('Editor', 'Console', 'API', 'Events', 'Examples')
TOOLBAR = (('save_script', 'Save'), ('run_script', 'Run'), ('pause_script', 'Pause Py'),
           ('stop_script', 'Stop Py'), ('pause_simulation', 'Pause game'),
           ('step_simulation', 'Step'), ('template', 'Template'), ('examples', 'Examples'))


def error_summary(traceback):
    """Keep filename/line/type/message visible even when full paths are long."""
    locations = re.findall(r'File "([^"\n]+)", line (\d+)', traceback)
    lines = traceback.strip().splitlines()
    location = f'{Path(locations[-1][0]).name}:{locations[-1][1]}' if locations else 'Script error'
    return location, lines[-1] if lines else ''


class ProgrammingUI:
    def __init__(self, path: Path, *, editor_visible: bool = False, console_visible: bool = False) -> None:
        ensure_starter(path)
        self.editor = CodeEditor(path)
        self.editor.show_feedback = True
        self.editor.set_font_size(14)
        self.editor_visible, self.console_visible = editor_visible, console_visible
        self.examples_visible = False
        self.browser = None
        self.reference_visible = False
        self.focused = editor_visible
        self.detached = False
        self._text_input_active = None
        self.category = self.reference_scroll = self.console_scroll = 0
        self.event_mode = False
        self.simulation_paused = self.step_requested = False
        self.template_index = 0
        self.catalog = entries()
        self.command_keys = set()
        self.command_buttons = set()
        self.layout_size = (640, 520)
        self.hide_requested = False
        self.pointer = None
        self.editor_dragging = False
        self._drag_layout = None
        self.debug_menu = None
        from scriptfall.ui.exit_guard import ExitGuard
        self.guard = ExitGuard(self.editor)

    @property
    def expanded(self) -> bool:
        return self.examples_visible or self.editor_visible or self.console_visible or self.reference_visible

    @property
    def captures_keyboard(self) -> bool:
        return self.expanded and self.focused

    @property
    def size(self) -> tuple[int, int]:
        return (640, 520) if self.expanded and not self.detached else (480, 270)

    @property
    def active_panel(self):
        return ('Examples' if self.examples_visible else 'Editor' if self.editor_visible else
                'API' if self.reference_visible else 'Events' if self.event_mode else 'Console')

    def select_panel(self, panel, game):
        self.cancel_drag()
        self.debug_menu = None
        if panel not in PANELS:
            raise ValueError('Unknown programming panel')
        if self.browser and panel != 'Examples':
            self.browser.cancel()
        self.examples_visible = panel == 'Examples'
        self.editor_visible = panel == 'Editor'
        self.reference_visible = panel == 'API'
        self.console_visible = panel in ('Console', 'Events')
        self.event_mode = panel == 'Events'
        self.focused = True
        if panel == 'Examples':
            self.open_examples(game)

    def cycle_panel(self, game, reverse=False):
        self.select_panel(PANELS[(PANELS.index(self.active_panel) + (-1 if reverse else 1)) % len(PANELS)], game)

    @staticmethod
    def chrome_rects(size, *, detached=False):
        """The only geometry used to render and hit-test tabs and commands."""
        width = size[0] - 160 if detached else size[0]
        top = 0 if detached else 270
        tabs = {panel: pygame.Rect(index * width // len(PANELS), top,
                    (index + 1) * width // len(PANELS) - index * width // len(PANELS) - 2, 24)
                for index, panel in enumerate(PANELS)}
        buttons = {action: pygame.Rect((index % 4) * width // 4 + 2, top + 28 + (index // 4) * 24,
                       width // 4 - 4, 22) for index, (action, _) in enumerate(TOOLBAR)}
        return tabs, buttons

    def editor_rect(self, size):
        return self.programming_rect(size) if self.detached else pygame.Rect(
            0, 362, 420 if self.console_visible and self.editor_visible else size[0], max(1, size[1] - 362))

    def sync_text_input(self, *, suspended=False, reset=False, external_active=False):
        """Own SDL text entry explicitly across title/game and focus transitions."""
        editing = self.editor_visible or (self.examples_visible and self.browser is not None
            and self.browser.search.searching and not self.browser.menu)
        active = external_active or (editing and self.focused and not suspended
            and self.guard.action is None and self.debug_menu is None)
        if suspended or not self.focused or not self.editor_visible or self.guard.action is not None or self.debug_menu:
            self.cancel_drag()
        if reset or active != self._text_input_active:
            (pygame.key.start_text_input if active else pygame.key.stop_text_input)()
            self._text_input_active = active

    def focus_pointer(self, x, y):
        if self.examples_visible:
            self.focused = True
            return
        self.focused = bool(0 <= x < self.layout_size[0] and 270 <= y < self.layout_size[1] and self.expanded)
        if not self.focused:
            self.cancel_drag()

    def cancel_drag(self):
        self.editor_dragging = False
        self._drag_layout = None

    def handle(self, event, runtime: ScriptRuntime, game, application=None) -> bool:
        """Return True when coding controls consume input before gameplay."""
        try:
            self.release_input(event)
            if not self.editor_visible or not self.focused or self.guard.action is not None or self.debug_menu:
                self.cancel_drag()
            if event.type == pygame.MOUSEMOTION:
                self.pointer = event.pos
            if event.type == pygame.KEYDOWN:
                control = bool(getattr(event, 'mod', 0) & (pygame.KMOD_CTRL | pygame.KMOD_GUI))
                guarded = event.key in tuple(KEYMAP.key(action) for action in (
                    'programming_window', 'run_script', 'pause_script', 'pause_simulation',
                    'step_simulation', 'stop_script', 'api_reference', 'template', 'events'))
                guarded |= self.captures_keyboard and ((control and event.key in (pygame.K_TAB, pygame.K_o, pygame.K_s, pygame.K_r, pygame.K_d))
                    or event.key == pygame.K_ESCAPE or ((self.examples_visible or self.guard.action is not None) and event.key == pygame.K_RETURN))
                if guarded:
                    if event.key in self.command_keys or getattr(event, 'repeat', False):
                        return True
                    self.command_keys.add(event.key)
            return self._handle(event, runtime, game, application)
        except (OSError, ValueError, OverflowError) as error:
            self.editor.notify(error, error=True)
            game.logs.append('[Editor] ' + str(error))
            return True

    def release_input(self, event):
        """Observe releases even after changing panels or losing window focus."""
        if event.type == pygame.KEYUP:
            self.command_keys.discard(event.key)
            if self.browser:
                self.browser.command_keys.discard(event.key)
        if event.type == pygame.MOUSEBUTTONUP:
            if event.button == 1:
                self.cancel_drag()
            self.command_buttons.discard(event.button)
            if self.browser:
                self.browser.command_buttons.discard(event.button)
        if event.type in (pygame.WINDOWFOCUSLOST, pygame.WINDOWMINIMIZED,
                          pygame.WINDOWCLOSE, pygame.QUIT):
            self.cancel_drag()

    def activate(self, action, runtime: ScriptRuntime, game, application=None):
        """Semantic programming actions shared by native, embedded and keyboard UI."""
        self.cancel_drag()
        if game.halted and action in ('run_script', 'pause_script', 'pause_simulation', 'step_simulation'):
            runtime.stop()
            self.step_requested = False
            self.editor.notify('Character no longer exists. Save your script, then return to Title.', error=True)
            return True
        if action == 'programming_window':
            self.editor_visible = not self.editor_visible
            self.focused = self.editor_visible
            if self.editor_visible:
                self.editor.refresh()
                self.reference_visible = self.examples_visible = False
                self.console_visible = True
        elif action == 'run_script':
            if self.editor.dirty:
                self.editor.notify(KEYMAP.hint('Unsaved buffer: Ctrl/Cmd+S before {run_script}. Running the saved file.'))
                game.logs.append('[Editor] ' + self.editor.status)
            if runtime.run():
                if not self.editor.dirty:
                    self.editor.notify('Python started from the saved file.')
                game.logs.append('[Python] Your script is running.')
            else:
                self.editor.notify('Saved script could not start. See Python error and Console.', error=True)
        elif action == 'pause_script':
            if runtime.state == ScriptState.RUNNING:
                runtime.pause()
            else:
                runtime.resume()
            game.commands.drain()
            game.commands.submit(Stop())
        elif action == 'pause_simulation':
            self.simulation_paused = not self.simulation_paused
        elif action == 'step_simulation':
            self.simulation_paused = self.step_requested = True
        elif action == 'stop_script':
            runtime.stop()
            game.commands.drain()
            game.commands.submit(Stop())
        elif action == 'api_reference':
            self.select_panel('API', game)
        elif action == 'events':
            self.select_panel('Events', game)
            self.console_scroll = 0
        elif action == 'console':
            self.select_panel('Console', game)
        elif action == 'examples':
            self.open_examples(game)
        elif action == 'template':
            name = tuple(TEMPLATES)[self.template_index]
            if self.guard.request(('template', name)):
                self.apply_template(name, game)
            else:
                self.guard.menu.lines = (f'Replace the buffer with {name}.',
                    'Save writes current changes first; Discard replaces only the buffer. Cancel keeps editing.')
        elif action in ('save_script', 'overwrite_script'):
            self.editor.save(overwrite_external=action == 'overwrite_script')
            game.logs.append('[Editor] Saved ' + str(self.editor.path))
        elif action == 'reload_script':
            if self.guard.request(('reload',)):
                self.reload_editor(game)
            else:
                self.guard.menu.lines = ('Reload the saved file into the editor.',
                    'Save writes this buffer first; Discard reloads disk; Cancel keeps editing.')
        else:
            return False
        if application:
            application.set_preferences(automation=runtime.state == ScriptState.RUNNING,
                **({} if self.detached else dict(editor_visible=self.editor_visible, console_visible=self.console_visible)))
        return True

    def reload_editor(self, game):
        # Read/validate before discarding: a failed reload must retain both versions.
        self.editor.refresh(discard=True)
        game.logs.append('[Editor] ' + self.editor.status)

    def apply_template(self, name, game):
        self.editor.template(name)
        self.template_index = (tuple(TEMPLATES).index(name) + 1) % len(TEMPLATES)
        self.select_panel('Editor', game)
        game.logs.append(f'[Editor] {name} template in buffer; Ctrl+Z undo, Ctrl/Cmd+S saves.')

    def open_examples(self, game):
        self.cancel_drag()
        self.debug_menu = None
        from scriptfall.ui.example_browser import ExampleBrowser
        if self.browser is None:
            self.browser = ExampleBrowser(self.editor)
        self.browser.bind(self.editor, game)
        self.examples_visible = self.focused = True
        self.editor_visible = self.console_visible = self.reference_visible = False

    def _handle(self, event, runtime: ScriptRuntime, game, application=None) -> bool:
        from scriptfall.ui.display import DisplayTransform
        if event.type == pygame.MOUSEWHEEL and not hasattr(event, 'pos'):
            event = pygame.event.Event(event.type, {**event.dict, 'pos': pygame.mouse.get_pos()})
        rect = self.editor_rect(self.layout_size)
        if self.guard.action is not None and self.focused:
            local = event
            if hasattr(event, 'pos'):
                local = pygame.event.Event(event.type, {**event.dict,
                    'pos': (event.pos[0] - rect.x, event.pos[1] - rect.y)})
            choice = self.guard.menu.handle(local, DisplayTransform(rect.size, rect.size))
            action = self.guard.choose(choice)
            if action is not None:
                if action[0] == 'reload':
                    self.reload_editor(game)
                else:
                    self.apply_template(action[1], game)
            return True
        if self.debug_menu is not None and self.focused:
            local = event
            if hasattr(event, 'pos'):
                local = pygame.event.Event(event.type, {**event.dict,
                    'pos': (event.pos[0] - rect.x, event.pos[1] - rect.y)})
            if self.debug_menu.handle(local, DisplayTransform(rect.size, rect.size)) in ('Close', 'Back'):
                self.debug_menu = None
            return True
        if self.examples_visible and self.focused and self.browser.menu:
            self.browser.bind(self.editor, game)
            result = self.browser.handle(event)
            if result == 'loaded':
                self.select_panel('Editor', game)
            return True
        if (self.expanded and event.type == pygame.MOUSEBUTTONDOWN
                and event.button == 1 and self.debug_button(self.layout_size, self.detached).collidepoint(event.pos)):
            self.open_debug(game, runtime)
            return True
        if self.expanded and event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            tabs, buttons = self.chrome_rects(self.layout_size, detached=self.detached)
            for panel, hit in tabs.items():
                if hit.collidepoint(event.pos):
                    if event.button in self.command_buttons:
                        return True
                    self.command_buttons.add(event.button)
                    self.select_panel(panel, game)
                    return True
            for action, hit in buttons.items():
                if hit.collidepoint(event.pos):
                    if event.button in self.command_buttons:
                        return True
                    self.command_buttons.add(event.button)
                    self.focused = True
                    return self.activate(action, runtime, game, application)
        if (self.editor_visible and event.type == pygame.MOUSEBUTTONDOWN
                and event.button == 1 and rect.collidepoint(event.pos)):
            self.focused = True
        if event.type == pygame.KEYDOWN and self.captures_keyboard:
            command_key = shortcut_key(event)
            if command_key == pygame.K_TAB:
                self.cycle_panel(game, bool(getattr(event, 'mod', 0) & pygame.KMOD_SHIFT))
                return True
            if command_key == pygame.K_o:
                self.open_examples(game)
                return True
            if command_key == pygame.K_d:
                self.open_debug(game, runtime)
                return True
            if self.editor_visible and command_key == pygame.K_r:
                return self.activate('reload_script', runtime, game, application)
            if self.editor_visible and command_key in (pygame.K_EQUALS, pygame.K_PLUS,
                    pygame.K_MINUS, pygame.K_KP_PLUS, pygame.K_KP_MINUS, pygame.K_0):
                size = 14 if command_key == pygame.K_0 else max(10, min(28,
                    self.editor.font_size + (-2 if command_key in (pygame.K_MINUS, pygame.K_KP_MINUS) else 2)))
                self.editor.set_font_size(size)
                if application and application.preferences.editor_font_size != size:
                    application.set_preferences(presentation=replace(application.preferences, editor_font_size=size))
                return True
        if self.examples_visible and self.focused:
            self.browser.bind(self.editor, game)
            result = self.browser.handle(event)
            if result in ('back', 'loaded'):
                self.select_panel('Editor', game)
            return True
        if event.type == pygame.KEYDOWN:
            key = event.key
            if key == KEYMAP.key('back') and self.captures_keyboard:
                self.cancel_drag()
                self.hide_requested = self.detached
                self.editor_visible = self.reference_visible = self.console_visible = self.focused = False
                return True
            if self.captures_keyboard and KEYMAP.save_shortcut(event):
                return self.activate('overwrite_script' if event.mod & pygame.KMOD_SHIFT else 'save_script', runtime, game, application)
            actions = ('programming_window', 'run_script', 'pause_script', 'pause_simulation',
                       'step_simulation', 'stop_script', 'api_reference', 'template', 'events')
            action = next((action for action in actions if key == KEYMAP.key(action)), None)
            if action:
                return self.activate(action, runtime, game, application)
            if key == KEYMAP.key('console') and not self.captures_keyboard:
                return self.activate('console', runtime, game, application)
            if self.reference_visible and self.focused:
                action = KEYMAP.action(event, 'reference')
                if action in ('previous_category', 'next_category'):
                    self.category = (self.category + (-1 if action == 'previous_category' else 1)) % len(CATEGORIES)
                    self.reference_scroll = 0
                elif action in ('scroll_up', 'scroll_down', 'page_up', 'page_down'):
                    self.reference_scroll = max(0, self.reference_scroll +
                        {'scroll_up': -1, 'scroll_down': 1, 'page_up': -12, 'page_down': 12}[action])
                return True
            if self.editor_visible and self.focused:
                self.editor.handle(event)
                return True
            if self.console_visible and self.focused:
                if key in (pygame.K_UP, pygame.K_DOWN, pygame.K_PAGEUP, pygame.K_PAGEDOWN):
                    self.console_scroll = max(0, self.console_scroll +
                        {pygame.K_UP: 1, pygame.K_DOWN: -1, pygame.K_PAGEUP: 10, pygame.K_PAGEDOWN: -10}[key])
                return True
        if self.focused and event.type == pygame.MOUSEWHEEL:
            if self.reference_visible:
                self.reference_scroll = max(0, self.reference_scroll - event.y * 3)
            elif self.editor_visible:
                self.editor.handle(event)
            elif self.console_visible:
                self.console_scroll = max(0, self.console_scroll + event.y * 3)
            return True
        if self.editor_visible and self.focused:
            from scriptfall.ui.fonts import programming_font
            editor_font = getattr(self, '_draw_font', None) or programming_font(14)
            if event.type == pygame.MOUSEMOTION and self.editor_dragging:
                if not getattr(event, 'buttons', (0,))[0] or self._drag_layout != self.detached:
                    self.cancel_drag()
                else:
                    self.editor.click(*event.pos, rect, editor_font, True, clamp=True)
                return True
            if event.type in (pygame.TEXTINPUT, pygame.TEXTEDITING):
                self.editor.handle(event)
                return True
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and rect.collidepoint(event.pos):
                self.editor_dragging = self.editor.click(*event.pos, rect, editor_font,
                    bool(getattr(event, 'mod', pygame.key.get_mods()) & pygame.KMOD_SHIFT))
                self._drag_layout = self.detached if self.editor_dragging else None
                return True
        if (self.reference_visible and self.focused and event.type == pygame.MOUSEBUTTONDOWN
                and event.button == 1 and rect.collidepoint(event.pos) and event.pos[1] < rect.y + 24):
            self.category = (self.category + (-1 if event.pos[0] < rect.centerx else 1)) % len(CATEGORIES)
            self.reference_scroll = 0
            return True
        return self.captures_keyboard and event.type in (pygame.KEYUP, pygame.TEXTINPUT, pygame.TEXTEDITING)

    def _reference_lines(self, columns=57) -> list[str]:
        result = [f'< API 1.0 | {CATEGORIES[self.category]} >',
                  '[ / ] category | arrows / PgUp/PgDn scroll', '']
        for entry in self.catalog:
            if entry.category == CATEGORIES[self.category]:
                for line in (entry.signature, 'Returns: ' + entry.returns, entry.description, 'Example:', *entry.example.splitlines()):
                    result.extend(textwrap.wrap(line, columns, replace_whitespace=False) or [''])
                result.append('')
        return result

    @staticmethod
    def programming_rect(size):
        return pygame.Rect(0, 92, size[0] - 160, size[1] - 92)

    @staticmethod
    def debug_button(size, detached):
        return pygame.Rect(size[0] - 154 if detached else 486,
                           size[1] - 21 if detached else 249, 148, 19)

    def debug_values(self, game, runtime):
        return (f'Python: {runtime.state}',
                'Game: ' + ('Paused' if self.simulation_paused else 'Running') + f' t{game.ticks}',
                f'Last tick: {runtime.last_execution_tick}',
                f'Calls: {runtime.executions} / {runtime.last_execution_ms:.2f}ms',
                'Queue: ' + (', '.join(type(c).__name__ for c in game.commands.pending()) or 'empty'))

    @staticmethod
    def debug_shortcuts():
        return tuple(KEYMAP.hint(hint) for hint in ('{pause_simulation} pause game',
            '{step_simulation} step game', '{stop_script} stop Python', '{console} Console', '{events} Events'))

    def open_debug(self, game, runtime):
        from scriptfall.ui.release import Menu
        self.cancel_drag()
        self.focused = True
        self.debug_menu = Menu('Debug snapshot', ('Close',),
            (f'Read-only snapshot at tick {game.ticks}', *self.debug_values(game, runtime),
             *self.debug_shortcuts(), 'Last error:', runtime.last_error or 'None'), prefer_text=True)

    def draw_debug(self, surface, game, runtime, font, detached):
        from scriptfall.ui.fonts import programming_font
        from scriptfall.ui.navigation import wrapped_lines, elide
        # Code zoom does not shrink the debug viewport or enlarge its chrome.
        font = programming_font(14)
        area = (pygame.Rect(surface.get_width() - 160, 28, 160, surface.get_height() - 28)
                if detached else pygame.Rect(480, 0, 160, 270))
        old_clip = surface.get_clip()
        surface.set_clip(old_clip.clip(area))
        pygame.draw.rect(surface, (19, 22, 32), area)
        x, y = area.x + 6, area.y + 8
        height = max(12, font.get_linesize())
        def line(value, at_y, color=(200, 215, 235)):
            surface.blit(font.render(value, False, color), (x, at_y))
        line('SCRIPT DEBUG', y)
        y += height
        button = self.debug_button(surface.get_size(), detached)
        error_top = button.top - 3*height - 3
        # The fixed-width summary never silently loses a suffix. Complete values
        # and traceback remain available in the read-only snapshot below.
        shortcuts = wrapped_lines(self.debug_shortcuts(), font, area.width - 12)
        state_rows = max(2, (error_top-y)//height - len(shortcuts))
        for value in self.debug_values(game, runtime)[:state_rows]:
            line(elide(value, font, area.width - 12), y)
            y += height
        for value in shortcuts:
            line(value, y)
            y += height
        line('Last error:' if runtime.last_error else 'Last error: none', error_top, (255, 150, 140))
        if runtime.last_error:
            location, exception = error_summary(runtime.last_error)
            line(elide(location, font, area.width - 12), error_top + height, (255, 160, 150))
            line(elide(exception, font, area.width - 12), error_top + 2*height, (255, 160, 150))
        pygame.draw.rect(surface, (38, 46, 62), button)
        surface.blit(programming_font(11).render('Cmd/Ctrl+D details', False, (220, 228, 240)),
                     (button.x + 3, button.y + 2))
        surface.set_clip(old_clip)

    def draw(self, surface, game, runtime: ScriptRuntime, font, hud_font=None, gameplay_hud=True,
             detached_layout=False) -> None:
        self.layout_size = surface.get_size()
        if self.editor_dragging and self._drag_layout != detached_layout:
            self.cancel_drag()
        self._draw_font = font
        line_height = max(12, font.get_linesize())
        def text(value, x, y, color=(200, 215, 235)):
            if detached_layout and x >= 480 and y < 270:
                x, y = x - 480 + surface.get_width() - 160, y + 32
            selected_font = hud_font if hud_font and 367 <= x < 480 and y < 270 else font
            surface.blit(selected_font.render(str(value), False, color), (x, y))
        if gameplay_hud:
            pygame.draw.rect(surface, (15, 14, 23), (367, 117, 112, 47))
            text(f'{runtime.state}', 370, 120, (245, 205, 110))
            text(KEYMAP.hint('{programming_window} code {run_script} run', None), 370, 133)
            text(KEYMAP.hint('{settings} opts {inventory} pack {build_panel} build', None), 370, 146)
        if not self.expanded or (self.detached and not detached_layout):
            return
        self.draw_debug(surface, game, runtime, font, detached_layout)
        left = self.programming_rect(surface.get_size()) if detached_layout else self.editor_rect(surface.get_size())
        if self.examples_visible:
            self.browser.bind(self.editor, game)
            self.browser.draw(surface, left, font, runtime)
        elif self.editor_visible:
            self.editor.draw(surface, left, font)
        elif self.reference_visible:
            pygame.draw.rect(surface, (20, 24, 35), left)
            lines = self._reference_lines(max(12, (left.width - 10) // max(1, font.size('M')[0])))
            rows = max(1, (left.height - 8) // line_height)
            self.reference_scroll = min(self.reference_scroll, max(0, len(lines) - rows))
            old_clip = surface.get_clip()
            surface.set_clip(left)
            for index, line in enumerate(lines[self.reference_scroll:self.reference_scroll + rows]):
                text(line, 5, left.y + 4 + index * line_height)
            surface.set_clip(old_clip)
        else:
            pygame.draw.rect(surface, (20, 24, 35), left)
            for index, line in enumerate(('Observe -> write Python -> run -> observe', KEYMAP.hint('{programming_window} editor | {api_reference} API reference', None), KEYMAP.hint('Ctrl/Cmd+S save script; {run_script} Run/Reload', None), KEYMAP.hint('{pause_script} pause/resume automation; {stop_script} stop', None), KEYMAP.hint('{pause_simulation} pause/resume simulation; {step_simulation} one tick', None), KEYMAP.hint('{template} cycles templates in editor buffer', None), KEYMAP.hint('{events} logs/events; PgUp/PgDn scroll console', None), 'Tutorial: SCRIPTING.md | scripts/examples/', 'Player scripts are trusted local Python.')):
                text(line, 8, 280 + index * 17)
        if self.console_visible:
            rect = (pygame.Rect(420, left.y, 220, left.height)
                    if not detached_layout and self.editor_visible else left)
            pygame.draw.rect(surface, (12, 16, 24), rect)
            text('EVENTS' if self.event_mode else 'CONSOLE', rect.x + 5, rect.y + 3)
            if self.event_mode:
                messages = [f'#{e.id} t{e.tick} {e.type} {e.target_id}' for e in game.events.views()]
            else:
                messages = [line for message in game.logs for line in message.splitlines()]
            columns = max(12, (rect.width - 10) // max(1, font.size('M')[0]))
            lines = [line for message in messages for line in (textwrap.wrap(message, columns, replace_whitespace=False) or [''])]
            rows = max(1, (rect.height - 24) // line_height)
            self.console_scroll = min(self.console_scroll, max(0, len(lines) - rows))
            end = len(lines) - self.console_scroll
            old_clip = surface.get_clip()
            surface.set_clip(rect)
            for index, line in enumerate(lines[max(0, end - rows):end]):
                color = (250, 155, 150) if any(word in line for word in ('Error', 'Traceback', 'File ', 'exception')) else (150, 222, 169) if '[Python]' in line else (218, 184, 146) if '[Combat]' in line else (200, 215, 235)
                text(line, rect.x + 5, rect.y + 21 + index * line_height, color)
            surface.set_clip(old_clip)
        if self.guard.action is not None:
            self.guard.menu.draw(surface.subsurface(left), font)
        elif self.debug_menu is not None:
            self.debug_menu.draw(surface.subsurface(left), font)
        tabs, buttons = self.chrome_rects(surface.get_size(), detached=detached_layout)
        from scriptfall.ui.fonts import programming_font
        chrome_font = programming_font(11)
        locked = self.guard.action is not None or self.debug_menu is not None or bool(self.examples_visible and self.browser and self.browser.menu)
        for panel, rect in tabs.items():
            selected = panel == self.active_panel
            hovered = self.pointer is not None and rect.collidepoint(self.pointer)
            pygame.draw.rect(surface, (48, 64, 89) if selected else (39, 49, 67) if hovered and not locked else (26, 32, 46), rect)
            if selected:
                pygame.draw.line(surface, (220, 228, 240), rect.bottomleft, rect.bottomright, 2)
            surface.blit(chrome_font.render(panel, False, (220, 228, 240)), (rect.x + 4, rect.y + 3))
        for action, label in TOOLBAR:
            rect = buttons[action]
            if action == 'pause_script' and runtime.state == ScriptState.PAUSED:
                label = 'Resume Py'
            elif action == 'pause_simulation' and self.simulation_paused:
                label = 'Resume game'
            hovered = self.pointer is not None and rect.collidepoint(self.pointer)
            pygame.draw.rect(surface, (48, 64, 89) if hovered and not locked else (38, 46, 62), rect)
            surface.blit(chrome_font.render(label, False, (120, 130, 146) if locked else (220, 228, 240)), (rect.x + 4, rect.y + 2))
        top = 0 if detached_layout else 270
        old_clip = surface.get_clip()
        width = surface.get_width() - (160 if detached_layout else 0)
        surface.set_clip(pygame.Rect(0, top + 76, width, 16))
        hint = ('Cmd/Ctrl: R reload +/-/0 size; Ctrl+Tab tabs' if self.editor_visible else
                'Ctrl+Tab tabs | Cmd/Ctrl+O examples | Esc back')
        surface.blit(chrome_font.render(hint,
                                       False, (155, 180, 205)), (4, top + 78))
        surface.set_clip(old_clip)
        if detached_layout:
            pygame.draw.line(surface, (55, 69, 88), (width, 28), (width, surface.get_height()))
