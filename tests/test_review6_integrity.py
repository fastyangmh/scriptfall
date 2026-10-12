"""Persistence chronology must survive clock corrections without stale writes."""
from dataclasses import replace
from datetime import datetime, timedelta, timezone
import sqlite3

import pytest
from sqlalchemy import event
from sqlalchemy.exc import SQLAlchemyError

from scriptfall.application import Application
from scriptfall.game.commands import EnterDungeon, ExitDungeon, ReturnToTown
from scriptfall.persistence import PersistenceError
from scriptfall.persistence.database import Database
from scriptfall.persistence.mappers import logical_snapshot
from scriptfall.persistence.repositories import SaveRepository


@pytest.fixture
def clock(monkeypatch):
    current = [datetime(2026, 10, 12, 12, tzinfo=timezone.utc)]
    monkeypatch.setattr('scriptfall.application.now', lambda: current[0].isoformat())
    return current


def committed(path):
    database = Database(path, log=lambda _: None)
    try:
        return SaveRepository(database).load()
    finally:
        database.close()


@pytest.mark.parametrize('reopen', (False, True))
def test_backward_clock_keeps_current_progress_durable(tmp_path, clock, reopen):
    path = tmp_path / 'clock.db'
    app = Application.open(path, log=lambda _: None)
    previous = app.state.last_played_at
    clock[0] -= timedelta(minutes=5)
    if reopen:
        app.database.close()
        app = Application.open(path, log=lambda _: None)
    try:
        app.simulation.economy.wallet.gain(17)
        app.tick()
        assert not app.pending_save, app._last_save_error
        assert committed(path).gold == 17
        assert datetime.fromisoformat(app.state.last_played_at) > datetime.fromisoformat(previous)
        assert app.close()
        assert committed(path).gold == 17
    finally:
        app.database.close()


def test_unchanged_wall_clock_does_not_let_a_stale_session_overwrite_progress(tmp_path, clock):
    path = tmp_path / 'concurrent.db'
    current = Application.open(path, log=lambda _: None)
    stale = Application.open(path, log=lambda _: None)
    try:
        current.simulation.economy.wallet.gain(11)
        current.tick()
        assert not current.pending_save
        stale.simulation.economy.wallet.gain(29)
        stale.tick()
        assert stale.pending_save
        assert 'Stale reader' in stale._last_save_error
        assert committed(path).gold == 11
    finally:
        current.database.close()
        stale.database.close()


@pytest.mark.parametrize('boundary', ('clear', 'retreat', 'death'))
def test_clock_rollback_during_a_run_preserves_its_final_record(tmp_path, clock, boundary):
    path = tmp_path / 'run.db'
    app = Application.open(path, log=lambda _: None)
    try:
        game = app.simulation
        game.commands.submit(EnterDungeon(seed=17))
        app.tick()
        assert not app.pending_save and game.world.kind == 'dungeon'
        started_at = app.state.runs[-1].started_at
        clock[0] -= timedelta(minutes=5)
        if boundary == 'clear':
            portal = next(obj for obj in game.world.objects.values() if obj.kind == 'exit')
            portal.state = 'active'  # Initialized completed encounter, not a balance test.
            game.player.x, game.player.y = game.world.terrain.center(portal.cell)
            game.commands.submit(ExitDungeon())
        elif boundary == 'retreat':
            game.commands.submit(ReturnToTown())
        else:
            game.player.hp = 0
        app.tick()
        assert game.world.kind == 'town'
        assert not app.pending_save, app._last_save_error
        saved = committed(path)
        run = saved.runs[-1]
        assert run.started_at == started_at
        assert datetime.fromisoformat(run.completed_at) >= datetime.fromisoformat(started_at)
        assert datetime.fromisoformat(saved.last_played_at) >= datetime.fromisoformat(run.completed_at)
        assert run.returned_to_town is (boundary == 'clear')
        assert run.failed is (boundary != 'clear')
        assert saved.completed_runs == int(boundary == 'clear')
    finally:
        app.database.close()


def test_backward_clock_save_failure_keeps_retry_and_latest_reward(tmp_path, clock):
    path = tmp_path / 'retry.db'
    app = Application.open(path, log=lambda _: None)
    previous = app.state.last_played_at
    clock[0] -= timedelta(minutes=5)
    attempts = []

    def fail(connection):
        attempts.append('commit')
        raise SQLAlchemyError('injected clock-correction save failure')

    try:
        event.listen(app.database.engine, 'commit', fail)
        try:
            app.simulation.economy.wallet.gain(17)
            app.tick()
            assert attempts == ['commit']
            assert app.pending_save
            assert committed(path).gold == 0
            assert app.state.last_played_at == previous
        finally:
            event.remove(app.database.engine, 'commit', fail)
        app.simulation.economy.wallet.gain(2)
        assert app.save()
        assert not app.pending_save and committed(path).gold == 19
        assert datetime.fromisoformat(app.state.last_played_at) > datetime.fromisoformat(previous)
    finally:
        app.database.close()


@pytest.mark.parametrize('offset', (8, -5))
def test_loaded_offset_timestamp_accepts_a_later_utc_save(tmp_path, clock, offset):
    path = tmp_path / 'offset.db'
    app = Application.open(path, log=lambda _: None)
    assert app.close()
    previous = datetime.fromisoformat(app.state.last_played_at)
    stored = previous.astimezone(timezone(timedelta(hours=offset))).isoformat()
    # Existing saves may use any explicit offset accepted by save validation.
    with sqlite3.connect(path) as connection:
        connection.execute('UPDATE characters SET last_played_at=?', (stored,))
    clock[0] += timedelta(minutes=1)
    restored = Application.open(path, log=lambda _: None)
    try:
        restored.simulation.economy.wallet.gain(7)
        restored.tick()
        assert not restored.pending_save, restored._last_save_error
        assert committed(path).gold == 7
        assert datetime.fromisoformat(restored.state.last_played_at) > previous
    finally:
        restored.database.close()


def test_offset_format_cannot_disguise_an_older_save(tmp_path, clock):
    path = tmp_path / 'stale-offset.db'
    app = Application.open(path, log=lambda _: None)
    clock[0] += timedelta(minutes=10)
    app.simulation.economy.wallet.gain(11)
    assert app.save()
    current = app.state
    app.database.close()
    older = (clock[0] - timedelta(minutes=5)).astimezone(timezone(timedelta(hours=8)))
    stale = replace(current, last_played_at=older.isoformat(), gold=29)
    assert stale.last_played_at > current.last_played_at  # Text order disagrees with chronology.
    database = Database(path, log=lambda _: None)
    try:
        with pytest.raises(PersistenceError, match='Stale save'):
            SaveRepository(database).save(stale)
        assert committed(path).gold == 11
    finally:
        database.close()


@pytest.mark.parametrize(('stored', 'advanceable'), (
    ('9999-12-31T23:59:59.999999+00:00', False),
    ('9999-12-31T23:59:59.999999-01:00', False),
    ('9999-12-31T23:59:59.999999+08:00', True),
))
def test_timestamp_range_is_checked_before_starting_a_session(tmp_path, clock, stored, advanceable):
    path = tmp_path / 'timestamp-range.db'
    app = Application.open(path, log=lambda _: None)
    assert app.close()
    with sqlite3.connect(path) as connection:
        connection.execute('UPDATE characters SET last_played_at=?', (stored,))
    original = committed(path)  # Structurally valid saved data remains readable.
    before = path.read_bytes()
    if not advanceable:
        with pytest.raises(PersistenceError, match='timestamp.*range'):
            Application.open(path, log=lambda _: None)
        assert path.read_bytes() == before
        assert committed(path) == original
        return
    restored = Application.open(path, log=lambda _: None)
    try:
        assert restored.save()
        saved = committed(path)
        assert logical_snapshot(saved) == logical_snapshot(original)
        assert datetime.fromisoformat(saved.last_played_at) > datetime.fromisoformat(stored)
        assert datetime.fromisoformat(saved.last_played_at).utcoffset() == timedelta(0)
    finally:
        restored.database.close()


def test_exhausted_clock_does_not_partially_acknowledge_a_new_run(tmp_path, clock):
    path = tmp_path / 'exhausted-clock.db'
    app = Application.open(path, log=lambda _: None)
    try:
        original = committed(path)
        app.simulation.world_actions.execute(EnterDungeon(seed=17))
        assert app.simulation.world.run == 1
        clock[0] = datetime.max.replace(tzinfo=timezone.utc)
        assert not app.save()
        assert app.pending_save and 'timestamp' in app._last_save_error
        assert not app.runs and app._observed_run == 0
        assert committed(path) == original
        clock[0] = datetime.fromisoformat(original.last_played_at) + timedelta(seconds=1)
        assert app.save()
        assert not app.pending_save
        saved = committed(path)
        assert saved.entered_runs == 1 and len(saved.runs) == 1
        assert saved.runs[0].seed == 17
    finally:
        app.database.close()
