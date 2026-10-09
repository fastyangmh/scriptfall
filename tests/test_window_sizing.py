"""Default 1280×720 windows and fitted, crisp coordinate-preserving display."""
from dataclasses import replace
import pygame
import pytest
from scriptfall.persistence.mappers import Preferences
from scriptfall.ui.display import DEFAULT_UI_SCALE, GAME_WINDOW_BASE, DisplayTransform, game_window_size


@pytest.fixture
def display(monkeypatch):
    monkeypatch.setenv('SDL_VIDEODRIVER', 'dummy')
    monkeypatch.setenv('SDL_AUDIODRIVER', 'dummy')
    pygame.display.init(); pygame.font.init()
    yield
    pygame.quit()


def test_default_and_persisted_scale_values_keep_their_valid_range():
    assert GAME_WINDOW_BASE == (640, 360)
    assert Preferences().ui_scale == DEFAULT_UI_SCALE == 2
    assert game_window_size() == (1280, 720)
    assert [game_window_size(scale) for scale in (1, 2, 3)] == [(640, 360), (1280, 720), (1920, 1080)]


@pytest.mark.parametrize('scale', (0, 4, True, 2.0, '2'))
def test_invalid_window_scale_is_rejected(scale):
    with pytest.raises(ValueError, match='window scale'):
        game_window_size(scale)


@pytest.mark.parametrize('scale', (1, 2, 3))
def test_saved_scale_roundtrip_requires_no_preference_migration(tmp_path, scale):
    from scriptfall.persistence.database import Database
    from scriptfall.persistence.repositories import SaveRepository
    database = Database(tmp_path/'display.db')
    try:
        repository = SaveRepository(database)
        prefs = Preferences(ui_scale=scale, master_volume=.3, auto_loot=True)
        repository.save_preferences(prefs)
        assert repository.preferences() == prefs
        assert game_window_size(repository.preferences().ui_scale) == (640*scale, 360*scale)
    finally:
        database.close()


@pytest.mark.parametrize('logical', ((480, 270), (640, 520), (960, 540)))
@pytest.mark.parametrize('window', ((640, 360), (1280, 720), (1920, 1080), (240, 135), (1000, 1000)))
def test_fitted_canvas_keeps_all_corners_and_exact_pointer_roundtrip(logical, window):
    transform = DisplayTransform(logical, window)
    canvas = pygame.Surface(logical)
    colors = ((255, 0, 0), (0, 255, 0), (0, 0, 255), (255, 255, 0))
    w, h = logical
    for color, rect in zip(colors, ((0, 0, w//2, h//2), (w//2, 0, w-w//2, h//2),
                                    (0, h//2, w//2, h-h//2), (w//2, h//2, w-w//2, h-h//2))):
        canvas.fill(color, rect)
    target = pygame.Surface(window)
    transform.draw(canvas, target)
    rect = transform.rect
    assert pygame.Rect((0, 0), window).contains(rect)
    assert rect.width == window[0] or rect.height == window[1]
    corners = ((rect.left, rect.top), (rect.right-1, rect.top),
               (rect.left, rect.bottom-1), (rect.right-1, rect.bottom-1))
    for physical, color in zip(corners, colors):
        assert target.get_at(physical)[:3] == color
        x, y = transform.point(physical)
        assert (rect.x+x*rect.width/w, rect.y+y*rect.height/h) == pytest.approx(physical)
    assert transform.point((rect.right, rect.top)) is None
    assert transform.point((rect.left, rect.bottom)) is None
    if logical == (480, 270) and window == (1280, 720):
        assert rect == pygame.Rect(0, 0, 1280, 720)  # No 960×540 island inside the default window.
        assert transform.scale == pytest.approx(8/3)


@pytest.mark.parametrize('scale', (1, 2, 3))
def test_title_applies_saved_window_size(display, tmp_path, scale):
    from scriptfall.diagnostics import configure_logging
    from scriptfall.paths import UserPaths
    from scriptfall.persistence.database import Database
    from scriptfall.persistence.repositories import SaveRepository
    from scriptfall.ui.release import title
    paths = UserPaths(tmp_path)
    database = Database(paths.database)
    SaveRepository(database).save_preferences(Preferences(ui_scale=scale))
    database.close()
    assert title(paths, paths.database, configure_logging(paths), frames=1) is None
    assert pygame.display.get_surface().get_size() == game_window_size(scale)


def test_recovery_uses_default_1280_window(display, tmp_path):
    from scriptfall.paths import UserPaths
    from scriptfall.ui.release import recovery
    assert not recovery(UserPaths(tmp_path), frames=1)
    assert pygame.display.get_surface().get_size() == (1280, 720)


def test_settings_displays_actual_pixel_size_and_keeps_minus_plus_reachable(display):
    from scriptfall.ui.fonts import ui_font
    from scriptfall.ui.settings import SettingsPanel, SETTINGS_ROWS
    panel = SettingsPanel(); panel.open = True
    panel.selected = next(i for i, (name, _) in enumerate(SETTINGS_ROWS) if name == 'ui_scale')
    base = ui_font(14)
    class Font:
        def __init__(self): self.labels = []
        def render(self, text, *args): self.labels.append(text); return base.render(text, *args)
        def __getattr__(self, name): return getattr(base, name)
    font = Font(); surface = pygame.Surface((480, 270)); prefs = Preferences()
    panel.draw(surface, font, prefs)
    assert '1280×720' in font.labels
    row = next(rect for index, rect in panel.row_rects() if index == panel.selected)
    minus, plus = panel.adjustment_rects(row)
    value = panel.value_rect(row, base, '1920×1080')
    assert value.right + 8 <= minus.left
    assert value.width == base.size('1920×1080')[0]
    assert value.left > row.left + base.size('> Window size')[0]
    _, prefs = panel.handle(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=plus.center), prefs)
    assert prefs.ui_scale == 3
    _, prefs = panel.handle(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=minus.center), prefs)
    assert prefs.ui_scale == 2
