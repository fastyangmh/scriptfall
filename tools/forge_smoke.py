"""Native Cocoa forge/training/challenge input smoke using isolated declared saves."""
import argparse
from dataclasses import replace
import json
from pathlib import Path
from random import Random
import tempfile
import sys
import pygame
from balance_report import benchmark_state
from scriptfall.game.items.generation import generate_item
from scriptfall.game.items.models import Rarity
from scriptfall.persistence.database import Database
from scriptfall.persistence.repositories import SaveRepository
from scriptfall.persistence.mappers import logical_snapshot
from scriptfall.ui import app


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=Path('/private/tmp/scriptfall-mvp9-forge'))
    args=parser.parse_args();args.output.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as directory:
        path=Path(directory)/'forge.db'
        source=generate_item('oak_staff',Rarity.LEGENDARY,37,Random(1),power_weights=(('twin_flame',1),))
        target=generate_item('oak_staff',Rarity.LEGENDARY,37,Random(2),power_weights=(('frozen_heart',1),))
        rare=generate_item('copper_ring',Rarity.RARE,37,Random(3))
        spare=generate_item('iron_helmet',Rarity.RARE,37,Random(4))
        state=replace(benchmark_state('mage'),inventory=tuple(enumerate((source,target,rare,spare))),
                      materials=(('scrap',20),('arcane_dust',20),('legendary_essence',0)))
        database=Database(path,log=lambda _:None);SaveRepository(database).save(state);database.close()
        script=Path(directory)/'idle.py';script.write_text('def update():\n    pass\n')
        real_get,real_flip,real_clock,real_open=pygame.event.get,pygame.display.flip,pygame.time.Clock,app.Application.open
        apps=[];frame=0;seen=set();last=0;paused=None;driver=None
        def opened(*a,**kw):
            result=real_open(*a,**kw);apps.append(result);return result
        class FastClock:
            def __init__(self):self.clock=real_clock()
            def tick(self,fps):self.clock.tick(fps);return 250
        def key(value):return pygame.event.Event(pygame.KEYDOWN,key=value,mod=0)
        def events():
            schedule={2:pygame.K_g,4:pygame.K_RETURN,6:pygame.K_RETURN,
                8:pygame.K_p,10:pygame.K_RETURN,12:pygame.K_RETURN,
                14:pygame.K_DOWN,16:pygame.K_r,18:pygame.K_RETURN,20:pygame.K_RETURN,
                22:pygame.K_DOWN,24:pygame.K_s,26:pygame.K_RETURN,28:pygame.K_RETURN,
                30:pygame.K_g,32:pygame.K_i,34:pygame.K_RETURN,36:pygame.K_i,
                38:pygame.K_y,40:pygame.K_SPACE,80:pygame.K_F7,82:pygame.K_F8,84:pygame.K_F7,
                86:pygame.K_n,88:pygame.K_f}
            return ([key(schedule[frame])] if frame in schedule else [])+([pygame.event.Event(pygame.QUIT)] if frame>=110 else [])
        def flip():
            nonlocal frame,last,paused,driver
            real_flip();driver=pygame.display.get_driver();assert driver=='cocoa',driver
            game=apps[-1].simulation
            for event in game.events.views():
                if event.id>last:seen.add(event.type);last=event.id
            if frame==81:paused=game.ticks
            if frame==83:assert game.ticks==paused+1
            names={5:'salvage-confirm',11:'power-confirm',19:'reroll-confirm',50:'dummy',100:'challenge'}
            if frame in names:pygame.image.save(pygame.display.get_surface(),str(args.output/(names[frame]+'.png')))
            frame+=1
        pygame.event.get=events;pygame.display.flip=flip;pygame.time.Clock=FastClock;app.Application.open=staticmethod(opened)
        try:
            old_argv=sys.argv
            sys.argv=['scriptfall','--database',str(path),'--script',str(script),'--no-audio']
            app.main()
            sys.argv=old_argv
        finally:
            pygame.event.get=real_get;pygame.display.flip=real_flip;pygame.time.Clock=real_clock;app.Application.open=real_open
        expected={'item_salvaged','legendary_power_unlocked','legendary_power_applied','affix_rerolled','training_completed','dungeon_entered'}
        assert expected<=seen,expected-seen
        database=Database(path,log=lambda _:None);saved=SaveRepository(database).load();database.close()
        all_items=[i for _,i in saved.inventory+saved.equipment]
        assert source.id not in {i.id for i in all_items} and spare.id not in {i.id for i in all_items}
        assert next(i for i in all_items if i.id==target.id).legendary_power_id=='twin_flame'
        assert next(i for i in all_items if i.id==rare.id).reroll_count==1
        assert saved.runs[-1].challenge==1
        result=dict(driver=driver,frames=frame,events=sorted(seen),materials=dict(saved.materials),sequence=saved.crafting_sequence)
        (args.output/'results.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))


if __name__=='__main__':main()
