"""Mock the OS boundary; all edits use normal shortcut/history routing."""
import pygame
import pytest
from scriptfall.ui.editor import CodeEditor
from scriptfall.ui.programming import ProgrammingUI
from scriptfall.game.simulation import Simulation
from scriptfall.scripting.runtime import ScriptRuntime


def key(letter, mod=pygame.KMOD_GUI):
    return pygame.event.Event(pygame.KEYDOWN, key=letter, mod=mod)


@pytest.fixture
def editor(tmp_path):
    path = tmp_path / 'player.py'
    path.write_bytes(b'hello\r\nworld\r\n')
    return CodeEditor(path)


@pytest.mark.parametrize('mod', [pygame.KMOD_GUI, pygame.KMOD_CTRL])
@pytest.mark.parametrize('value', ['Python', 'a\nb\n\nc', 'a\r\nb\rc\n', '# 自動戰鬥\nenemy = world.nearest_enemy()', 'wasd\n1234'])
@pytest.mark.parametrize('selection', [(0, 5), (2, 10)])
def test_external_paste_selection_history_bytes(editor, monkeypatch, mod, value, selection):
    original = editor.text
    disk = editor.path.read_bytes()
    editor.anchor, editor.cursor = selection
    monkeypatch.setattr(pygame.scrap, 'get_text', lambda: value)
    editor.handle(key(pygame.K_v, mod))
    normalized = value.replace('\r\n', '\n').replace('\r', '\n')
    assert editor.text == original[:selection[0]] + normalized + original[selection[1]:]
    assert editor.cursor == editor.anchor == selection[0] + len(normalized)
    assert editor.path.read_bytes() == disk
    editor.handle(key(pygame.K_z, mod))
    assert editor.text == original
    assert (editor.anchor, editor.cursor) == selection


def test_copy_cut_system_boundary_undo(editor, monkeypatch):
    copied = []
    monkeypatch.setattr(pygame.scrap, 'put_text', copied.append)
    editor.anchor, editor.cursor = 0, 5
    editor.handle(key(pygame.K_c))
    assert copied == ['hello'] and editor.text.startswith('hello')
    editor.handle(key(pygame.K_x))
    assert copied == ['hello', 'hello'] and editor.text.startswith('\n')
    editor.handle(key(pygame.K_z))
    assert editor.text.startswith('hello')


@pytest.mark.parametrize('operation', [pygame.K_c, pygame.K_x, pygame.K_v])
def test_failure_preserves_document_and_selection(editor, monkeypatch, operation):
    def failed(*args):
        raise pygame.error('clipboard unavailable')
    monkeypatch.setattr(pygame.scrap, 'get_text', failed)
    monkeypatch.setattr(pygame.scrap, 'put_text', failed)
    editor.anchor, editor.cursor = 0, 5
    before = editor.text
    with pytest.raises(OSError, match='System clipboard'):
        editor.handle(key(operation))
    assert editor.text == before and editor.selection == (0, 5) and not editor._undo


def test_empty_clipboard_preserves_selection(editor, monkeypatch):
    monkeypatch.setattr(pygame.scrap, 'get_text', lambda: '')
    editor.anchor, editor.cursor = 0, 5
    editor.handle(key(pygame.K_v))
    assert editor.text == 'hello\nworld\n' and not editor._undo


def test_clipboard_focus_isolation_and_error_reporting(tmp_path, monkeypatch):
    ui = ProgrammingUI(tmp_path / 'player.py', editor_visible=True)
    game = Simulation()
    runtime = ScriptRuntime(ui.editor.path, game.logs.append, auto_start=False)
    monkeypatch.setattr(pygame.scrap, 'get_text', lambda: 'wasd\n1234')
    assert ui.handle(key(pygame.K_v), runtime, game)
    assert ui.editor.text.startswith('wasd\n1234')
    assert not game.commands.pending()
    def failed():
        raise pygame.error('unavailable')
    monkeypatch.setattr(pygame.scrap, 'get_text', failed)
    assert ui.handle(key(pygame.K_v), runtime, game)
    assert 'System clipboard paste failed' in game.logs[-1]
