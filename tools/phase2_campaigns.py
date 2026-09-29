"""Phase 2 factual public-script campaigns and deterministic replay evidence."""
from dataclasses import asdict
import argparse
import json
from pathlib import Path
from scriptfall.scripting.runner import run_dungeon
from tools.phase2_measurements import BUILDS
from tools.balance_report import benchmark_state, campaign


def facts(result, scenario, build=None):
    return dict(scenario=scenario, build=build, class_id=result.class_id,
        seed=result.seed, completed=result.completed, ticks=result.ticks,
        hp=result.health, level=result.level, xp=result.xp, tiers=result.tiers,
        stats=asdict(result.stats))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=Path('docs/v020-phase2-campaigns.json'))
    args = parser.parse_args()
    results = []
    for name, (class_id, power) in BUILDS.items():
        state = benchmark_state(class_id,power)
        script = Path('scripts/examples')/(name+'_starter.py')
        result = run_dungeon(class_id,123,script=script,starting_state=state)
        assert result.completed, result.events[-15:]
        record = facts(result,'ranked four-slot strategy',name)
        if name in ('rogue_crit','martial_flurry'):
            assert result == run_dungeon(class_id,123,script=script,starting_state=state)
            record['deterministic_replay'] = True
        results.append(record)
        print(name, result.ticks, flush=True)
    for class_id in ('rogue','martial_artist'):
        result = run_dungeon(class_id,123,runs=3,script=Path('scripts/examples/08_full_bot.py'))
        assert result.completed and result.level > 1, result.events[-15:]
        results.append(facts(result,'fresh three-run progression'))
        print(class_id,'fresh progression',result.ticks,flush=True)
        for theme in ('ashen_catacombs','infernal_crypt'):
            result,_ = campaign(class_id,theme)
            assert result['completed'],result
            results.append(dict(scenario='Abyss Trial 1',**result))
            print(class_id,theme,'Trial',result['ticks'],flush=True)
    args.output.write_text(json.dumps(results,indent=2)+'\n')


if __name__ == '__main__':main()
