"""B2 ownership and real transaction regressions; all saves are temporary."""
from dataclasses import replace
from random import Random
from pathlib import Path
from uuid import uuid4
import weakref

import pytest
from sqlalchemy import event
from sqlalchemy.exc import SQLAlchemyError

from scriptfall.application import Application
from scriptfall.game.combat.damage import DamageEvent
from scriptfall.game.combat.effects import StatusEffect
from scriptfall.game.combat.mechanics import Trap
from scriptfall.game.commands import EnterDungeon, ExitDungeon, Attack
from scriptfall.game.items.generation import generate_item
from scriptfall.game.items.models import Rarity
from scriptfall.game.progression import Progression
from scriptfall.game.simulation import Simulation
from scriptfall.game.skills import DamageType, SKILLS
from scriptfall.persistence.database import Database
from scriptfall.persistence.mappers import RunRecord, logical_snapshot, reconstruct_item
from scriptfall.persistence.repositories import SaveRepository


def enter(game, theme='ashen_catacombs'):
    obj = next(o for o in game.world.objects.values() if o.kind == 'entrance')
    game.player.x, game.player.y = game.world.terrain.center(obj.cell)
    game.world_actions.execute(EnterDungeon(seed=123, theme=theme))
    assert game.world.kind == 'dungeon'


def fresh(path, character_id=None):
    database = Database(path, log=lambda _: None)
    try:
        return SaveRepository(database).load(character_id)
    finally:
        database.close()


def history(app, count=100):
    stamp = app.state.created_at
    app.runs = [RunRecord(str(uuid4()), i + 1, 123 + i, 'warrior', stamp,
                           stamp, True, True, level_at_completion=1) for i in range(count)]
    app.simulation.world.run = app._observed_run = count
    app.simulation.world.completed_runs = app._observed_completed = count
    assert app.save()


def test_unchanged_immutable_history_reuses_validation_but_changed_and_loaded_runs_validate(tmp_path, monkeypatch):
    from scriptfall.persistence import mappers

    app = Application.open(tmp_path / 'save.db', log=lambda _: None)
    history(app, 5)
    checks = []
    validate_history = mappers._validate_run_history
    def check(state, **kwargs):
        checks.append(state.runs)
        validate_history(state, **kwargs)
    monkeypatch.setattr(mappers, '_validate_run_history', check)
    app.simulation.economy.wallet.gain(7)
    assert app.save() and not checks
    app.runs[-1] = replace(app.runs[-1], seed=999)
    assert app.save() and len(checks) == 1
    assert app.save() and len(checks) == 1
    loaded = app.repository.load()
    assert len(checks) == 2 and loaded.runs == tuple(app.runs) and loaded.gold == 7
    mappers.validate(loaded)  # Standalone validation always checks the complete input.
    assert len(checks) == 3
    app.database.close()


def test_changed_history_reuses_record_checks_and_load_validates_all_records(tmp_path, monkeypatch):
    from scriptfall.persistence import mappers

    app = Application.open(tmp_path / 'save.db', log=lambda _: None)
    history(app, 5)
    checked = []
    uuid = mappers.UUID
    def check(value):
        if value != app.state.character_id:
            checked.append(value)
        return uuid(value)
    monkeypatch.setattr(mappers, 'UUID', check)
    app.runs[-1] = replace(app.runs[-1], seed=777)
    assert app.save() and checked == [app.runs[-1].id]
    checked.clear()
    app.simulation.world.run = app._observed_run = 6
    app.runs.append(replace(app.runs[-1], id=str(uuid4()), number=6,
                            boss_defeated=False, returned_to_town=False,
                            completed_at=None, level_at_completion=None))
    assert app.save() and checked == [app.runs[-1].id]
    checked.clear()
    loaded = app.repository.load()
    assert checked == [run.id for run in app.runs]
    assert loaded.runs == tuple(app.runs)
    app.database.close()


@pytest.mark.parametrize('field', ['id', 'number'])
def test_changed_history_checks_duplicates_against_reused_records(tmp_path, field):
    from scriptfall.persistence import PersistenceError

    app = Application.open(tmp_path / 'save.db', log=lambda _: None)
    history(app, 3)
    original = app.state
    bad = replace(original.runs[-1], **{field: getattr(original.runs[0], field)})
    with pytest.raises(PersistenceError, match='Duplicate dungeon history'):
        app.repository.save(replace(original, runs=original.runs[:-1] + (bad,)))
    assert fresh(app.database.path).runs == original.runs
    app.database.close()


@pytest.mark.parametrize('context', ['character', 'class', 'bound', 'mutable_history'])
def test_record_validation_reuse_requires_compatible_immutable_history(tmp_path, monkeypatch, context):
    from scriptfall.persistence import mappers

    app = Application.open(tmp_path / 'save.db', log=lambda _: None)
    history(app, 3)
    state = replace(app.state, runs=app.state.runs[:-1], completed_runs=2)
    if context == 'character':
        state = replace(state, character_id=str(uuid4()))
    elif context == 'class':
        state = replace(state, class_id='ranger', skill_points=None, skill_ranks=(), skill_slots=())
    elif context == 'bound':
        state = replace(state, entered_runs=2)
    else:
        state = replace(state, runs=list(state.runs))
    checked = []
    uuid = mappers.UUID
    def check(value):
        if value != state.character_id:
            checked.append(value)
        return uuid(value)
    monkeypatch.setattr(mappers, 'UUID', check)
    if context == 'class':
        with pytest.raises(mappers.PersistenceError, match='Invalid dungeon history'):
            mappers.validate(state, _history=app.repository._validated_history)
        assert checked == [state.runs[0].id]
    else:
        mappers.validate(state, _history=app.repository._validated_history)
        assert checked == [run.id for run in state.runs]
    app.database.close()


@pytest.mark.parametrize('changes', [dict(seed=123.0), dict(number=True), dict(tier=1.0),
                                    dict(challenge=False), dict(level_at_start=True),
                                    dict(boss_defeated=1), dict(returned_to_town=1), dict(failed=0)])
def test_equal_but_new_run_record_cannot_bypass_strict_validation(tmp_path, changes):
    from scriptfall.persistence import PersistenceError

    app = Application.open(tmp_path / 'save.db', log=lambda _: None)
    history(app, 1)
    original = app.state
    bad = replace(original.runs[0], **changes)
    assert bad == original.runs[0]  # Python equality coalesces bool/int/float values.
    with pytest.raises(PersistenceError):
        app.repository.save(replace(original, runs=(bad,)))
    assert fresh(app.database.path).runs == original.runs
    app.database.close()


@pytest.mark.parametrize('changes', [dict(entered_runs=0, completed_runs=0), dict(class_id='ranger')])
def test_history_checkpoint_respects_class_and_run_counter_bounds(tmp_path, changes):
    from scriptfall.persistence import PersistenceError

    app = Application.open(tmp_path / 'save.db', log=lambda _: None)
    history(app, 1)
    original = app.state
    state = replace(original, skill_points=None, skill_ranks=(), skill_slots=(), **changes)
    with pytest.raises(PersistenceError, match='Invalid dungeon history'):
        app.repository.save(state)
    app.database.close()


@pytest.mark.parametrize('theme', ['ashen_catacombs', 'infernal_crypt'])
@pytest.mark.parametrize('boundary', ['success', 'death'])
def test_roster_cleanup_and_deduplication(theme, boundary):
    game = Simulation(start='town', progression=Progression(level=10))
    enter(game, theme)
    enemy = game.enemies[0]
    old_id = enemy.id
    retained = enemy.view()
    enemy.hp = 0
    damage = DamageEvent(0, enemy.id, DamageType.PHYSICAL, 10000, False)
    game._record_damage(damage)
    rewards = (game.progression.xp, game.progression.level, tuple(game.items.ground))
    game.observe()
    game._record_damage(damage)
    assert rewards == (game.progression.xp, game.progression.level, tuple(game.items.ground))
    assert old_id in game._processed_deaths and old_id in game._rewarded_monsters
    assert old_id in game.items._looted_monsters
    game.skills.mechanics.traps.append(Trap((enemy.x, enemy.y), SKILLS['poison_trap'], 10, 1, 30))
    enemy.effects.append(StatusEffect('poison', 30, 0, 30, 1))
    enemy_ref = weakref.ref(enemy)
    if boundary == 'success':
        portal = next(o for o in game.world.objects.values() if o.kind == 'exit')
        portal.state = 'active'  # initialized transition fixture, not progression
        game.player.x, game.player.y = game.world.terrain.center(portal.cell)
        game.world_actions.execute(ExitDungeon())
    else:
        game.commands.submit(Attack(old_id))
        game.player.hp = 0
        game.recover_from_death()
        assert not game.commands.pending()
    assert not game._processed_deaths and not game._rewarded_monsters
    assert not game.items._looted_monsters
    assert not game.skills.mechanics.traps and not game.ai.brains
    del enemy
    assert enemy_ref() is None  # no forced GC needed for discarded entity
    assert retained.id == old_id  # detached view is still usable
    enter(game, theme)
    assert min(e.id for e in game.enemies) > old_id
    game.commands.submit(Attack(old_id))  # stale intention cannot target new run
    game.tick()
    assert not game._processed_deaths and not game._rewarded_monsters
    # Explicit controlled ID reuse after the old owner has been discarded.
    enemy = game.enemies[0]
    enemy.id = old_id
    enemy.hp = 0
    game._record_damage(damage)
    assert old_id in game._processed_deaths and old_id in game._rewarded_monsters
    assert old_id in game.items._looted_monsters


def test_training_replacement_prunes_only_discarded_roster():
    game = Simulation()
    enemy = game.enemies[0]
    enemy.hp = 0
    game._record_damage(DamageEvent(0, enemy.id, DamageType.PHYSICAL, 10000, False))
    assert game._processed_deaths
    game.world.town()
    game.start_training()
    assert not game._processed_deaths and not game._rewarded_monsters
    assert not game.items._looted_monsters


@pytest.mark.parametrize('failed', [False, True])
def test_history_unchanged_append_update_and_fresh_reload(tmp_path, failed):
    path = tmp_path / 'save.db'
    app = Application.open(path, log=lambda _: None)
    history(app)
    old = tuple(app.runs)
    writes = []
    def sql(conn, cursor, statement, parameters, context, many):
        if 'dungeon_runs' in statement and statement.split()[0] in ('INSERT', 'UPDATE', 'DELETE'):
            writes.append((statement.split()[0], cursor.rowcount))
    event.listen(app.database.engine, 'after_cursor_execute', sql)
    assert app.save() and not writes
    stamp = app.state.last_played_at
    app.runs.append(RunRecord(str(uuid4()), 101, 224, 'warrior', stamp))
    app.simulation.world.run = app._observed_run = 101
    assert app.save()
    assert writes == [('INSERT', 1)]
    writes.clear()
    app.runs[-1] = replace(app.runs[-1], failed=failed, completed_at=stamp,
                           boss_defeated=not failed, returned_to_town=not failed, level_at_completion=1)
    if not failed:
        app.simulation.world.completed_runs = app._observed_completed = 101
    assert app.save()
    assert writes == [('UPDATE', 1)]
    expected = app.state
    app.database.close()
    assert fresh(path).runs == expected.runs and expected.runs[:100] == old
    reopened = Application.open(path, log=lambda _: None)
    writes.clear()
    event.listen(reopened.database.engine, 'after_cursor_execute', sql)
    assert reopened.save() and not writes  # first save after loading
    reopened.restart()
    assert not reopened.simulation._processed_deaths
    reopened.database.close()


@pytest.mark.parametrize('newer_change', [False, True])
def test_commit_failure_retains_pending_and_retry_uses_latest_state(tmp_path, newer_change):
    path = tmp_path / 'save.db'
    app = Application.open(path, log=lambda _: None)
    history(app)
    original = app.state
    history_checkpoint = app.repository._validated_history
    app.runs[-1] = replace(app.runs[-1], seed=777)
    item = generate_item('iron_sword', Rarity.RARE, 10, Random(1))
    app.simulation.items.inventory.add(item)
    before_revision = app._persisted_revision
    def fail(conn):
        raise SQLAlchemyError('injected before commit')
    event.listen(app.database.engine, 'commit', fail)
    assert not app.save()
    assert app.pending_save and app._persisted_revision == before_revision
    assert app.repository._validated_history is history_checkpoint
    assert logical_snapshot(fresh(path)) == logical_snapshot(original)
    event.remove(app.database.engine, 'commit', fail)
    if newer_change:
        app.runs[-1] = replace(app.runs[-1], seed=888)
        app.simulation.items.inventory.remove(item.id)
        app.simulation.economy.wallet.gain(17)
    assert app.save() and not app.pending_save
    persisted = fresh(path)
    assert persisted.runs[:-1] == original.runs[:-1]
    assert persisted.runs[-1].seed == (888 if newer_change else 777)
    assert persisted.gold == (17 if newer_change else 0)
    assert tuple(i for _, i in persisted.inventory) == (() if newer_change else (item,))
    app.database.close()


def test_item_changes_two_characters_and_history_replacement(tmp_path):
    path = tmp_path / 'save.db'
    first = Application.open(path, log=lambda _: None)
    history(first, 3)
    item = generate_item('iron_sword', Rarity.RARE, 10, Random(7))
    first.simulation.items.inventory.add(item)
    assert first.save()
    first_id = first.state.character_id
    second = Application.open(path, new=True, log=lambda _: None)
    history(second, 2)
    second_state = second.state
    second.database.close()
    # Modification preserves ID and rolls; exact ownership still uses the existing path.
    first.simulation.items.inventory.remove(item.id)
    modified = reconstruct_item(item.id, item.base_id, item.rarity.value,
                                item.item_level, item.affixes, enhancement_level=1)
    first.simulation.items.inventory.add(modified, position=7)
    first.runs = [replace(first.runs[1], number=1), replace(first.runs[0], number=2)]
    assert first.save()
    loaded = fresh(path, first_id)
    assert loaded.inventory == ((7, modified),)
    assert loaded.runs == tuple(sorted(first.runs, key=lambda r: r.number))
    assert logical_snapshot(fresh(path, second_state.character_id)) == logical_snapshot(second_state)
    first.simulation.items.inventory.remove(item.id)
    assert first.save() and not fresh(path, first_id).inventory
    first.database.close()


@pytest.mark.parametrize('boundary', ['success', 'death'])
def test_transition_save_failure_and_fresh_runtime(tmp_path, boundary):
    import subprocess
    import sys
    from scriptfall.scripting.runtime import ScriptRuntime
    import scriptfall
    path = tmp_path / 'save.db'
    app = Application.open(path, log=lambda _: None)
    enter(app.simulation)
    app._observe()
    assert app.save()
    game = app.simulation
    old_run = app.state.runs[0]
    def fail(conn):
        raise SQLAlchemyError('injected transition commit')
    event.listen(app.database.engine, 'commit', fail)
    if boundary == 'success':
        portal = next(o for o in game.world.objects.values() if o.kind == 'exit')
        portal.state = 'active'
        game.player.x, game.player.y = game.world.terrain.center(portal.cell)
        game.world_actions.execute(ExitDungeon())
    else:
        game.player.hp = 0
        game.recover_from_death()
    assert not app.save() and app.pending_save
    assert fresh(path).runs == (old_run,)
    event.remove(app.database.engine, 'commit', fail)
    assert app.save()
    app.restart()
    assert not app.simulation._processed_deaths and not app.simulation._rewarded_monsters
    # New callback/runtime binding after reconstruction observes the new town.
    scriptfall.bind(app.simulation)
    runtime = ScriptRuntime(Path('scripts/player.py'), app.simulation.logs.append)
    assert runtime.reload()
    runtime.stop()
    app.database.close()
    code = '''from pathlib import Path
from scriptfall.application import Application
import sys
a=Application.open(Path(sys.argv[1]), log=lambda _: None)
assert a.simulation.world.kind == 'town'
assert not a.simulation._processed_deaths and not a.simulation._rewarded_monsters
r=a.state.runs[0]
assert r.failed == (sys.argv[2] == 'death')
assert r.returned_to_town == (sys.argv[2] == 'success')
a.database.close()
'''
    subprocess.run([sys.executable, '-c', code, str(path), boundary], check=True)


def test_sublevel_xp_survives_abrupt_host_loss_without_loot(tmp_path):
    path = tmp_path / 'xp.db'
    app = Application.open(path, new=True, log=lambda _: None)
    app.simulation.grant_xp(20, 'regression reward')
    assert app.simulation.progression.level == 1
    app.tick()
    assert not app.pending_save
    # Bypass ordinary close, which would otherwise hide autosave omissions.
    app.database.close()
    assert fresh(path).experience == 20


def test_sublevel_xp_save_failure_retries_latest_reward(tmp_path):
    path = tmp_path / 'xp-retry.db'
    app = Application.open(path, new=True, log=lambda _: None)
    def fail(conn):
        raise SQLAlchemyError('injected XP commit failure')
    event.listen(app.database.engine, 'commit', fail)
    app.simulation.grant_xp(10, 'regression reward')
    app.tick()
    assert app.pending_save and fresh(path).experience == 0
    event.remove(app.database.engine, 'commit', fail)
    app.simulation.grant_xp(10, 'regression reward')
    while app.simulation.ticks < app._retry_at:
        app.tick()
    assert not app.pending_save and fresh(path).experience == 20
    app.database.close()
