"""Trusted source/frozen controls Cocoa acceptance using native NSEvents.

Declared fixture/temporary script only; no physical keyboard or human claim.
The launcher supplies OUTPUT_PATH, SCREENSHOT_DIR, NATIVE_HELPER.
"""
from scriptfall.persistence.migrations import CURRENT_VERSION
import ctypes as C
import gc
import json
from pathlib import Path
import subprocess
import pygame
from scriptfall.ui.programming_window import ProgrammingWindow
from scriptfall.ui.items import ItemPanel
from scriptfall.ui.builds import BuildPanel
from scriptfall.ui.services import TownServicePanel
from scriptfall.application import Application
from scriptfall.scripting.runtime import ScriptRuntime

exec(Path(NATIVE_HELPER).read_text().split('\nimport gc\n')[0])
real_get = pygame.event.get
frame = 0
checks = {}
position = None
script_text = None
editor_before_game = None


def hold(text, code, down):
    application = send(objc.objc_getClass(b'NSApplication'), 'sharedApplication')
    event = cg.CGEventCreateKeyboardEvent(None, code, down)
    raw = text.encode('utf-16-le'); buffer = (C.c_uint16 * (len(raw)//2)).from_buffer_copy(raw)
    cg.CGEventKeyboardSetUnicodeString(event, len(buffer), buffer)
    ns = send(objc.objc_getClass(b'NSEvent'), 'eventWithCGEvent:', (event,), (C.c_void_p,))
    send(application, 'sendEvent:', (ns,), (C.c_void_p,), None)
    cg.CFRelease(event)


def focus(shell, programming=False):
    application = send(objc.objc_getClass(b'NSApplication'), 'sharedApplication')
    send(application, 'activateIgnoringOtherApps:', (True,), (C.c_bool,), None)
    target = shell.window if programming else shell.main
    send(target.handle, 'makeKeyAndOrderFront:', (None,), (C.c_void_p,), None)
    target.focus()


def screenshot(name):
    pygame.image.save(pygame.display.get_surface(), str(Path(SCREENSHOT_DIR)/(name+'.png')))


def events():
    global frame, position, script_text, editor_before_game
    shell = next(o for o in gc.get_objects() if isinstance(o, ProgrammingWindow))
    application = next(o for o in gc.get_objects() if isinstance(o, Application))
    game = application.simulation
    inventory = next(o for o in gc.get_objects() if isinstance(o, ItemPanel))
    build = next(o for o in gc.get_objects() if isinstance(o, BuildPanel))
    service = next(o for o in gc.get_objects() if isinstance(o, TownServicePanel))
    wants_programming = 129 <= frame < 158 or 177 <= frame < 186
    target = shell.window if wants_programming else shell.main
    if target and not target.focused:
        focus(shell, wants_programming)
        return real_get()  # let real SDL focus events reach the router first
    frame += 1
    assert pygame.display.get_driver() == 'cocoa'
    Path(OUTPUT_PATH + '.progress').write_text(json.dumps(dict(frame=frame, ticks=game.ticks, checks=checks)))
    if frame == 1:
        focus(shell)
    # Four physical held movement keys, returning to initial town position.
    movement = [(3, 11, 'w', 13, 1, -1), (15, 23, 's', 1, 1, 1),
                (27, 35, 'a', 0, 0, -1), (39, 47, 'd', 2, 0, 1)]
    for start, end, text, code, axis, sign in movement:
        if frame == start:
            assert shell.game_focused
            position = game.player.view().position; hold(text, code, True)
        if frame == end:
            assert (game.player.view().position[axis] - position[axis]) * sign > 0
            checks['movement_' + text] = True; hold(text, code, False)
    if frame == 51:
        # Declared acceptance placement uses normal NPC interaction, never opens UI directly.
        from scriptfall.game.town import NPCS
        game.player.x, game.player.y = NPCS['town:dummy'].position
        game.world.discover(game.player.view().position)
        native('e', 14)
    if frame == 55:
        assert game.training.view.active
        native(' ', 49)
    if frame in (60, 65, 70, 75):
        index = (frame - 60)//5
        native(str(index+1), (18, 19, 20, 21)[index])
    if frame == 80:
        casts = {e.data.get('skill_id') for e in game.events.views() if e.type == 'skill_cast'}
        assert {'slash', 'whirlwind', 'war_cry', 'bulwark'} <= casts, (casts, list(game.logs))
        assert game.training.view.damage > 0
        assert not {'enemy_died', 'xp_gained', 'gold_gained', 'item_dropped'} & {e.type for e in game.events.views()}
        checks['four_native_skill_slots'] = True; checks['dummy_attack_no_rewards'] = True
        game.player.hp = 1  # declared injured fixture, potion still uses authority
        native('q', 12)
    if frame == 84:
        assert game.consumables.quantities['health_potion'] == 1
        assert sum(e.type == 'consumable_used' for e in game.events.views()) == 1
        checks['potion_q'] = True
        from scriptfall.game.town import NPCS
        game.player.x, game.player.y = NPCS['town:merchant'].position
        game.world.discover(game.player.view().position); native('e', 14)
    if frame == 88:
        assert service.service == 'merchant'
        screenshot('merchant-buy'); native('', 124)  # Right: Sell
    if frame == 92:
        assert service.selling
        screenshot('merchant-sell'); native('', 123)  # Left: Buy
        native('\r', 36)
    if frame == 96:
        assert not service.selling and service.confirmation
        native('', 53)  # Esc cancels only preview
    if frame == 100:
        assert service.open and service.confirmation is None
        checks['merchant_modes_and_escape_preview'] = True
        native('i', 34)
    if frame == 104:
        assert inventory.open and not service.open and not build.open
        screenshot('inventory'); native('b', 11)
    if frame == 108:
        assert build.open and not inventory.open
        screenshot('build'); native('', 53)
    if frame == 112:
        assert not build.open
        checks['inventory_build_switch_back'] = True
        from scriptfall.game.town import NPCS
        game.player.x, game.player.y = NPCS['town:blacksmith'].position
        game.world.discover(game.player.view().position); native('e', 14)
    if frame == 116:
        assert service.service == 'forge'
        screenshot('blacksmith'); native('h', 4)
    if frame == 120:
        assert service.enhancing
        screenshot('enhance'); native('\r', 36)
    if frame == 124:
        assert service.enhancement.confirmation
        native('', 53)
    if frame == 128:
        assert service.open and service.enhancement.confirmation is None
        checks['blacksmith_services_preview_back'] = True
        native('', 53)
        hold('w', 13, True)
        native('', 118)  # F4 while a movement key is still held
    if frame == 133:
        assert shell.visible and shell.ui.focused
        position = game.player.view().position
        script_text = shell.ui.editor.text
        native('a', 0, 1 << 20)
        for text, code in (('w', 13), ('1', 18), ('q', 12), ('e', 14)):
            native(text, code)
    if frame == 138:
        assert shell.ui.editor.text == 'w1qe', repr(shell.ui.editor.text)
        assert game.player.view().position == position
        assert game.consumables.quantities['health_potion'] == 1
        subprocess.run(['/usr/bin/pbcopy'], input='wasd1234qe # 台灣'.encode(), check=True)
        native('a', 0, 1 << 20); native('v', 9, 1 << 20)
    if frame == 143:
        assert shell.ui.editor.text == 'wasd1234qe # 台灣'
        native('z', 6, 1 << 20)
    if frame == 148:
        assert shell.ui.editor.text == 'w1qe'
        native('z', 6, (1 << 20) | (1 << 17))
    if frame == 153:
        assert shell.ui.editor.text == 'wasd1234qe # 台灣'
        checks['native_typing_clipboard_undo_redo_isolation'] = True
        # Restore buffer through clipboard so controller never writes product files.
        subprocess.run(['/usr/bin/pbcopy'], input=script_text.encode(), check=True)
        native('a', 0, 1 << 20); native('v', 9, 1 << 20)
    if frame == 158:
        assert shell.ui.editor.text == script_text
        hold('d', 2, True)  # editor-owned held key must not resume in game
        focus(shell)
    if frame == 163:
        assert shell.game_focused
        assert game.player.view().position == position
        editor_before_game = shell.ui.editor.text
        hold('d', 2, False)
        hold('d', 2, True)
    if frame == 171:
        assert game.player.x > position[0]
        assert shell.ui.editor.text == editor_before_game
        hold('d', 2, False)
        checks['refocus_no_stuck_keys_and_new_movement'] = True
        from scriptfall.game.town import NPCS
        game.player.x, game.player.y = NPCS['town:merchant'].position
        native('e', 14)
    if frame == 176:
        assert service.service == 'merchant'
        native('', 118)
    if frame == 181:
        assert shell.ui.focused
        native('q', 12); native('e', 14)
    if frame == 186:
        assert service.service == 'merchant' and game.consumables.quantities['health_potion'] == 1
        focus(shell)
    if frame == 192:
        assert shell.game_focused and service.service == 'merchant'
        native('', 53)
        checks['game_merchant_programming_game_focus'] = True
    if frame == 198:
        native('', 53)
    if frame == 203:
        before = game.ticks
        checks['pause_tick'] = before
        native('', 53)
    if frame == 210:
        assert game.ticks > checks.pop('pause_tick')
        checks['pause_back_resume'] = True
        evidence = dict(driver='cocoa', frozen=bool(__import__('sys').frozen) if hasattr(__import__('sys'), 'frozen') else False,
                        frames=frame, schema=CURRENT_VERSION, checks=checks, native_nsevents=True,
                        physical_keyboard_test=False)
        Path(OUTPUT_PATH).write_text(json.dumps(evidence, indent=2)+'\n')
        pygame.event.post(pygame.event.Event(pygame.QUIT))
    batch = real_get()
    from scriptfall.ui.bindings import GameKeys
    keys = next(o for o in gc.get_objects() if isinstance(o, GameKeys))
    with Path(OUTPUT_PATH + '.events').open('a') as output:
        output.write(json.dumps(dict(frame=frame, pressed=sorted(keys.pressed), focused=shell.game_focused, service=service.service, enhancing=service.enhancing, confirmation=repr(service.enhancement.confirmation) if service.enhancement else None, input=[dict(type=e.type, key=getattr(e, 'key', None), repeat=getattr(e, 'repeat', None), window=getattr(getattr(e, 'window', None), 'id', None)) for e in batch])) + '\n')
    return batch


def update():
    pygame.event.get = events
