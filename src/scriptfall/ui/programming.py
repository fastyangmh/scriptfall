"""Programming panels and controls, independent of the persistent game host."""
from pathlib import Path
import textwrap
import re
import pygame
from scriptfall.ui.bindings import KEYMAP
from scriptfall.scripting.reference import CATEGORIES, entries
from scriptfall.scripting.runtime import ScriptRuntime, ScriptState
from scriptfall.scripting.templates import TEMPLATES, ensure_starter
from scriptfall.ui.editor import CodeEditor
from scriptfall.game.commands import Stop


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

    @property
    def expanded(self) -> bool:
        return self.examples_visible or self.editor_visible or self.console_visible or self.reference_visible

    @property
    def captures_keyboard(self) -> bool:
        return (self.detached or self.examples_visible or self.editor_visible or self.reference_visible) and self.focused

    @property
    def size(self) -> tuple[int, int]:
        return (640, 400) if self.expanded and not self.detached else (480, 270)

    def sync_text_input(self, *, suspended=False, reset=False, external_active=False):
        """Own SDL text entry explicitly across title/game and focus transitions."""
        active = external_active or ((self.editor_visible or self.examples_visible) and self.focused and not suspended)
        if reset or active != self._text_input_active:
            (pygame.key.start_text_input if active else pygame.key.stop_text_input)()
            self._text_input_active = active

    def focus_pointer(self, x, y):
        if self.examples_visible:
            self.focused = True
            return
        self.focused = bool(y >= 270 and (self.editor_visible or self.reference_visible)
                            and x < (420 if self.console_visible else 640))

    def handle(self, event, runtime: ScriptRuntime, game, application=None) -> bool:
        """Return True when coding controls consume input before gameplay."""
        try:
            return self._handle(event, runtime, game, application)
        except (OSError, ValueError, OverflowError) as error:
            game.logs.append('[Editor] ' + str(error))
            return True

    def open_examples(self, game):
        from scriptfall.ui.example_browser import ExampleBrowser
        if self.browser is None:
            self.browser = ExampleBrowser(self.editor)
        self.browser.bind(self.editor, game)
        self.examples_visible = self.focused = True
        self.editor_visible = self.console_visible = self.reference_visible = False

    def _handle(self, event, runtime: ScriptRuntime, game, application=None) -> bool:
        if self.examples_visible and self.focused:
            self.browser.bind(self.editor, game)
            result = self.browser.handle(event)
            if result in ('back', 'loaded'):
                self.examples_visible = False
                self.editor_visible = True
            return True
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and self.editor_visible and self.focused and not self.detached:
            if 0 <= event.pos[0] < 100 and 287 <= event.pos[1] < 303:
                self.open_examples(game)
                return True
        if event.type == pygame.KEYDOWN:
            key = event.key
            if key == KEYMAP.key('back') and self.captures_keyboard:
                self.editor_visible = self.reference_visible = self.console_visible = self.focused = False
            elif key == KEYMAP.key('programming_window'):
                self.editor_visible = not self.editor_visible
                self.focused = self.editor_visible
                if self.editor_visible:
                    self.editor.refresh()
                    self.reference_visible = False
                    self.console_visible = True
                    game.commands.drain()
                    game.commands.submit(Stop())
            elif key == KEYMAP.key('run_script'):
                # Run reads disk. Unsaved buffers never override external files.
                if self.editor.dirty:
                    game.logs.append(KEYMAP.hint('[Editor] Unsaved buffer: Ctrl/Cmd+S before {run_script}. Running the saved file.'))
                if runtime.run():
                    game.logs.append('[Python] Your script is running.')
            elif key == KEYMAP.key('pause_script'):
                if runtime.state == ScriptState.RUNNING:
                    runtime.pause()
                else:
                    runtime.resume()
                game.commands.drain()
                game.commands.submit(Stop())
            elif key == KEYMAP.key('pause_simulation'):
                self.simulation_paused = not self.simulation_paused
            elif key == KEYMAP.key('step_simulation'):
                self.simulation_paused = True
                self.step_requested = True
            elif key == KEYMAP.key('stop_script'):
                runtime.stop()
                game.commands.drain()
                game.commands.submit(Stop())
            elif key == KEYMAP.key('api_reference'):
                self.reference_visible = not self.reference_visible
                self.focused = self.reference_visible
                if self.reference_visible:
                    self.editor_visible = False
                    self.console_visible = True
            elif key == KEYMAP.key('template') and self.editor_visible:
                name = tuple(TEMPLATES)[self.template_index]
                self.template_index = (self.template_index + 1) % len(TEMPLATES)
                self.editor.template(name)
                game.logs.append(f'[Editor] {name} template in buffer; Ctrl+Z undo, Ctrl/Cmd+S explicitly replaces saved code.')
            elif key == KEYMAP.key('events'):
                self.event_mode = not self.event_mode
                self.console_visible = True
                self.console_scroll = 0
            elif key == KEYMAP.key('console') and not self.captures_keyboard:
                self.console_visible = not self.console_visible
            elif self.editor_visible and self.focused and KEYMAP.save_shortcut(event):
                try:
                    self.editor.save(overwrite_external=bool(event.mod & pygame.KMOD_SHIFT))
                    game.logs.append('[Editor] Saved ' + str(self.editor.path))
                except (OSError, ValueError) as error:
                    game.logs.append('[Editor] ' + str(error))
            elif self.reference_visible and self.focused:
                action = KEYMAP.action(event, 'reference')
                if action in ('previous_category', 'next_category'):
                    self.category = (self.category + (-1 if action == 'previous_category' else 1)) % len(CATEGORIES)
                    self.reference_scroll = 0
                elif action in ('scroll_up', 'scroll_down', 'page_up', 'page_down'):
                    delta = {'scroll_up': -1, 'scroll_down': 1, 'page_up': -12, 'page_down': 12}[action]
                    self.reference_scroll = max(0, self.reference_scroll + delta)
                return True
            elif self.editor_visible and self.focused:
                self.editor.handle(event)
                return True
            elif self.console_visible and KEYMAP.action(event, 'reference') in ('page_up', 'page_down'):
                self.console_scroll = max(0, self.console_scroll + (10 if KEYMAP.matches(event, 'page_up', 'reference') else -10))
                return True
            else:
                return False
            if application and not self.detached:
                application.set_preferences(automation=runtime.state == ScriptState.RUNNING,
                                            editor_visible=self.editor_visible, console_visible=self.console_visible)
            return True
        if self.editor_visible and self.focused and event.type in (pygame.TEXTINPUT, pygame.MOUSEWHEEL):
            self.editor.handle(event)
            return True
        return False

    def _reference_lines(self, columns=57) -> list[str]:
        result = [f'API 1.0 | {CATEGORIES[self.category]}', 'Tab: category | arrows / PgUp/PgDn: scroll', '']
        for entry in self.catalog:
            if entry.category == CATEGORIES[self.category]:
                for line in (entry.signature, 'Returns: ' + entry.returns, entry.description, 'Example:', *entry.example.splitlines()):
                    result.extend(textwrap.wrap(line, columns, replace_whitespace=False) or [''])
                result.append('')
        return result

    @staticmethod
    def programming_rect(size):
        return pygame.Rect(0, 92, size[0] - 160, size[1] - 92)

    def draw(self, surface, game, runtime: ScriptRuntime, font, hud_font=None, gameplay_hud=True,
             detached_layout=False) -> None:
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
        pygame.draw.rect(surface, (19, 22, 32), (surface.get_width() - 160, 28, 160, surface.get_height() - 28) if detached_layout else (480, 0, 160, 270))
        text('SCRIPT DEBUG', 486, 8)
        debug = [f'State: {runtime.state}', f'Tick: {game.ticks}',
                 f'Last tick: {runtime.last_execution_tick}', f'Last: {runtime.last_execution_ms:.2f}ms',
                 f'Executions: {runtime.executions}', 'Simulation: ' + ('Paused' if self.simulation_paused else 'Running'),
                 'Queue: ' + (', '.join(type(c).__name__ for c in game.commands.pending()) or 'empty'),
                 KEYMAP.hint('{pause_simulation} sim pause / {step_simulation} step'), KEYMAP.hint('{stop_script} stop / {console} console'), KEYMAP.hint('{events} log / event view')]
        debug_spacing = line_height if detached_layout else 13
        for index, line in enumerate(debug):
            text(line[:max(12, 148 // max(1, font.size('M')[0]))], 486, 25 + index * debug_spacing)
        if runtime.last_error:
            error_y = 25 + len(debug) * debug_spacing + 8 if detached_layout else 170
            text('Last error:', 486, error_y, (255, 130, 130))
            location, exception = error_summary(runtime.last_error)
            columns = max(12, (148 if detached_layout else surface.get_width() - 492) // max(1, font.size('M')[0]))
            error_lines = textwrap.wrap(location, columns)[:2] + textwrap.wrap(exception, columns)[:5]
            for index, line in enumerate(error_lines):
                text(line, 486, error_y + line_height + index * line_height, (255, 160, 150))
        left = self.programming_rect(surface.get_size()) if detached_layout else pygame.Rect(0, 270, 420 if self.console_visible else 640, surface.get_height() - 270)
        if self.examples_visible:
            self.browser.bind(self.editor, game)
            self.browser.draw(surface, left if detached_layout else surface.get_rect(), font, runtime)
        elif self.editor_visible:
            self.editor.draw(surface, left, font)
            if not self.detached:
                text("Examples (click)", left.x + 5, left.y + 17, (245, 220, 150))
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
            rect = left if detached_layout else pygame.Rect(420, 270, 220, surface.get_height() - 270)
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
