"""Native idle/frame/render comparison without the keyboard acceptance harness."""
import json
from pathlib import Path
import statistics
import sys
import tempfile
from time import perf_counter
from unittest.mock import patch
import pygame
from scriptfall.ui import app, host_frames
from scriptfall.ui.character_workspace import CharacterWorkspace
from scriptfall.ui.game_screen import GameScreen
from scriptfall.ui.programming_window import ProgrammingWindow


def summarize(values):
    ordered = sorted(values)
    return dict(samples=len(values), mean_ms=statistics.mean(values),
                median_ms=statistics.median(values), p95_ms=ordered[int(.95*(len(ordered)-1))],
                maximum_ms=max(values))


def measure_mode(mode, directory, *, frames, warmup):
    """Measure one isolated training session and require a sample for every measured frame."""
    if not 1 <= warmup < frames:
        raise ValueError('Need at least one warmup frame and one measured frame')
    main_costs, frame_times, secondary_costs, idle_costs = [], [], [], []
    completed, last_flip = 0, None
    original_flip, original_secondary = pygame.display.flip, ProgrammingWindow.draw

    def measure_draw(original):
        def draw(*args, **kwargs):
            start = perf_counter()
            result = original(*args, **kwargs)
            if completed >= warmup:
                main_costs.append((perf_counter() - start) * 1000)
            return result
        return draw

    def flip():
        nonlocal completed, last_flip
        if pygame.display.get_driver() != 'cocoa':
            raise RuntimeError('Native performance measurements require the Cocoa driver')
        original_flip()
        now = perf_counter()
        if completed >= warmup:
            frame_times.append((now - last_flip) * 1000)
        last_flip = now
        completed += 1

    def secondary(shell, *args, **kwargs):
        before, start = shell.last_draw, perf_counter()
        result = original_secondary(shell, *args, **kwargs)
        # The secondary window is drawn after the main display flip.
        if completed > warmup:
            idle_costs.append((perf_counter() - start) * 1000)
            if shell.last_draw != before:
                secondary_costs.append(shell.render_ms)
        return result

    argv = ['scriptfall', '--training', '--frames', str(frames), '--no-audio', '--user-data', str(directory)]
    if mode == 'idle_editor':
        argv.append('--editor')
    with (patch.object(host_frames, 'draw', measure_draw(host_frames.draw)),
          patch.object(GameScreen, 'draw', measure_draw(GameScreen.draw)),
          patch.object(CharacterWorkspace, 'draw', measure_draw(CharacterWorkspace.draw)),
          patch.object(pygame.display, 'flip', flip),
          patch.object(ProgrammingWindow, 'draw', secondary),
          patch.object(sys, 'argv', argv)):
        app.main()

    if completed != frames or any(len(samples) != frames - warmup for samples in (main_costs, frame_times, idle_costs)):
        raise ValueError('Incomplete render measurements for ' + mode)
    if bool(secondary_costs) != (mode == 'idle_editor'):
        raise ValueError('Unexpected detached editor rendering for ' + mode)
    return dict(frame=summarize(frame_times), main_render=summarize(main_costs),
                programming_loop=summarize(idle_costs),
                programming_render=summarize(secondary_costs) if secondary_costs else None)


def main():
    frames, warmup = 300, 30
    with tempfile.TemporaryDirectory(prefix='scriptfall-programming-perf-') as directory:
        results = {mode: measure_mode(mode, directory, frames=frames, warmup=warmup)
                   for mode in ('closed', 'idle_editor')}
    output = Path(__file__).resolve().parents[1]/'build/validation/performance.json'
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(dict(driver='cocoa', frames_per_mode=frames, warmup_frames=warmup,
        runtime='stopped', scenario='idle original training room', results=results), indent=2)+'\n')
    print(output)


if __name__ == '__main__':
    main()
