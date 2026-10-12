"""Observed retreat feedback and combat readability regressions from the audit."""
from dataclasses import replace
from random import Random

import pygame
import pytest

from scriptfall.game.commands import CastSkill, EnterDungeon, ExitDungeon, ReturnToTown
from scriptfall.game.combat.damage import DamageEvent
from scriptfall.game.combat.effects import StatusView
from scriptfall.game.items.generation import generate_item
from scriptfall.game.items.models import GroundItem, Rarity
from scriptfall.game.models import EntityView, HazardView
from scriptfall.game.progression import Progression
from scriptfall.game.simulation import Simulation
from scriptfall.game.skills import DamageType
from scriptfall.ui.display import DisplayTransform
from scriptfall.ui.game_info import feedback_lines
from scriptfall.ui.game_screen import GameScreen, SIZE, WORLD_RECT
from scriptfall.ui.presentation import Presentation
from scriptfall.ui.world import world_label_layout


@pytest.fixture
def display(monkeypatch):
    monkeypatch.setenv('SDL_VIDEODRIVER', 'dummy')
    pygame.display.init()
    pygame.font.init()
    pygame.display.set_mode(SIZE)
    yield
    pygame.quit()


def test_live_return_feedback_describes_abandonment_without_inventing_death(display):
    game = Simulation(start='town')
    scene = Presentation(audio=False)
    game.commands.submit(EnterDungeon(seed=7))
    game.tick()
    scene.update(game.snapshot())
    game.commands.submit(ReturnToTown())
    game.tick()
    state = game.snapshot()
    scene.update(state)
    assert state.map_kind == 'town' and state.player.alive
    assert game.events.count('run_failed') == 1 and game.events.count('player_died') == 0
    messages = feedback_lines(state, scene)
    assert 'RETURNED TO TOWN / Run 1 abandoned' in messages
    assert any('no completion rewards' in message for message in messages)
    assert any('ground loot lost' in message for message in messages)
    assert not any('DIED' in message or 'damage:' in message for message in messages)
    screen = GameScreen()
    screen.draw(state, scene)
    assert any('RETURNED TO TOWN' in text for text, _ in screen.text_bounds)
    before = scene.failure
    scene.update(state)
    assert scene.failure is before
    scene.update(replace(state, tick=state.tick+600))
    assert scene.failure is None


@pytest.mark.parametrize('departure', ['retreat', 'complete', 'death'])
def test_same_tick_departure_discards_outgoing_combat_and_keeps_town_healing(display, monkeypatch, departure):
    game = Simulation(start='town')
    game.commands.submit(EnterDungeon(seed=123))
    game.tick()
    scene = Presentation(audio=False)
    scene.update(game.snapshot())
    if departure == 'complete':
        portal = next(obj for obj in game.world.objects.values() if obj.kind == 'exit')
        portal.state = 'active'
        game.player.x, game.player.y = game.world.terrain.center(portal.cell)
    game.player.hp = 50
    game._command(CastSkill('whirlwind'))
    assert game.events.count('skill_cast') == 1
    if departure == 'death':
        game.player.hp = 0
        game._record_damage(DamageEvent(game.enemies[0].id, 0, DamageType.FIRE, 10000, False))
        game.recover_from_death()
    else:
        game._command(ReturnToTown() if departure == 'retreat' else ExitDungeon())
    played = []
    monkeypatch.setattr(scene.audio, 'play', lambda name, category='effects': played.append(name) or True)
    state = game.snapshot()
    scene.update(state)
    assert state.map_kind == 'town' and state.player.alive
    assert scene.actors[0].state == 'idle' and not scene.corpses
    assert all(effect.kind == 'number' and effect.label.startswith('+')
               and effect.origin == state.player.position for effect in scene.effects)
    if departure != 'death':
        assert any(effect.label == '+50' for effect in scene.effects)
    assert played == (['death'] if departure == 'death' else [])
    scene.update(state)
    assert played == (['death'] if departure == 'death' else [])


def test_scene_entry_keeps_new_cast_but_does_not_replay_town_cast(display, monkeypatch):
    game = Simulation(start='town', progression=Progression(20))
    scene = Presentation(audio=False)
    scene.update(game.snapshot())
    played = []
    monkeypatch.setattr(scene.audio, 'play', lambda name, category='effects': played.append(name) or True)
    game.commands.submit(CastSkill('whirlwind'))
    game.commands.submit(EnterDungeon(seed=123))
    game.commands.submit(CastSkill('war_cry'))
    game.tick()
    state = game.snapshot()
    assert game.events.count('skill_cast') == 2
    scene.update(state)
    assert state.map_kind == 'dungeon' and scene.actors[0].state == 'cast'
    assert not any(effect.kind == 'whirlwind' for effect in scene.effects)
    assert any(effect.kind == 'pulse' and effect.origin == state.player.position for effect in scene.effects)
    assert played == ['cast']


def test_unrendered_retreat_cannot_reappear_as_feedback_inside_next_run(display, monkeypatch):
    game = Simulation(start='town')
    game.commands.submit(EnterDungeon(seed=123))
    game.tick()
    scene = Presentation(audio=False)
    scene.update(game.snapshot())
    game._command(ReturnToTown())
    game._command(EnterDungeon(seed=124))
    played = []
    monkeypatch.setattr(scene.audio, 'play', lambda name, category='effects': played.append(name) or True)
    state = game.snapshot()
    scene.update(state)
    assert state.map_kind == 'dungeon' and scene.failure is None
    assert not scene.effects and not played
    assert scene.last_id == state.events[-1].id


def test_departure_keeps_earned_level_notice_without_old_scene_pulse(display, monkeypatch):
    game = Simulation(start='town')
    game.commands.submit(EnterDungeon(seed=123))
    game.tick()
    scene = Presentation(audio=False)
    scene.update(game.snapshot())
    game.grant_xp(game.snapshot().progression.xp_required, 'Dungeon reward')
    game._command(ReturnToTown())
    played = []
    monkeypatch.setattr(scene.audio, 'play', lambda name, category='effects': played.append(name) or True)
    state = game.snapshot()
    scene.update(state)
    assert (state.tick, 'LEVEL 2') in scene.notices
    assert not any(effect.kind == 'pulse' for effect in scene.effects)
    assert played == ['pickup']


@pytest.mark.parametrize('departure', ['retreat', 'complete'])
def test_new_town_cast_survives_a_departure_between_rendered_frames(display, monkeypatch, departure):
    game = Simulation(start='town', progression=Progression(20))
    game.commands.submit(EnterDungeon(seed=123))
    game.tick()
    scene = Presentation(audio=False)
    scene.update(game.snapshot())
    if departure == 'complete':
        portal = next(obj for obj in game.world.objects.values() if obj.kind == 'exit')
        portal.state = 'active'
        game.player.x, game.player.y = game.world.terrain.center(portal.cell)
    game.commands.submit(CastSkill('whirlwind'))
    game.commands.submit(ReturnToTown() if departure == 'retreat' else ExitDungeon())
    game.tick()
    game.commands.submit(CastSkill('war_cry'))
    game.tick()
    played = []
    monkeypatch.setattr(scene.audio, 'play', lambda name, category='effects': played.append(name) or True)
    state = game.snapshot()
    scene.update(state)
    assert state.map_kind == 'town' and scene.actors[0].state == 'cast'
    assert any(effect.kind == 'pulse' and effect.origin == state.player.position for effect in scene.effects)
    assert not any(effect.kind == 'whirlwind' for effect in scene.effects)
    assert played == ['cast']


def warning_loot_game(kind='blast', count=1):
    game = Simulation()
    game.enemies.clear()
    for index in range(count):
        item = generate_item('iron_sword', Rarity.RARE, 30, Random(index+7))
        game.items.ground[item.id] = GroundItem(index+1, item, (140, 75))
    state = replace(game.snapshot(), objects=())
    if kind == 'warden':
        state = replace(state, enemies=(EntityView(8, 'Warden', (165, 117), 100, 100,
            (StatusView('warden_warning', 2, 8, 2, 1),), 'skeleton'),))
    else:
        state = replace(state, hazards=(HazardView((165, 119), 30, .5,
            DamageType.FIRE, label='BLAST'),))
    scene = Presentation(audio=False)
    scene.update(state)
    return game, state, scene


@pytest.mark.parametrize('kind', ['blast', 'warden'])
@pytest.mark.parametrize('count', [1, 40])
def test_loot_names_and_connectors_cannot_overpaint_combat_warnings(display, kind, count):
    game, state, scene = warning_loot_game(kind, count)
    screen = GameScreen()
    before = game.snapshot(), game.rng.getstate(), game.items.rng.getstate()
    canvas = screen.draw(state, scene)
    warnings = world_label_layout(state, screen.small, scene, WORLD_RECT)
    assert warnings and screen.loot.labels
    assert all(not label.rect.colliderect(warning.rect)
               for label in screen.loot.labels for warning in warnings)
    assert all(WORLD_RECT.contains(label.rect) for label in screen.loot.labels)
    for warning in warnings:
        expected = pygame.Surface(warning.rect.size)
        expected.fill((18, 21, 29))
        expected.blit(warning.image, (4, 2))
        assert pygame.image.tobytes(canvas.subsurface(warning.rect), 'RGB') == pygame.image.tobytes(expected, 'RGB')
    represented = {item_id for label in screen.loot.labels
                   for item_id in (label.overflow_ids or (label.item_id,))}
    assert represented == {item.id for item in state.ground_items}
    assert before == (game.snapshot(), game.rng.getstate(), game.items.rng.getstate())


@pytest.mark.parametrize('window', [(640, 360), (1280, 720), (1920, 1080), (1100, 800)])
def test_repositioned_loot_hit_testing_matches_visible_rectangles(display, window):
    game, state, scene = warning_loot_game()
    screen = GameScreen()
    screen.draw(state, scene)
    label = screen.loot.labels[0]
    warning = world_label_layout(state, screen.small, scene, WORLD_RECT)[0]
    fit = DisplayTransform(SIZE, window).rect

    def click(point):
        return pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1,
            pos=(fit.x+point[0]*fit.width/SIZE[0], fit.y+point[1]*fit.height/SIZE[1]))

    assert not screen.handle(click(warning.rect.center), state, window, scene, game.commands.submit)
    assert screen.loot.selected_id is None
    assert screen.handle(click(label.rect.center), state, window, scene, game.commands.submit)
    assert screen.loot.selected_id == label.item_id and not game.commands.pending()


def test_dense_loot_overflow_remains_inspectable_after_reserving_warning_space(display):
    game, state, scene = warning_loot_game(count=40)
    screen = GameScreen()
    screen.draw(state, scene)
    label = next(label for label in screen.loot.labels if label.overflow_ids)
    event = pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=label.rect.center)
    assert screen.handle(event, state, SIZE, scene, game.commands.submit)
    visited = set()
    for _ in state.ground_items:
        visited.add(screen.loot.selected_id)
        screen.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_TAB), state, SIZE, scene)
    assert visited == {item.id for item in state.ground_items}
    assert not game.commands.pending()


def test_elite_gallery_paints_every_current_modifier_inside_its_own_card(display, monkeypatch):
    from tools import elite_gallery
    from scriptfall.ui.presentation import ELITE_COLORS
    messages = []
    original = elite_gallery.ui_font

    class Font:
        def __init__(self, size):
            self.font = original(size)

        def render(self, text, *args, **kwargs):
            messages.append(text)
            return self.font.render(text, *args, **kwargs)

        def __getattr__(self, name):
            return getattr(self.font, name)

    monkeypatch.setattr(elite_gallery, 'ui_font', Font)
    canvas, cards = elite_gallery.render_gallery()
    assert {name for name, _ in cards} == set(ELITE_COLORS)
    assert any(message.startswith(f'{len(ELITE_COLORS)} modifiers /') for message in messages)
    for name, rect in cards:
        assert canvas.get_rect().contains(rect)
        assert name.replace('_', ' ').title() in messages
        # This would catch the former offscreen actor rows even if every name
        # was listed elsewhere: the cue's pixels must exist inside its own card.
        assert pygame.mask.from_threshold(canvas.subsurface(rect), ELITE_COLORS[name], (1, 1, 1, 255)).count() > 0
    assert all(not left.colliderect(right)
               for index, (_, left) in enumerate(cards) for _, right in cards[index+1:])
