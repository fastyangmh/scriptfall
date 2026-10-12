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


def test_worker_selects_exact_unicode_cases_from_file(tmp_path):
    import json
    import subprocess
    import xml.etree.ElementTree as ET
    from tools.run_tests import worker_command
    source = tmp_path / 'test_selection.py'
    source.write_text("import pytest\n@pytest.mark.parametrize('x',[1,2,3],ids=['space id','中文','unused'])\ndef test_value(x): assert x > 0\n", encoding='utf-8')
    shard = tmp_path / 'cases.json'
    shard.write_text(json.dumps([str(source) + '::test_value[space id]',
                                str(source) + '::test_value[中文]']), encoding='utf-8')
    report = tmp_path / 'report.xml'
    command = worker_command(shard, ['-q', '-o', 'disable_test_id_escaping_and_forfeit_all_rights_to_community_support=True', '--junitxml=' + str(report)])
    assert all('::test_value' not in argument for argument in command)
    result = subprocess.run(command, text=True, capture_output=True)
    assert result.returncode == 0, result.stdout + result.stderr
    assert {case.attrib['name'] for case in ET.parse(report).getroot().iter('testcase')} == {
        'test_value[space id]', 'test_value[中文]'}


@pytest.mark.parametrize('mutation', ('unchanged', 'edit', 'add', 'remove'))
def test_receipt_only_accepts_source_unchanged_through_test_execution(tmp_path, monkeypatch, mutation):
    import json
    from time import perf_counter
    from types import SimpleNamespace
    from tools import run_tests
    from tools.source_identity import source_identity

    source = tmp_path / 'src' / 'example.py'
    source.parent.mkdir()
    source.write_text('value = 1\n')
    tests = tmp_path / 'tests'
    tests.mkdir()
    action = {
        'unchanged': 'assert source.read_text() == "value = 1\\n"',
        'edit': 'source.write_text("value = 2\\n")',
        'add': 'source.with_name("added.py").write_text("new = True\\n")',
        'remove': 'source.unlink()',
    }[mutation]
    (tests / 'test_source.py').write_text(
        'from pathlib import Path\n'
        'def test_source():\n'
        '    source = Path(__file__).parents[1] / "src" / "example.py"\n'
        f'    {action}\n')
    output = tmp_path / 'build' / 'validation'
    output.mkdir(parents=True)
    report = {'status': 'running', 'source_identity': source_identity(tmp_path)}
    monkeypatch.setattr(run_tests, 'ROOT', tmp_path)
    status = run_tests.execute(SimpleNamespace(timings=None, workers=1), output, report, perf_counter())
    receipt = json.loads((output / 'summary.json').read_text())
    assert receipt['tests'] == 1 and receipt['failures'] == receipt['errors'] == 0
    assert receipt['every_collected_case_executed_once']
    assert receipt['final_source_identity'] == source_identity(tmp_path)
    assert receipt['source_unchanged_since_start'] == (mutation == 'unchanged')
    assert status == (0 if mutation == 'unchanged' else 1)
    assert receipt['status'] == ('passed' if mutation == 'unchanged' else 'failed')
    expected = [] if mutation == 'unchanged' else ['src/added.py' if mutation == 'add' else 'src/example.py']
    assert receipt['changed_source_files'] == expected
    if mutation != 'unchanged':
        assert receipt['source_identity'] != receipt['final_source_identity']
        assert 'source changed' in receipt['error'].lower()
