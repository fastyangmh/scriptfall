"""Exercise character deletion through the title's real keyboard and pointer input."""
import pygame
import pytest

from scriptfall.application import Application
from scriptfall.diagnostics import configure_logging
from scriptfall.paths import UserPaths
from scriptfall.persistence import PersistenceError
from scriptfall.persistence.database import Database
from scriptfall.persistence.repositories import SaveRepository
from scriptfall.ui.display import DisplayTransform
from scriptfall.ui.release import Menu, title


@pytest.fixture
def display(monkeypatch):
    monkeypatch.setenv('SDL_VIDEODRIVER', 'dummy')
    pygame.display.init(); pygame.font.init()
    yield
    pygame.quit()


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


def run_title(paths, monkeypatch, batches, *, frame_seconds=.6):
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
    result = title(paths, paths.database, configure_logging(paths), frames=len(batches) + 1)
    return result, screens


def choose_for_deletion(index=0):
    return [
        [*tap(pygame.K_DOWN), *tap(pygame.K_RETURN)],
        [*tap(pygame.K_END), *tap(pygame.K_UP), *tap(pygame.K_RETURN)],
        [*(event for _ in range(index) for event in tap(pygame.K_DOWN)), *tap(pygame.K_RETURN)],
    ]


@pytest.mark.parametrize('cancel', [pygame.K_RETURN, pygame.K_ESCAPE])
def test_cancel_deletion_keeps_characters_and_selection(display, tmp_path, monkeypatch, cancel):
    paths = UserPaths(tmp_path)
    rows = saved_characters(paths, 2)
    before = paths.database.read_bytes()
    result, screens = run_title(paths, monkeypatch, [*choose_for_deletion(1), tap(cancel),
        tap(pygame.K_ESCAPE), [*tap(pygame.K_ESCAPE), *tap(pygame.K_UP), *tap(pygame.K_RETURN)]])
    assert result['character_id'] == rows[0][0]
    confirmation = next(screen for screen in screens if screen[0] == 'Delete Character?')
    assert confirmation[1] == ('Cancel', 'Delete Character') and confirmation[3] == 0
    assert 'Same / Warrior / Level 1' in confirmation[2]
    assert screens[3][0] == 'Delete Character' and screens[3][3] == 1
    assert paths.database.read_bytes() == before


def test_double_click_across_frames_cannot_delete_character(display, tmp_path, monkeypatch):
    paths = UserPaths(tmp_path)
    saved_characters(paths, 4)
    before = paths.database.read_bytes()
    clicks = []

    def double_click(menu):
        if not clicks:
            clicks.extend(click(menu, 3))
        return clicks

    _, screens = run_title(paths, monkeypatch, [*choose_for_deletion()[:2],
        double_click, double_click], frame_seconds=.05)
    assert screens[-1][0] == 'Delete Character?' and screens[-1][3] == 0
    assert paths.database.read_bytes() == before


@pytest.mark.parametrize('index', [0, 1])
def test_delete_duplicate_named_character_refreshes_list_and_continue(display, tmp_path, monkeypatch, index):
    paths = UserPaths(tmp_path)
    rows = saved_characters(paths, 2)
    script = paths.prepare_script(rows[index][0])
    script.write_bytes(b'# My strategy\r\ndef update(): pass\r\n')
    source = script.read_bytes()
    result, screens = run_title(paths, monkeypatch, [*choose_for_deletion(index),
        [*tap(pygame.K_DOWN), *tap(pygame.K_RETURN)],
        [*tap(pygame.K_ESCAPE), *tap(pygame.K_UP), *tap(pygame.K_RETURN)]])
    assert result['character_id'] == rows[1-index][0]
    assert screens[3][:3] == ('Character Select',
        ('Same / Warrior / Level 1', 'Delete Character', 'Back'), ('Deleted Same.',))
    database = Database(paths.database, lambda _: None)
    try:
        repository = SaveRepository(database)
        assert repository.characters() == (rows[1-index],)
        assert repository.load().character_id == rows[1-index][0]
    finally:
        database.close()
    assert script.read_bytes() == source


def test_delete_last_character_returns_to_new_character_flow(display, tmp_path, monkeypatch):
    paths = UserPaths(tmp_path)
    saved_characters(paths, 1)
    result, screens = run_title(paths, monkeypatch, [*choose_for_deletion(),
        [*tap(pygame.K_DOWN), *tap(pygame.K_RETURN)], tap(pygame.K_RETURN),
        [pygame.event.Event(pygame.TEXTINPUT, text='New hero'), *tap(pygame.K_DOWN), *tap(pygame.K_RETURN)]])
    assert result == dict(new=True, character_id=None, name='New hero', class_id='warrior')
    assert screens[3][1][0] == 'New Character' and screens[3][3] == 0
    assert 'Continue' not in screens[3][1] and 'Characters' not in screens[3][1]
    database = Database(paths.database, lambda _: None)
    try:
        assert not SaveRepository(database).characters()
        assert SaveRepository(database).load() is None
    finally:
        database.close()


def test_delete_failure_stays_in_confirmation_and_can_retry(display, tmp_path, monkeypatch):
    paths = UserPaths(tmp_path)
    rows = saved_characters(paths, 1)
    delete = SaveRepository.delete_character
    calls = []

    def fail_once(repository, character_id):
        calls.append(character_id)
        if len(calls) == 1:
            raise PersistenceError('injected write failure')
        delete(repository, character_id)

    monkeypatch.setattr(SaveRepository, 'delete_character', fail_once)
    _, screens = run_title(paths, monkeypatch, [*choose_for_deletion(),
        [*tap(pygame.K_DOWN), *tap(pygame.K_RETURN)],
        [*tap(pygame.K_DOWN), *tap(pygame.K_RETURN)]])
    assert calls == [rows[0][0], rows[0][0]]
    assert screens[3][0] == 'Delete Character?' and screens[3][3] == 0
    assert 'Deletion failed. Please try again.' in screens[3][2]
    assert screens[4][1][0] == 'New Character'


def test_pointer_can_choose_and_confirm_character_deletion(display, tmp_path, monkeypatch):
    paths = UserPaths(tmp_path)
    saved_characters(paths, 1)
    _, screens = run_title(paths, monkeypatch, [[],
        lambda menu: click(menu, menu.options.index('Characters')),
        lambda menu: click(menu, menu.options.index('Delete Character')),
        lambda menu: click(menu, 0),
        lambda menu: click(menu, menu.options.index('Delete Character'))])
    assert screens[3][0] == 'Delete Character?'
    assert screens[4][1][0] == 'New Character'


@pytest.mark.parametrize('pointer', [False, True])
def test_queued_input_cannot_confirm_before_warning_is_drawn(display, tmp_path, monkeypatch, pointer):
    paths = UserPaths(tmp_path)
    saved_characters(paths, 4)
    before = paths.database.read_bytes()

    def repeated_activation(menu):
        # This row overlaps the undrawn confirmation's destructive option.
        if pointer:
            return click(menu, 2) * 2
        return [*tap(pygame.K_RETURN), *tap(pygame.K_DOWN), *tap(pygame.K_RETURN)]

    _, screens = run_title(paths, monkeypatch, [
        *choose_for_deletion()[:2], repeated_activation])
    assert screens[-1][0] == 'Delete Character?' and screens[-1][3] == 0
    assert paths.database.read_bytes() == before
