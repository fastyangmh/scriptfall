"""Keyboard and pointer parity for both programming layouts and guarded edits."""
import pygame
import pytest
import scriptfall
from tests.support.controls import launch_session

from scriptfall.game.commands import MoveTo
from scriptfall.game.simulation import Simulation
from scriptfall.scripting.runtime import ScriptRuntime, ScriptState
from scriptfall.ui.programming import PANELS, ProgrammingUI
from scriptfall.ui.programming_window import ProgrammingWindow


def key(value, mod=0, **kwargs):
    return pygame.event.Event(pygame.KEYDOWN, key=value, mod=mod, **kwargs)


def release(value, **kwargs):
    return pygame.event.Event(pygame.KEYUP, key=value, **kwargs)


@pytest.fixture
def session(tmp_path, monkeypatch):
    monkeypatch.setenv('SDL_VIDEODRIVER', 'dummy')
    pygame.display.init()
    pygame.font.init()
    pygame.display.set_mode((960, 540))
    game = Simulation()
    scriptfall.bind(game)
    ui = ProgrammingUI(tmp_path / 'player.py', editor_visible=True)
    runtime = ScriptRuntime(ui.editor.path, game.logs.append, auto_start=False)
    yield ui, game, runtime
    runtime.stop()
    pygame.quit()


def tap(ui, value, runtime, game, mod=0):
    ui.handle(key(value, mod), runtime, game)
    ui.handle(release(value), runtime, game)


@pytest.mark.parametrize('detached', [False, True])
def test_all_five_tabs_have_matching_keyboard_and_mouse_routes(session, detached):
    ui, game, runtime = session
    ui.detached = detached
    ui.layout_size = (640, 480) if detached else ui.size
    for expected in PANELS[1:] + PANELS[:1]:
        tap(ui, pygame.K_TAB, runtime, game, pygame.KMOD_CTRL)
        assert ui.active_panel == expected
    tap(ui, pygame.K_TAB, runtime, game, pygame.KMOD_CTRL | pygame.KMOD_SHIFT)
    assert ui.active_panel == 'Examples'
    tabs, _ = ui.chrome_rects(ui.layout_size, detached=detached)
    for panel, rect in tabs.items():
        ui.handle(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=rect.center), runtime, game)
        ui.handle(pygame.event.Event(pygame.MOUSEBUTTONUP, button=1), runtime, game)
        assert ui.active_panel == panel
    assert runtime.state == ScriptState.STOPPED
    assert not game.commands.pending()


def test_control_tab_and_examples_shortcut_do_not_enter_editor_text(session):
    ui, game, runtime = session
    before = ui.editor.text
    tap(ui, pygame.K_TAB, runtime, game)  # Plain Tab stays indentation.
    assert ui.editor.text == '    ' + before
    tap(ui, pygame.K_o, runtime, game, pygame.KMOD_GUI)
    assert ui.examples_visible and ui.browser.search.searching
    ui.handle(pygame.event.Event(pygame.TEXTINPUT, text='wasd1234qe # 台灣'), runtime, game)
    assert ui.browser.search.text == 'wasd1234qe # 台灣'
    assert ui.editor.text == '    ' + before
    assert not game.commands.pending()


@pytest.mark.parametrize('detached', [False, True])
def test_toolbar_uses_semantic_actions_for_run_pause_stop_step_and_save(session, detached):
    ui, game, runtime = session
    ui.detached = detached
    ui.layout_size = (640, 480) if detached else ui.size
    ui.editor.replace_buffer('def update():\n    pass\n')
    _, buttons = ui.chrome_rects(ui.layout_size, detached=detached)
    def click(action):
        event = pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=buttons[action].center)
        assert ui.handle(event, runtime, game)
        ui.handle(pygame.event.Event(pygame.MOUSEBUTTONUP, button=1), runtime, game)
    click('save_script')
    assert not ui.editor.dirty
    click('run_script')
    assert runtime.state == ScriptState.RUNNING
    click('pause_script')
    assert runtime.state == ScriptState.PAUSED
    click('pause_script')
    assert runtime.state == ScriptState.RUNNING
    click('pause_simulation')
    assert ui.simulation_paused
    click('step_simulation')
    assert ui.step_requested and ui.simulation_paused
    click('stop_script')
    assert runtime.state == ScriptState.STOPPED
    assert game.ticks == 0


def test_keyboard_and_toolbar_repeats_without_flag_do_not_repeat_actions(session):
    ui, game, runtime = session
    for _ in range(3):
        ui.handle(key(pygame.K_F7), runtime, game)
    assert ui.simulation_paused
    tap(ui, pygame.K_F7, runtime, game)  # Still held at the start: no activation.
    assert ui.simulation_paused
    tap(ui, pygame.K_F7, runtime, game)
    assert not ui.simulation_paused
    _, buttons = ui.chrome_rects(ui.size)
    click = pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=buttons['pause_simulation'].center)
    ui.handle(click, runtime, game)
    ui.handle(click, runtime, game)
    assert ui.simulation_paused
    ui.handle(pygame.event.Event(pygame.MOUSEBUTTONUP, button=1), runtime, game)
    ui.handle(click, runtime, game)
    assert not ui.simulation_paused


def test_opening_programming_preserves_existing_python_navigation(session):
    ui, game, runtime = session
    ui.editor_visible = ui.focused = False
    game.commands.submit(MoveTo(300, 105))
    ui.handle(key(pygame.K_F4), runtime, game)
    assert game.commands.pending() == (MoveTo(300, 105),)
    game.tick()
    position = game.player.x
    ui.focus_pointer(20, 380)
    tap(ui, pygame.K_TAB, runtime, game, pygame.KMOD_CTRL)
    game.tick()
    assert game.player.x > position


def test_dirty_template_modal_blocks_runtime_and_requires_fresh_confirmation(session):
    ui, game, runtime = session
    ui.editor.insert('# unsaved\n')
    before = ui.editor.text, ui.editor.path.read_text()
    tap(ui, pygame.K_F11, runtime, game)
    assert ui.guard.action is not None
    for value in (pygame.K_F5, pygame.K_F7):
        tap(ui, value, runtime, game)
    tap(ui, pygame.K_TAB, runtime, game, pygame.KMOD_CTRL)
    assert runtime.state == ScriptState.STOPPED and not ui.simulation_paused
    assert ui.active_panel == 'Editor'
    assert before == (ui.editor.text, ui.editor.path.read_text())
    # Cancel remains a single inner operation; it cannot also hide the editor.
    ui.handle(key(pygame.K_ESCAPE), runtime, game)
    ui.handle(key(pygame.K_ESCAPE), runtime, game)
    assert ui.guard.action is None and ui.editor_visible and ui.focused
    ui.handle(release(pygame.K_ESCAPE), runtime, game)
    tap(ui, pygame.K_F11, runtime, game)
    tap(ui, pygame.K_DOWN, runtime, game)  # Discard buffer, do not overwrite disk.
    tap(ui, pygame.K_RETURN, runtime, game)
    assert ui.guard.action is None and ui.editor.text != before[0]
    assert ui.editor.path.read_text() == before[1]


def test_example_search_filters_preview_and_load_are_keyboard_complete(session):
    ui, game, runtime = session
    ui.open_examples(game)
    browser = ui.browser
    tap(ui, pygame.K_TAB, runtime, game)
    assert browser.focus == 'category'
    tap(ui, pygame.K_RIGHT, runtime, game)
    assert browser.category
    tap(ui, pygame.K_TAB, runtime, game)
    assert browser.focus == 'class_id'
    tap(ui, pygame.K_RIGHT, runtime, game)
    assert browser.class_id
    tap(ui, pygame.K_BACKSPACE, runtime, game, pygame.KMOD_CTRL)
    assert not browser.category and not browser.class_id
    tap(ui, pygame.K_TAB, runtime, game)
    assert browser.focus == 'list'
    tap(ui, pygame.K_DOWN, runtime, game)
    assert browser.selected_id
    tap(ui, pygame.K_RETURN, runtime, game)
    assert browser.preview
    # A press creates a confirmation. Missing-repeat backend copies cannot load.
    before = ui.editor.text
    ui.handle(key(pygame.K_RETURN), runtime, game)
    ui.handle(key(pygame.K_RETURN), runtime, game)
    assert browser.menu is not None and ui.editor.text == before
    ui.handle(release(pygame.K_RETURN), runtime, game)
    tap(ui, pygame.K_RETURN, runtime, game)
    assert ui.editor_visible and not ui.examples_visible
    assert ui.editor.text == browser.catalog.text(browser.selected_id)
    assert runtime.state == ScriptState.STOPPED


def test_detached_repeat_guard_survives_focus_changes_and_editor_literal_console_key(session):
    ui, game, runtime = session
    shell = ProgrammingWindow(ui)
    try:
        shell.open(game)
        window = shell.window
        shell.route(key(pygame.K_F7, window=window), runtime, game)
        shell.route(pygame.event.Event(pygame.WINDOWFOCUSLOST, window=window), runtime, game)
        shell.route(pygame.event.Event(pygame.WINDOWFOCUSGAINED, window=window), runtime, game)
        shell.route(key(pygame.K_F7, window=window), runtime, game)
        assert ui.simulation_paused
        shell.route(release(pygame.K_F7, window=window), runtime, game)
        shell.route(key(pygame.K_F7, window=window), runtime, game)
        assert not ui.simulation_paused
        shell.route(key(pygame.K_BACKQUOTE, window=window), runtime, game)
        shell.route(pygame.event.Event(pygame.TEXTINPUT, text='`', window=window), runtime, game)
        assert ui.editor_visible and ui.editor.text.startswith('`')
    finally:
        shell.shutdown()


def test_focus_transferring_function_key_is_released_by_receiving_window(session):
    ui, game, runtime = session
    shell = ProgrammingWindow(ui)
    try:
        shell.focused_id = shell.main.id
        shell.route(key(pygame.K_F4, window=shell.main), runtime, game)
        assert shell.visible
        shell.route(release(pygame.K_F4, window=shell.window), runtime, game)
        shell.close()
        shell.route(pygame.event.Event(pygame.WINDOWFOCUSGAINED, window=shell.main), runtime, game)
        assert shell.route(key(pygame.K_F4, window=shell.main), runtime, game) == 'consumed'
        assert shell.visible and ui.captures_keyboard
    finally:
        shell.shutdown()


@pytest.mark.parametrize('fallback', [False, True])
def test_minimized_main_requires_focus_gain_before_accepting_fresh_input(session, fallback):
    ui, game, runtime = session
    shell = ProgrammingWindow(ui)
    try:
        shell.fallback = fallback
        ui.detached = not fallback
        shell.focused_id = shell.main.id
        minimized = pygame.event.Event(pygame.WINDOWMINIMIZED, window=shell.main)
        assert shell.route(minimized, runtime, game) == 'consumed'
        assert not shell.game_focused and not ui.focused
        assert shell.route(release(pygame.K_RIGHT, window=shell.main), runtime, game) == 'consumed'
        assert shell.route(key(pygame.K_RIGHT, window=shell.main), runtime, game) == 'consumed'
        shell.route(pygame.event.Event(pygame.WINDOWRESTORED, window=shell.main), runtime, game)
        assert not shell.game_focused
        assert shell.route(key(pygame.K_RIGHT, window=shell.main), runtime, game) == 'consumed'
        shell.route(pygame.event.Event(pygame.WINDOWFOCUSGAINED, window=shell.main), runtime, game)
        assert shell.game_focused
        assert shell.route(key(pygame.K_RIGHT, window=shell.main), runtime, game) == 'game'
        assert not game.commands.pending()
    finally:
        shell.shutdown()


def test_programming_chrome_rejects_blank_negative_and_outside_clicks(session):
    ui, game, runtime = session
    ui.detached = True
    ui.layout_size = (480, 320)
    panel, state = ui.active_panel, runtime.state
    for point in ((-1, 5), (480, 5), (100, -1), (325, 35), (1, 26)):
        ui.handle(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=point), runtime, game)
        ui.handle(pygame.event.Event(pygame.MOUSEBUTTONUP, button=1), runtime, game)
    assert ui.active_panel == panel and runtime.state == state
    assert not game.commands.pending()


def test_editor_narrow_viewport_keeps_cursor_visible_and_exposes_long_lines(session):
    ui, _, _ = session
    editor = ui.editor
    editor.replace_buffer('prefix_' + 'x' * 180 + '_suffix')
    canvas = pygame.Surface((480, 320))
    rect = pygame.Rect(0, 92, 320, 228)
    font = pygame.font.SysFont('monospace', 14)
    editor.draw(canvas, rect, font)
    editor.handle(key(pygame.K_END))
    column = editor.row_column()[1] - editor.column_scroll
    assert 0 <= column < editor.visible_columns
    assert 30 + column * font.size('M')[0] < rect.width
    editor.handle(key(pygame.K_HOME))
    assert editor.column_scroll == 0
    editor.handle(pygame.event.Event(pygame.MOUSEWHEEL, x=0, y=-8, mod=pygame.KMOD_SHIFT))
    assert editor.column_scroll == 24 and editor.scroll == 0
    editor.handle(pygame.event.Event(pygame.MOUSEWHEEL, x=-3, y=0))
    assert editor.column_scroll == 15
    before = editor.text
    editor.draw(canvas, rect, font)
    assert editor.text == before and editor.column_scroll == 15


def test_real_embedded_host_scales_toolbar_clicks_and_returns_world_focus(tmp_path, monkeypatch):
    from scriptfall.ui import app
    from scriptfall.ui.display import DisplayTransform
    monkeypatch.setenv('SDL_VIDEODRIVER', 'dummy')
    monkeypatch.setenv('SDL_AUDIODRIVER', 'dummy')
    monkeypatch.setattr(pygame.display, 'get_desktop_sizes', lambda: [(1600, 1400)])
    game = Simulation()
    game.enemies.clear()
    monkeypatch.setattr(app, 'Simulation', lambda *args, **kwargs: game)
    shells = []
    original = app.ProgrammingWindow
    def embedded(*args, **kwargs):
        shell = original(*args, **kwargs)
        shell.fallback = True
        shell.ui.detached = False
        shell.focused_id = shell.main.id
        shells.append(shell)
        return shell
    monkeypatch.setattr(app, 'ProgrammingWindow', embedded)
    class Clock:
        def tick(self, fps):
            return 100
    monkeypatch.setattr(pygame.time, 'Clock', Clock)
    path = tmp_path / 'embedded.py'
    path.write_text('def update():\n    pass\n')
    states, positions, sizes = [], [], []
    activated = []
    original_activate = ProgrammingUI.activate
    def activate(ui, action, runtime, game, application=None):
        result = original_activate(ui, action, runtime, game, application)
        activated.append((action, runtime.state))
        return result
    monkeypatch.setattr(ProgrammingUI, 'activate', activate)
    def pointer(logical):
        ui = shells[0].ui
        transform = DisplayTransform(ui.size, pygame.display.get_surface().get_size())
        x = transform.rect.x + logical[0] * transform.scale
        y = transform.rect.y + logical[1] * transform.scale
        return (round(x), round(y))
    frame = 0
    def events():
        nonlocal frame
        frame += 1
        ui = shells[0].ui
        tabs, buttons = ui.chrome_rects(ui.size)
        action = {2: 'run_script', 3: 'pause_script', 4: 'pause_script', 5: 'stop_script'}.get(frame)
        logical = buttons[action].center if action else ((50, 50) if frame == 6 else tabs['Editor'].center if frame == 9 else None)
        if logical is not None:
            pos = pointer(logical)
            return [pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=pos),
                    pygame.event.Event(pygame.MOUSEBUTTONUP, button=1, pos=pos)]
        if frame == 7:
            return [key(pygame.K_RIGHT)]
        if frame == 8:
            return [release(pygame.K_RIGHT)]
        if frame == 10:
            return [key(pygame.K_w), pygame.event.Event(pygame.TEXTINPUT, text='wasd1234qe # 台灣')]
        return []
    monkeypatch.setattr(pygame.event, 'get', events)
    def capture():
        states.append(shells[0].ui.focused)
        positions.append(game.snapshot().player.position)
        sizes.append(pygame.display.get_surface().get_size())
    monkeypatch.setattr(pygame.display, 'flip', capture)
    monkeypatch.setattr('sys.argv', ['scriptfall', '--training', '--editor', '--scale', '2', '--no-audio',
                                   '--script', str(path), '--frames', '10'])
    launch_session(tmp_path)
    assert sizes == [(1280, 720)] * 10  # Opening the editor preserves the window.
    assert activated[:4] == [('run_script', ScriptState.RUNNING), ('pause_script', ScriptState.PAUSED),
                              ('pause_script', ScriptState.RUNNING), ('stop_script', ScriptState.STOPPED)]
    assert states[5] is False and states[8] is True
    assert positions[6][0] > positions[5][0]
    assert positions[9] == positions[8]
    assert 'wasd1234qe # 台灣' in shells[0].ui.editor.text


@pytest.mark.parametrize('size', [(480, 320), (640, 520), (960, 600)])
def test_detached_layout_tabs_toolbar_and_modal_fit_supported_sizes(session, size):
    ui, game, runtime = session
    ui.detached = True
    ui.editor.insert('# dirty\n')
    ui.activate('template', runtime, game)
    canvas = pygame.Surface(size)
    ui.draw(canvas, game, runtime, pygame.font.Font(None, 14), gameplay_hud=False, detached_layout=True)
    tabs, buttons = ui.chrome_rects(size, detached=True)
    assert all(canvas.get_rect().contains(rect) for rect in (*tabs.values(), *buttons.values(), ui.editor_rect(size)))
    assert ui.guard.menu.visible_rows(ui.editor_rect(size).height) >= 1
    assert game.ticks == 0
