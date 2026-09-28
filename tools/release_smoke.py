"""Native title → create/continue → editor → campaign → quit acceptance.

Run create and continue as separate processes using the same --data directory.
Only host events and public Python commands drive gameplay; no saved fixture.
"""
import argparse
import json
from pathlib import Path
import sys
import pygame
from scriptfall.ui import app
from scriptfall.persistence.database import Database
from scriptfall.persistence.repositories import SaveRepository


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--phase',choices=('create','continue'),required=True)
    parser.add_argument('--data',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args(); args.data.mkdir(parents=True,exist_ok=True)
    real_get, real_flip, real_open, real_clock=pygame.event.get,pygame.display.flip,app.Application.open,pygame.time.Clock
    applications=[]; frame=0; last_id=0; seen=set(); paused_tick=None
    source=Path('scripts/examples/08_full_bot.py').read_text().replace('RUN_LIMIT = 3','RUN_LIMIT = 1')
    def opened(*a,**kw):
        result=real_open(*a,**kw); applications.append(result); return result
    app.Application.open=staticmethod(opened)
    class Clock:
        def __init__(self): self.clock=real_clock()
        def tick(self,fps): self.clock.tick(fps); return 250
    pygame.time.Clock=Clock
    def key(value,mod=0): return pygame.event.Event(pygame.KEYDOWN,key=value,mod=mod)
    def events():
        if not applications:
            if args.phase=='create':
                schedule={1:[key(pygame.K_RETURN)],2:[pygame.event.Event(pygame.TEXTINPUT,text='Nova'),key(pygame.K_RETURN),key(pygame.K_RETURN)],
                          3:[key(pygame.K_DOWN),key(pygame.K_RETURN)]}
            else: schedule={1:[key(pygame.K_RETURN)]}
            return real_get()+schedule.get(frame,[])
        game=applications[-1].simulation
        if frame>2000: raise AssertionError('Release campaign timeout')
        if game.world.completed_runs>= (1 if args.phase=='create' else 2):
            return real_get()+[pygame.event.Event(pygame.QUIT)]
        if args.phase=='create':
            schedule={5:[key(pygame.K_F4)],6:[key(pygame.K_a,pygame.KMOD_CTRL),pygame.event.Event(pygame.TEXTINPUT,text=source)],
                      7:[key(pygame.K_s,pygame.KMOD_CTRL),key(pygame.K_F5)],8:[key(pygame.K_F4)],
                      10:[key(pygame.K_ESCAPE)],12:[key(pygame.K_RETURN)]}
        else: schedule={3:[key(pygame.K_F5)]}
        return real_get()+schedule.get(frame,[])
    def flip():
        nonlocal frame,last_id,paused_tick
        real_flip()
        assert pygame.display.get_driver()=='cocoa'
        if frame in (0,3,7,11):
            pygame.image.save(pygame.display.get_surface(),str(args.output.with_suffix(f'.{frame}.png')))
        if applications:
            game=applications[-1].simulation
            for e in game.events.views():
                if e.id>last_id: seen.add(e.type); last_id=e.id
            if frame==10 and args.phase=='create': paused_tick=game.ticks
            if frame==11 and paused_tick is not None: assert game.ticks==paused_tick
        frame+=1
    pygame.event.get=events; pygame.display.flip=flip
    sys.argv=['scriptfall','--user-data',str(args.data),'--database',str(args.data/'scriptfall.db')]
    app.main()
    assert applications
    db=Database(args.data/'scriptfall.db'); state=SaveRepository(db).load(); db.close()
    assert state.name=='Nova' and state.class_id=='mage'
    assert state.completed_runs >= (1 if args.phase=='create' else 2)
    assert state.inventory or state.equipment
    script=args.data/'scripts'/state.character_id/'player.py'
    assert script.read_text()==source
    assert {'dungeon_entered','enemy_died','item_picked_up','item_equipped','dungeon_completed'}<=seen
    args.output.write_text(json.dumps(dict(phase=args.phase,driver='cocoa',frames=frame,
        character=state.character_id,name=state.name,class_id=state.class_id,level=state.level,
        completed=state.completed_runs,equipment=[i.id for _,i in state.equipment],
        inventory=[i.id for _,i in state.inventory],events=sorted(seen),script_preserved=True),indent=2)+'\n')
    print(args.output)


if __name__=='__main__': main()
