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
    parser.add_argument('--output', type=Path, default=Path('build/validation/economy-cocoa'))
    args = parser.parse_args(); args.output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='scriptfall-economy-cocoa-') as directory:
        data = Path(directory)
        fixture = Application.open(data/'scriptfall.db', new=True, log=lambda _: None)
        # Declared carried item: sell first, then buy with earned currency.
        fixture.simulation.items.inventory.add(generate_item('iron_helmet', Rarity.RARE, 10, Random(7)))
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
            if stage == 0:
                scriptfall.player.move_to(*NPCS['town:blacksmith'].position); proceed(1)
            elif stage == 1 and dist(scriptfall.player.position, NPCS['town:blacksmith'].position) <= 20:
                events.append(key(pygame.K_f)); proceed(2)
            elif stage == 2 and game.active_service == 'forge' and frame - stage_frame > 3:
                seen.add('blacksmith'); events.append(key(pygame.K_ESCAPE))
                proceed(3)
            elif stage == 3:
                if dist(scriptfall.player.position, NPCS['town:merchant'].position) <= 20:
                    events.append(key(pygame.K_f)); proceed(4)
                else:
                    scriptfall.player.move_to(*NPCS['town:merchant'].position)
            elif stage == 4 and game.active_service == 'merchant' and frame - stage_frame > 3:
                events += [key(pygame.K_s), key(pygame.K_RETURN), key(pygame.K_RETURN)]; proceed(5)
            elif stage == 5 and 'item_sold' in facts:
                assert game.economy.wallet.gold == 80
                seen.add('sell')
                events += [key(pygame.K_b), key(pygame.K_RETURN), key(pygame.K_RETURN)]; proceed(6)
            elif stage == 6 and 'item_bought' in facts and frame - stage_frame > 3:
                assert game.economy.wallet.gold == 50
                seen.add('buy'); events.append(key(pygame.K_ESCAPE))
                proceed(7)
            elif stage == 7:
                if dist(scriptfall.player.position, NPCS['town:dummy'].position) <= 20:
                    events.append(key(pygame.K_f)); proceed(8)
                else:
                    scriptfall.player.move_to(*NPCS['town:dummy'].position)
            elif stage == 8 and game.training.view.active:
                events.append(key(pygame.K_SPACE)); proceed(9)
            elif stage == 9 and game.training.view.duration > 11 and game.training.view.damage > 0:
                seen.add('dummy'); events.append(key(pygame.K_F4)); proceed(10)
            elif stage == 10 and windows[-1].visible and frame - stage_frame > 5:
                assert windows[-1].window and not windows[-1].fallback
                seen.add('programming')
                # Return focus to gameplay through the native window shell.
                windows[-1].main.focus()
                pygame.image.save(windows[-1].window.get_surface(), str(args.output/'programming.png'))
                proceed(11)
            elif stage == 11 and windows[-1].game_focused and frame - stage_frame > 2:
                events.append(key(pygame.K_i)); proceed(12)
            elif stage == 12 and frame - stage_frame > 5:
                assert panels[-1].open, 'Inventory input failed after restoring native game focus'
                seen.add('focus_input'); events += [key(pygame.K_i), key(pygame.K_r)]; proceed(13)
            elif stage == 13:
                if dist(scriptfall.player.position, NPCS['town:merchant'].position) <= 20:
                    events.append(key(pygame.K_f)); proceed(14)
                else:
                    scriptfall.player.move_to(*NPCS['town:merchant'].position)
            elif stage == 14 and game.active_service == 'merchant' and frame - stage_frame > 3:
                assert len(service_panels) == 2 and service_panels[-1].service == 'merchant'
                seen.add('restart_service'); events.append(pygame.event.Event(pygame.QUIT)); proceed(15)
            if frame > 800:
                raise AssertionError((stage, game.player.view().position, list(game.logs)[-10:]))
            return events
        def flip():
            nonlocal frame
            real_flip()
            assert pygame.display.get_driver() == 'cocoa'
            if stage in (2, 4, 6, 9, 10) and frame - stage_frame == 3:
                pygame.image.save(pygame.display.get_surface(), str(args.output/f'stage-{stage}.png'))
            frame += 1
        app.Application.open = staticmethod(open_app); app.ProgrammingWindow = programming; app.ItemPanel = item_panel; app.TownServicePanel = service_panel
        pygame.event.get = events; pygame.display.flip = flip; pygame.time.Clock = FastClock
        argv = sys.argv
        try:
            sys.argv = ['scriptfall','--play','--user-data',str(data),'--no-auto','--no-audio','--frames','850']
            app.main()
        finally:
            sys.argv = argv; app.Application.open = staticmethod(real_open); app.ProgrammingWindow = real_programming; app.ItemPanel = real_panel; app.TownServicePanel = real_service
            pygame.event.get = real_get; pygame.display.flip = real_flip; pygame.time.Clock = real_clock
        assert seen == {'blacksmith','sell','buy','dummy','programming','focus_input','restart_service'}, seen
        loaded = Application.open(data/'scriptfall.db', log=lambda _: None)
        assert loaded.state.gold == 50 and len(loaded.state.inventory) == 1
        loaded.close()
        evidence = dict(driver='cocoa', frames=frame, acceptance=sorted(seen), persisted_gold=50, schema=7)
        (args.output/'result.json').write_text(json.dumps(evidence, indent=2)+'\n')
        print(json.dumps(evidence))

if __name__ == '__main__': main()
