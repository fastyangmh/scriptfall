"""Controls returns to its actual entry screen through the real title and game hosts."""
import pygame
import pytest

from tests.support.controls import host, key, tap
from scriptfall.diagnostics import configure_logging
from scriptfall.game.simulation import Simulation
from scriptfall.paths import UserPaths
from scriptfall.persistence.mappers import Preferences
from scriptfall.ui.bindings import KEYMAP
from scriptfall.ui.display import DisplayTransform
from scriptfall.ui.release import Menu, title
from scriptfall.ui.settings import SettingsPanel


@pytest.fixture(autouse=True)
def clean_controls(monkeypatch):
    monkeypatch.setenv('SDL_VIDEODRIVER', 'dummy')
    KEYMAP.configure()
    yield
    KEYMAP.configure()
    pygame.quit()


def capture_view(monkeypatch):
    view = {}
    menu_draw, settings_draw = Menu.draw, SettingsPanel.draw

    def draw_menu(menu, *args):
        menu_draw(menu, *args)
        view['screen'] = ('title' if menu.title.startswith('SCRIPTFALL') else
                          'pause' if menu.title.startswith('Game paused') else menu.title)

    def draw_settings(panel, *args):
        settings_draw(panel, *args)
        view.update(panel=panel, screen='controls' if panel.controls_open else 'settings')

    monkeypatch.setattr(Menu, 'draw', draw_menu)
    monkeypatch.setattr(SettingsPanel, 'draw', draw_settings)
    return view


def expect_view(view, screen):
    def inspect(*_):
        assert view['screen'] == screen
        assert view['panel'].open == (screen in ('controls', 'settings'))
        assert view['panel'].controls_open == (screen == 'controls')
        return []
    return inspect


def leave(view, method):
    def events(*_):
        if method == 'escape':
            return tap(pygame.K_ESCAPE)
        panel = view['panel']
        rect = (dict(panel.controls.buttons())['Back'] if panel.controls_open
                else panel.back_rect)
        fitted = DisplayTransform((480, 270), pygame.display.get_window_size()).rect
        point = (fitted.x + rect.centerx * fitted.width / 480,
                 fitted.y + rect.centery * fitted.height / 270)
        return [pygame.event.Event(kind, button=1, pos=point)
                for kind in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP)]
    return events


@pytest.mark.parametrize('nested', [False, True], ids=['direct', 'via-settings'])
@pytest.mark.parametrize('method', ['escape', 'pointer'])
def test_title_controls_returns_to_entry_screen(monkeypatch, tmp_path, nested, method):
    view = capture_view(monkeypatch)
    schedule = [tap(pygame.K_DOWN) * (3 if nested else 2) + tap(pygame.K_RETURN)]
    if nested:
        schedule += [tap(pygame.K_END) + tap(pygame.K_RETURN)]
    schedule += [expect_view(view, 'controls'), leave(view, method),
                 expect_view(view, 'settings' if nested else 'title')]
    if nested:
        schedule += [leave(view, method), expect_view(view, 'title')]
    batch = iter(schedule)

    def events():
        entry = next(batch, [])
        return entry() if callable(entry) else entry

    monkeypatch.setattr(pygame.event, 'get', events)
    paths = UserPaths(tmp_path)
    assert title(paths, paths.database, configure_logging(paths), frames=len(schedule)) is None


@pytest.mark.parametrize('nested', [False, True], ids=['direct', 'via-settings'])
@pytest.mark.parametrize('method', ['escape', 'pointer'])
def test_pause_controls_returns_to_entry_screen_without_resuming(monkeypatch, tmp_path, nested, method):
    view = capture_view(monkeypatch)
    schedule = [[], tap(pygame.K_ESCAPE),
                tap(pygame.K_DOWN) * (3 if nested else 4) + tap(pygame.K_RETURN)]
    if nested:
        schedule += [tap(pygame.K_END) + tap(pygame.K_RETURN)]
    schedule += [expect_view(view, 'controls'), leave(view, method),
                 expect_view(view, 'settings' if nested else 'pause')]
    if nested:
        schedule += [leave(view, method), expect_view(view, 'pause')]
    schedule += [tap(pygame.K_ESCAPE), []]
    frames = host(monkeypatch, tmp_path, Simulation(start='town'), schedule)
    assert all(frame.tick == frames[0].tick for frame in frames[1:-2])
    assert frames[-2].tick > frames[-3].tick
    assert frames[-1].tick > frames[-2].tick


@pytest.mark.parametrize('nested', [False, True], ids=['direct', 'via-settings'])
@pytest.mark.parametrize('mode', ['capture', 'confirm', 'reset_one', 'reset_all'])
def test_escape_cancels_binding_dialog_before_returning_to_entry_screen(nested, mode):
    panel = SettingsPanel()
    preferences = Preferences()
    panel.show_controls(preferences, return_to_settings=nested)
    panel.controls.selected = panel.controls.actions.index('evade')
    start_key = pygame.K_DELETE if mode == 'reset_one' else pygame.K_r if mode == 'reset_all' else pygame.K_RETURN
    panel.handle(key(start_key), preferences)
    if mode == 'confirm':
        panel.handle(key(pygame.K_x), preferences)
    assert panel.controls.mode == mode
    _, updated = panel.handle(key(pygame.K_ESCAPE), preferences)
    assert panel.open and panel.controls_open and panel.controls.mode == 'list'
    assert updated == preferences and KEYMAP.label('evade') == 'C'
    panel.handle(key(pygame.K_ESCAPE), preferences)
    assert not panel.controls_open and panel.open == nested
