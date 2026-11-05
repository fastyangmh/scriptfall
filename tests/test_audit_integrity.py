"""Public scripting and transaction regressions from the comprehensive review."""
from dataclasses import replace
import sqlite3

import pytest
import scriptfall

from scriptfall.game.classes import CLASSES
from scriptfall.game.commands import CommandQueue, Move, StartTraining, UnequipSkill, command_batch
from scriptfall.game.simulation import Simulation
from scriptfall.paths import UserPaths
from scriptfall.persistence import PersistenceError
from scriptfall.persistence.database import Database
from scriptfall.persistence.repositories import SaveRepository
from scriptfall.scripting.api import PlayerAPI, WorldAPI
from scriptfall.scripting.runtime import ScriptRuntime, ScriptState


@pytest.mark.parametrize('class_id', tuple(CLASSES))
def test_learned_cooldown_remains_readable_after_unequip(class_id):
    game = Simulation(class_id, start='town')
    player = PlayerAPI(game.snapshot, game.commands.submit)
    skill_id = game.skills.slots[0]
    game.skills.cooldowns[skill_id] = 3.5
    assert player.cooldown(skill_id) == 3.5

    game.commands.submit(UnequipSkill(0))
    game.flush_management()
    assert skill_id not in player.skill_slots()
    assert player.skill_rank(skill_id) == 1
    assert player.cooldown(skill_id) == 3.5
    assert not player.skill_ready(skill_id)
    assert game.ticks == 0 and game.commands.pending() == ()

    game.tick()
    assert player.cooldown(skill_id) == pytest.approx(3.5 - 1 / 60)


@pytest.mark.parametrize('class_id', tuple(CLASSES))
def test_cooldown_still_rejects_unknown_and_unlearned_skills(class_id):
    game = Simulation(class_id, start='town')
    player = PlayerAPI(game.snapshot, game.commands.submit)
    unlearned = next(skill.id for skill in player.available_skills() if not skill.learned)
    for skill_id in ('missing-skill', unlearned):
        with pytest.raises(ValueError, match='Unknown or unlearned skill'):
            player.cooldown(skill_id)
    assert game.ticks == 0 and game.commands.pending() == ()


@pytest.mark.parametrize(('action', 'args'), (
    ('enter_dungeon', ()),
    ('enter_challenge', (1,)),
    ('exit_dungeon', ()),
    ('return_to_town', ()),
    ('start_training', ()),
))
def test_world_commands_without_a_sink_report_the_host_binding_error(action, args):
    game = Simulation(start='town')
    world = WorldAPI(game.snapshot)
    with pytest.raises(RuntimeError, match='World API has no command sink'):
        getattr(world, action)(*args)
    assert game.world.kind == 'town' and game.commands.pending() == ()


def test_training_api_only_queues_an_ordinary_command():
    game = Simulation(start='town')
    world = WorldAPI(game.snapshot, game.commands.submit)
    before = game.snapshot()
    world.start_training()
    assert game.commands.pending() == (StartTraining(),)
    assert game.snapshot() == before


def test_failed_nested_runtime_keeps_every_child_command_out_of_the_parent(tmp_path):
    game = Simulation(start='town')
    game.commands = CommandQueue(capacity=3)
    scriptfall.bind(game)
    child_path = tmp_path / 'child.py'
    child_path.write_text('from scriptfall import player\n'
                          'def update():\n'
                          '    player.move("east")\n'
                          '    player.move("west")\n', encoding='utf-8')
    child = ScriptRuntime(child_path, game.logs.append)
    parent_path = tmp_path / 'parent.py'
    parent_path.write_text('from scriptfall import player\n'
                           'def update():\n'
                           '    player.move("north")\n'
                           '    player.move("south")\n'
                           '    child.update()\n', encoding='utf-8')
    parent = ScriptRuntime(parent_path, game.logs.append)
    assert parent.reload()
    parent._module.child = child

    parent.update()
    assert child.state == ScriptState.ERROR and 'OverflowError' in child.last_error
    assert parent.state == ScriptState.RUNNING
    assert game.commands.pending() == (Move(0, -1), Move(0, 1))


@pytest.mark.parametrize('fail_parent', (False, True))
def test_nested_success_keeps_fifo_order_and_rolls_back_with_the_parent(fail_parent):
    queue = CommandQueue(capacity=4)
    queue.submit(Move(0, -1))
    try:
        with command_batch():
            queue.submit(Move(1, 0))
            with command_batch():
                queue.submit(Move(0, 1))
            queue.submit(Move(-1, 0))
            if fail_parent:
                raise ValueError('parent failed')
    except ValueError:
        assert fail_parent
    expected = (Move(0, -1),) if fail_parent else (
        Move(0, -1), Move(1, 0), Move(0, 1), Move(-1, 0))
    assert queue.pending() == expected


def test_nested_overflow_does_not_partially_merge_other_queues():
    first, second = CommandQueue(capacity=4), CommandQueue(capacity=3)
    with command_batch():
        first.submit(Move(0, -1))
        first.submit(Move(0, 1))
        with pytest.raises(OverflowError):
            with command_batch():
                first.submit(Move(1, 0))
                second.submit(Move(-1, 0))
    assert first.pending() == (Move(0, -1), Move(0, 1))
    assert second.pending() == ()


def test_nested_overflow_counts_pending_and_enclosing_commands():
    queue = CommandQueue(capacity=4)
    queue.submit(Move(0, -1))
    with command_batch():
        queue.submit(Move(1, 0))
        with command_batch():
            queue.submit(Move(0, 1))
            with pytest.raises(OverflowError):
                with command_batch():
                    queue.submit(Move(-1, 0))
                    queue.submit(Move(-1, 0))
            queue.submit(Move(1, 1))

    assert queue.pending() == (Move(0, -1), Move(1, 0), Move(0, 1), Move(1, 1))


@pytest.mark.parametrize(('key', 'value'), (
    ('automation', '"yes"'),
    ('master_volume', '2'),
    ('programming_width', '0'),
))
@pytest.mark.parametrize('operation', ('check_all', 'import'))
def test_empty_save_invalid_settings_are_rejected_before_import(tmp_path, key, value, operation):
    source = tmp_path / 'source.db'
    database = Database(source, log=lambda _: None)
    repository = SaveRepository(database)
    repository.save_preferences(repository.preferences())
    database.close()
    with sqlite3.connect(source) as connection:
        connection.execute('UPDATE settings SET value_json=? WHERE key=?', (value, key))
    before = source.read_bytes()
    destination = UserPaths(tmp_path / 'destination')

    with pytest.raises(PersistenceError):
        if operation == 'import':
            destination.import_save(source, log=lambda _: None)
        else:
            database = Database(source, log=lambda _: None)
            try:
                SaveRepository(database).check_all()
            finally:
                database.close()
    assert source.read_bytes() == before
    assert not destination.database.exists()
    assert not tuple(destination.root.glob('.save-import-*'))


@pytest.mark.parametrize('saved_preferences', (False, True))
def test_valid_empty_save_and_global_preferences_remain_importable(tmp_path, saved_preferences):
    source = tmp_path / 'source.db'
    database = Database(source, log=lambda _: None)
    repository = SaveRepository(database)
    expected = repository.preferences()
    if saved_preferences:
        expected = replace(expected, master_volume=.25, ui_scale=3,
                           control_bindings=(('evade', ('x',)),))
        repository.save_preferences(expected)
    repository.check_all()
    assert repository.characters() == ()
    database.close()
    before = source.read_bytes()
    destination = UserPaths(tmp_path / 'destination')
    assert destination.import_save(source, log=lambda _: None)
    assert source.read_bytes() == before

    database = Database(destination.database, log=lambda _: None)
    try:
        repository = SaveRepository(database)
        repository.check_all()
        assert repository.characters() == ()
        assert repository.preferences() == expected
    finally:
        database.close()
