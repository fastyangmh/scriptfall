"""Complete pytest coverage in isolated groups; exact collection and counts retained."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from time import perf_counter


def main():
    Path('build/validation').mkdir(parents=True, exist_ok=True)
    target = Path('build/validation')
    target.mkdir(parents=True, exist_ok=True)
    files = sorted(str(p) for p in Path('tests').glob('test_*.py'))
    groups = [['tests/test_builds.py'], ['tests/test_combat.py'], ['tests/test_dungeon.py']]
    groups.append([p for p in files if p not in sum(groups, [])])
    assert sorted(sum(groups, [])) == files
    collected = subprocess.run([sys.executable, '-m', 'pytest', '--collect-only', '-q'], capture_output=True, text=True, check=True)
    (target/'collection.txt').write_text(collected.stdout)
    total = int(re.search(r'(\d+) tests collected', collected.stdout)[1])
    def run(entry):
        index, group = entry
        log = target/f'pytest-{index+1}.txt'
        with tempfile.TemporaryDirectory(prefix=f'scriptfall-validation-tests-{index}-') as temp:
            command = [sys.executable, '-m', 'pytest', '-q', '--basetemp', temp+'/tests', '-o', 'cache_dir='+temp+'/cache', *group]
            started = perf_counter()
            with log.open('w') as output:
                result = subprocess.run(command, stdout=output, stderr=subprocess.STDOUT)
            text = log.read_text()
            counts = {key: int(re.findall(r'(\d+) '+key, text)[-1]) if re.findall(r'(\d+) '+key, text) else 0 for key in ('passed', 'failed', 'skipped', 'errors')}
            facts = dict(command=command, log=str(log), exit_code=result.returncode, seconds=perf_counter()-started, **counts)
            print(json.dumps(facts), flush=True)
            return facts
    start = perf_counter()
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(run, enumerate(groups)))
    counts = {key:sum(r[key] for r in results) for key in ('passed', 'failed', 'skipped', 'errors')}
    evidence = dict(collected=total, groups=results, duration_seconds=perf_counter()-start, full_suite=True, **counts)
    (target/'pytest.json').write_text(json.dumps(evidence, indent=2)+'\n')
    assert all(r['exit_code'] == 0 for r in results), evidence
    assert counts['passed'] + counts['skipped'] == total
    print(json.dumps(evidence), flush=True)


if __name__ == '__main__':
    main()
