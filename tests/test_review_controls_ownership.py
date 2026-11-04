"""Regressions reproduced while reviewing the complete controls redesign."""
from random import Random

import pygame
import pytest

from scriptfall.game.commands import DropItem, EquipSkill, UnequipSkill
from scriptfall.game.events import EventView
from scriptfall.game.items.generation import generate_item
from scriptfall.game.items.models import Rarity
from scriptfall.game.simulation import Simulation
from scriptfall.ui.character_workspace import CONTENT, SIZE
from scriptfall.ui.builds import BuildPanel
from scriptfall.ui.display import DisplayTransform
from scriptfall.ui.items import ItemPanel
from scriptfall.ui.services import TownServicePanel
from tests.support.character_workspace_host import capture_workspace
from tests.support.controls import host, key, tap


def item_game():
    game = Simulation(start='town')
    item = generate_item('iron_sword', Rarity.RARE, 30, Random(7))
    game.items.inventory.add(item)
    return game, item


def click(position):
    return pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=position)


def test_search_text_owns_the_row_and_hidden_inventory_actions_are_unavailable():
    game, item = item_game()
    panel = ItemPanel(open=True, selected_id=item.id, focus='actions', action_index=7)
    panel.handle(key(pygame.K_SLASH), game.snapshot(), game.commands.submit)
    assert panel.organization.searching
    assert not any(control.action in ('drop', 'protect', 'ring_1', 'ring_2') for control in panel.controls())
    panel.handle(click((40, 263)), game.snapshot(), game.commands.submit)
    assert not game.commands.pending() and panel.organization.searching
    done = next(control for control in panel.organization.controls() if control.action == 'search')
    assert 'done' in done.label
    panel.handle(click(done.rect.center), game.snapshot(), game.commands.submit)
    assert not panel.organization.searching
    assert any(control.action == 'drop' for control in panel.controls())


@pytest.mark.parametrize('window', [(1280, 720), (1100, 800)])
def test_host_search_field_does_not_drop_items_and_mouse_done_releases_workspace(monkeypatch, tmp_path, window):
    from scriptfall.ui import app
    monkeypatch.setattr(app, 'game_window_size', lambda scale: window)
    captured = capture_workspace(monkeypatch)
    game, item = item_game()
    submitted = []
    original = game.commands.submit
    def submit(command):
        submitted.append(command)
        return original(command)
    monkeypatch.setattr(game.commands, 'submit', submit)
    def events(point, *, content=True):
        if content:
            point = (CONTENT.x + point[0]*2, CONTENT.y + point[1]*2)
        rect = DisplayTransform(SIZE, window).rect
        position = (rect.x + point[0]*rect.width/SIZE[0], rect.y + point[1]*rect.height/SIZE[1])
        return [pygame.event.Event(kind, button=1, pos=position)
                for kind in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP)]
    def search(shell):
        panel = captured['ItemPanel']
        panel.selected_id = item.id
        control = next(control for control in panel.organization.controls() if control.action == 'search')
        return events(control.rect.center)
    def done(shell):
        panel = captured['ItemPanel']
        assert panel.organization.searching
        assert item.id in {entry.id for entry in game.snapshot().inventory}
        return events(next(control for control in panel.organization.controls() if control.action == 'search').rect.center)
    def change_page(shell):
        panel = captured['ItemPanel']
        assert not panel.organization.searching
        workspace, builds = captured['CharacterWorkspace'], captured['BuildPanel']
        return events(workspace.controls(panel, builds)[2].rect.center, content=False)
    host(monkeypatch, tmp_path, game, [tap(pygame.K_i), search, events((40, 263)), done, change_page, []])
    assert captured['BuildPanel'].open and not captured['ItemPanel'].open
    assert not any(isinstance(command, DropItem) for command in submitted)
    assert item.id in {entry.id for entry in game.snapshot().inventory}


@pytest.mark.parametrize('service,page', [('merchant', 0), ('merchant', 1), ('merchant', 2),
                                          ('forge', 0), ('forge', 1), ('forge', 3)])
def test_pending_service_quote_cannot_be_discarded_by_section_navigation(service, page):
    game, item = item_game()
    panel = TownServicePanel(service=service)
    panel.select_tab(page)
    current = panel.current_panel()
    state = game.snapshot()
    if hasattr(current, 'selected_ids'):
        current.rows(state)
        current.selected_ids.add(item.id)
    panel.handle(key(pygame.K_RETURN), state, game.commands.submit)
    quote = current.confirmation
    assert quote is not None
    keys = [pygame.K_LEFTBRACKET, pygame.K_RIGHTBRACKET]
    keys += ([pygame.K_e, pygame.K_c, pygame.K_LEFT, pygame.K_RIGHT] if service == 'merchant' else
             [pygame.K_v, pygame.K_h, pygame.K_s, pygame.K_r, pygame.K_p])
    for event in [*(key(code) for code in keys), *(click(control.rect.center) for control in panel.tabs())]:
        panel.handle(event, state, game.commands.submit)
        assert panel.current_panel() is current and current.confirmation is quote
        assert not game.commands.pending()
    panel.handle(key(pygame.K_ESCAPE), state, game.commands.submit)
    assert panel.open and current.confirmation is None
    panel.handle(key(pygame.K_RIGHTBRACKET), state, game.commands.submit)
    assert panel.current_panel() is not current or (panel.category == 'consumables' if service == 'merchant' else panel.forge.tab == 2)


@pytest.mark.parametrize('code,command', [(pygame.K_e, EquipSkill), (pygame.K_u, UnequipSkill)])
def test_skill_reset_confirmation_blocks_hidden_equipment_shortcuts(code, command):
    game = Simulation(start='town')
    panel = BuildPanel(open=True)
    state = game.snapshot()
    panel.handle(key(pygame.K_r), state, game.commands.submit)
    assert panel.pending_skill == 'respec'
    panel.handle(key(code), state, game.commands.submit)
    assert panel.pending_skill == 'respec' and not game.commands.pending()
    panel.handle(key(pygame.K_ESCAPE), state, game.commands.submit)
    panel.handle(key(code), state, game.commands.submit)
    assert len(commands := game.commands.drain()) == 1 and isinstance(commands[0], command)


def test_reopening_merchant_returns_to_offers_instead_of_hidden_close_focus():
    game = Simulation(start='town')
    state = game.snapshot()
    panel = TownServicePanel(service='merchant')
    for code in (pygame.K_TAB, pygame.K_TAB, pygame.K_RIGHT, pygame.K_RETURN):
        panel.handle(key(code), state, game.commands.submit)
    assert not panel.open
    panel.sync_events('town', (EventView(1, 'service_opened', 0, 0, None, {'service': 'merchant'}),))
    assert panel.focus == 'offers' and panel.action_index == 0
    panel.handle(key(pygame.K_RETURN), state, game.commands.submit)
    assert panel.open and panel.confirmation is not None and not game.commands.pending()


@pytest.mark.parametrize('service', ['forge', 'stash'])
def test_reopened_services_restore_their_initial_keyboard_region(service):
    game = Simulation(start='town')
    panel = TownServicePanel(service=service)
    panel.forge.focus = panel.forge.bulk.focus = panel.stash.focus = 'actions'
    panel.forge.action_index = panel.forge.bulk.action_index = panel.stash.action_index = 1
    panel.stash.storing = False
    panel.close()
    panel.sync_events('town', (EventView(1, 'service_opened', 0, 0, None, {'service': service}),))
    current = panel.current_panel()
    assert current.focus == ('list' if service == 'forge' else 'inventory')
    assert current.action_index == 0 and panel.stash.storing
    panel.handle(key(pygame.K_RETURN), game.snapshot(), game.commands.submit)
    assert panel.open and not game.commands.pending()
