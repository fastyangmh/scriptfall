"""Run the entire collected suite in isolated processes and verify completeness."""
import argparse
from collections import Counter
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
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


def case_id(case):
    return case.attrib['classname'].replace('.', '/') + '.py::' + case.attrib['name']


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
    parser.add_argument('--output', type=Path, default=ROOT / 'build/validation/parallel-tests')
    args = parser.parse_args()
    if args.workers < 1:
        parser.error('--workers must be positive')
    started = time.perf_counter()
    collection = subprocess.run([sys.executable, '-m', 'pytest', '--collect-only', '-q'],
        cwd=ROOT, text=True, capture_output=True, check=True)
    cases = [line for line in collection.stdout.splitlines() if line.startswith('tests/') and '::' in line]
    if not cases:
        raise ValueError('No test cases collected')
    timings = {}
    if args.timings:
        for case in ET.parse(args.timings).getroot().iter('testcase'):
            timings[case_id(case)] = float(case.attrib.get('time', '0'))
    shards = partition(cases, args.workers, timings, AFFINITIES)
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    (output / 'collection.txt').write_text(collection.stdout)
    processes, streams, directories = [], [], []
    try:
        for index, shard in enumerate(shards):
            directory = tempfile.TemporaryDirectory(prefix=f'scriptfall-tests-{index}-')
            directories.append(directory)
            log = (output / f'worker-{index}.txt').open('w')
            streams.append(log)
            shard_path = Path(directory.name) / 'cases.json'
            shard_path.write_text(json.dumps(shard, ensure_ascii=False), encoding='utf-8')
            arguments = ['-q', '--basetemp', str(Path(directory.name) / 'tests'),
                '-o', f'cache_dir={Path(directory.name) / "cache"}',
                f'--junitxml={output / f"worker-{index}.xml"}']
            processes.append(subprocess.Popen(worker_command(shard_path, arguments),
                cwd=ROOT, stdout=log, stderr=subprocess.STDOUT))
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
            reported.extend(case_id(case) for case in suite.findall('testcase'))
            merged.append(suite)
    verify_cases(cases, reported)
    ET.ElementTree(merged).write(output / 'full.xml', encoding='utf-8', xml_declaration=True)
    report = dict(workers=len(shards), wall_seconds=time.perf_counter() - started,
        **totals, worker_exit_codes=statuses, every_collected_case_executed_once=True)
    (output / 'summary.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report), flush=True)
    return int(any(statuses) or totals['failures'] > 0 or totals['errors'] > 0 or totals['skipped'] > 0)


if __name__ == '__main__':
    raise SystemExit(main())
