"""Full-suite sharding must preserve every case and expose missing results."""
import pytest
from tools.run_tests import partition, verify_cases


def test_partition_balances_expensive_cases_without_losing_cases():
    cases = ['a', 'b', 'c', 'd']
    shards = partition(cases, 2, {'a': 10, 'b': 9, 'c': 2, 'd': 1})
    verify_cases(cases, [case for shard in shards for case in shard])
    assert sorted(sum({'a': 10, 'b': 9, 'c': 2, 'd': 1}[c] for c in s) for s in shards) == [11, 11]


@pytest.mark.parametrize('reported', [['a'], ['a', 'a', 'b'], ['a', 'b', 'c']])
def test_worker_results_reject_missing_duplicate_and_extra_cases(reported):
    with pytest.raises(ValueError, match='missing, extra, or duplicate'):
        verify_cases(['a', 'b'], reported)


def test_partition_rejects_invalid_workers_and_duplicate_collection():
    with pytest.raises(ValueError):
        partition(['a'], 0)
    with pytest.raises(ValueError):
        partition(['a', 'a'], 2)


def test_partition_keeps_cached_campaign_and_independent_replay_together():
    cases = ['campaign', 'replay', 'other']
    shards = partition(cases, 2, {'campaign': 7, 'replay': 1, 'other': 8},
                       [('campaign', 'replay', 'removed_case')])
    assert ['campaign', 'replay'] in shards
    verify_cases(cases, [case for shard in shards for case in shard])
