"""Frozen integrated Set/economy acceptance from an isolated foreign cwd."""
from scriptfall.persistence.migrations import CURRENT_VERSION
import argparse
import json
import os
from pathlib import Path
import subprocess
import tempfile
from scriptfall.application import Application
from tools.set_economy_cocoa import fixture, controller_script


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--executable', type=Path, required=True)
    parser.add_argument('--output', type=Path, default=Path('build/validation/economy/frozen-set-economy'))
    args = parser.parse_args(); executable = args.executable.resolve()
    args.output = args.output.resolve(); args.output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='scriptfall-economy-frozen-') as directory:
        root = Path(directory); data = root/'data'; data.mkdir(); fixture(data)
        result = args.output/'result.json'; script = root/'controller.py'
        for stale in (result, Path(str(result)+'.restart'), Path(str(result)+'.progress')):
            stale.unlink(missing_ok=True)
        script.write_text(controller_script(result, args.output))
        env = dict(os.environ)
        for key in ('PYTHONPATH', 'VIRTUAL_ENV', 'SCRIPTFALL_USER_DATA', 'SDL_VIDEODRIVER'):
            env.pop(key, None)
        process = subprocess.run([str(executable), '--play', '--user-data', str(data), '--script', str(script),
            '--auto', '--no-audio', '--frames', '4500'], cwd=root, env=env, timeout=120, capture_output=True, text=True)
        (args.output/'process.log').write_text(process.stdout+'\n'+process.stderr)
        assert process.returncode == 0, (process.stdout, process.stderr)
        assert result.exists(), (data/'logs/scriptfall.log').read_text()
        loaded = Application.open(data/'scriptfall.db', log=lambda _: None)
        assert len(loaded.state.equipment) == 2
        assert next(i for _, i in loaded.state.equipment if i.set_piece_id == 'stormforged:helmet').enhancement_level == 1
        loaded.close()
        evidence = json.loads(result.read_text()); evidence.update(schema=CURRENT_VERSION, foreign_cwd=True, executable=str(executable))
        result.write_text(json.dumps(evidence, indent=2)+'\n'); print(json.dumps(evidence))


if __name__ == '__main__': main()
