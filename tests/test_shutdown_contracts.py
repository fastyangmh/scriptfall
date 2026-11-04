"""Host cleanup failures must not suppress final persistence or resource release."""
import logging
import sys

import pygame
import pytest

from scriptfall.application import Application
from scriptfall.paths import UserPaths
from scriptfall.persistence.database import Database
from scriptfall.persistence.repositories import SaveRepository
from scriptfall.ui import app as host
from scriptfall.ui.host_state import current_host


@pytest.mark.parametrize('component', ['window', 'runtime'])
def test_host_cleanup_failure_still_saves_and_closes_database(tmp_path, monkeypatch, component):
    monkeypatch.setenv('SDL_VIDEODRIVER', 'dummy')
    monkeypatch.setenv('SDL_AUDIODRIVER', 'dummy')
    paths = UserPaths(tmp_path)
    opened, closed = [], []
    real_open, real_close = Application.open, Database.close
    real_flip = pygame.display.flip

    def open_app(*args, **kwargs):
        app = real_open(*args, **kwargs)
        opened.append(app)
        return app

    def close_database(database):
        closed.append(database)
        return real_close(database)

    def flip():
        real_flip()
        opened[0].simulation.economy.wallet.gain(123)

    def fail(*args, **kwargs):
        raise RuntimeError('injected cleanup failure')

    monkeypatch.setattr(Application, 'open', open_app)
    monkeypatch.setattr(Database, 'close', close_database)
    monkeypatch.setattr(pygame.display, 'flip', flip)
    target, method = ((host.ProgrammingWindow, 'shutdown') if component == 'window'
                      else (host.ScriptRuntime, 'stop'))
    monkeypatch.setattr(target, method, fail)
    monkeypatch.setattr(sys, 'argv', ['scriptfall', '--play', '--new', '--no-audio',
                                    '--user-data', str(tmp_path), '--frames', '1'])
    try:
        with pytest.raises(RuntimeError, match='injected cleanup failure'):
            host._launch(paths, logging.getLogger(__name__))
        app = opened[0]
        assert app.database in closed
        assert not pygame.display.get_init() and not pygame.font.get_init()
        with pytest.raises(RuntimeError, match='No active desktop host'):
            current_host()
        database = Database(paths.database, lambda _: None)
        try:
            assert SaveRepository(database).load(app.state.character_id).gold == 123
        finally:
            database.close()
    finally:
        for app in opened:
            real_close(app.database)
        pygame.quit()


@pytest.mark.parametrize('save_raises', [False, True])
def test_application_cleanup_failure_still_releases_database(tmp_path, monkeypatch, save_raises):
    app = Application.open(tmp_path/'save.db', new=True, log=lambda _: None)
    closed = []
    close = app.database.close

    def close_database():
        closed.append(True)
        close()

    def fail_cleanup():
        raise RuntimeError('encounter cleanup failed')

    def fail_save():
        raise ValueError('save failed first')

    monkeypatch.setattr(app.database, 'close', close_database)
    monkeypatch.setattr(app, '_discard_encounter', fail_cleanup)
    if save_raises:
        monkeypatch.setattr(app, 'save', fail_save)
    try:
        with pytest.raises(RuntimeError, match='encounter cleanup failed') as error:
            app.close()
        assert closed == [True]
        if save_raises:
            assert isinstance(error.value.__context__, ValueError)
            assert str(error.value.__context__) == 'save failed first'
    finally:
        close()
