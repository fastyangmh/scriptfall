"""Frozen native economy smoke from a foreign directory and isolated save root."""
import argparse
import json
import os
from pathlib import Path
from random import Random
import subprocess
import tempfile
from scriptfall.application import Application
from scriptfall.game.items.generation import generate_item
from scriptfall.game.items.models import Rarity

CONTROLLER = '''
import json
from pathlib import Path
import pygame
from scriptfall import player, world, events
from scriptfall.game.town import NPCS
from scriptfall.game.economy import OFFERS
stage = 0
wait_tick = 0

def key(k):
    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=k, mod=0))

def update():
    global stage, wait_tick
    assert pygame.display.get_driver() == 'cocoa'
    assert len(NPCS) == 3 and len(OFFERS) == 4
    merchant = next(n for n in world.town_npcs() if n.role == 'merchant')
    smith = next(n for n in world.town_npcs() if n.role == 'blacksmith')
    dummy = next(n for n in world.town_npcs() if n.role == 'training')
    facts = {e.type for e in events.recent(512)}
    if stage == 0:
        if world.distance(player.position, merchant.position) > 16:
            player.move_to(*merchant.position)
        else:
            player.interact(merchant.id); stage = 1; wait_tick = events.tick
    elif stage == 1 and events.tick - wait_tick > 12:
        key(pygame.K_s); key(pygame.K_RETURN); key(pygame.K_RETURN); stage = 2
    elif stage == 2 and 'item_sold' in facts:
        assert player.gold == 80
        key(pygame.K_b); key(pygame.K_RETURN); key(pygame.K_RETURN); stage = 3
    elif stage == 3 and 'item_bought' in facts:
        assert player.gold == 50
        key(pygame.K_ESCAPE); stage = 4; wait_tick = events.tick
    elif stage == 4 and events.tick - wait_tick > 12:
        if world.distance(player.position, smith.position) > 16:
            player.move_to(*smith.position)
        else:
            player.interact(smith.id); stage = 5; wait_tick = events.tick
    elif stage == 5 and events.tick - wait_tick > 12:
        player.salvage(player.inventory()[0]); stage = 6
    elif stage == 6 and 'item_salvaged' in facts:
        key(pygame.K_ESCAPE); stage = 7; wait_tick = events.tick
    elif stage == 7 and events.tick - wait_tick > 12:
        if world.distance(player.position, dummy.position) > 16:
            player.move_to(*dummy.position)
        else:
            player.interact(dummy.id); stage = 8
    elif stage == 8:
        player.attack(world.training_dummy())
        result = world.training_results()
        if result.duration > 11 and result.damage > 0:
            assert player.gold == 50 and not world.gold_drops()
            key(pygame.K_F4); stage = 9; wait_tick = events.tick
    elif stage == 9 and events.tick - wait_tick > 60:
        Path(OUTPUT_PATH).write_text(json.dumps(dict(driver='cocoa', gold=player.gold,
            npc_definitions=len(NPCS), offers=len(OFFERS), buy=True, sell=True,
            blacksmith=True, dummy_duration=world.training_results().duration)))
        pygame.event.post(pygame.event.Event(pygame.QUIT)); stage = 10
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--executable', required=True, type=Path)
    parser.add_argument('--output', type=Path, default=Path('build/validation/economy-packaged.json'))
    args = parser.parse_args(); executable = args.executable.resolve()
    with tempfile.TemporaryDirectory(prefix='scriptfall-economy-frozen-') as directory:
        root = Path(directory); data = root/'data'; data.mkdir()
        fixture = Application.open(data/'scriptfall.db', new=True, log=lambda _: None)
        identity = fixture.state.character_id
        fixture.simulation.items.inventory.add(generate_item('iron_helmet', Rarity.RARE, 10, Random(7)))
        fixture.close()
        script = root/'controller.py'; output = root/'result.json'
        script.write_text('OUTPUT_PATH = ' + repr(str(output)) + '\n' + CONTROLLER)
        env = dict(os.environ)
        for key in ('PYTHONPATH', 'VIRTUAL_ENV', 'SCRIPTFALL_USER_DATA', 'SDL_VIDEODRIVER'):
            env.pop(key, None)
        result = subprocess.run([str(executable),'--play','--user-data',str(data),'--script',str(script),
            '--auto','--no-audio','--frames','2400'], cwd=root, env=env, timeout=90, capture_output=True, text=True)
        assert result.returncode == 0, (result.stdout, result.stderr)
        assert output.exists(), (result.stdout, result.stderr, (data/'logs/scriptfall.log').read_text())
        evidence = json.loads(output.read_text())
        loaded = Application.open(data/'scriptfall.db', log=lambda _: None)
        assert loaded.state.gold == 50 and loaded.state.economy_sequence == 2
        assert loaded.state.inventory == () and dict(loaded.state.materials)['scrap'] == 1
        loaded.close()
        evidence.update(save_reload=True, schema=8, foreign_cwd=True, executable=str(executable))
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(evidence, indent=2)+'\n')
        print(json.dumps(evidence))

if __name__ == '__main__': main()
