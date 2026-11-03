"""The comparison must reject cost regressions and mismatched game outcomes."""
from copy import deepcopy
import pytest
from tools.compare_runtime_work import compare, METRICS


@pytest.mark.parametrize('change,passed', [('none', True), ('cost', False), ('state', False)])
def test_matched_work_gate_requires_both_cost_and_state_agreement(change, passed):
    baseline = dict(side='baseline', results=[dict(theme='fixture', states=['same'],
        summaries={phase: {metric: 1.0 for metric in METRICS}
                   for phase in ('callback_cpu', 'simulation_cpu')})])
    candidate = deepcopy(baseline)
    candidate['side'] = 'candidate'
    if change == 'cost':
        candidate['results'][0]['summaries']['callback_cpu']['p99_ms'] = 1.2
    if change == 'state':
        candidate['results'][0]['states'] = ['different']
    result = compare([baseline, candidate, candidate, baseline], 10)
    assert (result['status'] == 'passed') is passed
