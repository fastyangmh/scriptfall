"""Populated schema-5 legacy installation acceptance against a frozen host."""
import argparse
import hashlib
import io
import json
import os
import sqlite3
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile

from scriptfall.persistence.database import Database
from scriptfall.persistence.mappers import logical_snapshot
from scriptfall.persistence.repositories import SaveRepository
from scriptfall.version import __version__
from scriptfall.persistence.migrations import CURRENT_VERSION

ROOT = Path(__file__).resolve().parents[1]


def historical_fixture(legacy):
    """Produce schema 5 with its original writer, never a downgraded current DB."""
    commit = subprocess.check_output(['git', 'rev-parse', 'v0.1.0^{}'], cwd=ROOT, text=True).strip()
    archive = subprocess.check_output(['git', 'archive', commit, 'src', 'tools/balance_report.py'], cwd=ROOT)
    with tempfile.TemporaryDirectory(prefix='scriptfall-schema5-source-') as directory:
        root = Path(directory)
        with tarfile.open(fileobj=io.BytesIO(archive)) as source:
            source.extractall(root, filter='data')
        code = '''
from dataclasses import replace
from pathlib import Path
from random import Random
from uuid import uuid4
import sys
from tools.balance_report import benchmark_state
from scriptfall.game.items.generation import generate_item
from scriptfall.game.items.models import Rarity
from scriptfall.persistence.database import Database
from scriptfall.persistence.repositories import SaveRepository
from scriptfall.persistence.migrations import CURRENT_VERSION
assert CURRENT_VERSION == 5
fixture = benchmark_state('mage')
trial = replace(fixture.runs[0], id=str(uuid4()), number=2, seed=124, challenge=1)
item = generate_item('oak_staff', Rarity.RARE, 37, Random(989), class_id='mage')
fixture = replace(fixture, name='Legacy Mage', runs=fixture.runs + (trial,),
    entered_runs=2, completed_runs=2, inventory=((0, item),),
    materials=(('scrap', 31), ('arcane_dust', 7), ('legendary_essence', 3)),
    legendary_library=('twin_flame', 'frozen_heart'),
    preferences=replace(fixture.preferences, master_volume=.3, reduced_flashes=True))
database = Database(Path(sys.argv[1]))
SaveRepository(database).save(fixture)
database.close()
'''
        environment = dict(os.environ, PYTHONPATH=str(root / 'src') + os.pathsep + str(root))
        subprocess.run([sys.executable, '-c', code, str(legacy)], cwd=root, env=environment, check=True)
    return commit


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--executable', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    executable = args.executable.resolve()
    with tempfile.TemporaryDirectory(prefix='scriptfall-upgrade-') as directory:
        root = Path(directory)
        old, data = root / 'legacy', root / 'data'
        legacy = old / 'saves/scriptfall.db'
        source_commit = historical_fixture(legacy)
        with sqlite3.connect(legacy) as connection:
            assert connection.execute('SELECT version FROM schema_version').fetchone()[0] == 5
        # Normalize a separate copy for comparison; retain the original schema-5 bytes.
        canonical = root / 'canonical.db'
        with sqlite3.connect(legacy) as source, sqlite3.connect(canonical) as destination:
            source.backup(destination)
        database = Database(canonical)
        fixture = SaveRepository(database).load()
        database.close()
        custom = old / 'scripts/player.py'
        custom.parent.mkdir(parents=True)
        source = b'# personal MVP-9 strategy\r\ndef update():\r\n    pass\r\n'
        custom.write_bytes(source)
        original = legacy.read_bytes()
        environment = dict(os.environ)
        for name in ('PYTHONPATH', 'VIRTUAL_ENV', 'SCRIPTFALL_USER_DATA'):
            environment.pop(name, None)
        result = subprocess.run([str(executable), '--user-data', str(data),
            '--legacy-root', str(old), '--play', '--frames', '3'], cwd=root,
            env=environment, timeout=60, capture_output=True, text=True)
        assert result.returncode == 0, (result.stdout, result.stderr)
        database = Database(data / 'scriptfall.db')
        restored = SaveRepository(database).load()
        database.close()
        assert restored is not None, (result.stdout, result.stderr)
        before, after = logical_snapshot(fixture), logical_snapshot(restored)
        assert after[:17] == before[:17], [(i, a, b) for i, (a, b) in enumerate(zip(before, after)) if a != b]
        from scriptfall.game.classes import CLASSES
        assert restored.skill_points == 2 * restored.level
        assert restored.skill_slots == CLASSES[restored.class_id].skills
        assert restored.skill_ranks == tuple(sorted(dict.fromkeys(CLASSES[restored.class_id].skills, 1).items()))
        assert legacy.read_bytes() == original
        assert custom.read_bytes() == source
        character_script = data / 'scripts' / fixture.character_id / 'player.py'
        assert character_script.read_bytes() == source
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(dict(version=__version__, executable=str(executable),
            source_schema=5, result_schema=CURRENT_VERSION, class_id=restored.class_id, level=restored.level,
            fixture_source_commit=source_commit, fixture_scope='Declared historical-source fixture, not an owned save',
            equipped_items=len(restored.equipment), inventory_items=len(restored.inventory),
            materials=dict(restored.materials), legendary_library=list(restored.legendary_library),
            history_rows=len(restored.runs), completed_trial=1, settings_preserved=True,
            logical_snapshot_preserved=True, legacy_database_byte_preserved=True,
            custom_crlf_script_byte_preserved=True,
            script_sha256=hashlib.sha256(source).hexdigest(), foreign_working_directory=True),
            indent=2) + '\n')
    print(args.output)


if __name__ == '__main__':
    main()
