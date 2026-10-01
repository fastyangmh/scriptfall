"""Offscreen visual fixture for all six elite cues, using immutable views only.

This checks presentation coverage; it is not a gameplay encounter or balance test.
"""
import argparse
from dataclasses import replace
import os
from pathlib import Path
os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
import pygame
from scriptfall.game.models import EntityView
from scriptfall.game.simulation import Simulation
from scriptfall.ui.presentation import Presentation, ELITE_COLORS
from scriptfall.ui.world import draw_world


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, default=Path('build/validation/elite-gallery.png'))
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    pygame.display.init(); pygame.font.init()
    pygame.display.set_mode((960, 540))
    state = Simulation().snapshot()
    enemies = tuple(EntityView(index + 1, name.replace('_', ' ').title() + ' Skeleton',
        (60 + index % 3 * 120, 72 + index // 3 * 85), 30, 30, monster_id='skeleton',
        elite=name, elite_modifiers=(name,)) for index, name in enumerate(ELITE_COLORS))
    state = replace(state, player=replace(state.player, position=(180, 205)), enemies=enemies, tick=15)
    scene = Presentation(audio=False); scene.update(state)
    canvas = pygame.Surface((480, 270)); canvas.fill((15, 14, 23))
    font = pygame.font.Font(None, 14)
    draw_world(canvas, state, font, scene)
    for row, line in enumerate(('ELITE CUES', 'Visual fixture', 'Six modifiers', 'No gameplay', 'state changes')):
        canvas.blit(font.render(line, False, (218, 203, 170)), (370, 12 + row * 18))
    output = pygame.transform.scale(canvas, (960, 540))
    pygame.image.save(output, str(args.output))
    pygame.quit()
    print(args.output)


if __name__ == '__main__':
    main()
