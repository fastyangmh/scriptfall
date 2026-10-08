"""Migrate a v0.2.0 source-generated schema 6 and its synthetic schema-5 derivative.

Schema 5 removes the build column from a copy; it is not original schema-5 output.
"""
import io
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tarfile
import tempfile
from scriptfall.application import Application

ROOT = Path(__file__).resolve().parents[1]


def validate(output):
    tag_before = subprocess.check_output(['git', 'rev-parse', 'v0.2.0'], cwd=ROOT, text=True).strip()
    archive = subprocess.check_output(['git', 'archive', 'v0.2.0', 'src'], cwd=ROOT)
    results = []
    with tempfile.TemporaryDirectory(prefix='scriptfall-v02-migration-') as directory:
        root = Path(directory)
        with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
            tar.extractall(root, filter='data')
        code = '''
import sys
from random import Random
from scriptfall.application import Application
from scriptfall.game.items.generation import generate_item
from scriptfall.game.items.models import Rarity
from scriptfall.game.commands import EquipItem
app = Application.open(sys.argv[1], new=True, seed=123, log=lambda _: None)
for n in range(3):
    app.simulation.items.inventory.add(generate_item('iron_helmet', Rarity.RARE, 10, Random(n)))
app.simulation.commands.submit(EquipItem(app.simulation.items.inventory.items()[0].id))
app.tick()
assert app.close()
'''
        original = root/'stable.db'
        env = dict(os.environ, PYTHONPATH=str(root/'src'))
        subprocess.run([sys.executable, '-c', code, str(original)], env=env, cwd=root, check=True)
        with sqlite3.connect(original) as database:
            assert database.execute('SELECT version FROM schema_version').fetchone()[0] == 6
        for schema in (5, 6):
            path = root/f'schema{schema}.db'
            with sqlite3.connect(original) as source, sqlite3.connect(path) as destination:
                source.backup(destination)
            with sqlite3.connect(path) as database:
                if schema == 5:
                    database.execute('ALTER TABLE characters DROP COLUMN skill_build_json')
                    database.execute('UPDATE schema_version SET version=5')
                before = {table: database.execute(f'SELECT * FROM {table} ORDER BY 1,2').fetchall()
                          for table in ('item_instances','item_affixes','inventory_slots','equipment_slots')}
            app = Application.open(path, log=lambda _: None)
            assert app.state.gold == 0 and app.state.economy_sequence == 0
            assert len(app.state.inventory) == 2 and len(app.state.equipment) == 1
            assert app.close()
            with sqlite3.connect(path) as database:
                after = {table: database.execute(f'SELECT * FROM {table} ORDER BY 1,2').fetchall() for table in before}
                assert all(([row[:len(before[table][0])] for row in after[table]]
                    if table == 'item_instances' else after[table]) == before[table] for table in before)
                assert all(row[-4:] == (0, None, None, 0) for row in after['item_instances'])
                from scriptfall.persistence.migrations import CURRENT_VERSION
                assert database.execute('SELECT version FROM schema_version').fetchone()[0] == CURRENT_VERSION
                assert not database.execute('PRAGMA foreign_key_check').fetchall()
            scope = 'source_generated' if schema == 6 else 'synthetic_downgrade'
            source = ('v0.2.0 source-generated schema 6' if schema == 6 else
                      'Synthetic schema 5 derived from v0.2.0 schema 6')
            results.append(dict(source=source, source_schema=schema, fixture_scope=scope,
                transformation=None if schema == 6 else 'Drop skill_build_json and set schema_version to 5',
                target=CURRENT_VERSION, gold=0, equipment_unchanged=True, inventory_unchanged=True))
    assert tag_before == subprocess.check_output(['git','rev-parse','v0.2.0'], cwd=ROOT, text=True).strip()
    evidence = dict(stable_tag=tag_before, migrations=results)
    if output:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(evidence, indent=2)+'\n')
    return evidence

if __name__ == '__main__':
    print(json.dumps(validate(ROOT/'build/validation/economy-migrations.json'), indent=2))
