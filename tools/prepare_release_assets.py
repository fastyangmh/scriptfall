"""Archive the final macOS app, LGPL kit and exact maintained source snapshot.
Run after acceptance/regression. Does not commit, tag or publish.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import posixpath
import shutil
import subprocess
import tarfile
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / 'dist'
from tools.source_identity import source_identity, validate_candidate

STAGED_GUIDES = ('README.md', 'LGPL_DISTRIBUTION.md', 'RELINKING.md')


def copy_source_kit(source, destination):
    """Stage the complete kit without following links into the host filesystem."""
    root = destination.resolve()
    if root.is_relative_to(source.resolve()):
        raise ValueError('Source-kit staging must be outside the input kit')
    destination.mkdir()
    try:
        shutil.copytree(source, destination, dirs_exist_ok=True, symlinks=True)
        for path in destination.rglob('*'):
            if not path.is_symlink():
                continue
            if path.readlink().is_absolute() or not path.resolve().is_relative_to(root):
                raise ValueError(f'External source-kit link: {path.relative_to(destination)}')
            if not path.exists():
                raise ValueError(f'Broken source-kit link: {path.relative_to(destination)}')
    except BaseException:
        shutil.rmtree(destination)
        raise


def archive_members(path):
    """Read member indexes/content without extracting user-supplied archives."""
    try:
        if zipfile.is_zipfile(path):
            with zipfile.ZipFile(path) as archive:
                bad = archive.testzip()
                if bad:
                    raise ValueError(f'Corrupt source member: {bad}')
                all_names = archive.namelist()
                members = {entry.filename: entry.file_size for entry in archive.infolist() if not entry.is_dir()}
        else:
            with tarfile.open(path, 'r:*') as archive:
                entries = archive.getmembers()
                all_names = [entry.name for entry in entries]
                members = {entry.name: entry.size for entry in entries if entry.isfile()}
                for entry in entries:
                    if entry.issym() or entry.islnk():
                        target = posixpath.normpath(posixpath.join(posixpath.dirname(entry.name), entry.linkname))
                        if target.startswith('../') or target.startswith('/'):
                            raise ValueError(f'External archive link: {entry.name}')
        if not members:
            raise ValueError('Source archive contains no files')
        for name in all_names:
            if name.startswith('/') or '..' in Path(name).parts or '\\' in name:
                raise ValueError(f'Unsafe source archive member: {name}')
        return members
    except (tarfile.TarError, zipfile.BadZipFile, OSError, EOFError) as error:
        raise ValueError(f'Unreadable source archive: {path.name}: {error}') from error


def validate_source_kit(kit, *, candidate=None):
    """Validate technical inputs; content/rebuild/legal review remain distinct."""
    kit = Path(kit).resolve()
    manifest = json.loads((kit / 'SOURCE_MANIFEST.json').read_text())
    if (not isinstance(manifest, dict) or manifest.get('schema_version') != 1
            or not isinstance(manifest.get('components'), list) or not manifest['components']):
        raise ValueError('Source manifest schema 1 requires a nonempty components list')
    for key in ('source_sha256', 'candidate_sha256'):
        if not re.fullmatch(r'[0-9a-f]{64}', str(manifest.get(key, ''))):
            raise ValueError(f'Missing source-kit identity: {key}')
    if candidate is not None:
        for key, identity in (('source_sha256', 'source_identity'), ('candidate_sha256', 'candidate_identity')):
            if manifest[key] != candidate[identity]['sha256']:
                raise ValueError(f'Source kit does not match candidate: {key}')
    review = manifest.get('content_review', {})
    if review.get('status') != 'reviewed' or not review.get('reviewer') or not review.get('reference'):
        raise ValueError('Source-kit manual content review is pending')
    expected = {'pygame-ce': None, 'fluidsynth': None, 'mpg123': None, 'libsndfile': None, 'gcem': None}
    if candidate is not None:
        inventory = candidate['dependency_inventory']
        pygame = next((row for row in inventory['distributions'] if row['name'].lower() == 'pygame-ce'), None)
        if pygame is None:
            raise ValueError('Candidate pygame-ce inventory is missing')
        expected = {'pygame-ce': pygame['version']}
        for prefix, name in (('libfluidsynth', 'fluidsynth'), ('libmpg123', 'mpg123'), ('libsndfile', 'libsndfile')):
            if any(library.startswith(prefix) for library in inventory['native_libraries']):
                expected[name] = None  # Native ABI filenames do not prove upstream versions.
        if 'fluidsynth' in expected:
            expected['gcem'] = None
    names, components = set(), set()
    for entry in manifest['components']:
        if not isinstance(entry, dict):
            raise ValueError('Source manifest entries must be objects')
        name, digest = entry.get('name'), entry.get('sha256')
        component = entry.get('component')
        if (not isinstance(name, str) or not name or name in ('.', '..')
                or '/' in name or '\\' in name or name in names):
            raise ValueError(f'Invalid or duplicate source archive name: {name!r}')
        if not isinstance(digest, str) or not re.fullmatch(r'[0-9a-fA-F]{64}', digest):
            raise ValueError(f'Invalid SHA-256 for source archive: {name}')
        if not isinstance(component, str) or not component or component in components:
            raise ValueError(f'Invalid or duplicate source component: {component}')
        if (not isinstance(entry.get('version'), str) or not entry['version']
                or not isinstance(entry.get('upstream_revision'), str) or not entry['upstream_revision']
                or entry['upstream_revision'].lower() in ('main', 'master', 'head', 'latest')):
            raise ValueError(f'Unpinned source component: {component}')
        if expected.get(component) and entry['version'] != expected[component]:
            raise ValueError(f'Candidate dependency version mismatch: {component}')
        path = kit / 'sources' / name
        if not path.resolve().is_relative_to(kit) or not path.is_file():
            raise ValueError(f'Missing or external source archive: {name}')
        if path.stat().st_size == 0:
            raise ValueError(f'Empty source archive: {name}')
        if hashlib.sha256(path.read_bytes()).hexdigest() != digest.lower():
            raise ValueError(f'Source archive hash mismatch: {name}')
        members = archive_members(path)
        required = entry.get('required_members')
        if (not isinstance(required, list) or not required
                or any(not isinstance(member, str) or not members.get(member) for member in required)):
            raise ValueError(f'Missing declared source members: {component}')
        recipe = entry.get('recipe', {})
        relative = recipe.get('path', '')
        recipe_path = kit / relative
        reserved = {name.casefold() for name in STAGED_GUIDES}
        resolved = recipe_path.resolve()
        if (posixpath.normpath(relative).casefold() in reserved
                or (resolved.is_relative_to(kit)
                    and resolved.relative_to(kit).as_posix().casefold() in reserved)):
            raise ValueError(f'Reserved rebuild recipe path for {component}: {relative}; '
                'move the reviewed recipe to recipes/ and update its manifest path')
        if (not relative or Path(relative).is_absolute() or not recipe_path.resolve().is_relative_to(kit)
                or not recipe_path.is_file() or not recipe_path.stat().st_size
                or hashlib.sha256(recipe_path.read_bytes()).hexdigest() != recipe.get('sha256')):
            raise ValueError(f'Missing or changed rebuild recipe: {component}')
        names.add(name); components.add(component)
    if expected.keys() - components:
        raise ValueError(f'Missing required source components: {sorted(expected.keys() - components)}')
    return manifest


def main():
    from scriptfall.version import __version__
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--lgpl-kit', type=Path, required=True,
                        help='Reviewed corresponding-source kit with sources and SOURCE_MANIFEST.json')
    parser.add_argument('--acceptance', type=Path, required=True, help='Passed packaged-smoke receipt for this candidate')
    args = parser.parse_args()
    version = __version__
    input_kit = args.lgpl_kit.resolve()
    # Complete validation before archiving the app or replacing a staged kit.
    # Reject incomplete kits before touching existing artifacts.
    validate_source_kit(input_kit)
    bundle = DIST / f'Scriptfall-macOS-{version}' / 'Scriptfall.app'
    acceptance = json.loads(args.acceptance.read_text())
    candidate = validate_candidate(bundle, root=ROOT, receipt=acceptance)
    validate_source_kit(input_kit, candidate=candidate)
    kit_destination = DIST/f'Scriptfall-LGPL-Source-{version}'
    if input_kit == kit_destination.resolve() or input_kit.is_relative_to(kit_destination.resolve()):
        raise ValueError('Input source kit must be outside the generated delivery kit directory')
    # Failed preparation never replaces a previously completed delivery. Each run
    # uses private staging; only fully validated artifacts receive public names.
    with tempfile.TemporaryDirectory(prefix='.release-assets-', dir=DIST) as temporary:
        stage = Path(temporary)
        kit = stage / kit_destination.name
        copy_source_kit(input_kit, kit)
        prepare_staged_kit(kit, version)
        validate_source_kit(kit, candidate=candidate)
        binary = stage / f'Scriptfall-macOS-{version}.zip'
        # ditto preserves macOS bundle symlinks and metadata.
        subprocess.run(['/usr/bin/ditto', '-c', '-k', '--sequesterRsrc', '--keepParent',
                        str(bundle.parent), str(binary)], check=True)
        lgpl = stage / f'Scriptfall-LGPL-Source-{version}.tar.gz'
        with tarfile.open(lgpl, 'w:gz') as archive:
            archive.add(kit, arcname=kit.name)
        # Archive exactly the source manifest accepted for this candidate.
        identity = candidate['source_identity']
        if source_identity(ROOT) != identity:
            raise ValueError('Source changed after candidate validation; delivery is incomplete')
        source = stage / f'Scriptfall-{version}-source.zip'
        manifest = []
        with zipfile.ZipFile(source, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
            for entry in identity['files']:
                relative = entry['path']
                data = (ROOT/relative).read_bytes()
                digest = hashlib.sha256(data).hexdigest()
                if digest != entry['sha256']:
                    raise ValueError(f'Source changed while archiving: {relative}')
                archive.writestr(f'Scriptfall-{version}/'+relative, data)
                manifest.append(digest+'  '+relative)
        if source_identity(ROOT) != identity:
            raise ValueError('Source changed while archiving; delivery is incomplete')
        validate_candidate(bundle, root=ROOT, receipt=acceptance)
        validate_source_kit(kit, candidate=candidate)
        source_hashes = stage/f'Scriptfall-{version}-source-files.sha256'
        source_hashes.write_text('\n'.join(manifest)+'\n')
        artifacts = (binary, source, lgpl, source_hashes)
        sums = [hashlib.sha256(path.read_bytes()).hexdigest()+'  '+path.name
                for path in (binary, source, lgpl)]
        checksums = stage/'SHA256SUMS.txt'
        checksums.write_text('\n'.join(sums)+'\n')
        # The checksum is the final completion marker. Invalidate an older marker
        # before replacing outputs, so a publication I/O failure cannot leave it
        # describing a mixture of generations.
        (DIST/'SHA256SUMS.txt').unlink(missing_ok=True)
        if kit_destination.exists():
            shutil.rmtree(kit_destination)
        kit.replace(kit_destination)
        for path in artifacts:
            path.replace(DIST/path.name)
        checksums.replace(DIST/checksums.name)
    print('\n'.join(sums))


def prepare_staged_kit(kit, version):
    """Write delivery guides only in the private copy, before final validation."""
    (kit/'README.md').write_text(
        f'Dependency source kit for Scriptfall v{version}. '
        'SOURCE_MANIFEST.json binds component versions, pinned revisions, readable archives, '
        'rebuild recipes and the candidate identity. Automatic checks validate these technical inputs; '
        'manual content review, actual rebuild/relink tests and legal review are separate. '
        'See RELINKING.md for rebuild instructions.\n')
    for name in ('LGPL_DISTRIBUTION.md', 'RELINKING.md'):
        shutil.copy2(ROOT/name, kit/name)

if __name__ == '__main__':
    main()
