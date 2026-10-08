"""Archive the final macOS app, LGPL kit and exact local tracked source snapshot.
Run after acceptance/regression. Does not commit, tag or publish.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import tarfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / 'dist'


def validate_source_kit(kit):
    """Require nonempty, self-contained source archives with matching hashes."""
    kit = Path(kit).resolve()
    manifest = json.loads((kit / 'SOURCE_MANIFEST.json').read_text())
    if not isinstance(manifest, list) or not manifest:
        raise ValueError('Source manifest must be a nonempty list')
    names = set()
    for entry in manifest:
        if not isinstance(entry, dict):
            raise ValueError('Source manifest entries must be objects')
        name, digest = entry.get('name'), entry.get('sha256')
        if (not isinstance(name, str) or not name or name in ('.', '..')
                or '/' in name or '\\' in name or name in names):
            raise ValueError(f'Invalid or duplicate source archive name: {name!r}')
        if not isinstance(digest, str) or not re.fullmatch(r'[0-9a-fA-F]{64}', digest):
            raise ValueError(f'Invalid SHA-256 for source archive: {name}')
        path = kit / 'sources' / name
        if not path.resolve().is_relative_to(kit) or not path.is_file():
            raise ValueError(f'Missing or external source archive: {name}')
        if path.stat().st_size == 0:
            raise ValueError(f'Empty source archive: {name}')
        if hashlib.sha256(path.read_bytes()).hexdigest() != digest.lower():
            raise ValueError(f'Source archive hash mismatch: {name}')
        names.add(name)
    return manifest


def main():
    from scriptfall.version import __version__
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--lgpl-kit', type=Path, required=True,
                        help='Reviewed corresponding-source kit with sources and SOURCE_MANIFEST.json')
    args = parser.parse_args()
    version = __version__
    input_kit = args.lgpl_kit.resolve()
    # Complete validation before archiving the app or replacing a staged kit.
    validate_source_kit(input_kit)
    # ditto preserves macOS bundle symlinks and metadata.
    binary = DIST / f'Scriptfall-macOS-{version}.zip'
    subprocess.run(['/usr/bin/ditto', '-c', '-k', '--sequesterRsrc', '--keepParent',
                    str(DIST/f'Scriptfall-macOS-{version}'), str(binary)], check=True)
    kit = DIST/f'Scriptfall-LGPL-Source-{version}'
    if input_kit != kit.resolve():
        if kit.exists():
            shutil.rmtree(kit)
        shutil.copytree(input_kit, kit)
    (kit/'README.md').write_text(
        f'Corresponding unmodified LGPL sources for Scriptfall v{version}. '
        'SOURCE_MANIFEST.json records exact '
        'upstream hashes and the pygame tag commit. See RELINKING.md for rebuild instructions.\n')
    for name in ('LGPL_DISTRIBUTION.md', 'RELINKING.md'):
        shutil.copy2(ROOT/name, kit/name)
    lgpl = DIST/f'Scriptfall-LGPL-Source-{version}.tar.gz'
    with tarfile.open(lgpl, 'w:gz') as archive:
        archive.add(kit, arcname=kit.name)
    # Include tracked project material and new nonignored release documentation/tools.
    listing = subprocess.check_output(['git', 'ls-files', '-z', '--cached', '--others', '--exclude-standard'], cwd=ROOT)
    files = sorted({p.decode() for p in listing.split(b'\0') if p})
    assert all(not p.startswith(('saves/', 'dist/', '.venv/', 'build/')) for p in files)
    source = DIST/f'Scriptfall-{version}-source.zip'
    manifest = []
    with zipfile.ZipFile(source, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
        for relative in files:
            path = ROOT/relative
            if not path.is_file():
                continue
            archive.write(path, f'Scriptfall-{version}/'+relative)
            manifest.append(hashlib.sha256(path.read_bytes()).hexdigest()+'  '+relative)
    (DIST/f'Scriptfall-{version}-source-files.sha256').write_text('\n'.join(manifest)+'\n')
    sums = []
    for path in (binary, source, lgpl):
        sums.append(hashlib.sha256(path.read_bytes()).hexdigest()+'  '+path.name)
    (DIST/'SHA256SUMS.txt').write_text('\n'.join(sums)+'\n')
    print('\n'.join(sums))

if __name__ == '__main__':
    main()
