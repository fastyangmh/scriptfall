"""Real Programming event sequences preserve text while selecting across layouts."""
import pygame
import pytest

from scriptfall.game.simulation import Simulation
from scriptfall.scripting.runtime import ScriptRuntime
from scriptfall.ui.fonts import programming_font
from scriptfall.ui.programming import ProgrammingUI
from scriptfall.ui.programming_window import ProgrammingWindow


@pytest.fixture
def session(tmp_path, monkeypatch):
    monkeypatch.setenv('SDL_VIDEODRIVER', 'dummy')
    pygame.display.init()
    pygame.font.init()
    pygame.display.set_mode((960, 640))
    path = tmp_path/'player.py'
    path.write_text('\n'.join('abc def ghi jkl ' + 'x'*80 for _ in range(30)))
    ui = ProgrammingUI(path, editor_visible=True)
    game = Simulation()
    runtime = ScriptRuntime(path, game.logs.append, auto_start=False)
    yield ui, game, runtime
    runtime.stop()
    pygame.quit()


def draw(ui, game, runtime, size, detached=True):
    ui.detached = detached
    surface = pygame.Surface(size)
    ui.draw(surface, game, runtime, programming_font(14), gameplay_hud=False, detached_layout=detached)
    return ui.editor._layout(ui.editor_rect(size), programming_font(14))


def point(editor, font, body, row, column):
    line = editor.text.split('\n')[row]
    return (body.x + font.size(line[editor.column_scroll:column])[0],
            body.y + (row-editor.scroll)*max(12, font.get_linesize()) + 2)


def event(ui, game, runtime, kind, pos=None, **kwargs):
    values = dict(kwargs)
    if pos is not None:
        values['pos'] = pos
    return ui.handle(pygame.event.Event(kind, values), runtime, game)


@pytest.mark.parametrize('size,detached', [((480, 320), True), ((960, 640), True), ((640, 520), False)])
@pytest.mark.parametrize('font_size', [10, 14, 28])
def test_drag_selects_forward_reverse_and_multiple_rows_without_edits(session, size, detached, font_size):
    ui, game, runtime = session
    editor = ui.editor
    editor.set_font_size(font_size)
    font, body, _, _ = draw(ui, game, runtime, size, detached)
    before = editor.text, editor.path.read_bytes(), editor.dirty, editor.history_bytes
    start = point(editor, font, body, 0, 2)
    end = point(editor, font, body, 1, 6)
    expected_end = len(editor.text.split('\n')[0])+1+6
    event(ui, game, runtime, pygame.MOUSEBUTTONDOWN, start, button=1)
    event(ui, game, runtime, pygame.MOUSEMOTION, end, buttons=(1, 0, 0))
    assert editor.selection == (2, expected_end)
    event(ui, game, runtime, pygame.MOUSEBUTTONUP, end, button=1)
    assert not ui.editor_dragging
    event(ui, game, runtime, pygame.MOUSEMOTION, start, buttons=(0, 0, 0))
    assert editor.selection == (2, expected_end)
    event(ui, game, runtime, pygame.MOUSEBUTTONDOWN, end, button=1)
    event(ui, game, runtime, pygame.MOUSEMOTION, start, buttons=(1, 0, 0))
    event(ui, game, runtime, pygame.MOUSEBUTTONUP, start, button=1)
    assert editor.selection == (2, expected_end) and editor.cursor == 2
    assert (editor.text, editor.path.read_bytes(), editor.dirty, editor.history_bytes) == before
    assert game.ticks == 0 and not game.commands.pending()


@pytest.mark.parametrize('font_size', [10, 28])
def test_drag_uses_existing_scroll_and_clamps_outside_body(session, font_size):
    ui, game, runtime = session
    editor = ui.editor
    editor.set_font_size(font_size)
    font, body, _, _ = draw(ui, game, runtime, (480, 320))
    event(ui, game, runtime, pygame.MOUSEWHEEL, x=0, y=-3)
    event(ui, game, runtime, pygame.MOUSEWHEEL, x=2, y=0)
    assert editor.scroll == 9 and editor.column_scroll == 6
    start = point(editor, font, body, 9, 8)
    end = point(editor, font, body, 10, 10)
    event(ui, game, runtime, pygame.MOUSEBUTTONDOWN, start, button=1)
    anchor = editor.cursor
    event(ui, game, runtime, pygame.MOUSEMOTION, end, buttons=(1, 0, 0))
    assert editor.row_column() == (10, 10) and editor.anchor == anchor
    event(ui, game, runtime, pygame.MOUSEMOTION, (-200, -200), buttons=(1, 0, 0))
    assert editor.row_column() == (9, 6)
    event(ui, game, runtime, pygame.MOUSEMOTION, end, buttons=(1, 0, 0))
    assert editor.row_column() == (10, 10)
    event(ui, game, runtime, pygame.MOUSEBUTTONUP, (9999, 9999), button=1)
    selection = editor.selection
    event(ui, game, runtime, pygame.MOUSEMOTION, start, buttons=(1, 0, 0))
    assert not ui.editor_dragging and editor.selection == selection


def test_drag_selection_supports_clipboard_replace_undo_redo_and_shift(session, monkeypatch):
    ui, game, runtime = session
    editor = ui.editor
    font, body, _, _ = draw(ui, game, runtime, (960, 640))
    start, end = point(editor, font, body, 0, 2), point(editor, font, body, 1, 6)
    event(ui, game, runtime, pygame.MOUSEBUTTONDOWN, start, button=1)
    event(ui, game, runtime, pygame.MOUSEMOTION, end, buttons=(1, 0, 0))
    event(ui, game, runtime, pygame.MOUSEBUTTONUP, end, button=1)
    before = editor.text
    selected = before[slice(*editor.selection)]
    copied = []
    monkeypatch.setattr(pygame.scrap, 'put_text', copied.append)
    event(ui, game, runtime, pygame.KEYDOWN, key=pygame.K_c, mod=pygame.KMOD_CTRL)
    assert copied == [selected]
    event(ui, game, runtime, pygame.TEXTINPUT, text='replacement')
    replaced = editor.text
    assert replaced != before
    event(ui, game, runtime, pygame.KEYDOWN, key=pygame.K_z, mod=pygame.KMOD_CTRL)
    assert editor.text == before
    event(ui, game, runtime, pygame.KEYDOWN, key=pygame.K_y, mod=pygame.KMOD_CTRL)
    assert editor.text == replaced
    event(ui, game, runtime, pygame.KEYDOWN, key=pygame.K_z, mod=pygame.KMOD_CTRL)
    event(ui, game, runtime, pygame.KEYDOWN, key=pygame.K_TAB, mod=0)
    assert editor.text.startswith('    abc')
    event(ui, game, runtime, pygame.KEYDOWN, key=pygame.K_z, mod=pygame.KMOD_CTRL)
    assert editor.text == before
    editor.move_cursor(2)
    event(ui, game, runtime, pygame.MOUSEBUTTONDOWN, point(editor, font, body, 0, 6),
          button=1, mod=pygame.KMOD_SHIFT)
    event(ui, game, runtime, pygame.MOUSEMOTION, point(editor, font, body, 0, 8), buttons=(1, 0, 0))
    event(ui, game, runtime, pygame.MOUSEBUTTONUP, button=1)
    assert editor.selection == (2, 8)
    event(ui, game, runtime, pygame.KEYDOWN, key=pygame.K_RIGHT, mod=pygame.KMOD_SHIFT)
    assert editor.selection == (2, 9)


def test_first_body_press_from_game_focus_starts_drag(session):
    ui, game, runtime = session
    font, body, _, _ = draw(ui, game, runtime, (640, 520), False)
    ui.focused = False
    event(ui, game, runtime, pygame.MOUSEBUTTONDOWN, point(ui.editor, font, body, 0, 2), button=1)
    event(ui, game, runtime, pygame.MOUSEMOTION, point(ui.editor, font, body, 0, 7), buttons=(1, 0, 0))
    event(ui, game, runtime, pygame.MOUSEBUTTONUP, button=1)
    assert ui.focused and ui.editor.selection == (2, 7) and not ui.editor_dragging


@pytest.mark.parametrize('boundary', ['focus', 'modal', 'panel', 'detach', 'missed_release', 'hide'])
def test_drag_cancels_at_input_owner_boundaries(session, boundary):
    ui, game, runtime = session
    font, body, _, _ = draw(ui, game, runtime, (960, 640))
    start = point(ui.editor, font, body, 0, 2)
    event(ui, game, runtime, pygame.MOUSEBUTTONDOWN, start, button=1)
    assert ui.editor_dragging
    if boundary == 'focus':
        event(ui, game, runtime, pygame.WINDOWFOCUSLOST)
    elif boundary == 'modal':
        ui.editor.insert('dirty')
        ui.activate('template', runtime, game)
        assert ui.guard.action is not None
    elif boundary == 'panel':
        event(ui, game, runtime, pygame.KEYDOWN, key=pygame.K_TAB, mod=pygame.KMOD_CTRL)
    elif boundary == 'detach':
        ui.detached = False
        draw(ui, game, runtime, (640, 520), False)
    elif boundary == 'missed_release':
        event(ui, game, runtime, pygame.MOUSEMOTION, start, buttons=(0, 0, 0))
    else:
        event(ui, game, runtime, pygame.KEYDOWN, key=pygame.K_ESCAPE, mod=0)
    assert not ui.editor_dragging


def test_only_body_starts_drag_and_native_shell_observes_foreign_release(session):
    ui, game, runtime = session
    font, body, footer, _ = draw(ui, game, runtime, (960, 640))
    for position in ((body.x-5, body.y+2), footer.center, (30, 110)):
        selection = ui.editor.selection
        event(ui, game, runtime, pygame.MOUSEBUTTONDOWN, position, button=1)
        event(ui, game, runtime, pygame.MOUSEMOTION, body.center, buttons=(1, 0, 0))
        assert not ui.editor_dragging and ui.editor.selection == selection
        event(ui, game, runtime, pygame.MOUSEBUTTONUP, button=1)
    shell = ProgrammingWindow(ui)
    try:
        shell.open(game, panel='Editor')
        font, body, _, _ = draw(ui, game, runtime, shell.window.size)
        shell.route(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=body.center, window=shell.window), runtime, game)
        assert ui.editor_dragging
        shell.route(pygame.event.Event(pygame.MOUSEBUTTONUP, button=1, pos=(0, 0), window=shell.main), runtime, game)
        assert not ui.editor_dragging
        shell.route(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=body.center, window=shell.window), runtime, game)
        assert ui.editor_dragging
        shell.close()
        assert not ui.editor_dragging
    finally:
        shell.shutdown()


def test_real_embedded_host_exit_modal_cancels_drag_before_return_to_editor(tmp_path, monkeypatch):
    from scriptfall.ui import app
    from scriptfall.ui.display import DisplayTransform
    monkeypatch.setenv('SDL_VIDEODRIVER', 'dummy')
    monkeypatch.setenv('SDL_AUDIODRIVER', 'dummy')
    path = tmp_path/'host-script.py'
    path.write_text('def update():\n    pass\n')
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
    frames, captured = 0, []
    def events():
        nonlocal frames
        frames += 1
        ui = shells[0].ui
        if frames == 2:
            return [pygame.event.Event(pygame.TEXTINPUT, text='# dirty\n')]
        if frames in (3, 4, 7):
            font, body, _, _ = ui.editor._layout(ui.editor_rect(ui.size), ui._draw_font)
            logical = (body.x + font.size('def' if frames == 3 else 'def update')[0], body.y + 2)
            transform = DisplayTransform(ui.size, pygame.display.get_surface().get_size())
            pos = tuple(round(origin+value*transform.scale) for origin, value in zip(transform.rect.topleft, logical))
            return [pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=pos)] if frames == 3 else [
                pygame.event.Event(pygame.MOUSEMOTION, pos=pos, buttons=(1, 0, 0))]
        if frames == 5:
            return [pygame.event.Event(pygame.QUIT)]
        if frames == 6:
            return [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE, mod=0),
                    pygame.event.Event(pygame.KEYUP, key=pygame.K_ESCAPE)]
        return []
    monkeypatch.setattr(pygame.event, 'get', events)
    def capture():
        ui = shells[0].ui
        captured.append((frames, ui.editor_dragging, ui.editor.selection, ui.editor.text))
    monkeypatch.setattr(pygame.display, 'flip', capture)
    monkeypatch.setattr('sys.argv', ['scriptfall', '--training', '--editor', '--no-audio',
        '--script', str(path), '--frames', '8'])
    app.main()
    by_frame = {row[0]: row[1:] for row in captured}
    assert by_frame[3][0] and by_frame[4][0]
    assert not by_frame[5][0] and not by_frame[7][0]
    assert by_frame[4][1:] == by_frame[7][1:]
    assert path.read_text() == 'def update():\n    pass\n'
