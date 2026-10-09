"""SQLite engine and short-lived sessions, with real transactional DDL."""
from pathlib import Path
from contextlib import closing
import os
import sqlite3
import tempfile
from sqlalchemy import create_engine, event, URL
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import sessionmaker
from scriptfall.persistence import PersistenceError
from scriptfall.persistence.migrations import migrate
from scriptfall.persistence.migrations import CURRENT_VERSION

DEFAULT_DATABASE = Path('saves/scriptfall.db')


def preflight(path: Path, log) -> None:
    if not path.exists() or path.stat().st_size == 0:
        return
    try:
        with closing(sqlite3.connect(path.resolve().as_uri() + '?mode=ro', uri=True)) as source, source:
            if source.execute('PRAGMA quick_check').fetchall() != [('ok',)]:
                raise PersistenceError('Save integrity check failed')
            if source.execute('PRAGMA foreign_key_check').fetchone():
                raise PersistenceError('Ownership references missing or foreign item')
            tables = {r[0] for r in source.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            if 'schema_version' not in tables:
                raise PersistenceError('Save has no supported schema metadata')
            rows = source.execute('SELECT id, version FROM schema_version').fetchall()
            if len(rows) != 1 or rows[0][0] != 1 or type(rows[0][1]) is not int or not 0 <= rows[0][1] <= CURRENT_VERSION:
                raise PersistenceError('Unsupported save schema')
            if rows[0][1] < CURRENT_VERSION:
                descriptor, name = tempfile.mkstemp(prefix='.save-backup-', dir=path.parent)
                os.close(descriptor)
                try:
                    with closing(sqlite3.connect(name)) as target, target:
                        source.backup(target)
                    os.replace(name, path.with_suffix(path.suffix + '.bak'))
                    import logging
                    logging.getLogger('scriptfall.host').info('Pre-upgrade backup created: %s', path.with_suffix(path.suffix + '.bak'))
                finally:
                    Path(name).unlink(missing_ok=True)
    except sqlite3.Error as error:
        raise PersistenceError('Save is not a readable SQLite database') from error


class Database:
    def __init__(self, path: Path | str = DEFAULT_DATABASE, log=print) -> None:
        self.path = Path(path)
        self.engine = None
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            preflight(self.path, log)
            self.engine = create_engine(URL.create('sqlite', database=str(self.path)))

            @event.listens_for(self.engine, 'connect')
            def configure(dbapi_connection, _record):
                dbapi_connection.isolation_level = None
                dbapi_connection.execute('PRAGMA foreign_keys = ON')

            @event.listens_for(self.engine, 'begin')
            def begin(connection):
                connection.exec_driver_sql('BEGIN')

            messages = []
            with self.engine.begin() as connection:
                migrate(connection, messages.append)
            for message in messages:
                log(message)
            self.sessions = sessionmaker(self.engine, expire_on_commit=False)
        except (SQLAlchemyError, OSError, PersistenceError) as error:
            if self.engine is not None:
                self.engine.dispose()
            raise PersistenceError(f'Cannot open database {self.path}: {error}') from error

    def close(self) -> None:
        self.engine.dispose()
