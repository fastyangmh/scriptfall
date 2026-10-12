"""Host startup contracts: paths, parse phases, title flow and CLI overrides."""
from types import SimpleNamespace
import logging
import sys
import pytest
from platformdirs import user_data_path
from scriptfall.application import Application
from scriptfall.paths import UserPaths
from scriptfall.persistence import PersistenceError
from scriptfall.ui import app


@pytest.mark.parametrize('arguments,frozen,environment,expected', [
    ([], False, None, 'saves'),
    (['--database', 'db/custom.sqlite'], False, None, 'db'),
    (['--script', 'code/player.py'], False, None, 'code'),
    (['--database', 'db/custom.sqlite', '--script', 'code/player.py'], False, None, 'db'),
    (['--user-data', 'chosen', '--database', 'db/custom.sqlite'], False, 'environment', 'chosen'),
    (['--database', 'db/custom.sqlite'], False, 'environment', 'environment'),
    ([], False, '', 'saves'),
    ([], True, None, None),
    (['--database', 'db/custom.sqlite'], True, None, None),
    (['--user-data', 'chosen'], True, 'environment', 'chosen'),
])
def test_main_resolves_data_before_logging_and_launch(monkeypatch, tmp_path, arguments,
                                                     frozen, environment, expected):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, 'frozen', frozen, raising=False)
    monkeypatch.delenv('SCRIPTFALL_USER_DATA', raising=False)
    if environment is not None:
        monkeypatch.setenv('SCRIPTFALL_USER_DATA', environment)
    monkeypatch.setattr(sys, 'argv', ['scriptfall', *arguments])
    calls = []
    logger = object()

    def configure(paths):
        calls.append(('logging', paths.root))
        return logger

    def launch(paths, actual_logger, force_title):
        assert actual_logger is logger and force_title is False
        calls.append(('launch', paths.root))
        return False

    monkeypatch.setattr(app, 'configure_logging', configure)
    monkeypatch.setattr(app, '_launch', launch)
    app.main()
    root = tmp_path / expected if expected else user_data_path('Scriptfall', appauthor=False, roaming=False)
    assert calls == [('logging', root), ('launch', root)]
    assert not tuple(tmp_path.iterdir())


@pytest.mark.parametrize('arguments,logged,message', [
    (['--frames', 'many'], False, 'invalid int value'),
    (['--scale', '4'], True, 'invalid choice'),
    (['--unknown-launch-option'], True, 'unrecognized arguments'),
    (['--training', '--new'], True, '--training does not create persistent characters; omit --new'),
])
def test_cli_errors_keep_bootstrap_and_launch_boundaries(monkeypatch, tmp_path, capsys,
                                                        arguments, logged, message):
    monkeypatch.setattr(sys, 'argv', ['scriptfall', '--user-data', str(tmp_path), *arguments])
    calls = []
    monkeypatch.setattr(app, 'configure_logging', lambda paths: calls.append(paths.root))
    monkeypatch.setattr(app, 'recovery', lambda *a, **kw: pytest.fail('CLI errors must exit directly'))
    monkeypatch.setattr(app.Application, 'open', lambda *a, **kw: pytest.fail('CLI errors must not open a save'))
    monkeypatch.setattr(app.pygame.display, 'init', lambda: pytest.fail('CLI errors must not initialize SDL'))
    with pytest.raises(SystemExit) as failure:
        app.main()
    assert failure.value.code == 2
    assert calls == ([tmp_path] if logged else [])
    assert message in capsys.readouterr().err
    assert not tuple(tmp_path.iterdir())


def test_help_is_available_after_path_resolution_without_opening_a_save(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(sys, 'argv', ['scriptfall', '--user-data', str(tmp_path), '--help'])
    calls = []
    monkeypatch.setattr(app, 'configure_logging', lambda paths: calls.append(paths.root))
    monkeypatch.setattr(app.Application, 'open', lambda *a, **kw: pytest.fail('Help must not open a save'))
    monkeypatch.setattr(app.pygame.display, 'init', lambda: pytest.fail('Help must not initialize SDL'))
    with pytest.raises(SystemExit) as result:
        app.main()
    assert result.value.code == 0 and calls == [tmp_path]
    output = capsys.readouterr()
    assert 'Scriptfall' in output.out and not output.err
    assert '--auto, --no-auto' in output.out and '--log, --no-log' in output.out
    assert 'Override saved automation preference' in output.out
    assert not tuple(tmp_path.iterdir())


@pytest.mark.parametrize('arguments,environment,source', [
    ([], None, 'saves/scriptfall.db'),
    (['--user-data', 'chosen'], None, None),
    ([], 'environment', None),
    (['--user-data', 'chosen', '--legacy-root', 'legacy'], 'environment', 'legacy/saves/scriptfall.db'),
    (['--database', 'custom.sqlite', '--legacy-root', 'legacy'], None, None),
])
def test_legacy_save_import_respects_explicit_paths(monkeypatch, tmp_path, arguments, environment, source):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv('SCRIPTFALL_USER_DATA', raising=False)
    if environment:
        monkeypatch.setenv('SCRIPTFALL_USER_DATA', environment)
    monkeypatch.setattr(sys, 'argv', ['scriptfall', *arguments])
    imported = []
    monkeypatch.setattr(UserPaths, 'import_save', lambda paths, path, log: imported.append(path.resolve()))
    monkeypatch.setattr(app, 'title', lambda *a, **kw: None)
    assert app._launch(UserPaths(tmp_path / 'data'), logging.getLogger(__name__)) is False
    assert imported == ([tmp_path / source] if source else [])


def test_return_to_title_overrides_training_and_uses_new_selection(monkeypatch, tmp_path):
    monkeypatch.setattr(sys, 'argv', ['scriptfall', '--user-data', str(tmp_path), '--training',
                                    '--new', '--class', 'ranger', '--seed', '9', '--frames', '3'])
    selected = dict(new=False, character_id='selected-character', name='Selected', class_id='mage')
    choices, opened = [], []

    def title(paths, database, logger, *, frames):
        choices.append((paths.root, database, frames))
        return selected

    class SelectionReached(Exception):
        pass

    def open_application(database, **options):
        opened.append((database, options))
        raise SelectionReached

    monkeypatch.setattr(app, 'title', title)
    monkeypatch.setattr(app.Application, 'open', open_application)
    monkeypatch.setattr(app, 'Simulation', lambda *a, **kw: pytest.fail('Return to title must leave training'))
    paths, logger = UserPaths(tmp_path), logging.getLogger(__name__)
    with pytest.raises(SelectionReached):
        app._launch(paths, logger, force_title=True)
    assert choices == [(tmp_path, paths.database, 3)]
    assert opened == [(paths.database, dict(class_id='mage', new=False, seed=9,
        character_id='selected-character', name='Selected', log=logger.info))]


@pytest.mark.parametrize('error', [PersistenceError('save unavailable'), RuntimeError('host failed')])
def test_recovery_retries_initial_launch_then_honors_return_to_title(monkeypatch, tmp_path, error):
    monkeypatch.setattr(sys, 'argv', ['scriptfall', '--user-data', str(tmp_path), '--frames', '7'])
    attempts, recovered, crashes = [], [], []
    logger = SimpleNamespace(error=lambda *a: None)
    monkeypatch.setattr(app, 'configure_logging', lambda paths: logger)
    monkeypatch.setattr(app, 'log_crash', lambda actual_logger, failure: crashes.append(failure))

    def launch(paths, actual_logger, force_title):
        attempts.append(force_title)
        if len(attempts) == 1:
            raise error
        return len(attempts) == 2

    def recovery(paths, *message, frames):
        recovered.append((paths.root, frames))
        return True

    monkeypatch.setattr(app, '_launch', launch)
    monkeypatch.setattr(app, 'recovery', recovery)
    app.main()
    assert attempts == [False, False, True]
    assert recovered == [(tmp_path, 7)]
    assert crashes == ([] if isinstance(error, PersistenceError) else [error])


@pytest.mark.parametrize('arguments,automation,show_log', [
    ([], True, False),
    (['--no-auto', '--log'], False, True),
    (['--auto', '--no-log'], True, False),
    (['--no-auto', '--auto', '--log', '--no-log'], True, False),
])
def test_cli_boolean_overrides_preserve_or_replace_saved_preferences(monkeypatch, tmp_path,
                                                                    arguments, automation, show_log):
    monkeypatch.setenv('SDL_VIDEODRIVER', 'dummy')
    database = tmp_path / 'saved.sqlite'
    saved = Application.open(database, log=lambda _: None)
    saved.set_preferences(automation=True, show_log=False)
    assert saved.close()
    script = tmp_path / 'player.py'
    script.write_text('def update():\n    pass\n')
    monkeypatch.setattr(sys, 'argv', ['scriptfall', '--user-data', str(tmp_path), '--database', str(database),
        '--script', str(script), '--play', '--frames', '1', '--no-audio', *arguments])
    monkeypatch.setattr(app, 'title', lambda *a, **kw: pytest.fail('Explicit play must bypass the title'))
    monkeypatch.setattr(app, 'recovery', lambda *a, **kw: pytest.fail('Valid CLI launch must succeed'))
    app.main()
    restored = Application.open(database, log=lambda _: None)
    try:
        assert restored.preferences.automation is automation
        assert restored.preferences.show_log is show_log
    finally:
        restored.close()


def test_diagnostics_uses_explicit_database_without_starting_game(monkeypatch, tmp_path, capsys):
    database = tmp_path / 'selected.sqlite'
    saved = Application.open(database, new=True, name='CLI Character', log=lambda _: None)
    assert saved.close()
    before = database.read_bytes()
    data = tmp_path / 'data'
    monkeypatch.setattr(sys, 'argv', ['scriptfall', '--user-data', str(data), '--database', str(database), '--diagnostics'])
    monkeypatch.setattr(app.Application, 'open', lambda *a, **kw: pytest.fail('Diagnostics must not load a session'))
    monkeypatch.setattr(app, 'title', lambda *a, **kw: pytest.fail('Diagnostics must not open the title'))
    monkeypatch.setattr(app.pygame.display, 'init', lambda: pytest.fail('Diagnostics must not initialize SDL'))
    app.main()
    output = capsys.readouterr().out
    assert 'Character: CLI Character' in output
    assert f'User data: {data}' in output
    assert 'Renderer: uninitialized' in output and 'Audio: disabled' in output
    assert database.read_bytes() == before and not (data / 'scriptfall.db').exists()
