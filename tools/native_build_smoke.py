"""Exercise gem placement, linking, mastery and save/reload through a real desktop."""
import argparse
import json
import logging
from pathlib import Path
import sys
from unittest.mock import patch

import pygame
import scriptfall
from scriptfall.application import Application
from scriptfall.paths import UserPaths
from scriptfall.ui import app
from scriptfall.ui.bindings import KEYMAP
from scriptfall.ui.host_state import current_host


def tap(key, mod=0):
    return [pygame.event.Event(kind, key=key, mod=mod) for kind in (pygame.KEYDOWN, pygame.KEYUP)]


def select_from_library(gem_id):
    """Navigate the live Gem library using only key events."""
    host = current_host()
    panel = host.view.workspace.gems
    assert panel.focus == 'library', panel.focus
    limit = len(host.session.simulation.skills.catalog) + len(host.session.simulation.skills.board.stock) + 1
    for _ in range(limit):
        if panel.selected == gem_id:
            return
        yield from tap(pygame.K_DOWN)
    raise AssertionError(f'Gem library did not expose {gem_id}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.data.exists():
        parser.error('Choose a new isolated user-data directory')
    args.output.parent.mkdir(parents=True, exist_ok=True)
    frame, before = 0, None
    real_get, real_flip = pygame.event.get, pygame.display.flip

    def events():
        yield from real_get()
        if frame in (2, 12):
            yield from tap(KEYMAP.key('build_panel'))
        if frame == 4:
            yield from select_from_library('burning_soul')
            yield from tap(KEYMAP.key('learn', 'gems'))
        if frame == 6:
            # An empty cell in the middle of the board, outside the four starter footprints.
            yield from tap(KEYMAP.key('place', 'gems'))
            cursor = current_host().view.workspace.gems.cursor
            for coordinate, target, negative, positive in (
                (cursor[0], 2, pygame.K_LEFT, pygame.K_RIGHT), (cursor[1], 2, pygame.K_UP, pygame.K_DOWN)):
                for _ in range(abs(target - coordinate)):
                    yield from tap(positive if target > coordinate else negative)
            yield from tap(pygame.K_RETURN)
        if frame == 7:
            yield from tap(KEYMAP.key('bind_4', 'gems'))
        if frame == 8:
            yield from tap(pygame.K_TAB, pygame.KMOD_SHIFT)
            yield from select_from_library('wide_link')
            yield from tap(KEYMAP.key('place', 'gems'))
            yield from tap(pygame.K_LEFT)
            yield from tap(pygame.K_UP)
            yield from tap(pygame.K_RETURN)
        if frame == 14:
            scriptfall.player.upgrade_skill('burning_soul')

    def flip():
        nonlocal frame, before
        real_flip()
        assert pygame.display.get_driver() == 'cocoa', 'Native Cocoa is required'
        book = current_host().session.simulation.skills
        if frame == 10:
            assert book.ranks['burning_soul'] == 1 and book.board.bindings[3] == 'burning_soul'
            assert 'wide_link' in book.board.links('fireball') and 'wide_link' in book.board.links('frost_nova')
            assert 'chain_lightning' in book.equipped_ids, 'Replacing a shortcut must preserve the socketed stone'
            pygame.image.save(pygame.display.get_surface(), str(args.output.with_suffix('.png')))
        if frame == 22:
            assert book.ranks['burning_soul'] == 2
            before = dict(book.ranks), book.board, book.skill_points
        frame += 1

    argv = ['scriptfall', '--new', '--class', 'mage', '--user-data', str(args.data), '--no-audio', '--no-auto', '--frames', '30']
    with (patch.object(pygame.event, 'get', events), patch.object(pygame.display, 'flip', flip),
          patch.object(sys, 'argv', argv)):
        app._launch(UserPaths(args.data), logging.getLogger(__name__))

    loaded = Application.open(args.data/'scriptfall.db')
    try:
        book = loaded.simulation.skills
        assert before == (book.ranks, book.board, book.skill_points)
        receipt = dict(driver='cocoa', frames=frame, manual_learning=True, manual_equip=True, python_upgrade=True,
                       persistence=True, rank=book.ranks['burning_soul'], slots=book.slots, points=book.skill_points,
                       board=book.board.to_dict(), fireball_links=book.board.links('fireball'),
                       frost_nova_links=book.board.links('frost_nova'))
        args.output.write_text(json.dumps(receipt, indent=2) + '\n')
    finally:
        loaded.close()
    print(f'Native Cocoa gem board smoke passed: {args.output}')


if __name__ == '__main__':
    main()
