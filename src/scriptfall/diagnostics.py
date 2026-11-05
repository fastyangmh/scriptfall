"""Bounded local diagnostics; never collect script source or upload anything."""
from contextlib import closing
import json
import logging
from logging.handlers import RotatingFileHandler
import platform
import sqlite3
import sys
from scriptfall.version import __version__


def configure_logging(paths):
    paths.logs.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger('scriptfall.host')
    logger.setLevel(logging.INFO)
    for handler in list(logger.handlers):
        handler.close()
        logger.removeHandler(handler)
    handler = RotatingFileHandler(paths.logs / 'scriptfall.log', maxBytes=1_048_576,
                                 backupCount=2, encoding='utf-8')
    handler.setFormatter(logging.Formatter('%(asctime)s %(levelname)s %(message)s'))
    logger.addHandler(handler)
    logger.propagate = False
    logger.info('Scriptfall %s; %s; Python %s', __version__, platform.platform(), sys.version.split()[0])
    return logger


def log_crash(logger, error):
    # Traceback frames only: exception formatting could include user script lines.
    import traceback
    frames = traceback.extract_tb(error.__traceback__)
    details = '\n'.join(f'{f.filename}:{f.lineno} in {f.name}' for f in frames)
    logger.error('Host failure: Scriptfall %s; %s; Python %s\n%s: %s\n%s',
        __version__, platform.platform(), sys.version.split()[0],
        type(error).__name__, str(error)[:4096], details[-16384:])


def _saved_character_name(database):
    try:
        setting = database.execute("SELECT value_json FROM settings WHERE key='active_character'").fetchone()
        if setting is None:
            return 'none'
        character_id = json.loads(setting[0])
        if not isinstance(character_id, str):
            return 'unavailable'
        character = database.execute('SELECT name FROM characters WHERE id=?', (character_id,)).fetchone()
        return character[0] if character else 'unavailable'
    except (sqlite3.Error, ValueError, TypeError, RecursionError):
        return 'unavailable'


def _saved_details(path):
    try:
        with closing(sqlite3.connect(path.resolve().as_uri() + '?mode=ro', uri=True)) as database:
            try:
                schema = database.execute('SELECT version FROM schema_version WHERE id=1').fetchone()
            except sqlite3.Error:
                schema = None
            return (schema[0] if schema else 'unavailable'), _saved_character_name(database)
    except sqlite3.Error:
        return 'unavailable', 'unavailable'


def diagnostics(paths, application=None, *, renderer='uninitialized', audio=False, database_path=None):
    from scriptfall import api_version
    from scriptfall.persistence.migrations import CURRENT_VERSION
    schema = CURRENT_VERSION
    character = application.state.name if application else 'none'
    path = database_path or paths.database
    if not application and path.is_file():
        schema, character = _saved_details(path)
    return '\n'.join((f'Scriptfall {__version__}', f'API {api_version}',
        f'Save schema {schema}', f'User data: {paths.root}',
        f'Character: {character}',
        f'Platform: {platform.system()} {platform.machine()}',
        f'Renderer: {renderer}', f'Audio: {"enabled" if audio else "disabled"}'))
