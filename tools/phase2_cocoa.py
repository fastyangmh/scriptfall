"""Native Cocoa acceptance through public movement and ordinary service input."""
import argparse
from math import dist
import json
from pathlib import Path
from random import Random
import sys
import tempfile
import pygame
import scriptfall
from scriptfall.application import Application
from scriptfall.game.items.generation import generate_item
from scriptfall.game.items.models import Rarity
from scriptfall.game.town import NPCS
from scriptfall.ui import app


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=Path('build/validation/phase2-cocoa'))
    args = parser.parse_args(); args.output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='scriptfall-economy-cocoa-') as directory:
        data = Path(directory)
        fixture = Application.open(data/'scriptfall.db', new=True, seed=124, log=lambda _: None)
        # Declared carried item: sell first, then buy with earned currency.
        fixture.simulation.items.inventory.add(generate_item('iron_helmet', Rarity.RARE, 10, Random(7)))
        fixture.simulation.items.inventory.add(generate_item('iron_sword', Rarity.COMMON, 1, Random(8)))
        fixture.simulation.crafting.balances['scrap'] = 10
        fixture.close()
        real_get, real_flip, real_clock, real_open = pygame.event.get, pygame.display.flip, pygame.time.Clock, app.Application.open
        real_programming = app.ProgrammingWindow
        real_panel = app.ItemPanel
        real_service = app.TownServicePanel
        panels, service_panels = [], []
        opened, windows = [], []
        frame = stage = 0
        stage_frame = 0
        seen = set()
        def open_app(*a, **kw):
            instance = real_open(*a, **kw); opened.append(instance); return instance
        def service_panel(*a, **kw):
            instance = real_service(*a, **kw); service_panels.append(instance); return instance
        def item_panel(*a, **kw):
            instance = real_panel(*a, **kw); panels.append(instance); return instance
        def programming(*a, **kw):
            instance = real_programming(*a, **kw); windows.append(instance); return instance
        class FastClock:
            def __init__(self): self.clock = real_clock()
            def tick(self, fps): self.clock.tick(fps); return 100
        def key(value):
            return pygame.event.Event(pygame.KEYDOWN, key=value, mod=0, window=windows[-1].main if windows else None)
        def events():
            nonlocal stage, stage_frame
            events = real_get()
            if not opened: return events
            game = opened[-1].simulation
            facts = {e.type for e in game.events.views()}
            def proceed(value):
                nonlocal stage, stage_frame
                stage, stage_frame = value, frame
            def near(id):
                npc = NPCS['town:' + id]
                if dist(scriptfall.player.position, npc.position) <= 20: return True
                scriptfall.player.move_to(*npc.position)
                return False
            if stage == 0 and near('merchant'):
                events.append(key(pygame.K_f)); proceed(1)
            elif stage == 1 and game.active_service == 'merchant' and frame - stage_frame > 3:
                events += [key(pygame.K_s), key(pygame.K_RETURN), key(pygame.K_RETURN)]; proceed(2)
            elif stage == 2 and 'item_sold' in facts:
                assert game.economy.wallet.gold == 80
                events += [key(pygame.K_c), key(pygame.K_RETURN), key(pygame.K_RETURN)]; proceed(3)
            elif stage == 3 and game.consumables.quantities['health_potion'] == 1:
                assert game.economy.wallet.gold == 65
                seen.add('potion_purchase'); events.append(key(pygame.K_ESCAPE)); proceed(4)
            elif stage == 4 and near('blacksmith'):
                events.append(key(pygame.K_f)); proceed(5)
            elif stage == 5 and game.active_service == 'forge' and frame - stage_frame > 3:
                events.append(key(pygame.K_h)); proceed(6)
            elif stage == 6 and frame - stage_frame > 3:
                panel = service_panels[-1]
                assert panel.enhancing
                command, lines = panel.enhancement.preview(game.snapshot())
                assert any('Requirements satisfied' in line for line in lines)
                seen.add('enhancement_preview')
                events += [key(pygame.K_RETURN), key(pygame.K_RETURN)]; proceed(7)
            elif stage == 7 and 'item_enhanced' in facts:
                assert game.economy.wallet.gold == 55
                seen.add('enhancement'); events += [key(pygame.K_ESCAPE), key(pygame.K_i)]; proceed(8)
            elif stage == 8 and frame - stage_frame > 3:
                assert panels[-1].open
                events.append(key(pygame.K_RETURN)); proceed(9)
            elif stage == 9 and game.items.equipment.items():
                assert game.items.equipment.items()[0][1].enhancement_level == 1
                seen.add('equip'); events += [key(pygame.K_i), key(pygame.K_F4)]; proceed(10)
            elif stage == 10 and windows[-1].visible and frame - stage_frame > 5:
                assert windows[-1].window and not windows[-1].fallback
                seen.add('programming')
                pygame.image.save(windows[-1].window.get_surface(), str(args.output/'programming.png'))
                windows[-1].main.focus(); proceed(11)
            elif stage == 11 and windows[-1].game_focused and frame - stage_frame > 2:
                events.append(key(pygame.K_i)); proceed(12)
            elif stage == 12 and frame - stage_frame > 3:
                assert panels[-1].open
                seen.add('focus_input'); events.append(key(pygame.K_i)); proceed(13)
            elif stage == 13:
                if dist(scriptfall.player.position, (200,136)) > 16:
                    scriptfall.player.move_to(200,136)
                else:
                    events.append(key(pygame.K_f)); proceed(14)
            elif stage == 14 and game.world.kind == 'dungeon':
                seen.add('dungeon')
                scriptfall.player.explore(); proceed(15)
            elif stage == 15 and game.player.hp >= game.player.max_hp:
                scriptfall.player.explore()
            elif stage == 15 and 0 < game.player.hp < game.player.max_hp:
                game.clear_navigation()
                events.append(key(pygame.K_h)); proceed(16)
            elif stage == 16 and 'consumable_used' in facts:
                assert game.consumables.quantities['health_potion'] == 0
                seen.add('potion_use')
                # Restart is the existing save-and-return-to-town path for interrupted encounters.
                events.append(key(pygame.K_r)); proceed(17)
            elif stage == 17 and game.world.kind == 'town' and frame - stage_frame > 3:
                assert game.items.equipment.items()[0][1].enhancement_level == 1
                assert game.consumables.cooldowns['health_potion'] > 0
                seen.add('save_reload'); events.append(pygame.event.Event(pygame.QUIT)); proceed(18)
            if frame > 1800:
                raise AssertionError((stage, game.player.view().position, list(game.logs)[-10:]))
            return events
        def flip():
            nonlocal frame
            real_flip()
            assert pygame.display.get_driver() == 'cocoa'
            if stage in (3, 6, 7, 10, 16) and frame - stage_frame == 3:
                pygame.image.save(pygame.display.get_surface(), str(args.output/f'stage-{stage}.png'))
            frame += 1
        app.Application.open = staticmethod(open_app); app.ProgrammingWindow = programming; app.ItemPanel = item_panel; app.TownServicePanel = service_panel
        pygame.event.get = events; pygame.display.flip = flip; pygame.time.Clock = FastClock
        argv = sys.argv
        try:
            sys.argv = ['scriptfall','--play','--user-data',str(data),'--no-auto','--no-audio','--frames','1850']
            app.main()
        finally:
            sys.argv = argv; app.Application.open = staticmethod(real_open); app.ProgrammingWindow = real_programming; app.ItemPanel = real_panel; app.TownServicePanel = real_service
            pygame.event.get = real_get; pygame.display.flip = real_flip; pygame.time.Clock = real_clock
        assert seen == {'potion_purchase','enhancement_preview','enhancement','equip','programming','focus_input','dungeon','potion_use','save_reload'}, seen
        loaded = Application.open(data/'scriptfall.db', log=lambda _: None)
        assert loaded.state.gold == 55 and loaded.state.equipment[0][1].enhancement_level == 1
        assert loaded.state.consumables[0][1] == 0 and loaded.state.consumables[0][2] > 0
        loaded.close()
        evidence = dict(driver='cocoa', frames=frame, acceptance=sorted(seen), persisted_gold=55, schema=8)
        (args.output/'result.json').write_text(json.dumps(evidence, indent=2)+'\n')
        print(json.dumps(evidence))

if __name__ == '__main__': main()
