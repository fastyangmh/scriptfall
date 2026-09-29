"""Isolated native source/frozen Rank 2 movement smoke for affected classes."""
import argparse
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from time import perf_counter, sleep
from scriptfall.application import Application
from scriptfall.game.progression import XP_TABLE
from tools.programming_acceptance import continue_key

ROOT = Path(__file__).resolve().parents[1]


def main():
    Path('build/validation').mkdir(parents=True, exist_ok=True)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--executable', type=Path)
    args = parser.parse_args()
    label = 'packaged' if args.executable else 'source'
    for cls in ('ranger', 'mage', 'rogue'):
        with TemporaryDirectory(prefix='scriptfall-rank-cocoa-') as directory:
            root = Path(directory)
            data = root/'data'
            data.mkdir()
            app = Application.open(data/'scriptfall.db', class_id=cls, log=lambda _: None)
            app.simulation.grant_xp(sum(XP_TABLE[:19]), 'declared native rank fixture')
            app.set_preferences(automation=True)
            identity = app.capture().character_id
            app.close()
            script = data/'scripts'/identity/'player.py'
            script.parent.mkdir(parents=True, exist_ok=True)
            script.write_text((ROOT/'tools/native_mobility_controller.py').read_text())
            env = dict(os.environ, SCRIPTFALL_NATIVE_HELPER=str(ROOT/'tools/native_editor_acceptance.py'))
            env.pop('SDL_VIDEODRIVER', None)
            if args.executable:
                for key in ('PYTHONPATH', 'VIRTUAL_ENV', 'SCRIPTFALL_USER_DATA'):
                    env.pop(key, None)
            command = [str(args.executable.resolve())] if args.executable else [str(ROOT/'.venv/bin/python'), '-m', 'scriptfall']
            process = subprocess.Popen(command + ['--user-data', str(data), '--no-audio', '--scale', '2', '--frames', '600'],
                cwd=root if args.executable else ROOT, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            try:
                log = data/'logs/scriptfall.log'
                deadline = perf_counter()+15
                while not log.exists() or 'Title ready; 1 saved characters' not in log.read_text():
                    assert process.poll() is None and perf_counter() < deadline
                    sleep(.05)
                for attempt in range(5):
                    continue_key(process.pid)
                    sleep(.5)
                    if script.with_name('acceptance-started.json').exists():
                        break
                stdout, stderr = process.communicate(timeout=40)
                assert process.returncode == 0, stdout+stderr
                assert script.with_name('acceptance.json').exists(), stdout+stderr+log.read_text()
                facts = json.loads(script.with_name('acceptance.json').read_text())
                reloaded = Application.open(data/'scriptfall.db', log=lambda _: None)
                assert facts['build']['ranks'] == reloaded.simulation.skills.ranks
                assert facts['build']['slots'] == reloaded.simulation.skills.slots
                reloaded.close()
                facts.update(saved_build_reload=True, foreign_working_directory=bool(args.executable))
                target = ROOT/f'build/validation/mobility-{label}-{cls}'
                target.with_suffix('.json').write_text(json.dumps(facts, indent=2)+'\n')
                for name in ('build', 'game'):
                    Path(str(target)+'-'+name+'.png').write_bytes(script.with_name(name+'.png').read_bytes())
                print(cls, label, 'passed', flush=True)
            finally:
                if process.poll() is None:
                    process.terminate()
                    process.wait(timeout=5)


if __name__ == '__main__':
    main()
