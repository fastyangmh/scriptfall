"""Isolated rendering timings, excluding gameplay ticks and the frame limiter."""
import json
from statistics import mean
from time import perf_counter
import pygame
from scriptfall.game.commands import EnterDungeon
from scriptfall.game.simulation import Simulation
from scriptfall.ui.app import draw
from scriptfall.ui.presentation import Presentation


def main():
    pygame.display.init(); pygame.font.init()
    pygame.display.set_mode((960, 540))
    game = Simulation('mage', 123, start='town')
    game.commands.submit(EnterDungeon(seed=123)); game.tick()
    scene = Presentation(audio=False)
    scene.update(game.snapshot())
    canvas, font = pygame.Surface((480, 270)), pygame.font.Font(None, 14)
    results = {}
    for count in (0, 128):
        scene.effects.clear()
        for i in range(count):
            scene.spawn('impact' if i % 2 else 'number', game.ticks, (50 + i % 280, 60 + i % 130), label='34')
        samples = []
        for i in range(350):
            started = perf_counter()
            state = game.snapshot()
            scene.update(state)
            draw(canvas, game, font, False, False, presentation=scene, state=state)
            if i >= 50:
                samples.append((perf_counter() - started) * 1000)
        results[str(count)] = {'mean_ms': round(mean(samples), 3), 'p95_ms': round(sorted(samples)[284], 3),
                               'effects': len(scene.effects), 'cached_images': len(scene.assets.images),
                               'cached_frames': len(scene.assets.frames)}
    print(json.dumps(results, indent=2))
    pygame.quit()


if __name__ == '__main__':
    main()
