"""A completed encounter must be observed before the next run can begin."""
import pytest

from tests.support.dungeon_objectives import kill
from scriptfall.application import Application
from scriptfall.game.commands import EnterDungeon, ExitDungeon, Interact, Move, ReturnToTown, Stop
from scriptfall.game.dungeon.generation import DungeonConfig
from scriptfall.game.progression import XP_TABLE
from scriptfall.game.simulation import Simulation
from scriptfall.persistence import PersistenceError


def ready_exit(application, *, tier, challenge=0, seed=2):
    """Use ordinary entry/objective authority with a bounded combat fixture."""
    game = application.simulation
    game.commands.submit(EnterDungeon(seed=seed, tier=tier, challenge=challenge))
    application.tick()
    assert game.world.kind == 'dungeon'
    for enemy in tuple(game.enemies):
        kill(game, enemy)
    for obj in tuple(game.world.objects.values()):
        if obj.kind == 'seal':
            game.player.x, game.player.y = game.world.terrain.center(obj.cell)
            game.world.discover((game.player.x, game.player.y))
            game._command(Interact(obj.id))
    portal = next(obj for obj in game.world.objects.values() if obj.kind == 'exit')
    assert portal.state == 'active'
    game.player.x, game.player.y = game.world.terrain.center(portal.cell)
    game.world.discover((game.player.x, game.player.y))
    assert application.save()
    return portal


def leveled_application(path):
    application = Application.open(path, new=True, log=lambda _: None)
    application.simulation.grant_xp(sum(XP_TABLE), 'review fixture')
    return application


@pytest.mark.parametrize('exit_kind', ['command', 'interaction'])
@pytest.mark.parametrize('challenge', [False, True])
@pytest.mark.parametrize('save_fails', [False, True])
def test_exit_and_reentry_preserve_completed_run_and_reload_unlocks(
        tmp_path, monkeypatch, exit_kind, challenge, save_fails):
    path = tmp_path / 'run-boundary.db'
    application = leveled_application(path)
    try:
        game = application.simulation
        if challenge:
            ready_exit(application, tier=7)
            game.commands.submit(ExitDungeon())
            application.tick()
            assert game.world.normal_completed == {7}
        tier = 7 if challenge else 1
        portal = ready_exit(application, tier=tier, challenge=int(challenge))
        completed_run = game.world.run
        completed_count = game.world.completed_runs + 1
        next_entry = EnterDungeon(seed=99, tier=7 if challenge else 2,
                                  challenge=2 if challenge else 0)
        game.commands.submit(ExitDungeon() if exit_kind == 'command' else Interact(portal.id))
        game.commands.submit(next_entry)

        with monkeypatch.context() as saving:
            if save_fails:
                def fail_save(state, **kwargs):
                    raise PersistenceError('controlled completion save failure')
                saving.setattr(application.repository, 'save', fail_save)
            application.tick()

            assert game.world.kind == 'town' and game.world.run == completed_run
            assert game.world.completed_runs == completed_count
            assert game.commands.pending() == (next_entry,)
            assert len(application.runs) == completed_run
            assert application.runs[-1].number == completed_run
            assert application.runs[-1].returned_to_town and not application.runs[-1].failed
            assert application.pending_save is save_fails

            application.tick()
            assert game.world.kind == 'dungeon' and game.world.run == completed_run + 1
            assert application.runs[-2].returned_to_town
            assert application.runs[-2].tier == tier
            assert application.runs[-2].challenge == int(challenge)
            assert not application.runs[-1].returned_to_town
            assert not application.runs[-1].failed and application.runs[-1].completed_at is None
            assert application.runs[-1].seed == 99

        if save_fails:
            application._retry_at = game.ticks
            application.tick()
        saved = application.repository.load(application.state.character_id)
        assert saved.runs == tuple(application.runs)
        assert saved.completed_runs == completed_count and not application.pending_save
    finally:
        application.close()

    reopened = Application.open(path, log=lambda _: None)
    try:
        world = reopened.simulation.world
        assert world.normal_completed == ({7} if challenge else {1})
        assert world.challenges_completed == ({1} if challenge else set())
        assert reopened.runs[-2].returned_to_town and not reopened.runs[-1].returned_to_town
        assert world.completed_runs == completed_count
    finally:
        reopened.close()


def test_completion_keeps_old_intentions_before_callback_intentions_with_capacity(tmp_path, monkeypatch):
    application = leveled_application(tmp_path / 'fifo.db')
    try:
        game = application.simulation
        ready_exit(application, tier=1)
        game.commands.capacity = 3
        entry, earlier, later = EnterDungeon(seed=99, tier=2), Move(1, 0), Move(0, 1)
        for command in (ExitDungeon(), entry, earlier):
            game.commands.submit(command)
        original_emit = game.emit
        callback_count = []

        def emit(kind, *args, **kwargs):
            original_emit(kind, *args, **kwargs)
            if kind == 'dungeon_completed':
                game.commands.submit(later)
                with pytest.raises(OverflowError, match='queue is full'):
                    game.commands.submit(Stop())
                callback_count.append(1)

        monkeypatch.setattr(game, 'emit', emit)
        application.tick()

        assert callback_count == [1]
        assert game.world.kind == 'town'
        assert game.commands.pending() == (entry, earlier, later)
        application.tick()
        assert game.world.kind == 'dungeon' and game.world.run == 2
        assert not game.commands.pending() and game._direction == (0, 1)
        assert application.runs[0].returned_to_town and not application.runs[1].returned_to_town
    finally:
        application.close()


def test_completion_reentry_and_retreat_each_retain_their_run_boundary(tmp_path):
    application = leveled_application(tmp_path / 'clear-then-retreat.db')
    try:
        game = application.simulation
        ready_exit(application, tier=1)
        next_entry = EnterDungeon(seed=99, tier=2)
        for command in (ExitDungeon(), next_entry, ReturnToTown(), Move(1, 0)):
            game.commands.submit(command)

        application.tick()
        assert game.world.kind == 'town' and game.world.run == 1
        assert game.commands.pending() == (next_entry, ReturnToTown(), Move(1, 0))
        application.tick()
        assert game.world.kind == 'dungeon' and game.world.run == 2
        assert game.commands.pending() == (ReturnToTown(), Move(1, 0))
        application.tick()
        assert game.world.kind == 'town' and not game.commands.pending()
        assert game._direction == (0, 0)
        assert [(run.returned_to_town, run.failed) for run in application.runs] == [
            (True, False), (False, True)]
        assert application.repository.load(application.state.character_id).runs == tuple(application.runs)
    finally:
        application.close()


@pytest.mark.parametrize('exit_kind', ['command', 'interaction'])
@pytest.mark.parametrize('locked', [False, True])
def test_rejected_exit_does_not_defer_later_intentions(exit_kind, locked):
    game = Simulation(start='town', dungeon_config=DungeonConfig(objective='boss_hunt'))
    game._command(EnterDungeon(seed=2))
    portal = next(obj for obj in game.world.objects.values() if obj.kind == 'exit')
    if locked:
        game.player.x, game.player.y = game.world.terrain.center(portal.cell)
        game.world.discover((game.player.x, game.player.y))
    else:
        kill(game, next(enemy for enemy in game.enemies if enemy.is_boss))
        assert portal.state == 'active'
    game.commands.submit(ExitDungeon() if exit_kind == 'command' else Interact(portal.id))
    game.commands.submit(Move(1, 0))

    game.tick()

    assert game.world.kind == 'dungeon' and game.world.completed_runs == 0
    assert game._direction == (1, 0) and not game.commands.pending()


def test_commands_submitted_during_execution_wait_for_the_following_tick(monkeypatch):
    game = Simulation(start='town')
    first, second, followup = Move(1, 0), Move(0, 1), Move(-1, 0)
    game.commands.capacity = 2
    game.commands.submit(first)
    game.commands.submit(second)
    original_command = game._command

    def execute(command):
        original_command(command)
        if command == first:
            game.commands.submit(followup)
            with pytest.raises(OverflowError, match='queue is full'):
                game.commands.submit(Stop())

    monkeypatch.setattr(game, '_command', execute)
    game.tick()
    assert game._direction == (0, 1) and game.commands.pending() == (followup,)
    game.tick()
    assert game._direction == (-1, 0) and not game.commands.pending()
