"""Isolated native controls NSEvent/clipboard acceptance launcher."""
from scriptfall.persistence.migrations import CURRENT_VERSION
import argparse
from dataclasses import replace
import json
import os
from pathlib import Path
from random import Random
import subprocess
import sqlite3
import sys
import tempfile
from scriptfall.application import Application
from scriptfall.persistence.mappers import restore
from scriptfall.game.commands import LearnSkill, EquipSkill
from scriptfall.game.items.generation import generate_item
from scriptfall.game.items.models import Rarity
from tools.native_payload import controller_source


def fixture(data):
    application = Application.open(data/'scriptfall.db', new=True, seed=124, log=lambda _: None)
    application.simulation = restore(replace(application.capture(), level=20, skill_points=None, skill_ranks=(), skill_slots=(), gem_board=None))
    game = application.simulation
    for slot, skill in enumerate(('slash', 'whirlwind', 'war_cry', 'bulwark')):
        if skill not in game.skills.ranks:
            game.commands.submit(LearnSkill(skill)); application.tick()
        game.commands.submit(EquipSkill(skill, slot)); application.tick()
    assert tuple(game.skills.slots) == ('slash', 'whirlwind', 'war_cry', 'bulwark')
    game.economy.wallet.gain(1000)
    game.consumables.quantities['health_potion'] = 2
    game.crafting.balances.update(scrap=30, arcane_dust=3)
    game.items.inventory.add(generate_item('copper_ring', Rarity.RARE, 10, Random(7)))
    assert application.close()


def controller_script(output, directory):
    return controller_source(Path(__file__).with_name('native_controls_controller.py'),
                             OUTPUT_PATH=str(output), SCREENSHOT_DIR=str(directory))


def _run():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--executable', type=Path)
    parser.add_argument('--output', type=Path, default=Path('build/validation/controls-cocoa'))
    parser.add_argument('--fullscreen', action='store_true')
    args = parser.parse_args(); output = args.output.resolve(); output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='scriptfall-controls-native-') as directory:
        root = Path(directory); data = root/'data'; data.mkdir(); fixture(data)
        result = output/'result.json'
        for artifact in (result, Path(str(result)+'.events'), Path(str(result)+'.progress')):
            artifact.unlink(missing_ok=True)
        script = root/'controller.py'; script.write_text(controller_script(result, output))
        env = dict(os.environ)
        for name in ('SDL_VIDEODRIVER', 'SCRIPTFALL_USER_DATA', 'PYTHONPATH', 'VIRTUAL_ENV'):
            env.pop(name, None)
        command = ([str(args.executable.resolve())] if args.executable else [sys.executable, '-m', 'scriptfall'])
        command += ['--play', '--user-data', str(data), '--script', str(script), '--auto', '--no-audio', '--frames', '450']
        if args.fullscreen: command.append('--fullscreen')
        process = subprocess.run(command, cwd=root, env=env, timeout=60, capture_output=True, text=True)
        (output/'process.log').write_text(process.stdout+'\n'+process.stderr)
        (output/'game.log').write_text((data/'logs/scriptfall.log').read_text())
        assert process.returncode == 0, (process.stdout, process.stderr)
        assert result.exists(), (data/'logs/scriptfall.log').read_text()
        loaded = Application.open(data/'scriptfall.db', log=lambda _: None)
        assert loaded.simulation.consumables.quantities['health_potion'] == 1
        assert loaded.simulation.economy.wallet.gold == 1000
        assert tuple(loaded.simulation.skills.slots) == ('slash', 'whirlwind', 'war_cry', 'bulwark')
        with sqlite3.connect(data/'scriptfall.db') as connection:
            assert connection.execute('SELECT version FROM schema_version WHERE id = 1').fetchone()[0] == CURRENT_VERSION
        loaded.close()
        evidence = json.loads(result.read_text()); evidence.update(fullscreen=args.fullscreen, foreign_cwd=True,
            potion_persisted=True, gold_unchanged=True, skill_loadout_unchanged=True)
        result.write_text(json.dumps(evidence, indent=2)+'\n'); print(json.dumps(evidence))


def main():
    import sys
    if '--help' in sys.argv or '-h' in sys.argv:
        return _run()
    from tools.native_events import preserved_clipboard
    with preserved_clipboard():
        _run()


if __name__ == '__main__': main()
