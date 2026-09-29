"""Rerun complete pytest coverage in two isolated groups at a time."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import re
import subprocess
import sys
import time


def main():
    prior = json.loads(Path('docs/v020-phase5-pytest-manifest.json').read_text())
    groups = [[p for p in g['command'] if p.startswith('tests/')] for g in prior['groups']]
    groups[-1].append('tests/test_mobility_ranks.py')
    covered = [p for group in groups for p in group]
    assert len(covered) == len(set(covered))
    assert set(covered) == {str(p) for p in Path('tests').glob('test_*.py')}

    def run(entry):
        index, files = entry
        log = Path(f'docs/v020-phase5-rank-pytest-{index+1}.txt')
        command = [sys.executable, '-m', 'pytest', '-q', '--basetemp',
                   f'/private/tmp/scriptfall-phase5-rank-tests-{index}', '-o',
                   f'cache_dir=/private/tmp/scriptfall-phase5-rank-cache-{index}', *files]
        started = time.perf_counter()
        with log.open('w') as output:
            result = subprocess.run(command, stdout=output, stderr=subprocess.STDOUT)
        counts = re.findall(r'(\d+) passed', log.read_text())
        return dict(command=command, exit_code=result.returncode, log=str(log),
                    passed=int(counts[-1]) if counts else 0, seconds=time.perf_counter()-started)

    started = time.perf_counter()
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(run, enumerate(groups)))
    manifest = dict(wall_seconds=time.perf_counter()-started, groups=results, full_suite=True,
                    passed=sum(r['passed'] for r in results), success=all(r['exit_code']==0 for r in results))
    Path('docs/v020-phase5-rank-pytest-manifest.json').write_text(json.dumps(manifest, indent=2)+'\n')
    print(json.dumps(manifest, indent=2))
    assert manifest['success']


if __name__ == '__main__':
    main()
