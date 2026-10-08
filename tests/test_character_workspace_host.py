"""Character pages retain the real host's pause, decision and input ownership."""
from random import Random

import pygame
import pytest

from scriptfall.game.commands import SaveBuildPreset
from scriptfall.game.items.generation import generate_item
from scriptfall.game.items.models import Rarity
from scriptfall.game.progression import Progression
from scriptfall.game.simulation import Simulation
from scriptfall.ui.builds import BuildPanel
from scriptfall.ui.character_workspace import CONTENT, SIZE
from scriptfall.ui.display import DisplayTransform
from test_controls import host, key, tap


def capture_workspace(monkeypatch):
    from scriptfall.ui import app
    captured = {}
    for name in ('ItemPanel', 'BuildPanel', 'CharacterWorkspace'):
        original = getattr(app, name)
        def factory(*args, _name=name, _original=original, **kwargs):
            result = _original(*args, **kwargs)
            captured[_name] = result
            return result
        monkeypatch.setattr(app, name, factory)
    return captured


def physical(point, window):
    viewport = DisplayTransform(SIZE, window).rect
    return (viewport.x + point[0] * viewport.width / SIZE[0],
            viewport.y + point[1] * viewport.height / SIZE[1])


def click(point, window=SIZE):
    position = physical(point, window)
    return [pygame.event.Event(kind, button=1, pos=position)
            for kind in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP)]


@pytest.mark.parametrize('tab,pending,value', [
    (0, 'pending_skill', 'respec'), (1, 'pending_attribute', 'strength'),
    (2, 'pending_preset', None), (3, 'pending_paragon', 'reset'),
    (4, 'pending_talent', 'reset'),
])
def test_build_preview_retains_ownership_of_brackets_and_inner_tabs(tab, pending, value):
    game = Simulation(start='town', progression=Progression(40))
    game.commands.submit(SaveBuildPreset('Protected preview'))
    game.flush_management()
    panel = BuildPanel(open=True)
    panel.select_tab(tab)
    value = ('delete', game.presets.records[0].id) if pending == 'pending_preset' else value
    setattr(panel, pending, value)
    state = game.snapshot()
    events = [key(pygame.K_LEFTBRACKET), key(pygame.K_RIGHTBRACKET)]
    events += [pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=control.rect.center)
               for control in panel.tabs()]
    for event in events:
        assert panel.handle(event, state, game.commands.submit)
        assert panel.tab_index == tab and getattr(panel, pending) == value
        assert not game.commands.pending()
    panel.handle(key(pygame.K_ESCAPE), state, game.commands.submit)
    assert panel.open and getattr(panel, pending) is None


def test_build_workspace_mode_has_one_section_navigation_row():
    panel = BuildPanel(open=True)
    assert len(panel.tabs()) == 5
    panel.workspace_mode = True
    assert panel.tabs() == ()


@pytest.mark.parametrize('opener', [pygame.K_i, pygame.K_b])
def test_host_character_pages_pause_world_and_python_without_catchup(monkeypatch, tmp_path, opener):
    from scriptfall.ui import app
    calls = []
    original = app.ScriptRuntime.update
    def update(runtime, tick=None):
        calls.append(tick)
        return original(runtime, tick)
    monkeypatch.setattr(app.ScriptRuntime, 'update', update)
    captured = capture_workspace(monkeypatch)
    paused_calls = []
    def observe(shell):
        paused_calls.append(len(calls))
        return []
    other = pygame.K_b if opener == pygame.K_i else pygame.K_i
    game = Simulation(start='town')
    frames = host(monkeypatch, tmp_path, game, [
        [], tap(opener), observe, [], tap(pygame.K_F8), tap(other), observe,
        click((80, 55)), observe, [], tap(pygame.K_ESCAPE), []])
    assert len(set(frame.tick for frame in frames[1:10])) == 1
    assert paused_calls[0] == paused_calls[1] == paused_calls[2]
    assert 0 < frames[10].tick - frames[9].tick <= 6
    assert 0 < frames[11].tick - frames[10].tick <= 6
    assert not captured['ItemPanel'].open and not captured['BuildPanel'].open


def test_host_pending_preview_blocks_outer_tabs_inner_tabs_and_panel_shortcuts(monkeypatch, tmp_path):
    captured = capture_workspace(monkeypatch)
    game = Simulation(start='town', progression=Progression(10))
    def pending(shell):
        panel = captured['BuildPanel']
        assert panel.open and panel.tab_index == 1 and panel.pending_attribute == 'strength'
        assert not captured['ItemPanel'].open
        return []
    def cancelled(shell):
        panel = captured['BuildPanel']
        assert panel.open and panel.tab_index == 1 and panel.pending_attribute is None
        return []
    frames = host(monkeypatch, tmp_path, game, [
        tap(pygame.K_b), tap(pygame.K_RIGHTBRACKET), tap(pygame.K_RETURN), pending,
        tap(pygame.K_LEFTBRACKET), tap(pygame.K_RIGHTBRACKET), tap(pygame.K_i), tap(pygame.K_b),
        click((80, 55)), click((CONTENT.x + 40, CONTENT.y + 12)), pending,
        tap(pygame.K_ESCAPE), cancelled, tap(pygame.K_ESCAPE), []])
    assert all(frame.tick == frames[0].tick for frame in frames[:-2])
    assert not captured['BuildPanel'].open
    assert not any(event.type == 'attributes_changed' for event in game.events.views())


@pytest.mark.parametrize('window', [(1280, 720), (640, 360), (1920, 1080), (1100, 800), (251, 137)])
def test_host_inventory_pointer_uses_workspace_content_at_fitted_sizes(monkeypatch, tmp_path, window):
    captured = capture_workspace(monkeypatch)
    game = Simulation(start='town')
    item = generate_item('iron_sword', Rarity.RARE, 1, Random(13))
    game.items.inventory.add(item)
    def resize(shell):
        pygame.display.set_mode(window, pygame.RESIZABLE)
        shell.refresh_main()
        shell.focused_id = shell.main.id
        captured['ItemPanel'].selected_id = item.id
        return []
    def equip(shell):
        control = next(control for control in captured['ItemPanel'].controls() if control.action == 'equip')
        return click((CONTENT.x + control.rect.centerx * 2,
                      CONTENT.y + control.rect.centery * 2), window)
    def empty(shell):
        assert not any(view.item for view in game.snapshot().equipment)
        return []
    frames = host(monkeypatch, tmp_path, game, [tap(pygame.K_i), resize,
        click((CONTENT.right, 200), window), click((CONTENT.left, CONTENT.bottom), window),
        click((1100, 400), window), click((0, 0), window), empty, equip, []])
    assert all(frame.tick == frames[0].tick for frame in frames)
    assert any(view.item and view.item.id == item.id for view in frames[-1].equipment)
    assert sum(event.type == 'item_equipped' for event in game.events.views()) == 1


def test_host_page_transitions_require_fresh_movement_press(monkeypatch, tmp_path):
    game = Simulation(start='town')
    frames = host(monkeypatch, tmp_path, game, [
        [key(pygame.K_RIGHT)], [], tap(pygame.K_i), tap(pygame.K_RIGHTBRACKET),
        tap(pygame.K_ESCAPE), [key(pygame.K_RIGHT)], [],
        [pygame.event.Event(pygame.KEYUP, key=pygame.K_RIGHT)], [key(pygame.K_RIGHT)], []])
    assert all(frame.player.position == frames[1].player.position for frame in frames[2:8])
    assert frames[-1].player.position[0] > frames[7].player.position[0]


def test_host_inventory_search_owns_save_panel_and_programming_shortcuts(monkeypatch, tmp_path):
    captured = capture_workspace(monkeypatch)
    game = Simulation(start='town')
    text = 'wasd1234qe # 台灣'
    def searching(shell):
        panel = captured['ItemPanel']
        assert panel.open and panel.organization.searching and panel.organization.text == text
        assert not captured['BuildPanel'].open and not shell.ui.editor_visible
        assert not any('[Save]' in message for message in game.logs)
        return []
    def stopped_search(shell):
        assert captured['ItemPanel'].open and not captured['ItemPanel'].organization.searching
        return []
    save = [key(pygame.K_s, pygame.KMOD_CTRL), pygame.event.Event(pygame.KEYUP, key=pygame.K_s)]
    frames = host(monkeypatch, tmp_path, game, [tap(pygame.K_i), tap(pygame.K_SLASH),
        [pygame.event.Event(pygame.TEXTINPUT, text=text)],
        tap(pygame.K_i) + tap(pygame.K_b) + tap(pygame.K_F4) + tap(pygame.K_F5)
        + tap(pygame.K_F8) + tap(pygame.K_RIGHTBRACKET) + save,
        searching, tap(pygame.K_ESCAPE), stopped_search, save, tap(pygame.K_ESCAPE), []])
    assert all(frame.tick == frames[0].tick for frame in frames[:8])
    assert sum('[Save]' in message for message in game.logs) == 1
    assert not captured['ItemPanel'].open
