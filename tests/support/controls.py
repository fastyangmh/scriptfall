"""Reusable setup and drivers for controls tests."""
import pygame


def key(value, mod=0, repeat=False):
    return pygame.event.Event(pygame.KEYDOWN, key=value, mod=mod, repeat=repeat)


def tap(value):
    return [key(value), pygame.event.Event(pygame.KEYUP, key=value)]


def host(monkeypatch, tmp_path, game, schedule, *, simulation_factory=None):
    """Actual event loop and domain ticks, with a deterministic SDL event source."""
    from scriptfall.ui import app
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
    monkeypatch.setattr(pygame.display, 'flip', lambda: frames.append(game.snapshot()))
    monkeypatch.setattr('sys.argv', ['scriptfall', '--training', '--no-audio', '--script', str(tmp_path/'test.py'), '--frames', str(len(schedule))])
    app.main()
    return frames
