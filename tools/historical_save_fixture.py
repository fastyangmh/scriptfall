"""Build isolated historical test schemas from frozen forward migrations.

Copies only shared named columns from an initialized current-schema fixture.
Never takes user saves: callers must supply their own temporary fixture paths.
"""
import sqlite3
from pathlib import Path
from sqlalchemy import create_engine
from scriptfall.persistence.migrations import MIGRATIONS
from scriptfall.persistence.schema_v2 import SchemaVersion


def historical_fixture(path, version):
    path = Path(path)
    target = path.with_name(path.stem + '-historical.db')
    engine = create_engine(f'sqlite:///{target}')
    try:
        with engine.begin() as connection:
            SchemaVersion.__table__.create(connection)
            connection.execute(SchemaVersion.__table__.insert().values(id=1, version=version))
            for migration in MIGRATIONS[:version]:
                migration(connection)
        with sqlite3.connect(target) as historical:
            historical.execute('ATTACH DATABASE ? AS current_fixture', (str(path),))
            tables = [r[0] for r in historical.execute("SELECT name FROM sqlite_master WHERE type='table' AND name!='schema_version'")]
            for table in tables:
                old_columns = [r[1] for r in historical.execute(f'PRAGMA table_info("{table}")')]
                new_columns = {r[1] for r in historical.execute(f'PRAGMA current_fixture.table_info("{table}")')}
                columns = ','.join(f'"{c}"' for c in old_columns if c in new_columns)
                historical.execute(f'DELETE FROM "{table}"')
                historical.execute(f'INSERT INTO "{table}" ({columns}) SELECT {columns} FROM current_fixture."{table}"')
    finally:
        engine.dispose()
    target.replace(path)
