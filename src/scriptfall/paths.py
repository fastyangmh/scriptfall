"""Read-only package resources and explicitly resolved writable player data."""
from dataclasses import dataclass
from contextlib import closing
from pathlib import Path
import os
import sqlite3
from uuid import UUID
from platformdirs import user_data_path
from scriptfall.scripting.templates import ensure_starter

PACKAGE_ROOT = Path(__file__).resolve().parent


def resource_path(*parts: str) -> Path:
    return PACKAGE_ROOT.joinpath(*parts)


@dataclass(frozen=True)
class UserPaths:
    root: Path

    @classmethod
    def resolve(cls, override: Path | None = None):
        value = override or os.environ.get('SCRIPTFALL_USER_DATA')
        return cls(Path(value).expanduser().resolve() if value else
                   user_data_path('Scriptfall', appauthor=False, roaming=False))

    @property
    def database(self):
        return self.root / 'scriptfall.db'

    @property
    def logs(self):
        return self.root / 'logs'

    def script(self, character_id: str):
        return self.root / 'scripts' / str(UUID(character_id)) / 'player.py'

    def prepare_script(self, character_id: str, legacy: Path | None = None):
        path = self.script(character_id)
        path.parent.mkdir(parents=True, exist_ok=True)
        marker = self.root / 'legacy-script-import.json'
        if legacy and legacy.is_file() and not path.exists() and not marker.exists():
            # Read first, then exclusive creation; no partial file on read failure.
            contents = legacy.read_bytes()
            import tempfile
            descriptor, name = tempfile.mkstemp(prefix='.script-import-', dir=path.parent)
            try:
                with os.fdopen(descriptor, 'wb') as destination:
                    destination.write(contents)
                    destination.flush()
                    os.fsync(destination.fileno())
                try:
                    os.link(name, path)
                except FileExistsError:
                    pass
                else:
                    import json
                    try:
                        with marker.open('x') as record:
                            record.write(json.dumps({'character':character_id,'source':str(legacy.resolve())}) + '\n')
                    except FileExistsError:
                        pass
            finally:
                Path(name).unlink(missing_ok=True)
        ensure_starter(path)
        return path

    def import_save(self, legacy: Path, log):
        """Copy SQLite coherently, validate privately, publish without replacing data."""
        if self.database.exists() or not legacy.is_file() or legacy.resolve() == self.database.resolve():
            return False
        self.root.mkdir(parents=True, exist_ok=True)
        import tempfile
        from scriptfall.persistence.database import Database
        from scriptfall.persistence.repositories import SaveRepository
        descriptor, name = tempfile.mkstemp(prefix='.save-import-', dir=self.root)
        os.close(descriptor)
        staged = Path(name)
        try:
            with closing(sqlite3.connect(legacy.resolve().as_uri() + '?mode=ro', uri=True)) as source, source:
                with closing(sqlite3.connect(staged)) as destination, destination:
                    source.backup(destination)
            database = Database(staged, log)
            try:
                SaveRepository(database).check_all()
            finally:
                database.close()
            # Hard-link is exclusive and publishes the fully validated copy atomically.
            try:
                os.link(staged, self.database)
            except FileExistsError:
                return False
            log(f'[Migration] Imported legacy save from {legacy}; original retained')
            return True
        finally:
            staged.unlink(missing_ok=True)
            staged.with_suffix(staged.suffix + '.bak').unlink(missing_ok=True)
