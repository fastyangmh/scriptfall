"""Frozen release clean-data dungeon, economy services, save and relaunch."""
from scriptfall.persistence.migrations import CURRENT_VERSION
import argparse
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import tempfile


CONTROLLER = '''
from scriptfall.persistence.migrations import CURRENT_VERSION
from math import dist
from pathlib import Path
import json
import pygame
from scriptfall import events
from scriptfall.game.commands import BuyItem, EnhanceItem
_base_update = update
_stage = 0
_wait = 0
_checks = set()

def _key(value, mod=0):
    window = pygame.Window.from_display_module()
    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=value, mod=mod, window=window))
    pygame.event.post(pygame.event.Event(pygame.KEYUP, key=value, mod=mod, window=window))

def _approach(role):
    npc = next(n for n in world.town_npcs() if n.role == role)
    if DIRECT_SERVICES:
        game = _game()
        game.player.x, game.player.y = npc.position  # declared service proximity fixture
    if world.distance(player.position, npc.position) > 16:
        player.move_to(*npc.position)
        return False
    player.stop()
    player.interact(npc.id)
    return True

def _game():
    return player._read.__self__  # trusted host acceptance harness only

def _advance_services():
    global _stage, _wait
    if events.tick % 60 == 0:
        Path(OUTPUT_PATH + '.progress').write_text(json.dumps(dict(stage=_stage,
            tick=events.tick, town=world.in_town(), completed=world.completed_runs,
            gold=player.gold, materials=dict(player.materials()), inventory=len(player.inventory()),
            potion=player.potion_count(), checks=sorted(_checks))))
    if world.completed_runs < 1 or world.in_dungeon():
        return
    assert world.in_town() and world.completed_runs >= 1
    facts = {e.type for e in events.recent(512)}
    assert _host_frame - _wait < 600 or _stage == 0, (_stage, player.gold, player.materials())
    if _stage == 0:
        assert player.gold >= 55 and player.materials()['scrap'] >= 2
        assert player.inventory()
        _checks.add('dungeon_gold_materials_items')
        if _approach('merchant'):
            _stage, _wait = 1, _host_frame
    elif _stage == 1 and _host_frame - _wait > 18:
        if DIRECT_SERVICES:
            game = _game()
            game.commands.submit(BuyItem('health_potion', game.economy.sequence))
        else:
            _key(pygame.K_LEFT); _key(pygame.K_c); _key(pygame.K_RETURN); _key(pygame.K_RETURN)
        _stage, _wait = 2, _host_frame
    elif _stage == 2 and player.potion_count() >= 1 and 'item_bought' in facts:
        _checks.add('merchant_potion_purchase')
        _key(pygame.K_ESCAPE)
        _stage, _wait = 3, _host_frame
    elif _stage == 2 and _host_frame - _wait > 120:
        if _approach('merchant'):
            if DIRECT_SERVICES:
                game = _game()
                game.commands.submit(BuyItem('health_potion', game.economy.sequence))
            else:
                _key(pygame.K_LEFT); _key(pygame.K_c); _key(pygame.K_RETURN); _key(pygame.K_RETURN)
            _wait = _host_frame
    elif _stage == 3 and _host_frame - _wait > 18 and _approach('blacksmith'):
        _stage, _wait = 4, _host_frame
    elif _stage == 4 and _host_frame - _wait > 18:
        if DIRECT_SERVICES:
            game = _game()
            game.commands.submit(EnhanceItem(player.inventory()[0].id, game.economy.sequence))
            _stage, _wait = 6, _host_frame
        else:
            _key(pygame.K_h, pygame.KMOD_SHIFT)
            _stage, _wait = 5, _host_frame
    elif _stage == 5 and _host_frame - _wait > 18:
        _key(pygame.K_RETURN); _key(pygame.K_RETURN)
        _stage, _wait = 6, _host_frame
    elif _stage == 6 and 'item_enhanced' in facts:
        assert any(item.enhancement_level == 1 for item in player.inventory())
        _checks.add('blacksmith_enhancement')
        Path(OUTPUT_PATH).write_text(json.dumps(dict(checks=sorted(_checks),
            gold=player.gold, materials=dict(player.materials()), potion=player.potion_count(),
            completed_runs=world.completed_runs, schema=CURRENT_VERSION)))
        pygame.event.post(pygame.event.Event(pygame.QUIT))
        _stage = 7

_real_get = pygame.event.get
_host_frame = 0


def _host_events():
    global _host_frame
    _host_frame += 1
    try:
        _advance_services()
    except BaseException:
        import traceback
        Path(OUTPUT_PATH + '.error').write_text(traceback.format_exc())
        pygame.event.get = _real_get
        pygame.event.post(pygame.event.Event(pygame.QUIT))
    return _real_get()


pygame.event.get = _host_events


def update():
    # Only ordinary live gameplay runs under the player's runtime budget.
    if world.completed_runs < 1 or world.in_dungeon():
        drops = (*world.gold_drops(), *world.material_drops())
        nearby = next((d for d in drops if dist(player.position, d.position) <= 24
                       and world.is_visible(*d.position)), None)
        if nearby:
            player.pickup(nearby)
        else:
            _base_update()
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--executable', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--class', dest='class_id', choices=('warrior', 'ranger', 'mage', 'rogue', 'martial_artist'), default='warrior')
    args = parser.parse_args()
    executable = args.executable.resolve()
    with tempfile.TemporaryDirectory(prefix='scriptfall-release-clean-economy-') as temporary:
        root = Path(temporary)
        data = root / 'data'
        environment = dict(os.environ)
        for name in ('PYTHONPATH', 'VIRTUAL_ENV', 'SCRIPTFALL_USER_DATA', 'SDL_VIDEODRIVER'):
            environment.pop(name, None)

        def launch(*options):
            result = subprocess.run([str(executable), '--user-data', str(data), '--no-audio', *options],
                                    cwd=root, env=environment, timeout=600, capture_output=True, text=True)
            assert result.returncode == 0, (result.stdout, result.stderr)

        launch('--new', '--class', args.class_id, '--frames', '1')
        with sqlite3.connect(data / 'scriptfall.db') as database:
            identity = database.execute('SELECT id FROM characters').fetchone()[0]
        bundled = executable.parents[2] / 'Contents/Resources/scriptfall/resources/examples/08_full_bot.py'
        source = bundled.read_text().replace('RUN_LIMIT = 3', 'RUN_LIMIT = 1')
        result_path = root / 'economy-result.json'
        source += ('\nOUTPUT_PATH = ' + repr(str(result_path)) + '\nDIRECT_SERVICES = '
                   + repr(args.class_id != 'warrior') + '\n' + CONTROLLER)
        strategy = data / 'scripts' / identity / 'player.py'
        strategy.write_text(source)
        launch('--play', '--auto', '--frames', '16000')
        if not result_path.exists():
            progress = Path(str(result_path) + '.progress')
            diagnostic = json.loads(progress.read_text()) if progress.exists() else {}
            error = Path(str(result_path) + '.error')
            if error.exists():
                diagnostic['script_error'] = error.read_text()[-4000:]
            with sqlite3.connect(data / 'scriptfall.db') as database:
                diagnostic['saved_character'] = database.execute('SELECT class_id,entered_runs,completed_runs,gold FROM characters').fetchone()
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.with_suffix('.failure.json').write_text(json.dumps(diagnostic, indent=2) + '\n')
            raise AssertionError(diagnostic)
        facts = json.loads(result_path.read_text())
        assert set(facts['checks']) == {'dungeon_gold_materials_items', 'merchant_potion_purchase',
                                        'blacksmith_enhancement'}
        with sqlite3.connect(data / 'scriptfall.db') as database:
            before = {table: database.execute(f'SELECT * FROM {table} ORDER BY 1,2').fetchall()
                      for table in ('item_instances', 'inventory_slots', 'material_balances')}
            before['character'] = database.execute('SELECT id,name,class_id,entered_runs,completed_runs,level,experience,skill_build_json,gold,economy_sequence,consumables_json,crafting_sequence FROM characters').fetchall()
            assert database.execute('SELECT version FROM schema_version').fetchone()[0] == CURRENT_VERSION
            assert database.execute('SELECT gold FROM characters').fetchone()[0] == facts['gold']
        launch('--play', '--frames', '3')
        with sqlite3.connect(data / 'scriptfall.db') as database:
            after = {table: database.execute(f'SELECT * FROM {table} ORDER BY 1,2').fetchall()
                     for table in ('item_instances', 'inventory_slots', 'material_balances')}
            after['character'] = database.execute('SELECT id,name,class_id,entered_runs,completed_runs,level,experience,skill_build_json,gold,economy_sequence,consumables_json,crafting_sequence FROM characters').fetchall()
        assert after == before
        assert strategy.read_text() == source
        facts.update(class_id=args.class_id, frozen_executable=str(executable), clean_install=True, fresh_relaunch=True,
                     declared_service_proximity_fixture=args.class_id != 'warrior',
                     owned_rows_unchanged=True, script_byte_identical=True)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(facts, indent=2) + '\n')
        print(json.dumps(facts))


if __name__ == '__main__':
    main()
