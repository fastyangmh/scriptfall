"""Populated schema-5 legacy installation acceptance against a frozen host."""
import argparse
from dataclasses import replace
import hashlib
import json
import os
import sqlite3
from pathlib import Path
from random import Random
import subprocess
import tempfile
from uuid import uuid4

from tools.balance_report import benchmark_state
from scriptfall.game.items.generation import generate_item
from scriptfall.game.items.models import Rarity
from scriptfall.persistence.database import Database
from scriptfall.persistence.mappers import logical_snapshot
from scriptfall.persistence.repositories import SaveRepository
from scriptfall.version import __version__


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
        fixture = benchmark_state('mage')
        trial = replace(fixture.runs[0], id=str(uuid4()), number=2, seed=124, challenge=1)
        item = generate_item('oak_staff', Rarity.RARE, 37, Random(989), class_id='mage')
        fixture = replace(fixture, name='Legacy Mage', runs=fixture.runs + (trial,),
            entered_runs=2, completed_runs=2, inventory=((0, item),),
            materials=(('scrap', 31), ('arcane_dust', 7), ('legendary_essence', 3)),
            legendary_library=('twin_flame', 'frozen_heart'),
            preferences=replace(fixture.preferences, master_volume=.3, reduced_flashes=True))
        database = Database(legacy)
        SaveRepository(database).save(fixture)
        # Compare persisted canonical ordering, not fixture construction order.
        fixture = SaveRepository(database).load()
        database.close()
        # Reproduce the pre-v0.2 persisted layout before launching the frozen host.
        with sqlite3.connect(legacy) as connection:
            connection.execute('ALTER TABLE characters DROP COLUMN skill_build_json')
            connection.execute('UPDATE schema_version SET version=5')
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
        args.output.write_text(json.dumps(dict(version=__version__, executable=str(executable),
            source_schema=5, result_schema=6, class_id=restored.class_id, level=restored.level,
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
