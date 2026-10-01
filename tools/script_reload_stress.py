"""Repeat script edit/reload/run and record runtime boundedness."""
import json
from pathlib import Path
import resource
import signal
import tempfile
from time import perf_counter

import scriptfall
from scriptfall.game.simulation import Simulation
from scriptfall.scripting.runtime import ScriptRuntime, ScriptState


def main():
    game = Simulation(start='town')
    scriptfall.bind(game)
    timings = []
    with tempfile.TemporaryDirectory(prefix='scriptfall-economy-reload-') as directory:
        path = Path(directory) / 'strategy.py'
        runtime = ScriptRuntime(path, game.logs.append)
        original_handler = signal.getsignal(signal.SIGALRM)
        for index in range(100):
            path.write_text(f'counter = 0\ndef update():\n    global counter\n    counter += 1\n    print("revision {index}", counter)\n')
            start = perf_counter()
            assert runtime.run(), runtime.last_error
            runtime.update(index)
            assert runtime.state == ScriptState.RUNNING and not runtime.last_error
            assert game.logs[-1] == f'[Python] revision {index} 1'
            assert signal.getsignal(signal.SIGALRM) == original_handler
            timings.append((perf_counter() - start) * 1000)
        assert runtime.executions == 100 and len(game.logs) == 100
        runtime.stop()
    output = Path('build/validation/economy/reload-stress.json')
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(dict(reloads=100, passed=100, min_ms=min(timings),
        max_ms=max(timings), first_20_mean_ms=sum(timings[:20])/20,
        last_20_mean_ms=sum(timings[-20:])/20, bounded_logs=len(game.logs),
        rss_peak_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss), indent=2)+'\n')
    print(output.read_text())


if __name__ == '__main__':
    main()
