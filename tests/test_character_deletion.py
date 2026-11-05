"""Character removal is atomic, isolated and cannot be undone by a stale session."""
from dataclasses import FrozenInstanceError, replace
from random import Random
import sqlite3
from uuid import uuid4

import pytest
from sqlalchemy import event, func, select
from sqlalchemy.exc import SQLAlchemyError

from scriptfall.application import Application
from scriptfall.game.commands import AllocateAttribute, EnterDungeon, Move
from scriptfall.game.items.generation import generate_item
from scriptfall.game.items.models import Rarity
from scriptfall.game.items.slots import EquipmentSlot
from scriptfall.game.presets import BuildPreset
from scriptfall.paths import UserPaths
from scriptfall.persistence import MissingCharacterError, PersistenceError
from scriptfall.persistence.database import Database
from scriptfall.persistence.mappers import RunRecord, SaveState
from scriptfall.persistence.models import (Affix, BuildPresetRow, Character, DungeonRun,
    EquipmentSlotRow, InventorySlot, Item, LegendaryUnlock, MaterialBalance, Setting,
    StashSlot, Waypoint)
from scriptfall.persistence.repositories import SaveRepository


@pytest.fixture
def repository(tmp_path):
    database = Database(tmp_path / 'save.db', lambda _: None)
    yield SaveRepository(database)
    database.close()


def character(name, day=1, *, populated=False):
    stamp = f'2026-01-{day:02d}T00:00:00+00:00'
    state = SaveState(str(uuid4()), name, 'warrior', stamp, stamp, 0, 0, 0, (), ())
    if not populated:
        return state
    sword = generate_item('iron_sword', Rarity.RARE, 37, Random(day * 10))
    ring = generate_item('copper_ring', Rarity.LEGENDARY, 37, Random(day * 10 + 1), class_id='warrior')
    boots = generate_item('travel_boots', Rarity.MAGIC, 37, Random(day * 10 + 2))
    preset = BuildPreset(str(uuid4()), 'My build', state.character_id, state.class_id,
                        state.attribute_allocations, (), (None,) * 4)
    return replace(state, inventory=((2, ring),), equipment=((EquipmentSlot.WEAPON, sword),),
        stash=((7, boots),), materials=(('scrap', 17), ('arcane_dust', 3), ('legendary_essence', 1)),
        legendary_library=(ring.legendary_power_id,), build_presets=(preset,), entered_runs=1,
        runs=(RunRecord(str(uuid4()), 1, 0, 'warrior', stamp),))


def dump(database):
    with sqlite3.connect(database.path) as connection:
        return tuple(connection.iterdump())


def test_delete_cascades_all_owned_data_preserves_other_character_and_scripts(repository, tmp_path):
    removed = character('Removed', 1, populated=True)
    retained = character('Retained', 2, populated=True)
    repository.save(removed)
    repository.save(retained)
    preferences = replace(repository.preferences(), master_volume=.3, fullscreen=True)
    repository.save_preferences(preferences)
    retained = repository.load(retained.character_id)
    removed_items = tuple(item.id for _, item in removed.inventory + removed.equipment + removed.stash)
    paths = UserPaths(tmp_path)
    script = paths.prepare_script(removed.character_id)
    source = b'# Personal strategy\r\ndef update(): pass\r\n'
    script.write_bytes(source)
    owned = (Item, InventorySlot, EquipmentSlotRow, StashSlot, Waypoint,
             DungeonRun, MaterialBalance, LegendaryUnlock, BuildPresetRow)
    with repository.database.sessions() as session:
        for model in owned:
            assert session.scalar(select(func.count()).select_from(model)
                .where(model.character_id == removed.character_id)) > 0
        assert session.scalar(select(func.count()).select_from(Affix)
            .where(Affix.item_id.in_(removed_items))) > 0

    repository.delete_character(removed.character_id)

    with repository.database.sessions() as session:
        assert session.get(Character, removed.character_id) is None
        for model in owned:
            assert session.scalar(select(func.count()).select_from(model)
                .where(model.character_id == removed.character_id)) == 0
            assert session.scalar(select(func.count()).select_from(model)
                .where(model.character_id == retained.character_id)) > 0
        assert session.scalar(select(func.count()).select_from(Affix)
            .where(Affix.item_id.in_(removed_items))) == 0
    assert repository.load() == retained
    assert repository.preferences() == preferences
    assert script.read_bytes() == source
    repository.check_all()


def test_delete_active_selects_most_recent_remaining_character(repository):
    oldest, newest, active = character('Oldest', 1), character('Newest', 3), character('Active', 2)
    for state in (oldest, newest, active):
        repository.save(state)
    repository.delete_character(active.character_id)
    assert repository.load().character_id == newest.character_id
    assert tuple(row[0] for row in repository.characters()) == (newest.character_id, oldest.character_id)


def test_picker_and_delete_fallback_order_offset_timestamps_by_instant_then_uuid(repository):
    rows = (
        (1, 'Older', '2026-01-03T08:00:00.000001+08:00'),
        (3, 'Tied B', '2026-01-03T02:00:00.000002+02:00'),
        (2, 'Tied A', '2026-01-03T00:00:00.000002+00:00'),
        (4, 'Active', '2026-01-04T00:00:00+00:00'),
    )
    for number, name, last_played in rows:
        state = replace(character(name), character_id=f'00000000-0000-4000-8000-{number:012d}',
                        last_played_at=last_played)
        repository.save(state)

    displayed = [entry.name for entry in repository.character_summaries()]
    repository.delete_character(repository.load().character_id)
    assert displayed == ['Active', 'Tied A', 'Tied B', 'Older']
    assert repository.load().name == 'Tied A'


def test_delete_nonactive_preserves_active_selection_and_other_cache(repository):
    removed, active = character('Newest', 3), character('Active', 1)
    repository.save(removed)
    repository.save(active)
    checkpoint, history = repository._committed_runs, repository._validated_history
    repository.delete_character(removed.character_id)
    assert removed.character_id not in repository._loaded_timestamps
    assert repository._committed_runs is checkpoint
    assert repository._validated_history is history
    assert repository.load().character_id == active.character_id


def test_delete_last_clears_active_and_owned_caches_preserves_preferences(repository):
    state = character('Last')
    repository.save(state)
    preferences = replace(repository.preferences(), master_volume=.2)
    repository.save_preferences(preferences)
    repository.load()
    repository.delete_character(state.character_id)
    assert not repository.characters()
    assert repository.load() is None
    assert repository.preferences() == preferences
    assert state.character_id not in repository._loaded_timestamps
    assert repository._committed_runs is None
    assert repository._validated_history is None
    with repository.database.sessions() as session:
        assert session.get(Setting, 'active_character') is None
    new = Application.open(repository.database.path, log=lambda _: None)
    try:
        assert new.state.character_id != state.character_id
        assert new.preferences == preferences
    finally:
        new.database.close()


def test_delete_missing_character_does_not_mutate_save(repository):
    repository.save(character('Existing'))
    before = dump(repository.database)
    checkpoint, history = repository._committed_runs, repository._validated_history
    missing = str(uuid4())
    with pytest.raises(MissingCharacterError, match='Character does not exist') as caught:
        repository.delete_character(missing)
    assert caught.value.character_id == missing
    assert isinstance(caught.value.__cause__, MissingCharacterError)
    assert dump(repository.database) == before
    assert missing not in repository._known_characters
    assert repository._committed_runs is checkpoint
    assert repository._validated_history is history


@pytest.mark.parametrize('last', [False, True])
def test_delete_commit_failure_rolls_back_progress_active_and_caches(repository, last):
    if not last:
        repository.save(character('Other', 1))
    state = character('Removed', 2, populated=True)
    repository.save(state)
    repository.load()
    before = dump(repository.database)
    timestamps = dict(repository._loaded_timestamps)
    checkpoint, history = repository._committed_runs, repository._validated_history

    def fail(connection):
        assert connection.scalar(select(Character.id).where(Character.id == state.character_id)) is None
        raise SQLAlchemyError('injected delete commit failure')

    event.listen(repository.database.engine, 'commit', fail)
    try:
        with pytest.raises(PersistenceError, match='injected delete commit failure'):
            repository.delete_character(state.character_id)
    finally:
        event.remove(repository.database.engine, 'commit', fail)
    assert dump(repository.database) == before
    assert repository._loaded_timestamps == timestamps
    assert repository._committed_runs is checkpoint
    assert repository._validated_history is history
    assert repository.load().character_id == state.character_id
    repository.delete_character(state.character_id)
    assert state.character_id not in {row[0] for row in repository.characters()}


@pytest.mark.parametrize('same_repository', [False, True])
def test_stale_repository_cannot_restore_deleted_character(repository, same_repository):
    state = character('Removed')
    repository.save(state)
    reader = repository if same_repository else SaveRepository(repository.database)
    loaded = reader.load()
    repository.delete_character(state.character_id)
    with pytest.raises(MissingCharacterError, match='Deleted character cannot be saved') as caught:
        reader.save(loaded)
    assert caught.value.character_id == state.character_id
    assert isinstance(caught.value.__cause__, MissingCharacterError)
    assert not repository.characters()


@pytest.mark.parametrize('reopen', [False, True])
def test_open_application_cannot_restore_character_deleted_in_another_session(tmp_path, reopen):
    path = tmp_path / 'save.db'
    app = Application.open(path, log=lambda _: None)
    if reopen:
        app.database.close()
        app = Application.open(path, log=lambda _: None)
    database = Database(path, lambda _: None)
    try:
        repository = SaveRepository(database)
        repository.delete_character(app.state.character_id)
        assert not app.save()
        assert 'Deleted character cannot be saved' in app.simulation.logs[-1]
        assert not repository.characters()
    finally:
        database.close()
        app.database.close()


@pytest.mark.parametrize('last', [False, True])
def test_explicit_stale_load_never_creates_or_selects_another_character(tmp_path, last):
    path = tmp_path / 'save.db'
    app = Application.open(path, class_id='mage', name='Original Mage', log=lambda _: None)
    deleted_id = app.state.character_id
    paths = UserPaths(tmp_path)
    script = paths.prepare_script(deleted_id)
    script.write_bytes(b'# Original Mage script\r\n')
    assert app.close()
    other = None
    if not last:
        app = Application.open(path, new=True, class_id='ranger', name='Retained Ranger', log=lambda _: None)
        app.simulation.economy.wallet.gain(9000)
        assert app.close()
        other = app.state
    database = Database(path, lambda _: None)
    try:
        repository = SaveRepository(database)
        repository.delete_character(deleted_id)
        before = dump(database)
        with pytest.raises(MissingCharacterError) as caught:
            Application.open(path, character_id=deleted_id, log=lambda _: None)
        assert caught.value.character_id == deleted_id
        assert isinstance(caught.value.__cause__, MissingCharacterError)
        assert dump(database) == before
        assert script.read_bytes() == b'# Original Mage script\r\n'
        assert deleted_id not in {row[0] for row in repository.characters()}
        if other:
            assert repository.load(other.character_id) == other
        else:
            assert repository.load() is None
    finally:
        database.close()


def test_missing_explicit_id_closes_handle_and_explicit_creation_is_still_available(tmp_path, monkeypatch):
    path = tmp_path / 'save.db'
    identity = str(uuid4())
    closed = []
    close = Database.close

    def record(database):
        closed.append(database.path)
        close(database)

    monkeypatch.setattr(Database, 'close', record)
    with pytest.raises(MissingCharacterError):
        Application.open(path, character_id=identity, log=lambda _: None)
    assert closed == [path]
    created = Application.open(path, new=True, character_id=identity,
                               class_id='mage', log=lambda _: None)
    assert created.state.character_id == identity
    assert created.close()
    loaded = Application.open(path, character_id=identity, log=lambda _: None)
    assert loaded.state.class_id == 'mage'
    assert loaded.close()


def test_character_summaries_are_detached_read_only_and_keep_duplicate_identity(repository):
    first = replace(character('相同'), gold=100)
    second = replace(character('相同'), gold=9000)
    for state in (first, second):
        repository.save(state)
    before = dump(repository.database)
    timestamps = dict(repository._loaded_timestamps)
    checkpoint, history = repository._committed_runs, repository._validated_history
    summaries = repository.character_summaries()
    by_id = {summary.character_id: summary for summary in summaries}
    for state in (first, second):
        summary = by_id[state.character_id]
        assert (summary.name, summary.class_id, summary.level, summary.created_at,
                summary.last_played_at, summary.gold) == (
                state.name, state.class_id, state.level, state.created_at,
                state.last_played_at, state.gold)
        with pytest.raises(FrozenInstanceError):
            summary.gold = 0
    assert repository.characters() == tuple((entry.character_id, entry.name, entry.class_id, entry.level)
                                            for entry in summaries)
    assert dump(repository.database) == before
    assert repository._loaded_timestamps == timestamps
    assert repository._committed_runs is checkpoint
    assert repository._validated_history is history
    assert repository.load().character_id == second.character_id


def test_deleted_session_halts_updates_and_never_retries_or_claims_save_success(tmp_path, monkeypatch):
    path = tmp_path / 'save.db'
    app = Application.open(path, log=lambda _: None)
    database = Database(path, lambda _: None)
    attempts = []
    save = app.repository.save

    def record(state, **kwargs):
        attempts.append(state.character_id)
        return save(state, **kwargs)

    monkeypatch.setattr(app.repository, 'save', record)
    try:
        app.simulation._command(Move(1, 0))
        app.simulation.commands.submit(EnterDungeon(123))
        SaveRepository(database).delete_character(app.state.character_id)
        assert not app.save()
        assert app.invalidated and app.invalidation_reason
        assert app.simulation.halted
        assert not app.pending_save
        assert app._retry_at == app._retry_time == 0
        assert app.simulation.commands.drain() == ()
        assert app.simulation._direction == (0, 0)
        before = app.simulation.snapshot()
        for _ in range(181):
            app.simulation.commands.submit(EnterDungeon(123))
            app.tick()
            app.flush_management()
            app.simulation.tick()
            app.simulation.flush_management()
            app.simulation._command(Move(1, 0))
        assert app.simulation.snapshot() == before
        assert not app.save(transaction=True)
        assert not app.save()
        with pytest.raises(MissingCharacterError):
            app.restart()
        assert not app.close()
        assert attempts == [app.state.character_id]
        assert SaveRepository(database).characters() == ()
    finally:
        database.close()
        app.database.close()


@pytest.mark.parametrize('boundary', ['tick', 'flush_management'])
def test_transaction_invalidation_rolls_back_and_stops_rest_of_command_batch(tmp_path, boundary):
    path = tmp_path / 'save.db'
    app = Application.open(path, log=lambda _: None)
    game = app.simulation
    game.grant_xp(240, 'isolated regression fixture')
    assert app.save()
    database = Database(path, lambda _: None)
    try:
        SaveRepository(database).delete_character(app.state.character_id)
        game.commands.submit(Move(1, 0))
        game.commands.submit(AllocateAttribute('strength'))
        game.commands.submit(AllocateAttribute('dexterity'))
        game.commands.submit(EnterDungeon(123))
        before = (game.attributes.allocations, game.player.stats.derived, game.player.x, game.player.y)
        getattr(app, boundary)()
        assert app.invalidated and game.halted and not app.pending_save
        assert (game.attributes.allocations, game.player.stats.derived, game.player.x, game.player.y) == before
        assert game.world.kind == 'town' and game.world.run == 0
        assert game.commands.drain() == ()
        assert sum(event.type == 'attributes_rejected' for event in game.events.views()) == 1
        assert SaveRepository(database).characters() == ()
    finally:
        database.close()
        app.database.close()


def test_transient_commit_failure_keeps_retry_and_recovers_without_invalidating(tmp_path, monkeypatch):
    app = Application.open(tmp_path / 'save.db', log=lambda _: None)
    clock = [100.0]
    monkeypatch.setattr('scriptfall.application.monotonic', lambda: clock[0])
    commits = []

    def fail(connection):
        commits.append('failed')
        raise SQLAlchemyError('controlled transient commit failure')

    event.listen(app.database.engine, 'commit', fail)
    try:
        app.simulation.economy.wallet.gain(7)
        app.tick()
        assert not app.invalidated and not app.simulation.halted and app.pending_save
        assert app._retry_at == app.simulation.ticks + 60
        for _ in range(59):
            app.tick()
        assert commits == ['failed']
    finally:
        event.remove(app.database.engine, 'commit', fail)
    app.tick()
    assert not app.pending_save and not app.invalidated
    assert app.repository.load().gold == 7
    assert app.close()


def test_stale_reader_failure_remains_distinct_from_permanent_deletion(tmp_path):
    path = tmp_path / 'save.db'
    current = Application.open(path, log=lambda _: None)
    stale = Application.open(path, log=lambda _: None)
    try:
        current.simulation.economy.wallet.gain(100)
        assert current.save()
        stale.simulation.economy.wallet.gain(7)
        assert not stale.save()
        assert stale.pending_save and not stale.invalidated and not stale.simulation.halted
        assert 'Stale reader' in stale.simulation.logs[-1]
        assert current.repository.load().gold == 100
    finally:
        current.database.close()
        stale.database.close()


def test_broken_implicit_active_selection_uses_save_recovery_not_missing_selection(repository):
    state = character('Existing')
    repository.save(state)
    with repository.database.sessions.begin() as session:
        session.get(Setting, 'active_character').value_json = '"' + str(uuid4()) + '"'
    before = dump(repository.database)
    with pytest.raises(PersistenceError, match='Active character does not exist') as caught:
        Application.open(repository.database.path, log=lambda _: None)
    assert not isinstance(caught.value, MissingCharacterError)
    assert dump(repository.database) == before
    assert repository.load(state.character_id).character_id == state.character_id
