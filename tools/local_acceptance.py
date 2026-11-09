"""Run the local source gates sequentially and retain a source-bound receipt.

This does not certify a native application, physical controls or human gameplay.
"""
import argparse
from dataclasses import dataclass
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from uuid import uuid4

from tools.source_identity import environment_identity, source_identity

ROOT = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class Check:
    name: str
    arguments: tuple[str, ...]


def source_checks(output):
    """Use the same interpreter and existing authorities as the source workflow."""
    return (
        Check('lint', ('-m', 'ruff', 'check', 'src', 'tests', 'tools', 'scripts')),
        Check('documentation', ('tools/check_docs.py',)),
        Check('controls', ('-m', 'tools.controls_docs', '--check')),
        Check('examples-sync', ('-m', 'tools.sync_examples', '--check')),
        Check('tests', ('-m', 'tools.run_tests', '--workers', '1', '--output', str(output / 'tests'))),
        Check('examples-runtime', ('-m', 'tools.validate_examples', '--output', str(output / 'examples.json'))),
        Check('gem-balance', ('-m', 'tools.gem_balance', '--output', str(output / 'gem-balance.json'))),
        Check('package-inputs', ('tools/build_release.py', '--platform', 'macos', '--validate-only')),
    )


def execute_checks(checks, output, *, root=ROOT):
    """Stop at the first failure; never replace an earlier run or accept edits."""
    root = Path(root).resolve()
    output = Path(output).resolve()
    output.mkdir(parents=True, exist_ok=False)
    started = time.perf_counter()
    report = dict(status='running', scope='local-source-and-packaging-inputs',
        started_utc=datetime.now(timezone.utc).isoformat(),
        source_identity=source_identity(root), environment=environment_identity(root),
        pending_acceptance=['native-macos-candidate', 'native-dependency-reconstruction',
                            'physical-input-audio-display', 'human-first-hour-play'],
        checks=[dict(name=check.name, command=[sys.executable, *check.arguments], status='not-run')
                for check in checks])
    receipt = output / 'summary.json'
    receipt.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    environment = os.environ.copy()
    environment.update(SDL_VIDEODRIVER='dummy', SDL_AUDIODRIVER='dummy',
                       PYTHONPATH=os.pathsep.join((str(root / 'src'), str(root))))
    environment.pop('PYTEST_ADDOPTS', None)
    report['execution_environment'] = {key: environment[key]
        for key in ('SDL_VIDEODRIVER', 'SDL_AUDIODRIVER', 'PYTHONPATH')}
    try:
        for check in report['checks']:
            check['status'] = 'running'
            check['log'] = check['name'] + '.log'
            receipt.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
            print(f"Running {check['name']} ({output / check['log']})", flush=True)
            before = time.perf_counter()
            with (output / check['log']).open('w', encoding='utf-8') as log:
                result = subprocess.run(check['command'], cwd=root, env=environment,
                    stdout=log, stderr=subprocess.STDOUT)
            check.update(exit_code=result.returncode, wall_seconds=time.perf_counter() - before,
                         status='passed' if result.returncode == 0 else 'failed')
            if result.returncode:
                break
        report['status'] = 'passed' if all(c['status'] == 'passed' for c in report['checks']) else 'failed'
    except BaseException as error:
        report.update(status='interrupted' if isinstance(error, KeyboardInterrupt) else 'failed',
                      error=f'{type(error).__name__}: {error}')
        for check in report['checks']:
            if check['status'] == 'running':
                check['status'] = report['status']
        raise
    finally:
        final = source_identity(root)
        before = {item['path']: item['sha256'] for item in report['source_identity']['files']}
        after = {item['path']: item['sha256'] for item in final['files']}
        changed = sorted(path for path in before.keys() | after.keys() if before.get(path) != after.get(path))
        report.update(final_source_identity=final, source_unchanged_since_start=not changed,
                      changed_source_files=changed, wall_seconds=time.perf_counter() - started)
        if changed:
            report.update(status='failed', error='Maintained source changed during acceptance')
        receipt.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, help='New directory under build/validation; never overwritten')
    parser.add_argument('--list', action='store_true', help='Print the commands without executing or writing files')
    args = parser.parse_args()
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    output = (args.output or ROOT / 'build/validation' / f'local-{stamp}-{uuid4().hex[:8]}').resolve()
    if not output.is_relative_to((ROOT / 'build/validation').resolve()):
        parser.error('--output must be under build/validation')
    checks = source_checks(output)
    if args.list:
        print(json.dumps([dict(name=c.name, command=[sys.executable, *c.arguments]) for c in checks], indent=2))
        return 0
    report = execute_checks(checks, output)
    print(json.dumps(dict(status=report['status'], scope=report['scope'], receipt=str(output / 'summary.json'))))
    return int(report['status'] != 'passed')


if __name__ == '__main__':
    raise SystemExit(main())
