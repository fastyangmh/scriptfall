"""Source-review regressions for bounded scripts and diagnostic resources."""
from contextlib import closing
from pathlib import Path
import sqlite3
from types import SimpleNamespace

import pytest
import scriptfall

from scriptfall.game.simulation import Simulation
from scriptfall.application import Application
from scriptfall.diagnostics import diagnostics
from scriptfall.paths import UserPaths
from scriptfall.scripting.limits import MAX_SOURCE_BYTES
from scriptfall.scripting.runtime import ScriptRuntime, ScriptState


@pytest.mark.parametrize('missing_schema', (False, True))
def test_readonly_diagnostics_closes_database_on_success_and_error(tmp_path, monkeypatch, missing_schema):
    paths = UserPaths(tmp_path)
    app = Application.open(paths.database, log=lambda _: None)
    assert app.close()
    if missing_schema:
        with closing(sqlite3.connect(paths.database)) as connection, connection:
            connection.execute('DROP TABLE schema_version')
    original = paths.database.read_bytes()
    connections = []
    connect = sqlite3.connect

    def tracked_connect(*args, **kwargs):
        connection = connect(*args, **kwargs)
        connections.append(connection)
        return connection

    monkeypatch.setattr(sqlite3, 'connect', tracked_connect)
    text = diagnostics(paths)
    assert ('Save schema unavailable' in text) == missing_schema
    assert paths.database.read_bytes() == original and len(connections) == 1
    with pytest.raises(sqlite3.ProgrammingError, match='closed'):
        connections[0].execute('SELECT 1')


@pytest.mark.parametrize('active_character', ('{invalid', str(2**100)))
def test_diagnostics_reports_readable_schema_when_character_setting_is_damaged(tmp_path, active_character):
    paths = UserPaths(tmp_path)
    app = Application.open(paths.database, new=True, log=lambda _: None)
    assert app.close()
    with closing(sqlite3.connect(paths.database)) as database, database:
        schema = database.execute('SELECT version FROM schema_version WHERE id=1').fetchone()[0]
        database.execute("UPDATE settings SET value_json=? WHERE key='active_character'", (active_character,))
    original = paths.database.read_bytes()

    report = diagnostics(paths).splitlines()

    assert f'Save schema {schema}' in report
    assert 'Character: unavailable' in report
    assert paths.database.read_bytes() == original


def test_runtime_read_stays_bounded_when_source_grows_after_stat(tmp_path, monkeypatch):
    path = tmp_path / 'player.py'
    path.write_bytes(b'#' + b'x' * MAX_SOURCE_BYTES + b'\ndef update(): pass\n')
    actual_stat, actual_open = Path.stat, Path.open
    revision = actual_stat(path)
    reads = []

    def stat(file, *args, **kwargs):
        if file == path:
            return SimpleNamespace(st_size=1, st_mtime_ns=revision.st_mtime_ns)
        return actual_stat(file, *args, **kwargs)

    class Reader:
        def __init__(self, file):
            self.file = file

        def __enter__(self):
            self.file.__enter__()
            return self

        def __exit__(self, *args):
            return self.file.__exit__(*args)

        def read(self, size=-1):
            reads.append(size)
            return self.file.read(size)

    def open_file(file, *args, **kwargs):
        opened = actual_open(file, *args, **kwargs)
        return Reader(opened) if file == path else opened

    monkeypatch.setattr(Path, 'stat', stat)
    monkeypatch.setattr(Path, 'open', open_file)
    runtime = ScriptRuntime(path, lambda _: None, auto_start=False)
    assert not runtime.run()
    assert reads == [MAX_SOURCE_BYTES + 1]
    assert runtime.state == ScriptState.ERROR and '256 KiB' in runtime.last_error
    assert runtime._module is None


def test_runtime_accepts_exact_utf8_byte_limit(tmp_path):
    path = tmp_path / 'player.py'
    ending = b'\ndef update(): pass\n'
    padding = MAX_SOURCE_BYTES - len(ending) - 1
    path.write_bytes(b'#' + '字'.encode('utf-8') * (padding // 3) + b'x' * (padding % 3) + ending)
    assert path.stat().st_size == MAX_SOURCE_BYTES
    runtime = ScriptRuntime(path, lambda _: None)
    runtime.update()
    assert runtime.state == ScriptState.RUNNING and not runtime.last_error
    assert runtime.executions == 1


@pytest.mark.parametrize('source', (
    'async def update():\n    player.move("east")\n',
    'def update():\n    yield player.move("east")\n',
    'async def update():\n    yield player.move("east")\n',
    'class Update:\n    async def __call__(self):\n        player.move("east")\nupdate = Update()\n',
))
def test_lazy_update_callbacks_report_an_error_and_discard_top_level_commands(tmp_path, source):
    game = Simulation()
    scriptfall.bind(game)
    path = tmp_path / 'player.py'
    path.write_text('from scriptfall import player\nplayer.move("north")\n' + source)
    runtime = ScriptRuntime(path, game.logs.append)
    runtime.update()
    assert runtime.state == ScriptState.ERROR
    assert 'synchronous' in runtime.last_error
    assert not game.commands.pending()


def test_callback_returning_coroutine_discards_commands_and_closes_it(tmp_path):
    game = Simulation()
    scriptfall.bind(game)
    path = tmp_path / 'player.py'
    path.write_text('from scriptfall import player\n'
                    'async def later():\n    player.move("north")\n'
                    'pending = None\n'
                    'def update():\n'
                    '    global pending\n'
                    '    player.move("east")\n'
                    '    pending = later()\n'
                    '    return pending\n')
    runtime = ScriptRuntime(path, game.logs.append)
    assert runtime.reload()
    module = runtime._module
    runtime.update()
    assert runtime.state == ScriptState.ERROR and 'synchronous' in runtime.last_error
    assert not game.commands.pending()
    assert module.pending.cr_frame is None


def test_unsupported_reload_retains_healthy_strategy_for_explicit_recovery(tmp_path):
    game = Simulation()
    scriptfall.bind(game)
    path = tmp_path / 'player.py'
    path.write_text('count = 0\ndef update():\n    global count\n    count += 1\n')
    runtime = ScriptRuntime(path, game.logs.append)
    runtime.update()
    healthy = runtime._module
    assert healthy.count == 1
    path.write_text('from scriptfall import player\nplayer.move("north")\nasync def update(): pass\n')
    runtime.update()
    assert runtime.state == ScriptState.ERROR and runtime._module is healthy
    assert healthy.count == 1 and not game.commands.pending()
    assert runtime.resume()
    runtime.update()
    assert healthy.count == 2 and runtime.state == ScriptState.RUNNING
