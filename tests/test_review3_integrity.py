"""Ordinary external UTF-8 sources retain runtime/editor safety contracts."""
from codecs import BOM_UTF8

import pytest
import scriptfall

from scriptfall.game.commands import Move
from scriptfall.game.simulation import Simulation
from scriptfall.scripting.limits import MAX_SOURCE_BYTES
from scriptfall.scripting.runtime import ScriptRuntime, ScriptState
from scriptfall.ui.editor import CodeEditor, EditorConflict


STRATEGY = ('from scriptfall import player\n'
            'label = "中文 \\ufeff 策略"\n'
            'def update():\n'
            '    print(label)\n'
            '    player.move("east")\n')


@pytest.mark.parametrize('newlines', ('\n', '\r\n'), ids=('LF', 'CRLF'))
def test_valid_bom_python_source_runs_and_loads_without_rewriting(tmp_path, newlines):
    path = tmp_path / 'player.py'
    contents = BOM_UTF8 + STRATEGY.replace('\n', newlines).encode('utf-8')
    path.write_bytes(contents)
    # Establish that this exact external source is a normal valid Python file.
    compile(contents, str(path), 'exec')
    game = Simulation(start='town')
    scriptfall.bind(game)
    editor = CodeEditor(path)
    runtime = ScriptRuntime(path, game.logs.append)

    runtime.update()

    assert runtime.state == ScriptState.RUNNING, runtime.last_error
    assert game.commands.pending() == (Move(1, 0),)
    assert '[Python] 中文 \ufeff 策略' in game.logs
    assert editor.text == STRATEGY and not editor.dirty
    assert not editor.status_error
    assert path.read_bytes() == contents


def test_bom_hot_reload_and_invalid_utf8_recovery_keep_healthy_strategy(tmp_path):
    path = tmp_path / 'player.py'
    path.write_text(STRATEGY, encoding='utf-8')
    game = Simulation(start='town')
    scriptfall.bind(game)
    runtime = ScriptRuntime(path, game.logs.append)
    runtime.update()
    assert runtime.state == ScriptState.RUNNING
    assert game.commands.drain() == (Move(1, 0),)

    contents = BOM_UTF8 + STRATEGY.replace('"east"', '"west"').encode('utf-8')
    path.write_bytes(contents)
    runtime.update()
    assert runtime.state == ScriptState.RUNNING, runtime.last_error
    assert game.commands.drain() == (Move(-1, 0),)
    healthy = runtime._module
    assert path.read_bytes() == contents

    invalid = BOM_UTF8 + b'\xff\n'
    path.write_bytes(invalid)
    runtime.update()
    assert runtime.state == ScriptState.ERROR
    assert 'UnicodeDecodeError' in runtime.last_error
    assert runtime._module is healthy
    assert not game.commands.pending()
    assert path.read_bytes() == invalid
    assert runtime.resume()
    runtime.update()
    assert runtime.state == ScriptState.RUNNING
    assert game.commands.drain() == (Move(-1, 0),)
    assert path.read_bytes() == invalid


def test_editor_normalizes_bom_only_when_explicitly_saved_and_keeps_conflict_guard(tmp_path):
    path = tmp_path / 'player.py'
    # A real U+FEFF inside a string is content, unlike the optional file signature.
    text = STRATEGY.replace('\\ufeff', '\ufeff')
    path.write_bytes(BOM_UTF8 + text.encode('utf-8'))
    editor = CodeEditor(path)
    assert editor.text == text and not editor.dirty
    assert path.read_bytes().startswith(BOM_UTF8)

    editor.text += '# Local edit\n'
    external = BOM_UTF8 + text.replace('"east"', '"west"').encode('utf-8')
    path.write_bytes(external)
    with pytest.raises(EditorConflict):
        editor.save()
    assert editor.text == text + '# Local edit\n' and editor.dirty
    assert path.read_bytes() == external

    assert editor.refresh(discard=True)
    assert not editor.dirty and '\ufeff' in editor.text
    assert path.read_bytes() == external
    editor.save()
    assert path.read_bytes() == editor.text.encode('utf-8')
    assert not path.read_bytes().startswith(BOM_UTF8)
    assert '\ufeff' in editor.text and not editor.dirty
    game = Simulation(start='town')
    scriptfall.bind(game)
    runtime = ScriptRuntime(path, game.logs.append)
    runtime.update()
    assert runtime.state == ScriptState.RUNNING, runtime.last_error
    assert game.commands.pending() == (Move(-1, 0),)


def test_invalid_utf8_after_bom_still_requires_explicit_editor_repair(tmp_path):
    path = tmp_path / 'player.py'
    contents = BOM_UTF8 + b'def update():\n    pass\n# \xff\n'
    path.write_bytes(contents)
    editor = CodeEditor(path)
    assert editor.status_error and 'Invalid UTF-8 preview' in editor.status
    assert editor.text.startswith('def update():') and '\ufffd' in editor.text
    with pytest.raises(EditorConflict, match='Source is not valid UTF-8'):
        editor.save()
    assert path.read_bytes() == contents
    assert not editor.refresh(discard=True)
    assert path.read_bytes() == contents
    editor.save(overwrite_external=True)
    assert path.read_bytes() == editor.text.encode('utf-8')
    runtime = ScriptRuntime(path, lambda _: None)
    assert runtime.run(), runtime.last_error


@pytest.mark.parametrize('excess', (0, 1), ids=('exact-limit', 'over-limit'))
@pytest.mark.parametrize('loader', ('runtime', 'editor'))
def test_bom_bytes_count_toward_the_unchanged_source_limit(tmp_path, loader, excess):
    path = tmp_path / 'player.py'
    program = b'def update():\n    pass\n# '
    contents = BOM_UTF8 + program + b'x' * (
        MAX_SOURCE_BYTES + excess - len(BOM_UTF8) - len(program))
    path.write_bytes(contents)
    assert len(contents) == MAX_SOURCE_BYTES + excess
    if loader == 'runtime':
        runtime = ScriptRuntime(path, lambda _: None)
        assert runtime.run() is (not excess), runtime.last_error
        if excess:
            assert runtime.state == ScriptState.ERROR and '256 KiB' in runtime.last_error
    else:
        editor = CodeEditor(path)
        assert editor.status_error is bool(excess)
        if excess:
            assert not editor.text and '256 KiB' in editor.status
        else:
            assert editor.text == contents[len(BOM_UTF8):].decode('utf-8')
            assert not editor.dirty
    assert path.read_bytes() == contents
