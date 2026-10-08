"""Native Cocoa build panel/command/persistence smoke with isolated user data."""
import argparse
import json
from pathlib import Path
import sys
import pygame
from scriptfall.ui import app
from scriptfall.scripting.api import PlayerAPI
from scriptfall.application import Application
from scriptfall.ui.bindings import KEYMAP


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    assert not args.data.exists(), 'Choose a new isolated user-data directory'
    args.output.parent.mkdir(parents=True,exist_ok=True)
    opened=[];frame=0;before=None
    original_open=app.Application.__dict__['open']
    real_open=app.Application.open;real_get=pygame.event.get;real_flip=pygame.display.flip
    def open_app(*a,**kw):
        result=real_open(*a,**kw);opened.append(result);return result
    def key(k):return pygame.event.Event(pygame.KEYDOWN,key=k,mod=0)
    def tap(k):return [key(k), pygame.event.Event(pygame.KEYUP,key=k)]
    def events():
        schedule={2:tap(KEYMAP.key('build_panel')),4:[key(pygame.K_DOWN)]*4,
                  6:[key(pygame.K_RETURN)],8:[key(pygame.K_4),key(pygame.K_e)],
                  12:tap(KEYMAP.key('build_panel')),18:tap(KEYMAP.key('build_panel')),24:tap(KEYMAP.key('build_panel'))}
        return real_get()+schedule.get(frame,[])
    def flip():
        nonlocal frame,before
        real_flip()
        assert pygame.display.get_driver()=='cocoa', 'Native Cocoa is required'
        game=opened[-1].simulation
        if frame==10:
            assert game.skills.ranks['burning_soul']==1
            assert game.skills.slots[3]=='burning_soul'
            pygame.image.save(pygame.display.get_surface(),str(args.output.with_suffix('.png')))
        if frame==14:
            player=PlayerAPI(game.snapshot,game.commands.submit)
            player.upgrade_skill('burning_soul')
        if frame==22:
            assert game.skills.ranks['burning_soul']==2
            before=(dict(game.skills.ranks),tuple(game.skills.slots),game.skills.skill_points)
        frame+=1
    app.Application.open=staticmethod(open_app);pygame.event.get=events;pygame.display.flip=flip
    saved_argv=sys.argv
    try:
        sys.argv=['scriptfall','--new','--class','mage','--user-data',str(args.data),
                  '--no-audio','--no-auto','--frames','30']
        app.main()
    finally:
        sys.argv=saved_argv;app.Application.open=original_open
        pygame.event.get=real_get;pygame.display.flip=real_flip
    loaded=Application.open(args.data/'scriptfall.db',log=lambda _:None)
    try:
        assert before==(loaded.simulation.skills.ranks,tuple(loaded.simulation.skills.slots),loaded.simulation.skills.skill_points)
        args.output.write_text(json.dumps(dict(driver='cocoa',frames=frame,manual_learning=True,
            manual_equip=True,python_upgrade=True,persistence=True,rank=loaded.simulation.skills.ranks['burning_soul'],
            slots=loaded.simulation.skills.slots,points=loaded.simulation.skills.skill_points),indent=2)+'\n')
    finally:loaded.close()
    print(f'Native Cocoa build smoke passed: {args.output}')


if __name__=='__main__':main()
