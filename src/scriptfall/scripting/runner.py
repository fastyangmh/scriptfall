"""Headless public-script dungeon verification; imports no rendering modules."""
import argparse
from collections import deque
from dataclasses import dataclass
from pathlib import Path
import scriptfall
from scriptfall.game.simulation import Simulation
from scriptfall.game.classes import CLASSES
from scriptfall.game.stats import Stats
from scriptfall.scripting.runtime import ScriptRuntime


@dataclass(frozen=True)
class RunResult:
    class_id: str
    seed: int
    ticks: int
    completed: bool
    health: float
    stats: Stats
    events: tuple[str, ...]
    level: int = 1
    xp: int = 0
    tiers: tuple[int, ...] = ()
    first_run: 'RunResult | None' = None
    stop_reason: str = 'completed'
    diagnostic: dict | None = None


def run_dungeon(class_id: str, seed: int, max_ticks: int = 30000,
                script: Path = Path('scripts/player.py'), runs: int = 1, *,
                starting_state=None, loot_profiles=None) -> RunResult:
    if runs not in (1, 2, 3):
        raise ValueError('Example runner supports one to three runs')
    if starting_state is None:
        game = Simulation(class_id, seed, start='town', loot_profiles=loot_profiles)
    else:
        from scriptfall.persistence.mappers import restore
        if starting_state.class_id != class_id or starting_state.seed != seed:
            raise ValueError('Starting save must match class and seed')
        game = restore(starting_state, loot_profiles=loot_profiles)
    target_runs = game.world.completed_runs + runs
    # Larger host-side log retention for diagnostics; no gameplay rules change.
    game.logs = deque(maxlen=10000)
    game.items.log = game.logs.append
    scriptfall.bind(game)
    runtime = ScriptRuntime(script, game.logs.append)
    tick = -1
    tiers = []
    observed_run = game.world.run
    first_run = None
    initial_completed = game.world.completed_runs
    for tick in range(max_ticks):
        if tick % 6 == 0:
            runtime.update(game.ticks)
        game.tick()
        if game.world.run != observed_run:
            observed_run = game.world.run
            tiers.append(game.world.layout.tier)
        if runs > 1 and first_run is None and game.world.completed_runs > initial_completed:
            first_run = RunResult(class_id, seed, tick + 1, True,
                game.player.hp, game.player.stats.derived, tuple(game.logs),
                game.progression.level, game.progression.xp, tuple(tiers))
        if (runtime.last_error or game.world.completed_runs >= target_runs
                or game.world.failed_run_number or game.player.hp <= 0):
            break
    completed = game.world.completed_runs >= target_runs
    stop_reason = ('script_error' if runtime.last_error else 'completed' if completed else
                   'failed_run' if game.world.failed_run_number else 'death' if game.player.hp <= 0 else 'tick_limit')
    diagnostic = None
    if not completed or runtime.last_error:
        diagnostic = dict(callback=runtime.last_callback, tick=game.ticks,
            last_execution_tick=runtime.last_execution_tick, error=runtime.last_error,
            limit_diagnostic=runtime.limit_diagnostic, seconds=runtime.seconds, lines=runtime.lines,
            pending_commands=[type(command).__name__ for command in game.commands.pending()[-8:]])
    return RunResult(class_id, seed, tick + 1, completed,
                     game.player.hp, game.player.stats.derived, tuple(game.logs),
                     game.progression.level, game.progression.xp, tuple(tiers), first_run, stop_reason, diagnostic)


def main() -> None:
    parser = argparse.ArgumentParser(description='Run the public dungeon script headlessly')
    parser.add_argument('--class', dest='class_id', choices=tuple(CLASSES), default='warrior')
    parser.add_argument('--seed', type=int, default=123)
    parser.add_argument('--ticks', type=int, default=30000)
    parser.add_argument('--runs', type=int, choices=(1, 2, 3), default=1, help='Consecutive progression runs through the public script')
    parser.add_argument('--script', type=Path, default=Path('scripts/player.py'))
    args = parser.parse_args()
    result = run_dungeon(args.class_id, args.seed, args.ticks, args.script, args.runs)
    counts = {label: sum(needle in e for e in result.events) for label, needle in
              (('doors', '[World] Opened door'), ('chests', '[World] Opened chest'),
               ('shrines', '[World] Activated'), ('pickups', '[Item] Picked up'),
               ('equips', '[Item] Equipped'), ('boss summons', '[Boss] Grave Warden summons'))}
    print(f'{result.class_id} seed={result.seed}: {"COMPLETE" if result.completed else "FAILED"}, '
          f'{result.ticks} ticks, HP={result.health:.1f}, attack_power={result.stats.attack_power:g}')
    print(', '.join(f'{key}={value}' for key, value in counts.items()))
    print(f'level={result.level}, XP={result.xp}, tiers={result.tiers}')
    if not result.completed:
        print(f'stop_reason={result.stop_reason}; diagnostic={result.diagnostic!r}')
        print('\n'.join(result.events[-12:]))
        raise SystemExit(1)


if __name__ == '__main__':
    main()
