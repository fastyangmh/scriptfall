"""Build native windowed applications from the locked environment."""
import argparse
import hashlib
import json
from pathlib import Path
import platform
import plistlib
import shutil
import subprocess
import sys
from importlib.metadata import distributions, version as installed_version
from scriptfall.version import __version__

ROOT = Path(__file__).resolve().parents[1]


def validate_assets(*, audio=False):
    root = ROOT / 'src' / 'scriptfall' / 'assets'
    manifest = json.loads((root / 'manifest.json').read_text())
    for category in (('sprites', 'sounds') if audio else ('sprites',)):
        for name, relative in manifest[category].items():
            path = root / relative
            if not path.is_relative_to(root) or not path.is_file():
                raise ValueError(f'Missing production {category}: {name}: {relative}')
    from scriptfall.game.classes import CLASSES
    from scriptfall.game.skills import SKILLS
    from scriptfall.game.monsters.definitions import MONSTERS
    for name in (*CLASSES, *MONSTERS, *(f'icon_{s}' for s in SKILLS if SKILLS[s].category == 'active')):
        if name not in manifest['sprites']:
            raise ValueError(f'Missing content sprite: {name}')
    return sum(len(manifest[c]) for c in ('sprites', 'sounds'))


def configuration(target, output_override=None):
    label = 'macOS' if target == 'macos' else 'Windows'
    output = Path(output_override).resolve() if output_override else ROOT / 'dist' / f'Scriptfall-{label}-{__version__}'
    args = [sys.executable, '-m', 'PyInstaller', '--noconfirm', '--clean', '--onedir', '--windowed',
        '--name', 'Scriptfall', '--paths', str(ROOT / 'src'),
        '--distpath', str(output), '--workpath', str(ROOT / 'build' / target),
        '--specpath', str(ROOT / 'build'), '--collect-all', 'scriptfall',
        '--collect-submodules', 'sqlalchemy.dialects.sqlite',
        '--additional-hooks-dir', str(ROOT / 'tools' / 'hooks'),
        '--add-data', f'{ROOT / "scripts" / "examples"}:scriptfall/resources/examples',
        '--add-data', f'{ROOT / "scripts" / "build_strategy.py"}:scriptfall/resources',
        '--add-data', f'{ROOT / "scripts" / "loot_filter.py"}:scriptfall/resources']
    for name in ('LICENSE', 'README.md', 'API_REFERENCE.md', 'SCRIPTING.md', 'docs/controls/CONTROLS.md', 'CREDITS.md', 'THIRD_PARTY_LICENSES.md', 'docs/releases/v0.2.0/RELEASE_NOTES.md', 'LGPL_DISTRIBUTION.md', 'RELINKING.md'):
        args += ['--add-data', f'{ROOT / name}:scriptfall/resources']
    args += ['--add-data', f'{ROOT / "docs/releases/v0.3.0/RELEASE_NOTES.md"}:scriptfall/resources/releases/v0.3.0']
    args += ['--add-data', f'{ROOT / "docs/releases/v0.4.0/RELEASE_NOTES.md"}:scriptfall/resources/releases/v0.4.0']
    args += ['--add-data', f'{ROOT / "docs/gameplay/PROGRESSION.md"}:scriptfall/resources/gameplay']
    args += ['--add-data', f'{ROOT / "docs/gameplay/MONSTERS.md"}:scriptfall/resources/gameplay']
    args += ['--add-data', f'{ROOT / "build" / "licenses"}:scriptfall/resources/licenses']
    if target == 'macos':
        args += ['--osx-bundle-identifier', 'org.scriptfall.game']
    args.append(str(ROOT / 'tools' / 'release_entry.py'))
    return output, args


def collect_notices():
    target = ROOT / 'build' / 'licenses'
    if target.exists():
        shutil.rmtree(target)
    shutil.copytree(ROOT / 'src' / 'scriptfall' / 'resources' / 'licenses', target)
    inventory = []
    for distribution in distributions():
        name = distribution.metadata['Name']
        if name.lower() not in ('pygame-ce', 'sqlalchemy', 'platformdirs', 'typing_extensions', 'pyinstaller'):
            continue
        files = []
        for relative in distribution.files or ():
            if any(word in relative.name.lower() for word in ('license', 'copying', 'authors')) and relative.suffix != '.py':
                source = distribution.locate_file(relative)
                if source.is_file():
                    destination = target / name / str(relative).replace('/', '_')
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(source, destination)
                    files.append(destination.name)
        inventory.append(dict(name=name,version=distribution.version,
            license=distribution.metadata.get('License-Expression') or distribution.metadata.get('License'),files=files))
    import pygame
    native = sorted(p.name for p in Path(pygame.__file__).parent.rglob('*') if p.suffix in ('.dll','.dylib'))
    (target / 'inventory.json').write_text(json.dumps(dict(distributions=inventory,native_libraries=native),indent=2)+'\n')
    python_license = Path(sys.base_prefix) / 'lib' / f'python{sys.version_info.major}.{sys.version_info.minor}' / 'LICENSE.txt'
    if python_license.is_file():
        shutil.copy2(python_license, target / 'PYTHON-LICENSE.txt')
    elif not (target / 'PYTHON-LICENSE.txt').is_file():
        raise ValueError('Bundled runtime license text is required')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--platform', choices=('macos', 'windows'), required=True)
    parser.add_argument('--validate-only', action='store_true')
    parser.add_argument('--output-dir', type=Path, help='Isolated candidate output; default uses the authoritative version')
    args = parser.parse_args()
    from packaging.version import Version
    if Version(installed_version("scriptfall")) != Version(__version__):
        raise ValueError("Installed Scriptfall metadata is stale; refresh the locked editable installation before building")
    assets = validate_assets()
    collect_notices()
    output, command = configuration(args.platform, args.output_dir)
    if args.validate_only:
        print(json.dumps({'platform': args.platform, 'version': __version__, 'assets': assets, 'command': command}, indent=2))
        return
    required = 'Darwin' if args.platform == 'macos' else 'Windows'
    if platform.system() != required:
        parser.error(f'{args.platform} builds require a native {required} host; use --validate-only here')
    subprocess.run(command, cwd=ROOT, check=True)
    # --collect-all can copy editable-install metadata into both the onedir
    # payload and macOS bundle; it is not needed at runtime or in a release.
    # Explicit example data directories can also carry local bytecode caches.
    # Remove these generated inputs before the final bundle metadata/signature.
    for metadata_dir in (*output.rglob('*.egg-info'), *output.rglob('__pycache__')):
        if metadata_dir.is_symlink():
            metadata_dir.unlink()
        elif metadata_dir.is_dir():
            shutil.rmtree(metadata_dir)
    if args.platform == 'macos':
        bundle = output / 'Scriptfall.app'
        info_path = bundle / 'Contents' / 'Info.plist'
        info = plistlib.loads(info_path.read_bytes())
        # Apple bundle versions are numeric; retain the full RC label separately.
        info['CFBundleShortVersionString'] = '.'.join(str(part) for part in Version(__version__).release)
        info['CFBundleVersion'] = '.'.join(str(part) for part in Version(__version__).release)
        info['ScriptfallVersion'] = __version__
        info_path.write_bytes(plistlib.dumps(info))
        subprocess.run(['codesign', '--force', '--sign', '-', str(bundle)], check=True)
        subprocess.run(['codesign', '--verify', '--deep', '--strict', str(bundle)], check=True)
    metadata = {'version': __version__, 'platform': platform.platform(), 'python': sys.version,
        'architecture': platform.machine(), 'lock_sha256': hashlib.sha256((ROOT / 'uv.lock').read_bytes()).hexdigest(),
        'command': [str(a).replace(str(ROOT), '<checkout>').replace(sys.executable, '<locked-python>') for a in command]}
    (output / 'build-metadata.json').write_text(json.dumps(metadata, indent=2) + '\n')
    shutil.copy2(ROOT / 'uv.lock', output / 'uv.lock')
    for name in ('LICENSE', 'README.md', 'CREDITS.md', 'THIRD_PARTY_LICENSES.md', 'LGPL_DISTRIBUTION.md', 'RELINKING.md'):
        shutil.copy2(ROOT / name, output / Path(name).name)
    shutil.copy2(ROOT / 'docs/releases/v0.4.0/RELEASE_NOTES.md', output / 'RELEASE_NOTES.md')
    shutil.copy2(ROOT / 'docs/gameplay/PROGRESSION.md', output / 'PROGRESSION.md')
    shutil.copy2(ROOT / 'docs/gameplay/MONSTERS.md', output / 'MONSTERS.md')
    print(output)


if __name__ == '__main__':
    main()
