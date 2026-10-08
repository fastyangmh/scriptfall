"""Native HUD controls routed through the actual SDL host and domain ticks."""
from dataclasses import replace

import pygame
import pytest

from test_controls import host, key, tap
from test_dungeon_events import event_game
from scriptfall.game.commands import Attack, CastSkill, ChooseDungeonEvent, Move, MoveTo
from scriptfall.game.progression import Progression
from scriptfall.game.simulation import Simulation
from scriptfall.ui.display import DisplayTransform
from scriptfall.ui.dungeon_events import ACCEPT
from scriptfall.ui.game_screen import INFO, SIZE


def click(position):
    return pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=position)


def physical(point, window):
    fitted = DisplayTransform(SIZE, window).rect
    return (fitted.x + point[0] * fitted.width / SIZE[0],
            fitted.y + point[1] * fitted.height / SIZE[1])


def capture_panels(monkeypatch):
    from scriptfall.ui import app
    captured = {}
    for name in ('ItemPanel', 'BuildPanel', 'SettingsPanel', 'WorldInfoPanel', 'DungeonEventPanel', 'GameScreen'):
        original = getattr(app, name)
        def construct(*args, _name=name, _original=original, **kwargs):
            instance = _original(*args, **kwargs)
            captured[_name] = instance
            return instance
        monkeypatch.setattr(app, name, construct)
    return captured


def capture_commands(monkeypatch, game):
    submitted = []
    original = game.commands.submit
    def submit(command):
        submitted.append(command)
        return original(command)
    monkeypatch.setattr(game.commands, 'submit', submit)
    return submitted


@pytest.mark.parametrize('point,owner', [
    ((1048, 464), 'ItemPanel'), ((1184, 464), 'BuildPanel'),
    ((1184, 500), 'SettingsPanel'), ((1116, 538), 'WorldInfoPanel'),
])
@pytest.mark.parametrize('window', [(1280, 720), (1100, 800)])
def test_hud_management_buttons_open_exact_owner_pause_and_escape_resumes(monkeypatch, tmp_path, point, owner, window):
    from scriptfall.ui import app
    monkeypatch.setattr(app, 'game_window_size', lambda scale: window)
    panels = capture_panels(monkeypatch)
    game = Simulation(start='town')
    submitted = capture_commands(monkeypatch, game)
    observed = []
    def inspect(shell):
        observed.append({name for name, panel in panels.items() if getattr(panel, 'open', False)})
        if owner == 'BuildPanel':
            assert panels[owner].tab_index == 0
        return []
    frames = host(monkeypatch, tmp_path, game, [[], [click(physical(point, window))], inspect,
        tap(pygame.K_1) + tap(pygame.K_q), tap(pygame.K_ESCAPE), inspect])
    assert observed == [{owner}, set()]
    assert frames[0].tick == frames[1].tick == frames[2].tick == frames[3].tick
    assert frames[4].tick > frames[3].tick and frames[5].tick > frames[4].tick
    assert not any(isinstance(command, (Attack, CastSkill, Move, MoveTo)) for command in submitted)
    assert not any(event.type == 'consumable_used' for event in frames[-1].events)


@pytest.mark.parametrize('start,screen_point,world_point', [
    ('training', (145, 125), (145, 125)),
    # Town camera offsets by (4, 31) at the default starting position.
    ('town', (145, 125), (149, 156)),
])
@pytest.mark.parametrize('window', [(1280, 720), (1100, 800)])
def test_shift_ground_skill_uses_enlarged_world_origin_scale_and_camera(monkeypatch, tmp_path, start, screen_point, world_point, window):
    from scriptfall.ui import app
    monkeypatch.setattr(app, 'game_window_size', lambda scale: window)
    game = Simulation('ranger', start=start, progression=Progression(20))
    game.enemies.clear()
    assert game.snapshot().skill_slots[3] == 'rain_of_arrows'
    submitted = capture_commands(monkeypatch, game)
    # Deliberately use the specified game layout rather than calling its inverse transform.
    point = physical((16 + screen_point[0] * 2.6, 16 + screen_point[1] * 2.6), window)
    monkeypatch.setattr(pygame.mouse, 'get_pos', lambda: point)
    frames = host(monkeypatch, tmp_path, game, [[],
        [key(pygame.K_4, pygame.KMOD_SHIFT), pygame.event.Event(pygame.KEYUP, key=pygame.K_4)], []])
    casts = [command for command in submitted if isinstance(command, CastSkill)]
    assert len(casts) == 1 and casts[0].skill_id == 'rain_of_arrows'
    assert casts[0].position == pytest.approx(world_point)
    actual = [event for event in frames[-1].events if event.type == 'skill_cast']
    assert len(actual) == 1 and actual[0].data['aim'] == pytest.approx(world_point)
    assert frames[-1].player.position == frames[0].player.position


@pytest.mark.parametrize('window', [(1280, 720), (1100, 800)])
def test_sidebar_empty_regions_and_letterboxes_never_become_world_commands(monkeypatch, tmp_path, window):
    from scriptfall.ui import app
    monkeypatch.setattr(app, 'game_window_size', lambda scale: window)
    game = Simulation(start='town')
    game.tick()  # Settle the initial enemy_spotted event before read-only comparison.
    submitted = capture_commands(monkeypatch, game)
    before, rng = game.snapshot(), game.rng.getstate()
    logical = ((1000, 150), INFO.center, (970, 30), (960, 200), (100, 580), (0, 0))
    points = [physical(point, window) for point in logical]
    if window == (1100, 800):
        # The actual fitted screen leaves a black band above and below the canvas.
        points += [(550, 20), (550, 780)]
    frames = host(monkeypatch, tmp_path, game, [[click(point)] for point in points] + [[]])
    assert not submitted
    assert replace(frames[-1], tick=before.tick) == before
    assert game.rng.getstate() == rng and not game.commands.pending()


def test_information_wheel_is_read_only_and_does_not_pause_world(monkeypatch, tmp_path):
    panels = capture_panels(monkeypatch)
    game = Simulation(start='town')
    game.tick()
    submitted = capture_commands(monkeypatch, game)
    before, rng = game.snapshot(), game.rng.getstate()
    wheel = pygame.event.Event(pygame.MOUSEWHEEL, x=0, y=-1, pos=INFO.center)
    observed = []
    def inspect(shell):
        observed.append(panels['GameScreen'].scroll)
        return []
    frames = host(monkeypatch, tmp_path, game, [[], [wheel], inspect, [wheel], inspect])
    assert observed == [2, 4]
    assert all(later.tick > earlier.tick for earlier, later in zip(frames, frames[1:]))
    assert not submitted and not game.commands.pending()
    assert replace(frames[-1], tick=before.tick) == before
    assert game.rng.getstate() == rng


def test_hidden_legacy_event_accept_area_cannot_choose_until_explicit_interaction(monkeypatch, tmp_path):
    panels = capture_panels(monkeypatch)
    game, obj = event_game('blood_altar')
    submitted = capture_commands(monkeypatch, game)
    hp, initial_state = game.player.hp, obj.state
    observed = []
    # The former event overlay was at these world-local coordinates. It is not
    # drawn on the clean scene and therefore must have no invisible accept hit area.
    hidden = (16 + ACCEPT.centerx * 2.6, 16 + ACCEPT.centery * 2.6)
    def after_hidden(shell):
        assert obj.state == initial_state and game.player.hp == hp
        assert not any(isinstance(command, ChooseDungeonEvent) for command in submitted)
        assert not panels['DungeonEventPanel'].open
        return tap(pygame.K_e)
    def after_open(shell):
        observed.append(panels['DungeonEventPanel'].open)
        assert obj.state == initial_state and game.player.hp == hp
        return tap(pygame.K_1) + tap(pygame.K_q)
    frames = host(monkeypatch, tmp_path, game, [[], [click(hidden)], after_hidden,
        after_open, [], tap(pygame.K_ESCAPE), [], tap(pygame.K_e), tap(pygame.K_RETURN), []])
    assert observed == [True]
    decisions = [command for command in submitted if isinstance(command, ChooseDungeonEvent)]
    assert decisions == [ChooseDungeonEvent(obj.id, 'accept')]
    assert not any(isinstance(command, CastSkill) for command in submitted)
    assert obj.state == 'used' and game.player.hp < hp
    assert game.events.count('dungeon_event_completed') == 1
    assert all(later.tick > earlier.tick for earlier, later in zip(frames, frames[1:]))
    assert not panels['DungeonEventPanel'].open


def test_normal_host_draws_world_once_and_reuses_same_map_minimap_layer(monkeypatch, tmp_path):
    from scriptfall.ui import app, game_screen, world
    game = Simulation(start='town')
    draws, minimaps, tiles = [], [], []
    original_world, original_minimap, original_tiles = world.draw_world, world.draw_minimap, world._draw_minimap_tiles
    def draw_world(surface, state, *args, **kwargs):
        draws.append((state.tick, kwargs))
        return original_world(surface, state, *args, **kwargs)
    def draw_minimap(surface, state, scene=None, **kwargs):
        result = original_minimap(surface, state, scene, **kwargs)
        minimaps.append((state.map_view, scene.minimap_layer))
        return result
    def draw_tiles(surface, view, area, *args, **kwargs):
        tiles.append((view, area.size))
        return original_tiles(surface, view, area, *args, **kwargs)
    for module in (app, game_screen):
        monkeypatch.setattr(module, 'draw_world', draw_world)
        monkeypatch.setattr(module, 'draw_minimap', draw_minimap)
    monkeypatch.setattr(world, '_draw_minimap_tiles', draw_tiles)
    frames = host(monkeypatch, tmp_path, game, [[], [], []])
    assert len(draws) == len(minimaps) == len(frames) == 3
    assert all(options.get('overlays') is False and options.get('labels') is False for _, options in draws)
    assert all(view is minimaps[0][0] and layer is minimaps[0][1] for view, layer in minimaps)
    assert len(tiles) == 1 and tiles[0][1] == game_screen.MINIMAP.size


@pytest.mark.parametrize('region,action', [('toolbar', 'run_script'), ('toolbar', 'pause_simulation'),
                                           ('toolbar', 'template'), ('tab', 'Examples')])
def test_main_window_click_does_not_activate_detached_programming_chrome(monkeypatch, tmp_path, region, action):
    panels = capture_panels(monkeypatch)
    game = Simulation(start='town')
    observed = []
    def focus_main(shell):
        assert shell.ui.detached and shell.visible
        return [pygame.event.Event(pygame.WINDOWFOCUSGAINED, window=shell.main)]
    def main_click(shell):
        assert shell.game_focused and not shell.ui.focused
        tabs, toolbar = shell.ui.chrome_rects(shell.ui.layout_size, detached=True)
        point = (tabs if region == 'tab' else toolbar)[action].center
        return [pygame.event.Event(kind, button=1, pos=point, window=shell.main)
                for kind in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP)]
    def wheel_info(shell):
        assert shell.game_focused and not shell.ui.focused
        assert shell.ui.active_panel == 'Editor'
        assert not shell.ui.simulation_paused and not shell.ui.editor.dirty
        assert not any(message.startswith('[Script] Loaded') for message in game.logs)
        return [pygame.event.Event(pygame.MOUSEWHEEL, x=0, y=-1, pos=INFO.center, window=shell.main)]
    def inspect(shell):
        observed.append((shell.ui.focused, panels['GameScreen'].scroll, shell.ui.editor.scroll))
        return []
    host(monkeypatch, tmp_path, game, [tap(pygame.K_F4), focus_main, main_click, wheel_info, inspect])
    assert observed == [(False, 2, 0)]


def test_detached_editor_does_not_take_lower_world_target_clicks(monkeypatch, tmp_path):
    from scriptfall.game.models import Entity
    from scriptfall.game.stats import CharacterStats, Stats
    game = Simulation(start='training')
    game.enemies = [Entity(51, 'Visible target', 145, 125,
                          CharacterStats(Stats(max_health=1000, movement_speed=0, attack_power=0)))]
    submitted = capture_commands(monkeypatch, game)
    def focus_main(shell):
        assert shell.ui.detached
        return [pygame.event.Event(pygame.WINDOWFOCUSGAINED, window=shell.main)]
    def target_click(shell):
        def wrong_owner(*args, **kwargs):
            pytest.fail('Main world target click entered the detached editor')
        monkeypatch.setattr(shell.ui.editor, 'click', wrong_owner)
        point = (16 + 145 * 2.6, 16 + 125 * 2.6)
        return [pygame.event.Event(kind, button=1, pos=point, window=shell.main)
                for kind in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP)]
    host(monkeypatch, tmp_path, game, [tap(pygame.K_F4), focus_main, target_click, []])
    assert [command for command in submitted if isinstance(command, Attack)] == [Attack(51, pursue=False)]
