"""Reusable setup and drivers for character deletion ui tests."""
import pygame
from scriptfall.application import Application
from scriptfall.diagnostics import configure_logging
from scriptfall.persistence.database import Database
from scriptfall.persistence.repositories import SaveRepository
from scriptfall.ui.display import DisplayTransform
from scriptfall.ui.release import Menu, title


def tap(key):
    return [pygame.event.Event(pygame.KEYDOWN, key=key, mod=0),
            pygame.event.Event(pygame.KEYUP, key=key)]


def click(menu, index):
    transform = DisplayTransform(menu._size, pygame.display.get_window_size())
    x = menu.padding + 10
    y = menu.option_y + (index - menu.scroll) * menu._row_height + menu._row_height // 2
    position = (round(transform.rect.x + x * transform.rect.width / menu._size[0]),
                round(transform.rect.y + y * transform.rect.height / menu._size[1]))
    return [pygame.event.Event(kind, button=1, pos=position)
            for kind in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP)]


def saved_characters(paths, count):
    for _ in range(count):
        app = Application.open(paths.database, new=True, name='Same', log=lambda _: None)
        app.close()
    database = Database(paths.database, lambda _: None)
    try:
        return SaveRepository(database).characters()
    finally:
        database.close()


def run_title(paths, monkeypatch, batches, *, frame_seconds=.6, notice=None):
    schedule = iter(batches)
    current = [None]
    screens = []
    elapsed = [0.0]
    draw = Menu.draw

    def record(menu, surface, font):
        draw(menu, surface, font)
        current[0] = menu
        screens.append((menu.title, menu.options, menu.lines, menu.selected))

    def events():
        elapsed[0] += frame_seconds
        batch = next(schedule, [])
        return batch(current[0]) if callable(batch) else batch

    monkeypatch.setattr(Menu, 'draw', record)
    monkeypatch.setattr(pygame.event, 'get', events)
    monkeypatch.setattr('scriptfall.ui.release.monotonic', lambda: elapsed[0])
    result = title(paths, paths.database, configure_logging(paths), frames=len(batches) + 1, notice=notice)
    return result, screens


def choose_for_deletion(index=0):
    return [
        [*tap(pygame.K_DOWN), *tap(pygame.K_RETURN)],
        [*tap(pygame.K_END), *tap(pygame.K_UP), *tap(pygame.K_RETURN)],
        [*(event for _ in range(index) for event in tap(pygame.K_DOWN)), *tap(pygame.K_RETURN)],
    ]
