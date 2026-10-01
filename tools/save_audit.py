"""Audit real historical saves through temporary copies; sources are read-only."""
import argparse
import hashlib
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from scriptfall.persistence.database import Database
from scriptfall.persistence.repositories import SaveRepository
from scriptfall.persistence.mappers import restore
from tools.build_migration_smoke import audit, quote
from scriptfall.persistence.migrations import CURRENT_VERSION


def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def copied_audit(source):
    original=digest(source)
    scripts={p:digest(p) for p in (source.parent/'scripts').rglob('*.py')}
    with sqlite3.connect(source.resolve().as_uri()+'?mode=ro',uri=True) as old:
        version=old.execute('SELECT version FROM schema_version').fetchone()[0]
        if version==5:
            return audit(source)
        assert 6 <= version <= CURRENT_VERSION
        tables=[r[0] for r in old.execute("SELECT name FROM sqlite_master WHERE type='table' AND name!='schema_version'")]
        columns={t:[r[1] for r in old.execute(f'PRAGMA table_info({quote(t)})')] for t in tables}
        before={t:sorted(old.execute(f'SELECT * FROM {quote(t)}').fetchall(),key=repr) for t in tables}
        with TemporaryDirectory(prefix='scriptfall-build-save-') as directory:
            copy=Path(directory)/'game.db'
            with sqlite3.connect(copy) as target:old.backup(target)
            database=Database(copy,log=lambda _:None)
            try:
                repository=SaveRepository(database);repository.check_all()
                characters=[]
                for identity,*_ in repository.characters():
                    state=repository.load(identity);game=restore(state)
                    assert tuple(game.skills.slots)==state.skill_slots
                    assert game.skills.ranks==dict(state.skill_ranks)
                    assert game.skills.skill_points==state.skill_points
                    assert game.progression.level==state.level and game.progression.xp==state.experience
                    characters.append(dict(class_id=state.class_id,level=state.level,build_preserved=True))
            finally:database.close()
            with sqlite3.connect(copy) as after:
                assert after.execute('SELECT version FROM schema_version').fetchone()[0]==CURRENT_VERSION
                assert not after.execute('PRAGMA foreign_key_check').fetchall()
                assert after.execute('PRAGMA quick_check').fetchone()[0]=='ok'
                assert before=={t:sorted(after.execute(f'SELECT {",".join(map(quote,columns[t]))} FROM {quote(t)}').fetchall(),key=repr) for t in tables}
    assert digest(source)==original
    assert all(digest(p)==expected for p,expected in scripts.items())
    return dict(source=str(source),source_sha256=original,source_schema=version,result_schema=CURRENT_VERSION,characters=characters,
                source_bytes_preserved=True,source_scripts_preserved=True,scripts_checked=len(scripts),all_original_named_fields_preserved=True)


def main():
    Path('build/validation').mkdir(parents=True, exist_ok=True)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('saves', type=Path, nargs='+', help='Read-only save sources; all work uses temporary copies')
    args = parser.parse_args()
    results = [copied_audit(p) for p in args.saves]
    Path('build/validation/real-save-compatibility.json').write_text(json.dumps(results,indent=2)+'\n')
    print('All supplied save copies preserved')


if __name__=='__main__':main()
