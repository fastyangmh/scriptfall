"""Frozen upgrade/Continue byte preservation for five independent character scripts and a legacy script."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
from scriptfall.application import Application
from scriptfall.paths import UserPaths


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--executable', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    executable = args.executable.resolve()
    with tempfile.TemporaryDirectory(prefix='scriptfall-script-preservation-') as directory:
        root = Path(directory); paths = UserPaths(root / 'data')
        originals = {}; identities = []
        for index, class_id in enumerate(('warrior', 'ranger', 'mage', 'rogue', 'martial_artist')):
            app = Application.open(paths.database, class_id=class_id, new=True, name=class_id, log=lambda _: None)
            identity = app.state.character_id; identities.append(identity); app.close()
            path = paths.prepare_script(identity)
            value = f'# {class_id} 自訂策略\r\ndef update():\r\n    pass\r\n'.encode('utf-8')
            path.write_bytes(value); originals[path] = value
        legacy = paths.root / 'scripts/player.py'
        legacy.write_bytes(b'# legacy custom\r\ndef update(): pass\r\n'); originals[legacy] = legacy.read_bytes()
        environment = dict(os.environ)
        for name in ('PYTHONPATH', 'VIRTUAL_ENV', 'SCRIPTFALL_USER_DATA'):
            environment.pop(name, None)
        for identity in identities:
            app = Application.open(paths.database, character_id=identity, log=lambda _: None); app.close()
            for options in (('--frames', '3'), ('--play', '--no-auto', '--frames', '3'),
                            ('--play', '--editor', '--no-auto', '--frames', '3')):
                result = subprocess.run([str(executable), '--user-data', str(paths.root), '--no-audio', *options],
                    cwd=root, env=environment, timeout=60, capture_output=True, text=True)
                assert result.returncode == 0, (result.stdout, result.stderr)
                assert all(path.read_bytes() == value for path, value in originals.items())
        output = {'executable': str(executable), 'character_scripts': 5, 'legacy_scripts': 1,
            'byte_for_byte_preserved': True, 'foreign_working_directory': True,
            'sha256': {str(path.relative_to(paths.root)): hashlib.sha256(value).hexdigest() for path, value in originals.items()}}
        args.output.write_text(json.dumps(output, indent=2) + '\n')


if __name__ == '__main__':
    main()
