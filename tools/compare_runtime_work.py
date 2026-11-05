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
import math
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
PHASES = ('callback_cpu', 'callback_wall', 'simulation_cpu', 'simulation_wall')
ABBA = ('baseline', 'candidate', 'candidate', 'baseline')


def finite_number(value, *, minimum=0):
    return type(value) in (int, float) and math.isfinite(value) and value >= minimum


def digest(value):
    return isinstance(value, str) and len(value) == 64 and all(c in '0123456789abcdef' for c in value)


def require(condition, message):
    if not condition:
        raise ValueError('Invalid runtime-work receipt: ' + message)


def expansion_actives():
    # This probe is imported against each checkout's actual catalog, including RC1.
    from scriptfall.game import skills
    return getattr(skills, 'EXPANSION_ACTIVES', {})


def validate_expansion_loot(rows, checkpoints, layout):
    require(isinstance(rows, list) and len(rows) == checkpoints + 1 and rows[0] == {},
            'expansion loot needs an empty start and every checkpoint')
    allowed = expansion_actives().get('warrior') if layout == 'gem-board' else None
    previous = 0
    for stock in rows:
        require(isinstance(stock, dict) and all(allowed is not None and key == allowed and type(count) is int and count > 0
                for key, count in stock.items()), 'unexpected expansion loot')
        count = stock.get(allowed, 0)
        require(count >= previous, 'expansion loot decreased')
        previous = count


def validate_scenario(row, ticks, theme, version, layout):
    from tools.density_scenarios import summary
    require(isinstance(row, dict) and row.get('theme') == theme, 'scenario identity/order differs')
    states = row.get('states')
    require(isinstance(states, list) and len(states) == (ticks + 599) // 600
            and all(digest(state) for state in states), 'missing or invalid state checkpoints')
    if version >= 2:
        compatibility = row.get('rc2_states')
        require(isinstance(compatibility, list) and len(compatibility) == len(states)
                and all(digest(state) for state in compatibility), 'invalid RC2 state checkpoints')
        if layout == 'legacy-slots':
            require(compatibility == states, 'legacy snapshots must be compared in full')
    if version >= 3:
        validate_expansion_loot(row.get('expansion_loot'), len(states), layout)
    raw, summaries = row.get('raw_seconds'), row.get('summaries')
    require(isinstance(raw, dict) and set(raw) == set(PHASES), 'missing raw phases')
    require(isinstance(summaries, dict) and set(summaries) == set(PHASES), 'missing summaries')
    for phase in PHASES:
        values, stated = raw[phase], summaries[phase]
        count = (ticks + 5) // 6 if phase.startswith('callback') else ticks
        require(isinstance(values, list) and len(values) == count
                and all(finite_number(v) for v in values), 'invalid raw samples: ' + phase)
        expected = summary(values)
        require(isinstance(stated, dict) and type(stated.get('samples')) is int
                and stated['samples'] == count, 'invalid sample count: ' + phase)
        for metric in (*METRICS, 'max_ms'):
            value = stated.get(metric)
            require(finite_number(value) and value > 0
                    and math.isclose(value, expected[metric], rel_tol=1e-12, abs_tol=0),
                    'non-finite, zero or inconsistent summary: ' + phase + '/' + metric)


def validate_runs(runs, threshold):
    from tools.density_scenarios import THEMES
    require(finite_number(threshold), 'threshold must be finite and nonnegative')
    require(isinstance(runs, list) and len(runs) > 0 and len(runs) % 4 == 0, 'complete ABBA cycles required')
    require(all(isinstance(run, dict) for run in runs), 'runs must be objects')
    require(tuple(run.get('side') for run in runs) == ABBA * (len(runs) // 4), 'ABBA order differs')
    first, sources, layouts = runs[0], {}, {}
    for run in runs:
        version = run.get('receipt_version')
        require(type(version) is int and version in (1, 2, 3) and version == first.get('receipt_version'),
                'unsupported or mixed receipt versions')
        layout = run.get('layout')
        if version >= 2:
            require(layout in ('legacy-slots', 'gem-board'), 'unknown layout format')
            previous_layout = layouts.setdefault(run['side'], layout)
            require(previous_layout == layout, 'layout format changed within one side')
        ticks = run.get('ticks')
        require(type(ticks) is int and ticks >= 600 and ticks == first.get('ticks'), 'tick counts differ or are invalid')
        source = run.get('source_sha256')
        require(digest(source) and source == run.get('source_sha256_before'), 'source changed while sampling')
        previous = sources.setdefault(run['side'], source)
        require(source == previous, 'source changed within ' + run['side'])
        require(digest(run.get('tool_sha256')), 'invalid tool digest')
        for key in ('tool_sha256', 'python', 'platform', 'cpu_clock'):
            require(isinstance(run.get(key), str) and bool(run[key]) and run[key] == first.get(key),
                    'incompatible ' + key)
        require(run['cpu_clock'] == 'thread_time', 'thread CPU clock required')
        rows = run.get('results')
        require(isinstance(rows, list) and len(rows) == len(THEMES), 'missing or extra scenarios')
        for row, theme in zip(rows, THEMES):
            validate_scenario(row, ticks, theme, version, layout)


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


def state_digest(snapshot, rng):
    state = dict(snapshot=snapshot, rng=repr(rng))
    return hashlib.sha256(json.dumps(state, sort_keys=True).encode()).hexdigest()


class FixtureExpansionLoot:
    """Observe the fixed warrior policy each tick, outside its measured work."""
    def __init__(self, game):
        self.skill_id = expansion_actives().get(game.class_definition.id)
        self.copies = 0
        self.deaths = game.events.count('enemy_died')
        self.observe(game)

    def observe(self, game):
        if self.skill_id is None:
            return
        book, key = game.skills, self.skill_id
        board = book.board
        require(key not in board.placed_skills and key not in board.bindings
                and not book.ranks.get(key) and not book.cooldowns.get(key),
                'fixture used an expansion skill')
        copies = dict(board.stock).get(key, 0)
        deaths = game.events.count('enemy_died')
        require(copies >= self.copies, 'fixture spent expansion loot')
        if copies > self.copies:
            require(game.world.kind == 'dungeon' and copies - self.copies <= deaths - self.deaths,
                    'expansion loot must come from a dungeon kill during the fixture')
        self.copies, self.deaths = copies, deaths

    def stock(self):
        return {self.skill_id: self.copies} if self.copies else {}


def legacy_skill_catalog(state, board, additions, observed_loot):
    """Separate unused new catalog entries and independently observed loot from combat."""
    added_ids = set(additions.values())
    stock = {key: count for key, count in board.get('stock', ()) if key in added_ids and count}
    require(stock == (observed_loot or {}),
            'legacy comparison cannot omit an owned expansion gem')
    require(not any(key in added_ids for key, _ in board.get('mastery_shapes', ())),
            'legacy comparison cannot omit a reshaped expansion mastery')
    require(not any(key in added_ids for key, *_ in board.get('variant_stock', ())),
            'legacy comparison cannot omit crafted expansion loot')
    require(not any(view['definition'].get('id') in added_ids for view in state['skills']),
            'legacy comparison cannot omit a socketed expansion gem')
    retained = []
    for view in state['skill_catalog']:
        if view['definition'].get('id') not in added_ids:
            retained.append(view)
        else:
            require(view['definition']['id'] == additions.get(state.get('class_id')),
                    'legacy comparison found a different class expansion skill')
            require(view.get('rank') == 0 and view.get('slot') is None and view.get('socketed') is False
                    and view.get('remaining_cooldown') == 0,
                    'legacy comparison requires an unused expansion skill')
    return retained


def state_checkpoints(snapshot, rng, *, observed_loot=None):
    """Keep the full hash; additionally express a legacy-equivalent build in RC2's vocabulary."""
    state = plain(snapshot)
    full = state_digest(state, rng)
    if 'gem_board' not in state:
        return 'legacy-slots', full, full
    board = state.pop('gem_board')
    # This fixture measures the same *scripted*, four-bound build on both engines.
    # Native autocast, unbound gems or linked effects constitute different work.
    require(isinstance(board, dict) and board.get('auto_cast') is False,
            'legacy comparison requires gem autocast disabled')
    skills = {sid for sid in state['skill_slots'] if sid is not None}
    require({placement['gem_id'] for placement in board['placements']} == skills,
            'legacy comparison requires only the original bound skills on the board')
    state['skill_catalog'] = legacy_skill_catalog(state, board, expansion_actives(), observed_loot)
    for view in (*state['skills'], *state['skill_catalog']):
        require(view.pop('socketed') == (view['slot'] is not None),
                'socketed skill differs from legacy binding')
        for name in ('definition', 'next_rank', 'effective_definition', 'next_effective_definition'):
            definition = view[name]
            if definition is not None:
                require(definition.pop('extra_projectiles') == 0,
                        'forked projectiles cannot be compared with a legacy build')
                for field in ('inner_radius_ratio', 'close_range'):
                    if field in definition:
                        require(definition.pop(field) == 0,
                                'legacy comparison requires unchanged historical targeting')
    return 'gem-board', full, state_digest(state, rng)


def sample(output, ticks):
    import scriptfall
    from scriptfall.scripting.runtime import ScriptRuntime
    from tools.density_scenarios import initialize, strategy, summary, THEMES
    from tools.source_identity import source_identity
    root = Path(scriptfall.__file__).resolve().parents[2]
    source_before = source_identity(root)['sha256']
    tool_before = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    rows = []
    sample_layout = None
    for theme in THEMES:
        game = initialize('warrior_defensive', 15)
        loot = FixtureExpansionLoot(game)
        loot_checkpoints = [loot.stock()]
        scriptfall.bind(game)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/'policy.py'
            path.write_text(strategy('warrior_defensive', 7, 15, theme, 123))
            runtime = ScriptRuntime(path, game.logs.append)
            values = {k: [] for k in PHASES}
            states, rc2_states = [], []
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
                loot.observe(game)
                if (tick+1) % 600 == 0 or tick+1 == ticks:
                    observed = loot.stock()
                    layout, full, compatible = state_checkpoints(game.snapshot(), game.rng.getstate(),
                                                                observed_loot=observed)
                    require(sample_layout in (None, layout), 'snapshot layout changed while sampling')
                    sample_layout = layout
                    states.append(full)
                    rc2_states.append(compatible)
                    loot_checkpoints.append(observed)
            rows.append(dict(theme=theme, states=states, rc2_states=rc2_states, expansion_loot=loot_checkpoints, raw_seconds=values,
                             summaries={k: summary(v) for k, v in values.items()}))
    source_after = source_identity(root)['sha256']
    tool_after = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    require(source_after == source_before and tool_after == tool_before, 'source/tool changed while sampling')
    output.write_text(json.dumps(dict(receipt_version=3, layout=sample_layout, module=scriptfall.__file__,
        source_sha256_before=source_before, source_sha256=source_after,
        tool_sha256=tool_after, ticks=ticks, python=sys.version,
        platform=platform.platform(), cpu_clock='thread_time', results=rows), indent=2, allow_nan=False)+'\n')


def compare(runs, threshold):
    validate_runs(runs, threshold)
    comparisons = []
    for index, scenario in enumerate(runs[0]['results']):
        full_by_side = {
            side: [r['results'][index]['states'] for r in runs if r['side'] == side]
            for side in ('baseline', 'candidate')}
        reproducible = all(all(row == rows[0] for row in rows) for rows in full_by_side.values())
        mixed_layouts = len({run.get('layout') for run in runs}) > 1
        key = 'rc2_states' if mixed_layouts else 'states'
        states = [run['results'][index][key] for run in runs]
        comparison_kind = 'rc2-compatible' if mixed_layouts else 'full'
        loot_report = {}
        loot_reproducible = True
        if runs[0]['receipt_version'] >= 3:
            if mixed_layouts:
                comparison_kind = 'RC2-compatible combat'
            for side in ('baseline', 'candidate'):
                loot = [run['results'][index]['expansion_loot'] for run in runs if run['side'] == side]
                loot_report[side] = loot[0]
                loot_reproducible &= all(observation == loot[0] for observation in loot)
            if not mixed_layouts:
                loot_reproducible &= loot_report['baseline'] == loot_report['candidate']
        costs = {}
        for phase in ('callback_cpu', 'simulation_cpu'):
            costs[phase] = {}
            for metric in METRICS:
                before = statistics.median(r['results'][index]['summaries'][phase][metric] for r in runs if r['side']=='baseline')
                after = statistics.median(r['results'][index]['summaries'][phase][metric] for r in runs if r['side']=='candidate')
                costs[phase][metric] = dict(before=before, after=after, percent_change=(after/before-1)*100)
        comparison = dict(theme=scenario['theme'], full_states_reproducible=reproducible,
            state_comparison=comparison_kind,
            states_equal=reproducible and loot_reproducible and all(s==states[0] for s in states), costs=costs)
        if loot_report:
            comparison.update(expansion_loot=loot_report, expansion_loot_reproducible=loot_reproducible)
        comparisons.append(comparison)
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
    if a.ticks < 600 or a.cycles < 1 or not finite_number(a.threshold):
        p.error('ticks >= 600, cycles >= 1 and threshold >= 0 are required')
    if a.sample:
        sample(a.output, a.ticks)
        return
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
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
