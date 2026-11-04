"""Native drivers observe an explicit live host, independent of stack locals or GC order."""
import logging
from pathlib import Path
import sys

import pygame
import pytest

from scriptfall.paths import UserPaths
from scriptfall.ui import app
from scriptfall.ui.host_state import current_host, host_scope
from tests.support.controls import host as run_host, tap


def test_nested_host_scope_restores_and_releases_context():
    first, second = object(), object()
    with pytest.raises(RuntimeError, match='No active desktop host'):
        current_host()
    with host_scope(first):
        assert current_host() is first
        with pytest.raises(ValueError), host_scope(second):
            assert current_host() is second
            raise ValueError('nested failure')
        assert current_host() is first
    with pytest.raises(RuntimeError, match='No active desktop host'):
        current_host()


def test_native_controls_observe_actual_assembled_panels(tmp_path, monkeypatch):
    monkeypatch.setenv('SDL_VIDEODRIVER', 'dummy')
    monkeypatch.setenv('SDL_AUDIODRIVER', 'dummy')
    monkeypatch.setattr(pygame.event, 'get', lambda: [])
    namespace = dict(OUTPUT_PATH=str(tmp_path/'native.json'), SCREENSHOT_DIR=str(tmp_path))
    # Execute the maintained controller, replacing only the platform-specific
    # event injection. Host lookup and panel selection run against the real host.
    exec(compile(Path('tools/native_controls_controller.py').read_text(),
                 'native_controls_controller.py', 'exec'), namespace)
    namespace['focus'] = lambda *a, **kw: None
    monkeypatch.setattr(pygame.display, 'get_driver', lambda: 'cocoa')
    observed = []

    def events():
        host = current_host()
        observed.append(host)
        assert host.view.panel is not host.view.forge.bulk.panel
        return namespace['events']()

    monkeypatch.setattr(pygame.event, 'get', events)
    monkeypatch.setattr(sys, 'argv', ['scriptfall', '--play', '--new', '--no-audio',
                                    '--user-data', str(tmp_path), '--frames', '1'])
    app._launch(UserPaths(tmp_path), logging.getLogger(__name__))
    assert len(observed) == 1
    with pytest.raises(RuntimeError, match='No active desktop host'):
        current_host()


def test_render_observer_installed_after_assembly_sees_embedded_frame(tmp_path, monkeypatch):
    from scriptfall.game.simulation import Simulation
    from scriptfall.ui import host_frames
    game = Simulation()
    observed = []
    draw = host_frames.draw

    def record(*args, **kwargs):
        observed.append(kwargs['state'])
        return draw(*args, **kwargs)

    def open_pause(shell):
        monkeypatch.setattr(host_frames, 'draw', record)
        return tap(pygame.K_ESCAPE)

    frames = run_host(monkeypatch, tmp_path, game, [open_pause])
    assert observed == frames
