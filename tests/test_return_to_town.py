"""Living dungeon departures share authoritative input, cleanup and save rules."""
from math import dist
from random import Random

import pygame
import pytest

from test_controls import host, key, tap
from test_dungeon_events import event_game
from test_dungeon_objectives import kill
from scriptfall.application import Application
from scriptfall.game.combat.effects import StatusEffect
from scriptfall.game.commands import (
    CastSkill, ChooseDungeonEvent, EnterDungeon, EquipItem, ExitDungeon,
    Move, PickupItem, ReturnToTown,
)
from scriptfall.game.dungeon.generation import DungeonConfig
from scriptfall.game.dungeon.world import INTERACTION_RANGE
from scriptfall.game.items.currency import Gold
from scriptfall.game.items.generation import generate_item
from scriptfall.game.items.materials import MaterialDrop
from scriptfall.game.items.models import Rarity
from scriptfall.game.progression import Progression
from scriptfall.game.simulation import Simulation
from scriptfall.game.stats import StatModifier
from scriptfall.persistence import PersistenceError
from scriptfall.scripting.api import WorldAPI
from scriptfall.ui.bindings import KEYMAP
from scriptfall.ui.game_info import info_sections


@pytest.fixture(autouse=True)
def default_controls():
    KEYMAP.configure()
    yield
    KEYMAP.configure()


def entered(*, objective='boss_hunt', class_id='warrior', challenge=False):
    game = Simulation(class_id, start='town', progression=Progression(40 if challenge else 1),
                      dungeon_config=DungeonConfig(objective=objective))
    if challenge:
        game.world.normal_completed.add(7)
    game.commands.submit(EnterDungeon(seed=2, tier=7 if challenge else 1, challenge=int(challenge)))
    game.tick()
    assert game.world.kind == 'dungeon'
    return game


def submitted_commands(monkeypatch, game):
    commands = []
    original = game.commands.submit

    def submit(command):
        commands.append(command)
        return original(command)

    monkeypatch.setattr(game.commands, 'submit', submit)
    return commands


@pytest.mark.parametrize('objective', ['boss_hunt', 'purge', 'seal_breaker'])
@pytest.mark.parametrize('challenge', [False, True])
def test_living_return_is_queued_and_ends_incomplete_run_without_completion(objective, challenge):
    game = entered(objective=objective, challenge=challenge)
    portal = next(obj for obj in game.world.objects.values() if obj.kind == 'exit')
    assert portal.state == 'locked'
    assert dist(game.player.view().position, game.world.terrain.center(portal.cell)) > INTERACTION_RANGE
    before = (game.progression.level, game.progression.xp, game.paragon.xp,
              game.world.completed_runs, set(game.world.normal_completed), set(game.world.challenges_completed))
    run = game.world.run
    game.player.hp /= 2
    game.player.stats.resource = 0

    game.commands.submit(ReturnToTown())
    assert game.world.kind == 'dungeon'
    game.tick()

    assert game.world.kind == 'town' and game.world.run == run
    assert game.world.failed_run_number == run
    assert game.player.hp == game.player.max_hp
    assert game.player.stats.resource == game.player.stats.derived.max_resource
    assert (game.progression.level, game.progression.xp, game.paragon.xp,
            game.world.completed_runs, game.world.normal_completed, game.world.challenges_completed) == before
    failures = [event for event in game.events.views() if event.type == 'run_failed']
    assert len(failures) == 1 and failures[0].data['reason'] == 'returned_to_town'
    assert failures[0].data['run'] == run
    assert not any(game.events.count(kind) for kind in
                   ('player_died', 'dungeon_completed', 'challenge_completed', 'mutator_reward'))


def test_return_after_objective_completion_still_requires_exit_for_completion_rewards():
    game = entered(challenge=True)
    boss = next(enemy for enemy in game.enemies if enemy.is_boss)
    kill(game, boss)
    portal = next(obj for obj in game.world.objects.values() if obj.kind == 'exit')
    assert portal.state == 'active'
    earned = (game.progression.level, game.progression.xp, game.paragon.xp)

    game.commands.submit(ReturnToTown())
    game.tick()

    assert game.world.kind == 'town' and game.world.completed_runs == 0
    assert not game.world.challenges_completed
    assert (game.progression.level, game.progression.xp, game.paragon.xp) == earned
    assert not any(game.events.count(kind) for kind in
                   ('dungeon_completed', 'challenge_completed', 'mutator_reward'))


def test_return_clears_transient_encounter_state_and_uncollected_loot():
    game = entered(class_id='summoner')
    game._command(CastSkill('summon_guard'))
    assert game.minions.owned
    game.player.effects.append(StatusEffect('shrine_power', 12, 0, 12, 1,
                                           (StatModifier('attack_power', flat=10),)))
    game.sync_effect_stats()
    game.evade.consume()
    game._destination = (game.player.x + 16, game.player.y)
    game._direction, game._target, game._exploring = (1, 0), game.enemies[0].id, True
    loot = generate_item('oak_staff', Rarity.RARE, 1, Random(47))
    game.items.place(loot, game.player.view().position)
    assert game.items.ground and game.items.pickup_schedule

    game.commands.submit(ReturnToTown())
    game.tick()

    assert game.world.objective is None and game.world.layout is None
    assert not game.world.mutator_ids
    assert not game.minions.owned and not game.player.effects and not game.evade.active
    assert all(enemy.monster_id == 'training_dummy' for enemy in game.enemies)
    assert not game.items.ground and not game.items.pickup_schedule
    assert loot.id not in {item.id for item in game.items.inventory.items()}
    assert game._destination is None and game._target is None
    assert game._direction == (0, 0) and not game._exploring


def test_active_optional_encounter_fails_once_without_reward_on_return():
    game, event = event_game('trial_chamber')
    game._command(ChooseDungeonEvent(event.id, 'accept'))
    assert event.state == 'active' and event.guardian_ids

    game.commands.submit(ReturnToTown())
    game.tick()
    game.commands.submit(ReturnToTown())
    game.tick()

    assert game.world.kind == 'town' and event.state == 'failed'
    assert game.events.count('dungeon_event_failed') == 1
    assert game.events.count('dungeon_event_completed') == 0
    assert game.events.count('run_failed') == 1


@pytest.mark.parametrize('start,alive', [('town', True), ('training', True), ('town', False)])
def test_return_rejects_ineligible_context_without_resetting_character(start, alive):
    game = Simulation(start=start)
    game.player.hp = game.player.max_hp / 2 if alive else 0
    before = (game.world.kind, game.world.run, game.player.hp, game.player.view().position)

    game._command(ReturnToTown())

    assert (game.world.kind, game.world.run, game.player.hp, game.player.view().position) == before
    assert game.events.count('run_failed') == 0 and game.world.failed_run_number is None


def test_dead_dungeon_return_cannot_convert_death_into_voluntary_departure():
    game = entered()
    game.player.hp = 0
    game._command(ReturnToTown())
    assert game.world.kind == 'dungeon' and game.player.hp == 0
    assert game.events.count('run_failed') == 0
    game.tick()
    assert game.world.kind == 'town'
    assert game.events.count('player_died') == game.events.count('run_failed') == 1


def test_existing_exit_still_requires_an_unlocked_nearby_portal():
    game = entered()
    portal = next(obj for obj in game.world.objects.values() if obj.kind == 'exit')
    game._command(ExitDungeon())
    assert game.world.kind == 'dungeon'
    game.player.x, game.player.y = game.world.terrain.center(portal.cell)
    game.world.discover(game.player.view().position)
    game._command(ExitDungeon())
    assert game.world.kind == 'dungeon' and game.world.completed_runs == 0
    assert game.events.count('run_failed') == 0


def test_public_return_api_uses_the_same_queued_command():
    game = entered()
    api = WorldAPI(game.snapshot, game.commands.submit)
    api.return_to_town()
    assert game.commands.pending() == (ReturnToTown(),)
    assert game.world.kind == 'dungeon'
    game.tick()
    assert game.world.kind == 'town'


def test_public_return_api_without_command_sink_does_not_mutate_world():
    game = entered()
    with pytest.raises(RuntimeError, match='no command sink'):
        WorldAPI(game.snapshot).return_to_town()
    assert game.world.kind == 'dungeon' and not game.commands.pending()


def test_return_discards_stale_movement_and_reentry_from_the_same_command_batch():
    game = entered()
    run = game.world.run
    for command in (ReturnToTown(), Move(1, 0), EnterDungeon(seed=3)):
        game.commands.submit(command)
    game.tick()
    position = game.player.view().position
    assert game.world.kind == 'town' and game.world.run == run
    assert not game.commands.pending() and game._direction == (0, 0)
    game.tick()
    assert game.world.kind == 'town' and game.player.view().position == position


def test_entry_and_return_in_one_batch_preserve_both_persistent_run_boundaries(tmp_path):
    application = Application.open(tmp_path / 'batch-return.db', new=True, log=lambda _: None)
    try:
        game = application.simulation
        game.commands.submit(EnterDungeon(seed=2))
        game.commands.submit(ReturnToTown())
        application.tick()
        assert game.world.kind == 'dungeon' and len(application.runs) == 1
        assert game.commands.pending() == (ReturnToTown(),)
        application.tick()
        assert game.world.kind == 'town' and len(application.runs) == 1
        assert application.runs[0].failed and not application.runs[0].returned_to_town
        saved = application.repository.load(application.state.character_id)
        assert saved.entered_runs == 1 and saved.completed_runs == 0
        assert saved.runs == tuple(application.runs) and not application.pending_save
    finally:
        application.close()


@pytest.mark.parametrize('save_fails', [False, True])
def test_return_autosaves_earned_build_and_failed_run_with_retry_and_reload(tmp_path, monkeypatch, save_fails):
    path = tmp_path / 'return.db'
    application = Application.open(path, new=True, class_id='mage', log=lambda _: None)
    game = application.simulation
    game.commands.submit(EnterDungeon(seed=2))
    application.tick()
    equipment = generate_item('oak_staff', Rarity.RARE, 1, Random(71))
    inventory_item = generate_item('oak_staff', Rarity.COMMON, 1, Random(72))
    game.items.inventory.add(equipment)
    game._command(EquipItem(equipment.id))
    game.items.inventory.add(inventory_item)
    for item in (Gold('earned-gold', 25), MaterialDrop('earned-material', 'scrap', 3)):
        game.items.place(item, game.player.view().position)
        game._command(PickupItem(item.id))
    game.grant_xp(50, 'regression reward')
    game.consumables.quantities['health_potion'] = 2
    expected = (game.items.inventory.slots(), game.items.equipment.items(), game.progression.level,
                game.progression.xp, game.economy.wallet.gold, tuple(game.crafting.balances.items()))

    with monkeypatch.context() as saving:
        if save_fails:
            def fail_save(state, **kwargs):
                raise PersistenceError('controlled return save failure')
            saving.setattr(application.repository, 'save', fail_save)
        game.commands.submit(ReturnToTown())
        application.tick()
        assert application.simulation is game and game.world.kind == 'town'
        assert application.pending_save is save_fails
        assert application.runs[-1].failed and not application.runs[-1].returned_to_town
    if save_fails:
        application._retry_at = game.ticks
        application.tick()
    saved = application.repository.load(application.state.character_id)
    assert not application.pending_save
    assert saved.completed_runs == 0 and saved.entered_runs == 1
    assert saved.runs[-1].failed and not saved.runs[-1].returned_to_town
    assert saved.runs[-1].completed_at is not None
    application.close()

    reopened = Application.open(path, log=lambda _: None)
    try:
        restored = reopened.simulation
        assert restored.world.kind == 'town'
        assert (restored.items.inventory.slots(), restored.items.equipment.items(), restored.progression.level,
                restored.progression.xp, restored.economy.wallet.gold, tuple(restored.crafting.balances.items())) == expected
        assert restored.consumables.quantities['health_potion'] == 2
        assert reopened.runs[-1].failed and not reopened.runs[-1].returned_to_town
    finally:
        reopened.close()


def test_host_r_returns_living_player_once_and_releases_held_movement(monkeypatch, tmp_path):
    game = entered()
    submitted = submitted_commands(monkeypatch, game)
    frames = host(monkeypatch, tmp_path, game, [[key(pygame.K_RIGHT)],
        [key(pygame.K_r), key(pygame.K_r), key(pygame.K_r, repeat=True)], [], [],
        [pygame.event.Event(pygame.KEYUP, key=pygame.K_r)]])
    assert frames[0].map_kind == 'dungeon' and frames[0].player.hp > 0
    assert all(frame.map_kind == 'town' for frame in frames[1:])
    assert all(frame.player.position == frames[1].player.position for frame in frames[2:])
    assert sum(isinstance(command, ReturnToTown) for command in submitted) == 1
    assert frames[-1].tick > frames[0].tick
    assert game.events.count('player_died') == 0


def test_host_saved_restart_binding_also_controls_living_return(monkeypatch, tmp_path):
    game = entered()
    submitted = submitted_commands(monkeypatch, game)
    hints = []

    def configure(shell):
        KEYMAP.configure({'restart': ('y',)})
        hints.extend(section.lines[0] for section in info_sections(game.snapshot())
                     if section.id == 'return_to_town')
        return tap(pygame.K_r)

    frames = host(monkeypatch, tmp_path, game, [configure, tap(pygame.K_y), []])
    assert len(hints) == 1 and hints[0].startswith('Y returns to town')
    assert frames[0].map_kind == 'dungeon'
    assert all(frame.map_kind == 'town' for frame in frames[1:])
    assert sum(isinstance(command, ReturnToTown) for command in submitted) == 1


@pytest.mark.parametrize('panel_key', [pygame.K_i, pygame.K_b, pygame.K_ESCAPE, pygame.K_F3, pygame.K_m])
def test_host_modal_panels_own_r_without_returning_to_town(monkeypatch, tmp_path, panel_key):
    game = entered()
    submitted = submitted_commands(monkeypatch, game)
    frames = host(monkeypatch, tmp_path, game, [tap(panel_key), tap(pygame.K_r), []])
    assert all(frame.map_kind == 'dungeon' for frame in frames)
    assert not any(isinstance(command, ReturnToTown) for command in submitted)


def test_host_detached_editor_owns_r_text_and_gameplay_reacquires_it_after_focus(monkeypatch, tmp_path):
    game = entered()
    submitted = submitted_commands(monkeypatch, game)
    editor_text = []

    def type_r(shell):
        editor_text.append(shell.ui.editor.text)
        return [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_r, mod=0, window=shell.window),
                pygame.event.Event(pygame.TEXTINPUT, text='r', window=shell.window),
                pygame.event.Event(pygame.KEYUP, key=pygame.K_r, window=shell.window)]

    def focus_game(shell):
        editor_text.append(shell.ui.editor.text)
        return [pygame.event.Event(pygame.WINDOWFOCUSGAINED, window=shell.main)]

    frames = host(monkeypatch, tmp_path, game, [tap(pygame.K_F4), type_r, focus_game,
                                              tap(pygame.K_r), []])
    assert len(editor_text) == 2
    assert len(editor_text[1]) == len(editor_text[0]) + 1
    assert editor_text[1].count('r') == editor_text[0].count('r') + 1
    assert all(frame.map_kind == 'dungeon' for frame in frames[:3])
    assert all(frame.map_kind == 'town' for frame in frames[3:])
    assert sum(isinstance(command, ReturnToTown) for command in submitted) == 1


def test_host_live_dungeon_choice_owns_r(monkeypatch, tmp_path):
    game, event = event_game()
    submitted = submitted_commands(monkeypatch, game)
    frames = host(monkeypatch, tmp_path, game, [tap(pygame.K_e), tap(pygame.K_r), [],
                                              tap(pygame.K_ESCAPE), tap(pygame.K_r)])
    assert all(frame.map_kind == 'dungeon' for frame in frames[:4])
    assert frames[-1].map_kind == 'town'
    assert event.state == 'unused'
    assert sum(isinstance(command, ReturnToTown) for command in submitted) == 1


def test_host_manual_return_pauses_automation_until_explicit_resume(monkeypatch, tmp_path):
    from scriptfall.ui import app
    (tmp_path / 'test.py').write_text(
        'from scriptfall import world\n\n'
        'def update():\n'
        '    if world.in_town():\n'
        '        world.enter_dungeon(seed=2)\n')
    game = entered()
    runtimes, checkpoints = [], []
    original = app.ScriptRuntime

    def construct(*args, **kwargs):
        runtime = original(*args, **kwargs)
        runtimes.append(runtime)
        return runtime

    def inspect(shell):
        checkpoints.append((runtimes[0].state.value, runtimes[0].executions))
        return []

    monkeypatch.setattr(app, 'ScriptRuntime', construct)
    frames = host(monkeypatch, tmp_path, game,
                  [tap(pygame.K_F5), tap(pygame.K_r), inspect, [], inspect, tap(pygame.K_F6), inspect])
    assert len(runtimes) == 1 and not runtimes[0].last_error
    assert frames[0].map_kind == 'dungeon'
    assert all(frame.map_kind == 'town' for frame in frames[1:5])
    assert checkpoints[0][0] == 'Paused' and checkpoints[0] == checkpoints[1]
    assert checkpoints[2][0] == 'Running' and checkpoints[2][1] > checkpoints[1][1]
    assert frames[-1].map_kind == 'dungeon' and game.world.run == 2


def test_host_dead_training_player_keeps_existing_restart_lifecycle(monkeypatch, tmp_path):
    from scriptfall.ui import app
    game = Simulation()
    game.player.hp = 0
    restored = []

    def restart(*args, **kwargs):
        replacement = Simulation(*args, **kwargs)
        restored.append(replacement)
        return replacement

    def press_restart(shell):
        monkeypatch.setattr(app, 'Simulation', restart)
        return tap(pygame.K_r)

    host(monkeypatch, tmp_path, game, [press_restart, []])
    assert len(restored) == 1 and restored[0] is not game
    assert restored[0].world.kind == 'training' and restored[0].player.hp > 0
