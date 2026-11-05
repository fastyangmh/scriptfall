"""Editor file safety, real pygame input routing, pause/step and preferences."""
import pygame
import pytest
import scriptfall
from scriptfall.application import Application
from scriptfall.game.simulation import Simulation
from scriptfall.scripting.runtime import ScriptRuntime, ScriptState
from scriptfall.scripting.templates import STARTER
from scriptfall.ui.editor import CodeEditor, EditorConflict
from scriptfall.ui.programming import ProgrammingUI
from tests.support.controls import launch_session


def key(value, mod=0):
    return pygame.event.Event(pygame.KEYDOWN, key=value, mod=mod)


@pytest.fixture
def display(monkeypatch):
    monkeypatch.setenv('SDL_VIDEODRIVER', 'dummy')
    pygame.init()
    pygame.display.set_mode((640, 480))
    yield
    pygame.quit()


@pytest.fixture
def editor(tmp_path):
    path = tmp_path / 'player.py'
    path.write_text('hello\nworld\n')
    return CodeEditor(path)


def test_editor_multiline_selection_clipboard_indent_and_undo(editor, display, monkeypatch):
    copied = []
    monkeypatch.setattr(pygame.scrap, "put_text", copied.append)
    editor.move_cursor(5)
    editor.handle(key(pygame.K_RIGHT, pygame.KMOD_SHIFT))
    assert editor.selection == (5, 6)
    editor.handle(key(pygame.K_c, pygame.KMOD_CTRL))
    assert copied == ['\n']
    editor.handle(pygame.event.Event(pygame.TEXTINPUT, text='!\n'))
    assert editor.text == 'hello!\nworld\n'
    editor.handle(key(pygame.K_z, pygame.KMOD_CTRL))
    assert editor.text == 'hello\nworld\n'
    editor.handle(key(pygame.K_a, pygame.KMOD_CTRL))
    editor.handle(pygame.event.Event(pygame.TEXTINPUT, text='def update():'))
    editor.handle(key(pygame.K_RETURN))
    assert editor.text == 'def update():\n    '
    editor.handle(pygame.event.Event(pygame.TEXTINPUT, text='pass'))
    editor.save()
    assert editor.path.read_text() == 'def update():\n    pass'
    assert not editor.dirty


def test_editor_vertical_horizontal_scroll_selection_delete(editor, display):
    editor.anchor, editor.cursor = 0, len(editor.text)
    editor.insert('\n'.join('x' * 90 for _ in range(40)))
    assert editor.scroll > 0 and editor.column_scroll > 0
    editor.handle(key(pygame.K_PAGEUP))
    assert editor.row_column()[0] == 25
    editor.handle(key(pygame.K_HOME))
    assert editor.row_column()[1] == 0
    editor.handle(key(pygame.K_END, pygame.KMOD_SHIFT))
    editor.handle(key(pygame.K_DELETE))
    assert editor.text.splitlines()[25] == ''
    editor.handle(pygame.event.Event(pygame.MOUSEWHEEL, y=10))
    assert editor.scroll == 0


def test_external_edit_conflict_requires_explicit_overwrite(editor):
    editor.insert('# buffer\n')
    editor.path.write_text('# external edit')
    assert not editor.refresh()
    with pytest.raises(EditorConflict):
        editor.save()
    assert editor.path.read_text() == '# external edit'
    editor.save(overwrite_external=True)
    assert editor.path.read_text() == editor.text
    editor.path.write_text('# next external revision')
    assert editor.refresh()
    assert editor.text == '# next external revision'


def test_deleted_external_file_preserved_until_explicit_save(editor):
    editor.path.unlink()
    with pytest.raises(EditorConflict):
        editor.save()
    editor.save(overwrite_external=True)
    assert editor.path.read_text() == editor.text


def test_template_only_changes_buffer_and_is_undoable(editor):
    old = editor.text
    editor.template('Basic Combat')
    assert editor.text == STARTER and editor.path.read_text() == old
    editor.handle(key(pygame.K_z, pygame.KMOD_CTRL))
    assert editor.text == old


def test_programming_controls_reference_and_panel_render(display, tmp_path):
    game = Simulation()
    scriptfall.bind(game)
    path = tmp_path / 'player.py'
    ui = ProgrammingUI(path)
    runtime = ScriptRuntime(path, game.logs.append, auto_start=False)
    assert ui.handle(key(pygame.K_F4), runtime, game)
    assert ui.editor_visible and ui.console_visible and ui.captures_keyboard
    assert ui.handle(key(pygame.K_F5), runtime, game)
    assert runtime.state == ScriptState.RUNNING
    ui.handle(key(pygame.K_F6), runtime, game)
    assert runtime.state == ScriptState.PAUSED
    ui.handle(pygame.event.Event(pygame.KEYUP, key=pygame.K_F6), runtime, game)
    ui.handle(key(pygame.K_F6), runtime, game)
    assert runtime.state == ScriptState.RUNNING
    ui.handle(key(pygame.K_F7), runtime, game)
    assert ui.simulation_paused
    ui.handle(key(pygame.K_F8), runtime, game)
    assert ui.step_requested
    ui.handle(key(pygame.K_F9), runtime, game)
    assert runtime.state == ScriptState.STOPPED
    ui.handle(key(pygame.K_F10), runtime, game)
    assert ui.reference_visible and not ui.editor_visible
    ui.handle(key(pygame.K_RIGHTBRACKET), runtime, game)
    assert ui.category == 1
    ui.handle(key(pygame.K_F12), runtime, game)
    assert ui.event_mode
    surface = pygame.Surface(ui.size)
    font = pygame.font.SysFont('monospace', 11)
    ui.draw(surface, game, runtime, font)
    assert surface.get_at((422, ui.editor_rect(ui.size).y + 25))[:3] == (12, 16, 24)


def test_editor_does_not_route_text_to_gameplay(display, tmp_path):
    game = Simulation()
    scriptfall.bind(game)
    ui = ProgrammingUI(tmp_path / 'player.py', editor_visible=True)
    runtime = ScriptRuntime(ui.editor.path, game.logs.append, auto_start=False)
    assert ui.handle(key(pygame.K_w), runtime, game)
    assert ui.handle(pygame.event.Event(pygame.TEXTINPUT, text='wasd123'), runtime, game)
    assert ui.editor.text.startswith('wasd123')
    assert not game.commands.pending()


def test_ui_save_and_external_reload_runs_updated_strategy(display, tmp_path):
    game = Simulation()
    scriptfall.bind(game)
    ui = ProgrammingUI(tmp_path / 'player.py', editor_visible=True)
    runtime = ScriptRuntime(ui.editor.path, game.logs.append, auto_start=False)
    ui.handle(key(pygame.K_a, pygame.KMOD_CTRL), runtime, game)
    ui.handle(pygame.event.Event(pygame.TEXTINPUT, text='def update():\n    print("editor version")\n'), runtime, game)
    ui.handle(key(pygame.K_s, pygame.KMOD_CTRL), runtime, game)
    ui.handle(key(pygame.K_F5), runtime, game)
    runtime.update()
    assert '[Python] editor version' in game.logs
    ui.editor.path.write_text('def update():\n    print("external version")\n')
    runtime.update()
    assert '[Python] external version' in game.logs
    ui.editor.refresh()
    assert 'external version' in ui.editor.text


def test_current_preferences_persist_and_missing_editor_preferences_default(tmp_path):
    from sqlalchemy import text
    database = tmp_path / 'save.sqlite3'
    app = Application.open(database)
    character_id = app.state.character_id
    app.set_preferences(editor_visible=True, console_visible=True, automation=True)
    app.close()
    restored = Application.open(database)
    assert restored.state.character_id == character_id
    assert restored.preferences.editor_visible and restored.preferences.console_visible
    assert restored.preferences.automation
    # Current-schema missing settings exercise defaults, not a historical migration.
    with restored.repository.database.engine.begin() as connection:
        connection.execute(text("DELETE FROM settings WHERE key IN ('editor_visible', 'console_visible')"))
    restored.repository.database.close()
    legacy = Application.open(database)
    assert legacy.state.character_id == character_id
    assert not legacy.preferences.editor_visible and not legacy.preferences.console_visible
    legacy.set_preferences(editor_visible=True)
    assert legacy.save()
    legacy.close()


def test_real_host_routes_editor_save_run_and_resizes(monkeypatch, tmp_path):
    from scriptfall.ui import app
    monkeypatch.setenv('SDL_VIDEODRIVER', 'dummy')
    game = Simulation()
    monkeypatch.setattr(app, 'Simulation', lambda *a, **k: game)
    path = tmp_path / 'player.py'
    shells = []
    original_shell = app.ProgrammingWindow
    def create_shell(*args, **kwargs):
        shell = original_shell(*args, **kwargs)
        shell.focused_id = shell.main.id
        shells.append(shell)
        return shell
    monkeypatch.setattr(app, 'ProgrammingWindow', create_shell)
    frame = 0
    def events():
        nonlocal frame
        frame += 1
        if frame == 1:
            return [key(pygame.K_F4)]
        if frame == 2:
            batch = [key(pygame.K_a, pygame.KMOD_CTRL),
                pygame.event.Event(pygame.TEXTINPUT, text='from scriptfall import player, world\ndef update():\n    print("in-game")\n    enemy = world.nearest_enemy()\n    if enemy: player.attack(enemy)\n'),
                key(pygame.K_s, pygame.KMOD_CTRL), key(pygame.K_F5)]
            for event in batch:
                event.window = shells[0].window
            return batch
        return []
    monkeypatch.setattr(pygame.event, 'get', events)
    class Clock:
        def tick(self, fps):
            return 100
    monkeypatch.setattr(pygame.time, 'Clock', Clock)
    sizes = []
    monkeypatch.setattr(pygame.display, 'flip', lambda: sizes.append(pygame.display.get_surface().get_size()))
    monkeypatch.setattr('sys.argv', ['scriptfall', '--training', '--script', str(path), '--frames', '3'])
    launch_session(tmp_path)
    assert '[Python] in-game' in game.logs
    assert 'in-game' in path.read_text()
    assert sizes == [(1280, 720)] * 3
    assert shells[0].window is None
    assert game.player.x > 65


def test_real_host_simulation_pause_step_is_exactly_one_tick(monkeypatch, tmp_path):
    from scriptfall.ui import app
    monkeypatch.setenv('SDL_VIDEODRIVER', 'dummy')
    game = Simulation()
    monkeypatch.setattr(app, 'Simulation', lambda *a, **k: game)
    frames = iter([[key(pygame.K_F7), key(pygame.K_F5)], [key(pygame.K_F8)], []])
    monkeypatch.setattr(pygame.event, 'get', lambda: next(frames, []))
    class Clock:
        def tick(self, fps):
            return 100
    monkeypatch.setattr(pygame.time, 'Clock', Clock)
    monkeypatch.setattr('sys.argv', ['scriptfall', '--training', '--script', str(tmp_path / 'player.py'), '--frames', '3'])
    launch_session(tmp_path)
    assert game.ticks == 1


def test_real_host_launch_panel_preferences_round_trip(monkeypatch, tmp_path):
    monkeypatch.setenv('SDL_VIDEODRIVER', 'dummy')
    database = tmp_path / 'saved.sqlite3'
    path = tmp_path / 'player.py'
    monkeypatch.setattr('sys.argv', ['scriptfall', '--database', str(database), '--script', str(path),
                                   '--editor', '--console', '--frames', '1'])
    launch_session(tmp_path)
    restored = Application.open(database)
    assert restored.preferences.editor_visible and restored.preferences.console_visible
    restored.close()


def test_editor_size_limit_allows_replacing_selected_large_source(tmp_path, display):
    path = tmp_path / 'player.py'
    path.write_text('x' * 262144)
    editor = CodeEditor(path)
    with pytest.raises(ValueError):
        editor.handle(pygame.event.Event(pygame.TEXTINPUT, text='!'))
    editor.handle(key(pygame.K_a, pygame.KMOD_CTRL))
    editor.handle(pygame.event.Event(pygame.TEXTINPUT, text='def update():\n    pass\n'))
    editor.save()
    assert path.read_text() == 'def update():\n    pass\n'

@pytest.mark.parametrize('value', [
    'abcdefghijklmnopqrstuvwxyz', 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', '0123456789',
    "_ = + - * / % . , : ; ' \" ( ) [ ] { } < > ! # \\ `", '# 自動戰鬥',
])
def test_committed_text_and_keydown_do_not_duplicate(editor, display, value):
    editor.handle(key(pygame.K_a, pygame.KMOD_SHIFT))
    editor.anchor, editor.cursor = 0, len(editor.text)
    editor.handle(pygame.event.Event(pygame.TEXTINPUT, text=value))
    assert editor.text == value
    editor.save()
    assert editor.path.read_text(encoding='utf-8') == value


@pytest.mark.parametrize('modifier', [pygame.KMOD_CTRL, pygame.KMOD_GUI])
def test_os_shortcuts_selection_replace_and_undo(editor, display, modifier):
    original = editor.text
    editor.handle(key(pygame.K_a, modifier))
    editor.handle(pygame.event.Event(pygame.TEXTINPUT, text='wasd'))
    assert editor.text == 'wasd'
    editor.handle(key(pygame.K_z, modifier))
    assert editor.text == original


def test_text_input_lifecycle_and_shortcut_routing(tmp_path, display, monkeypatch):
    path = tmp_path / 'player.py'; path.write_text('')
    game = Simulation(); runtime = ScriptRuntime(path, game.logs.append)
    panel = ProgrammingUI(path)
    calls = []
    monkeypatch.setattr(pygame.key, 'start_text_input', lambda: calls.append('start'))
    monkeypatch.setattr(pygame.key, 'stop_text_input', lambda: calls.append('stop'))
    panel.sync_text_input()
    panel.handle(key(pygame.K_F4), runtime, game)
    panel.sync_text_input(); panel.sync_text_input()
    assert calls == ['stop', 'start']
    for letter in 'wasd`':
        assert panel.handle(key(pygame.K_w), runtime, game)
        assert panel.handle(pygame.event.Event(pygame.TEXTINPUT, text=letter), runtime, game)
    assert panel.editor.text == 'wasd`'
    assert panel.console_visible
    assert not any(type(c).__name__ == 'Move' for c in game.commands.drain())
    panel.handle(key(pygame.K_s, pygame.KMOD_GUI), runtime, game)
    assert path.read_text() == 'wasd`'
    panel.sync_text_input(suspended=True)
    panel.sync_text_input()
    panel.focus_pointer(10, 10); panel.sync_text_input()
    assert calls[-3:] == ['stop', 'start', 'stop']
    assert not panel.handle(key(pygame.K_w), runtime, game)
    runtime.stop()

    # The real host suppresses held arrows until a fresh press after game focus.
    from scriptfall.ui import app
    monkeypatch.setattr(app, 'Simulation', lambda *a, **k: game)
    shells = []
    original_shell = app.ProgrammingWindow
    def create_shell(*args, **kwargs):
        shell = original_shell(*args, **kwargs)
        shell.focused_id = shell.main.id
        shells.append(shell)
        return shell
    monkeypatch.setattr(app, 'ProgrammingWindow', create_shell)
    frame = 0
    def events():
        nonlocal frame
        frame += 1
        if frame == 1:
            return [key(pygame.K_F4)]
        if frame == 2:
            event = key(pygame.K_UP)
            event.window = shells[0].window
            return [event]
        if frame == 3:
            return [pygame.event.Event(pygame.WINDOWFOCUSGAINED, window=shells[0].main)]
        event = key(pygame.K_UP); event.window = shells[0].main
        return [pygame.event.Event(pygame.KEYUP, key=pygame.K_UP), event]
    monkeypatch.setattr(pygame.event, 'get', events)
    class HeldKeys:
        def __getitem__(self, value):
            return value == pygame.K_UP
    monkeypatch.setattr(pygame.key, 'get_pressed', HeldKeys)
    class Clock:
        def tick(self, fps):
            return 100
    monkeypatch.setattr(pygame.time, 'Clock', Clock)
    positions = []
    initial = game.snapshot().player.position
    monkeypatch.setattr(pygame.display, 'flip', lambda: positions.append(game.snapshot().player.position))
    monkeypatch.setattr('sys.argv', ['scriptfall', '--training', '--script', str(path), '--frames', '4', '--no-audio'])
    launch_session(tmp_path)
    assert positions[:2] == [initial, initial]
    assert positions[2] == initial  # stale global arrow never resumes movement
    assert positions[3][1] < initial[1]


def test_font_roles_monospace_glyphs_and_line_spacing(editor, display):
    from scriptfall.ui.fonts import ui_font, programming_font
    font = programming_font()
    assert len({font.metrics(c)[0][4] for c in '0O1lI_[]{}()=;:'}) == 1
    for left, right in [('0', 'O'), ('1', 'l'), ('l', 'I'), (':', ';'), (',', '.')]:
        assert pygame.image.tobytes(font.render(left, False, 'white'), 'RGBA') != pygame.image.tobytes(font.render(right, False, 'white'), 'RGBA')
    assert ui_font().render('Agyp_:0', False, 'white').get_bounding_rect().height <= 12
    assert ui_font(10).render('Agyp_:0', False, 'white').get_bounding_rect().height <= 9
    assert ui_font(14).render('Agyp_:0', False, 'white').get_bounding_rect().height <= 13
    canvas = pygame.Surface((640,400))
    editor.anchor, editor.cursor = 0, len(editor.text)
    editor.insert('# 自動戰鬥')
    editor.draw(canvas,pygame.Rect(0,270,420,130),font)
    assert editor.visible_rows == (130-34)//max(12,font.get_linesize())
