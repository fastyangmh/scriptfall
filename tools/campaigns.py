"""Public-script normal/Trial campaigns with factual event measurements."""
from concurrent.futures import ProcessPoolExecutor
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import time
import scriptfall
from scriptfall.game.simulation import Simulation
from scriptfall.scripting.runtime import ScriptRuntime
from tools.build_fixtures import BUILDS, prepare


def campaign(task):
    name, scenario = task
    started = time.perf_counter()
    if scenario == 'fresh three-run':
        game = Simulation(name,123,start='town')
        scriptfall.bind(game)
        source = Path('scripts/examples/08_full_bot.py').read_text()
        target_runs = 3
    else:
        game, _, state = prepare(name)
        source = BUILDS[name].script(name).read_text()
        target_runs = state.completed_runs + 1
        if scenario == 'Trial 1':
            source = source.replace('world.enter_dungeon(tier=max(world.available_dungeon_tiers()))',
                                    'world.enter_challenge(1)')
    damage = received = 0
    reached_tiers = set()
    mechanics = {}
    last_id = game.events.views()[-1].id if game.events.views() else 0
    with TemporaryDirectory(prefix='scriptfall-build-campaign-') as directory:
        path = Path(directory)/'strategy.py'
        path.write_text(source)
        runtime = ScriptRuntime(path,game.logs.append)
        for tick in range(60000):
            if tick % 6 == 0:
                runtime.update()
            game.tick()
            if game.world.layout:
                reached_tiers.add(game.world.layout.tier)
            for event in game.events.views():
                if event.id <= last_id:
                    continue
                last_id = event.id
                if event.type == 'enemy_damaged': damage += event.data['amount']
                if event.type == 'player_damaged': received += event.data['amount']
                if event.type in ('combo_point_gained','combo_finisher','flow_changed','counter_triggered',
                                  'trap_triggered','poison_applied','burn_applied','retaliation_triggered','passive_triggered'):
                    mechanics[event.type] = mechanics.get(event.type,0) + 1
            if game.world.completed_runs >= target_runs or game.world.failed_run_number or runtime.last_error:
                break
    result = dict(build=name,scenario=scenario,class_id=game.class_definition.id,seed=123,
        completed=game.world.completed_runs >= target_runs,ticks=tick+1,duration=(tick+1)/60,
        damage=damage,damage_taken=received,deaths=game.events.count('player_died'),mechanic_events=mechanics,
        level=game.progression.level,hp=game.player.hp,script_error=runtime.last_error,
        initialized=scenario!='fresh three-run',reached_tiers=sorted(reached_tiers),
        wall_seconds=time.perf_counter()-started)
    if not result['completed']:
        result['recent_logs'] = list(game.logs)[-20:]
        from tools.failure_context import failure_context
        result['failure_context'] = failure_context(game, runtime)
    return result


def main():
    Path('build/validation').mkdir(parents=True, exist_ok=True)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workers', type=int, default=1)
    args = parser.parse_args()
    if args.workers < 1:
        parser.error('--workers must be positive')
    selected = ('warrior_burst','ranger_mobility','mage_lightning','rogue_trap','martial_spirit')
    tasks = [(name,'normal fixture') for name in BUILDS]
    tasks += [(c,'fresh three-run') for c in ('warrior','ranger','mage','rogue','martial_artist')]
    tasks += [(name,'Trial 1') for name in selected]
    replay_tasks = [(n, 'normal fixture') for n in ('warrior_burst', 'mage_fire')]
    if args.workers == 1:
        results = []
        for task in tasks:
            result = campaign(task)
            results.append(result)
            print(task, result['completed'], result['ticks'], flush=True)
        replays = [campaign(task) for task in replay_tasks]
    else:
        with ProcessPoolExecutor(max_workers=args.workers) as pool:
            results = list(pool.map(campaign, tasks))
            replays = list(pool.map(campaign, replay_tasks))
    for replay in replays:
        original = next(r for r in results if r['build']==replay['build'] and r['scenario']==replay['scenario'])
        assert {k:v for k,v in original.items() if k!='wall_seconds'} == {k:v for k,v in replay.items() if k!='wall_seconds'}
        original['deterministic_replay'] = True
    Path('build/validation/campaigns.json').write_text(json.dumps(results,indent=2)+'\n')
    for r in results:
        print(r['build'],r['scenario'],r['completed'],r['ticks'],flush=True)
    assert all(r['completed'] and not r['script_error'] for r in results), 'See campaign JSON for failures'


if __name__ == '__main__':
    main()
