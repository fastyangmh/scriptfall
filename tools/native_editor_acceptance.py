"""Legacy native character/CapsLock/punctuation coverage, retained as a payload.

Compose with tools.native_payload before using as --script on source/frozen hosts.
This controller intentionally retains its unique character and selection cases.
"""
import atexit
import json
atexit.register(preserve_clipboard())
import pygame
import gc
from scriptfall.ui.programming import ProgrammingUI
from scriptfall.scripting.runtime import ScriptRuntime
real_get=pygame.event.get
frame=0
observed=[]
SNIPPET="from scriptfall import player, world\n\n\ndef update():\n    enemy = world.nearest_enemy()\n\n    if enemy:\n        player.attack(enemy)\n"
CHARACTERS="abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 _=+-*/%.,:;\'\"()[]{}<>!#\\`"

def replace(panel, text):
    native('a',0,1<<20)  # Command+A
    # Let the normal router process selection before additional events.
    for event in real_get(): panel.handle(event,runtime,game)
    for ch in text:
        if ch=='\n':
            native('\r',36)
            for event in real_get(): panel.handle(event,runtime,game)
            # Delete editor's automatic indent; type the exact requested spaces.
            for _ in range(panel.editor.row_column()[1]): native('',51)
        else:
            native(ch)
        for event in real_get():
            observed.append(pygame.event.event_name(event.type))
            panel.handle(event,runtime,game)

def events():
    global frame, runtime, game
    panels=[o for o in gc.get_objects() if isinstance(o,ProgrammingUI)]
    runtimes=[o for o in gc.get_objects() if isinstance(o,ScriptRuntime)]
    if not panels or not runtimes: return real_get()
    panel=panels[0]; runtime=runtimes[0]
    import scriptfall
    from scriptfall.game.simulation import Simulation
    game=next(o for o in gc.get_objects() if isinstance(o,Simulation))
    frame+=1
    if frame==1:
        panel._acceptance_position = game.snapshot().player.position
    if frame==2: native('',118)  # F4 via normal UI
    if frame==6:
        replace(panel,'')
        for ch, code, flags in [('S',1,1<<17),('C',8,1<<16),('\t',48,0)]:
            native(ch,code,flags)
            for event in real_get(): panel.handle(event,runtime,game)
        assert panel.editor.text=='SC    ',repr(panel.editor.text)
        replace(panel,CHARACTERS+'\n# 自動戰鬥')
        assert panel.editor.text==CHARACTERS+'\n# 自動戰鬥',repr(panel.editor.text)
        assert game.snapshot().player.position == panel._acceptance_position
        replace(panel,'abc')
        for ch, code in [('',123),('',51),('',117),('Z',0)]:
            native(ch,code)
            for event in real_get(): panel.handle(event,runtime,game)
        assert panel.editor.text=='aZ',repr(panel.editor.text)
        replace(panel,SNIPPET)
        assert panel.editor.text==SNIPPET,repr(panel.editor.text)
        native('s',1,1<<20); native('',96)  # Command+S, F5
    if frame==24:
        assert runtime.executions>0 and not runtime.last_error
        assert game._target is not None and game.snapshot().player.position != panel._acceptance_position
        replace(panel,SNIPPET+'!')
        native('s',1,1<<20); native('',96)
    if frame==28:
        assert runtime.last_error and 'SyntaxError' in runtime.last_error
        replace(panel,SNIPPET)
        native('s',1,1<<20); native('',96)
    if frame==45:
        assert not runtime.last_error and runtime.executions>0
        assert panel.editor.path.read_text()==SNIPPET
        output={'app_version':scriptfall.__version__,'driver':pygame.display.get_driver(),'frozen':bool(getattr(__import__('sys'),'frozen',False)),
                'shift_caps_native_flags':True,'tab_spaces':True,'gameplay_reacted':True,'editing_keys':True,'typing_did_not_move_player':True,
                'window':pygame.display.get_surface().get_size(),'normal_typing':True,'punctuation':True,'unicode_committed':True,'ime_composition':'untested',
                'save_reload_error_repair':True,'executions':runtime.executions,
                'text_events':observed.count('TextInput'),'events':sorted(set(observed)),
                'logs':list(game.logs)}
        pygame.image.save(pygame.display.get_surface(),str(panel.editor.path.with_suffix('.png')))
        panel.editor.path.with_suffix('.json').write_text(json.dumps(output,indent=2)+'\n')
        return [pygame.event.Event(pygame.QUIT)]
    return real_get()
pygame.event.get=events

def update():
    pass
