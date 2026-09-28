"""Missing preferred fonts must not prevent title/game/editor startup."""
import sys

import pygame
import pytest

from scriptfall.ui import fonts


@pytest.fixture
def installed_paths(monkeypatch):
    pygame.font.init()
    ui_path = pygame.font.match_font(fonts.UI_FONTS)
    code_path = pygame.font.match_font(fonts.CODE_FONTS)
    assert ui_path and code_path, 'Test host needs installed UI and monospace fonts'
    monkeypatch.setenv('SDL_VIDEODRIVER', 'dummy')
    yield ui_path, code_path
    pygame.quit()


@pytest.mark.parametrize('catalog_only', [False, True])
def test_startup_without_preferred_fonts(installed_paths, monkeypatch, tmp_path, catalog_only):
    ui_path, code_path = installed_paths
    available = {'unknownsans': ui_path, 'unknownfixed': code_path} if catalog_only else {
        'segoeui': ui_path, 'consolas': code_path}
    monkeypatch.setattr(pygame.font, 'match_font', lambda name: available.get(name))
    monkeypatch.setattr(pygame.font, 'get_fonts', lambda: list(available))
    code = fonts.programming_font()
    assert len({metric[4] for metric in code.metrics('0O1lIWM._[]{}()=;:')}) == 1
    assert fonts.ui_font().render('Agyp_:0', False, 'white').get_bounding_rect().height <= 11
    from scriptfall.ui.app import main
    for arguments in ([], ['--training']):
        monkeypatch.setattr(sys, 'argv', ['scriptfall', '--user-data', str(tmp_path),
                                        '--frames', '2', '--no-audio', *arguments])
        main()


def test_unreadable_font_is_skipped(installed_paths, monkeypatch):
    _, code_path = installed_paths
    monkeypatch.setattr(pygame.font, 'match_font', lambda name:
                        '/missing/font.ttf' if name == 'menlo' else code_path)
    assert fonts.programming_font().size('Python')[0] > 0


def test_proportional_font_is_not_used_for_code(installed_paths, monkeypatch):
    ui_path, _ = installed_paths
    monkeypatch.setattr(pygame.font, 'match_font', lambda name: ui_path)
    monkeypatch.setattr(pygame.font, 'get_fonts', lambda: ['onlysans'])
    with pytest.raises(pygame.error, match='monospace'):
        fonts.programming_font()
