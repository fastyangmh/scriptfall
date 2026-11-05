"""Shared SDL fixtures are opt-in; domain tests do not initialize a display."""
import pygame
import pytest
from scriptfall.game.simulation import Simulation
from scriptfall.scripting.runtime import ScriptRuntime
from scriptfall.ui.bindings import KEYMAP
from scriptfall.ui.programming import ProgrammingUI


@pytest.fixture
def editor_session(tmp_path, monkeypatch):
    monkeypatch.setenv('SDL_VIDEODRIVER', 'dummy')
    pygame.display.init()
    pygame.font.init()
    pygame.display.set_mode((960, 640))
    path = tmp_path/'player.py'
    path.write_text('\n'.join('abc def ghi jkl ' + 'x'*80 for _ in range(30)))
    ui = ProgrammingUI(path, editor_visible=True)
    game = Simulation()
    runtime = ScriptRuntime(path, game.logs.append, auto_start=False)
    yield ui, game, runtime
    runtime.stop()
    pygame.quit()


@pytest.fixture
def title_display(monkeypatch):
    monkeypatch.setenv('SDL_VIDEODRIVER', 'dummy')
    pygame.display.init(); pygame.font.init()
    yield
    pygame.quit()


@pytest.fixture
def headless_controls(monkeypatch):
    monkeypatch.setenv('SDL_VIDEODRIVER', 'dummy')
    monkeypatch.setenv('SDL_AUDIODRIVER', 'dummy')
    KEYMAP.configure()
    yield
    KEYMAP.configure()
    pygame.quit()
