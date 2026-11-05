"""Reusable setup and drivers for controls tests."""
import logging

import pygame
from scriptfall.paths import UserPaths
from scriptfall.ui import app
from scriptfall.ui.host_state import current_host


def key(value, mod=0, repeat=False):
    return pygame.event.Event(pygame.KEYDOWN, key=value, mod=mod, repeat=repeat)


def tap(value):
    return [key(value), pygame.event.Event(pygame.KEYUP, key=value)]


def launch_session(tmp_path):
    """Run one desktop session against test storage; surface errors directly to pytest."""
    return app._launch(UserPaths(tmp_path), logging.getLogger(__name__))


def host(monkeypatch, tmp_path, game, schedule, *, simulation_factory=None):
    """Actual event loop and domain ticks, with a deterministic SDL event source."""
    monkeypatch.setenv('SDL_VIDEODRIVER', 'dummy')
    monkeypatch.setattr(app, 'Simulation', simulation_factory or (lambda *a, **kw: game))
    shells = []; frames = []; batch = iter(schedule)
    original = app.ProgrammingWindow
    def shell(*a, **kw):
        result = original(*a, **kw); result.focused_id = result.main.id
        shells.append(result); return result
    monkeypatch.setattr(app, 'ProgrammingWindow', shell)
    def events():
        entry = next(batch, [])
        return entry(shells[0]) if callable(entry) else entry
    monkeypatch.setattr(pygame.event, 'get', events)
    class Clock:
        def tick(self, fps): return 100
    monkeypatch.setattr(pygame.time, 'Clock', Clock)
    def record_frame():
        frames.append(current_host().session.simulation.snapshot())

    monkeypatch.setattr(pygame.display, 'flip', record_frame)
    monkeypatch.setattr('sys.argv', ['scriptfall', '--training', '--no-audio', '--script', str(tmp_path/'test.py'), '--frames', str(len(schedule))])
    launch_session(tmp_path)
    return frames
