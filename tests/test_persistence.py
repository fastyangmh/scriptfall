"""Real SQLite round trips, atomic failures, migrations and public application runs."""
from dataclasses import replace
from collections import deque
from pathlib import Path
from random import Random
import sqlite3
from uuid import uuid4
import pytest
import scriptfall
from sqlalchemy import create_engine, inspect, select, text
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from scriptfall.application import Application
from scriptfall.game.commands import EnterDungeon, EquipItem, PickupItem
from scriptfall.game.combat.effects import StatusEffect
from scriptfall.game.items.generation import generate_item
from scriptfall.game.items.models import Rarity
from scriptfall.game.items.slots import EquipmentSlot
from scriptfall.game.stats import StatModifier
from scriptfall.persistence import PersistenceError
from scriptfall.persistence.database import Database
from scriptfall.persistence import migrations
from scriptfall.persistence.mappers import RunRecord, logical_snapshot, now, restore
from scriptfall.persistence.models import Character, SchemaVersion
from scriptfall.persistence.repositories import SaveRepository
from scriptfall.scripting.runtime import ScriptRuntime

IDENTITY = '00000000-0000-4000-8000-000000000001'


def dump(path):
    with sqlite3.connect(path) as connection:
        return tuple(connection.iterdump())


def item(base='iron_sword', rarity=Rarity.RARE, seed=12):
    return generate_item(base, rarity, 12, Random(seed))


def populate(app):
    game = app.simulation
    items = (item(), item('copper_ring', Rarity.LEGENDARY, 13),
             item('copper_ring', Rarity.MAGIC, 14), item('travel_boots', Rarity.COMMON, 15))
    for entry in items:
        game.items.inventory.add(entry)
    for entry, slot in zip(items, (EquipmentSlot.WEAPON, EquipmentSlot.RING_1, EquipmentSlot.RING_2)):
        game.commands.submit(EquipItem(entry.id, slot))
        app.tick()
    # Explicit sparse positions exercise empty-slot persistence.
    boots = game.items.inventory.remove(items[3].id)
    game.items.inventory.add(boots, position=7)
    game.items.inventory.add(item('iron_sword', Rarity.MAGIC, 16), position=2)
    app.set_preferences(automation=True, show_log=True)
    assert app.save()
    return items


def test_database_initialization_foreign_keys_and_idempotence(tmp_path):
    path = tmp_path / 'nested' / 'save.db'
    logs = []
    database = Database(path, logs.append)
    with database.engine.connect() as connection:
        assert connection.exec_driver_sql('PRAGMA foreign_keys').scalar() == 1
        assert connection.scalar(select(SchemaVersion.version)) == migrations.CURRENT_VERSION
        assert set(inspect(connection).get_table_names()) == {
            'schema_version', 'characters', 'item_instances', 'item_affixes',
            'inventory_slots', 'equipment_slots', 'waypoints', 'dungeon_runs', 'settings',
            'material_balances', 'legendary_unlocks', 'build_presets', 'stash_slots'}
    assert logs == [f'[Database] Migrated schema {v} → {v+1}' for v in range(migrations.CURRENT_VERSION)]
    before = dump(path)
    database.close()
    database = Database(path, logs.append)
    assert dump(path) == before
    assert len(logs) == migrations.CURRENT_VERSION
    database.close()


def older_database(path):
    engine = create_engine(f'sqlite:///{path}')
    with engine.begin() as connection:
        SchemaVersion.__table__.create(connection)
        connection.execute(SchemaVersion.__table__.insert().values(id=1, version=1))
        migrations.version_one(connection)
        timestamp = now()
        connection.execute(migrations.Character.__table__.insert().values(id=IDENTITY, name='Old', class_id='warrior',
            created_at=timestamp, last_played_at=timestamp, seed=7, entered_runs=0, completed_runs=0))
    engine.dispose()


def test_migration_upgrades_and_preserves_old_rows(tmp_path):
    path = tmp_path / 'old.db'
    older_database(path)
    logs = []
    database = Database(path, logs.append)
    with database.engine.connect() as connection:
        assert connection.scalar(select(Character.name)) == 'Old'
        assert connection.scalar(select(SchemaVersion.version)) == migrations.CURRENT_VERSION
    assert logs == [f'[Database] Migrated schema {v} → {v+1}' for v in range(1, migrations.CURRENT_VERSION)]
    database.close()
    app = Application.open(path)
    assert app.state.character_id == IDENTITY and app.state.name == 'Old'
    assert app.waypoints == ('town',)
    app.close()


def test_migration_failure_rolls_back_ddl_and_version(tmp_path, monkeypatch):
    path = tmp_path / 'old.db'
    older_database(path)
    before = dump(path)
    def broken(connection):
        migrations.version_two(connection)
        connection.exec_driver_sql('INSERT INTO no_such_table VALUES (1)')
    monkeypatch.setattr(migrations, 'MIGRATIONS', (migrations.version_one, broken))
    with pytest.raises(PersistenceError, match='Cannot open database'):
        Database(path)
    assert dump(path) == before


@pytest.mark.parametrize('mode', ['future', 'unversioned', 'bad_file'])
def test_unsupported_database_is_never_replaced(tmp_path, mode):
    path = tmp_path / 'bad.db'
    if mode == 'bad_file':
        path.write_bytes(b'not a sqlite database')
    else:
        with sqlite3.connect(path) as connection:
            if mode == 'future':
                connection.execute('CREATE TABLE schema_version (id INTEGER, version INTEGER)')
                connection.execute('INSERT INTO schema_version VALUES (1, 999)')
            else:
                connection.execute('CREATE TABLE precious (value TEXT)')
                connection.execute("INSERT INTO precious VALUES ('retained')")
    before = path.read_bytes()
    with pytest.raises(PersistenceError):
        Database(path)
    assert path.read_bytes() == before


@pytest.mark.parametrize('class_id', ['warrior', 'ranger', 'mage'])
def test_character_create_continue_timestamps_and_identity(tmp_path, class_id):
    path = tmp_path / 'save.db'
    app = Application.open(path, class_id=class_id, seed=7)
    before = app.capture()
    assert app.close()
    app = Application.open(path)
    after = app.capture()
    assert logical_snapshot(before) == logical_snapshot(after)
    assert after.last_played_at >= before.last_played_at >= before.created_at
    assert app.simulation.class_definition.id == class_id
    app.close()


def test_exact_items_inventory_gaps_rings_stats_and_preferences_round_trip(tmp_path):
    path = tmp_path / 'save.db'
    app = Application.open(path)
    items = populate(app)
    before = app.capture()
    stats = app.simulation.player.stats.derived
    assert [position for position, _ in before.inventory] == [2, 7]
    assert app.close()
    del app
    app = Application.open(path)
    assert logical_snapshot(app.capture()) == logical_snapshot(before)
    assert app.simulation.player.stats.derived == stats
    assert app.simulation.items.equipment.items()[0][1].id == items[0].id
    assert {slot for slot, _ in app.capture().equipment} == {EquipmentSlot.WEAPON, EquipmentSlot.RING_1, EquipmentSlot.RING_2}
    assert app.preferences.automation and app.preferences.show_log
    assert app.waypoints == ('town',)
    assert any('restored' in log for log in app.simulation.logs)
    app.close()


def test_full_inventory_and_equipment_restore_capacity(tmp_path):
    app = Application.open(tmp_path / 'save.db')
    sword = item()
    app.simulation.items.inventory.add(sword)
    app.simulation.commands.submit(EquipItem(sword.id))
    app.tick()
    for index in range(30):
        app.simulation.items.inventory.add(item(rarity=Rarity.COMMON, seed=index + 100))
    state = app.capture()
    game = restore(state)
    assert game.items.inventory.full
    with pytest.raises(ValueError, match='full'):
        game.items.inventory.add(item(seed=99))
    assert game.items.equipment.items() == state.equipment
    app.close()


@pytest.mark.parametrize('rarity', list(Rarity))
def test_all_rarities_and_rolls_survive_without_generation(tmp_path, rarity, monkeypatch):
    app = Application.open(tmp_path / 'save.db')
    original = item('copper_ring', rarity)
    app.simulation.items.inventory.add(original)
    assert app.save()
    from scriptfall.game.items import generation
    monkeypatch.setattr(generation, 'generate_item', lambda *args: pytest.fail('Load must not generate items'))
    state = app.repository.load()
    assert state.inventory[0][1] == original
    assert state.inventory[0][1].id == original.id
    app.close()


def test_sql_constraints_and_cross_character_ownership(tmp_path):
    app = Application.open(tmp_path / 'save.db')
    original = item()
    app.simulation.items.inventory.add(original)
    assert app.save()
    statements = [
        "INSERT INTO inventory_slots VALUES ('missing', 1, 'missing')",
        f"INSERT INTO inventory_slots VALUES ('{app.state.character_id}', -1, '{original.id}')",
        f"INSERT INTO inventory_slots VALUES ('{app.state.character_id}', 2, '{original.id}')",
        f"INSERT INTO equipment_slots VALUES ('{app.state.character_id}', 'invalid', '{original.id}')",
        f"INSERT INTO item_affixes VALUES ('missing', 0, 'test', 1, 1)",
    ]
    for statement in statements:
        with pytest.raises(IntegrityError):
            with app.database.engine.begin() as connection:
                connection.exec_driver_sql(statement)
    # A real second character cannot reference the first character's item.
    second = replace(app.state, character_id=str(uuid4()), inventory=(), equipment=())
    app.repository.save(second)
    with pytest.raises(IntegrityError):
        with app.database.engine.begin() as connection:
            connection.exec_driver_sql(f"INSERT INTO inventory_slots VALUES ('{second.character_id}', 0, '{original.id}')")
    app.close()


def test_mid_save_failure_is_atomic_and_reports_error(tmp_path):
    path = tmp_path / 'save.db'
    app = Application.open(path)
    populate(app)
    with app.database.engine.begin() as connection:
        connection.exec_driver_sql("CREATE TRIGGER reject_affixes BEFORE INSERT ON item_affixes BEGIN SELECT RAISE(ABORT, 'forced halfway failure'); END")
    before = dump(path)
    app.simulation.items.inventory.add(item(seed=999))
    assert not app.save()
    assert 'forced halfway failure' in app.simulation.logs[-1]
    assert dump(path) == before
    assert app.repository.load().inventory == app.state.inventory
    app.database.close()


@pytest.mark.parametrize(('sql', 'message'), [
    ("UPDATE item_instances SET base_id='old_sword'", 'Missing base item definition'),
    ("UPDATE item_affixes SET definition_id='old_affix'", 'Missing affix definition'),
    ("UPDATE item_affixes SET value=999999", 'Invalid roll'),
    ("UPDATE item_affixes SET position=99 WHERE position=0", 'affix ordering'),
    ("UPDATE item_instances SET rarity='Unknown'", 'Invalid saved item'),
    ("UPDATE characters SET class_id='removed_class'", 'class/name'),
    ("UPDATE settings SET value_json='\"yes\"' WHERE key='automation'", 'preferences'),
    ("DELETE FROM inventory_slots", 'missing ownership'),
    ("UPDATE inventory_slots SET position=99", 'positions'),
    ("UPDATE inventory_slots SET item_id='missing_item'", 'Ownership references missing or foreign item'),
    ("UPDATE settings SET value_json='not JSON' WHERE key='show_log'", 'Cannot load save'),
])
def test_corruption_fails_clearly_without_partial_load_or_changes(tmp_path, sql, message):
    path = tmp_path / 'save.db'
    app = Application.open(path)
    app.simulation.items.inventory.add(item())
    assert app.save()
    app.database.close()
    with sqlite3.connect(path) as connection:
        connection.execute(sql)
    before = dump(path)
    with pytest.raises(PersistenceError, match=message):
        Application.open(path)
    assert dump(path) == before


@pytest.mark.parametrize('operation', ['characters', 'check_all'])
def test_missing_character_column_preserves_save_and_uses_repository_error(tmp_path, operation):
    path = tmp_path / 'damaged.db'
    app = Application.open(path, log=lambda _: None)
    assert app.close()
    with sqlite3.connect(path) as connection:
        connection.execute('ALTER TABLE characters DROP COLUMN name')
    before = path.read_bytes()
    database = Database(path, log=lambda _: None)
    try:
        with pytest.raises(PersistenceError, match='Cannot list saved characters') as caught:
            getattr(SaveRepository(database), operation)()
        assert isinstance(caught.value.__cause__, SQLAlchemyError)
    finally:
        database.close()
    assert path.read_bytes() == before


@pytest.mark.parametrize('column', ['boss_defeated', 'returned_to_town'])
@pytest.mark.parametrize('stored', [2, 7, -1, .5, 'true'])
def test_invalid_raw_history_boolean_is_not_normalized_before_validation(tmp_path, column, stored):
    path = tmp_path / 'flags.db'
    app = Application.open(path, log=lambda _: None)
    stamp = app.state.created_at
    run = RunRecord(str(uuid4()), 1, 123, 'warrior', stamp, stamp, True, True, level_at_completion=1)
    app.repository.save(replace(app.capture(), entered_runs=1, completed_runs=1, runs=(run,)))
    app.database.close()
    with sqlite3.connect(path) as connection:
        connection.execute(f'UPDATE dungeon_runs SET {column}=?', (stored,))
        assert connection.execute(f'SELECT {column} FROM dungeon_runs').fetchone()[0] == stored
    before = path.read_bytes()
    with pytest.raises(PersistenceError, match='Invalid stored dungeon history flags'):
        Application.open(path, log=lambda _: None)
    assert path.read_bytes() == before


@pytest.mark.parametrize(('boss', 'returned'), [(False, False), (True, False), (True, True)])
def test_valid_raw_history_booleans_reload_exactly(tmp_path, boss, returned):
    app = Application.open(tmp_path / 'flags.db', log=lambda _: None)
    stamp = app.state.created_at
    run = RunRecord(str(uuid4()), 1, 123, 'warrior', stamp, stamp if returned else None,
                    boss, returned, level_at_completion=1 if returned else None)
    app.repository.save(replace(app.capture(), entered_runs=1, completed_runs=int(returned), runs=(run,)))
    app.database.close()
    restored = Application.open(tmp_path / 'flags.db', log=lambda _: None)
    assert restored.state.runs == (run,)
    assert restored.state.runs[0].boss_defeated is boss
    assert restored.state.runs[0].returned_to_town is returned
    assert restored.close()


def test_duplicate_ownership_and_incompatible_equipment_are_rejected(tmp_path):
    app = Application.open(tmp_path / 'save.db')
    original = item()
    app.simulation.items.inventory.add(original)
    assert app.save()
    with app.database.engine.begin() as connection:
        connection.exec_driver_sql(f"INSERT INTO equipment_slots VALUES ('{app.state.character_id}', 'weapon', '{original.id}')")
    with pytest.raises(PersistenceError, match='Duplicate item ownership'):
        app.repository.load()
    with app.database.engine.begin() as connection:
        connection.exec_driver_sql('DELETE FROM inventory_slots')
        connection.exec_driver_sql("UPDATE equipment_slots SET slot='helmet'")
    with pytest.raises(PersistenceError, match='Incompatible equipped item'):
        app.repository.load()
    app.database.close()


def test_active_dungeon_reload_discards_transients_and_preserves_build(tmp_path):
    path = tmp_path / 'save.db'
    app = Application.open(path, seed=123)
    populate(app)
    app.simulation.commands.submit(EnterDungeon(123))
    app.tick()
    app.simulation.player.effects.append(StatusEffect('test_power', 12, 0, 12, 1, (StatModifier('attack_power', flat=10),)))
    app.simulation.sync_effect_stats()
    permanent = app.simulation.items.equipment.modifiers()
    before = app.capture()
    assert app.close()
    del app
    app = Application.open(path)
    game = app.simulation
    assert game.world.kind == 'town' and game.world.layout is None
    assert all(e.monster_id == "training_dummy" for e in game.enemies) and not game.player.effects and not game.items.ground
    assert not game.navigator.routes and not game.ai.brains and game.commands.drain() == ()
    assert game.player.stats.effect_modifiers == ()
    assert game.player.stats.equipment_modifiers == permanent
    assert game.player.hp == game.player.max_hp
    assert logical_snapshot(app.capture()) == logical_snapshot(before)
    assert len(app.runs) == 1 and not app.runs[0].returned_to_town
    assert game.world.run == 1
    app.close()


def test_autosave_is_conservative_and_tracks_settings(tmp_path, monkeypatch):
    app = Application.open(tmp_path / 'save.db')
    saves = []
    real = app.repository.save
    def record(state, **kwargs):
        saves.append(state)
        real(state, **kwargs)
    monkeypatch.setattr(app.repository, 'save', record)
    for _ in range(120):
        app.tick()
    assert not saves
    original = item()
    app.simulation.items.place(original, (app.simulation.player.x, app.simulation.player.y))
    app.simulation.commands.submit(PickupItem(original.id))
    app.tick()
    assert len(saves) == 1
    app.simulation.commands.submit(EquipItem(original.id))
    app.tick()
    assert len(saves) == 2
    app.set_preferences(automation=True)
    assert len(saves) == 3
    assert app.repository.load().preferences.automation
    app.close()
    assert len(saves) == 4


def test_new_character_keeps_previous_rows_and_class_mismatch_is_safe(tmp_path):
    path = tmp_path / 'save.db'
    app = Application.open(path, class_id='warrior')
    first = app.state.character_id
    original = item()
    app.simulation.items.inventory.add(original)
    app.close()
    before = dump(path)
    with pytest.raises(PersistenceError, match='use --new'):
        Application.open(path, class_id='mage')
    assert dump(path) == before
    app = Application.open(path, new=True, class_id='mage')
    assert app.state.character_id != first
    with app.database.sessions() as session:
        assert set(session.scalars(select(Character.class_id))) == {'warrior', 'mage'}
        assert session.execute(text('SELECT character_id FROM item_instances WHERE id = :id'), {'id': original.id}).scalar() == first
    assert app.capture().inventory == ()
    app.close()


def test_character_and_run_namespace_prevents_item_id_reuse(tmp_path):
    path = tmp_path / 'save.db'
    app = Application.open(path, seed=123)
    app.simulation.commands.submit(EnterDungeon(123))
    app.tick()
    first = generate_item('iron_sword', Rarity.RARE, 12, app.simulation.items.rng)
    app.simulation.items.inventory.add(first)
    app.close()
    app = Application.open(path)
    app.simulation.commands.submit(EnterDungeon(123))
    app.tick()
    second = generate_item('iron_sword', Rarity.RARE, 12, app.simulation.items.rng)
    assert first.id != second.id
    app.close()
    app = Application.open(path, new=True, seed=123)
    app.simulation.commands.submit(EnterDungeon(123))
    app.tick()
    third = generate_item('iron_sword', Rarity.RARE, 12, app.simulation.items.rng)
    assert third.id not in {first.id, second.id}
    app.close()


def drive(app, runtime, max_ticks=30000, observe=None):
    game = app.simulation
    initial = game.world.completed_runs
    for _ in range(max_ticks):
        if game.ticks % 6 == 0:
            runtime.update()
        app.tick()
        if observe is not None:
            observe()
        if game.world.completed_runs > initial:
            return
        if game.player.hp <= 0:
            pytest.fail('Public dungeon script died')
    pytest.fail('Public dungeon script did not complete')


def test_public_dungeon_save_destroy_load_and_next_dungeon(tmp_path):
    path = tmp_path / 'full.db'
    app = Application.open(path, new=True, class_id='warrior', seed=7, character_id=IDENTITY)
    app.simulation.logs = deque(maxlen=10000)
    app.simulation.items.log = app.simulation.logs.append
    scriptfall.bind(app.simulation)
    runtime = ScriptRuntime(Path('scripts/player.py'), app.simulation.logs.append)
    dropped, picked_up, equipped = {}, set(), set()
    previous_power = scriptfall.player.stats.attack_power
    def observe():
        nonlocal previous_power
        view = app.simulation.snapshot()
        for entry in view.ground_items:
            if entry.rarity == Rarity.RARE and entry.slot == EquipmentSlot.WEAPON:
                dropped[entry.id] = entry
        picked_up.update(entry.id for entry in view.inventory if entry.id in dropped)
        power = view.stats.attack_power
        for slot_view in view.equipment:
            entry = slot_view.item
            if entry and entry.id in picked_up and power > previous_power:
                equipped.add(entry.id)
        previous_power = power
    drive(app, runtime, observe=observe)
    saved = app.capture()
    assert saved.completed_runs == 1 and saved.runs[0].returned_to_town and saved.runs[0].boss_defeated
    rare_weapon = next(entry for slot, entry in saved.equipment if slot == EquipmentSlot.WEAPON)
    assert rare_weapon.id in equipped and rare_weapon.rarity == Rarity.RARE
    assert any('dropped Rare' in log for log in app.simulation.logs)
    original_view = dropped[rare_weapon.id]
    assert [(a.definition_id, a.tier, a.value) for a in rare_weapon.affixes] == [
        (a.id, a.tier, a.value) for a in original_view.affixes]
    stats = app.simulation.player.stats.derived
    assert stats.attack_power > 15
    assert app.close()
    del runtime, app
    app = Application.open(path)
    assert logical_snapshot(app.capture()) == logical_snapshot(saved)
    assert app.simulation.player.stats.derived == stats
    assert app.simulation.world.kind == 'town'
    scriptfall.bind(app.simulation)
    runtime = ScriptRuntime(Path('scripts/player.py'), app.simulation.logs.append)
    scriptfall.world.enter_dungeon(seed=123)
    app.tick()
    drive(app, runtime)
    assert app.simulation.world.completed_runs == 2
    assert app.close()
    app = Application.open(path)
    assert len(app.runs) == 2 and all(r.returned_to_town for r in app.runs)
    assert app.simulation.world.completed_runs == 2
    app.close()
