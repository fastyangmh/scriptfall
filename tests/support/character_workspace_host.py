"""Reusable setup and drivers for character workspace host tests."""
import pygame
from scriptfall.ui.character_workspace import SIZE
from scriptfall.ui.display import DisplayTransform


def capture_workspace(monkeypatch):
    from scriptfall.ui import app
    captured = {}
    for name in ('ItemPanel', 'BuildPanel', 'CharacterWorkspace'):
        original = getattr(app, name)
        def factory(*args, _name=name, _original=original, **kwargs):
            result = _original(*args, **kwargs)
            captured[_name] = result
            return result
        monkeypatch.setattr(app, name, factory)
    return captured


def physical(point, window):
    viewport = DisplayTransform(SIZE, window).rect
    return (viewport.x + point[0] * viewport.width / SIZE[0],
            viewport.y + point[1] * viewport.height / SIZE[1])


def click(point, window=SIZE):
    position = physical(point, window)
    return [pygame.event.Event(kind, button=1, pos=position)
            for kind in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP)]
