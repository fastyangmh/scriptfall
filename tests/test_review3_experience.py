"""Live inspection preserves native shortcuts and ordinary gameplay ownership."""
from random import Random

import pygame
import pytest

from scriptfall.game.commands import DropItem
from scriptfall.game.items.generation import generate_item
from scriptfall.game.items.models import Rarity
from scriptfall.game.simulation import Simulation
from scriptfall.ui.bindings import KEYMAP
from tests.support.controls import host, key, tap
from tests.support.game_screen_host import capture_panels


@pytest.fixture(autouse=True)
def display(monkeypatch):
    monkeypatch.setenv('SDL_VIDEODRIVER', 'dummy')
    monkeypatch.setenv('SDL_AUDIODRIVER', 'dummy')
    KEYMAP.configure()
    yield
    KEYMAP.configure()
    pygame.quit()


def shortcut(value, modifier):
    return [key(value, modifier), pygame.event.Event(pygame.KEYUP, key=value)]


@pytest.mark.parametrize('modifier', [pygame.KMOD_CTRL, pygame.KMOD_GUI, pygame.KMOD_ALT])
def test_native_shortcuts_do_not_pick_up_or_change_live_ground_inspection(monkeypatch, tmp_path, modifier):
    game = Simulation(start='town')
    for seed in (31, 32):
        item = generate_item('iron_sword', Rarity.RARE, 30, Random(seed))
        game.items.inventory.add(item)
        game.commands.submit(DropItem(item.id))
        game.tick()
    identities = set(game.items.ground)
    panels = capture_panels(monkeypatch)
    selected = []

    def remember(shell):
        loot = panels['GameScreen'].loot
        assert loot.selected_id in identities and loot.scroll == 0
        selected.append(loot.selected_id)
        return []

    def unchanged(shell):
        loot = panels['GameScreen'].loot
        assert set(game.items.ground) == identities
        assert game.snapshot().inventory == ()
        assert loot.selected_id == selected[0] and loot.scroll == 0
        return []

    def cycled(shell):
        assert panels['GameScreen'].loot.selected_id in identities - {selected[0]}
        return []

    def scrolled(shell):
        assert panels['GameScreen'].loot.selected_id == selected[0]
        assert panels['GameScreen'].loot.scroll > 0
        return []

    def closed(shell):
        assert panels['GameScreen'].loot.selected_id is None
        assert set(game.items.ground) == identities
        return []

    opening = shortcut(pygame.K_RETURN, pygame.KMOD_SHIFT)
    schedule = [[], opening, remember]
    for value in (pygame.K_RETURN, pygame.K_TAB, pygame.K_PAGEDOWN, pygame.K_PAGEUP, pygame.K_ESCAPE):
        schedule += [shortcut(value, modifier), unchanged]
    # A combined native shortcut must not use the separate Shift+Enter path.
    schedule += [shortcut(pygame.K_RETURN, modifier | pygame.KMOD_SHIFT), unchanged]
    # Ordinary inspection keeps its documented navigation, live close and pickup.
    schedule += [tap(pygame.K_TAB), cycled, shortcut(pygame.K_TAB, pygame.KMOD_SHIFT), unchanged,
                 tap(pygame.K_PAGEDOWN), scrolled, tap(pygame.K_ESCAPE), closed,
                 opening, tap(pygame.K_RETURN), []]
    frames = host(monkeypatch, tmp_path, game, schedule)
    assert game.items.inventory.get(selected[0]) is not None
    assert set(game.items.ground) == identities - {selected[0]}
    assert game.events.count('item_picked_up') == 1
    assert panels['GameScreen'].loot.selected_id is None
    assert all(after.tick > before.tick for before, after in zip(frames, frames[1:]))
