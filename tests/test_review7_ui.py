"""Nearby interaction chooses reachable objects without bypassing domain rules."""
from math import dist

import pygame
import pytest

from scriptfall.game.commands import EnterDungeon, Interact
from scriptfall.game.dungeon.maps import Tile, TileMap
from scriptfall.game.dungeon.world import WorldObject
from scriptfall.game.simulation import Simulation
from scriptfall.game.town import NPCS
from scriptfall.ui.bindings import KEYMAP
from scriptfall.ui.dungeon_events import DungeonEventPanel
from scriptfall.ui.input import click, interact_nearest, interaction_prompt, nearby_object


@pytest.fixture(autouse=True)
def display(monkeypatch):
    monkeypatch.setenv('SDL_VIDEODRIVER', 'dummy')
    monkeypatch.setenv('SDL_AUDIODRIVER', 'dummy')
    KEYMAP.configure()
    yield
    KEYMAP.configure()
    pygame.quit()


def interaction_pair(*, reachable_kind='chest'):
    game = Simulation(seed=123, start='town')
    game.world_actions.execute(EnterDungeon(seed=123))
    game.enemies.clear()
    game.world.objective = None
    game.world.terrain = TileMap(8, 7, 16, tuple(tuple(
        Tile.WALL if x in (0, 7) or y in (0, 6) or (x, y) == (3, 2)
        else Tile.FLOOR for x in range(8)) for y in range(7)))
    blocked = WorldObject('blocked', 'chest', 'Chest behind the corner', (2, 2), 'closed')
    reachable = WorldObject('reachable', reachable_kind, 'Reachable '+reachable_kind,
        (4, 3), 'unused' if reachable_kind == 'event' else 'locked' if reachable_kind == 'exit' else 'closed',
        'blood_altar' if reachable_kind == 'event' else '')
    game.world.objects = {blocked.id: blocked, reachable.id: reachable}
    game.world.discovered = {(x, y) for x in range(8) for y in range(7)}
    game.player.x, game.player.y = 52, 52
    game.world.changed()
    return game, blocked, reachable


def test_discovered_object_behind_corner_cannot_hide_reachable_interaction():
    game, blocked, reachable = interaction_pair()
    state = game.snapshot()
    views = {obj.id: obj for obj in state.objects}
    assert game.world.terrain.can_stand(*state.player.position, game.world.closed_doors)
    assert dist(state.player.position, views[blocked.id].position) < dist(
        state.player.position, views[reachable.id].position) < state.interaction_range
    assert not game.world.visible(state.player.position, views[blocked.id].position)
    assert game.world.visible(state.player.position, views[reachable.id].position)
    before = state, game.rng.getstate(), game.items.rng.getstate()

    assert nearby_object(state) == views[reachable.id]
    assert interaction_prompt(state) == '[E] '+reachable.name
    assert interact_nearest(state) == Interact(reachable.id)
    assert (game.snapshot(), game.rng.getstate(), game.items.rng.getstate()) == before

    game.world_actions.execute(interact_nearest(state))
    assert reachable.state == 'used' and blocked.state == 'closed'
    assert game.events.count('chest_opened') == 1


@pytest.mark.parametrize('mouse', [False, True], ids=['keyboard', 'HUD'])
def test_host_interaction_and_hud_use_the_reachable_target(monkeypatch, tmp_path, mouse):
    from scriptfall.ui.game_screen import MESSAGE
    from tests.support.controls import host, tap

    game, blocked, reachable = interaction_pair()
    if mouse:
        position = MESSAGE.center
        trigger = [pygame.event.Event(kind, button=1, pos=position)
                   for kind in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP)]
    else:
        trigger = tap(pygame.K_e)
    host(monkeypatch, tmp_path, game, [[], trigger, []])
    assert reachable.state == 'used' and blocked.state == 'closed'
    assert game.events.count('chest_opened') == 1


def test_reachable_live_event_can_open_behind_a_nearer_blocked_object():
    game, blocked, reachable = interaction_pair(reachable_kind='event')
    state = game.snapshot()
    panel = DungeonEventPanel()
    assert panel.open_nearby(state)
    assert panel.current(state).id == reachable.id
    assert panel.object_id == reachable.id
    assert not game.commands.pending() and reachable.state == 'unused'
    assert interaction_prompt(state) == '[E] '+reachable.name
    panel.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE),
                 state, game.commands.submit)
    assert not panel.open and not game.commands.pending()
    assert blocked.state == 'closed' and reachable.state == 'unused'


def test_locked_exit_remains_selected_and_explains_its_objective_requirement():
    game, _, exit = interaction_pair(reachable_kind='exit')
    state = game.snapshot()
    assert nearby_object(state).id == exit.id
    assert interaction_prompt(state) == 'Boss defeat unlocks exit'
    assert interact_nearest(state) == Interact(exit.id)
    game.world_actions.execute(interact_nearest(state))
    assert game.world.kind == 'dungeon' and exit.state == 'locked'
    assert game.logs[-1] == '[World] Interact rejected: exit locked until dungeon objective complete'


@pytest.mark.parametrize('service', tuple(NPCS))
def test_nearby_town_services_keep_their_named_target(service):
    game = Simulation(start='town')
    game.player.x, game.player.y = NPCS[service].position
    state = game.snapshot()
    assert nearby_object(state).id == service
    assert interact_nearest(state) == Interact(service)
    assert interaction_prompt(state).startswith('[E] '+NPCS[service].display_name)


def test_closed_target_door_remains_usable_but_blocks_a_farther_object():
    game = Simulation(start='town')
    game.enemies.clear()
    game.world.terrain = TileMap(8, 5, 16, tuple(tuple(
        Tile.WALL if x in (0, 7) or y in (0, 4) else Tile.DOOR if (x, y) == (3, 2)
        else Tile.FLOOR for x in range(8)) for y in range(5)))
    door = WorldObject('door', 'door', 'Closed Door', (3, 2), 'closed')
    chest = WorldObject('chest', 'chest', 'Chest beyond Door', (4, 2), 'closed')
    game.world.objects = {chest.id: chest, door.id: door}
    game.world.discovered = {(x, y) for x in range(8) for y in range(5)}
    game.player.x, game.player.y = 40, 40
    game.world.changed()
    state = game.snapshot()
    assert nearby_object(state).id == door.id
    assert interact_nearest(state) == Interact(door.id)
    game.world_actions.execute(interact_nearest(state))
    assert door.state == 'open' and chest.state == 'closed'
    assert game.events.count('door_opened') == 1


@pytest.mark.parametrize('reason', ['blocked', 'far', 'dead', 'spent'])
def test_no_usable_nearby_object_has_no_hint_or_keyboard_intent(reason):
    game, blocked, reachable = interaction_pair()
    if reason == 'blocked':
        del game.world.objects[reachable.id]
    elif reason == 'far':
        del game.world.objects[blocked.id]
        game.player.x, game.player.y = 104, 72
    elif reason == 'dead':
        game.player.hp = 0
    else:
        blocked.state = 'open'
        reachable.state = 'used'
    game.world.changed()
    state = game.snapshot()
    assert nearby_object(state) is None
    assert interaction_prompt(state) == ''
    assert interact_nearest(state) is None
    assert not game.commands.pending()


def test_explicit_pointer_target_retains_range_and_geometry_rejection():
    game, blocked, reachable = interaction_pair()
    state = game.snapshot()
    blocked_view = next(obj for obj in state.objects if obj.id == blocked.id)
    command = click(state, *blocked_view.position)
    assert command == Interact(blocked.id)
    game.world_actions.execute(command)
    assert game.logs[-1] == '[World] Interact rejected: interaction blocked by geometry'
    assert blocked.state == 'closed' and reachable.state == 'closed'
    game.player.x, game.player.y = 104, 72
    state = game.snapshot()
    target = next(obj for obj in state.objects if obj.id == reachable.id)
    command = click(state, *target.position)
    assert command == Interact(reachable.id)
    game.world_actions.execute(command)
    assert game.logs[-1] == '[World] Interact rejected: object out of interaction range'
    assert reachable.state == 'closed'
