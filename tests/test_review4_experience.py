"""Mouse-bound gameplay respects the visible world and physical input edges."""
from dataclasses import replace
from random import Random

import pygame
import pytest

from scriptfall.game.commands import DropItem, Interact, PickupItem, UseConsumable
from scriptfall.game.items.generation import generate_item
from scriptfall.game.items.models import Rarity
from scriptfall.game.simulation import Simulation
from scriptfall.game.town import NPCS
from scriptfall.ui.bindings import KEYMAP
from scriptfall.ui.display import DisplayTransform
from scriptfall.persistence.mappers import Preferences
from scriptfall.ui.settings import SettingsPanel, SETTINGS_ROWS
from tests.support.controls import host, key, tap
from tests.support.game_screen_host import capture_commands, capture_panels


@pytest.fixture(autouse=True)
def display(monkeypatch):
    monkeypatch.setenv('SDL_VIDEODRIVER', 'dummy')
    monkeypatch.setenv('SDL_AUDIODRIVER', 'dummy')
    KEYMAP.configure()
    yield
    KEYMAP.configure()
    pygame.quit()


@pytest.mark.parametrize('action,command_type,outcome', [
    ('interact', Interact, 'service_opened'),
    ('pickup', PickupItem, 'item_picked_up'),
    ('use_health_potion', UseConsumable, 'consumable_used'),
])
@pytest.mark.parametrize('button', [2, 3])
@pytest.mark.parametrize('embedded', [False, True], ids=['game_screen', 'embedded'])
def test_mouse_world_actions_ignore_other_regions_and_require_a_fresh_world_press(
        monkeypatch, tmp_path, action, command_type, outcome, button, embedded):
    from scriptfall.ui import app

    window = (1100, 800)
    monkeypatch.setattr(app, 'game_window_size', lambda scale: window)
    game = Simulation(start='town')
    game.player.x, game.player.y = NPCS['town:merchant'].position
    item = generate_item('iron_sword', Rarity.RARE, 30, Random(7))
    game.items.inventory.add(item)
    game.commands.submit(DropItem(item.id))
    game.tick()
    game.player.hp = 1
    game.consumables.quantities['health_potion'] = 2
    commands = capture_commands(monkeypatch, game)
    panels = capture_panels(monkeypatch)
    logical = (640, 520) if embedded else (1280, 720)
    fitted = DisplayTransform(logical, window).rect

    def physical(point):
        return (fitted.x + point[0] * fitted.width / logical[0],
                fitted.y + point[1] * fitted.height / logical[1])

    # Sidebar, lower HUD and editor/chrome are distinct from the scene. Include
    # a physical letterbox coordinate that has no logical point in this layout.
    outside = ([physical(point) for point in ((390, 50), (100, 240), (100, 400))]
               + [(10, 400)] if embedded else
               [physical(point) for point in ((1000, 150), (100, 580), (1048, 464))]
               + [(550, 10)])
    inside = physical((100, 100))

    def mouse(kind, position, **extra):
        return pygame.event.Event(kind, button=button, pos=position, **extra)

    def configure(shell):
        KEYMAP.configure({action: (f'mouse {button}',)})
        if embedded:
            shell.fallback = True
            shell.ui.detached = False
            shell.ui.editor_visible = True
            shell.ui.focused = False
        return []

    def untouched(shell):
        assert not commands
        assert item.id in game.items.ground
        assert game.snapshot().inventory == ()
        assert game.consumables.quantities['health_potion'] == 2
        assert not any(getattr(panel, 'open', False) for panel in panels.values())
        assert game.events.count(outcome) == 0
        return []

    schedule = [configure]
    for point in outside:
        schedule += [[mouse(pygame.MOUSEBUTTONDOWN, point),
                      mouse(pygame.MOUSEBUTTONUP, point)], untouched]
    # Moving an already-held button from HUD to the scene is still the same
    # physical press. It must be released before another world action is legal.
    schedule += [[mouse(pygame.MOUSEBUTTONDOWN, outside[0]),
                  mouse(pygame.MOUSEBUTTONDOWN, inside),
                  mouse(pygame.MOUSEBUTTONUP, inside)], untouched]
    schedule += [[mouse(pygame.MOUSEBUTTONDOWN, inside),
                  mouse(pygame.MOUSEBUTTONDOWN, inside),
                  mouse(pygame.MOUSEBUTTONUP, inside)], []]
    frames = host(monkeypatch, tmp_path, game, schedule)
    assert len(commands) == 1 and isinstance(commands[0], command_type)
    assert game.events.count(outcome) == 1
    assert all(after.tick > before.tick for before, after in zip(frames[:-2], frames[1:-2]))
    if action == 'pickup':
        assert game.items.inventory.get(item.id) is not None
    elif action == 'use_health_potion':
        assert game.consumables.quantities['health_potion'] == 1


@pytest.mark.parametrize('name,value,adjustment', [
    ('screen_shake', True, pygame.K_RIGHT),
    ('damage_numbers', False, pygame.K_LEFT),
    ('master_volume', 1, pygame.K_RIGHT),
    ('effects_volume', 0, pygame.K_LEFT),
    ('ui_scale', 3, pygame.K_RIGHT),
    ('ui_scale', 1, pygame.K_LEFT),
])
def test_explicit_same_value_setting_retains_its_field_intent(name, value, adjustment):
    panel = SettingsPanel()
    panel.open = True
    panel.selected = next(i for i, (field, _) in enumerate(SETTINGS_ROWS) if field == name)
    preferences = replace(Preferences(), **{name: value})
    _, updated = panel.handle(key(adjustment), preferences)
    assert updated == preferences
    assert panel.preference_fields == (name,)
    # A release, selection or closing event cannot repeat that old edit.
    for event in (pygame.event.Event(pygame.KEYUP, key=adjustment),
                  key(pygame.K_DOWN), key(pygame.K_ESCAPE)):
        _, unchanged = panel.handle(event, updated)
        assert unchanged == updated and panel.preference_fields == ()


@pytest.mark.parametrize('operation', ['same_binding', 'reset_one', 'reset_all'])
def test_confirmed_same_value_controls_are_an_edit_but_capture_and_cancel_are_not(operation):
    panel = SettingsPanel()
    preferences = Preferences()
    panel.show_controls(preferences)
    panel.controls.selected = panel.controls.actions.index('evade')
    starting_key = (pygame.K_RETURN if operation == 'same_binding' else
                    pygame.K_DELETE if operation == 'reset_one' else pygame.K_r)
    _, updated = panel.handle(key(starting_key), preferences)
    assert updated == preferences and panel.preference_fields == ()
    if operation == 'same_binding':
        _, updated = panel.handle(key(pygame.K_q), preferences)  # Reserved by Potion.
        assert updated == preferences and panel.preference_fields == ()
        assert panel.controls.mode == 'capture'
        _, updated = panel.handle(key(pygame.K_c), preferences)
        assert updated == preferences and panel.preference_fields == ()
    _, updated = panel.handle(key(pygame.K_RETURN), preferences)
    assert updated == preferences and panel.preference_fields == ('control_bindings',)
    panel.handle(key(pygame.K_DELETE), preferences)
    _, updated = panel.handle(key(pygame.K_ESCAPE), preferences)
    assert updated == preferences and panel.preference_fields == ()


@pytest.mark.parametrize('surface', ['title', 'game'])
@pytest.mark.parametrize('operation', ['same_on', 'changed_off', 'reset_controls'])
def test_settings_hosts_save_only_current_intent_across_an_external_preference_change(
        monkeypatch, tmp_path, surface, operation):
    import sys
    from scriptfall.application import Application
    from scriptfall.diagnostics import configure_logging
    from scriptfall.paths import UserPaths
    from scriptfall.persistence.database import Database
    from scriptfall.persistence.repositories import SaveRepository
    from scriptfall.ui import app, release

    paths = UserPaths(tmp_path)
    if surface == 'game':
        created = Application.open(paths.database, new=True, log=lambda _: None)
        created.close()
    panels = []
    real_panel = SettingsPanel

    def settings():
        panel = real_panel()
        panels.append(panel)
        return panel

    def external_change():
        database = Database(paths.database)
        try:
            repository = SaveRepository(database)
            repository.save_preferences(replace(repository.preferences(),
                screen_shake=False, music_volume=.2,
                control_bindings=(('evade', ('x',)),)))
        finally:
            database.close()
        return []

    def perform_edit():
        panel = panels[0]
        if operation == 'reset_controls':
            # Resetting the locally default map is deliberate even when this
            # window has not seen another session's custom binding yet.
            panel.selected = len(SETTINGS_ROWS)-1
            return tap(pygame.K_RETURN) + tap(pygame.K_r) + tap(pygame.K_RETURN)
        name = 'screen_shake' if operation == 'same_on' else 'damage_numbers'
        panel.selected = next(i for i, (field, _) in enumerate(SETTINGS_ROWS) if field == name)
        return tap(pygame.K_RIGHT if operation == 'same_on' else pygame.K_LEFT)

    opening = (tap(pygame.K_DOWN)*3 + tap(pygame.K_RETURN) if surface == 'title'
               else tap(pygame.K_F3))
    schedule = [opening, external_change, perform_edit, []]
    batch = iter(schedule)

    def events():
        item = next(batch, [])
        return item() if callable(item) else item

    class Clock:
        def tick(self, fps):
            return 100

    monkeypatch.setattr(pygame.time, 'Clock', Clock)
    monkeypatch.setattr(pygame.event, 'get', events)
    monkeypatch.setattr(release if surface == 'title' else app, 'SettingsPanel', settings)
    if surface == 'title':
        assert release.title(paths, paths.database, configure_logging(paths), frames=len(schedule)) is None
    else:
        original_window = app.ProgrammingWindow

        def window(*args, **kwargs):
            shell = original_window(*args, **kwargs)
            shell.focused_id = shell.main.id
            return shell

        monkeypatch.setattr(app, 'ProgrammingWindow', window)
        monkeypatch.setattr(sys, 'argv', ['scriptfall', '--play', '--no-audio',
            '--user-data', str(paths.root), '--frames', str(len(schedule))])
        assert not app._launch(paths, configure_logging(paths))

    database = Database(paths.database)
    try:
        saved = SaveRepository(database).preferences()
    finally:
        database.close()
    assert saved.music_volume == .2
    assert saved.screen_shake is (operation == 'same_on')
    assert saved.damage_numbers is (operation != 'changed_off')
    assert saved.control_bindings == (() if operation == 'reset_controls' else (('evade', ('x',)),))
