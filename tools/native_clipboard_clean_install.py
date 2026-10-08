"""Fresh frozen title/new/starter → clipboard editing → persistent Continue.
Only uses a temporary declared user-data root. Continue uses --play; this does
not claim native clicks in the title screen. Clipboard controller sends NSEvents.
"""
import argparse
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import tempfile
from scriptfall.scripting.templates import STARTER
from tools.native_payload import controller_source


def _run():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bundle', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    bundle = args.bundle.resolve()
    executable = bundle / 'Contents/MacOS/Scriptfall'
    controller = controller_source(Path(__file__).with_name('native_clipboard_acceptance.py'))
    env = dict(os.environ)
    for name in ('PYTHONPATH', 'VIRTUAL_ENV', 'SCRIPTFALL_USER_DATA'):
        env.pop(name, None)
    with tempfile.TemporaryDirectory(prefix='scriptfall-clipboard-clean-') as directory:
        root = Path(directory)
        def launch(*options):
            subprocess.run([str(executable), '--user-data', str(root), '--no-audio', *options],
                           cwd=root, env=env, check=True, timeout=60)
        launch('--frames', '3')
        assert 'Title ready; 0 saved characters' in (root/'logs/scriptfall.log').read_text()
        launch('--new', '--frames', '2')
        with sqlite3.connect(root/'scriptfall.db') as db:
            identity = db.execute('SELECT id FROM characters').fetchone()[0]
        script = root/'scripts'/identity/'player.py'
        assert script.read_text() == STARTER
        script.write_text(controller)
        subprocess.run(['/usr/bin/open', '-n', '-W', str(bundle), '--args', '--user-data', str(root),
                        '--play', '--auto', '--no-audio', '--frames', '65'], check=True, timeout=60)
        evidence = json.loads(script.with_suffix('.json').read_text())
        assert evidence['frozen'] and evidence['normal_typing'] and evidence['external_paste']
        saved = script.read_bytes()
        launch('--play', '--editor', '--no-auto', '--frames', '3')
        assert script.read_bytes() == saved
        with sqlite3.connect(root/'scriptfall.db') as db:
            assert db.execute('SELECT id FROM characters').fetchone()[0] == identity
        evidence.update(fresh_title=True, new_character=True, starter_script=True,
                        fresh_process_continue=True, continue_via_developer_shortcut=True,
                        saved_script_byte_preserved=True)
        args.output.write_text(json.dumps(evidence, indent=2)+'\n')


def main():
    import sys
    if '--help' in sys.argv or '-h' in sys.argv:
        return _run()
    from tools.native_events import preserved_clipboard
    with preserved_clipboard():
        _run()


if __name__ == '__main__':
    main()
