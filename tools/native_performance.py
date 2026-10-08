"""Native idle/frame/render comparison without the keyboard acceptance harness."""
import json
from pathlib import Path
import statistics
import sys
import tempfile
from time import perf_counter
import pygame
from scriptfall.ui import app
from scriptfall.ui.character_workspace import CharacterWorkspace
from scriptfall.ui.game_screen import GameScreen
from scriptfall.ui.programming_window import ProgrammingWindow


def summarize(values):
    ordered = sorted(values)
    return dict(samples=len(values), mean_ms=statistics.mean(values),
                median_ms=statistics.median(values), p95_ms=ordered[int(.95*(len(ordered)-1))],
                maximum_ms=max(values))


def main():
    Path('build/validation').mkdir(parents=True, exist_ok=True)
    original_draw, original_flip, original_secondary = app.draw, pygame.display.flip, ProgrammingWindow.draw
    original_game_draw, original_workspace_draw = GameScreen.draw, CharacterWorkspace.draw
    original_argv = sys.argv
    results = {}
    try:
        with tempfile.TemporaryDirectory(prefix='scriptfall-programming-perf-') as directory:
            for mode in ('closed', 'idle_editor'):
                main_costs, frame_times, secondary_costs, idle_costs = [], [], [], []
                frames, last_flip = 0, None
                def measure_draw(original):
                    def draw(*args, **kwargs):
                        start = perf_counter()
                        result = original(*args, **kwargs)
                        if frames >= 30:
                            main_costs.append((perf_counter()-start)*1000)
                        return result
                    return draw
                def flip():
                    nonlocal frames, last_flip
                    assert pygame.display.get_driver() == 'cocoa'
                    original_flip()
                    now = perf_counter()
                    if last_flip is not None and frames >= 30:
                        frame_times.append((now-last_flip)*1000)
                    last_flip = now
                    frames += 1
                def secondary(shell, *args, **kwargs):
                    before, start = shell.last_draw, perf_counter()
                    result = original_secondary(shell, *args, **kwargs)
                    if frames >= 30:
                        idle_costs.append((perf_counter()-start)*1000)
                        if shell.last_draw != before:
                            secondary_costs.append(shell.render_ms)
                    return result
                app.draw = measure_draw(original_draw)
                GameScreen.draw = measure_draw(original_game_draw)
                CharacterWorkspace.draw = measure_draw(original_workspace_draw)
                pygame.display.flip, ProgrammingWindow.draw = flip, secondary
                sys.argv = ['scriptfall', '--training', '--frames', '300', '--no-audio', '--user-data', directory]
                if mode == 'idle_editor':
                    sys.argv.append('--editor')
                app.main()
                results[mode] = dict(frame=summarize(frame_times), main_render=summarize(main_costs),
                                     programming_loop=summarize(idle_costs),
                                     programming_render=summarize(secondary_costs) if secondary_costs else None)
    finally:
        app.draw, pygame.display.flip, ProgrammingWindow.draw = original_draw, original_flip, original_secondary
        GameScreen.draw, sys.argv = original_game_draw, original_argv
        CharacterWorkspace.draw = original_workspace_draw
    output = Path(__file__).resolve().parents[1]/'build/validation/performance.json'
    output.write_text(json.dumps(dict(driver='cocoa',frames_per_mode=300,warmup_frames=30,
                                     runtime='stopped',scenario='idle original training room',results=results),indent=2)+'\n')
    print(output)


if __name__ == '__main__':
    main()
