"""Independent-session preferences preserve explicit intent through character saves."""
from dataclasses import replace

import pytest
from sqlalchemy import event
from sqlalchemy.exc import SQLAlchemyError

from scriptfall.application import Application
from scriptfall.game.commands import SaveBuildPreset
from scriptfall.persistence import PersistenceError
from scriptfall.persistence.database import Database
from scriptfall.persistence.mappers import Preferences, logical_snapshot
from scriptfall.persistence.repositories import SaveRepository


def read_committed(path, character_id=None):
    """Inspect a separate connection before close or another tick can mask a loss."""
    database = Database(path, log=lambda _: None)
    try:
        repository = SaveRepository(database)
        return repository.load(character_id) if character_id else repository.preferences()
    finally:
        database.close()


def two_characters(tmp_path):
    path = tmp_path / 'preferences.db'
    first = Application.open(path, name='First', log=lambda _: None)
    second = Application.open(path, new=True, name='Second', class_id='ranger', log=lambda _: None)
    assert first.state.character_id != second.state.character_id
    return path, first, second


@pytest.mark.parametrize('lifecycle', ('new', 'restarted', 'reopened'))
@pytest.mark.parametrize('boundary', ('xp', 'transaction', 'save', 'close'))
def test_character_save_preserves_another_sessions_global_preferences(tmp_path, lifecycle, boundary):
    path, first, second = two_characters(tmp_path)
    try:
        if lifecycle == 'restarted':
            second.restart()
        elif lifecycle == 'reopened':
            identity = second.state.character_id
            second.database.close()
            second = Application.open(path, character_id=identity, log=lambda _: None)
        first.set_preferences(presentation=replace(first.preferences, master_volume=.25,
                                                  auto_loot=True, loot_show_common=False))
        expected = read_committed(path)
        assert expected.master_volume == .25 and expected.auto_loot and not expected.loot_show_common
        second_before = read_committed(path, second.state.character_id)
        if boundary == 'xp':
            second.simulation.grant_xp(1, 'ordinary reward')
            second.tick()
        elif boundary == 'transaction':
            second.simulation.commands.submit(SaveBuildPreset('Independent build'))
            second.flush_management()
            assert any(fact.type == 'preset_changed' for fact in second.simulation.events.views())
        elif boundary == 'save':
            assert second.save()
        else:
            assert second.close()
        assert read_committed(path) == expected
        durable = read_committed(path, second.state.character_id)
        assert durable.character_id == second_before.character_id
        assert durable.experience == second_before.experience + (boundary == 'xp')
        assert len(durable.build_presets) == len(second_before.build_presets) + (boundary == 'transaction')
        assert not second.pending_save
        # Another session's preferences are merged durably, not pushed into an
        # already running host's display, audio or simulation configuration.
        assert second.preferences.master_volume == Preferences().master_volume
        assert not second.simulation.auto_loot_enabled
    finally:
        first.database.close()
        second.database.close()


def test_explicit_changes_to_different_fields_merge_and_survive_restart(tmp_path):
    path, first, second = two_characters(tmp_path)
    try:
        first.set_preferences(presentation=replace(first.preferences, master_volume=.25))
        second.set_preferences(presentation=replace(second.preferences, effects_volume=.2))
        merged = replace(Preferences(), master_volume=.25, effects_volume=.2)
        assert read_committed(path) == merged
        first.set_preferences(editor_visible=True)
        merged = replace(merged, editor_visible=True)
        assert read_committed(path) == merged
        first.restart()
        second.restart()
        assert read_committed(path) == merged
        first_id, second_id = first.state.character_id, second.state.character_id
        first.database.close()
        second.database.close()
        first = Application.open(path, character_id=first_id, log=lambda _: None)
        second = Application.open(path, character_id=second_id, log=lambda _: None)
        assert first.preferences == second.preferences == merged
    finally:
        first.database.close()
        second.database.close()


def test_explicit_same_local_boolean_value_overrides_a_remote_change(tmp_path):
    path, first, second = two_characters(tmp_path)
    try:
        assert not second.preferences.show_log
        first.set_preferences(show_log=True)
        assert read_committed(path).show_log
        second.set_preferences(show_log=False)
        assert not read_committed(path).show_log
        # The older local setting in First cannot reclaim the preference on close.
        assert first.close()
        assert not read_committed(path).show_log
    finally:
        first.database.close()
        second.database.close()


def test_failed_preference_save_retries_latest_explicit_values_only(tmp_path):
    path, first, second = two_characters(tmp_path)
    attempts = []

    def fail(connection):
        attempts.append('commit')
        raise SQLAlchemyError('injected preference commit failure')

    try:
        before = read_committed(path, second.state.character_id)
        event.listen(second.database.engine, 'commit', fail)
        try:
            second.set_preferences(presentation=replace(second.preferences, effects_volume=.2))
            second.set_preferences(presentation=replace(second.preferences, effects_volume=.3),
                                   show_log=True)
            assert attempts == ['commit', 'commit']
            assert second.pending_save
            assert logical_snapshot(read_committed(path, second.state.character_id)) == logical_snapshot(before)
        finally:
            event.remove(second.database.engine, 'commit', fail)
        first.set_preferences(presentation=replace(first.preferences, master_volume=.25))
        second.simulation.grant_xp(1, 'ordinary reward before retry')
        assert second.save()
        expected = replace(Preferences(), master_volume=.25, effects_volume=.3, show_log=True)
        assert read_committed(path) == expected
        assert read_committed(path, second.state.character_id).experience == before.experience + 1
        assert not second.pending_save
        # A successful settings commit acknowledges its write set once.
        first.set_preferences(presentation=replace(first.preferences, effects_volume=.4))
        assert second.save()
        assert read_committed(path) == replace(expected, effects_volume=.4)
    finally:
        first.database.close()
        second.database.close()


def test_creation_keeps_global_preferences_changed_after_its_initial_read(tmp_path, monkeypatch):
    path = tmp_path / 'creation.db'
    first = Application.open(path, name='First', log=lambda _: None)
    preferences = SaveRepository.preferences
    captured = []

    def changed_after_read(repository):
        result = preferences(repository)
        captured.append(result)
        first.set_preferences(presentation=replace(first.preferences, master_volume=.25))
        return result

    monkeypatch.setattr(SaveRepository, 'preferences', changed_after_read)
    try:
        second = Application.open(path, new=True, name='Second', log=lambda _: None)
        try:
            monkeypatch.setattr(SaveRepository, 'preferences', preferences)
            assert captured and captured[0].master_volume == .7
            assert read_committed(path).master_volume == .25
            assert second.state.character_id != first.state.character_id
        finally:
            second.database.close()
    finally:
        first.database.close()


def test_presentation_intent_can_reaffirm_a_same_local_value_without_overwriting_other_fields(tmp_path):
    path, first, second = two_characters(tmp_path)
    try:
        first.set_preferences(presentation=replace(first.preferences, screen_shake=False,
                                                  effects_volume=.2))
        assert second.preferences.screen_shake
        second.set_preferences(presentation=second.preferences, preference_fields=('screen_shake',))
        assert read_committed(path) == replace(Preferences(), effects_volume=.2)
        assert first.save()
        assert read_committed(path) == replace(Preferences(), effects_volume=.2)
    finally:
        first.database.close()
        second.database.close()


def test_title_preference_write_selection_preserves_untouched_globals(tmp_path):
    database = Database(tmp_path / 'title.db', log=lambda _: None)
    try:
        repository = SaveRepository(database)
        local = repository.preferences()
        other = SaveRepository(database)
        other.save_preferences(replace(local, master_volume=.25, screen_shake=False))
        repository.save_preferences(local, preference_fields=('screen_shake',))
        assert read_committed(database.path) == replace(local, master_volume=.25)
        assert repository.characters() == ()
        # Omitting the selection keeps the repository's explicit full-write API.
        repository.save_preferences(local)
        assert read_committed(database.path) == local
    finally:
        database.close()


@pytest.mark.parametrize('selected', (('missing',), ('active_character',), ([],), 7))
def test_invalid_preference_intent_cannot_mutate_local_or_durable_state(tmp_path, selected):
    app = Application.open(tmp_path / 'invalid-intent.db', log=lambda _: None)
    try:
        before = app.preferences
        durable = read_committed(app.database.path, app.state.character_id)
        with pytest.raises(PersistenceError, match='preference field'):
            app.set_preferences(show_log=True, preference_fields=selected)
        assert app.preferences == before and not app.pending_save
        assert logical_snapshot(read_committed(app.database.path, app.state.character_id)) == logical_snapshot(durable)
        with pytest.raises(PersistenceError, match='preference field'):
            app.repository.save_preferences(replace(before, show_log=True), preference_fields=selected)
        assert read_committed(app.database.path) == before
    finally:
        app.database.close()


def test_invalid_preference_value_cannot_poison_later_character_saves(tmp_path):
    app = Application.open(tmp_path / 'invalid-volume.db', log=lambda _: None)
    try:
        original = app.preferences
        invalid = replace(original, auto_loot=True, master_volume=2)
        with pytest.raises(PersistenceError, match='audio volume'):
            app.set_preferences(presentation=invalid)
        assert app.preferences == original and not app.pending_save
        assert app.simulation.auto_loot_enabled == original.auto_loot

        app.simulation.economy.wallet.gain(17)
        assert app.save()
        saved = app.repository.load()
        assert saved.gold == 17 and saved.preferences == original
    finally:
        app.database.close()
