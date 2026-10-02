"""F1 same-build allocation tradeoffs and exact zero-allocation comparisons."""
from dataclasses import asdict
import argparse
import json
from pathlib import Path
from scriptfall.game.commands import AllocateAttribute
from scriptfall.game.attributes import available_points
from tools.build_fixtures import BUILDS
from tools.strategy_measurements import measure
from tools.set_measurements import SET_BUILDS, setup_set


def zero_measurements():
    results = {name: measure(name) for name in BUILDS}
    results.update({f'{set_id}:4': measure(name, setup=lambda game, id=set_id: setup_set(game, id, 4))
                    for set_id, name in SET_BUILDS.items()})
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    zero = zero_measurements()
    assert json.loads(json.dumps(zero)) == json.loads(args.baseline.read_text()), 'Zero-allocation gameplay changed'
    profiles = {'warrior_burst': ('strength', 'dexterity'), 'ranger_crit': ('dexterity', 'strength'),
                'mage_fire': ('intelligence', 'strength'), 'rogue_crit': ('dexterity', 'strength'),
                'martial_flurry': ('dexterity', 'strength')}
    results = []
    for build, directions in profiles.items():
        for attribute in directions:
            stats = {}
            def setup(game):
                before = game.player.stats.derived
                game._command(AllocateAttribute(attribute, 10))
                assert dict(game.attributes.allocations)[attribute] == 10
                after = game.player.stats.derived
                stats.update(level=game.progression.level, allocated=dict(game.attributes.allocations),
                             remaining=available_points(game.progression.level, game.attributes.allocations),
                             before=asdict(before), after=asdict(after),
                             delta={name:getattr(after, name)-value for name, value in asdict(before).items()
                                    if getattr(after, name) != value})
            first = measure(build, setup=setup)
            assert first == measure(build, setup=setup)
            results.append(dict(build=build, attribute=attribute, cost=10, **stats, result=first,
                                zero_result=zero[build]))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(dict(zero_allocation_exact_head_comparisons=len(zero),
        zero=zero, profiles=results, note='Initialized level-20 builds, fixed gear/ranks, 600-tick training fixtures; not natural progression balance.'), indent=2)+'\n')
    print(f'{len(zero)} exact HEAD gameplay comparisons; {len(results)} allocated scenarios with exact replay')
    for result in results:
        print(result['build'], result['attribute'], result['delta'], 'damage', result['result']['damage'])


if __name__ == '__main__':
    main()
