"""UX-02/08/14 and TECH-01: file safety, visible feedback and editing geometry."""
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import pygame
import pytest

from scriptfall.application import Application
from scriptfall.game.simulation import Simulation
from scriptfall.persistence import PersistenceError
from scriptfall.scripting.limits import MAX_SOURCE_BYTES
from scriptfall.scripting.runtime import ScriptRuntime
from scriptfall.ui.editor import CodeEditor, EditorConflict
from scriptfall.ui.fonts import programming_font
from scriptfall.ui.programming import ProgrammingUI
from scriptfall.ui.programming_window import ProgrammingWindow


def key(value, mod=0):
    return pygame.event.Event(pygame.KEYDOWN, key=value, mod=mod)


@pytest.fixture
def display(monkeypatch):
    monkeypatch.setenv('SDL_VIDEODRIVER', 'dummy')
    pygame.display.init()
    pygame.font.init()
    pygame.display.set_mode((960, 640))
    yield
    pygame.quit()


def make_editor(tmp_path, text):
    path = tmp_path / 'player.py'
    path.write_text(text, encoding='utf-8')
    return CodeEditor(path)


@pytest.mark.parametrize('text', ['x' * MAX_SOURCE_BYTES, '字' * (MAX_SOURCE_BYTES // 3) + 'x'])
def test_exact_byte_limit_loads_and_can_be_reduced(tmp_path, text):
    editor = make_editor(tmp_path, text)
    assert editor.text == text and not editor.status_error
    editor.anchor, editor.cursor = 0, 1
    editor.insert('')
    editor.save()
    assert editor.path.read_text(encoding='utf-8') == text[1:]
    assert len(editor.path.read_bytes()) <= MAX_SOURCE_BYTES


@pytest.mark.parametrize('text', ['x' * (MAX_SOURCE_BYTES + 1), '字' * (MAX_SOURCE_BYTES // 3 + 1)])
def test_oversized_open_refuses_source_without_overwriting_and_can_recover(tmp_path, text):
    editor = make_editor(tmp_path, text)
    assert editor.text == '' and editor._disk is None and not editor.dirty
    assert editor.status_error and '256 KiB' in editor.status and 'Cmd/Ctrl+R' in editor.status
    runtime = ScriptRuntime(editor.path, lambda _: None, auto_start=False)
    assert not runtime.run() and '256 KiB' in runtime.last_error
    runtime.stop()
    with pytest.raises(EditorConflict):
        editor.save()
    assert editor.path.read_text(encoding='utf-8') == text
    editor.path.write_text('# reduced externally\n', encoding='utf-8')
    assert editor.refresh() and editor.text == '# reduced externally\n'
    assert not editor.status_error


def test_open_read_is_bounded_even_when_file_grows_after_stat(tmp_path, monkeypatch):
    path = tmp_path / 'player.py'
    path.write_bytes(b'x' * (MAX_SOURCE_BYTES + 100))
    monkeypatch.setattr('scriptfall.ui.editor.os.fstat', lambda _: SimpleNamespace(st_size=1))
    real_open = Path.open
    reads = []
    class Reader:
        def __enter__(self):
            self.file = real_open(path, 'rb')
            return self
        def __exit__(self, *args):
            self.file.close()
        def fileno(self):
            return self.file.fileno()
        def read(self, size):
            reads.append(size)
            return self.file.read(size)
    monkeypatch.setattr(Path, 'open', lambda *args, **kwargs: Reader())
    editor = CodeEditor(path)
    assert reads == [MAX_SOURCE_BYTES + 1]
    assert editor.text == '' and editor.status_error


@pytest.mark.parametrize('dirty', [False, True])
@pytest.mark.parametrize('external', [b'x' * (MAX_SOURCE_BYTES + 1), b'\xffbad utf-8'])
def test_rejected_refresh_and_save_retain_buffer_history_and_disk(tmp_path, dirty, external):
    editor = make_editor(tmp_path, '# original\n')
    if dirty:
        editor.insert('# buffer\n')
    before = (editor.text, editor.cursor, editor.anchor, list(editor._undo), editor._disk)
    editor.path.write_bytes(external)
    assert not editor.refresh(discard=True)
    assert (editor.text, editor.cursor, editor.anchor, editor._undo, editor._disk) == before
    with pytest.raises(EditorConflict):
        editor.save()
    assert editor.path.read_bytes() == external
    editor.save(overwrite_external=True)
    assert editor.path.read_text(encoding='utf-8') == before[0]
    assert not editor.status_error


@pytest.mark.parametrize('reverse', [False, True])
@pytest.mark.parametrize('backwards', [False, True])
def test_block_indent_preserves_text_selection_direction_and_one_undo(tmp_path, reverse, backwards):
    before = 'first\n    second\n\n\tthird\nlast\n'
    after = ('first\nsecond\n\nthird\nlast\n' if reverse else
             'first\n        second\n    \n    \tthird\nlast\n')
    editor = make_editor(tmp_path, before)
    bounds = (len('first\n'), before.index('last'))
    editor.anchor, editor.cursor = bounds[::-1] if backwards else bounds
    original_selection = (editor.anchor, editor.cursor)
    editor.handle(key(pygame.K_TAB, pygame.KMOD_SHIFT if reverse else 0))
    assert editor.text == after
    assert (editor.cursor < editor.anchor) == backwards
    assert editor.cursor != editor.anchor and len(editor._undo) == 1 and editor.dirty
    changed_selection = (editor.anchor, editor.cursor)
    editor.handle(key(pygame.K_z, pygame.KMOD_CTRL))
    assert editor.text == before and (editor.anchor, editor.cursor) == original_selection
    editor.handle(key(pygame.K_y, pygame.KMOD_CTRL))
    assert editor.text == after and (editor.anchor, editor.cursor) == changed_selection
    editor.save()
    assert editor.path.read_text() == after


@pytest.mark.parametrize('before, position, reverse, after, cursor', [
    ('code', 2, False, 'co    de', 6),
    ('   code', 5, True, 'code', 2),
    ('\tcode', 3, True, 'code', 2),
    ('code', 2, True, 'code', 2),
    ('', 0, True, '', 0),
    ('a\n', 2, False, 'a\n    ', 6),
])
def test_no_selection_indent_rules(tmp_path, before, position, reverse, after, cursor):
    editor = make_editor(tmp_path, before)
    editor.move_cursor(position)
    editor.handle(key(pygame.K_TAB, pygame.KMOD_SHIFT if reverse else 0))
    assert editor.text == after and editor.cursor == editor.anchor == cursor


def test_partial_single_line_selection_indents_without_replacement(tmp_path):
    editor = make_editor(tmp_path, 'abcdef')
    editor.anchor, editor.cursor = 1, 4
    editor.handle(key(pygame.K_TAB))
    assert editor.text == '    abcdef' and editor.text[slice(*editor.selection)] == 'bcd'
    editor.handle(key(pygame.K_TAB, pygame.KMOD_SHIFT))
    assert editor.text == 'abcdef' and editor.selection == (1, 4)


def test_block_indent_limit_rejection_is_atomic_and_conflicts_remain_guarded(tmp_path):
    editor = make_editor(tmp_path, 'x' * MAX_SOURCE_BYTES)
    editor.anchor, editor.cursor = 0, len(editor.text)
    before = (editor.text, editor.anchor, editor.cursor, list(editor._undo))
    with pytest.raises(ValueError, match='256 KiB'):
        editor.handle(key(pygame.K_TAB))
    assert (editor.text, editor.anchor, editor.cursor, editor._undo) == before
    editor.replace_buffer('one\ntwo')
    editor.anchor, editor.cursor = 0, len(editor.text)
    editor.handle(key(pygame.K_TAB))
    editor.path.write_text('# external')
    with pytest.raises(EditorConflict):
        editor.save()
    assert editor.text == '    one\n    two' and editor.path.read_text() == '# external'


@pytest.fixture
def session(tmp_path, display):
    ui = ProgrammingUI(tmp_path / 'player.py', editor_visible=True)
    ui.detached = True
    ui.layout_size = (640, 360)
    game = Simulation()
    runtime = ScriptRuntime(ui.editor.path, game.logs.append, auto_start=False)
    yield ui, game, runtime
    runtime.stop()


def test_conflict_and_save_failure_are_visible_in_editor_then_success_clears_error(session, monkeypatch):
    ui, game, runtime = session
    ui.editor.insert('# buffer\n')
    before = ui.editor.text
    ui.editor.path.write_text('# external\n')
    assert ui.handle(key(pygame.K_s, pygame.KMOD_CTRL), runtime, game)
    assert ui.active_panel == 'Editor' and ui.editor.status_error
    assert 'File changed externally' in ui.editor.status
    assert ui.editor.text == before and ui.editor.path.read_text() == '# external\n'
    canvas = pygame.Surface(ui.layout_size)
    font = programming_font(14)
    ui.draw(canvas, game, runtime, font, gameplay_hud=False, detached_layout=True)
    _, _, footer, lines = ui.editor._layout(ui.editor_rect(ui.layout_size), font)
    assert any('externally' in line for line in lines)
    assert any('Unsaved' in line for line in lines)
    assert canvas.get_at((footer.right - 1, footer.bottom - 1))[:3] == (51, 27, 32)
    original_replace = __import__('os').replace
    monkeypatch.setattr('scriptfall.ui.editor.os.replace', lambda *args: (_ for _ in ()).throw(OSError('disk is read-only')))
    ui.release_input(pygame.event.Event(pygame.KEYUP, key=pygame.K_s))
    ui.handle(key(pygame.K_s, pygame.KMOD_CTRL | pygame.KMOD_SHIFT), runtime, game)
    assert 'read-only' in ui.editor.status and ui.editor.status_error
    assert ui.editor.path.read_text() == '# external\n' and ui.editor.text == before
    monkeypatch.setattr('scriptfall.ui.editor.os.replace', original_replace)
    ui.release_input(pygame.event.Event(pygame.KEYUP, key=pygame.K_s))
    ui.handle(key(pygame.K_s, pygame.KMOD_CTRL | pygame.KMOD_SHIFT), runtime, game)
    assert not ui.editor.status_error and 'Saved' in ui.editor.status and not ui.editor.dirty
    assert ui.editor.path.read_text() == before


@pytest.mark.parametrize('choice', ['Cancel', 'Discard', 'Save'])
def test_reload_has_explicit_dirty_buffer_decision(session, choice):
    ui, game, runtime = session
    original = ui.editor.text
    ui.editor.insert('# buffer\n')
    dirty = ui.editor.text
    ui.handle(key(pygame.K_r, pygame.KMOD_CTRL), runtime, game)
    assert ui.guard.action == ('reload',) and ui.editor.text == dirty
    ui.guard.menu.selected = ('Save', 'Discard', 'Cancel').index(choice)
    ui.handle(key(pygame.K_RETURN), runtime, game)
    assert ui.guard.action is None
    assert ui.editor.text == (original if choice == 'Discard' else dirty)
    assert ui.editor.path.read_text() == (dirty if choice == 'Save' else original)
    assert ui.editor.dirty == (choice == 'Cancel')


def test_discard_reload_failure_does_not_discard_buffer(session):
    ui, game, runtime = session
    ui.editor.insert('# buffer\n')
    before = ui.editor.text
    ui.editor.path.write_bytes(b'x' * (MAX_SOURCE_BYTES + 1))
    ui.handle(key(pygame.K_r, pygame.KMOD_CTRL), runtime, game)
    ui.guard.menu.selected = 1
    ui.handle(key(pygame.K_RETURN), runtime, game)
    assert ui.editor.text == before and ui.editor.dirty and ui.editor.status_error


def test_unsaved_run_reports_disk_source_and_keeps_buffer(session):
    ui, game, runtime = session
    ui.editor.path.write_text('def update():\n    pass\n')
    ui.editor.refresh()
    ui.editor.insert('# unsaved\n')
    ui.handle(key(pygame.K_F5), runtime, game)
    assert 'saved file' in ui.editor.status and 'Unsaved' in ui.editor.status
    assert ui.editor.dirty and ui.editor.path.read_text() == 'def update():\n    pass\n'


@pytest.mark.parametrize('size', [(480, 320), (640, 360), (960, 640)])
@pytest.mark.parametrize('font_size', [10, 14, 28])
def test_zoom_reflows_cursor_selection_hit_test_and_scroll(session, size, font_size):
    ui, game, runtime = session
    ui.layout_size = size
    editor = ui.editor
    editor.replace_buffer('\n'.join('abc字 def ' + 'x' * 100 for _ in range(45)))
    editor.set_font_size(font_size)
    editor.move_cursor(len(editor.text))
    editor.anchor = 3
    before = (editor.text, editor.cursor, editor.anchor, editor.history_bytes)
    canvas = pygame.Surface(size)
    fallback = programming_font(14)
    ui.draw(canvas, game, runtime, fallback, gameplay_hud=False, detached_layout=True)
    font, body, footer, _ = editor._layout(ui.editor_rect(size), fallback)
    assert editor.visible_rows >= 1 and editor.visible_columns >= 1
    assert (editor.text, editor.cursor, editor.anchor, editor.history_bytes) == before
    row, column = editor.row_column()
    x = body.x + font.size(editor.text.split('\n')[row][editor.column_scroll:column])[0]
    assert body.left <= x < body.right
    assert editor.scroll <= row < editor.scroll + editor.visible_rows
    assert canvas.get_at((x, body.y + (row - editor.scroll) * max(12, font.get_linesize())) )[:3] == (245, 210, 100)
    editor.move_cursor(0)
    ui.draw(canvas, game, runtime, fallback, gameplay_hud=False, detached_layout=True)
    font, body, _, _ = editor._layout(ui.editor_rect(size), fallback)
    target_x = body.x + font.size('abc字 ')[0]
    assert target_x < body.right
    editor.click(target_x, body.y + 2, ui.editor_rect(size), fallback)
    assert editor.row_column() == (0, 5)
    editor.click(body.x + font.size('abc字 def')[0], body.y + 2, ui.editor_rect(size), fallback, True)
    assert editor.selection == (5, 8)
    before_click = (editor.cursor, editor.anchor)
    editor.click(footer.centerx, footer.centery, ui.editor_rect(size), fallback)
    assert (editor.cursor, editor.anchor) == before_click


def test_zoom_shortcuts_persist_and_do_not_enter_text_or_gameplay(session, tmp_path):
    ui, game, runtime = session
    app = Application.open(tmp_path / 'save.db')
    before = ui.editor.text
    ui.handle(key(pygame.K_EQUALS, pygame.KMOD_GUI), runtime, game, app)
    assert ui.editor.font_size == app.preferences.editor_font_size == 16
    ui.handle(key(pygame.K_MINUS, pygame.KMOD_CTRL), runtime, game, app)
    ui.handle(key(pygame.K_MINUS, pygame.KMOD_CTRL), runtime, game, app)
    assert ui.editor.font_size == 12
    ui.handle(key(pygame.K_0, pygame.KMOD_GUI), runtime, game, app)
    assert ui.editor.font_size == 14
    ui.handle(key(pygame.K_EQUALS, pygame.KMOD_CTRL), runtime, game, app)
    assert ui.editor.text == before and not game.commands.pending()
    app.close()
    restored = Application.open(tmp_path / 'save.db')
    other = ProgrammingUI(tmp_path / 'other.py')
    shell = ProgrammingWindow(other, restored.preferences)
    assert other.editor.font_size == 16
    shell.shutdown()
    restored.close()


@pytest.mark.parametrize('size', [9, 29, True, '14'])
def test_invalid_persisted_editor_size_is_rejected(tmp_path, size):
    app = Application.open(tmp_path / 'save.db')
    try:
        with pytest.raises(PersistenceError, match='editor text size'):
            app.repository.save(replace(app.capture(), preferences=replace(app.preferences, editor_font_size=size)))
    finally:
        app.database.close()


def test_invalid_utf8_preview_is_bounded_and_requires_explicit_overwrite(tmp_path):
    path = tmp_path / 'player.py'
    original = b'def update():\n    pass\n#\xff'
    path.write_bytes(original)
    editor = CodeEditor(path)
    assert '\ufffd' in editor.text and editor.status_error and 'preview' in editor.status
    with pytest.raises(EditorConflict):
        editor.save()
    assert path.read_bytes() == original
    path.write_bytes(b'\xff' * MAX_SOURCE_BYTES)
    other = CodeEditor(path)
    assert other.text == '' and other.status_error and '256 KiB' in other.status
    assert path.read_bytes() == b'\xff' * MAX_SOURCE_BYTES
