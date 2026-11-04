"""Matched-work costs require complete, comparable and internally consistent receipts."""
from copy import deepcopy

import pytest

from tools.compare_runtime_work import ABBA, METRICS, PHASES, compare, sample
from tools.density_scenarios import THEMES


@pytest.fixture
def receipts():
    runs = []
    for side in ABBA:
        source = ('a' if side == 'baseline' else 'b') * 64
        rows = []
        for theme in THEMES:
            raw = {p: [.001] * (100 if p.startswith('callback') else 600) for p in PHASES}
            rows.append(dict(theme=theme, states=['c' * 64], raw_seconds=raw,
                summaries={p: dict(samples=len(values), max_ms=1.0, **{m: 1.0 for m in METRICS})
                           for p, values in raw.items()}))
        runs.append(dict(receipt_version=1, side=side, source_sha256=source,
            source_sha256_before=source, tool_sha256='d' * 64, ticks=600,
            python='same-python', platform='same-platform', cpu_clock='thread_time', results=rows))
    return runs


@pytest.mark.parametrize('change,passed', [('none', True), ('cost', False), ('state', False)])
def test_matched_work_gate_requires_both_cost_and_state_agreement(receipts, change, passed):
    for run in receipts:
        if run['side'] != 'candidate':
            continue
        row = run['results'][0]
        if change == 'cost':
            row['raw_seconds']['callback_cpu'] = [.0012] * 100
            row['summaries']['callback_cpu'] = dict(samples=100, max_ms=1.2, **{m: 1.2 for m in METRICS})
        if change == 'state':
            row['states'] = ['e' * 64]
    result = compare(receipts, 10)
    assert (result['status'] == 'passed') is passed


def test_multiple_complete_abba_cycles_and_distinct_revision_sides(receipts):
    assert compare(receipts + deepcopy(receipts), 10)['status'] == 'passed'


@pytest.mark.parametrize('field,value', [
    ('receipt_version', None), ('ticks', 1200), ('ticks', True),
    ('source_sha256_before', 'e' * 64), ('source_sha256', 'invalid'),
    ('tool_sha256', 'e' * 64), ('python', 'other-python'), ('platform', 'other-host'),
    ('cpu_clock', 'process_time'), ('results', []), ('side', 'baseline'),
])
def test_incomparable_metadata_is_rejected(receipts, field, value):
    receipts[1][field] = value
    with pytest.raises(ValueError, match='Invalid runtime-work receipt'):
        compare(receipts, 10)


def test_changing_source_within_one_side_is_rejected(receipts):
    receipts[3]['source_sha256'] = receipts[3]['source_sha256_before'] = 'f' * 64
    with pytest.raises(ValueError, match='source changed within baseline'):
        compare(receipts, 10)


@pytest.mark.parametrize('case', ['empty_states', 'bad_state', 'theme', 'missing_raw', 'missing_summary',
                                 'sample_count', 'short_samples', 'extra_scenario', 'summary_mismatch'])
def test_incomplete_or_inconsistent_work_is_rejected(receipts, case):
    for run in receipts:
        row = run['results'][0]
        if case == 'empty_states':
            row['states'] = []
        elif case == 'bad_state':
            row['states'] = ['not-a-hash']
        elif case == 'theme':
            row['theme'] = 'other-scenario'
        elif case == 'missing_raw':
            row['raw_seconds'] = {}
        elif case == 'missing_summary':
            row['summaries'] = {}
        elif case == 'sample_count':
            row['summaries']['simulation_cpu']['samples'] = 599
        elif case == 'short_samples':
            row['raw_seconds']['simulation_cpu'].pop()
        elif case == 'extra_scenario':
            run['results'].append(deepcopy(row))
        elif case == 'summary_mismatch':
            row['summaries']['simulation_cpu']['p99_ms'] = 1.01
    with pytest.raises(ValueError, match='Invalid runtime-work receipt'):
        compare(receipts, 10)


@pytest.mark.parametrize('value', [float('nan'), float('inf'), -1.0, True, '1'])
@pytest.mark.parametrize('location', ['raw', 'later_metric', 'threshold'])
def test_invalid_numbers_cannot_pass_the_gate(receipts, location, value):
    threshold = 10
    if location == 'threshold':
        threshold = value
    else:
        for run in receipts:
            if run['side'] == 'candidate':
                row = run['results'][-1]
                if location == 'raw':
                    row['raw_seconds']['simulation_cpu'][-1] = value
                else:
                    row['summaries']['simulation_cpu']['p99_ms'] = value
    with pytest.raises(ValueError, match='Invalid runtime-work receipt'):
        compare(receipts, threshold)


@pytest.mark.parametrize('count', [0, 1, 3, 5])
def test_incomplete_abba_cycles_are_rejected(receipts, count):
    with pytest.raises(ValueError, match='complete ABBA'):
        compare((receipts * 2)[:count], 10)


def test_source_change_during_sampling_leaves_no_receipt(tmp_path, monkeypatch):
    from tools import source_identity
    identities = iter(['a' * 64, 'b' * 64])
    monkeypatch.setattr(source_identity, 'source_identity', lambda _: {'sha256': next(identities)})
    output = tmp_path/'receipt.json'
    with pytest.raises(ValueError, match='changed while sampling'):
        sample(output, 600)
    assert not output.exists()
