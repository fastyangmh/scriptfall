"""Integrated native town, Set, economy, dungeon and reload acceptance."""
from scriptfall.persistence.migrations import CURRENT_VERSION
import argparse
import json
from pathlib import Path
from random import Random
import sys
import tempfile
import pygame
from scriptfall.application import Application
from scriptfall.game.items.sets import generate_set_piece, EQUIPMENT_SETS
from scriptfall.game.items.generation import generate_item
from scriptfall.game.items.models import Rarity
from scriptfall.ui import app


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
    return ('OUTPUT_PATH = ' + repr(str(output)) + '\nSCREENSHOT_DIR = ' + repr(str(directory)) + '\n'
            + Path('tools/native_set_economy_controller.py').read_text())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=Path('build/validation/economy/cocoa-set-economy'))
    args = parser.parse_args(); args.output = args.output.resolve(); args.output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='scriptfall-economy-cocoa-') as directory:
        data = Path(directory); fixture(data)
        result = args.output/'result.json'; script = data/'controller.py'
        for stale in (result, Path(str(result)+'.restart'), Path(str(result)+'.progress')):
            stale.unlink(missing_ok=True)
        script.write_text(controller_script(result, args.output))
        windows = []
        real_programming, real_flip, real_clock = app.ProgrammingWindow, pygame.display.flip, pygame.time.Clock
        real_open = app.Application.open
        opened = []
        def open_app(*a, **kw):
            instance = real_open(*a, **kw); opened.append(instance); return instance
        frames = 0; detached = False
        def programming(*a, **kw):
            instance = real_programming(*a, **kw); windows.append(instance); return instance
        def flip():
            nonlocal frames, detached
            real_flip(); frames += 1
            assert pygame.display.get_driver() == 'cocoa'
            if opened and frames % 120 == 0:
                game = opened[-1].simulation
                (args.output/'game-state.json').write_text(json.dumps(dict(tick=game.ticks,
                    hp=game.player.hp, resource=game.player.stats.resource,
                    map=game.world.kind, skills=game.skills.slots,
                    equipment=[(str(s), i.set_id) for s, i in game.items.equipment.items()],
                    focused=pygame.Window.from_display_module().focused,
                    logs=list(game.logs)[-15:]), indent=2))
            if windows and windows[-1].visible:
                shell = windows[-1]
                assert shell.window and not shell.fallback
                detached = True
                if not (args.output/'programming.png').exists():
                    pygame.image.save(shell.window.get_surface(), str(args.output/'programming.png'))
        class FastClock:
            def __init__(self): self.clock = real_clock()
            def tick(self, fps): self.clock.tick(fps); return 100
        app.ProgrammingWindow = programming; pygame.display.flip = flip; pygame.time.Clock = FastClock
        app.Application.open = staticmethod(open_app)
        argv = sys.argv
        try:
            sys.argv = ['scriptfall', '--play', '--user-data', str(data), '--script', str(script),
                        '--auto', '--no-audio', '--frames', '2500']
            app.main()
        finally:
            sys.argv = argv; app.ProgrammingWindow = real_programming; pygame.display.flip = real_flip; pygame.time.Clock = real_clock
            app.Application.open = staticmethod(real_open)
            (args.output/'game-logs.txt').write_text('\n'.join(message for instance in opened for message in instance.simulation.logs))
        assert result.exists(), (data/'logs/scriptfall.log').read_text()
        assert detached
        loaded = Application.open(data/'scriptfall.db', log=lambda _: None)
        assert len(loaded.state.equipment) == 2
        assert next(i for _, i in loaded.state.equipment if i.set_piece_id == 'stormforged:helmet').enhancement_level == 1
        loaded.close()
        evidence = json.loads(result.read_text()); evidence.update(frames=frames, detached_programming=True, schema=CURRENT_VERSION)
        result.write_text(json.dumps(evidence, indent=2)+'\n'); print(json.dumps(evidence))


if __name__ == '__main__': main()
