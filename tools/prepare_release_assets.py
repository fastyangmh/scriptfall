"""Archive the final macOS app, LGPL kit and exact local tracked source snapshot.
Run after acceptance/regression. Does not commit, tag or publish.
"""
import hashlib
from pathlib import Path
import subprocess
import tarfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / 'dist'

def main():
    from scriptfall.version import __version__
    assert __version__ == '0.1.0'
    # ditto preserves macOS bundle symlinks and metadata.
    binary = DIST / 'Scriptfall-macOS-0.1.0.zip'
    subprocess.run(['/usr/bin/ditto', '-c', '-k', '--sequesterRsrc', '--keepParent',
                    str(DIST/'Scriptfall-macOS-0.1.0'), str(binary)], check=True)
    lgpl = DIST/'Scriptfall-LGPL-Source-0.1.0.tar.gz'
    with tarfile.open(lgpl, 'w:gz') as archive:
        archive.add(DIST/'Scriptfall-LGPL-Source-0.1.0', arcname='Scriptfall-LGPL-Source-0.1.0')
    # Include tracked project material and new nonignored release documentation/tools.
    listing = subprocess.check_output(['git', 'ls-files', '-z', '--cached', '--others', '--exclude-standard'], cwd=ROOT)
    files = sorted({p.decode() for p in listing.split(b'\0') if p})
    assert all(not p.startswith(('saves/', 'dist/', '.venv/', 'build/')) for p in files)
    source = DIST/'Scriptfall-0.1.0-source.zip'
    manifest = []
    with zipfile.ZipFile(source, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
        for relative in files:
            path = ROOT/relative
            if not path.is_file():
                continue
            archive.write(path, 'Scriptfall-0.1.0/'+relative)
            manifest.append(hashlib.sha256(path.read_bytes()).hexdigest()+'  '+relative)
    (DIST/'Scriptfall-0.1.0-source-files.sha256').write_text('\n'.join(manifest)+'\n')
    sums = []
    for path in (binary, source, lgpl):
        sums.append(hashlib.sha256(path.read_bytes()).hexdigest()+'  '+path.name)
    (DIST/'SHA256SUMS.txt').write_text('\n'.join(sums)+'\n')
    print('\n'.join(sums))

if __name__ == '__main__':
    main()
