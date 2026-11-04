"""Earned journey recognition, old-save reconstruction and paused inspection."""
from dataclasses import FrozenInstanceError

import pygame
import pytest

from scriptfall.application import Application
from scriptfall.game.classes import CLASSES
from scriptfall.game.commands import EnterDungeon, ExitDungeon, ReturnToTown
from scriptfall.game.dungeon.generation import DungeonConfig
from scriptfall.game.journey import journey_view
from scriptfall.game.simulation import Simulation
from scriptfall.scripting.api import WorldAPI
from scriptfall.ui.game_info import info_sections
from scriptfall.ui.world_info import WorldInfoPanel
from tests.support.controls import key
from tests.support.dungeon_objectives import kill, interact


@pytest.mark.parametrize('class_id', CLASSES)
def test_new_character_has_actionable_first_goal_and_reads_are_pure(class_id):
    game = Simulation(class_id, start='town')
    before = game.snapshot()
    streams = game.rng.getstate(), game.items.rng.getstate()
    api = WorldAPI(game.snapshot, game.commands.submit)
    for _ in range(3):
        journey = api.journey
        assert journey.current_chapter == 'first_light'
        assert 'tier 1' in journey.next_action and 'active exit' in journey.next_action
        assert not journey.completed and journey.completed_chapters == 0
        assert all(chapter.progress == 0 for chapter in journey.chapters)
    with pytest.raises(FrozenInstanceError):
        journey.completed = True
    with pytest.raises(FrozenInstanceError):
        journey.chapters[0].completed = True
    assert game.snapshot() == before
    assert streams == (game.rng.getstate(), game.items.rng.getstate())
    assert not game.commands.pending()


def test_level_gate_guidance_and_later_completion_do_not_hide_missing_early_tier():
    view = journey_view(1, frozenset({1, 3, 10}), frozenset({1}))
    assert view.current_chapter == 'lost_roads'
    assert 'Reach level 4' in view.next_action
    assert view.chapters[1].remaining_tiers == (2,)
    assert view.chapters[1].progress == 1
    assert 'normal tier 2' in journey_view(40, frozenset({1, 3, 10}), frozenset()).next_action


def test_finite_ending_requires_every_tier_trial_and_level_cap():
    tiers, trials = frozenset(range(1, 11)), frozenset(range(1, 16))
    assert not journey_view(39, tiers, trials).completed
    assert 'Reach level 40' in journey_view(39, tiers, trials).next_action
    assert not journey_view(40, tiers - {4}, trials).completed
    assert not journey_view(40, tiers, trials - {8}).completed
    assert 'Trial 8' in journey_view(40, tiers, trials - {8}).next_action
    ending = journey_view(40, tiers, trials)
    assert ending.completed and ending.current_chapter is None and ending.completed_chapters == 7
    assert all(chapter.progress == chapter.required for chapter in ending.chapters)
    assert 'destiny is your own' in ending.chapters[-1].aftermath


@pytest.mark.parametrize('finish', ['exit', 'retreat', 'death', 'boss_only'])
def test_only_successful_exit_advances_and_old_snapshot_is_detached(finish):
    game = Simulation(start='town', dungeon_config=DungeonConfig(objective='boss_hunt'))
    before = game.snapshot().journey
    game._command(EnterDungeon(seed=2))
    kill(game, next(enemy for enemy in game.enemies if enemy.is_boss))
    assert not game.snapshot().journey.chapters[0].completed
    if finish == 'exit':
        interact(game, next(obj for obj in game.world.objects.values() if obj.kind == 'exit'))
        game._command(ExitDungeon())
    elif finish == 'retreat':
        game._command(ReturnToTown())
    elif finish == 'death':
        game.player.hp = 0
        game.tick()
    assert game.snapshot().journey.chapters[0].completed == (finish == 'exit')
    assert not before.chapters[0].completed


def test_recognition_reconstructs_from_saved_runs_without_schema_or_reward_changes(tmp_path):
    path = tmp_path / 'save.db'
    app = Application.open(path, new=True)
    game = app.simulation
    game.dungeon_config = DungeonConfig(objective='boss_hunt')
    for _ in range(2):
        game.commands.submit(EnterDungeon(seed=2))
        app.tick()
        kill(game, next(enemy for enemy in game.enemies if enemy.is_boss))
        interact(game, next(obj for obj in game.world.objects.values() if obj.kind == 'exit'))
        assert app.save()
    earned = game.snapshot().journey
    assert earned.completed_chapters == 1
    assert len(app.runs) == 2
    app.close()
    restored = Application.open(path)
    assert restored.simulation.snapshot().journey == earned
    assert restored.simulation.world.completed_runs == 2
    restored.close()


def test_journey_is_character_local_and_training_cannot_complete_it():
    first, second = Simulation(start='town'), Simulation(start='training')
    first.world.normal_completed.add(1)
    assert first.snapshot().journey.completed_chapters == 1
    assert second.snapshot().journey.completed_chapters == 0
    assert 'Training is practice' in '\n'.join(WorldInfoPanel().journey_lines(second.snapshot()))


def test_keyboard_and_pointer_journal_navigation_are_read_only():
    pygame.font.init()
    try:
        game = Simulation(start='town')
        state, rng = game.snapshot(), game.rng.getstate()
        panel = WorldInfoPanel(open=True)
        panel.handle(key(pygame.K_LEFTBRACKET), state)
        assert panel.page == 2
        for _ in range(3):
            panel.handle(key(pygame.K_PAGEDOWN), state)
        assert panel.scroll > 0
        panel.draw(pygame.Surface((480, 270)), state, pygame.font.Font(None, 12))
        panel.handle(key(pygame.K_RIGHTBRACKET), state)
        assert panel.page == 0 and panel.scroll == 0
        control = next(control for control in panel.controls() if control.action == 'journey')
        panel.handle(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=control.rect.center), state)
        assert panel.page == 2
        assert 'Normal tiers remaining: 1' in panel.journey_lines(state)
        assert game.snapshot() == state and game.rng.getstate() == rng and not game.commands.pending()
        panel.handle(key(pygame.K_ESCAPE), state)
        assert not panel.open
    finally:
        pygame.font.quit()


def test_town_hud_exposes_next_goal_without_replacing_combat_objectives():
    game = Simulation(start='town')
    journal = info_sections(game.snapshot())[0]
    assert journal.id == 'journey'
    assert journal.lines[0] == game.snapshot().journey.next_action
    assert game.snapshot().journey.next_action in journal.lines
    game._command(EnterDungeon(seed=2))
    assert all(section.id != 'journey' for section in info_sections(game.snapshot()))


def test_trial_clear_does_not_claim_normal_tier_clear():
    from tests.support.return_to_town import entered
    game = entered(challenge=True)
    kill(game, next(enemy for enemy in game.enemies if enemy.is_boss))
    interact(game, next(obj for obj in game.world.objects.values() if obj.kind == 'exit'))
    journey = game.snapshot().journey
    assert journey.chapters[5].progress == 1
    assert not journey.chapters[0].completed
    assert game.world.normal_completed == {7}


def test_journey_through_bounded_public_python_runtime(tmp_path):
    import scriptfall
    from scriptfall.scripting.runtime import ScriptRuntime, ScriptState
    game = Simulation(start='town')
    scriptfall.bind(game)
    path = tmp_path / 'player.py'
    path.write_text('from scriptfall import world\ndef update():\n'
                    '    print(world.journey.current_chapter)\n')
    runtime = ScriptRuntime(path, game.logs.append)
    try:
        runtime.update()
        assert runtime.state == ScriptState.RUNNING
        assert '[Python] first_light' in game.logs
        game.world.normal_completed.add(1)
        runtime.update()
        assert '[Python] lost_roads' in game.logs
        assert not game.commands.pending()
    finally:
        runtime.stop()


def test_host_journey_page_pauses_both_world_and_python(monkeypatch, tmp_path):
    from tests.support.controls import host, tap
    game = Simulation(start='town')
    frames = host(monkeypatch, tmp_path, game,
        [[], tap(pygame.K_m), tap(pygame.K_LEFTBRACKET), tap(pygame.K_PAGEDOWN),
         tap(pygame.K_q), tap(pygame.K_ESCAPE), []])
    assert len({state.tick for state in frames[1:5]}) == 1
    assert 0 < frames[5].tick - frames[4].tick <= 7
    assert game.events.count('consumable_used') == 0
