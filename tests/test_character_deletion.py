"""Character removal is atomic, isolated and cannot be undone by a stale session."""
from dataclasses import replace
from random import Random
import sqlite3
from uuid import uuid4

import pytest
from sqlalchemy import event, func, select
from sqlalchemy.exc import SQLAlchemyError

from scriptfall.application import Application
from scriptfall.game.items.generation import generate_item
from scriptfall.game.items.models import Rarity
from scriptfall.game.items.slots import EquipmentSlot
from scriptfall.game.presets import BuildPreset
from scriptfall.paths import UserPaths
from scriptfall.persistence import PersistenceError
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
    with pytest.raises(PersistenceError, match='Character does not exist'):
        repository.delete_character(missing)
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
    with pytest.raises(PersistenceError, match='Deleted character cannot be saved'):
        reader.save(loaded)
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
