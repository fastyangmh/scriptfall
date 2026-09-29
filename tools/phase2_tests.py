"""Complete unique pytest collection in balanced, independent process shards."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from time import perf_counter


def main(root=Path('build/validation/phase2-final-suite'), summary=Path('build/validation/phase2-pytest-final.json'), workers=6):
    if type(workers) is not int or workers < 1:
        raise ValueError('workers must be a positive integer')
    root.mkdir(parents=True,exist_ok=True)
    python=str(Path('.venv/bin/python').absolute())
    collection=subprocess.run([python,'-m','pytest','--collect-only','-q'],capture_output=True,text=True,check=True)
    (root/'collection.txt').write_text(collection.stdout)
    ids=[line for line in collection.stdout.splitlines() if line.startswith('tests/') and '::' in line]
    expected=int(re.search(r'(\d+) tests collected',collection.stdout)[1])
    assert len(ids)==len(set(ids))==expected
    shards=[ids[index::workers] for index in range(workers)]
    assert sorted(sum(shards,[]))==sorted(ids)
    started=perf_counter()
    def run(entry):
     index,cases=entry
     log=root/f'pytest-{index+1}.txt'
     with tempfile.TemporaryDirectory(prefix=f'scriptfall-phase2-final-{index}-') as temp:
      command=[python,'-m','pytest','-q','--basetemp',temp+'/tests','-o','cache_dir='+temp+'/cache',*cases]
      begin=perf_counter()
      with log.open('w') as output:
       result=subprocess.run(command,stdout=output,stderr=subprocess.STDOUT)
      text=log.read_text()
      counts={key:int(re.findall(r'(\d+) '+key,text)[-1]) if re.findall(r'(\d+) '+key,text) else 0 for key in ('passed','failed','skipped','errors')}
      facts=dict(index=index+1,tests=len(cases),command=command,log=str(log),exit_code=result.returncode,seconds=perf_counter()-begin,**counts)
      print(json.dumps({key:value for key,value in facts.items() if key!='command'}),flush=True)
      return facts
    with ThreadPoolExecutor(max_workers=workers) as pool:
     results=list(pool.map(run,enumerate(shards)))
    counts={key:sum(r[key] for r in results) for key in ('passed','failed','skipped','errors')}
    evidence=dict(collected=len(ids),full_suite=True,unique_case_partition=True,workers=workers,groups=results,duration_seconds=perf_counter()-started,**counts)
    (root/'pytest.json').write_text(json.dumps(evidence,indent=2)+'\n')
    summary.write_text(json.dumps(evidence,indent=2)+'\n')
    assert all(r['exit_code']==0 for r in results),counts
    assert counts['passed']==len(ids) and counts['failed']==counts['skipped']==counts['errors']==0
    print(json.dumps({key:value for key,value in evidence.items() if key!='groups'}),flush=True)


if __name__ == '__main__':
    main()
