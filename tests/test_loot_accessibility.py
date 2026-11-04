"""Viewport-edge loot remains reachable through real rendering and host input."""
from dataclasses import replace
from random import Random
import pygame
import pytest

from scriptfall.game.commands import DropItem, PickupItem
from scriptfall.game.items.generation import generate_item
from scriptfall.game.items.models import Rarity
from scriptfall.game.progression import Progression
from scriptfall.game.simulation import Simulation
from scriptfall.ui.game_screen import GameScreen, SIZE, SKILLS, WORLD_RECT
from scriptfall.ui.presentation import Presentation
from tests.support.controls import host, tap
from tests.support.game_screen_host import capture_panels
from tests.support.ground_loot_repair import physical
from tests.support.repair_skill_contracts import learn


@pytest.fixture(autouse=True)
def display(monkeypatch):
    monkeypatch.setenv('SDL_VIDEODRIVER', 'dummy')
    monkeypatch.setenv('SDL_AUDIODRIVER', 'dummy')
    pygame.init(); pygame.display.set_mode(SIZE)
    yield
    pygame.quit()


def dropped(count=3, position=(145, 200)):
    game = Simulation(start='training')
    game.enemies.clear()
    game.player.x, game.player.y = position
    for i in range(count):
        item = generate_item('iron_sword', Rarity.RARE, 30, Random(i))
        game.items.inventory.add(item)
        game.commands.submit(DropItem(item.id))
        game.tick()
    return game


def screen_for(game):
    state = game.snapshot()
    presentation = Presentation(audio=False)
    presentation.update(state)
    screen = GameScreen()
    screen.draw(state, presentation)
    return state, presentation, screen


@pytest.mark.parametrize('window', [(640,360), (1280,720), (1920,1080)])
@pytest.mark.parametrize('position', [(145,200), (145,10), (119,105), (120,105), (239,105), (240,105)])
def test_all_three_legally_dropped_items_have_distinct_clickable_labels(window, position):
    game = dropped(position=position)
    state, presentation, screen = screen_for(game)
    assert len(state.ground_items) == len(screen.loot.labels) == 3
    labels = screen.loot.labels
    for index, label in enumerate(labels):
        assert WORLD_RECT.contains(label.rect)
        assert not any(label.rect.colliderect(other.rect) for other in labels[index+1:])
        assert next(item for item in state.ground_items if item.id == label.item_id).name.startswith(label.text.rstrip('.'))
        click = pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=physical(label.rect.center, window))
        assert screen.handle(click, state, window, presentation, game.commands.submit)
        assert screen.loot.selected_id == label.item_id
    assert not game.commands.pending()


def test_dense_overflow_opens_first_hidden_id_and_keyboard_reaches_every_item():
    game = dropped(60)
    state, presentation, screen = screen_for(game)
    overflow = next(label for label in screen.loot.labels if label.overflow_ids)
    assert overflow.text.startswith('+') and overflow.item_id is None
    assert all(WORLD_RECT.contains(label.rect) for label in screen.loot.labels)
    screen.handle(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=overflow.rect.center),
                  state, SIZE, presentation, game.commands.submit)
    assert screen.loot.selected_id == overflow.overflow_ids[0]
    visited = set()
    for _ in range(60):
        visited.add(screen.loot.selected_id)
        assert screen.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_TAB, mod=0),
                             state, SIZE, presentation, game.commands.submit)
    assert visited == {item.id for item in state.ground_items}
    assert not game.commands.pending()


def test_selected_item_removed_filtered_or_outside_viewport_never_submits_stale_id():
    game = dropped()
    state, presentation, screen = screen_for(game)
    screen.loot.select(state.ground_items[0].id)
    hidden = replace(state.ground_items[0], position=(800,800))
    changed = replace(state, ground_items=(hidden, *state.ground_items[1:]))
    assert not screen.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN),
                             changed, SIZE, presentation, game.commands.submit)
    assert screen.loot.selected_id is None and not game.commands.pending()
    screen.loot.select(state.ground_items[1].id)
    changed = replace(state, loot_filter=replace(state.loot_filter, rare=False))
    screen.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN), changed, SIZE, presentation, game.commands.submit)
    assert screen.loot.selected_id is None and not game.commands.pending()


def test_real_host_keyboard_inspects_cycles_picks_exact_item_and_stays_live(monkeypatch, tmp_path):
    game = dropped()
    panels = capture_panels(monkeypatch)
    selected = []
    def cycle(shell):
        first = panels['GameScreen'].loot.selected_id
        assert first
        return tap(pygame.K_TAB)
    def pickup(shell):
        selected.append(panels['GameScreen'].loot.selected_id)
        return tap(pygame.K_RETURN)
    opening = [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN, mod=pygame.KMOD_SHIFT),
               pygame.event.Event(pygame.KEYUP, key=pygame.K_RETURN)]
    frames = host(monkeypatch, tmp_path, game, [[], opening, cycle, tap(pygame.K_ESCAPE),
                                              opening, cycle, pickup, []])
    assert game.items.inventory.get(selected[0])
    assert len(game.items.ground) == 2
    assert all(after.tick > before.tick for before, after in zip(frames, frames[1:]))
    assert panels['GameScreen'].loot.selected_id is None


def test_keyboard_pickup_keeps_authoritative_range_and_capacity_feedback():
    for full in (False, True):
        game = dropped()
        if full:
            for i in range(game.items.inventory.capacity):
                game.items.inventory.add(generate_item('iron_sword', Rarity.COMMON, 1, Random(100+i)))
        else:
            game.player.y -= 60
        state, presentation, screen = screen_for(game)
        screen.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN, mod=pygame.KMOD_SHIFT),
                      state, SIZE, presentation, game.commands.submit)
        identity = screen.loot.selected_id
        assert identity
        screen.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN, mod=0),
                      state, SIZE, presentation, game.commands.submit)
        assert game.commands.pending() == (PickupItem(identity),)
        game.tick(); screen.draw(game.snapshot(), presentation)
        rejected = [e for e in game.events.views() if e.type == 'pickup_rejected'][-1]
        assert rejected.target_id == identity and screen.loot.error == rejected.data['message']
        assert identity in game.items.ground


def test_hud_preparing_mark_short_reason_and_hover_keep_full_authority():
    game = Simulation('assassin', start='town', progression=Progression(8))
    learn(game, 'prepared_dart', 1, 2)
    state, presentation, screen = screen_for(game)
    skill = next(skill for skill in state.skills if skill.id == 'prepared_dart')
    assert 'Needs preparing Mark' in [line for line, bounds in screen.text_bounds if SKILLS[2].contains(bounds)]
    screen.handle(pygame.event.Event(pygame.MOUSEMOTION, pos=SKILLS[2].center), state, SIZE, presentation)
    screen.draw(state, presentation)
    visible = ' '.join(line for line, _ in screen.text_bounds)
    assert skill.preview_reason in visible
    assert 'Skills: full details' in visible
    assert not game.commands.pending()
