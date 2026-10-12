"""A failed repository refresh cannot acknowledge unseen character progress."""
from dataclasses import replace

import pytest
from sqlalchemy import event
from sqlalchemy.exc import SQLAlchemyError

from scriptfall.application import Application
from scriptfall.game.commands import EnterDungeon, ReturnToTown, SaveBuildPreset
from scriptfall.persistence import PersistenceError
from scriptfall.persistence.database import Database
from scriptfall.persistence.mappers import logical_snapshot, now
from scriptfall.persistence.repositories import SaveRepository


def read_committed(path, identity):
    database = Database(path, log=lambda _: None)
    try:
        return SaveRepository(database).load(identity)
    finally:
        database.close()


@pytest.fixture
def sessions(tmp_path):
    path = tmp_path / 'refresh.db'
    stale = Application.open(path, name='Retained character', log=lambda _: None)
    writer = Application.open(path, character_id=stale.state.character_id, log=lambda _: None)
    try:
        yield path, stale, writer
    finally:
        # Closing the database only preserves the evidence before any final save.
        stale.database.close()
        writer.database.close()


def write_current_progress(writer):
    """Use ordinary queued commands to persist a build and an abandoned run."""
    game = writer.simulation
    game.commands.submit(SaveBuildPreset('Newer saved build'))
    writer.flush_management()
    assert any(fact.type == 'preset_changed' for fact in game.events.views())
    game.commands.submit(EnterDungeon(seed=19))
    writer.tick()
    assert game.world.kind == 'dungeon'
    game.commands.submit(ReturnToTown())
    writer.tick()
    assert game.world.kind == 'town'
    durable = read_committed(writer.database.path, writer.state.character_id)
    assert [preset.name for preset in durable.build_presets] == ['Newer saved build']
    assert len(durable.runs) == 1 and durable.runs[0].failed
    return durable


def failed_refresh(repository, identity):
    attempts = []

    def fail(connection):
        attempts.append('commit')
        raise SQLAlchemyError('injected read transaction commit failure')

    event.listen(repository.database.engine, 'commit', fail)
    try:
        with pytest.raises(PersistenceError, match='read transaction commit failure'):
            repository.load(identity)
        assert attempts == ['commit']
    finally:
        event.remove(repository.database.engine, 'commit', fail)


@pytest.mark.parametrize('explicit_identity', (False, True))
def test_failed_refresh_cannot_authorize_a_stale_application_save(sessions, explicit_identity):
    path, stale, writer = sessions
    identity = stale.state.character_id
    original_state = stale.state
    checkpoints = (dict(stale.repository._loaded_timestamps),
                   stale.repository._committed_runs, stale.repository._validated_history)
    durable = write_current_progress(writer)

    failed_refresh(stale.repository, identity if explicit_identity else None)
    assert stale.state is original_state
    assert not stale.simulation.presets.records and not stale.runs
    # A failed load did not deliver the new state. The old application's save
    # must still fail stale-reader validation instead of deleting that progress.
    saved = stale.save()
    after = read_committed(path, identity)
    assert logical_snapshot(after) == logical_snapshot(durable)
    assert not saved
    assert stale.pending_save and not stale.invalidated
    assert 'Stale reader' in stale.simulation.logs[-1]
    assert stale.repository._loaded_timestamps == checkpoints[0]
    assert stale.repository._committed_runs is checkpoints[1]
    assert stale.repository._validated_history is checkpoints[2]


@pytest.mark.parametrize('explicit_identity', (False, True))
def test_successful_refresh_can_persist_the_returned_current_state(sessions, explicit_identity):
    path, stale, writer = sessions
    durable = write_current_progress(writer)
    loaded = stale.repository.load(durable.character_id if explicit_identity else None)
    assert logical_snapshot(loaded) == logical_snapshot(durable)
    updated = replace(loaded, name='Refreshed character', last_played_at=now())
    stale.repository.save(updated, preference_fields=())
    assert logical_snapshot(read_committed(path, durable.character_id)) == logical_snapshot(updated)


def test_failed_refresh_without_a_remote_write_keeps_current_progress_saveable(sessions):
    path, current, _ = sessions
    failed_refresh(current.repository, current.state.character_id)
    current.simulation.commands.submit(SaveBuildPreset('Current build'))
    current.flush_management()
    durable = read_committed(path, current.state.character_id)
    assert [preset.name for preset in durable.build_presets] == ['Current build']
    assert not current.pending_save and not current.invalidated


def test_successful_retry_after_a_failed_refresh_acknowledges_the_new_state(sessions):
    path, stale, writer = sessions
    durable = write_current_progress(writer)
    failed_refresh(stale.repository, durable.character_id)
    loaded = stale.repository.load(durable.character_id)
    assert logical_snapshot(loaded) == logical_snapshot(durable)
    updated = replace(loaded, name='Recovered character', last_played_at=now())
    stale.repository.save(updated, preference_fields=())
    assert logical_snapshot(read_committed(path, durable.character_id)) == logical_snapshot(updated)


def test_failed_first_load_does_not_acknowledge_or_retain_character_history(sessions):
    path, stale, writer = sessions
    durable = write_current_progress(writer)
    repository = SaveRepository(stale.database)
    failed_refresh(repository, durable.character_id)
    # No SaveState reached the caller. Neither a known identity nor its complete
    # run-history graph may become an acknowledged repository checkpoint.
    assert not repository._known_characters
    assert not repository._loaded_timestamps
    assert repository._committed_runs is None
    assert repository._validated_history is None
    assert logical_snapshot(read_committed(path, durable.character_id)) == logical_snapshot(durable)
    loaded = repository.load(durable.character_id)
    assert logical_snapshot(loaded) == logical_snapshot(durable)
    assert repository._known_characters == {durable.character_id}
