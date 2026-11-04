"""Further review of accepted action direction and its visible feedback."""
import pygame
import pytest

from scriptfall.game.commands import CastSkill, EquipSkill, LearnSkill
from scriptfall.game.progression import Progression
from scriptfall.game.simulation import Simulation
from scriptfall.scripting.api import PlayerAPI
from scriptfall.ui.bindings import KEYMAP
from scriptfall.ui.game_screen import GameScreen, SIZE
from scriptfall.ui.input import ManualCombat
from scriptfall.ui.presentation import Presentation
from scriptfall.ui.world_info import WorldInfoPanel
from tests.support.controls import host, key, tap


@pytest.fixture
def display(monkeypatch):
    monkeypatch.setenv('SDL_VIDEODRIVER', 'dummy')
    KEYMAP.configure()
    pygame.display.init()
    pygame.font.init()
    pygame.display.set_mode(SIZE)
    yield
    KEYMAP.configure()
    pygame.quit()


@pytest.mark.parametrize('class_id,skill_id', [('ranger', 'multishot'), ('knight', 'shield_guard')])
@pytest.mark.parametrize('direction,facing', [((1, 0), 'right'), ((-1, 0), 'left'),
                                            ((0, 1), 'down'), ((0, -1), 'up')])
@pytest.mark.parametrize('source', ['pointer', 'keyboard', 'python'])
def test_accepted_directional_action_faces_its_committed_aim(display, class_id, skill_id, direction, facing, source):
    game = Simulation(class_id)
    state = game.snapshot()
    scene = Presentation(audio=False)
    scene.update(state)
    # A cast must replace the last movement's facing, even while standing still.
    scene.actors[0].direction = 'left' if facing != 'left' else 'right'
    slot = next(skill.slot for skill in state.skills if skill.id == skill_id)
    if source == 'python':
        PlayerAPI(game.snapshot, game.commands.submit).cast(skill_id, direction=direction)
    else:
        combat = ManualCombat(facing=direction)
        point = tuple(value+delta*64 for value, delta in zip(state.player.position, direction))
        game.commands.submit(combat.skill(state, slot, pointer=point if source == 'pointer' else None))
    game.tick()
    state = game.snapshot()
    event = next(event for event in state.events if event.type == 'skill_cast')
    assert event.data['direction'] is not None and event.data['aim'] == event.data['origin']
    before = game.snapshot(), game.rng.getstate(), game.items.rng.getstate(), game.commands.pending()
    scene.update(state)
    assert scene.actors[0].direction == facing
    image = scene.actor_sprite(state.player, state)
    expected = scene.assets.animation(class_id, scene.actors[0].state, facing, state.tick-event.tick)
    assert pygame.image.tobytes(image, 'RGBA') == pygame.image.tobytes(expected, 'RGBA')
    GameScreen().draw(state, scene)
    effects, cursor = tuple(scene.effects), scene.last_id
    scene.update(state)
    assert tuple(scene.effects) == effects and scene.last_id == cursor
    assert before == (game.snapshot(), game.rng.getstate(), game.items.rng.getstate(), game.commands.pending())


def test_targeted_action_uses_target_position_when_no_direction_is_supplied(display):
    game = Simulation('ranger')
    target = game.enemies[0]
    target.x, target.y = game.player.x, game.player.y-40
    scene = Presentation(audio=False)
    scene.update(game.snapshot())
    game.commands.submit(CastSkill('basic_shot', target_id=target.id))
    game.tick()
    scene.update(game.snapshot())
    assert scene.actors[0].direction == 'up'


def test_self_centered_action_does_not_invent_a_new_facing(display):
    game = Simulation('warrior')
    scene = Presentation(audio=False)
    scene.update(game.snapshot())
    scene.actors[0].direction = 'left'
    game.commands.submit(CastSkill('whirlwind'))
    game.tick()
    scene.update(game.snapshot())
    assert game.events.count('skill_cast') == 1
    assert scene.actors[0].direction == 'left'


@pytest.mark.parametrize('direction', [(1, 0), (-1, 0), (0, 1), (0, -1)])
def test_cleave_arc_pixels_follow_the_resolved_direction(display, direction):
    game = Simulation('warrior', start='town', progression=Progression(20))
    game.commands.submit(LearnSkill('cleave'))
    game.commands.submit(EquipSkill('cleave', 0))
    game.tick()
    scene = Presentation(audio=False)
    scene.update(game.snapshot())
    game.commands.submit(CastSkill('cleave', direction=direction))
    game.tick()
    state = game.snapshot()
    scene.update(state)
    canvas = pygame.Surface((360, 210), pygame.SRCALPHA)
    scene.draw_effects(canvas, state, pygame.font.Font(None, 12))
    pixels = pygame.mask.from_surface(canvas)
    bounds = pixels.get_bounding_rects()
    assert bounds
    center = tuple(round(value-offset) for value, offset in zip(state.player.position, scene.offset))
    for rect in bounds:
        if direction[0] > 0:
            assert rect.left > center[0]
        elif direction[0] < 0:
            assert rect.right <= center[0]
        elif direction[1] > 0:
            assert rect.top > center[1]
        else:
            assert rect.bottom <= center[1]


@pytest.mark.parametrize('opening,closing', [(pygame.K_x, pygame.K_x), (pygame.K_y, pygame.K_y),
                                            (pygame.K_x, pygame.K_y), (pygame.K_y, pygame.K_x)])
def test_world_inspection_honors_both_saved_toggle_bindings(display, monkeypatch, tmp_path, opening, closing):
    game = Simulation(start='town')

    def configure(shell):
        KEYMAP.configure((('world_info', ('x', 'y')),))
        return []

    frames = host(monkeypatch, tmp_path, game, [configure, tap(opening), [], tap(closing), []])
    assert frames[1].tick == frames[2].tick
    assert 0 < frames[3].tick-frames[2].tick <= 6


@pytest.mark.parametrize('binding', [pygame.K_x, pygame.K_y])
@pytest.mark.parametrize('modifier', [pygame.KMOD_CTRL, pygame.KMOD_GUI, pygame.KMOD_ALT])
def test_system_shortcut_does_not_close_world_inspection(display, binding, modifier):
    KEYMAP.configure((('world_info', ('x', 'y')),))
    panel = WorldInfoPanel(open=True)
    panel.handle(key(binding, mod=modifier), Simulation(start='town').snapshot())
    assert panel.open
