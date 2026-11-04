"""Whole-host contracts for arrow-only controls and context boundaries."""
import math
import pygame
import pytest
from tests.support.controls import host, key, tap
from scriptfall.game.commands import Move, MoveTo
from scriptfall.game.simulation import Simulation
from scriptfall.ui.bindings import GameKeys, Keymap
from scriptfall.ui.hud import slot_status, controls


def release(value):
    return pygame.event.Event(pygame.KEYUP, key=value)


@pytest.mark.parametrize('value', [pygame.K_w, pygame.K_a, pygame.K_s, pygame.K_d])
def test_wasd_never_creates_manual_movement_intent_or_displacement(monkeypatch, tmp_path, value):
    game = Simulation(start='town')
    origin = game.player.view().position
    frames = host(monkeypatch, tmp_path, game, [[key(value)], [], [key(value)], [], [release(value)]])
    assert all(frame.player.position == origin for frame in frames)
    assert game._destination is None and game._direction == (0, 0)


def test_arrows_diagonal_opposites_partial_release_and_quick_turn():
    keys = GameKeys(Keymap())
    keys.press(key(pygame.K_UP)); keys.press(key(pygame.K_RIGHT))
    assert keys.movement() == Move(1, -1)
    keys.press(key(pygame.K_DOWN))
    assert keys.movement() == Move(1, 0)
    keys.release(release(pygame.K_UP))
    assert keys.movement() == Move(1, 1)
    keys.release(release(pygame.K_RIGHT)); keys.press(key(pygame.K_LEFT))
    assert keys.movement() == Move(-1, 1)
    game = Simulation(start='town')
    origin = game.player.view().position
    game.commands.submit(keys.movement()); game.tick()
    assert math.dist(origin, game.player.view().position) == pytest.approx(game.player.speed / 60)


@pytest.mark.parametrize('action', [pygame.K_SPACE, pygame.K_1, pygame.K_c])
def test_keyboard_combat_works_with_pointer_outside_world_and_preserves_movement(monkeypatch, tmp_path, action):
    game = Simulation('ranger')
    game.enemies[0].x, game.enemies[0].y = 90, 105
    monkeypatch.setattr(pygame.mouse, 'get_pos', lambda: (-500, -500))
    origin = game.player.view().position
    frames = host(monkeypatch, tmp_path, game, [[key(pygame.K_RIGHT), *tap(action)], [], [release(pygame.K_RIGHT)]])
    assert frames[0].player.position[0] > origin[0]
    assert any(event.type == ('evade_started' if action == pygame.K_c else 'skill_cast') for event in frames[-1].events)
    assert game._destination is None and game._target is None


def test_panel_close_cannot_resurrect_held_arrow_even_without_repeat_flag(monkeypatch, tmp_path):
    game = Simulation(start='town')
    frames = host(monkeypatch, tmp_path, game, [[key(pygame.K_UP)], tap(pygame.K_i),
        [key(pygame.K_UP)], tap(pygame.K_ESCAPE), [key(pygame.K_UP)], [],
        [release(pygame.K_UP), key(pygame.K_UP)], []])
    assert all(f.player.position == frames[0].player.position for f in frames[1:6])
    assert frames[-1].player.position[1] < frames[5].player.position[1]


def test_nonmanual_script_navigation_survives_focus_and_management(monkeypatch, tmp_path):
    game = Simulation(start='town')
    game.commands.submit(MoveTo(game.player.x+50, game.player.y))
    def lose(shell):
        return [pygame.event.Event(pygame.WINDOWFOCUSLOST, window=shell.main)]
    def regain(shell):
        return [pygame.event.Event(pygame.WINDOWFOCUSGAINED, window=shell.main)]
    frames = host(monkeypatch, tmp_path, game, [[], lose, regain, tap(pygame.K_i), [], tap(pygame.K_ESCAPE), []])
    assert frames[1].player.position[0] > frames[0].player.position[0]
    assert frames[3].tick == frames[4].tick
    assert frames[6].player.position[0] > frames[4].player.position[0]


def test_hud_four_slots_are_visible_including_empty_and_passive():
    game = Simulation(start='town')
    state = game.snapshot()
    assert len([control for control in controls(state) if control.action.startswith('skill_slot_')]) == 4
    assert slot_status(None, state).startswith('Empty')
    assert all(control.rect.width > 0 for control in controls(state))


def test_restart_key_cannot_reset_a_living_town_character(monkeypatch, tmp_path):
    game = Simulation(start='town')
    game.player.hp = game.player.max_hp / 2
    health = game.player.hp
    frames = host(monkeypatch, tmp_path, game, [tap(pygame.K_r), []])
    assert all(frame.map_kind == 'town' and frame.player.hp == health for frame in frames)
    assert frames[-1].tick > frames[0].tick
    assert game.world.run == game.world.completed_runs == 0
    assert any('town' in line.lower() for line in game.logs)


def test_programming_key_release_inside_panel_allows_next_fresh_press(monkeypatch, tmp_path):
    from scriptfall.ui import app
    calls = []
    original = app.ScriptRuntime.run
    def run(runtime):
        calls.append(True)
        return original(runtime)
    monkeypatch.setattr(app.ScriptRuntime, 'run', run)
    game = Simulation(start='town')
    host(monkeypatch, tmp_path, game, [[key(pygame.K_F5)], tap(pygame.K_i),
        [release(pygame.K_F5)], tap(pygame.K_ESCAPE), tap(pygame.K_F5)])
    assert len(calls) == 2


def test_dungeon_choice_keyboard_is_live_and_escape_only_closes_choice(monkeypatch, tmp_path):
    from tests.support.dungeon_events import event_game
    game, obj = event_game()
    hp = game.player.hp
    frames = host(monkeypatch, tmp_path, game, [tap(pygame.K_e), [], tap(pygame.K_ESCAPE), [],
        tap(pygame.K_e), [key(pygame.K_RETURN), key(pygame.K_RETURN)], [], [release(pygame.K_RETURN)]])
    assert frames[1].tick > frames[0].tick and frames[3].tick > frames[2].tick
    assert game.events.count('dungeon_event_completed') == 1
    assert game.player.hp < hp and obj.state == 'used'


def test_manual_arrows_suspend_python_callbacks_and_resume_on_release(monkeypatch, tmp_path):
    from scriptfall.ui import app
    calls = []
    monkeypatch.setattr(app.ScriptRuntime, 'update', lambda runtime, tick: calls.append(tick))
    game = Simulation(start='town')
    frames = host(monkeypatch, tmp_path, game, [[key(pygame.K_RIGHT)], [], [],
        [release(pygame.K_RIGHT)], [], []])
    assert calls and min(calls) >= frames[2].tick
    assert len(calls) < 5  # missed callbacks are never replayed on release
