"""Bounded B2 lifecycle and save probe; writes only beneath the chosen output.

Initialized level-10 encounters and host-applied lethal damage accelerate lifecycle
validation. These runs do not represent natural progression or visible frame times.
Timing and SQL/allocation instrumentation run separately.
"""
import argparse
import cProfile
from dataclasses import replace
import hashlib
from importlib.metadata import distributions
import json
import os
import platform
from pathlib import Path
from tools.metrics import peak_rss_bytes
from random import Random
import statistics
import subprocess
import time
import tracemalloc
from uuid import UUID

from sqlalchemy import event
from scriptfall.application import Application
from scriptfall.game.commands import EnterDungeon, ExitDungeon, Interact
from scriptfall.game.combat.damage import DamageEvent
from scriptfall.game.items.generation import generate_item
from scriptfall.game.items.models import Rarity
from scriptfall.game.progression import Progression
from scriptfall.game.simulation import Simulation
from scriptfall.game.skills import DamageType
from scriptfall.persistence.mappers import RunRecord


def identity():
    paths = sorted([*Path('src').rglob('*.py'), *Path('tests').rglob('*.py'),
                    *Path('tools').rglob('*.py'), Path('pyproject.toml'), Path('uv.lock')])
    return dict(head=subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip(),
                status=subprocess.check_output(['git', 'status', '--short'], text=True),
                hashes={str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},
                python=subprocess.check_output(['.venv/bin/python', '--version'], text=True).strip(),
                dependencies=sorted(f'{d.metadata["Name"]}=={d.version}' for d in distributions()),
                load=os.getloadavg(), platform=platform.platform(), processors=os.cpu_count(),
                measured_at=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()))


def rss():
    # macOS reports ru_maxrss in bytes. ps reports current resident KiB.
    try:
        current = int(subprocess.check_output(['ps', '-o', 'rss=', '-p', str(os.getpid())], text=True)) * 1024
    except (OSError, ValueError, subprocess.CalledProcessError):
        current = None
    return dict(current_bytes=current, peak_bytes=peak_rss_bytes())


def transition(game, cycle, on_enter=None):
    entrance = next(o for o in game.world.objects.values() if o.kind == 'entrance')
    game.player.x, game.player.y = game.world.terrain.center(entrance.cell)
    theme = ('ashen_catacombs', 'infernal_crypt')[cycle % 2]
    game.world_actions.execute(EnterDungeon(seed=123 + cycle, theme=theme))
    assert game.world.kind == 'dungeon'
    if on_enter is not None:
        on_enter()
    for enemy in tuple(game.enemies):
        enemy.hp = 0
        damage = DamageEvent(0, enemy.id, DamageType.PHYSICAL, 10000, False)
        game._record_damage(damage)
        game._record_damage(damage)  # duplicate must not award twice
    game.observe()
    if cycle % 4 < 2:
        # Seal Breaker requires ordinary interactions even after every hostile dies.
        for seal in tuple(o for o in game.world.objects.values() if o.kind == 'seal' and o.state == 'unused'):
            game.player.x, game.player.y = game.world.terrain.center(seal.cell)
            game.world.discover((game.player.x, game.player.y))
            game.observe()
            game.world_actions.execute(Interact(seal.id))
        assert game.world.objective is None or game.world.objective.completed
        portal = next(o for o in game.world.objects.values() if o.kind == 'exit')
        game.player.x, game.player.y = game.world.terrain.center(portal.cell)
        game.world_actions.execute(ExitDungeon())
    else:
        game.player.hp = 0
        game.recover_from_death()
    game.tick()
    assert game.world.kind == 'town'


def lifecycle(cycles):
    game = Simulation(start='town', seed=123, progression=Progression(level=10))
    rows = []
    tracemalloc.start()
    for cycle in range(cycles):
        transition(game, cycle)
        allocated, peak = tracemalloc.get_traced_memory()
        rows.append(dict(cycle=cycle + 1, ticks=game.ticks, simulated_seconds=game.ticks / 60,
                         enemies=len(game.enemies), effects=sum(len(e.effects) for e in [game.player, *game.enemies]),
                         traps=len(game.skills.mechanics.traps), processed=len(game._processed_deaths),
                         rewarded=len(game._rewarded_monsters), spotted=len(game._spotted), observed_items=len(game._observed_items),
                         events=len(game.events.views()), logs=len(game.logs), damage=len(game.damage_events),
                         allocated=allocated, allocation_peak=peak, **rss()))
    tracemalloc.stop()
    return dict(warmup_cycles=5, cycles=cycles, rows=rows,
                outcome=dict(level=game.progression.level, xp=game.progression.xp, gold=game.economy.wallet.gold,
                             completed=game.world.completed_runs, failed=game.events.count('run_failed'),
                             deaths=game.events.count('enemy_died'),
                             event_digest=hashlib.sha256(repr([(e.type, e.source_id, e.target_id) for e in game.events.views()]).encode()).hexdigest()))


def fixture(path, count):
    app = Application.open(path, new=True, seed=123, log=lambda _: None)
    items = tuple((i, generate_item('iron_sword', Rarity.RARE, 10, Random(i))) for i in range(24))
    stamp = app.state.created_at
    runs = tuple(RunRecord(str(UUID(int=i + 1)), i + 1, 123 + i, 'warrior', stamp,
                           stamp, True, True, level_at_completion=1) for i in range(count))
    state = replace(app.state, inventory=items, entered_runs=count, completed_runs=count, runs=runs)
    app.repository.save(state)
    app.database.close()
    return Application.open(path, log=lambda _: None)


def persisted_lifecycle(output, cycles):
    path = output / 'lifecycle.db'
    if path.exists():
        raise ValueError(f'Refusing to reuse fixture {path}')
    app = Application.open(path, new=True, seed=123, log=lambda _: None)
    # Initialize level 10 explicitly to unlock both themes.
    app.repository.save(replace(app.state, level=10, skill_points=None,
                                skill_ranks=(), skill_slots=()))
    app.database.close()
    app = Application.open(path, log=lambda _: None)
    rows = []
    for cycle in range(cycles):
        transition(app.simulation, cycle, app._observe)
        assert app.save() and not app.pending_save
        rows.append(dict(cycle=cycle + 1, history=len(app.runs),
                         processed=len(app.simulation._processed_deaths),
                         rewarded=len(app.simulation._rewarded_monsters)))
    expected = app.state
    app.database.close()
    reopened = Application.open(path, log=lambda _: None)
    assert reopened.state.runs == expected.runs
    reopened.database.close()
    return dict(rows=rows, completed=sum(r.returned_to_town for r in expected.runs),
                failed=sum(r.failed for r in expected.runs), fresh_reload=True)


def distribution(values):
    values = sorted(values)
    return dict(n=len(values), median_ms=statistics.median(values), p95_ms=values[int(.95 * (len(values)-1))], max_ms=max(values))


def saves(output, samples):
    results = []
    for count in (0, 100, 1000):
        path = output / f'history-{count}.db'
        if path.exists():
            raise ValueError(f'Refusing to reuse fixture {path}')
        app = fixture(path, count)
        with app.database.engine.connect() as conn:
            pragmas = {key: conn.exec_driver_sql('PRAGMA ' + key).scalar() for key in ('journal_mode', 'synchronous', 'foreign_keys')}
        app.save()  # warm-up, outside samples
        totals, captures, repositories = [], [], []
        for _ in range(samples):
            start = time.perf_counter(); assert app.save(); totals.append((time.perf_counter()-start)*1000)
            start = time.perf_counter(); state = app.capture(); captures.append((time.perf_counter()-start)*1000)
            start = time.perf_counter(); app.repository.save(state); repositories.append((time.perf_counter()-start)*1000)
        statements = []
        commits = []
        def sql(conn, cursor, statement, parameters, context, many):
            statements.append(dict(sql=statement, executions=len(parameters) if many else 1, affected=cursor.rowcount))
        def begin(conn):
            conn.info['b2_start'] = time.perf_counter()
        def commit(conn):
            commits.append((time.perf_counter()-conn.info['b2_start'])*1000)
        event.listen(app.database.engine, 'after_cursor_execute', sql)
        event.listen(app.database.engine, 'begin', begin)
        event.listen(app.database.engine, 'commit', commit)
        profiler = cProfile.Profile(); profiler.enable(); assert app.save(); profiler.disable()
        profiler.dump_stats(str(output / f'history-{count}.prof'))
        event.remove(app.database.engine, 'after_cursor_execute', sql)
        event.remove(app.database.engine, 'begin', begin)
        event.remove(app.database.engine, 'commit', commit)
        # load uses a fresh session, never the save identity map.
        loaded = app.repository.load()
        assert loaded.runs == app.state.runs and loaded.inventory == app.state.inventory
        results.append(dict(history=count, owned_items=24, pragmas=pragmas, application_save=distribution(totals),
                            capture=distribution(captures), repository_save=distribution(repositories),
                            instrumented_transaction_to_commit_event_ms=commits,
                            sql=statements, database_bytes=path.stat().st_size))
        app.database.close()
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--cycles', type=int, default=40)
    parser.add_argument('--samples', type=int, default=20)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / 'identity.json').write_text(json.dumps(identity(), indent=2))
    result = dict(lifecycle=lifecycle(args.cycles), saves=saves(args.output, args.samples),
                  persisted_lifecycle=persisted_lifecycle(args.output, args.cycles))
    (args.output / 'results.json').write_text(json.dumps(result, indent=2))
    print(json.dumps({key: value for key, value in result['lifecycle'].items() if key != 'rows'}, indent=2))
    for row in result['saves']:
        print(row['history'], row['application_save'])


if __name__ == '__main__':
    main()
