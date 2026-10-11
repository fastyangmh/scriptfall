"""Read-only source audit and copied schema-5 migration acceptance."""
import argparse
import hashlib
import json
from pathlib import Path
import sqlite3
import tempfile
from scriptfall.game.classes import CLASSES
from scriptfall.persistence.database import Database
from scriptfall.persistence.repositories import SaveRepository
from scriptfall.persistence.mappers import restore
from scriptfall.persistence.migrations import CURRENT_VERSION


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def script_digests(source):
    """Record scripts beside a current DB or beside the legacy saves directory."""
    source = Path(source).resolve()
    roots = [source.parent / 'scripts']
    if source.parent.name == 'saves':
        roots.append(source.parent.parent / 'scripts')
    return {path: digest(path) for root in roots for path in root.rglob('*.py')
            if path.is_file()}


def quote(name):
    return '"' + name.replace('"', '""') + '"'


def audit(source):
    source = source.resolve()
    original_digest = digest(source)
    scripts = script_digests(source)
    with tempfile.TemporaryDirectory(prefix='scriptfall-build-migration-') as folder:
        copy = Path(folder)/'scriptfall.db'
        with sqlite3.connect(source.as_uri()+'?mode=ro', uri=True) as old:
            assert old.execute('SELECT version FROM schema_version').fetchone()[0] == 5
            tables = [r[0] for r in old.execute("SELECT name FROM sqlite_master WHERE type='table' AND name!='schema_version'")]
            columns = {t: [r[1] for r in old.execute(f'PRAGMA table_info({quote(t)})')] for t in tables}
            before = {t: sorted(old.execute(f'SELECT * FROM {quote(t)}').fetchall(), key=repr) for t in tables}
            with sqlite3.connect(copy) as target:
                old.backup(target)
        database = Database(copy, log=lambda _: None)
        try:
            repository = SaveRepository(database)
            repository.check_all()
            characters = []
            for identity, _, _, _ in repository.characters():
                state = repository.load(identity)
                game = restore(state)
                assert state.skill_points == 2 * state.level
                assert state.skill_ranks == tuple(sorted(dict.fromkeys(CLASSES[state.class_id].skills, 1).items()))
                assert state.skill_slots == CLASSES[state.class_id].skills
                assert game.progression.level == state.level and game.progression.xp == state.experience
                characters.append(dict(class_id=state.class_id, level=state.level, xp=state.experience,
                    inventory=len(state.inventory), equipment=len(state.equipment), materials=dict(state.materials),
                    legendary_unlocks=len(state.legendary_library), history=len(state.runs),
                    trials=sum(bool(r.challenge) for r in state.runs), points=state.skill_points))
            with sqlite3.connect(copy) as migrated:
                assert migrated.execute('SELECT version FROM schema_version').fetchone()[0] == CURRENT_VERSION
                after = {t: sorted(migrated.execute(f'SELECT {",".join(map(quote, columns[t]))} FROM {quote(t)}').fetchall(), key=repr)
                         for t in tables}
                assert after == before, 'Pre-existing save fields changed'
            assert copy.with_suffix('.db.bak').exists()
        finally:
            database.close()
    assert digest(source) == original_digest, 'Source database bytes changed'
    assert all(digest(p) == expected for p, expected in scripts.items()), 'Source script bytes changed'
    return dict(source=str(source), source_schema=5, migrated_schema=CURRENT_VERSION, characters=characters,
        old_columns_preserved=True, source_database_preserved=True,
        source_scripts_preserved=True, scripts_checked=len(scripts), backup_created=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path,action='append',required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    results=[audit(source) for source in args.source]
    args.output.write_text(json.dumps(results,indent=2)+'\n')
    print(f'{len(results)} real schema-5 save copies migrated and preserved: {args.output}')


if __name__=='__main__': main()
