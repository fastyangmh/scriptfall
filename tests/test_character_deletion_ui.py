"""Exercise character deletion through the title's real keyboard and pointer input."""
from uuid import uuid4
import pygame
import pytest

from scriptfall.application import Application
from scriptfall.diagnostics import configure_logging
from scriptfall.paths import UserPaths
from scriptfall.persistence import MissingCharacterError, PersistenceError
from scriptfall.persistence.database import Database
from scriptfall.persistence.repositories import SaveRepository
from scriptfall.persistence.mappers import SaveState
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
            clicks.extend(click(menu, 1))
        return clicks

    _, screens = run_title(paths, monkeypatch, [*choose_for_deletion()[:2],
        double_click, double_click], frame_seconds=.05)
    assert screens[-1][0] == 'Delete Character?' and screens[-1][3] == 0
    assert paths.database.read_bytes() == before


@pytest.mark.parametrize('last', [False, True])
def test_stale_title_selection_and_open_reject_deleted_uuid_without_creation(display, tmp_path, monkeypatch, last):
    paths = UserPaths(tmp_path)
    rows = saved_characters(paths, 1 if last else 2)
    script = paths.prepare_script(rows[0][0])
    script.write_bytes(b'# preserved personal script\r\n')

    def remove_after_draw(menu):
        assert menu.options[0] == 'Continue'
        database = Database(paths.database, lambda _: None)
        try:
            SaveRepository(database).delete_character(rows[0][0])
        finally:
            database.close()
        return tap(pygame.K_RETURN)

    result, _ = run_title(paths, monkeypatch, [[], remove_after_draw])
    assert result['character_id'] == rows[0][0] and not result['new']
    before = paths.database.read_bytes()
    with pytest.raises(MissingCharacterError):
        Application.open(paths.database, **result, log=lambda _: None)
    assert paths.database.read_bytes() == before
    assert script.read_bytes() == b'# preserved personal script\r\n'


@pytest.mark.parametrize('last', [False, True])
def test_external_delete_refreshes_once_discards_queued_confirmation_and_preserves_others(display, tmp_path, monkeypatch, last):
    paths = UserPaths(tmp_path)
    rows = saved_characters(paths, 1 if last else 2)
    scripts = {row[0]: paths.prepare_script(row[0]) for row in rows}
    before_scripts = {identity: script.read_bytes() for identity, script in scripts.items()}
    retained = None
    database = Database(paths.database, lambda _: None)
    try:
        if not last:
            retained = SaveRepository(database).load(rows[1][0])
    finally:
        database.close()

    def remove(menu):
        assert menu.title == 'Delete Character?'
        database = Database(paths.database, lambda _: None)
        try:
            SaveRepository(database).delete_character(rows[0][0])
        finally:
            database.close()
        return [*tap(pygame.K_DOWN), *tap(pygame.K_RETURN),
                *tap(pygame.K_RETURN), *tap(pygame.K_DOWN), *tap(pygame.K_RETURN)]

    result, screens = run_title(paths, monkeypatch, [*choose_for_deletion(), remove, tap(pygame.K_ESCAPE)])
    assert result is None
    refreshed = screens[3]
    assert any('no longer in this save' in line for line in refreshed[2])
    assert all(rows[0][0][:8] not in option for option in refreshed[1])
    assert refreshed[3] == 0
    if last:
        assert refreshed[1][0] == 'New Character'
        assert 'Continue' not in refreshed[1] and 'Characters' not in refreshed[1]
    else:
        assert refreshed[0] == 'Character Select'
        assert rows[1][0][:8] in refreshed[1][0]
        assert screens[4][1][0] == 'Continue'
    database = Database(paths.database, lambda _: None)
    try:
        repository = SaveRepository(database)
        assert repository.characters() == rows[1:]
        assert repository.load() == retained
    finally:
        database.close()
    assert {identity: script.read_bytes() for identity, script in scripts.items()} == before_scripts


def test_missing_target_refresh_read_failure_is_not_empty_save_and_can_retry(display, tmp_path, monkeypatch):
    paths = UserPaths(tmp_path)
    rows = saved_characters(paths, 2)
    read = SaveRepository.character_summaries
    fail_read = [False]

    def summaries(repository):
        if fail_read[0]:
            raise PersistenceError('controlled refresh I/O failure')
        return read(repository)

    monkeypatch.setattr(SaveRepository, 'character_summaries', summaries)

    def remove(menu):
        database = Database(paths.database, lambda _: None)
        try:
            SaveRepository(database).delete_character(rows[0][0])
        finally:
            database.close()
        fail_read[0] = True
        return [*tap(pygame.K_DOWN), *tap(pygame.K_RETURN)]

    def retry(menu):
        assert menu.options[0] == 'Retry Characters'
        assert 'Continue' not in menu.options and 'New Character' not in menu.options
        fail_read[0] = False
        return tap(pygame.K_RETURN)

    _, screens = run_title(paths, monkeypatch, [*choose_for_deletion(), remove,
        tap(pygame.K_ESCAPE), retry])
    assert screens[3][0] == 'Character list unavailable'
    assert screens[3][1] == ('Retry Characters', 'Back')
    assert screens[5][0] == 'Character Select'
    assert rows[1][0][:8] in screens[5][1][0]


@pytest.mark.parametrize('pointer', [False, True])
@pytest.mark.parametrize('index', [0, 1])
def test_duplicate_labels_show_progress_and_identity_in_list_and_confirmation(display, tmp_path, monkeypatch, pointer, index):
    paths = UserPaths(tmp_path)
    database = Database(paths.database, lambda _: None)
    stamp = '2026-01-01T00:00:00+00:00'
    try:
        repository = SaveRepository(database)
        for gold in (100, 9000):
            repository.save(SaveState(str(uuid4()), 'Same', 'warrior', stamp, stamp, 0, 0, 0, (), (), gold=gold))
        summaries = repository.character_summaries()
        target = summaries[index]
        retained = repository.load(summaries[1-index].character_id)
    finally:
        database.close()
    scripts = {entry.character_id: paths.prepare_script(entry.character_id) for entry in summaries}
    before_scripts = {identity: script.read_bytes() for identity, script in scripts.items()}
    batches = choose_for_deletion(index)
    if pointer:
        batches[-1] = lambda menu: click(menu, index)
    _, screens = run_title(paths, monkeypatch, [*batches, [*tap(pygame.K_DOWN), *tap(pygame.K_RETURN)]])
    for entry in summaries:
        option = next(option for option in screens[1][1] if entry.character_id[:8] in option)
        assert f'Gold {entry.gold:,}' in option and 'Created 2026-01-01 00:00 UTC' in option
        assert 'Played 2026-01-01 00:00 UTC' in option
    confirmation = screens[2]
    assert f'Gold {target.gold:,} | ID {target.character_id[:8]}' in confirmation[2]
    database = Database(paths.database, lambda _: None)
    try:
        repository = SaveRepository(database)
        assert repository.characters() == ((retained.character_id, retained.name, retained.class_id, retained.level),)
        assert repository.load() == retained
    finally:
        database.close()
    assert {identity: script.read_bytes() for identity, script in scripts.items()} == before_scripts


def test_title_notice_is_visible_without_creating_character(display, tmp_path, monkeypatch):
    paths = UserPaths(tmp_path)
    notice = 'This character is no longer in this save. Choose another character or create a new one.'
    result, screens = run_title(paths, monkeypatch, [[], tap(pygame.K_ESCAPE)], notice=notice)
    assert result is None and notice in screens[0][2]
    database = Database(paths.database, lambda _: None)
    try:
        assert SaveRepository(database).characters() == ()
    finally:
        database.close()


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
    assert screens[3][0] == 'Character Select'
    assert screens[3][1][0].startswith('Same / Warrior / Level 1\nCreated ')
    assert rows[1-index][0][:8] in screens[3][1][0]
    assert screens[3][1][1:] == ('Delete Character', 'Back')
    assert screens[3][2] == ('Deleted Same.',)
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
            return click(menu, 1) * 2
        return [*tap(pygame.K_RETURN), *tap(pygame.K_DOWN), *tap(pygame.K_RETURN)]

    _, screens = run_title(paths, monkeypatch, [
        *choose_for_deletion()[:2], repeated_activation])
    assert screens[-1][0] == 'Delete Character?' and screens[-1][3] == 0
    assert paths.database.read_bytes() == before
