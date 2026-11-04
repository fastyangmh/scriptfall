"""Reusable setup and drivers for editor pointer selection tests."""
import pygame
from scriptfall.ui.fonts import programming_font


def draw(ui, game, runtime, size, detached=True):
    ui.detached = detached
    surface = pygame.Surface(size)
    ui.draw(surface, game, runtime, programming_font(14), gameplay_hud=False, detached_layout=detached)
    return ui.editor._layout(ui.editor_rect(size), programming_font(14))


def event(ui, game, runtime, kind, pos=None, **kwargs):
    values = dict(kwargs)
    if pos is not None:
        values['pos'] = pos
    return ui.handle(pygame.event.Event(kind, values), runtime, game)
