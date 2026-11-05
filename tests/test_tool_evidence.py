"""Tiny tool fixtures test receipt integrity without claiming native acceptance."""
import hashlib
import json
from pathlib import Path
import subprocess

import pytest

from tools.source_identity import source_identity, candidate_identity, validate_candidate


def test_source_identity_counts_dirty_new_and_deleted_inputs_but_not_local_evidence(tmp_path):
    source = tmp_path / 'src/game.py'
    source.parent.mkdir()
    source.write_text('first')
    first = source_identity(tmp_path)
    assert source_identity(tmp_path) == first
    source.write_text('dirty')
    second = source_identity(tmp_path)
    assert second != first
    added = source.with_name('new.py')
    added.write_text('untracked')
    third = source_identity(tmp_path)
    assert third != second
    for name in ('Scriptfall_Goal_Astra_Ultra_Repair_Plan.md', '.env', 'build/receipt.json',
                 'src/__pycache__/secret.py', 'src/credentials.json'):
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('not a release input')
    assert source_identity(tmp_path) == third
    added.unlink()
    assert source_identity(tmp_path) == second


def test_source_identity_rejects_external_symlink(tmp_path):
    root = tmp_path / 'checkout'
    (root / 'src').mkdir(parents=True)
    external = tmp_path / 'secret.py'
    external.write_text('private')
    (root / 'src/game.py').symlink_to(external)
    with pytest.raises(ValueError, match='External source'):
        source_identity(root)


def test_candidate_gate_binds_dirty_source_actual_bundle_and_acceptance(tmp_path):
    root = tmp_path / 'checkout'
    root.mkdir()
    (root / 'README.md').write_text('current')
    bundle = tmp_path / 'candidate/Scriptfall.app'
    bundle.mkdir(parents=True)
    executable = bundle / 'Contents/MacOS/Scriptfall'
    executable.parent.mkdir(parents=True)
    executable.write_bytes(b'candidate')
    executable.chmod(0o755)
    metadata = dict(source_identity=source_identity(root), candidate_identity=candidate_identity(bundle))
    (bundle.parent / 'build-metadata.json').write_text(json.dumps(metadata))
    receipt = dict(metadata, status='passed')
    assert validate_candidate(bundle, root=root, receipt=receipt) == metadata
    with pytest.raises(ValueError, match='receipt'):
        validate_candidate(bundle, receipt=dict(receipt, candidate_identity={'sha256': 'old'}))
    (root / 'README.md').write_text('new source')
    with pytest.raises(ValueError, match='source differs'):
        validate_candidate(bundle, root=root)
    executable.write_bytes(b'changed candidate')
    with pytest.raises(ValueError, match='Candidate bytes'):
        validate_candidate(bundle)


def test_candidate_gate_rejects_lost_execution_permission_with_unchanged_content(tmp_path):
    bundle = tmp_path / 'candidate/Scriptfall.app'
    executable = bundle / 'Contents/MacOS/Scriptfall'
    executable.parent.mkdir(parents=True)
    executable.write_text('#!/bin/sh\nexit 0\n')
    executable.chmod(0o755)
    metadata = dict(source_identity=source_identity(tmp_path), candidate_identity=candidate_identity(bundle))
    (bundle.parent / 'build-metadata.json').write_text(json.dumps(metadata))
    receipt = dict(metadata, status='passed', fixture_only=True)
    assert subprocess.run([str(executable)], check=True).returncode == 0
    assert validate_candidate(bundle, receipt=receipt) == metadata
    executable.chmod(0o644)
    assert candidate_identity(bundle) == metadata['candidate_identity']
    with pytest.raises(ValueError, match='entry executable is not executable'):
        validate_candidate(bundle, receipt=receipt)
    with pytest.raises(PermissionError):
        subprocess.run([str(executable)], check=True)
    assert executable.stat().st_mode & 0o777 == 0o644


@pytest.mark.parametrize('invalid', ['missing', 'directory', 'external', 'broken_link'])
def test_candidate_gate_rejects_unusable_entry(tmp_path, invalid):
    bundle = tmp_path / 'candidate/Scriptfall.app'
    executable = bundle / 'Contents/MacOS/Scriptfall'
    executable.parent.mkdir(parents=True)
    if invalid == 'directory':
        executable.mkdir()
    elif invalid == 'external':
        target = tmp_path / 'external'
        target.write_text('#!/bin/sh\nexit 0\n')
        target.chmod(0o755)
        executable.symlink_to(target)
    elif invalid == 'broken_link':
        executable.symlink_to('missing')
    with pytest.raises(ValueError, match='candidate entry executable'):
        validate_candidate(bundle)


def test_candidate_gate_retains_internal_symlink_content_binding(tmp_path):
    bundle = tmp_path / 'candidate/Scriptfall.app'
    entry = bundle / 'Contents/MacOS/Scriptfall'
    entry.parent.mkdir(parents=True)
    first = entry.with_name('first')
    first.write_text('#!/bin/sh\nexit 0\n')
    first.chmod(0o755)
    second = entry.with_name('second')
    second.write_bytes(first.read_bytes())
    second.chmod(0o755)
    entry.symlink_to(first.name)
    metadata = dict(source_identity=source_identity(tmp_path), candidate_identity=candidate_identity(bundle))
    (bundle.parent / 'build-metadata.json').write_text(json.dumps(metadata))
    receipt = dict(metadata, status='passed', fixture_only=True)
    assert validate_candidate(bundle, receipt=receipt) == metadata
    entry.unlink()
    entry.symlink_to(second.name)
    with pytest.raises(ValueError, match='Candidate bytes'):
        validate_candidate(bundle, receipt=receipt)


def test_source_identity_uses_same_maintained_policy_with_git_and_editable_metadata(tmp_path):
    names = ['README.md', 'src/game.py', 'src/new.py', 'tools/helper.py',
             'docs/current.md', 'src/assets/original.png', 'src/assets/lib/palette.json']
    for name in names:
        path = tmp_path/name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('maintained bytes')
    # Ignore rules are intentionally broader than the delivery policy. An
    # ignored maintained file must still change identity, with or without Git.
    (tmp_path/'.gitignore').write_text('*.egg-info/\nsrc/new.py\n')
    original = source_identity(tmp_path)
    assert {row['path'] for row in original['files']} == set(names) | {'.gitignore'}
    generated = ['src/scriptfall.egg-info/PKG-INFO.txt', 'src/scriptfall.egg-info/SOURCES.txt',
        'src/nested/other.egg-info/top_level.txt', 'src/pkg.dist-info/metadata.json',
        'src/.eggs/dependency/README.md', 'docs/_build/current.md',
        'tools/.cache/state.json', 'src/__pycache__/hidden.py', 'src/credentials.json',
        'src/.env.local', 'tools/pip-log.txt', 'build/receipt.json']
    for name in generated:
        path = tmp_path/name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('regenerable or local bytes')
    assert source_identity(tmp_path) == original
    # This is an isolated empty Git fixture, never release provenance.
    subprocess.run(['git', 'init', '-q', str(tmp_path)], check=True)
    subprocess.run(['git', 'add', 'src/game.py'], cwd=tmp_path, check=True)
    assert source_identity(tmp_path) == original
    (tmp_path/'src/game.py').write_text('dirty tracked bytes')
    dirty = source_identity(tmp_path)
    assert dirty != original
    (tmp_path/'src/new.py').write_text('new ignored maintained bytes')
    assert source_identity(tmp_path) != dirty
    added = tmp_path/'src/addition.py'
    added.write_text('untracked source')
    with_new = source_identity(tmp_path)
    added.unlink()
    assert source_identity(tmp_path) != with_new
    before_export = source_identity(tmp_path)
    import shutil
    shutil.rmtree(tmp_path/'.git')
    assert source_identity(tmp_path) == before_export


def test_documentation_inventory_covers_tools_with_and_without_git(tmp_path, monkeypatch):
    from tools import check_docs
    names = ['README.md', 'tools/README.md', 'docs/current.md', 'src/resources/README.md', 'scripts/examples/README.md']
    for name in names + ['build/receipt.md', 'Scriptfall_Goal_Astra_Ultra_Repair_Plan.md']:
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('# Current\n')
    monkeypatch.setattr(check_docs, 'ROOT', tmp_path)
    plain = check_docs.documentation_files()
    subprocess.run(['git', 'init', '-q', str(tmp_path)], check=True)
    assert check_docs.documentation_files() == plain == sorted(tmp_path / name for name in names)


def runner_fixture(tmp_path, monkeypatch, source='def test_ok(): assert True\n'):
    from tools import run_tests
    tests = tmp_path / 'tests'
    tests.mkdir()
    (tests / 'test_tiny.py').write_text(source)
    monkeypatch.setattr(run_tests, 'ROOT', tmp_path)
    monkeypatch.setattr('sys.argv', ['run_tests'])
    return run_tests


@pytest.mark.parametrize('settings', ['environment', 'configuration'])
def test_full_suite_cannot_hide_a_failure_with_pytest_addopts(tmp_path, monkeypatch, settings):
    runner = runner_fixture(tmp_path, monkeypatch,
        'def test_visible(): pass\ndef test_hidden_failure(): assert False\n')
    if settings == 'environment':
        monkeypatch.setenv('PYTEST_ADDOPTS', '-k visible')
    else:
        (tmp_path / 'pytest.ini').write_text('[pytest]\naddopts = -k visible\n')
    assert runner.main() == 1
    output, = (tmp_path / 'build/validation').iterdir()
    receipt = json.loads((output / 'summary.json').read_text())
    assert (receipt['status'], receipt['tests'], receipt['failures']) == ('failed', 2, 1)
    assert receipt['every_collected_case_executed_once']


def test_full_suite_recognizes_class_case_and_parametrized_node_id(tmp_path, monkeypatch):
    runner = runner_fixture(tmp_path, monkeypatch,
        'import pytest\nclass TestGroup:\n'
        '    @pytest.mark.parametrize("n", [7], ids=["one::two"])\n'
        '    def test_class_case(self, n): assert n == 7\n')
    assert runner.main() == 0
    output, = (tmp_path / 'build/validation').iterdir()
    receipt = json.loads((output / 'summary.json').read_text())
    assert receipt['tests'] == 1 and receipt['every_collected_case_executed_once']


def test_default_runner_preserves_two_runs_and_source_environment(tmp_path, monkeypatch):
    runner = runner_fixture(tmp_path, monkeypatch)
    assert runner.main() == 0
    first_dir, = (tmp_path / 'build/validation').iterdir()
    first = (first_dir / 'summary.json').read_bytes()
    assert runner.main() == 0
    runs = list((tmp_path / 'build/validation').iterdir())
    assert len(runs) == 2 and (first_dir / 'summary.json').read_bytes() == first
    for run in runs:
        summary = json.loads((run / 'summary.json').read_text())
        assert summary['tests'] == 1 and summary['every_collected_case_executed_once']
        assert summary['source_identity']['sha256'] and summary['environment']['python']
    monkeypatch.setattr('sys.argv', ['run_tests', '--output', str(first_dir)])
    with pytest.raises(FileExistsError):
        runner.main()
    assert (first_dir / 'summary.json').read_bytes() == first


@pytest.mark.parametrize('source', ['def test_fail(): assert False\n', 'syntax error!\n'])
def test_runner_retains_worker_and_collection_failures(tmp_path, monkeypatch, source):
    runner = runner_fixture(tmp_path, monkeypatch, source)
    if source.startswith('syntax'):
        with pytest.raises(subprocess.CalledProcessError):
            runner.main()
    else:
        assert runner.main() == 1
    run, = (tmp_path / 'build/validation').iterdir()
    assert json.loads((run / 'summary.json').read_text())['status'] == 'failed'
    assert (run / 'collection.txt').read_text()


def test_runner_retains_invocation_on_interruption(tmp_path, monkeypatch):
    runner = runner_fixture(tmp_path, monkeypatch)
    def interrupt(*args):
        raise KeyboardInterrupt
    monkeypatch.setattr(runner, 'execute', interrupt)
    with pytest.raises(KeyboardInterrupt):
        runner.main()
    run, = (tmp_path / 'build/validation').iterdir()
    assert (run / 'invocation.json').is_file()
    assert json.loads((run / 'summary.json').read_text())['status'] == 'interrupted'


@pytest.mark.parametrize('journey,completed,journey_roundtrip', [
    (False, False, True), (True, False, True), (True, True, False), (True, True, True)])
@pytest.mark.parametrize('require_endgame', [False, True])
@pytest.mark.parametrize('error,roundtrip,level,stop,failed', [
    ('synthetic script failure', True, 40, None, True),
    (None, False, 40, None, True), (None, True, 1, 'tick budget exhausted', False),
    (None, True, 40, None, False)])
def test_progression_exit_contract_keeps_receipts_and_ledger(tmp_path, monkeypatch,
        require_endgame, error, roundtrip, level, stop, failed, journey, completed, journey_roundtrip):
    from tools import natural_progression as tool
    from scriptfall.game.talents import GRANT_LEVELS
    state = dict(level=level, journey_complete=completed, gold=0, metrics={}, materials=dict(scrap=0, arcane_dust=0,
        legendary_essence=0), skill_points=dict(earned=2*level, spent=0, unspent=2*level),
        attributes=[], attribute_unspent=level-1, talents=[],
        talent_unspent=sum(level >= n for n in GRANT_LEVELS))
    result = dict(class_id='warrior', policy='general', final=state, checkpoints=[],
        town_checkpoints=[], visits={}, runs=[], error=error, roundtrip=roundtrip,
        stop_reason=stop, wall_seconds=0, journey_roundtrip=journey_roundtrip)
    class Pool:
        def __init__(self, **kwargs): pass
        def __enter__(self): return self
        def __exit__(self, *args): pass
        def map(self, function, values): return [result]
    monkeypatch.setattr(tool, 'ProcessPoolExecutor', Pool)
    args = ['natural_progression', '--output', str(tmp_path/'receipt'), '--classes', 'warrior', '--arms', 'general']
    monkeypatch.setattr('sys.argv', args + (['--require-endgame'] if require_endgame else []) + (['--journey'] if journey else []))
    if failed or (require_endgame and stop) or (journey and (not completed or not journey_roundtrip or stop)):
        with pytest.raises(SystemExit, match='retained'):
            tool.main()
    else:
        tool.main()
    assert json.loads((tmp_path/'receipt/warrior-general.json').read_text()) == result
    assert (tmp_path/'receipt/summary.json').is_file()


@pytest.mark.parametrize('field,value', [('nonce', 'stale'), ('completed', False),
    ('candidate_identity', {}), ('version', 'wrong'), ('sha256', 'wrong'),
    ('decoded_pcm', []), ('frozen', False), ('driver', 'dummy'), ('library', '/other')])
def test_lgpl_probe_host_rejects_incomplete_or_mismatched_receipt(tmp_path, field, value):
    from tools.lgpl_rebuild_smoke import validate_probe, MARKER
    library = tmp_path / 'library'
    library.write_bytes(b'isolated library fixture')
    candidate = {'sha256': 'candidate fixture'}
    valid = dict(nonce='this-run', completed=True, candidate_identity=candidate,
        version=MARKER, library=str(library), sha256=hashlib.sha256(library.read_bytes()).hexdigest(),
        decoded_pcm=[0, 1000, -1000, 0], frozen=True, driver='cocoa')
    assert validate_probe(valid, nonce='this-run', candidate=candidate, library=library) == valid
    with pytest.raises(ValueError, match=field):
        validate_probe(dict(valid, **{field: value}), nonce='this-run', candidate=candidate, library=library)


def test_lgpl_zero_exit_without_this_run_probe_rejects_stale_receipt(tmp_path, monkeypatch):
    from tools import lgpl_rebuild_smoke as tool
    bundle = tmp_path / 'candidate.app'
    executable = bundle / 'Contents/MacOS/Scriptfall'
    executable.parent.mkdir(parents=True)
    executable.write_text('#!/bin/sh\nexit 0\n')
    executable.chmod(0o755)
    library = bundle / 'Contents/Frameworks/pygame/__dot__dylibs' / tool.LIBRARY
    library.parent.mkdir(parents=True)
    library.write_bytes(b'fixture')
    stale = tmp_path / 'build/lgpl-smoke/probe.json'
    stale.parent.mkdir(parents=True)
    stale.write_text('{"stale_sentinel": true, "frozen": true, "driver": "cocoa"}')
    before = stale.read_bytes()
    monkeypatch.setattr(tool, 'ROOT', tmp_path)
    run = tmp_path / 'receipt'
    monkeypatch.setattr('sys.argv', ['lgpl_rebuild_smoke', '--probe-only', '--library', str(library),
        '--executable', str(executable), '--output-dir', str(run)])
    with pytest.raises(FileNotFoundError):
        tool.main()
    evidence = json.loads((run/'summary.json').read_text())
    assert evidence['status'] == 'failed'
    assert not evidence['environment_restored'] and not evidence['rebuilt_with_existing_release_command']
    assert stale.read_bytes() == before


def test_lgpl_probe_only_accepts_current_control_completion_without_rebuild_claim(tmp_path, monkeypatch):
    import ast
    from tools import lgpl_rebuild_smoke as tool
    bundle = tmp_path / 'candidate.app'
    executable = bundle / 'Contents/MacOS/Scriptfall'
    executable.parent.mkdir(parents=True)
    executable.write_bytes(b'fixture executable; not a native app')
    library = bundle / 'Contents/Frameworks/pygame/__dot__dylibs' / tool.LIBRARY
    library.parent.mkdir(parents=True)
    library.write_bytes(b'fixture library; not a native library')
    def controlled_child(command, **kwargs):
        controller = Path(command[command.index('--script') + 1])
        tree = ast.parse(controller.read_text())  # Also verifies the actual payload compiles.
        constants = {node.targets[0].id: ast.literal_eval(node.value) for node in tree.body[:2]}
        evidence = dict(nonce=constants['NONCE'], candidate_identity=constants['CANDIDATE_IDENTITY'],
            completed=True, version=tool.MARKER, library=str(library),
            sha256=hashlib.sha256(library.read_bytes()).hexdigest(), decoded_pcm=[0, 1000, -1000, 0],
            frozen=True, driver='cocoa')
        controller.with_suffix('.json').write_text(json.dumps(evidence))
        return subprocess.CompletedProcess(command, 0, stdout='fixture child', stderr='')
    monkeypatch.setattr(tool.subprocess, 'run', controlled_child)
    run = tmp_path / 'receipt'
    monkeypatch.setattr('sys.argv', ['lgpl_rebuild_smoke', '--probe-only', '--library', str(library),
        '--executable', str(executable), '--output-dir', str(run)])
    tool.main()
    evidence = json.loads((run/'summary.json').read_text())
    assert evidence['status'] == 'passed' and evidence['completed']
    assert not evidence['environment_restored'] and not evidence['rebuilt_with_existing_release_command']


@pytest.mark.parametrize('version,machine,implementation', [('9.9.9', 'arm64', 'CPython'),
    ('3.13.2', 'x86_64', 'CPython'), ('3.13.2', 'arm64', 'PyPy')])
def test_build_rejects_runtime_mismatch_before_copying_notices(monkeypatch, version, machine, implementation):
    from tools import build_release as tool
    monkeypatch.setattr(tool.platform, 'system', lambda: 'Darwin')
    monkeypatch.setattr(tool.platform, 'python_version', lambda: version)
    monkeypatch.setattr(tool.platform, 'machine', lambda: machine)
    monkeypatch.setattr(tool.platform, 'python_implementation', lambda: implementation)
    with pytest.raises(ValueError, match='Bundled notices require'):
        tool.validate_runtime('macos')
    copied = []
    monkeypatch.setattr(tool, 'collect_notices', lambda: copied.append(True))
    monkeypatch.setattr('sys.argv', ['build_release', '--platform', 'macos'])
    with pytest.raises(ValueError, match='Bundled notices require'):
        tool.main()
    assert copied == []


def test_build_runtime_requirement_follows_maintained_inventory(monkeypatch):
    from tools import build_release as tool
    monkeypatch.setattr(tool.platform, 'system', lambda: 'Darwin')
    monkeypatch.setattr(tool.platform, 'python_version', lambda: '3.13.2')
    monkeypatch.setattr(tool.platform, 'machine', lambda: 'arm64')
    monkeypatch.setattr(tool.platform, 'python_implementation', lambda: 'CPython')
    assert tool.validate_runtime('macos')['architecture'] == 'arm64'


@pytest.mark.parametrize('name,action,event', [('14_salvage.py', 'deposit', 'item_salvaged'),
    ('15_reroll.py', 'deposit', 'affix_rerolled'), ('19_stash.py', 'deposit', 'item_deposited'),
    ('19_stash.py', 'withdraw', 'item_withdrawn')])
def test_economy_tutorial_executes_real_goal_and_preserves_source(tmp_path, name, action, event):
    from tools.validate_examples import economy_example
    source = Path('scripts/examples') / name
    before = source.read_bytes()
    evidence = economy_example(source, tmp_path, action=action)
    assert evidence['action'] == event and evidence['callbacks'] == 100
    assert evidence['rejection_count'] == 0 and source.read_bytes() == before


def test_economy_tutorial_noop_cannot_pass(tmp_path):
    from tools.validate_examples import economy_example
    source = tmp_path / '14_salvage.py'
    source.write_text('def update(): pass\n')
    with pytest.raises(AssertionError, match='item_salvaged'):
        economy_example(source, tmp_path)


def test_example_validator_preserves_failed_attempt_and_refuses_overwrite(tmp_path, monkeypatch):
    from types import SimpleNamespace
    from tools import validate_examples as tool
    monkeypatch.setattr('tools.sync_examples.sync', lambda **kwargs: None)
    monkeypatch.setattr('scriptfall.scripting.examples.ExampleCatalog', lambda path:
        SimpleNamespace(entries=[SimpleNamespace(resource='14_salvage.py')]))
    def rejected(*args, **kwargs):
        raise AssertionError('synthetic rejected operation')
    monkeypatch.setattr(tool, 'economy_example', rejected)
    output = tmp_path / 'examples.json'
    monkeypatch.setattr('sys.argv', ['validate_examples', '--output', str(output)])
    with pytest.raises(AssertionError, match='rejected operation'):
        tool.main()
    before = output.read_bytes()
    assert json.loads(before)['status'] == 'failed'
    with pytest.raises(ValueError, match='overwrite'):
        tool.main()
    assert output.read_bytes() == before


def test_earned_campaign_only_credits_casts_requested_by_its_policy(monkeypatch):
    from tools import natural_progression

    def noncombat_policy(self, game):
        if game.world.kind == 'town':
            game.player.x, game.player.y = 184, 136
            natural_progression.world.enter_dungeon(seed=123)
        else:
            # Put a legal target in range without issuing a cast or attack.
            for enemy in game.enemies:
                enemy.x, enemy.y = game.player.x, game.player.y

    monkeypatch.setattr(natural_progression.Policy, 'update', noncombat_policy)
    result = natural_progression.campaign(('mage', 'general', 123, False, 24))
    assert result['error'] is None and result['final']['entered'] == 1
    assert result['runtime_executions'] > 0
    assert result['final']['metrics'].get('skill_cast', 0) == 0
