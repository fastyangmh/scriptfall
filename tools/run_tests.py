"""Run the entire collected suite in isolated processes and verify completeness."""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from uuid import uuid4
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))
from tools.source_identity import source_identity, environment_identity
AFFINITIES = (
    ('tests/test_progression.py::test_three_run_progression_campaign[123-mage]',
     'tests/test_progression.py::test_progression_campaign_replay'),
    ('tests/test_builds.py::test_public_all_classes_three_seeds_complete_infernal_crypt[123-mage]',
     'tests/test_builds.py::test_infernal_public_combat_loot_replay'),
)


def partition(cases, workers, timings=None, affinities=()):
    """Balance historical durations without dropping or duplicating a case."""
    if workers < 1 or len(set(cases)) != len(cases):
        raise ValueError('Positive worker count and unique case IDs required')
    timings = timings or {}
    remaining, groups = set(cases), []
    for affinity in affinities:
        group = [case for case in affinity if case in remaining]
        if group:
            groups.append(group)
            remaining.difference_update(group)
    groups.extend([case] for case in cases if case in remaining)
    shards, loads = [[] for _ in range(workers)], [0.0] * workers
    weight = lambda group: sum(max(timings.get(case, 1.0), 0.001) for case in group)
    for group in sorted(groups, key=lambda group: -weight(group)):
        index = min(range(workers), key=loads.__getitem__)
        shards[index].extend(group)
        loads[index] += weight(group)
    return [shard for shard in shards if shard]


def junit_address(nodeid):
    """Map a collected pytest node to JUnit's (classname, name) columns."""
    location, bracket, parameters = nodeid.partition('[')
    module, *classes, name = location.split('::')
    classname = '.'.join([module.removesuffix('.py').replace('/', '.'), *classes])
    return classname, name + bracket + parameters


def verify_cases(expected, reported):
    if Counter(expected) != Counter(reported):
        raise ValueError('Worker results contain missing, extra, or duplicate cases')


def worker_command(shard_path, pytest_arguments):
    """Pass node IDs through a UTF-8 file, avoiding OS argv size limits."""
    loader = ('import json,sys,pytest; '
              'cases=json.loads(open(sys.argv[1],encoding="utf-8").read()); '
              'raise SystemExit(pytest.main([*sys.argv[2:],*cases]))')
    return [sys.executable, '-c', loader, str(shard_path), *pytest_arguments]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workers', type=int, default=1,
                        help='Worker processes (default: 1, preserves callback wall-clock budgets)')
    parser.add_argument('--timings', type=Path, help='Optional previous full-suite JUnit XML')
    parser.add_argument('--output', type=Path, help='New receipt directory; existing paths are never overwritten')
    args = parser.parse_args()
    if args.workers < 1:
        parser.error('--workers must be positive')
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    output = (args.output or ROOT / 'build/validation' / f'tests-{stamp}-{uuid4().hex[:8]}').resolve()
    output.mkdir(parents=True, exist_ok=False)
    started = time.perf_counter()
    report = dict(status='running', command=sys.argv, requested_workers=args.workers,
        started_utc=stamp, source_identity=source_identity(ROOT),
        environment=environment_identity(ROOT), output=str(output))
    (output / 'invocation.json').write_text(json.dumps(report, indent=2) + '\n')
    try:
        return execute(args, output, report, started)
    except BaseException as error:
        report.update(status='interrupted' if isinstance(error, KeyboardInterrupt) else 'failed',
            error=f'{type(error).__name__}: {error}', wall_seconds=time.perf_counter() - started)
        (output / 'summary.json').write_text(json.dumps(report, indent=2) + '\n')
        raise


def execute(args, output, report, started):
    # A full-suite receipt must collect and run every case even when the caller
    # normally focuses pytest with e.g. PYTEST_ADDOPTS="-k smoke" or ini addopts.
    environment = os.environ.copy()
    environment.pop('PYTEST_ADDOPTS', None)
    full_suite_options = ['-o', 'addopts=']
    collection = subprocess.run([sys.executable, '-m', 'pytest', *full_suite_options,
        '--collect-only', '-q', 'tests'], cwd=ROOT, env=environment, text=True, capture_output=True)
    (output / 'collection.txt').write_text(collection.stdout)
    (output / 'collection-stderr.txt').write_text(collection.stderr)
    collection.check_returncode()
    cases = [line for line in collection.stdout.splitlines() if line.startswith('tests/') and '::' in line]
    if not cases:
        raise ValueError('No test cases collected')
    nodeids = {junit_address(nodeid): nodeid for nodeid in cases}
    if len(nodeids) != len(cases):
        raise ValueError('Collected tests have ambiguous JUnit addresses')
    timings = {}
    if args.timings:
        for case in ET.parse(args.timings).getroot().iter('testcase'):
            nodeid = nodeids.get((case.attrib['classname'], case.attrib['name']))
            if nodeid is not None:
                timings[nodeid] = float(case.attrib.get('time', '0'))
    shards = partition(cases, args.workers, timings, AFFINITIES)
    processes, streams, directories = [], [], []
    try:
        for index, shard in enumerate(shards):
            directory = tempfile.TemporaryDirectory(prefix=f'scriptfall-tests-{index}-')
            directories.append(directory)
            log = (output / f'worker-{index}.txt').open('w')
            streams.append(log)
            shard_path = Path(directory.name) / 'cases.json'
            shard_path.write_text(json.dumps(shard, ensure_ascii=False), encoding='utf-8')
            arguments = [*full_suite_options, '-q', '--basetemp', str(Path(directory.name) / 'tests'),
                '-o', f'cache_dir={Path(directory.name) / "cache"}',
                f'--junitxml={output / f"worker-{index}.xml"}']
            processes.append(subprocess.Popen(worker_command(shard_path, arguments),
                cwd=ROOT, env=environment, stdout=log, stderr=subprocess.STDOUT))
        statuses = [process.wait() for process in processes]
    finally:
        for process in processes:
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()
        for log in streams:
            log.close()
        for directory in directories:
            directory.cleanup()
    merged, reported = ET.Element('testsuites'), []
    totals = dict(tests=0, failures=0, errors=0, skipped=0)
    for index in range(len(shards)):
        for suite in ET.parse(output / f'worker-{index}.xml').getroot().iter('testsuite'):
            for key in totals:
                totals[key] += int(suite.attrib[key])
            reported.extend((case.attrib['classname'], case.attrib['name'])
                            for case in suite.findall('testcase'))
            merged.append(suite)
    verify_cases(nodeids.keys(), reported)
    ET.ElementTree(merged).write(output / 'full.xml', encoding='utf-8', xml_declaration=True)
    report.update(workers=len(shards), **totals, worker_exit_codes=statuses,
        every_collected_case_executed_once=True)
    # A successful collection/run does not certify a checkout edited while the
    # workers were executing. Retain the actual results alongside both content
    # identities so the failure remains inspectable instead of relabeling tests.
    final_identity = source_identity(ROOT)
    initial_files = {entry['path']: entry['sha256'] for entry in report['source_identity']['files']}
    final_files = {entry['path']: entry['sha256'] for entry in final_identity['files']}
    changed = sorted(path for path in initial_files.keys() | final_files.keys()
                     if initial_files.get(path) != final_files.get(path))
    unchanged = final_identity == report['source_identity']
    failed = not unchanged or any(statuses) or any(totals[key] for key in ('failures', 'errors', 'skipped'))
    report.update(status='failed' if failed else 'passed',
        wall_seconds=time.perf_counter() - started, final_source_identity=final_identity,
        source_unchanged_since_start=unchanged, changed_source_files=changed)
    if not unchanged:
        report['error'] = 'Maintained source changed during test execution; rerun against unchanged source'
    (output / 'summary.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({key: value for key, value in report.items()
        if key not in ('source_identity', 'final_source_identity', 'environment')}), flush=True)
    return int(failed)


if __name__ == '__main__':
    raise SystemExit(main())
