"""Real menu input and font output remain readable across character lists."""
import pygame
import pytest

from scriptfall.application import Application
from scriptfall.paths import UserPaths
from scriptfall.persistence.database import Database
from scriptfall.persistence.repositories import SaveRepository
from scriptfall.persistence.repositories import CharacterSummary
from scriptfall.ui.display import DisplayTransform
from scriptfall.ui.fonts import glyph_supported, resolve_menu_font
from scriptfall.ui.release import Menu, _character_menu, _delete_confirmation
from test_character_deletion_ui import (choose_for_deletion, click, display, run_title,
                                        saved_characters, tap)


def physical(point, transform):
    return (round(transform.rect.x + point[0] * transform.rect.width / transform.logical[0]),
            round(transform.rect.y + point[1] * transform.rect.height / transform.logical[1]))


def test_title_24_character_first_wheel_without_motion_and_page_navigation(display, tmp_path, monkeypatch):
    paths = UserPaths(tmp_path)
    saved_characters(paths, 24)
    before = paths.database.read_bytes()
    pointer = [(0, 0)]
    monkeypatch.setattr(pygame.mouse, 'get_pos', lambda: pointer[0])
    page_steps = []

    def open_delete(menu):
        events = click(menu, menu.options.index('Delete Character'))
        pointer[0] = events[0].pos
        return events

    def wheel(menu):
        assert menu.title == 'Delete Character' and menu.pointer is None
        page_steps.append(menu.visible_rows(menu._size[1]))
        return [pygame.event.Event(pygame.MOUSEWHEEL, x=0, y=-1)]

    _, screens = run_title(paths, monkeypatch, [
        [*tap(pygame.K_DOWN), *tap(pygame.K_RETURN)],
        [*tap(pygame.K_END), *tap(pygame.K_UP)], open_delete, wheel,
        tap(pygame.K_PAGEDOWN), tap(pygame.K_END), tap(pygame.K_PAGEUP), tap(pygame.K_HOME)])
    assert screens[3][3] == 1
    assert screens[4][3] == 1 + page_steps[0]
    assert screens[5][3] == 24
    assert screens[6][3] == 24 - page_steps[0]
    assert screens[7][3] == 0
    assert paths.database.read_bytes() == before


@pytest.mark.parametrize('window_size', [(640, 360), (1280, 720), (1920, 1080)])
def test_wrapped_text_and_list_have_independent_focus_and_scaled_wheel(display, monkeypatch, window_size):
    canvas = pygame.Surface((480, 270))
    font = pygame.font.Font(None, 14)
    menu = Menu('Mixed information', tuple(f'Character {index}' for index in range(24)),
                tuple(f'Long information row {index}' for index in range(40)))
    transform = DisplayTransform(canvas.get_size(), window_size)
    menu.draw(canvas, font)
    assert menu.text_overflow
    menu.handle(tap(pygame.K_PAGEDOWN)[0], transform)
    assert menu.selected == menu.visible_rows(270) and menu.text_scroll == 0
    text_point = physical((menu.padding + 5, 48), transform)
    monkeypatch.setattr(pygame.mouse, 'get_pos', lambda: text_point)
    menu.handle(pygame.event.Event(pygame.MOUSEWHEEL, x=0, y=-1), transform)
    assert menu.text_scroll == 3
    selected = menu.selected
    menu.handle(tap(pygame.K_END)[0], transform)
    assert menu.text_scroll == len(menu._wrapped_lines) - menu.text_capacity
    assert menu.selected == selected
    menu.handle(tap(pygame.K_HOME)[0], transform)
    assert menu.text_scroll == 0
    list_point = physical((menu.padding + 5, menu.option_y + 5), transform)
    monkeypatch.setattr(pygame.mouse, 'get_pos', lambda: list_point)
    menu.handle(pygame.event.Event(pygame.MOUSEWHEEL, x=0, y=-1), transform)
    assert menu.selected == selected + 1
    menu.handle(tap(pygame.K_END)[0], transform)
    menu.draw(canvas, font)
    assert menu.selected == 23 and menu.scroll <= 23 < menu.scroll + menu.visible_rows(270)
    monkeypatch.setattr(pygame.mouse, 'get_pos', lambda: (-1, -1))
    menu.handle(pygame.event.Event(pygame.MOUSEWHEEL, x=0, y=1), transform)
    assert menu.selected == 23 and menu.text_scroll == 0


def test_subsurface_menu_wheel_uses_translated_position_and_preserves_letterboxes(display, monkeypatch):
    parent = pygame.Surface((900, 700))
    canvas = parent.subsurface(pygame.Rect(310, 330, 480, 270))
    menu = Menu('Embedded information', tuple(f'Option {index}' for index in range(24)),
                tuple(f'Long information row {index}' for index in range(40)))
    menu.draw(canvas, pygame.font.Font(None, 14))

    def untranslated_pointer():
        pytest.fail('An explicitly translated wheel must not sample whole-window coordinates')

    monkeypatch.setattr(pygame.mouse, 'get_pos', untranslated_pointer)
    menu.handle(pygame.event.Event(pygame.MOUSEWHEEL, x=0, y=-1, pos=(menu.padding + 5, 48)))
    assert menu.text_scroll == 3 and menu.selected == 0
    menu.handle(pygame.event.Event(pygame.MOUSEWHEEL, x=0, y=-1,
                                  pos=(menu.padding + 5, menu.option_y + 5)))
    assert menu.selected == 1 and menu.text_scroll == 3
    menu.handle(pygame.event.Event(pygame.MOUSEWHEEL, x=0, y=-1, pos=(-1, -1)))
    assert menu.selected == 1 and menu.text_scroll == 3
    transform = DisplayTransform(canvas.get_size(), (800, 800))
    assert transform.point((1, 1)) is None
    menu.handle(pygame.event.Event(pygame.MOUSEWHEEL, x=0, y=-1, pos=(1, 1)), transform)
    assert menu.selected == 1 and menu.text_scroll == 3


def test_short_status_uses_list_keys_and_long_back_page_uses_text_keys(display):
    canvas = pygame.Surface((480, 270)); font = pygame.font.Font(None, 14)
    for line in ('Choose a character to delete.', 'Deleted Same.'):
        menu = Menu('Characters', tuple(str(i) for i in range(24)), (line,))
        menu.draw(canvas, font)
        assert not menu.text_overflow
        menu.handle(tap(pygame.K_END)[0])
        assert menu.selected == 23 and menu.text_scroll == 0
        menu.handle(tap(pygame.K_HOME)[0])
        assert menu.selected == 0
    menu = Menu('Diagnostics', ('Back',), tuple('Very long information ' * 3 for _ in range(30)))
    menu.draw(canvas, font)
    menu.handle(tap(pygame.K_END)[0])
    assert menu.selected == 0 and menu.text_scroll > 0
    menu.handle(tap(pygame.K_HOME)[0])
    assert menu.text_scroll == 0


def test_font_coverage_rejects_real_replacement_bitmap_and_handles_unloadable_candidates(display, monkeypatch):
    base = pygame.font.Font(None, 14)
    # SDL may provide metrics for the replacement. The actual bitmap must decide.
    assert not glyph_supported(base, '\U0010ffff')
    assert glyph_supported(base, 'A')
    monkeypatch.setattr('scriptfall.ui.fonts.menu_font_candidates', lambda: iter(('/no/such/font.ttf',)))
    selected, path, missing = resolve_menu_font(base, 'Name \U0010ffff')
    assert selected is base and path is None and '\U0010ffff' in missing
    menu = Menu('New Character', ('Back',), ('Name: A\U0010ffff',))
    menu.draw(pygame.Surface((480, 270)), base)
    assert '[U+10FFFF]' in menu._display_lines[-1]
    assert menu._display_lines[0].startswith('Font missing glyphs:')


def test_long_missing_name_confirmation_scrolls_warning_without_arming_delete(display, monkeypatch):
    monkeypatch.setattr('scriptfall.ui.fonts.menu_font_candidates', lambda: iter(()))
    stamp = '2026-01-01T00:00:00+00:00'
    characters = tuple(CharacterSummary('00000000-0000-4000-8000-' + suffix, '戰' * 24,
        'warrior', 1, stamp, stamp, 100) for suffix in ('000000000001', '000000000002'))
    base = pygame.font.Font(None, 22)
    surface = pygame.Surface((480, 270))
    listing = _character_menu(characters)
    listing.draw(surface, base)
    # Even identical display times and assets use unambiguous IDs; long escaped
    # names and all summary lines remain inside the selected row's viewport.
    assert characters[0].character_id in listing.options[0]
    assert characters[1].character_id in listing.options[1]
    assert listing.option_y + listing._row_height <= 270
    menu = _delete_confirmation(characters[0], characters)
    menu.draw(surface, base)
    assert menu.text_overflow and menu.selected == 0
    menu.handle(tap(pygame.K_END)[0])
    menu.draw(surface, base)
    assert menu.selected == 0 and menu.options[menu.selected] == 'Cancel'
    visible = menu._wrapped_lines[menu.text_scroll:menu.text_scroll + menu.text_capacity]
    assert 'Your script files will be kept.' in visible
    assert 'This cannot be undone.' in visible
    assert menu.handle(tap(pygame.K_ESCAPE)[0]) == 'Back'


@pytest.mark.parametrize('fallback_available', [False, True])
def test_textinput_save_reopen_and_delete_cancel_preserve_unicode_names(display, tmp_path, monkeypatch, fallback_available):
    paths = UserPaths(tmp_path)
    base = pygame.font.Font(None, 14)
    monkeypatch.setattr('scriptfall.ui.fonts.ui_font', lambda size=14: base)
    if not fallback_available:
        monkeypatch.setattr('scriptfall.ui.fonts.menu_font_candidates', lambda: iter(()))
    displayed = []
    draw = Menu.draw

    def record(menu, surface, font):
        draw(menu, surface, font)
        displayed.append((menu.title, menu._display_lines, menu._display_options, menu._missing_glyphs))

    monkeypatch.setattr(Menu, 'draw', record)
    names = ('戰士甲', '法師乙', 'Latin戰士甲' * 3)
    expected = tuple(name[:24] for name in names)
    for index, name in enumerate(names):
        navigate = ([*tap(pygame.K_DOWN), *tap(pygame.K_DOWN)] if index else []) + tap(pygame.K_RETURN)
        result, _ = run_title(paths, monkeypatch, [navigate,
            [pygame.event.Event(pygame.TEXTINPUT, text=name)],
            [*tap(pygame.K_DOWN), *tap(pygame.K_RETURN)]])
        assert result['name'] == expected[index]
        app = Application.open(paths.database, **result, log=lambda _: None)
        assert app.close()
    before = paths.database.read_bytes()
    for index in range(len(names)):
        run_title(paths, monkeypatch, [*choose_for_deletion(index), tap(pygame.K_ESCAPE)])
    assert paths.database.read_bytes() == before
    database = Database(paths.database, lambda _: None)
    try:
        rows = SaveRepository(database).characters()
        assert {row[1] for row in rows} == set(expected)
        for identity, name, *_ in rows:
            app = Application.open(paths.database, character_id=identity, log=lambda _: None)
            assert app.state.name == name
            app.database.close()
    finally:
        database.close()
    confirmations = [lines for title, lines, _, _ in displayed if title == 'Delete Character?']
    assert confirmations
    if not fallback_available:
        assert all(any('Font missing glyphs:' in line for line in lines) for lines in confirmations)
        assert any('[U+6230]' in line for lines in confirmations for line in lines)
        assert any('[U+6CD5]' in line for lines in confirmations for line in lines)
    else:
        # Platform fonts differ. Actual coverage or explicit code points are both
        # safe; an absent system CJK font must never turn this into a skipped case.
        selected, _, missing = resolve_menu_font(base, ''.join(expected))
        for name in expected:
            visible = ''.join(f'[U+{ord(c):04X}]' if c in missing else c for c in name)
            assert any(visible in line for lines in confirmations for line in lines)
        assert all(glyph_supported(selected, character) for character in set(''.join(expected))-missing)
