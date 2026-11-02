"""Enlarged pixel scenes keep spatial feedback while native text stays legible."""
from dataclasses import replace

import pygame
import pytest

from scriptfall.game.classes import CLASSES
from scriptfall.game.combat.assassin import MarkView
from scriptfall.game.combat.effects import StatusView
from scriptfall.game.dungeon.objectives import ObjectiveView
from scriptfall.game.events import EventView
from scriptfall.game.models import EntityView, HazardView
from scriptfall.game.simulation import Simulation
from scriptfall.game.skills import DamageType
from scriptfall.game.town import NPCS
from scriptfall.ui.presentation import Effect, Presentation
from scriptfall.ui.world import draw_world, draw_world_labels


@pytest.fixture
def display(monkeypatch):
    monkeypatch.setenv('SDL_VIDEODRIVER', 'dummy')
    pygame.display.init()
    pygame.font.init()
    pygame.display.set_mode((1280, 720))
    yield
    pygame.quit()


class RecordingFont:
    def __init__(self, size=18):
        self.font = pygame.font.Font(None, size)
        self.messages = []

    def render(self, message, *args, **kwargs):
        self.messages.append(message)
        return self.font.render(message, *args, **kwargs)

    def __getattr__(self, name):
        return getattr(self.font, name)


def test_unattributed_ground_hazard_does_not_claim_boss_is_casting(display):
    state = Simulation(start='town').snapshot()
    state = replace(state, enemies=(EntityView(99, 'Boss sentinel', (190, 120), 100, 100, is_boss=True),),
        hazards=(HazardView((200, 140), 15, .5, DamageType.FIRE, label='BLAST'),))
    font = RecordingFont(12)
    draw_world(pygame.Surface((360, 210)), state, font, Presentation(audio=False))
    assert 'Boss sentinel / ENGAGED' in font.messages
    assert 'Boss sentinel / BLAST' not in font.messages
    assert 'BLAST' in font.messages


@pytest.mark.parametrize('class_id', CLASSES)
def test_clean_scene_suppresses_fixed_hud_and_low_resolution_labels(display, class_id):
    game = Simulation(class_id, start='town')
    base = game.snapshot()
    state = replace(base,
        enemies=(EntityView(8, 'Named elite boss', (190, 120), 100, 100,
            (StatusView('boss_phase_2', 2, 8, 2, 1),), 'crypt_keeper', 'armored', True),),
        hazards=(HazardView((200, 140), 15, .5, DamageType.FIRE, label='BLAST'),),
        events=(EventView(1, 'skill_rejected', 0, 0, None, {'message': 'Insufficient resource'}),),
        auto_loot_enabled=True, auto_loot_status='Auto-Loot enabled',
        objective=ObjectiveView('boss_hunt', 'Boss Hunt', 'Defeat the boss', 0, 1, False, False, 'Explore'))
    scene = Presentation(audio=False)
    scene.update(state)
    scene.target_id = 8
    scene.notices.append((state.tick, 'A fixed notice'))
    surface, font = pygame.Surface((360, 210)), RecordingFont(12)
    before, rng = game.snapshot(), game.rng.getstate()
    draw_world(surface, state, font, scene, overlays=False, labels=False)
    assert font.messages == []
    assert game.snapshot() == before and game.rng.getstate() == rng
    draw_world(surface, state, font, scene)
    assert any(message.startswith('Evade [') for message in font.messages)
    assert 'BLAST' in font.messages and 'TARGET' in font.messages
    assert 'Auto-Loot enabled' in font.messages
    assert 'A fixed notice' in font.messages
    assert any(message.startswith('Boss Hunt') for message in font.messages)


@pytest.mark.parametrize('class_id', ['knight', 'assassin'])
def test_clean_scene_retains_guard_zone_evade_mark_and_selected_target_geometry(display, monkeypatch, class_id):
    game = Simulation(class_id, start='town')
    state = game.snapshot()
    effects = (StatusView('shield_guard', 2, 0, 2, 1, direction=(1, 0)),
               StatusView('sanctuary', 2, 0, 2, 1, position=(110, 120), radius=40))
    state = replace(state, player=replace(state.player, position=(100, 100), effects=effects),
                    enemies=(EntityView(8, 'Target', (140, 100), 100, 100),),
                    evade=replace(state.evade, active=True), mark=MarkView(8, .5, 0, .75))
    scene = Presentation(audio=False)
    scene.update(state)
    scene.offset, scene.target_id = (50, 20), 8
    circles, cones = [], []
    circle, lines = pygame.draw.circle, pygame.draw.lines
    def record_circle(surface, color, center, radius, *args, **kwargs):
        circles.append((color, center, radius))
        return circle(surface, color, center, radius, *args, **kwargs)
    def record_lines(surface, color, closed, points, *args, **kwargs):
        cones.append((color, points))
        return lines(surface, color, closed, points, *args, **kwargs)
    monkeypatch.setattr(pygame.draw, 'circle', record_circle)
    monkeypatch.setattr(pygame.draw, 'lines', record_lines)
    draw_world(pygame.Surface((360, 210)), state, RecordingFont(12), scene, overlays=False, labels=False)
    assert ((119, 211, 224), (50, 80), 12) in circles
    assert ((255, 245, 210), (90, 72), 16) in circles
    if class_id == 'knight':
        assert ((119, 211, 224), (60, 100), 40) in circles
        assert any(color == (119, 211, 224) and points[0] == (50, 80) for color, points in cones)
    else:
        assert ((220, 180, 240), (90, 80), 13) in circles


def test_clean_scene_preserves_spatial_floating_damage(display):
    game = Simulation(start='town')
    state = game.snapshot()
    scene = Presentation(audio=False)
    scene.update(state)
    scene.effects.append(Effect('number', state.tick, state.player.position,
                                state.player.position, (255, 255, 255), label='17'))
    font = RecordingFont(12)
    draw_world(pygame.Surface((360, 210)), state, font, scene, overlays=False, labels=False)
    assert font.messages == ['17']


def test_native_labels_name_town_services_and_only_prompt_nearby_interaction(display):
    game = Simulation(start='town')
    game.player.x, game.player.y = NPCS['town:merchant'].position
    state = game.snapshot()
    scene = Presentation(audio=False)
    scene.update(state)
    scene.offset = (0, 0)
    font, surface = RecordingFont(), pygame.Surface((1280, 720))
    rect = pygame.Rect(16, 16, 936, 546)
    painted = draw_world_labels(surface, state, font, scene, rect)
    # UX-12 explicitly keeps existing services named before approaching them.
    assert set(font.messages) == {'Blacksmith', 'Stash', 'Training', 'E Merchant'}
    assert len(painted) == 4 and all(rect.contains(bounds) for bounds in painted)
    merchant = painted[font.messages.index('E Merchant')]
    assert merchant.centerx == pytest.approx(rect.x + 264 * rect.width / 360, abs=1)
    assert merchant.y == pytest.approx(rect.y + (104 + 9) * rect.height / 210 - 2, abs=1)
    assert merchant.height == font.font.render('E Merchant', False, 'white').get_height() + 4
    game.player.x, game.player.y = (40, 40)
    font.messages.clear()
    distant = draw_world_labels(surface, game.snapshot(), font, scene, rect)
    assert len(distant) == 4 and all(rect.contains(bounds) for bounds in distant)
    assert set(font.messages) == {'Blacksmith', 'Stash', 'Training', 'Merchant'}


def test_native_labels_stay_inside_world_avoid_collisions_and_restore_clip(display):
    game = Simulation(start='town')
    state = replace(game.snapshot(), objects=(),
        enemies=(EntityView(8, 'Selected', (1, 1), 10, 10),),
        hazards=tuple(HazardView((1, 1), 5, .5, DamageType.FIRE, label=label)
                      for label in ('BLAST', 'SLAM', 'FIRE')))
    scene = Presentation(audio=False)
    scene.update(state)
    scene.offset, scene.target_id = (0, 0), 8
    surface = pygame.Surface((1280, 720))
    surface.fill((1, 2, 3))
    old_clip = pygame.Rect(4, 4, 1260, 700)
    surface.set_clip(old_clip)
    rect = pygame.Rect(16, 16, 936, 546)
    painted = draw_world_labels(surface, state, RecordingFont(), scene, rect)
    assert len(painted) >= 2
    assert all(rect.contains(bounds) for bounds in painted)
    assert all(not left.colliderect(right) for i, left in enumerate(painted) for right in painted[i+1:])
    assert surface.get_clip() == old_clip and surface.get_at((15, 16))[:3] == (1, 2, 3)


@pytest.mark.parametrize('position,hp,present', [((400, 100), 10, True), ((100, 100), 0, True), ((100, 100), 10, False)])
def test_native_labels_do_not_reveal_offscreen_dead_or_unobserved_targets(display, position, hp, present):
    game = Simulation(start='town')
    state = replace(game.snapshot(), objects=(),
                    enemies=(EntityView(8, 'Hidden', position, hp, 10),) if present else ())
    scene = Presentation(audio=False)
    scene.update(state)
    scene.offset, scene.target_id = (0, 0), 8
    font = RecordingFont()
    assert draw_world_labels(pygame.Surface((1280, 720)), state, font, scene, (16, 16, 936, 546)) == ()
    assert not font.messages


@pytest.mark.parametrize('status,expected', [
    ('warden_warning', 'WARDEN ARMING'), ('warden_active', 'WARDEN GUARD'),
    ('pursuer_warning', 'PURSUER WINDUP'), ('pursuer_active', 'PURSUER RUSH'),
    ('boss_transition', 'PHASE CHANGE'), ('boss_phase_2', 'PHASE 2'),
    ('ember_chant', 'CHANT'), ('ember_haste', 'HASTE'), ('keeper_cover', 'GUARDED'),
])
def test_native_combat_status_is_visible_without_selecting_enemy(display, status, expected):
    game = Simulation(start='town')
    state = replace(game.snapshot(), objects=(), enemies=(
        EntityView(8, 'Visible', (160, 130), 10, 10,
                   (StatusView(status, 2, 8, 1, 1),), 'crypt_keeper'),))
    scene = Presentation(audio=False)
    scene.update(state)
    scene.offset = (0, 0)
    font = RecordingFont()
    before, rng = game.snapshot(), game.rng.getstate()
    painted = draw_world_labels(pygame.Surface((1280, 720)), state, font, scene, (16, 16, 936, 546))
    assert expected in font.messages and 'KEEPER' in font.messages
    assert len(painted) == 2
    assert game.snapshot() == before and game.rng.getstate() == rng


@pytest.mark.parametrize('status', ['warden_warning', 'warden_active', 'pursuer_warning',
                                  'pursuer_active', 'boss_transition', 'ember_chant', 'ember_haste'])
def test_combat_warning_shapes_survive_suppressed_scene_text(display, status):
    game = Simulation(start='town')
    state = replace(game.snapshot(), objects=(), enemies=(EntityView(8, 'Visible', (220, 130), 10, 10),))
    flagged = replace(state, enemies=(replace(state.enemies[0], effects=(StatusView(status, 2, 8, 1, 1),)),))
    scene = Presentation(audio=False)
    scene.update(state)
    scene.offset = (0, 0)
    plain, warning = pygame.Surface((360, 210)), pygame.Surface((360, 210))
    font = RecordingFont(12)
    draw_world(plain, state, font, scene, overlays=False, labels=False)
    draw_world(warning, flagged, font, scene, overlays=False, labels=False)
    assert font.messages == []
    assert pygame.image.tobytes(plain, 'RGB') != pygame.image.tobytes(warning, 'RGB')


def test_imminent_hazard_has_priority_over_dense_role_labels(display):
    state = replace(Simulation(start='town').snapshot(), objects=(),
        hazards=(HazardView((160, 100), 18, .5, DamageType.FIRE, label='SLAM'),),
        enemies=tuple(EntityView(index, 'Visible', (160, 100), 10, 10,
                      (StatusView('warden_warning', 2, index, 1, 1),), 'crypt_keeper')
                      for index in range(1, 9)))
    scene = Presentation(audio=False)
    scene.update(state)
    scene.offset = (0, 0)
    font, surface = RecordingFont(), pygame.Surface((1280, 720))
    rect = pygame.Rect(16, 16, 936, 546)
    painted = draw_world_labels(surface, state, font, scene, rect)
    assert font.messages[0] == 'SLAM' and painted
    assert all(rect.contains(bounds) for bounds in painted)
    assert all(not a.colliderect(b) for index, a in enumerate(painted) for b in painted[index+1:])
