"""Trusted source/frozen Cocoa acceptance strategy. Uses real NSEvents and the OS
clipboard. Separate from product code; only edits its explicit temporary script.
Not a physical keyboard, IME composition, or multi-monitor human playtest.
"""
import atexit
import ctypes as C
import gc
import json
import os
from pathlib import Path
import subprocess
import sys
from time import perf_counter
import pygame
from scriptfall.ui.programming_window import ProgrammingWindow
from scriptfall.ui.character_workspace import CharacterWorkspace
from scriptfall.ui.game_screen import GameScreen
from scriptfall.scripting.runtime import ScriptRuntime

exec(Path(os.environ['SCRIPTFALL_NATIVE_HELPER']).read_text().split('\nimport gc\n')[0])
real_get = pygame.event.get
frame = 0
facts = {}
frame_times = []
render_times = []
last_frame = None
main_render_times = []
from scriptfall.ui import app as _host
_main_draw_hooks = []


def _hook_main_draw(owner, observe):
    """Keep each active presentation route observable by extending controllers."""
    original = owner.draw
    def measured_draw(*args, **kwargs):
        start = perf_counter()
        result = original(*args, **kwargs)
        observe((perf_counter() - start) * 1000, args, kwargs)
        return result
    _main_draw_hooks.append((owner, original))
    owner.draw = measured_draw


def _restore_main_draw_hooks():
    while _main_draw_hooks:
        owner, original = _main_draw_hooks.pop()
        owner.draw = original


atexit.register(_restore_main_draw_hooks)
for _draw_owner in (_host, GameScreen, CharacterWorkspace):
    _hook_main_draw(_draw_owner, lambda elapsed, args, kwargs: main_render_times.append(elapsed))
SNIPPET = 'from scriptfall import player\ndef update():\n    print("detached")\n'
UNICODE = '# 自動戰鬥\r\nwasd1234\r\n'


def hold(text, code, down):
    app = send(objc.objc_getClass(b'NSApplication'),'sharedApplication')
    event = cg.CGEventCreateKeyboardEvent(None,code,down)
    raw = text.encode('utf-16-le'); buf = (C.c_uint16*(len(raw)//2)).from_buffer_copy(raw)
    cg.CGEventKeyboardSetUnicodeString(event,len(buf),buf)
    ns = send(objc.objc_getClass(b'NSEvent'),'eventWithCGEvent:',(event,),(C.c_void_p,))
    send(app,'sendEvent:',(ns,),(C.c_void_p,),None); cg.CFRelease(event)


def paste(value):
    subprocess.run(['/usr/bin/pbcopy'],input=value.encode('utf-8'),check=True)
    native('a',0,1<<20); native('v',9,1<<20)


def events():
    global frame,last_frame,position,ticks,retained,paused_ticks,maximized_size
    shells=[o for o in gc.get_objects() if isinstance(o,ProgrammingWindow)]
    runtimes=[o for o in gc.get_objects() if isinstance(o,ScriptRuntime)]
    if not shells or not runtimes: return real_get()
    shell=shells[0]; ui=shell.ui; runtime=runtimes[-1]
    import scriptfall
    from scriptfall.game.simulation import Simulation
    game=next(o for o in gc.get_objects() if isinstance(o,Simulation))
    frame+=1
    now=perf_counter()
    if last_frame is not None: frame_times.append((now-last_frame)*1000)
    last_frame=now
    if shell.visible: render_times.append(shell.render_ms)
    assert pygame.display.get_driver()=='cocoa'
    if frame==1:
        ui.editor.path.with_name('acceptance-started.json').write_text('{}')
        send(send(objc.objc_getClass(b'NSApplication'),'sharedApplication'),'activateIgnoringOtherApps:',(True,),(C.c_bool,),None)
        shell.main.focus()
    if frame==2:
        position=game.snapshot().player.position; ticks=game.ticks
        native('',118)  # F4
    if frame==6:
        assert shell.visible and shell.window.id!=shell.main.id
        assert pygame.display.get_surface().get_size()==(1280,720)
        facts['two_native_windows']=True
        native('a',0,1<<20); native('w',13)
    if frame==10:
        assert ui.editor.text=='w',repr(ui.editor.text)
        assert game.snapshot().player.position==position
        facts['native_typing_focus_isolation']=True
        paste(UNICODE)
    if frame==14:
        assert ui.editor.text==UNICODE.replace('\r\n','\n')
        native('a',0,1<<20); native('c',8,1<<20)
    if frame==18:
        assert subprocess.check_output(['/usr/bin/pbpaste']).decode('utf-8')==ui.editor.text
        native('x',7,1<<20)
    if frame==22:
        assert ui.editor.text==''; native('z',6,1<<20)
    if frame==26:
        assert ui.editor.text==UNICODE.replace('\r\n','\n'); native('z',6,(1<<20)|(1<<17))
    if frame==30:
        assert ui.editor.text==''
        facts['external_unicode_clipboard_copy_cut_paste_undo_redo']=True
        paste(SNIPPET)
    if frame==34:
        assert ui.editor.text==SNIPPET
        native('s',1,1<<20); native('',96)  # Save, Run
    if frame==42:
        assert runtime.state.value=='Running' and runtime.executions>0 and not runtime.last_error
        assert ui.editor.path.read_text()==SNIPPET
        assert game.ticks>ticks
        facts['save_reload_and_game_continues']=True
        shell.main.focus()
    if frame==44:
        dummy = scriptfall.world.training_dummy()
        game.player.x, game.player.y = dummy.position  # declared proximity fixture
        native('e',14)  # current town-dummy interaction
    if frame==46:
        assert shell.game_focused and not ui.focused
        position=game.snapshot().player.position; hold('',126,True)
    if frame==52:
        hold('',126,False)
        assert game.snapshot().player.position[1]<position[1],(position,game.snapshot().player.position)
        facts['game_movement_focus_restored']=True
    if frame==54: native(' ',49)
    if frame==58:
        assert game.training.view.hits > 0
        facts['native_manual_combat']=True
        native('',101)  # F9 stops script/manual target
    if frame==60: shell.window.focus()
    if frame==64:
        position=game.snapshot().player.position
        native('a',0,1<<20); native('wasd1234_ = + : () [] {} ! #',0)
    if frame==70:
        assert game.snapshot().player.position==position
        assert 'wasd1234' in ui.editor.text
        retained=(ui.editor.text,ui.editor.cursor,ui.editor.anchor,list(ui.editor._undo),list(ui.editor._redo),ui.editor.scroll)
        send(shell.window.handle,'performClose:',(None,),(C.c_void_p,),None)
        ticks=game.ticks
    if frame==74:
        assert not shell.visible and runtime.state.value=='Stopped'
        assert game.ticks>ticks
        shell.main.focus()
    if frame==76: native('',118)
    if frame==80:
        assert shell.visible
        assert (ui.editor.text,ui.editor.cursor,ui.editor.anchor,ui.editor._undo,ui.editor._redo,ui.editor.scroll)==retained
        facts['native_close_reopen_retains_unsaved_state']=True
        native('',96)
    if frame==82:
        shell.window.maximize()
    if frame==84:
        maximized_size=shell.window.size
        native('',118)  # Focus existing window without unmaximizing it.
    if frame==86:
        assert shell.window.size==maximized_size
        assert runtime.state.value=='Running'
        send(shell.window.handle,'performClose:',(None,),(C.c_void_p,),None)
    if frame==90:
        assert not shell.visible and runtime.state.value=='Running'
        facts['close_preserves_running_runtime']=True
        shell.main.focus()
    if frame==92: native('',118)
    if frame==94:
        assert shell.window.size==maximized_size
        facts['focus_reopen_retains_maximized_geometry']=True
        shell.window.restore()  # Explicit OS action; return to normal size for resize checks.
    if frame==96: paste(SNIPPET+'!')
    if frame==100: native('s',1,1<<20); native('',96)
    if frame==104:
        assert runtime.state.value=='Error' and 'SyntaxError' in runtime.last_error
        paste(SNIPPET)
    if frame==108: native('s',1,1<<20); native('',96)
    if frame==120:
        assert runtime.state.value=='Running' and not runtime.last_error
        facts['syntax_error_repair_without_disruption']=True
        native('',97)  # F6
    if frame==124:
        assert runtime.state.value=='Paused'; native('',97)
    if frame==128:
        assert runtime.state.value=='Running'; native('',98)  # F7 sim pause
    if frame==130:
        assert ui.simulation_paused; paused_ticks=game.ticks; native('',100)  # F8
    if frame==134:
        assert game.ticks==paused_ticks+1
        native('',98)
        facts['shared_runtime_pause_resume_exact_step']=True
    if frame==138:
        # Normal independent OS movement and resize.
        shell.window.size=(800,500); shell.window.position=(100,100)
    if frame in (140,142,144,146):
        index=(frame-140)//2
        pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN,button=1,pos=(index*100+10,10),window=shell.window))
    if frame==148:
        assert shell.panel=='Events'
        pygame.image.save(shell.window.get_surface(),str(ui.editor.path.with_name('programming.png')))
        pygame.image.save(pygame.display.get_surface(),str(ui.editor.path.with_name('game.png')))
        facts['tabs_and_independent_geometry']=True
        shell.select('Editor')
        # Quartz posts an actual system Command+Tab; no permission prompt.
        cg.CGPreflightPostEventAccess.restype=C.c_bool
        assert cg.CGPreflightPostEventAccess(), 'System event posting permission unavailable'
        cg.CGEventPost.argtypes=[C.c_uint32,C.c_void_p]
        cg.CGEventSetFlags.argtypes=[C.c_void_p,C.c_ulonglong]
        cg.CGEventSetType.argtypes=[C.c_void_p,C.c_uint32]
        for code, down, flags in ((55,True,1<<20),(48,True,1<<20),(48,False,1<<20),(55,False,0)):
            event=cg.CGEventCreateKeyboardEvent(None,code,down)
            cg.CGEventSetFlags(event,flags)
            if code==55: cg.CGEventSetType(event,12)
            cg.CGEventPost(0,event);cg.CFRelease(event);pygame.time.delay(20)
    if frame==180:
        assert not shell.window.focused
        assert shell.focused_id is None
    if frame==182:
        app=send(objc.objc_getClass(b'NSApplication'),'sharedApplication')
        send(app,'activateIgnoringOtherApps:',(True,),(C.c_bool,),None)
        send(shell.window.handle,'makeKeyAndOrderFront:',(None,),(C.c_void_p,),None)
        shell.window.focus()
    if frame==188:
        assert shell.visible and shell.window.focused
        native('q',12)
    if frame==196:
        assert ui.editor.text.endswith('q')
        facts['cmd_tab_focus_and_text_input_roundtrip']=True
        pygame.image.save(shell.window.get_surface(),str(ui.editor.path.with_name('programming-editor.png')))
        facts.update(driver='cocoa',frozen=bool(getattr(sys,'frozen',False)),class_id=game.class_definition.id,
                     version=scriptfall.__version__,game_ticks=game.ticks,executions=runtime.executions,
                     game_window=pygame.display.get_surface().get_size(),programming_window=shell.window.size,
                     monitor_count=len(pygame.display.get_desktop_sizes()),
                     frame_ms_mean=sum(frame_times)/len(frame_times),frame_ms_max=max(frame_times),
                     main_render_ms_mean=sum(main_render_times)/len(main_render_times),main_render_ms_max=max(main_render_times),
                     programming_render_ms_mean=sum(render_times)/len(render_times),programming_render_ms_max=max(render_times),
                     external_app_switch='Quartz system Cmd+Tab and native reactivation; typing verified afterward',
                     multi_monitor='single display available',native_main_close=True,
                     logs=list(game.logs))
        ui.editor.path.with_name('acceptance.json').write_text(json.dumps(facts,indent=2)+'\n')
        # Real main-window close event must terminate the host, not leave hidden UI.
        send(shell.main.handle,'performClose:',(None,),(C.c_void_p,),None)
    return real_get()

pygame.event.get=events

def update():
    pass
