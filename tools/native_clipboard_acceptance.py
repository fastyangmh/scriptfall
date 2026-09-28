"""Native Cocoa/system clipboard controller; pbcopy/pbpaste are external processes.
Runs via --script in source or frozen host. Never injects editor text or TEXTINPUT.
Set SCRIPTFALL_CLIPBOARD_REPRODUCE=1 to capture the unfixed behavior.
Does not claim TextEdit/physical keyboard acceptance.
"""
import ctypes as C
import gc
import json
import os
from pathlib import Path
import subprocess
import pygame
from scriptfall.ui.programming import ProgrammingUI
from scriptfall.scripting.runtime import ScriptRuntime

# Reuse the trusted native NSEvent dispatcher without installing its controller.
exec((Path(os.environ['SCRIPTFALL_NATIVE_HELPER']).read_text()).split('\nimport gc\n')[0])
real_get = pygame.event.get
frame = 0
SNIPPET = 'from scriptfall import player, world\n\n\ndef update():\n    enemy = world.nearest_enemy()\n\n    if enemy:\n        player.attack(enemy)\n'
results = {}

def shortcut(panel, letter, code):
    native(letter, code, 1 << 20)
    for event in real_get():
        results.setdefault('native_keys', []).append({'type': event.type, 'key': getattr(event, 'key', None), 'mod': getattr(event, 'mod', None), 'focused': panel.focused, 'visible': panel.editor_visible})
        panel.handle(event, runtime, game)

def paste(panel, text):
    subprocess.run(['/usr/bin/pbcopy'], input=text.encode('utf-8'), check=True)
    shortcut(panel, 'a', 0)
    shortcut(panel, 'v', 9)

def external():
    return subprocess.check_output(['/usr/bin/pbpaste']).decode('utf-8')

def events():
    global frame, runtime, game
    panels = [o for o in gc.get_objects() if isinstance(o, ProgrammingUI)]
    runtimes = [o for o in gc.get_objects() if isinstance(o, ScriptRuntime)]
    if not panels or not runtimes:
        if os.environ.get('SCRIPTFALL_CLIPBOARD_CONTINUE'):
            native('\r', 36)
        return real_get()
    from scriptfall.game.simulation import Simulation
    panel, runtime = panels[0], runtimes[0]
    game = next(o for o in gc.get_objects() if isinstance(o, Simulation))
    frame += 1
    if frame == 2 and not panel.editor_visible:
        native('', 118)
    if frame == 6:
        before = panel.editor.text
        position = game.snapshot().player.position
        shortcut(panel, 'a', 0)
        native('q', 12)
        for event in real_get():
            panel.handle(event, runtime, game)
        assert panel.editor.text == 'q'
        results['normal_typing'] = True
        shortcut(panel, 'z', 6)
        paste(panel, SNIPPET)
        results['external_paste'] = panel.editor.text == SNIPPET
        if os.environ.get('SCRIPTFALL_CLIPBOARD_REPRODUCE'):
            results['external_buffer'] = panel.editor.text
            shortcut(panel, 'z', 6)
            shortcut(panel, 'a', 0)
            shortcut(panel, 'c', 8)
            shortcut(panel, 'v', 9)
            results['internal_roundtrip'] = panel.editor.text == before
            finish(panel)
            return [pygame.event.Event(pygame.QUIT)]
        assert results['external_paste'], repr(panel.editor.text)
        shortcut(panel, 'z', 6)
        assert panel.editor.text == before
        results['undo'] = True
        for value in ['# auto battle\nenemy = world.nearest_enemy()', '# 自動戰鬥\nenemy = world.nearest_enemy()', 'a\r\nb\rc\n', 'wasd\n1234']:
            paste(panel, value)
            assert panel.editor.text == value.replace('\r\n', '\n').replace('\r', '\n')
        assert game.snapshot().player.position == position
        results['unicode_line_endings_focus'] = True
        paste(panel, 'enemy = world.nearest_enemy()')
        shortcut(panel, 'a', 0); shortcut(panel, 'c', 8)
        assert external() == panel.editor.text
        results['external_copy'] = True
        shortcut(panel, 'x', 7)
        assert panel.editor.text == '' and external() == 'enemy = world.nearest_enemy()'
        shortcut(panel, 'z', 6)
        assert panel.editor.text == 'enemy = world.nearest_enemy()'
        results['cut_undo'] = True
        paste(panel, SNIPPET)
        shortcut(panel, 's', 1); native('', 96)
    if frame == 24:
        assert runtime.executions > 0 and not runtime.last_error
        paste(panel, SNIPPET + '!')
        shortcut(panel, 's', 1); native('', 96)
    if frame == 28:
        assert runtime.last_error and 'SyntaxError' in runtime.last_error
        paste(panel, SNIPPET)
        shortcut(panel, 's', 1); native('', 96)
    if frame == 45:
        assert runtime.executions > 0 and not runtime.last_error
        assert panel.editor.path.read_text() == SNIPPET
        results['save_run_syntax_repair'] = True
        finish(panel)
        return [pygame.event.Event(pygame.QUIT)]
    return real_get()

def finish(panel):
    import sys, scriptfall
    results.update(driver=pygame.display.get_driver(), frozen=bool(getattr(sys, 'frozen', False)), version=scriptfall.__version__, external_sources=['pbcopy/pbpaste'], textedit='blocked: Accessibility keystroke permission', executions=runtime.executions)
    assert results['driver'] == 'cocoa'
    panel.editor.path.with_suffix('.json').write_text(json.dumps(results, indent=2) + '\n')
pygame.event.get = events

def update():
    pass
