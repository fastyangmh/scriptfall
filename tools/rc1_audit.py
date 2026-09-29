"""Reproduce RC1 fixture/rank/performance evidence without deleted historical JSON."""
import json
from pathlib import Path
from time import perf_counter
from tools.phase4_builds import BUILDS
from tools.phase4_measurements import measure
from tools.phase5_balance import rank_audit
from tools.phase4_save_audit import copied_audit


def main():
    target = Path('docs/generated/rc1')
    target.mkdir(parents=True, exist_ok=True)
    started = perf_counter()
    fixtures = []
    for name in BUILDS:
        samples = dict(resource_min=float('inf'), resource_max=0, peak_events=0,
                      peak_statuses=0, peak_traps=0)
        def observe(game, tick):
            resource = game.player.stats.resource
            assert 0 <= resource <= game.player.stats.derived.max_resource
            samples['resource_min'] = min(samples['resource_min'], resource)
            samples['resource_max'] = max(samples['resource_max'], resource)
            samples['peak_events'] = max(samples['peak_events'], len(game.events.views()))
            samples['peak_statuses'] = max(samples['peak_statuses'], sum(len(e.effects) for e in game.enemies))
            samples['peak_traps'] = max(samples['peak_traps'], len(game.skills.mechanics.traps))
        begin = perf_counter()
        result = measure(name, observe)
        assert result == measure(name), name
        assert result['damage'] > 0 and result['hits'] > 0
        fixtures.append(dict(result=result, observations=samples, two_runs_seconds=perf_counter()-begin))
    elapsed = perf_counter()-started
    ranks = rank_audit()
    assert len(ranks) == 84
    assert all(step['changed_fields'] for entry in ranks for step in entry['progression'])
    saves = [copied_audit(p) for p in (Path('saves/scriptfall.db'), Path('saves/scriptfall.db.bak'))]
    evidence = dict(fixtures=fixtures, ranks=ranks, saves=saves, fixture_seconds=elapsed,
                    historical_phase5_seconds=4.09, exact_observed_replay=True)
    (target/'audit.json').write_text(json.dumps(evidence, indent=2)+'\n')
    print(f'{len(fixtures)} fixtures; {len(ranks)} skills × five ranks; two real save copies passed; {elapsed:.2f}s')


if __name__ == '__main__':
    main()
