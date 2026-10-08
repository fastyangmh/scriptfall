"""Native-size HUD text and input remain outside the enlarged pixel scene."""
from dataclasses import replace

import pygame
import pytest

from scriptfall.game.classes import CLASSES
from scriptfall.game.dungeon.objectives import ObjectiveView
from scriptfall.game.models import EntityView
from scriptfall.game.simulation import Simulation
from scriptfall.ui.display import DisplayTransform
from scriptfall.ui.game_screen import GameScreen, WorldTransform, INFO, INFO_BODY, MINIMAP, SIZE, SKILLS, WORLD_RECT
from scriptfall.ui.hud import slot_status
from scriptfall.ui.navigation import wrapped_lines
from scriptfall.ui.presentation import Presentation


@pytest.fixture
def display(monkeypatch):
    monkeypatch.setenv('SDL_VIDEODRIVER', 'dummy')
    pygame.display.init()
    pygame.font.init()
    pygame.display.set_mode(SIZE)
    yield
    pygame.quit()


class CheckedScreen(GameScreen):
    def __init__(self):
        super().__init__()
        self.text_calls = []

    def _text(self, surface, text, rect, **kwargs):
        overflow = super()._text(surface, text, rect, **kwargs)
        self.text_calls.append((str(text), pygame.Rect(rect), overflow))
        return overflow


def presentation(state):
    scene = Presentation(audio=False)
    scene.update(state)
    return scene


def physical(point, window):
    viewport = DisplayTransform(SIZE, window).rect
    return (viewport.x + point[0] * viewport.width / SIZE[0],
            viewport.y + point[1] * viewport.height / SIZE[1])


@pytest.mark.parametrize('class_id', CLASSES)
@pytest.mark.parametrize('start', ['town', 'training'])
def test_nine_class_hud_text_stays_outside_world_without_advancing_game(display, class_id, start):
    game = Simulation(class_id, start=start)
    state, rng = game.snapshot(), game.rng.getstate()
    screen = GameScreen()
    image = screen.draw(state, presentation(state))
    assert image.get_size() == SIZE
    assert screen.text_bounds
    for message, bounds in screen.text_bounds:
        assert not bounds.colliderect(WORLD_RECT), (message, bounds)
        assert image.get_rect().contains(bounds), (message, bounds)
    assert game.snapshot() == state and game.rng.getstate() == rng
    assert not game.commands.pending()


@pytest.mark.parametrize('class_id', CLASSES)
def test_all_catalog_skill_names_and_all_readiness_states_fit_their_cards(display, class_id):
    game = Simulation(class_id, start='town')
    state = game.snapshot()
    scene, screen = presentation(state), CheckedScreen()
    for offset in range(0, len(state.skill_catalog), 4):
        skills = tuple(replace(skill, slot=index) for index, skill
                       in enumerate(state.skill_catalog[offset:offset+4]))
        screen.text_calls.clear()
        screen.draw(replace(state, skills=skills), scene)
        for skill in skills:
            matches = [(bounds, overflow) for message, bounds, overflow in screen.text_calls
                       if message == skill.name]
            assert matches and all(not overflow for _, overflow in matches), skill.name
            assert all(SKILLS[skill.slot].contains(bounds) for bounds, _ in matches)

    active = next(skill for skill in state.skills if skill.category == 'active')
    passive = next(skill for skill in state.skill_catalog if skill.category == 'passive')
    expensive = replace(active.effective_definition, resource_cost=30)
    cases = (
        (None, state), (replace(passive, rank=10), state),
        (replace(active, unlocked=False), state),
        (replace(active, remaining_cooldown=5.5), state),
        (replace(active, effective_definition=None), state),
        (replace(active, effective_definition=expensive), replace(state, resource=0)),
        (replace(active, effective_definition=expensive), replace(state, resource=30)),
    )
    for skill, sample in cases:
        sample = replace(sample, skills=(replace(skill, slot=0),) if skill else ())
        expected = slot_status(sample.skills[0] if skill else None, sample)
        screen.text_calls.clear()
        screen.draw(sample, scene)
        matches = [(bounds, overflow) for message, bounds, overflow in screen.text_calls
                   if message == expected and SKILLS[0].contains(bounds)]
        assert matches and all(not overflow for _, overflow in matches), expected
        assert expected in [message for message, bounds in screen.text_bounds if SKILLS[0].contains(bounds)]


def test_long_names_objectives_and_feedback_remain_complete_and_scrollable(display):
    game = Simulation(start='training')
    base = game.snapshot()
    long_name = 'The exceptionally long named sentinel of the forgotten subterranean archive'
    long_map = 'The grand subterranean archive beneath the western fortress of forgotten names'
    requirement = 'Defeat every remaining sentinel before activating the distant return portal at the chamber entrance'
    feedback = 'The selected skill cannot reach this target because a closed stone gate blocks the line of sight'
    state = replace(base, map_name=long_map,
        enemies=(EntityView(8, long_name, (base.player.position[0]+12, base.player.position[1]), 100, 100),),
        objective=ObjectiveView('purge', 'Clear the forgotten archive', requirement, 0, 1, False, False, 'Open the gate and continue'))
    scene, screen = presentation(state), GameScreen()
    scene.target_id = 8
    scene.input_feedback = (state.tick, feedback)
    lines = screen.information(state, scene)
    assert all(message in lines for message in (long_name, long_map, requirement, feedback))
    screen.draw(state, scene)
    expected = wrapped_lines(lines, screen.small, INFO_BODY.width)
    seen = set()
    for offset in range(len(expected)):
        screen.scroll = offset
        screen.draw(state, scene)
        seen.update(message for message, bounds in screen.text_bounds if INFO_BODY.contains(bounds))
    assert all(line in seen for line in expected if line)


def test_new_domain_rejection_returns_scrolled_information_to_visible_feedback(display):
    game = Simulation(start='town')
    state = game.snapshot()
    scene, screen = presentation(state), GameScreen()
    screen.draw(state, scene)
    screen.scroll = 20
    screen.draw(state, scene)
    assert screen.scroll == 20
    game.events.emit('evade_rejected', game.ticks, message='Movement blocked or undiscovered')
    screen.draw(game.snapshot(), scene)
    assert screen.scroll == 0
    visible = ' '.join(message for message, bounds in screen.text_bounds if INFO_BODY.contains(bounds))
    assert 'Movement blocked or undiscovered' in visible
    screen.scroll = 10
    screen.draw(game.snapshot(), scene)
    assert screen.scroll == 10  # The same event cannot repeatedly steal scrolling.


@pytest.mark.parametrize('window', [(1280, 720), (640, 360), (1920, 1080), (1100, 800), (251, 137)])
def test_world_transform_matches_fit_and_separates_hud_controls_and_letterboxes(window):
    state = Simulation(start='town').snapshot()
    screen, transform = GameScreen(), WorldTransform(window)
    for local in ((0, 0), (180, 105), (359.9, 209.9)):
        point = physical((WORLD_RECT.x + local[0] * WORLD_RECT.width / 360,
                          WORLD_RECT.y + local[1] * WORLD_RECT.height / 210), window)
        assert transform.point(point) == pytest.approx(local)
        assert screen.action_at(state, point, window) is None
    for control in screen.controls(state):
        point = physical(control.rect.center, window)
        assert screen.action_at(state, point, window) == control.action
        assert transform.point(point) is None
    for point in ((WORLD_RECT.right, WORLD_RECT.top), (WORLD_RECT.left, WORLD_RECT.bottom),
                  (0, 0), (960, 200), INFO_BODY.center, MINIMAP.center):
        assert transform.point(physical(point, window)) is None
    viewport = DisplayTransform(SIZE, window).rect
    for point in ((-1, -1), (window[0], window[1]), (0, viewport.centery), (viewport.centerx, 0)):
        assert transform.point(point) is None
        assert screen.action_at(state, point, window) is None


@pytest.mark.parametrize('start', ['town', 'training'])
def test_game_controls_have_unique_nonoverlapping_world_independent_hit_areas(start):
    state = Simulation(start=start).snapshot()
    controls = GameScreen().controls(state)
    assert len({control.action for control in controls}) == len(controls)
    canvas = pygame.Rect((0, 0), SIZE)
    for index, control in enumerate(controls):
        assert canvas.contains(control.rect) and not control.rect.colliderect(WORLD_RECT)
        assert all(not control.rect.colliderect(other.rect) for other in controls[index+1:])


@pytest.mark.parametrize('window', [(1280, 720), (1100, 800), (251, 137)])
def test_wheel_only_scrolls_information_under_pointer(display, monkeypatch, window):
    screen, state = GameScreen(), Simulation(start='town').snapshot()
    def wheel(point, direction=-1, explicit=True):
        pos = physical(point, window)
        monkeypatch.setattr(pygame.mouse, 'get_pos', lambda: pos)
        attributes = {'x': 0, 'y': direction, **({'pos': pos} if explicit else {})}
        return pygame.event.Event(pygame.MOUSEWHEEL, attributes)
    assert screen.handle(wheel(INFO.center), state, window) and screen.scroll == 2
    assert screen.handle(wheel(INFO.center, explicit=False), state, window) and screen.scroll == 4
    for point in (WORLD_RECT.center, MINIMAP.center, (960, 200), (0, 0),
                  *(control.rect.center for control in screen.controls(state))):
        assert not screen.handle(wheel(point), state, window)
        assert screen.scroll == 4
    assert screen.handle(wheel(INFO.center, direction=100), state, window)
    assert screen.scroll == 0
