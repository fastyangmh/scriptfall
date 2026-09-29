"""Frozen Cocoa UI enhancement/potion acceptance with bundled definitions."""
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
from scriptfall.game.consumables import CONSUMABLES
from scriptfall.game.enhancement import ENHANCEMENT_CAP
from scriptfall.game.items.materials import MATERIAL_NAMES
stage = 0
wait = 0

def key(k):
    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=k, mod=0))

def approach(role):
    npc = next(n for n in world.town_npcs() if n.role == role)
    if world.distance(player.position, npc.position) > 16:
        player.move_to(*npc.position); return False
    player.interact(npc.id); return True

def update():
    global stage, wait
    assert pygame.display.get_driver() == 'cocoa'
    assert ENHANCEMENT_CAP == 5 and CONSUMABLES['health_potion'].max_stack == 5
    assert MATERIAL_NAMES == {'scrap': 'Scrap', 'arcane_dust': 'Arcane Dust'}
    facts = {e.type for e in events.recent(512)}
    if stage == 0 and approach('merchant'):
        stage = 1; wait = events.tick
    elif stage == 1 and events.tick - wait > 12:
        key(pygame.K_s); key(pygame.K_RETURN); key(pygame.K_RETURN); stage = 2
    elif stage == 2 and 'item_sold' in facts:
        assert player.gold == 80
        key(pygame.K_c); key(pygame.K_RETURN); key(pygame.K_RETURN); stage = 3
    elif stage == 3 and player.potion_count() == 1:
        assert player.gold == 65
        key(pygame.K_ESCAPE); stage = 4; wait = events.tick
    elif stage == 4 and events.tick - wait > 12 and approach('blacksmith'):
        stage = 5; wait = events.tick
    elif stage == 5 and events.tick - wait > 12:
        key(pygame.K_h); stage = 6; wait = events.tick
    elif stage == 6 and events.tick - wait > 12:
        key(pygame.K_RETURN); key(pygame.K_RETURN); stage = 7
    elif stage == 7 and 'item_enhanced' in facts:
        assert player.gold == 55 and player.inventory()[0].enhancement_level == 1
        key(pygame.K_ESCAPE); stage = 8; wait = events.tick
    elif stage == 8 and events.tick - wait > 12:
        player.equip(player.inventory()[0]); stage = 9
    elif stage == 9 and player.equipment()['weapon']:
        assert player.equipment()['weapon'].name.endswith(' +1')
        if world.distance(player.position, (200,136)) > 16:
            player.move_to(200,136)
        else:
            world.enter_dungeon(seed=124); stage = 10
    elif stage == 10 and world.in_dungeon():
        if player.hp >= player.max_hp:
            player.explore()
        else:
            player.stop(); key(pygame.K_h); stage = 11
    elif stage == 11 and 'consumable_used' in facts:
        assert player.potion_count() == 0
        assert player.consumables()[0].remaining_cooldown > 0
        key(pygame.K_F4); stage = 12; wait = events.tick
    elif stage == 12 and events.tick - wait > 60:
        Path(OUTPUT_PATH).write_text(json.dumps(dict(driver='cocoa', gold=player.gold,
            enhancement=player.equipment()['weapon'].enhancement_level, potion_quantity=player.potion_count(),
            cooldown=player.consumables()[0].remaining_cooldown, bundled_definitions=True,
            merchant_ui=True, blacksmith_ui=True, potion_manual_input=True)))
        pygame.event.post(pygame.event.Event(pygame.QUIT)); stage = 13
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--executable', required=True, type=Path)
    parser.add_argument('--output', type=Path, default=Path('build/validation/phase2-packaged.json'))
    args = parser.parse_args(); executable = args.executable.resolve()
    with tempfile.TemporaryDirectory(prefix='scriptfall-phase2-frozen-') as directory:
        root = Path(directory); data = root/'data'; data.mkdir()
        fixture = Application.open(data/'scriptfall.db', new=True, seed=124, log=lambda _: None)
        fixture.simulation.items.inventory.add(generate_item('iron_helmet', Rarity.RARE, 10, Random(7)))
        fixture.simulation.items.inventory.add(generate_item('iron_sword', Rarity.COMMON, 1, Random(8)))
        fixture.simulation.crafting.balances['scrap'] = 10
        fixture.close()
        script = root/'controller.py'; output = root/'result.json'
        script.write_text('OUTPUT_PATH = ' + repr(str(output)) + '\n' + CONTROLLER)
        env = dict(os.environ)
        for key in ('PYTHONPATH','VIRTUAL_ENV','SCRIPTFALL_USER_DATA','SDL_VIDEODRIVER'): env.pop(key, None)
        result = subprocess.run([str(executable),'--play','--user-data',str(data),'--script',str(script),
            '--auto','--no-audio','--frames','3000'], cwd=root, env=env, timeout=100, capture_output=True, text=True)
        assert result.returncode == 0, (result.stdout, result.stderr)
        assert output.exists(), (result.stdout, result.stderr, (data/'logs/scriptfall.log').read_text())
        evidence = json.loads(output.read_text())
        loaded = Application.open(data/'scriptfall.db', log=lambda _: None)
        assert loaded.state.gold == 55 and loaded.state.economy_sequence == 3
        assert loaded.state.equipment[0][1].enhancement_level == 1
        assert loaded.state.consumables[0][1] == 0 and loaded.state.consumables[0][2] > 0
        loaded.close()
        evidence.update(save_reload=True, schema=8, foreign_cwd=True, executable=str(executable))
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(evidence, indent=2)+'\n'); print(json.dumps(evidence))

if __name__ == '__main__': main()
