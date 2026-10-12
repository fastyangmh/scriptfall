"""Offscreen visual fixture for every elite cue, using immutable views only.

This checks presentation coverage; it is not a gameplay encounter or balance test.
"""
import argparse
from dataclasses import replace
from math import ceil
import os
from pathlib import Path
os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
import pygame
from scriptfall.game.models import EntityView
from scriptfall.game.simulation import Simulation
from scriptfall.ui.presentation import Presentation, ELITE_COLORS
from scriptfall.ui.fonts import ui_font
from scriptfall.ui.world import draw_world


def render_gallery() -> tuple[pygame.Surface, tuple[tuple[str, pygame.Rect], ...]]:
    """Give each current modifier its own labelled, fully visible scene crop."""
    names = tuple(ELITE_COLORS)
    columns = min(5, len(names))
    rows = ceil(len(names)/columns)
    canvas = pygame.Surface((32+columns*216+(columns-1)*16,
                             88+rows*236+(rows-1)*16))
    canvas.fill((15, 18, 27))
    heading, font = ui_font(22), ui_font(16)
    canvas.blit(heading.render('ELITE CUES', True, (238, 209, 151)), (16, 12))
    canvas.blit(font.render(f'{len(names)} modifiers / Immutable visual fixtures; no gameplay or balance validation.',
                           True, (177, 190, 206)), (16, 42))
    base = Simulation().snapshot()
    cards = []
    for index, name in enumerate(names):
        rect = pygame.Rect(16+(index % columns)*232, 72+(index // columns)*252, 216, 236)
        pygame.draw.rect(canvas, (24, 31, 44), rect)
        pygame.draw.rect(canvas, (61, 77, 96), rect, 1)
        label = font.render(name.replace('_', ' ').title(), True, (238, 209, 151))
        canvas.blit(label, label.get_rect(midtop=(rect.centerx, rect.y+12)))
        enemy = EntityView(index+1, name.replace('_', ' ').title()+' Skeleton',
            (180, 100), 30, 30, monster_id='skeleton', elite=name, elite_modifiers=(name,))
        state = replace(base, player=replace(base.player, position=(180, 205)),
                        enemies=(enemy,), objects=(), tick=15)
        scene = Presentation(audio=False)
        scene.update(state)
        scene.offset = (0, 0)
        world = pygame.Surface((360, 210))
        draw_world(world, state, font, scene, overlays=False, labels=False)
        preview = pygame.Rect(rect.x+28, rect.y+48, 160, 160)
        pygame.transform.scale(world.subsurface((140, 56, 80, 80)), preview.size,
                               canvas.subsurface(preview))
        cards.append((name, rect))
    return canvas, tuple(cards)


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, default=Path('build/validation/elite-gallery.png'))
    args = parser.parse_args(argv)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    pygame.display.init(); pygame.font.init()
    try:
        pygame.display.set_mode((1, 1))
        canvas, _ = render_gallery()
        pygame.image.save(canvas, str(args.output))
    finally:
        pygame.quit()
    print(args.output)


if __name__ == '__main__':
    main()
