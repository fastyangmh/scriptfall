"""Integrated native town, Set, economy, dungeon and reload acceptance."""
from scriptfall.persistence.migrations import CURRENT_VERSION
import argparse
import json
from pathlib import Path
from random import Random
import sys
import tempfile
from scriptfall.application import Application
from scriptfall.game.items.sets import generate_set_piece, EQUIPMENT_SETS
from scriptfall.game.items.generation import generate_item
from scriptfall.game.items.models import Rarity


def fixture(data):
    application = Application.open(data/'scriptfall.db', new=True, seed=124, log=lambda _: None)
    game = application.simulation
    game.economy.wallet.gain(1000)
    game.crafting.balances.update(scrap=30, arcane_dust=3)
    game.items.inventory.add(generate_item('copper_ring', Rarity.RARE, 10, Random(7)))
    for index, piece in enumerate(EQUIPMENT_SETS['stormforged'].pieces):
        game.items.inventory.add(generate_set_piece('stormforged', piece.id, 10, Random(300 + index)))
    assert application.close()


def controller_script(output, directory):
    from tools.native_payload import controller_source
    return controller_source(Path(__file__).with_name('native_set_economy_controller.py'),
                             OUTPUT_PATH=str(output), SCREENSHOT_DIR=str(directory))


def run_acceptance(output, executable=None):
    """Run the scenario and Continue in separate source/frozen processes."""
    import os
    import subprocess
    output = Path(output).resolve()
    output.mkdir(parents=True, exist_ok=True)
    result = output/'result.json'
    if result.exists() or Path(str(result)+'.restart').exists():
        raise ValueError('Refusing to reuse acceptance evidence')
    with tempfile.TemporaryDirectory(prefix='scriptfall-set-economy-') as directory:
        root = Path(directory)
        data = root/'data'
        data.mkdir()
        fixture(data)
        script = root/'controller.py'
        script.write_text(controller_script(result, output))
        env = dict(os.environ)
        for name in ('SDL_VIDEODRIVER', 'SCRIPTFALL_USER_DATA', 'PYTHONPATH', 'VIRTUAL_ENV'):
            env.pop(name, None)
        command = [str(Path(executable).resolve())] if executable else [sys.executable, '-m', 'scriptfall']
        command += ['--play', '--user-data', str(data), '--script', str(script),
                    '--auto', '--no-audio', '--frames', '4500']
        for phase in ('scenario', 'continue'):
            process = subprocess.run(command, cwd=root, env=env, timeout=120, capture_output=True, text=True)
            (output/f'{phase}-process.log').write_text(process.stdout+'\n'+process.stderr)
            (output/f'{phase}-game.log').write_bytes((data/'logs/scriptfall.log').read_bytes())
            assert process.returncode == 0, (phase, process.stdout, process.stderr)
            error = Path(str(result)+'.error')
            assert not error.exists(), error.read_text() if error.exists() else ''
            if phase == 'scenario':
                assert Path(str(result)+'.restart').exists() and not result.exists(), 'Scenario never completed before quit'
        assert result.exists(), 'Fresh-process Continue did not complete'
        loaded = Application.open(data/'scriptfall.db', log=lambda _: None)
        try:
            assert len(loaded.state.equipment) == 2
            assert next(i for _, i in loaded.state.equipment if i.set_piece_id == 'stormforged:helmet').enhancement_level == 1
        finally:
            loaded.close()
        evidence = json.loads(result.read_text())
        assert evidence['process_end_frame'] == evidence['completed_frame']
        assert evidence['controller_error'] is None and 'fresh_process_continue' in evidence['checks']
        evidence.update(detached_programming=True, schema=CURRENT_VERSION, fresh_process_continue=True,
                        foreign_cwd=True, executable=command[0], frozen=executable is not None)
        result.write_text(json.dumps(evidence, indent=2)+'\n')
        print(json.dumps(evidence))
        return evidence


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=Path('build/validation/economy/cocoa-set-economy'))
    args = parser.parse_args()
    run_acceptance(args.output)


if __name__ == '__main__':
    main()
