"""Acceptance receipts must retain failed runs and reject changing inputs."""
import json

import pytest

from tools.local_acceptance import Check, execute_checks


def test_failed_process_stops_later_checks_and_preserves_original_receipt(tmp_path):
    output = tmp_path / 'receipt'
    checks = (
        Check('first', ('-c', 'print("initial evidence")')),
        Check('failure', ('-c', 'print("failure detail"); raise SystemExit(7)')),
        Check('later', ('-c', 'raise AssertionError("must not run")')),
    )
    report = execute_checks(checks, output, root=tmp_path)
    assert report['status'] == 'failed'
    assert [c['status'] for c in report['checks']] == ['passed', 'failed', 'not-run']
    assert report['checks'][1]['exit_code'] == 7
    assert (output / 'failure.log').read_text() == 'failure detail\n'
    assert not (output / 'later.log').exists()
    original = (output / 'summary.json').read_bytes()
    with pytest.raises(FileExistsError):
        execute_checks(checks[:1], output, root=tmp_path)
    assert (output / 'summary.json').read_bytes() == original


def test_successful_commands_cannot_certify_source_modified_during_run(tmp_path):
    (tmp_path / 'src').mkdir()
    source = tmp_path / 'src/game.py'
    source.write_text('VALUE = 1\n')
    report = execute_checks((Check('edit', ('-c',
        'from pathlib import Path; Path("src/game.py").write_text("VALUE = 2\\n")')),),
        tmp_path / 'receipt', root=tmp_path)
    assert report['checks'][0]['status'] == 'passed'
    assert report['status'] == 'failed'
    assert report['changed_source_files'] == ['src/game.py']
    assert report['source_unchanged_since_start'] is False
    assert report['source_identity'] != report['final_source_identity']


def test_source_success_leaves_native_and_human_acceptance_pending(tmp_path):
    report = execute_checks((Check('probe', ('-c',
        'import os; assert os.environ["SDL_VIDEODRIVER"] == "dummy"; '
        'assert os.environ["SDL_AUDIODRIVER"] == "dummy"')),),
        tmp_path / 'receipt', root=tmp_path)
    assert report['status'] == 'passed'
    assert report['scope'] == 'local-source-and-packaging-inputs'
    assert report['pending_acceptance'] == ['native-macos-candidate', 'native-dependency-reconstruction',
        'physical-input-audio-display', 'human-first-hour-play']
    assert report['source_unchanged_since_start'] is True
    assert json.loads((tmp_path / 'receipt/summary.json').read_text()) == json.loads(json.dumps(report))


def test_child_imports_current_source_instead_of_inherited_checkout(tmp_path, monkeypatch):
    current = tmp_path / 'src'
    current.mkdir()
    (current / 'acceptance_source_probe.py').write_text('VALUE = "current checkout"\n')
    stale = tmp_path / 'stale'
    stale.mkdir()
    (stale / 'acceptance_source_probe.py').write_text('raise AssertionError("stale checkout imported")\n')
    monkeypatch.setenv('PYTHONPATH', str(stale))
    report = execute_checks((Check('import', ('-c',
        'import acceptance_source_probe; assert acceptance_source_probe.VALUE == "current checkout"')),),
        tmp_path / 'receipt', root=tmp_path)
    assert report['status'] == 'passed'
    assert str(stale) not in report['execution_environment']['PYTHONPATH']
