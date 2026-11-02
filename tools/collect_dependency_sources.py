"""Collect checksum-verified source inputs; never claim a manual content review.

No upstream build script is executed. The result is a review kit bound to the
actual candidate; prepare_release_assets deliberately rejects its pending review.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tarfile
import tempfile
import re
import tomllib

from tools.prepare_release_assets import archive_members
from tools.source_identity import validate_candidate

ROOT = Path(__file__).resolve().parents[1]


def git_source_archive(target, revision, repository='https://github.com/pygame-community/pygame-ce.git'):
    """Retain export-ignored build material from a verified Git commit too."""
    if not re.fullmatch('[0-9a-f]{40}', revision):
        raise ValueError('Expected pinned Git commit')
    with tempfile.TemporaryDirectory(prefix='scriptfall-upstream-') as directory:
        root = Path(directory)
        subprocess.run(['git', 'init', '-q', str(root)], check=True)
        subprocess.run(['git', '-C', str(root), 'fetch', '--depth=1', repository, revision], check=True)
        actual = subprocess.check_output(['git', '-C', str(root), 'rev-parse', 'FETCH_HEAD'], text=True).strip()
        if actual != revision:
            raise ValueError('Fetched source revision differs from pin')
        # GitHub archives obey export-ignore, excluding these very recipes.
        # The private repository's highest-precedence attributes override only
        # that export filter; no upstream checkout or script execution occurs.
        (root/'.git/info/attributes').write_text('* -export-ignore -export-subst\n')
        subprocess.run(['git', '-C', str(root), 'archive', '--format=tar.gz',
                        '--prefix=pygame-ce-'+revision+'/', '--output='+str(target.resolve()), revision], check=True)


def download(url, path, algorithm, expected):
    if not url.startswith('https://'):
        raise ValueError('Source downloads require HTTPS')
    subprocess.run(['curl', '--fail', '--location', '--retry', '3', '--max-time', '180',
                    url, '--output', str(path)], check=True)
    actual = hashlib.new(algorithm, path.read_bytes()).hexdigest()
    if actual != expected:
        raise ValueError(f'Source checksum mismatch: {path.name}')
    return hashlib.sha256(path.read_bytes()).hexdigest()


def recipe_bytes(archive, path, blob_sha):
    matches = [member for member in archive.getmembers() if member.isfile() and member.name.endswith('/'+path)]
    if len(matches) != 1:
        raise ValueError(f'Missing unique upstream recipe: {path}')
    content = archive.extractfile(matches[0]).read()
    digest = hashlib.sha1(b'blob '+str(len(content)).encode()+b'\0'+content).hexdigest()
    if digest != blob_sha:
        raise ValueError(f'Upstream recipe differs from pinned Git blob: {path}')
    return content


def collect(bundle, output):
    metadata = validate_candidate(bundle, root=ROOT)
    pins = json.loads((ROOT/'tools/dependency_sources.json').read_text())
    version = next(d['version'] for d in metadata['dependency_inventory']['distributions']
                   if d['name'].lower() == 'pygame-ce')
    if version != pins['pygame_version']:
        raise ValueError('Candidate pygame-ce differs from reviewed download pins')
    package = next(p for p in tomllib.loads((ROOT/'uv.lock').read_text())['package'] if p['name'] == 'pygame-ce')
    if package['version'] != version:
        raise ValueError('Candidate pygame-ce differs from lockfile')
    output.mkdir(parents=True, exist_ok=False)
    sources = output/'sources'; sources.mkdir()
    recipes = output/'recipes'; recipes.mkdir()
    manifest = dict(schema_version=1, source_sha256=metadata['source_identity']['sha256'],
                    candidate_sha256=metadata['candidate_identity']['sha256'],
                    content_review=dict(status='pending', reviewer='', reference=''), components=[])
    def record(component, version, name, revision, url, recipe, digest, method='download'):
        members = archive_members(sources/name)
        required = [p for p in members if p.endswith(('.c', '.h', '.hpp', 'CMakeLists.txt', 'meson.build'))][:3]
        if not required:
            raise ValueError(f'No source/build members in {name}')
        manifest['components'].append(dict(component=component, version=version, name=name,
            upstream_revision=revision, url=url, retrieval=method, sha256=digest, required_members=required,
            recipe=dict(path=str(recipe.relative_to(output)), sha256=hashlib.sha256(recipe.read_bytes()).hexdigest())))
        (output/'SOURCE_MANIFEST.json').write_text(json.dumps(manifest, indent=2)+'\n')
    sdist = package['sdist']; name = sdist['url'].rsplit('/',1)[-1]
    algorithm, digest = sdist['hash'].split(':')
    actual = download(sdist['url'], sources/name, algorithm, digest)
    pygame_recipe = recipes/'pygame-ce.txt'
    pygame_recipe.write_text('Use the complete included pygame-ce source and its buildconfig/macdependencies recipes.\n'
        'Those upstream recipes alter system build directories: use a disposable macOS VM.\n'
        'Install the built arm64 CPython 3.13 wheel into the locked environment, then follow Scriptfall RELINKING.md.\n'
        'Retain all patches/build material in the source archive. Dependency content review remains pending.\n')
    record('pygame-ce', version, name, pins['pygame_revision'], sdist['url'], pygame_recipe, actual)
    # PyPI's sdist omits the native dependency build scripts. Preserve the full
    # pinned Git source too, and verify each used recipe against its Git blob.
    revision = pins['pygame_revision']
    material_name = f'pygame-ce-build-material-{revision}.tar.gz'
    material_url = 'https://github.com/pygame-community/pygame-ce.git'
    material = sources/material_name
    git_source_archive(material, revision)
    with tarfile.open(material) as archive:
        for pin in pins['downloads']:
            recipe_bytes(archive, pin['recipe'], pin['recipe_blob_sha'])
        record('pygame-ce-build-material', version, material_name, revision, material_url,
               pygame_recipe, hashlib.sha256(material.read_bytes()).hexdigest(), 'pinned Git archive with export filters disabled')
        for pin in pins['downloads']:
            raw = recipe_bytes(archive, pin['recipe'], pin['recipe_blob_sha'])
            recipe = recipes/(Path(pin['recipe']).parent.name+'-'+Path(pin['recipe']).name)
            recipe.write_bytes(raw)
            actual = download(pin['url'], sources/pin['name'], 'sha512', pin['sha512'])
            stem = pin['name'].split('.tar.')[0]
            component, dependency_version = stem.rsplit('-', 1)
            record(component, dependency_version, pin['name'], dependency_version,
                   pin['url'], recipe, actual)
    revision = '012ae73c6d0a2cb09ffe86475f5c6fba3926e200'
    name = f'gcem-{revision}.zip'; url = f'https://github.com/kthohr/gcem/archive/{revision}.zip'
    actual = download(url, sources/name, 'sha256', '28159274c54e9640354852e172d10d88eb159f4e7f2fea42edbcd20105ed3526')
    recipe = recipes/'gcem.txt'
    recipe.write_text('Header-only dependency pinned by FluidSynth 2.5.7 cmake_admin/FindGCEM.cmake.\n'
                      'Unpack under FluidSynth gcem/ or supply GCEM_INCLUDE_DIR to its include/ directory.\n')
    record('gcem', revision, name, revision, url, recipe, actual)
    (output/'REVIEW_REQUIRED.md').write_text('# Corresponding-source review pending\n\n'
        'Checksums, pinned recipes and readable archives are verified; no upstream recipe was executed.\n'
        'Compare every component and build dependency against the actual bundled wheel, inspect all source and patches,\n'
        'and exercise complete reconstruction before recording content_review as reviewed.\n'
        'The separate libsndfile replacement smoke covers WAV decoding with optional codecs disabled only.\n'
        'This collection is not a completed distribution or a claim of legal clearance.\n')
    print(f'Collected {len(manifest["components"])} source archives for review: {output}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bundle', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    collect(args.bundle, args.output)


if __name__ == '__main__':
    main()
