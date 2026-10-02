"""Accept a v0.2.0 source-generated schema-6 fixture with the frozen executable."""
import argparse
import io
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tarfile
import tempfile

from scriptfall.persistence.migrations import CURRENT_VERSION
from scriptfall.version import __version__

ROOT = Path(__file__).resolve().parents[1]
OWNED = ('item_instances', 'item_affixes', 'inventory_slots', 'equipment_slots')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--executable', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    executable = args.executable.resolve()
    stable = subprocess.check_output(['git', 'rev-parse', 'v0.2.0^{}'], cwd=ROOT, text=True).strip()
    archive = subprocess.check_output(['git', 'archive', 'v0.2.0', 'src'], cwd=ROOT)
    with tempfile.TemporaryDirectory(prefix='scriptfall-release-upgrade-') as temporary:
        root = Path(temporary)
        with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
            tar.extractall(root, filter='data')
        data = root / 'data'
        data.mkdir()
        script_source = '''
import sys
from random import Random
from scriptfall.application import Application
from scriptfall.game.items.generation import generate_item
from scriptfall.game.items.models import Rarity
from scriptfall.game.commands import EquipItem
app = Application.open(sys.argv[1], new=True, seed=123, log=lambda _: None)
for index in range(3):
    app.simulation.items.inventory.add(generate_item('iron_helmet', Rarity.RARE, 10, Random(index)))
item = app.simulation.items.inventory.items()[0]
app.simulation.commands.submit(EquipItem(item.id))
app.tick()
assert app.close()
'''
        environment = dict(os.environ, PYTHONPATH=str(root / 'src'))
        subprocess.run([sys.executable, '-c', script_source, str(data / 'scriptfall.db')],
                       cwd=root, env=environment, check=True)
        with sqlite3.connect(data / 'scriptfall.db') as database:
            schema_before = database.execute('SELECT version FROM schema_version').fetchone()[0]
            assert schema_before == 6
            owned_before = {table: database.execute(f'SELECT * FROM {table} ORDER BY 1,2').fetchall()
                            for table in OWNED}
            identity = database.execute('SELECT id FROM characters').fetchone()[0]
        strategy = data / 'scripts' / identity / 'player.py'
        strategy.parent.mkdir(parents=True)
        source = b'# Save upgrade preserves this strategy\r\ndef update():\r\n    pass\r\n'
        strategy.write_bytes(source)
        environment = dict(os.environ)
        for name in ('PYTHONPATH', 'VIRTUAL_ENV', 'SCRIPTFALL_USER_DATA', 'SDL_VIDEODRIVER'):
            environment.pop(name, None)
        process = subprocess.run([str(executable), '--play', '--user-data', str(data),
                                  '--no-audio', '--frames', '3'], cwd=root, env=environment,
                                 timeout=90, capture_output=True, text=True)
        assert process.returncode == 0, (process.stdout, process.stderr)
        with sqlite3.connect(data / 'scriptfall.db') as database:
            schema_after = database.execute('SELECT version FROM schema_version').fetchone()[0]
            assert schema_after == CURRENT_VERSION
            owned_after = {table: database.execute(f'SELECT * FROM {table} ORDER BY 1,2').fetchall()
                           for table in OWNED}
            assert not database.execute('PRAGMA foreign_key_check').fetchall()
            assert database.execute('PRAGMA quick_check').fetchone()[0] == 'ok'
        for table in OWNED:
            before, after = owned_before[table], owned_after[table]
            if table == 'item_instances':
                assert [row[:len(before[0])] for row in after] == before
                assert all(row[-4:] == (0, None, None, 0) for row in after)
            else:
                assert after == before, table
        assert strategy.read_bytes() == source
        result = dict(version=__version__, stable_commit=stable, source_schema=6,
                      fixture_scope='Declared historical-source fixture, not an owned save',
                      target_schema=schema_after, owned_tables_preserved=list(OWNED),
                      script_byte_identical=True, frozen_executable=str(executable),
                      foreign_working_directory=True)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, indent=2) + '\n')
        print(json.dumps(result))


if __name__ == '__main__':
    main()
