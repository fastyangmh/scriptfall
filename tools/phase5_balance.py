"""Reproduce the frozen Phase 4 baseline; factual reports, no tuning or rankings.

Run from the repository root: .venv/bin/python -m tools.phase5_balance
Add --campaigns to rerun the existing 25 headless scenarios (sequentially).
"""
import argparse
from collections import Counter
from dataclasses import asdict
import json
from pathlib import Path
import time

from scriptfall.game.classes import CLASSES
from scriptfall.game.skills import SKILLS, CLASS_PASSIVES
from tools.phase4_builds import BUILDS
from tools.phase4_campaigns import campaign
from tools.phase4_measurements import measure


def consolidate(measurements, campaigns):
    """Join by fixture ID and scenario, never by position or relative damage."""
    indexed = {r['build']: r for r in measurements}
    assert len(indexed) == len(measurements) == len(BUILDS)
    assert set(indexed) == set(BUILDS)
    assert len(campaigns) == 25
    assert len({(r['build'], r['scenario']) for r in campaigns}) == 25
    normals = {r['build']: r for r in campaigns if r['scenario'] == 'normal fixture'}
    assert len(normals) == len(BUILDS) and set(normals) == set(BUILDS)
    rows = []
    for name, fixture in BUILDS.items():
        dummy, normal = indexed[name], normals[name]
        assert dummy['class_id'] == normal['class_id'] == fixture.class_id
        assert tuple(dummy['slots']) == fixture.slots
        assert tuple(dummy['ranks']) == fixture.ranks
        active = sum(SKILLS[s].category == 'active' for s in fixture.slots)
        rows.append(dict(build=name, class_id=fixture.class_id, character_level=20,
            equipment_level=37, slots=list(fixture.slots), ranks=list(fixture.ranks),
            active_slots=active, passive_slots=4-active,
            resource_name=CLASSES[fixture.class_id].resource_name,
            training=dummy, normal=normal))
    return rows


def render(rows, replay_equal, campaign_source, timings, observations):
    lines = ['# v0.2 Phase 5 balance baseline', '',
        'Feature scope is frozen at `0.2.0.dev0`, API 1.0, schema 6. Only the three empty movement Rank 2 cooldown steps have been corrected. Human-tested builds: **0**; human balance conclusions remain pending.', '',
        '## Reproduction and measurement boundaries', '',
        'Run `.venv/bin/python -m tools.phase5_balance --campaigns` from the repository root. JSON: [full measurements](docs/v020-phase5-balance.json). This table preserves fixture declaration order, with no tiers or rankings.', '',
        f'Campaign source: `{campaign_source}`. Training measurements were rerun twice; exact Phase 4 equality: **{replay_equal}**. Character level is **20**, equipment item level **37**; the old fixture description calls the equipment level 37, not the character level.', '',
        'DPS, paid/generated resources, passive and Legendary counters come from the ten-second dummy scenario. Clear duration, incoming damage and deaths come from the normal campaign. These are separate experiments. Single/group/reactive dummy setups differ; lightning has five targets, other groups three, reactive builds have a sparring attacker. Dummy DPS cannot establish class superiority.', '',
        'Explicit generated resource is capped restoration and excludes continuous regeneration. Net depletion differs from gross payment. Continuous passives/powers are not activation events; zero activations do not establish uselessness. Status seconds mean any affected dummy, not summed victim-seconds.', '',
        '## Fifteen fixtures', '',
        '| Class | Build | Dummy scenario | Active/passive | DPS | Normal result | Run ticks / seconds | Damage taken | Deaths | Resource paid / explicit generated | Mechanic usage | Passive / Legendary activations |',
        '| --- | --- | --- | --- | ---: | --- | --- | ---: | ---: | --- | --- | --- |']
    for row in rows:
        d, n = row['training'], row['normal']
        mechanic = f"Combo {d['combo_generated']}/{d['combo_spent']}; Flow {d['flow_gained']}/{d['flow_consumed']}; counter {d['counters_triggered']}; trap {d['trap_triggers']}; burn {d['burn_applications']}; retaliation {d['retaliations']}"
        lines.append(f"| {row['class_id']} | {row['build']} | {d['scenario']} | {row['active_slots']}/{row['passive_slots']} | {d['dps']:.2f} | {'clear' if n['completed'] else 'fail'} | {n['ticks']} / {n['duration']:.2f} | {n['damage_taken']:.2f} | {n['deaths']} | {d['resource_spent']:.2f} / {d['resource_generated']:.2f} | {mechanic} | {d['passive_triggers']} / {d['legendary_activations']} |")
    lines += ['', '## Equipment, ranks and statuses', '',
        'The JSON records every slot, learned rank, equipped rank, deduplicated fixture power and every item base/affix roll. Burn/poison/slow uptime, crits, hits and resource net depletion are retained. Normal damage and clear/fail are in each `normal` record. Human session records use the template in [the human report](V020_HUMAN_PLAYTEST_REPORT.md); unavailable metrics remain unknown.', '',
        '## Within-class observations and investigations', '',
        '- Warrior: compare Whirlwind, Rally burst and guarded defense. Defensive retaliation resolves nine times against the sparring attacker, whose damage is outside dummy DPS. Defense tradeoffs need matched incoming-threat human tests.',
        '- Ranger: compare isolated crit, area volleys and mobility windows. Splitting Arrows has zero dummy activations in an isolated single-target setup; test groups before calling it broken.',
        '- Mage: fire and frost use three targets; lightning uses five. Fire/frost dummy damage is over twice Warrior area damage, but normal campaign damage and duration do not reproduce that ratio. No 3× class advantage without downside is established. Match geometry, equipment and incoming threats before judging this outlier.',
        '- Rogue: finisher uses one target; poison/trap use groups. Combo generation/spending, poison and trap counters show functioning paths, but cannot establish strict domination across differing contexts.',
        '- Martial Artist: Flurry uses one target; Counter uses a reactive attacker; Spirit Burst uses a group. Equal explicit paid/generated Spirit in two fixtures is intended hit generation with a cap, not evidence of an infinite loop. Sustained missed-hit/starvation tests and human threat timing remain pending.', '',
        '## Four slots and passive selection', '']
    for cls in CLASSES:
        subset = [r for r in rows if r['class_id'] == cls]
        counts = Counter(s for r in subset for s in r['slots'] if SKILLS[s].category == 'passive')
        lines.append(f"- {cls}: " + ', '.join(f"{r['build']} {r['active_slots']} active/{r['passive_slots']} passive" for r in subset) + '. Passive fixture frequency: ' + ', '.join(f'{s} {count}/3' for s,count in counts.items()) + '. Catalog passives absent from this fixture sample: ' + ', '.join(s for s in CLASS_PASSIVES[cls] if s not in counts) + '.')
    lines += ['', 'No passive appears in all three fixtures of its class. Hand-authored selections are not human pick rates. Catalog passives absent from these fifteen fixtures are untested by this selection sample, not rejected by players. Continuous modifiers need controlled removal comparisons before judging value. Human testing should attempt all five active/passive ratios, retaining ordinary attack; no slot-count change is justified.', '',
        '## Rank, resource, Legendary and Python findings', '',
        'Existing Phase 4 tests cover ranks 1–5, selected 3/5 breakpoints, slot ratios, bounded resource restoration and non-recursive proc paths. A [full rank-definition audit](docs/v020-phase5-ranks.json) records every active/passive at ranks 1–5 and the exact fields changed at each step. These are resolved definitions, not combat measurements or subjective value scores. Baseline fixtures use ranks 3/5, so they do not alone prove rank pacing or absence of starvation at low level. Resolved before human playtest: the three formerly Medium empty Rank 2 findings for Ranger Dash, Mage Teleport and Rogue Shadowstep. Final Legendary/class-mechanic resolution confirmed Rank 1 and Rank 2 were identical: zero damage/duration fields multiplied by rank scaling remain zero, movement distance/range are unscaled, and default cost/cooldown factors are both 1 at ranks 1/2. Only these skills now use cooldown factors `(1, .975, .95, .9, .85)`. Dash Rank 2 changes 4 to 3.9 seconds; Teleport and Shadowstep change 5 to 4.875 seconds. Costs, range, geometry, mechanics and ranks 3–5 stay intact. Each adjacent rank now has a distinct cooldown. The cast applies the same ranked cooldown with existing CDR/attack-speed factors; the build panel, next-rank preview and public SkillView share its definition. The HUD shows its actual remaining countdown; no separate skill-hover tooltip exists. Focused regressions are in `tests/test_mobility_ranks.py`; current validation and tester artifact are recorded in [the Phase 5 report](V020_PHASE5_REPORT.md). No global rank model is changed.', '',
        'The fifteen shipped public strategies differ in generator/spender order, status refresh, setup windows, positioning and observed counter threats. Shared navigation/loot logic is intentional. Human judgment of meaningful strategy differences and API sufficiency is pending; no convenience API or fog exposure is added.', '',
        '## Difficulty and performance limits', '',
        'The existing 25 scenarios cover 15 equipped normal fixtures, five fresh three-run campaigns and five selected Trial 1 builds. They do not establish mid-progression archetype coverage or highest-Trial balance. Human early/mid/high-normal observations are still required; Trial 10 is not a tuning target.', '',
        f"Fresh dummy measurements and exact replay took {timings:.2f}s locally. Per-fixture wall timings are in JSON, host/load dependent and unsuitable for performance regression claims. Campaign wall timings are retained in the campaign records. JSON also records resource min/max and empty ticks, emitted/retained events, peak enemy status count and peak traps for the observed dummy replay. Emitted events exclude the first sampled tick. These finite ten-second samples do not establish sustained performance or low-rank resource health. VFX accumulation, UI frame-time and multi-monitor human measurements remain pending; no optimization is justified by this dataset.", '',
        '## Changes and before/after evidence', '',
        'The three empty Rank 2 cooldown steps are corrected as described above. The retained Rank 3/5 dummy baseline is unaffected; no DPS, cost, range or mechanic coefficient changed. Future corrections require problem evidence, controlled before measurement, smallest adjustment, after measurement and focused regression coverage. No automated tuning is performed.', '']
    lines += ['## Read-only ten-second observations', '',
        '| Build | Resource min / max / capacity | Empty-resource ticks | Emitted / peak retained events | Peak enemy statuses / traps |',
        '| --- | --- | ---: | --- | --- |']
    for sample in observations:
        lines.append(f"| {sample['build']} | {sample['resource_min']:.2f} / {sample['resource_max']:.2f} / {sample['resource_capacity']:.2f} | {sample['empty_resource_ticks']} | {sample['emitted_events']} / {sample['peak_retained_events']} | {sample['peak_enemy_statuses']} / {sample['peak_traps']} |")
    lines += ['', 'Empty-resource ticks are sampled after each simulation tick, not failed-cast counts. A build can lack enough resource for a skill while still above zero. No empty ticks in heavily geared fixtures do not establish low-level usability. Continuous regeneration rate is recorded separately in JSON; explicit generation in the main table excludes it.', '']
    return '\n'.join(lines)


def rank_audit():
    records = []
    for class_id, definition in CLASSES.items():
        for skill_id in (*definition.active_skills, *definition.passives):
            ranks = [asdict(SKILLS[skill_id].at_rank(rank)) for rank in range(1, 6)]
            steps = []
            for index in range(1, 5):
                steps.append(dict(rank=index + 1, changed_fields=[
                    field for field in ranks[index] if ranks[index][field] != ranks[index-1][field]]))
            records.append(dict(class_id=class_id, skill_id=skill_id,
                category=str(SKILLS[skill_id].category), ranks=ranks, progression=steps))
    return records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--campaigns', action='store_true')
    parser.add_argument('--campaign-input', type=Path, default=Path('docs/v020-phase4-campaigns.json'),
        help='Previously measured campaign JSON to consolidate when not rerunning campaigns')
    args = parser.parse_args()
    started = time.perf_counter()
    results, performance = [], []
    baseline = json.loads(Path('docs/v020-phase4-build-measurements.json').read_text())
    for name in BUILDS:
        start = time.perf_counter()
        samples = dict(resource_min=float('inf'), resource_max=0, empty_resource_ticks=0,
            peak_retained_events=0, emitted_events=0, peak_enemy_statuses=0, peak_traps=0)
        first_event_id = None
        def observe(game, tick):
            nonlocal first_event_id
            resource = game.player.stats.resource
            samples['resource_capacity'] = game.player.stats.derived.max_resource
            samples['continuous_regeneration_per_second'] = game.player.stats.derived.resource_regeneration
            assert 0 <= resource <= game.player.stats.derived.max_resource + 1e-9
            samples['resource_min'] = min(samples['resource_min'], resource)
            samples['resource_max'] = max(samples['resource_max'], resource)
            samples['empty_resource_ticks'] += int(resource <= 1e-9)
            events = game.events.views()
            samples['peak_retained_events'] = max(samples['peak_retained_events'], len(events))
            if events:
                if first_event_id is None:
                    first_event_id = events[-1].id
                samples['emitted_events'] = events[-1].id - first_event_id
            samples['peak_enemy_statuses'] = max(samples['peak_enemy_statuses'],
                sum(len(enemy.effects) for enemy in game.enemies))
            samples['peak_traps'] = max(samples['peak_traps'], len(game.skills.mechanics.traps))
        result = measure(name, observe)
        assert result == measure(name), name
        assert json.loads(json.dumps(result)) == next(r for r in baseline if r['build'] == name), name
        results.append(result)
        performance.append(dict(build=name, two_runs_wall_seconds=time.perf_counter()-start, **samples))
        print(name, 'exact replay and Phase 4 equality', flush=True)
    measurement_seconds = time.perf_counter()-started
    campaign_source = str(args.campaign_input)
    if args.campaigns:
        selected = ('warrior_burst','ranger_mobility','mage_lightning','rogue_trap','martial_spirit')
        tasks = [(name,'normal fixture') for name in BUILDS]
        tasks += [(name,'fresh three-run') for name in CLASSES]
        tasks += [(name,'Trial 1') for name in selected]
        campaigns = []
        for task in tasks:
            result = campaign(task)
            campaigns.append(result)
            print(task, result['completed'], result['ticks'], flush=True)
        campaign_source = 'docs/v020-phase5-campaigns.json'
        Path(campaign_source).write_text(json.dumps(campaigns, indent=2)+'\n')
        assert all(r['completed'] and not r['script_error'] for r in campaigns)
    else:
        campaigns = json.loads(Path(campaign_source).read_text())
    rows = consolidate(results, campaigns)
    Path('docs/v020-phase5-balance.json').write_text(json.dumps(dict(
        campaign_source=campaign_source, phase4_training_equal=True, human_testers=0,
        measurements=rows, performance=performance), indent=2)+'\n')
    Path('docs/v020-phase5-ranks.json').write_text(json.dumps(rank_audit(), indent=2)+'\n')
    Path('V020_BALANCE_REPORT.md').write_text(render(rows, True, campaign_source, measurement_seconds, performance))


if __name__ == '__main__':
    main()
