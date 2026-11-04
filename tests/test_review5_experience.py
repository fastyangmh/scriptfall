"""Direct Character shortcuts retain the intended section and pause boundary."""
import pygame
import pytest

from scriptfall.game.simulation import Simulation
from scriptfall.ui.bindings import KEYMAP
from scriptfall.ui.character_workspace import PAGES
from tests.support.character_workspace_host import capture_workspace, click
from tests.support.controls import host, key, tap


@pytest.fixture(autouse=True)
def display(monkeypatch):
    monkeypatch.setenv('SDL_VIDEODRIVER', 'dummy')
    monkeypatch.setenv('SDL_AUDIODRIVER', 'dummy')
    KEYMAP.configure()
    yield
    KEYMAP.configure()
    pygame.quit()


@pytest.mark.parametrize('custom', [False, True], ids=['default', 'remapped'])
@pytest.mark.parametrize('source,target,action', [
    (source, target, action)
    for target, action in ((1, 'inventory'), (2, 'build_panel'))
    for source in range(len(PAGES)) if source != target
], ids=[f'{PAGES[source]}-to-{PAGES[target]}'
        for target in (1, 2) for source in range(len(PAGES)) if source != target])
def test_direct_character_shortcut_switches_sections_without_resuming_or_repeating(
        monkeypatch, tmp_path, custom, source, target, action):
    from scriptfall.ui import app

    game = Simulation(start='town')
    captured = capture_workspace(monkeypatch)
    runtime_calls = []
    original_update = app.ScriptRuntime.update

    def update(runtime, tick=None):
        runtime_calls.append(tick)
        return original_update(runtime, tick)

    monkeypatch.setattr(app.ScriptRuntime, 'update', update)
    bindings = {'inventory': ('x',), 'build_panel': ('y',)} if custom else {}
    opening = pygame.K_x if custom else pygame.K_i
    shortcut = (pygame.K_x if action == 'inventory' else pygame.K_y) if custom else (
        pygame.K_i if action == 'inventory' else pygame.K_b)
    paused = []
    selections = []

    def configure(shell):
        KEYMAP.configure(bindings)
        return []

    def section(shell):
        workspace, panel, builds = (captured[name] for name in
                                    ('CharacterWorkspace', 'ItemPanel', 'BuildPanel'))
        return click(workspace.controls(panel, builds)[source].rect.center)

    def before(shell):
        workspace, panel, builds = (captured[name] for name in
                                    ('CharacterWorkspace', 'ItemPanel', 'BuildPanel'))
        paused.append((workspace.active(panel, builds), workspace.page(panel, builds),
                       game.ticks, len(runtime_calls)))
        return []

    def selected(shell):
        workspace, panel, builds = (captured[name] for name in
                                    ('CharacterWorkspace', 'ItemPanel', 'BuildPanel'))
        selections.append((workspace.active(panel, builds), workspace.page(panel, builds),
                           panel.open != builds.open, game.ticks, len(runtime_calls)))
        return []

    schedule = [configure, tap(opening), section, before,
                [key(shortcut), key(shortcut), key(shortcut, repeat=True)], selected,
                [key(shortcut)], selected,
                [pygame.event.Event(pygame.KEYUP, key=shortcut)], selected,
                tap(shortcut), []]
    frames = host(monkeypatch, tmp_path, game, schedule)
    workspace, panel, builds = (captured[name] for name in
                                ('CharacterWorkspace', 'ItemPanel', 'BuildPanel'))
    assert paused[0][:2] == (True, source)
    assert all(selected[0] for selected in selections), 'A section shortcut unexpectedly resumed gameplay'
    assert selections == [(True, target, True, *paused[0][2:])] * 3
    # Only the fresh second press on the requested section closes Character.
    assert not workspace.active(panel, builds)
    assert all(frame.tick == frames[1].tick for frame in frames[1:10])
    assert 0 < frames[10].tick - frames[9].tick <= 6
    assert 0 < frames[11].tick - frames[10].tick <= 6
