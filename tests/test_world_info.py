"""Readable simultaneous HUD information and complete paused inspection."""
from dataclasses import replace
import pygame
import pytest
from tests.support.controls import host, key, tap
from tests.support.review_repairs import RecordingFont, RecordingSurface
from scriptfall.game.classes import CLASSES
from scriptfall.game.combat.effects import StatusView
from scriptfall.game.dungeon.objectives import ObjectiveView
from scriptfall.game.simulation import Simulation
from scriptfall.ui.app import draw
from scriptfall.ui.fonts import ui_font
from scriptfall.ui.presentation import Presentation
from scriptfall.ui.world_info import WorldInfoPanel


@pytest.fixture
def font():
    pygame.font.init()
    yield ui_font(12)
    pygame.font.quit()


@pytest.mark.parametrize('class_id', CLASSES)
def test_boss_target_objective_effects_and_log_have_distinct_readable_bands(font, class_id):
    game = Simulation(class_id)
    state = game.snapshot()
    effects = tuple(StatusView(name, 30, 'fixture', 20, 1) for name in ('poison', 'burn', 'slow', 'guard'))
    boss = replace(state.enemies[0], is_boss=True, name='Visible boss', effects=())
    objective = ObjectiveView('seal_breaker', 'Seal Breaker', 'Activate the seals', 2, 3, False, False, 'Explore for seals')
    state = replace(state, enemies=(boss,), player=replace(state.player, effects=effects), objective=objective)
    scene = Presentation(audio=False); scene.update(state); scene.select_target(state, boss.id)
    game.logs.append('Latest combat record')
    recorded = RecordingFont(font); surface = RecordingSurface(recorded)
    draw(surface, game, recorded, False, True, presentation=scene, state=state)
    labels = surface.labels
    def rect_for(prefix):
        return next(rect for text, rect in labels if text.startswith(prefix))
    effect_rects = [rect_for('20s '+name) for name in ('poison', 'burn', 'slow', 'guard')]
    boss_rect = rect_for('TARGET / Visible boss')
    objective_rect = rect_for('Seal Breaker')
    log_rect = rect_for('Latest combat record')
    assert not boss_rect.colliderect(log_rect)
    assert all(not r.colliderect(objective_rect) and not r.colliderect(log_rect) for r in effect_rects)
    if class_id == 'summoner':
        assert not boss_rect.colliderect(rect_for('G: focus target'))
    if class_id == 'knight':
        assert not boss_rect.colliderect(rect_for('Guard PHYS'))
    if class_id == 'barbarian':
        assert not boss_rect.colliderect(rect_for('Berserk:'))


def test_info_exposes_full_long_effects_objective_and_skill_names_without_mutation(font):
    game = Simulation('mage', start='town')
    original = game.snapshot(); rng = game.rng.getstate()
    long_name = 'power:' + '完整狀態效果名稱' * 20
    state = replace(original, player=replace(original.player,
        effects=(StatusView(long_name, 30, 'fixture', 20, 1),)))
    panel = WorldInfoPanel(open=True)
    assert long_name.removeprefix('power:') in '\n'.join(panel.lines(state))
    surface = pygame.Surface((480,270))
    for _ in range(20):
        panel.handle(key(pygame.K_PAGEDOWN), state); panel.draw(surface,state,font)
    panel.handle(key(pygame.K_RIGHTBRACKET), state); panel.draw(surface,state,font)
    assert panel.page == 1 and game.snapshot() == original and game.rng.getstate() == rng


def test_info_pauses_world_and_closes_without_catchup(monkeypatch,tmp_path):
    game = Simulation(start='town')
    frames = host(monkeypatch,tmp_path,game,[[],tap(pygame.K_m),tap(pygame.K_q),[],tap(pygame.K_ESCAPE),[]])
    assert frames[1].tick == frames[2].tick == frames[3].tick
    assert frames[4].tick > frames[3].tick
    assert frames[4].tick - frames[3].tick <= 7
    assert game.events.count('consumable_used') == 0


def test_inventory_sort_m_cannot_open_world_info(monkeypatch,tmp_path):
    from scriptfall.ui import app
    created=[]; factory=app.WorldInfoPanel
    def make(*a,**kw):
        result=factory(*a,**kw);created.append(result);return result
    monkeypatch.setattr(app,'WorldInfoPanel',make)
    game=Simulation(start='town')
    host(monkeypatch,tmp_path,game,[tap(pygame.K_i),tap(pygame.K_m),[]])
    assert not created[0].open


@pytest.mark.parametrize('class_id', CLASSES)
def test_complete_native_info_is_reachable_by_keyboard_for_every_class(font, class_id):
    from scriptfall.ui.game_screen import GameScreen
    from scriptfall.ui.navigation import wrapped_lines
    game = Simulation(class_id, start='town')
    game.emit('evade_rejected', 0, message='movement blocked or undiscovered')
    state, rng = game.snapshot(), game.rng.getstate()
    scene = Presentation(audio=False)
    scene.update(state)
    source = GameScreen().information(state, scene)
    panel = WorldInfoPanel(open=True)
    lines = panel.lines(state, additional_lines=source)
    assert lines[:len(source)] == list(source)
    assert all(label in lines for label in ('CLASS STATUS', 'EVADE', 'FEEDBACK',
                                            'movement blocked or undiscovered', 'TARGET / VISIBLE ENEMIES', 'CONTROLS'))
    wrapped = wrapped_lines(lines, font, 456)
    recorded = RecordingFont(font)
    surface = RecordingSurface(recorded)
    for _ in range(len(wrapped)):
        panel.draw(surface, state, recorded, additional_lines=source)
        panel.handle(key(pygame.K_DOWN), state)
    painted = {message for message, rect in surface.labels if 44 <= rect.y < 222}
    assert all(line in painted for line in wrapped if line)
    assert game.snapshot() == state and game.rng.getstate() == rng
    assert not game.commands.pending()
    panel.handle(key(pygame.K_m), state)
    assert not panel.open


def test_host_m_inspection_receives_full_class_evade_and_feedback_source(monkeypatch, tmp_path):
    from scriptfall.ui import app
    game = Simulation('summoner', start='town')
    game.emit('evade_rejected', 0, message='movement blocked or undiscovered')
    captured = []
    original = app.WorldInfoPanel.draw
    def draw(panel, surface, state, font, target_id=None, *, additional_lines=None):
        if panel.open:
            assert additional_lines is not None
            captured.append(tuple(additional_lines))
        return original(panel, surface, state, font, target_id, additional_lines=additional_lines)
    monkeypatch.setattr(app.WorldInfoPanel, 'draw', draw)
    frames = host(monkeypatch, tmp_path, game, [[], tap(pygame.K_m), tap(pygame.K_PAGEDOWN),
                                              tap(pygame.K_PAGEUP), tap(pygame.K_m), []])
    assert captured and all('movement blocked or undiscovered' in lines for lines in captured)
    assert all(any(line.startswith('Minions ') for line in lines) and 'EVADE' in lines for lines in captured)
    assert frames[1].tick == frames[2].tick == frames[3].tick
    assert 0 < frames[4].tick - frames[3].tick <= 6
