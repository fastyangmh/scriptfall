"""Build native windowed applications from the locked environment."""
import argparse
import hashlib
import json
from pathlib import Path
import platform
import plistlib
import posixpath
import re
import shutil
import subprocess
import sys
from importlib.metadata import distributions, version as installed_version
from urllib.parse import unquote
from scriptfall.version import __version__

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))
from tools.source_identity import source_files, source_identity, candidate_identity


def prepare_documentation(destination):
    """Stage maintained guides with their repository links and runtime aliases."""
    destination = Path(destination)
    if destination.exists():
        shutil.rmtree(destination)
    sources = [path for path in source_files(ROOT) if path.name == 'LICENSE'
        or (path.suffix == '.md' and (path.parent == ROOT
            or path.is_relative_to(ROOT / 'docs') or path == ROOT / 'tools/README.md'
            or path.is_relative_to(ROOT / 'scripts/examples')))
        or (path.suffix == '.py' and path.parent == ROOT / 'scripts/examples')]
    for source in sources:
        target = destination / source.relative_to(ROOT)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
    aliases = {
        'CONTROLS.md': 'docs/controls/CONTROLS.md',
    }
    for alias, original in aliases.items():
        source = ROOT / original
        def rebase(match):
            url = match[2]
            if re.match(r'^[a-zA-Z][\w+.-]*:', url) or url.startswith('#'):
                return match[0]
            path, separator, fragment = url.partition('#')
            relative = (source.parent / unquote(path)).resolve().relative_to(ROOT).as_posix()
            return match[1] + posixpath.relpath(relative, Path(alias).parent.as_posix()) + separator + fragment
        text = re.sub(r'(\]\(<?)([^\s)>]+)', rebase, source.read_text(encoding='utf-8'))
        target = destination / alias
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding='utf-8')
    from tools.check_docs import check_links, check_anchors
    pages = list(destination.rglob('*.md'))
    errors = check_links(pages, root=destination) + check_anchors(pages, root=destination)
    if errors:
        raise ValueError('Broken release documentation links:\n' + '\n'.join(errors))
    return destination


def validate_assets(*, audio=True):
    root = (ROOT / 'src' / 'scriptfall' / 'assets').resolve()
    manifest = json.loads((root / 'manifest.json').read_text())
    for category in (('sprites', 'sounds') if audio else ('sprites',)):
        for name, relative in manifest[category].items():
            path = (root / relative).resolve()
            if not path.is_relative_to(root) or not path.is_file():
                raise ValueError(f'Missing or external production {category}: {name}: {relative}')
    from scriptfall.game.classes import CLASSES
    from scriptfall.game.skills import SKILLS
    from scriptfall.game.monsters.definitions import MONSTERS
    for name in (*CLASSES, *MONSTERS, *(f'icon_{s}' for s in SKILLS if SKILLS[s].category == 'active')):
        if name not in manifest['sprites']:
            raise ValueError(f'Missing content sprite: {name}')
    return sum(len(manifest[c]) for c in ('sprites', 'sounds'))


def configuration(target, output_override=None):
    from tools.sync_examples import sync
    sync(check=True)
    label = 'macOS' if target == 'macos' else 'Windows'
    output = Path(output_override).resolve() if output_override else ROOT / 'dist' / f'Scriptfall-{label}-{__version__}'
    args = [sys.executable, '-m', 'PyInstaller', '--noconfirm', '--clean', '--onedir', '--windowed',
        '--name', 'Scriptfall', '--paths', str(ROOT / 'src'),
        '--distpath', str(output), '--workpath', str(ROOT / 'build' / target),
        '--specpath', str(ROOT / 'build'), '--collect-all', 'scriptfall',
        '--collect-submodules', 'sqlalchemy.dialects.sqlite',
        '--additional-hooks-dir', str(ROOT / 'tools' / 'hooks'),
        '--add-data', f'{ROOT / "scripts" / "build_strategy.py"}:scriptfall/resources',
        '--add-data', f'{ROOT / "scripts" / "loot_filter.py"}:scriptfall/resources']
    from scriptfall.scripting.examples import ExampleCatalog
    example_root = ROOT / 'src/scriptfall/resources/examples'
    for name in ('catalog.json', *(e.resource for e in ExampleCatalog(example_root).entries)):
        args += ['--add-data', f'{example_root / name}:scriptfall/resources/examples']
    args += ['--hidden-import', 'scriptfall.resources.build_strategy',
             '--hidden-import', 'scriptfall.resources.loot_filter']
    args += ['--add-data', f'{ROOT / "build" / "release-documentation"}:scriptfall/resources']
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
        provenance = json.loads(distribution.read_text('direct_url.json') or '{}')
        archive = provenance.get('archive_info', {})
        wheel_digest = archive.get('hashes', {}).get('sha256')
        if wheel_digest is None and archive.get('hash', '').startswith('sha256='):
            wheel_digest = archive['hash'].split('=', 1)[1]
        inventory.append(dict(name=name,version=distribution.version,
            license=distribution.metadata.get('License-Expression') or distribution.metadata.get('License'),
            files=files, installed_archive_sha256=wheel_digest))
    import pygame
    native = sorted(p.name for p in Path(pygame.__file__).parent.rglob('*') if p.suffix in ('.dll','.dylib'))
    (target / 'inventory.json').write_text(json.dumps(dict(distributions=inventory,native_libraries=native),indent=2)+'\n')
    python_license = Path(sys.base_prefix) / 'lib' / f'python{sys.version_info.major}.{sys.version_info.minor}' / 'LICENSE.txt'
    if python_license.is_file():
        shutil.copy2(python_license, target / 'PYTHON-LICENSE.txt')
    elif not (target / 'PYTHON-LICENSE.txt').is_file():
        raise ValueError('Bundled runtime license text is required')


def validate_runtime(target):
    """Check the actual builder against the maintained notice provenance."""
    required = 'Darwin' if target == 'macos' else 'Windows'
    if platform.system() != required:
        raise ValueError(f'{target} builds require a native {required} host; use --validate-only here')
    if target != 'macos':
        raise ValueError('Windows runtime provenance is not supplied; use --validate-only until notices are prepared')
    provenance = json.loads((ROOT / 'src/scriptfall/resources/licenses/python-native/inventory.json').read_text())
    match = re.fullmatch(r'cpython-([0-9.]+)\+[^-]+-(aarch64|x86_64)-apple-darwin-.+', provenance['archive'])
    if match is None:
        raise ValueError('Unrecognized maintained CPython provenance archive')
    version, architecture = match.groups()
    expected_machine = {'aarch64': 'arm64', 'x86_64': 'x86_64'}[architecture]
    if (platform.python_implementation() != 'CPython' or platform.python_version() != version
            or platform.machine() != expected_machine):
        raise ValueError(f'Bundled notices require CPython {version} / {expected_machine}; '
            f'actual {platform.python_implementation()} {platform.python_version()} / {platform.machine()}')
    return dict(python=version, architecture=expected_machine, archive=provenance['archive'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--platform', choices=('macos', 'windows'), required=True)
    parser.add_argument('--validate-only', action='store_true')
    parser.add_argument('--output-dir', type=Path, help='Isolated candidate output; default uses the authoritative version')
    args = parser.parse_args()
    from packaging.version import Version
    if Version(installed_version("scriptfall")) != Version(__version__):
        raise ValueError("Installed Scriptfall metadata is stale; refresh the locked editable installation before building")
    runtime_provenance = None if args.validate_only else validate_runtime(args.platform)
    identity = source_identity(ROOT)
    assets = validate_assets()
    documentation = prepare_documentation(ROOT / 'build' / 'release-documentation')
    collect_notices()
    output, command = configuration(args.platform, args.output_dir)
    if args.validate_only:
        print(json.dumps({'platform': args.platform, 'version': __version__, 'assets': assets, 'command': command}, indent=2))
        return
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
        'source_identity': identity, 'candidate_identity': candidate_identity(bundle),
        'runtime_provenance': runtime_provenance,
        'dependency_inventory': json.loads((ROOT / 'build/licenses/inventory.json').read_text()),
        'command': [str(a).replace(str(ROOT), '<checkout>').replace(sys.executable, '<locked-python>') for a in command]}
    if source_identity(ROOT) != identity:
        raise ValueError('Maintained source changed during build; candidate is not accepted')
    (output / 'build-metadata.json').write_text(json.dumps(metadata, indent=2) + '\n')
    shutil.copy2(ROOT / 'uv.lock', output / 'uv.lock')
    shutil.copytree(documentation, output, dirs_exist_ok=True)
    print(output)


if __name__ == '__main__':
    main()
