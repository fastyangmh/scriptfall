"""Serial ABBA matched-work regression gate, independent of display pacing.

Run with --baseline CHECKOUT --output NEW_DIRECTORY. Each sample executes the
same initialized scene/policy/ticks and retains raw wall/thread-CPU samples plus
periodic public-state/RNG hashes. This is a regression probe, not earned progress.
"""
import argparse
from collections.abc import Mapping
from dataclasses import fields, is_dataclass
import hashlib
import json
import os
from pathlib import Path
import platform
import statistics
import subprocess
import sys
import tempfile
from time import perf_counter, thread_time

ROOT = Path(__file__).resolve().parents[1]
METRICS = ('mean_ms', 'p50_ms', 'p95_ms', 'p99_ms')


def plain(value):
    if is_dataclass(value):
        return {f.name: plain(getattr(value, f.name)) for f in fields(value)}
    if isinstance(value, Mapping):
        return {k: plain(v) for k, v in value.items()}
    if isinstance(value, (set, frozenset)):
        return sorted(plain(v) for v in value)
    if isinstance(value, (list, tuple)):
        return [plain(v) for v in value]
    return value


def sample(output, ticks):
    import scriptfall
    from scriptfall.scripting.runtime import ScriptRuntime
    from tools.density_scenarios import initialize, strategy, summary, THEMES
    from tools.source_identity import source_identity
    rows = []
    for theme in THEMES:
        game = initialize('warrior_defensive', 15)
        scriptfall.bind(game)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/'policy.py'
            path.write_text(strategy('warrior_defensive', 7, 15, theme, 123))
            runtime = ScriptRuntime(path, game.logs.append)
            values = {k: [] for k in ('callback_cpu', 'callback_wall', 'simulation_cpu', 'simulation_wall')}
            states = []
            for tick in range(ticks):
                if tick % 6 == 0:
                    wall, cpu = perf_counter(), thread_time()
                    runtime.update(game.ticks)
                    values['callback_cpu'].append(thread_time()-cpu)
                    values['callback_wall'].append(perf_counter()-wall)
                    if runtime.last_error:
                        raise RuntimeError(runtime.last_error)
                wall, cpu = perf_counter(), thread_time()
                game.tick()
                values['simulation_cpu'].append(thread_time()-cpu)
                values['simulation_wall'].append(perf_counter()-wall)
                if (tick+1) % 600 == 0 or tick+1 == ticks:
                    state = dict(snapshot=plain(game.snapshot()), rng=repr(game.rng.getstate()))
                    states.append(hashlib.sha256(json.dumps(state, sort_keys=True).encode()).hexdigest())
            rows.append(dict(theme=theme, states=states, raw_seconds=values,
                             summaries={k: summary(v) for k, v in values.items()}))
    root = Path(scriptfall.__file__).resolve().parents[2]
    output.write_text(json.dumps(dict(module=scriptfall.__file__, source_sha256=source_identity(root)['sha256'],
        tool_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), ticks=ticks,
        python=sys.version, platform=platform.platform(), cpu_clock='thread_time', results=rows), indent=2)+'\n')


def compare(runs, threshold):
    comparisons = []
    for index, scenario in enumerate(runs[0]['results']):
        states = [r['results'][index]['states'] for r in runs]
        costs = {}
        for phase in ('callback_cpu', 'simulation_cpu'):
            costs[phase] = {}
            for metric in METRICS:
                before = statistics.median(r['results'][index]['summaries'][phase][metric] for r in runs if r['side']=='baseline')
                after = statistics.median(r['results'][index]['summaries'][phase][metric] for r in runs if r['side']=='candidate')
                costs[phase][metric] = dict(before=before, after=after, percent_change=(after/before-1)*100)
        comparisons.append(dict(theme=scenario['theme'], states_equal=all(s==states[0] for s in states), costs=costs))
    maximum = max(m['percent_change'] for c in comparisons for p in c['costs'].values() for m in p.values())
    return dict(status='passed' if maximum <= threshold and all(c['states_equal'] for c in comparisons) else 'failed',
        threshold_percent=threshold, maximum_increase_percent=maximum, comparisons=comparisons,
        method='Median across serial ABBA runs of each CPU mean/p50/p95/p99; all raw wall/CPU samples retained. No retries or outlier deletion. Maxima and live frame pacing are diagnostic, not this matched-work gate.')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--baseline', type=Path)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--ticks', type=int, default=6000)
    p.add_argument('--cycles', type=int, default=2)
    p.add_argument('--threshold', type=float, default=10)
    p.add_argument('--sample', action='store_true')
    a = p.parse_args()
    if a.ticks < 600 or a.cycles < 1 or a.threshold < 0:
        p.error('ticks >= 600, cycles >= 1 and threshold >= 0 are required')
    if a.sample:
        sample(a.output, a.ticks)
        return
    if not a.baseline:
        p.error('--baseline is required')
    a.output.mkdir(parents=True, exist_ok=False)
    runs = []
    for i, side in enumerate(('baseline', 'candidate', 'candidate', 'baseline')*a.cycles):
        root = a.baseline.resolve() if side=='baseline' else ROOT
        path = a.output.resolve()/f'{i+1:02d}-{side}.json'
        env = dict(os.environ, PYTHONPATH=os.pathsep.join((str(root/'src'), str(root))))
        subprocess.run([sys.executable, str(Path(__file__).resolve()), '--sample', '--ticks', str(a.ticks), '--output', str(path)],
                       cwd=root, env=env, check=True, timeout=180)
        run = json.loads(path.read_text())
        if not Path(run['module']).is_relative_to(root/'src'):
            raise ValueError('Sample imported the wrong source checkout')
        run['side'] = side
        runs.append(run)
        print(path.name, flush=True)
    result = compare(runs, a.threshold)
    (a.output/'comparison.json').write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(result))
    if result['status']!='passed':
        raise SystemExit(1)


if __name__ == '__main__':
    main()
