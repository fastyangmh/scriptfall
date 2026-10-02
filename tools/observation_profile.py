"""Bounded B1 source probes; uncached mode is a diagnostic counterfactual only."""
import argparse
from contextlib import nullcontext
import cProfile
import hashlib
import json
import os
from pathlib import Path
import tempfile
import tracemalloc
from time import perf_counter

import scriptfall
from scriptfall.game.commands import EnterDungeon
from scriptfall.game.simulation import Simulation
import scriptfall.scripting.runtime as runtime_module
from scriptfall.scripting.runtime import ScriptRuntime
from tools.density_scenarios import initialize, summary


SCALAR = '''from scriptfall import player, world, events
def update():
    for _ in range(100):
        _ = player.hp, player.gold, events.tick, world.in_dungeon()
'''


def probe(workload, cached, mode):
    diagnostic = mode != 'timing'
    game = initialize('warrior_whirlwind', 15) if workload in ('dense', 'encounter') else Simulation(
        'ranger' if workload == 'ranger' else 'warrior', 7 if workload == 'ranger' else 123, start='town')
    if workload in ('dense', 'encounter'):
        game.commands.submit(EnterDungeon(123, 7, 'ashen_catacombs', 15))
        game.tick()
        from collections import Counter
        counts = Counter(p.room_id for p in game.world.layout.monsters)
        room = next(r for r in game.world.layout.rooms if counts[r.id] == 4)
        game.player.x, game.player.y = game.world.terrain.center((room.x+1, room.y+2))
        game.world.discover((game.player.x, game.player.y))
        game.observe()
    source = SCALAR if workload in ('scalar', 'dense') else Path(
        'scripts/player.py' if workload == 'ranger' else
        'scripts/examples/warrior_whirlwind.py' if workload == 'encounter' else
        'scripts/examples/08_full_bot.py').read_text()
    snapshots = 0
    original = game.snapshot
    def counted():
        nonlocal snapshots
        snapshots += 1
        return original()
    if diagnostic:
        game.snapshot = counted
    scriptfall.bind(game)
    original_batch = runtime_module.observation_batch
    if not cached:
        runtime_module.observation_batch = nullcontext
    profile = cProfile.Profile() if mode == 'profile' else None
    costs, errors, cold = [], [], []
    initial = dict(enemies=len(game.enemies), inventory=len(game.items.inventory.items()),
                   width=game.width, height=game.height, visible_enemies=len(original().enemies))
    try:
        with tempfile.TemporaryDirectory(prefix='scriptfall-b1-') as directory:
            path = Path(directory) / 'probe.py'
            path.write_text(source)
            runtime = ScriptRuntime(path, game.logs.append)
            if profile:
                tracemalloc.start()
                profile.enable()
            cold_started = perf_counter()
            runtime.update(game.ticks)
            cold_update_ms = (perf_counter() - cold_started) * 1000
            cold.append(runtime.last_execution_ms / 1000)
            if runtime.last_error:
                errors.append(runtime.limit_diagnostic or runtime.last_error)
            bound = 45000 if workload == 'ranger' else 1800 if workload in ('automation', 'encounter') else 30
            for tick in range(0 if errors else bound):
                if workload in ('scalar', 'dense') or (tick > 0 and tick % 6 == 0):
                    runtime.update(game.ticks)
                    costs.append(runtime.last_execution_ms / 1000)
                    if runtime.last_error:
                        errors.append(runtime.limit_diagnostic or runtime.last_error)
                        break
                if workload not in ('scalar', 'dense'):
                    game.tick()
                if (workload == 'ranger' and game.world.completed_runs >= 3) or game.world.failed_run_number or errors:
                    break
            allocation = None
            if profile:
                profile.disable()
                allocation = dict(zip(('current_bytes', 'peak_bytes'), tracemalloc.get_traced_memory()))
                tracemalloc.stop()
                profile.dump_stats(str(OUTPUT / f'{workload}-{cached}.prof'))
            # Generated item/run UUIDs differ across fresh simulations; preserve
            # raw state for inspection, compare deterministic gameplay/log facts.
            (OUTPUT / f'{workload}-{cached}-{mode}-state.txt').write_text(repr(original()))
            logs = [line for line in game.logs if not line.startswith('[Script] Loaded')]
            result = dict(workload=workload, cached=cached, mode=mode,
                seed=game.seed, class_id=game.class_definition.id, initial=initial,
                callbacks=runtime.executions, snapshot_constructions=snapshots if diagnostic else None,
                cold=summary(cold), cold_update_ms=cold_update_ms, warm=summary(costs), allocations=allocation, errors=errors,
                gameplay=dict(ticks=game.ticks, level=game.progression.level, xp=game.progression.xp,
                    hp=game.player.hp, completed_runs=game.world.completed_runs,
                    failed_run_number=game.world.failed_run_number, map_kind=game.world.kind,
                    deaths=game.events.count('player_died'), log_digest=hashlib.sha256(json.dumps(logs).encode()).hexdigest()),
                host_load=os.getloadavg(), source_sha256=hashlib.sha256(source.encode()).hexdigest())
            return result
    finally:
        runtime_module.observation_batch = original_batch
        if tracemalloc.is_tracing():
            tracemalloc.stop()


def main():
    global OUTPUT
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    OUTPUT = args.output
    OUTPUT.mkdir(parents=True, exist_ok=True)
    results = []
    # Full Ranger replay is ordinary timing only: allocation/CPU instrumentation
    # can itself exhaust the unchanged deadline. Profile the three shorter cases.
    for workload in ('scalar', 'automation', 'ranger', 'dense', 'encounter'):
        for mode in (('timing', 'count') if workload == 'ranger' else ('timing', 'count', 'profile')):
            for cached in (False, True):
                result = probe(workload, cached, mode)
                results.append(result)
                print(json.dumps(result), flush=True)
                (OUTPUT / 'measurements.json').write_text(json.dumps(results, indent=2)+'\n')


if __name__ == '__main__':
    main()
