"""Audit the real graphical host's fullscreen and detached-window policy."""
import ctypes as C
import gc
import json
from pathlib import Path
import sys
import tempfile
import pygame
from scriptfall.ui import app
from scriptfall.ui.programming_window import ProgrammingWindow


def main():
    Path('build/validation').mkdir(parents=True, exist_ok=True)
    namespace = {}
    exec(Path(__file__).with_name('native_editor_acceptance.py').read_text().split('\nimport gc\n')[0], namespace)
    send, objc = namespace['send'], namespace['objc']
    original_flip = pygame.display.flip
    frame, initial_ticks, game_size, shell = 0, None, None, None
    facts = {}
    def flip():
        nonlocal frame, initial_ticks, game_size, shell
        original_flip(); frame += 1
        shell = next(obj for obj in gc.get_objects() if isinstance(obj, ProgrammingWindow))
        from scriptfall.game.simulation import Simulation
        game = next(obj for obj in gc.get_objects() if isinstance(obj, Simulation))
        assert pygame.display.get_driver() == 'cocoa'
        if frame == 1:
            game_size = pygame.display.get_surface().get_size()
            initial_ticks = game.ticks
            assert pygame.display.get_surface().get_flags() & pygame.FULLSCREEN
            assert shell.visible and shell.window.size != game_size
            send(send(objc.objc_getClass(b'NSApplication'), 'sharedApplication'),
                 'activateIgnoringOtherApps:', (True,), (C.c_bool,), None)
            shell.window.focus()
        if frame == 10:
            assert shell.window.focused and shell.ui.focused
            shell.main.focus()
        if frame == 20:
            assert shell.game_focused
            shell.window.focus()
        if frame == 30:
            assert shell.window.focused and shell.ui.focused
            assert game.ticks > initial_ticks
            shell.close(); shell.main.focus()
        if frame == 40:
            assert not shell.visible
            shell.open(game)
        if frame == 55:
            assert shell.visible and shell.window.focused
            assert pygame.display.get_surface().get_size() == game_size
            facts.update(driver='cocoa',fullscreen_game_size=game_size,programming_size=shell.window.size,
                         independent_focus=True,game_continued=True,close_reopen=True,game_ticks=game.ticks)
            pygame.event.post(pygame.event.Event(pygame.WINDOWCLOSE, window=shell.main))
    pygame.display.flip = flip
    with tempfile.TemporaryDirectory(prefix='scriptfall-programming-fullscreen-') as directory:
        sys.argv = ['scriptfall', '--training', '--editor', '--fullscreen', '--no-audio', '--frames', '70', '--user-data', directory]
        app.main()
    pygame.display.flip = original_flip
    assert shell.window is None and not pygame.display.get_init()
    facts['clean_shutdown'] = True
    output = Path(__file__).resolve().parents[1]/'build/validation/fullscreen.json'
    output.write_text(json.dumps(facts, indent=2)+'\n')
    print(output)


if __name__ == '__main__':
    main()
