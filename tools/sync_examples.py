"""Generate packaged resources from the intentional canonical example catalog."""
import argparse
import json
from pathlib import Path
from scriptfall.scripting.examples import ExampleCatalog, supported_file

ROOT = Path(__file__).resolve().parents[1]


def sync(destination=None, check=False):
    source = ROOT / 'scripts/examples'
    catalog = ExampleCatalog(source)
    destination = Path(destination) if destination else ROOT / 'src/scriptfall/resources'
    files = {'examples/catalog.json': source / 'catalog.json'}
    files.update({'examples/'+e.resource: supported_file(source, e.resource) for e in catalog.entries})
    files.update({name+'.py': ROOT / 'scripts' / (name+'.py') for name in ('build_strategy', 'loot_filter')})
    for name, original in files.items():
        target = destination / name
        if check:
            if not target.is_file() or target.read_bytes() != original.read_bytes():
                raise ValueError('Packaged example differs: '+name)
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(original.read_bytes())
    if check and {p.name for p in (destination/'examples').iterdir() if p.is_file()} != {Path(n).name for n in files if n.startswith('examples/')}:
        raise ValueError('Unexpected packaged example resources')
    return len(catalog.entries)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    print(f'{sync(check=args.check)} canonical/package examples correspond')
