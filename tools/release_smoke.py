"""Native title → create/continue → editor → campaign → quit acceptance.

Run create and continue as separate processes using the same --data directory.
Only injected SDL host events and public Python commands drive gameplay; no
saved fixture. Native windows/focus are real; this is not physical-key testing.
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
    args.output.parent.mkdir(parents=True,exist_ok=True)
    real_get, real_flip, real_open, real_clock=pygame.event.get,pygame.display.flip,app.Application.open,pygame.time.Clock
    original_open=app.Application.__dict__['open']
    real_shell, real_panel, real_runtime=app.ProgrammingWindow,app.ItemPanel,app.ScriptRuntime
    applications=[]; shells=[]; panels=[]; runtimes=[]
    frame=0; last_id=0; seen=set(); stage='open_editor' if args.phase=='create' else 'start_script'
    stage_frame=0; pause_snapshot=None; pause_verified=False; resumed=False
    source=Path('scripts/examples/08_full_bot.py').read_text().replace('RUN_LIMIT = 3','RUN_LIMIT = 1')
    def opened(*a,**kw):
        result=real_open(*a,**kw); applications.append(result); return result
    app.Application.open=staticmethod(opened)
    def capture(factory, instances):
        def create(*a, **kw):
            instance=factory(*a, **kw); instances.append(instance); return instance
        return create
    app.ProgrammingWindow=capture(real_shell, shells)
    app.ItemPanel=capture(real_panel, panels)
    app.ScriptRuntime=capture(real_runtime, runtimes)
    class Clock:
        def __init__(self): self.clock=real_clock()
        def tick(self,fps): self.clock.tick(fps); return 250
    pygame.time.Clock=Clock
    def key(value, mod=0, window=None):
        return (pygame.event.Event(pygame.KEYDOWN, key=value, mod=mod, window=window),
                pygame.event.Event(pygame.KEYUP, key=value, mod=mod, window=window))
    def next_stage(value):
        nonlocal stage, stage_frame
        stage,stage_frame=value,frame
    def focused(shell, window):
        if not window.focused:
            window.focus()
            return False
        # Focus bookkeeping must arrive through the real SDL focus event.
        return shell.focused_id==window.id
    def events():
        pending=real_get()
        if not applications:
            if args.phase=='create':
                schedule={1:[*key(pygame.K_RETURN)],2:[pygame.event.Event(pygame.TEXTINPUT,text='Nova'),*key(pygame.K_RETURN),*key(pygame.K_RETURN)],
                          3:[*key(pygame.K_DOWN),*key(pygame.K_RETURN)]}
            else: schedule={1:[*key(pygame.K_RETURN)]}
            return pending+schedule.get(frame,[])
        game=applications[-1].simulation
        if frame>2000: raise AssertionError('Release campaign timeout')
        if game.world.completed_runs>= (1 if args.phase=='create' else 2):
            assert pause_verified and resumed
            return pending+[pygame.event.Event(pygame.QUIT)]
        shell=shells[-1]
        assert not shell.fallback, 'Native detached Programming is required'
        if stage!='campaign':
            assert frame-stage_frame<180, (stage, 'Release host stage timeout')
        if stage in ('open_editor', 'start_script', 'open_inventory'):
            if not focused(shell,shell.main): return pending
            if stage=='open_editor':
                next_stage('edit')
                return pending+list(key(pygame.K_F4,window=shell.main))
            if stage=='start_script':
                next_stage('open_inventory')
                return pending+list(key(pygame.K_F5,window=shell.main))
            assert not shell.visible and runtimes[-1].executions>0
            next_stage('paused')
            return pending+list(key(pygame.K_i,window=shell.main))
        if stage=='edit':
            if not shell.visible or not focused(shell,shell.window): return pending
            next_stage('save_run')
            return pending+list(key(pygame.K_a,pygame.KMOD_CTRL,shell.window))+[
                pygame.event.Event(pygame.TEXTINPUT,text=source,window=shell.window)]
        if stage=='save_run':
            assert shell.ui.editor.text==source
            next_stage('close_editor')
            return pending+list(key(pygame.K_s,pygame.KMOD_CTRL,shell.window))+list(key(pygame.K_F5,window=shell.window))
        if stage=='close_editor':
            assert not shell.ui.editor.dirty and shell.ui.editor.path.read_text()==source
            next_stage('open_inventory')
            return pending+[pygame.event.Event(pygame.WINDOWCLOSE,window=shell.window)]
        if stage=='paused' and frame-stage_frame>=3:
            assert pause_verified
            next_stage('campaign')
            return pending+list(key(pygame.K_i,window=shell.main))
        return pending
    def flip():
        nonlocal frame,last_id,pause_snapshot,pause_verified,resumed
        real_flip()
        assert pygame.display.get_driver()=='cocoa'
        if frame in (0,3,7,11):
            pygame.image.save(pygame.display.get_surface(),str(args.output.with_suffix(f'.{frame}.png')))
        if applications:
            game=applications[-1].simulation
            for e in game.events.views():
                if e.id>last_id: seen.add(e.type); last_id=e.id
            if stage=='paused':
                assert panels[-1].open, 'Character Inventory did not open'
                current=(game.ticks,runtimes[-1].executions)
                if pause_snapshot is None:
                    pause_snapshot=current
                    pygame.image.save(pygame.display.get_surface(),str(args.output.with_suffix('.paused.png')))
                else:
                    assert current==pause_snapshot, 'Management must freeze both simulation and Python'
                    pause_verified=True
            elif stage=='campaign':
                assert not panels[-1].open
                resumed=game.ticks>pause_snapshot[0] and runtimes[-1].executions>pause_snapshot[1]
        frame+=1
    pygame.event.get=events; pygame.display.flip=flip
    saved_argv=sys.argv
    try:
        sys.argv=['scriptfall','--user-data',str(args.data),'--database',str(args.data/'scriptfall.db')]
        app.main()
    finally:
        sys.argv=saved_argv
        app.Application.open=original_open
        app.ProgrammingWindow,app.ItemPanel,app.ScriptRuntime=real_shell,real_panel,real_runtime
        pygame.event.get,pygame.display.flip,pygame.time.Clock=real_get,real_flip,real_clock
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
        inventory=[i.id for _,i in state.inventory],events=sorted(seen),script_preserved=True,
        management_paused_simulation_and_python=pause_verified,management_resumed=resumed,
        input_kind='injected SDL events with explicit window identity and real native focus',
        physical_keyboard_test=False),indent=2)+'\n')
    print(args.output)


if __name__=='__main__': main()
