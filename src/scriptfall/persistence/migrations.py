"""Ordered, transactional SQLite schema upgrades; no destructive recreation."""
from sqlalchemy import Connection, inspect, select
import json
from scriptfall.persistence import PersistenceError
from scriptfall.persistence.schema_v2 import (SchemaVersion, Character, Item, Affix,
    InventorySlot, EquipmentSlotRow, Waypoint, DungeonRun, Setting)


def version_one(connection: Connection) -> None:
    for model in (Character, Item, Affix, InventorySlot, EquipmentSlotRow):
        model.__table__.create(connection)


def version_two(connection: Connection) -> None:
    for model in (Waypoint, DungeonRun, Setting):
        model.__table__.create(connection)
    characters = list(connection.scalars(select(Character.id).order_by(Character.created_at, Character.id)))
    for character_id in characters:
        connection.execute(Waypoint.__table__.insert().values(character_id=character_id, waypoint_id='town'))
    if characters:
        connection.execute(Setting.__table__.insert().values(key='active_character', value_json=json.dumps(characters[0])))


def version_three(connection: Connection) -> None:
    connection.exec_driver_sql('ALTER TABLE characters ADD COLUMN level INTEGER NOT NULL DEFAULT 1 CHECK(level BETWEEN 1 AND 20)')
    connection.exec_driver_sql('ALTER TABLE characters ADD COLUMN experience INTEGER NOT NULL DEFAULT 0 CHECK(experience >= 0)')
    connection.exec_driver_sql('ALTER TABLE dungeon_runs ADD COLUMN tier INTEGER NOT NULL DEFAULT 1 CHECK(tier BETWEEN 1 AND 5)')
    connection.exec_driver_sql('ALTER TABLE dungeon_runs ADD COLUMN level_at_start INTEGER NOT NULL DEFAULT 1 CHECK(level_at_start BETWEEN 1 AND 20)')
    connection.exec_driver_sql('ALTER TABLE dungeon_runs ADD COLUMN level_at_completion INTEGER CHECK(level_at_completion BETWEEN 1 AND 20)')
    connection.exec_driver_sql('ALTER TABLE dungeon_runs ADD COLUMN failed BOOLEAN NOT NULL DEFAULT 0 CHECK(failed IN (0,1))')


def version_four(connection: Connection) -> None:
    connection.exec_driver_sql('ALTER TABLE item_instances ADD COLUMN legendary_power_id VARCHAR')
    # SQLite cannot alter the tier CHECK. This table has no inbound foreign keys;
    # copy every history column in the same transactional upgrade.
    connection.exec_driver_sql('''CREATE TABLE dungeon_runs_v4 (
        id VARCHAR(36) PRIMARY KEY, character_id VARCHAR(36) NOT NULL
        REFERENCES characters(id) ON DELETE CASCADE,
        run_number INTEGER NOT NULL CHECK(run_number >= 1), seed INTEGER NOT NULL,
        class_id VARCHAR NOT NULL, started_at VARCHAR NOT NULL, completed_at VARCHAR,
        boss_defeated BOOLEAN NOT NULL, returned_to_town BOOLEAN NOT NULL,
        tier INTEGER NOT NULL DEFAULT 1 CHECK(tier BETWEEN 1 AND 7),
        level_at_start INTEGER NOT NULL DEFAULT 1 CHECK(level_at_start BETWEEN 1 AND 20),
        level_at_completion INTEGER CHECK(level_at_completion BETWEEN 1 AND 20),
        failed BOOLEAN NOT NULL DEFAULT 0 CHECK(failed IN (0,1)),
        theme VARCHAR NOT NULL DEFAULT 'ashen_catacombs',
        UNIQUE(character_id, run_number))''')
    connection.exec_driver_sql('''INSERT INTO dungeon_runs_v4
        (id, character_id, run_number, seed, class_id, started_at, completed_at,
         boss_defeated, returned_to_town, tier, level_at_start, level_at_completion, failed)
        SELECT id, character_id, run_number, seed, class_id, started_at, completed_at,
         boss_defeated, returned_to_town, tier, level_at_start, level_at_completion, failed
        FROM dungeon_runs''')
    connection.exec_driver_sql('DROP TABLE dungeon_runs')
    connection.exec_driver_sql('ALTER TABLE dungeon_runs_v4 RENAME TO dungeon_runs')


def version_five(connection: Connection) -> None:
    from scriptfall.persistence.models import MaterialBalance, LegendaryUnlock
    connection.exec_driver_sql('ALTER TABLE characters ADD COLUMN crafting_sequence INTEGER NOT NULL DEFAULT 0 CHECK(crafting_sequence >= 0)')
    connection.exec_driver_sql('ALTER TABLE item_instances ADD COLUMN reroll_slot INTEGER CHECK(reroll_slot >= 0)')
    connection.exec_driver_sql('ALTER TABLE item_instances ADD COLUMN reroll_count INTEGER NOT NULL DEFAULT 0 CHECK(reroll_count >= 0)')
    connection.exec_driver_sql('ALTER TABLE item_instances ADD COLUMN power_changed BOOLEAN NOT NULL DEFAULT 0 CHECK(power_changed IN (0,1))')
    connection.exec_driver_sql('ALTER TABLE dungeon_runs ADD COLUMN challenge INTEGER NOT NULL DEFAULT 0 CHECK(challenge BETWEEN 0 AND 10)')
    MaterialBalance.__table__.create(connection)
    LegendaryUnlock.__table__.create(connection)


def version_six(connection: Connection) -> None:
    connection.exec_driver_sql('ALTER TABLE characters ADD COLUMN skill_build_json VARCHAR')
    # NULL is the explicit schema-5 migration marker; initialize only build data.
    from scriptfall.game.classes import CLASSES
    from scriptfall.game.progression import SKILL_POINTS_PER_LEVEL
    for row in connection.exec_driver_sql('SELECT id, class_id, level FROM characters').all():
        if row.class_id not in CLASSES:
            raise PersistenceError('Cannot migrate unknown character class')
        skills = CLASSES[row.class_id].skills
        build = {'points': SKILL_POINTS_PER_LEVEL * row.level, 'ranks': dict.fromkeys(skills, 1), 'slots': list(skills)}
        connection.exec_driver_sql('UPDATE characters SET skill_build_json=? WHERE id=?',
                                  (json.dumps(build, sort_keys=True), row.id))


def version_seven(connection: Connection) -> None:
    connection.exec_driver_sql('ALTER TABLE characters ADD COLUMN gold INTEGER NOT NULL DEFAULT 0 CHECK(gold >= 0)')
    connection.exec_driver_sql('ALTER TABLE characters ADD COLUMN economy_sequence INTEGER NOT NULL DEFAULT 0 CHECK(economy_sequence >= 0)')


def version_eight(connection: Connection) -> None:
    connection.exec_driver_sql('ALTER TABLE item_instances ADD COLUMN enhancement_level INTEGER NOT NULL DEFAULT 0 CHECK(enhancement_level BETWEEN 0 AND 5)')
    connection.exec_driver_sql("ALTER TABLE characters ADD COLUMN consumables_json VARCHAR NOT NULL DEFAULT '{}' ")


def version_nine(connection: Connection) -> None:
    connection.exec_driver_sql('ALTER TABLE item_instances ADD COLUMN set_id VARCHAR')
    connection.exec_driver_sql('ALTER TABLE item_instances ADD COLUMN set_piece_id VARCHAR')


def version_ten(connection: Connection) -> None:
    """Widen inline progression checks without rebuilding ownership tables.

    SQLite 3.35+ supports DROP COLUMN. Renaming, copying and dropping only the
    constrained column retains parent IDs, foreign keys and every unrelated
    value. The surrounding migration transaction rolls back all DDL on failure.
    Historical migrations remain frozen; limits here describe schema 10.
    """
    for table, column, declaration in (
        ('characters', 'level', 'INTEGER NOT NULL DEFAULT 1 CHECK(level BETWEEN 1 AND 40)'),
        ('dungeon_runs', 'tier', 'INTEGER NOT NULL DEFAULT 1 CHECK(tier BETWEEN 1 AND 10)'),
        ('dungeon_runs', 'level_at_start', 'INTEGER NOT NULL DEFAULT 1 CHECK(level_at_start BETWEEN 1 AND 40)'),
        ('dungeon_runs', 'level_at_completion', 'INTEGER CHECK(level_at_completion BETWEEN 1 AND 40)'),
    ):
        previous = f'{column}_schema9'
        connection.exec_driver_sql(f'ALTER TABLE {table} RENAME COLUMN {column} TO {previous}')
        connection.exec_driver_sql(f'ALTER TABLE {table} ADD COLUMN {column} {declaration}')
        connection.exec_driver_sql(f'UPDATE {table} SET {column}={previous}')
        connection.exec_driver_sql(f'ALTER TABLE {table} DROP COLUMN {previous}')


def version_eleven(connection: Connection) -> None:
    """Preserve exact history while extending the finite Trial CHECK to 15."""
    connection.exec_driver_sql('ALTER TABLE dungeon_runs RENAME COLUMN challenge TO challenge_schema10')
    connection.exec_driver_sql('ALTER TABLE dungeon_runs ADD COLUMN challenge INTEGER NOT NULL DEFAULT 0 CHECK(challenge BETWEEN 0 AND 15)')
    connection.exec_driver_sql('UPDATE dungeon_runs SET challenge=challenge_schema10')
    connection.exec_driver_sql('ALTER TABLE dungeon_runs DROP COLUMN challenge_schema10')


def version_twelve(connection: Connection) -> None:
    connection.exec_driver_sql("ALTER TABLE characters ADD COLUMN attribute_allocations_json VARCHAR NOT NULL DEFAULT '{}'")


def version_thirteen(connection: Connection) -> None:
    connection.exec_driver_sql("""CREATE TABLE build_presets (
        id VARCHAR(36) PRIMARY KEY, character_id VARCHAR(36) NOT NULL
        REFERENCES characters(id) ON DELETE CASCADE,
        position INTEGER NOT NULL CHECK(position BETWEEN 0 AND 2),
        name VARCHAR NOT NULL, class_id VARCHAR NOT NULL, payload_json VARCHAR NOT NULL,
        UNIQUE(character_id, position))""")


def version_fourteen(connection: Connection) -> None:
    connection.exec_driver_sql("""ALTER TABLE characters ADD COLUMN paragon_json VARCHAR NOT NULL
        DEFAULT '{"level":0,"xp":0,"allocations":{"max_health":0,"armor":0,"max_resource":0,"resource_regeneration":0}}'""")


def version_fifteen(connection: Connection) -> None:
    from scriptfall.persistence.models import StashSlot
    StashSlot.__table__.create(connection)


def version_sixteen(connection: Connection) -> None:
    columns = {c["name"] for c in inspect(connection).get_columns("item_instances")}
    if "protected" not in columns:
        connection.exec_driver_sql("ALTER TABLE item_instances ADD COLUMN protected BOOLEAN NOT NULL DEFAULT 0 CHECK(protected IN (0, 1))")


def version_seventeen(connection: Connection) -> None:
    """Install the geometric loadout for each character without changing earned ranks or hotkeys."""
    from scriptfall.game.classes import CLASSES
    from scriptfall.game.gems import GemBoard
    from scriptfall.game.combat.actions import SkillBook
    from scriptfall.persistence.skill_build import read_skill_build
    # Some upgrade fixtures reopen an otherwise newer database at an earlier
    # schema version. Preserve an already initialized board in that case.
    if 'gem_board_json' not in {column['name'] for column in inspect(connection).get_columns('characters')}:
        connection.exec_driver_sql("ALTER TABLE characters ADD COLUMN gem_board_json VARCHAR NOT NULL DEFAULT ''")
    for row in connection.exec_driver_sql(
            "SELECT id, class_id, level, skill_build_json FROM characters WHERE gem_board_json='' OR gem_board_json IS NULL").all():
        try:
            starters = CLASSES[row.class_id].skills
            build = read_skill_build(row.skill_build_json)
            slots = starters[:4] if build is None else build['slots']
            board = GemBoard.from_legacy(row.class_id, slots, auto_cast=False)
            SkillBook(starters, level=row.level, class_id=row.class_id, board=board,
                      ranks=None if build is None else build['ranks'],
                      skill_points=None if build is None else build['points'])
            connection.exec_driver_sql('UPDATE characters SET gem_board_json=? WHERE id=?',
                                       (json.dumps(board.to_dict(), sort_keys=True), row.id))
        except (KeyError, TypeError, ValueError) as error:
            raise PersistenceError(f'Cannot migrate skill gems for character {row.id}: {error}') from error


MIGRATIONS = (version_one, version_two, version_three, version_four, version_five, version_six, version_seven, version_eight, version_nine, version_ten, version_eleven, version_twelve, version_thirteen, version_fourteen, version_fifteen, version_sixteen, version_seventeen)
CURRENT_VERSION = len(MIGRATIONS)


def migrate(connection: Connection, log) -> None:
    tables = set(inspect(connection).get_table_names())
    if 'schema_version' not in tables:
        if tables:
            raise PersistenceError('Database has unversioned tables; refusing to replace it')
        SchemaVersion.__table__.create(connection)
        connection.execute(SchemaVersion.__table__.insert().values(id=1, version=0))
    rows = connection.execute(select(SchemaVersion.id, SchemaVersion.version)).all()
    if len(rows) != 1 or rows[0].id != 1:
        raise PersistenceError('Invalid schema_version record')
    version = rows[0].version
    if not isinstance(version, int) or not 0 <= version <= CURRENT_VERSION:
        raise PersistenceError(f'Unsupported database schema version: {version}')
    for index in range(version, CURRENT_VERSION):
        MIGRATIONS[index](connection)
        connection.execute(SchemaVersion.__table__.update().where(SchemaVersion.id == 1).values(version=index + 1))
        log(f'[Database] Migrated schema {index} → {index + 1}')
