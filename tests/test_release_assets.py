"""Source-kit preflight must finish before distribution files are modified."""
import hashlib
import json
import io
import tarfile
from pathlib import Path
import zipfile

import pytest

from tools.prepare_release_assets import validate_source_kit


def source_kit(tmp_path):
    kit = tmp_path / 'kit'
    (kit / 'sources').mkdir(parents=True)
    recipe = kit / 'rebuild.md'
    recipe.write_text('Build from the pinned source using its configure recipe.')
    entries = []
    for component in ('pygame-ce', 'fluidsynth', 'mpg123', 'libsndfile', 'gcem'):
        name = component + '.tar.gz'
        archive = kit / 'sources' / name
        with tarfile.open(archive, 'w:gz') as output:
            data = b'int fixture_source(void) { return 0; }'
            member = tarfile.TarInfo('source.c'); member.size = len(data)
            output.addfile(member, io.BytesIO(data))
        entries.append(dict(component=component, version='1.0', upstream_revision='fixed-commit-fixture',
            name=name, sha256=hashlib.sha256(archive.read_bytes()).hexdigest(),
            required_members=['source.c'], recipe=dict(path='rebuild.md',
                sha256=hashlib.sha256(recipe.read_bytes()).hexdigest())))
    manifest = dict(schema_version=1, source_sha256='a'*64, candidate_sha256='b'*64,
        content_review=dict(status='reviewed', reviewer='isolated fixture', reference='test only; not a real review'),
        components=entries)
    (kit / 'SOURCE_MANIFEST.json').write_text(json.dumps(manifest))
    return kit, manifest


def test_valid_source_kit_is_read_only(tmp_path):
    kit, entries = source_kit(tmp_path)
    before = {path: path.read_bytes() for path in kit.rglob('*') if path.is_file()}
    assert validate_source_kit(kit) == entries
    assert all(path.read_bytes() == data for path, data in before.items())


@pytest.mark.parametrize('invalid', [[], {}, ['archive'], [{}],
    [{'name': '../dependency.tar.gz', 'sha256': '0'*64}],
    [{'name': '/dependency.tar.gz', 'sha256': '0'*64}],
    [{'name': '..\\dependency.tar.gz', 'sha256': '0'*64}],
    [{'name': 'dependency.tar.gz', 'sha256': 'invalid'}]])
def test_source_kit_rejects_invalid_manifest(tmp_path, invalid):
    kit, manifest = source_kit(tmp_path)
    invalid = dict(manifest, components=invalid) if isinstance(invalid, list) else invalid
    (kit / 'SOURCE_MANIFEST.json').write_text(json.dumps(invalid))
    with pytest.raises(ValueError):
        validate_source_kit(kit)


@pytest.mark.parametrize('invalid', ['missing', 'hash', 'external', 'duplicate'])
def test_source_kit_rejects_missing_changed_external_or_duplicate_archives(tmp_path, invalid):
    kit, entries = source_kit(tmp_path)
    path = kit / 'sources/pygame-ce.tar.gz'
    if invalid == 'missing':
        path.unlink()
    elif invalid == 'hash':
        path.write_bytes(b'changed bytes')
    elif invalid == 'external':
        external = tmp_path / 'external.tar.gz'
        external.write_bytes(path.read_bytes())
        path.unlink()
        path.symlink_to(external)
    else:
        (kit / 'SOURCE_MANIFEST.json').write_text(json.dumps(dict(entries, components=entries['components'] * 2)))
    with pytest.raises(ValueError):
        validate_source_kit(kit)


def test_invalid_kit_cannot_start_archiving_or_overwrite_previous_output(tmp_path, monkeypatch):
    from tools import prepare_release_assets as archiver
    kit, _ = source_kit(tmp_path)
    (kit / 'SOURCE_MANIFEST.json').write_text('[]')
    dist = tmp_path / 'dist'
    dist.mkdir()
    previous = dist / 'previous.zip'
    previous.write_bytes(b'previous artifact')
    monkeypatch.setattr(archiver, 'DIST', dist)
    monkeypatch.setattr('sys.argv', ['prepare_release_assets', '--lgpl-kit', str(kit), '--acceptance', str(tmp_path/'acceptance.json')])
    calls = []
    monkeypatch.setattr(archiver.subprocess, 'run', lambda *args, **kwargs: calls.append(args))
    with pytest.raises(ValueError, match='nonempty'):
        archiver.main()
    assert calls == []
    assert list(dist.iterdir()) == [previous]
    assert previous.read_bytes() == b'previous artifact'


def test_source_kit_rejects_empty_archive_even_with_matching_digest(tmp_path):
    kit, entries = source_kit(tmp_path)
    archive = kit/'sources/pygame-ce.tar.gz'
    archive.write_bytes(b'')
    entries['components'][0]['sha256'] = hashlib.sha256(b'').hexdigest()
    (kit/'SOURCE_MANIFEST.json').write_text(json.dumps(entries))
    with pytest.raises(ValueError, match='Empty source archive'):
        validate_source_kit(kit)


@pytest.mark.parametrize('invalid', ['junk', 'missing_component', 'missing_member', 'recipe', 'pending_review'])
def test_source_kit_rejects_content_and_review_gaps(tmp_path, invalid):
    kit, manifest = source_kit(tmp_path)
    entry = manifest['components'][0]
    if invalid == 'junk':
        archive = kit / 'sources' / entry['name']
        archive.write_text('not an archive')
        entry['sha256'] = hashlib.sha256(archive.read_bytes()).hexdigest()
    elif invalid == 'missing_component':
        manifest['components'].pop()
    elif invalid == 'missing_member':
        entry['required_members'] = ['missing.c']
    elif invalid == 'recipe':
        (kit / 'rebuild.md').write_text('changed')
    else:
        manifest['content_review']['status'] = 'pending'
    (kit / 'SOURCE_MANIFEST.json').write_text(json.dumps(manifest))
    with pytest.raises(ValueError):
        validate_source_kit(kit)


def test_source_kit_binds_candidate_versions_and_identity(tmp_path):
    kit, manifest = source_kit(tmp_path)
    candidate = dict(source_identity={'sha256': 'a'*64}, candidate_identity={'sha256': 'b'*64},
        dependency_inventory=dict(distributions=[dict(name='pygame-ce', version='1.0')],
            native_libraries=['libfluidsynth.dylib', 'libmpg123.dylib', 'libsndfile.dylib']))
    assert validate_source_kit(kit, candidate=candidate) == manifest
    candidate['candidate_identity']['sha256'] = 'c'*64
    with pytest.raises(ValueError, match='does not match candidate'):
        validate_source_kit(kit, candidate=candidate)
    candidate['candidate_identity']['sha256'] = 'b'*64
    candidate['dependency_inventory']['distributions'][0]['version'] = '2.0'
    with pytest.raises(ValueError, match='version mismatch'):
        validate_source_kit(kit, candidate=candidate)


def delivery_fixture(tmp_path, monkeypatch):
    """Tiny integration inputs, never a native acceptance or content review."""
    from scriptfall.version import __version__
    from tools import prepare_release_assets as archiver
    from tools.source_identity import candidate_identity, source_identity
    root = tmp_path/'project'
    root.mkdir()
    for name in ('README.md', 'LGPL_DISTRIBUTION.md', 'RELINKING.md'):
        (root/name).write_text('Current maintained guide: '+name)
    dist = root/'dist'
    bundle = dist/f'Scriptfall-macOS-{__version__}'/'Scriptfall.app'
    entry = bundle/'Contents/MacOS/Scriptfall'
    entry.parent.mkdir(parents=True)
    entry.write_text('#!/bin/sh\nexit 0\n')
    entry.chmod(0o755)
    candidate = dict(source_identity=source_identity(root), candidate_identity=candidate_identity(bundle),
        dependency_inventory=dict(distributions=[dict(name='pygame-ce', version='1.0')], native_libraries=[]))
    inventory = bundle/'Contents/Resources/scriptfall/resources/licenses/inventory.json'
    inventory.parent.mkdir(parents=True)
    inventory.write_text(json.dumps(candidate['dependency_inventory']))
    candidate['candidate_identity'] = candidate_identity(bundle)
    (bundle.parent/'build-metadata.json').write_text(json.dumps(candidate))
    receipt = tmp_path/'fixture-only-acceptance.json'
    receipt.write_text(json.dumps(dict(candidate, status='passed', fixture_only=True)))
    kit, manifest = source_kit(tmp_path)
    manifest.update(source_sha256=candidate['source_identity']['sha256'],
                    candidate_sha256=candidate['candidate_identity']['sha256'])
    (kit/'SOURCE_MANIFEST.json').write_text(json.dumps(manifest))
    monkeypatch.setattr(archiver, 'ROOT', root)
    monkeypatch.setattr(archiver, 'DIST', dist)
    monkeypatch.setattr('sys.argv', ['prepare_release_assets', '--lgpl-kit', str(kit), '--acceptance', str(receipt)])
    calls = []
    def fixture_ditto(command, **kwargs):
        assert command[0] == '/usr/bin/ditto'
        calls.append(command)
        Path(command[-1]).write_bytes(b'fixture ditto archive; not a macOS bundle archive')
    monkeypatch.setattr(archiver.subprocess, 'run', fixture_ditto)
    return archiver, kit, manifest, candidate, calls


def previous_delivery(dist):
    from scriptfall.version import __version__
    names = ['SHA256SUMS.txt', f'Scriptfall-macOS-{__version__}.zip',
             f'Scriptfall-{__version__}-source.zip', f'Scriptfall-{__version__}-source-files.sha256',
             f'Scriptfall-LGPL-Source-{__version__}.tar.gz',
             f'Scriptfall-LGPL-Source-{__version__}/previous.txt']
    previous = {}
    for name in names:
        path = dist/name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(('previous '+name).encode())
        previous[path] = path.read_bytes()
    return previous


@pytest.mark.parametrize('external_kind', ['file', 'directory'])
def test_delivery_rejects_external_links_even_in_unlisted_kit_contents(tmp_path, monkeypatch, external_kind):
    archiver, kit, _, _, calls = delivery_fixture(tmp_path, monkeypatch)
    previous = previous_delivery(archiver.DIST)
    outside = tmp_path / 'outside'
    outside.mkdir()
    external_file = outside / 'private.txt'
    external_file.write_text('outside the kit')
    (kit / 'extra').symlink_to(external_file if external_kind == 'file' else outside)
    with pytest.raises(ValueError, match='External source-kit link'):
        archiver.main()
    assert not calls
    assert all(path.read_bytes() == data for path, data in previous.items())


def test_delivery_keeps_internal_links_and_extra_regular_files(tmp_path, monkeypatch):
    from scriptfall.version import __version__
    archiver, kit, _, _, _ = delivery_fixture(tmp_path, monkeypatch)
    (kit / 'notes.txt').write_text('retained instructions')
    (kit / 'notes-link').symlink_to('notes.txt')
    archiver.main()
    name = f'Scriptfall-LGPL-Source-{__version__}'
    with tarfile.open(archiver.DIST / f'{name}.tar.gz') as archive:
        assert archive.extractfile(f'{name}/notes.txt').read() == b'retained instructions'
        link = archive.getmember(f'{name}/notes-link')
        assert link.issym() and link.linkname == 'notes.txt'


@pytest.mark.parametrize('reserved', ['README.md', 'LGPL_DISTRIBUTION.md', 'RELINKING.md', './README.md'])
def test_reserved_recipe_is_rejected_before_any_delivery_replacement(tmp_path, monkeypatch, reserved):
    archiver, kit, manifest, _, calls = delivery_fixture(tmp_path, monkeypatch)
    recipe = kit/reserved
    recipe.write_bytes(b'original reviewed build recipe')
    manifest['components'][0]['recipe'] = dict(path=reserved, sha256=hashlib.sha256(recipe.read_bytes()).hexdigest())
    (kit/'SOURCE_MANIFEST.json').write_text(json.dumps(manifest))
    before = {path: path.read_bytes() for path in kit.rglob('*') if path.is_file()}
    previous = previous_delivery(archiver.DIST)
    with pytest.raises(ValueError, match='Reserved rebuild recipe path for pygame-ce: .*recipes/'):
        archiver.main()
    assert not calls
    assert all(path.read_bytes() == data for path, data in before.items())
    assert all(path.read_bytes() == data for path, data in previous.items())


def test_reserved_recipe_alias_is_rejected(tmp_path):
    kit, manifest = source_kit(tmp_path)
    (kit/'README.md').write_text('recipe')
    (kit/'alias.md').symlink_to('README.md')
    manifest['components'][0]['recipe'] = dict(path='alias.md', sha256=hashlib.sha256(b'recipe').hexdigest())
    (kit/'SOURCE_MANIFEST.json').write_text(json.dumps(manifest))
    with pytest.raises(ValueError, match='Reserved rebuild recipe path for pygame-ce: alias.md'):
        validate_source_kit(kit)


def test_successful_delivery_tar_revalidates_and_source_zip_matches(tmp_path, monkeypatch):
    from scriptfall.version import __version__
    archiver, kit, _, candidate, calls = delivery_fixture(tmp_path, monkeypatch)
    before = {path: path.read_bytes() for path in kit.rglob('*') if path.is_file()}
    archiver.main()
    assert len(calls) == 1
    archive_path = archiver.DIST/f'Scriptfall-LGPL-Source-{__version__}.tar.gz'
    extracted = tmp_path/'extracted'
    with tarfile.open(archive_path) as archive:
        archive.extractall(extracted, filter='data')
    staged = extracted/f'Scriptfall-LGPL-Source-{__version__}'
    assert validate_source_kit(staged, candidate=candidate)['candidate_sha256'] == candidate['candidate_identity']['sha256']
    assert all(path.read_bytes() == data for path, data in before.items())
    with zipfile.ZipFile(archiver.DIST/f'Scriptfall-{__version__}-source.zip') as archive:
        assert len(archive.namelist()) == len(candidate['source_identity']['files'])
        for entry in candidate['source_identity']['files']:
            assert hashlib.sha256(archive.read(f'Scriptfall-{__version__}/'+entry['path'])).hexdigest() == entry['sha256']
    for line in (archiver.DIST/'SHA256SUMS.txt').read_text().splitlines():
        digest, name = line.split('  ')
        assert hashlib.sha256((archiver.DIST/name).read_bytes()).hexdigest() == digest


@pytest.mark.parametrize('changed', ['recipe', 'manifest', 'archive'])
def test_staging_mismatch_cannot_replace_previous_delivery_or_success_checksum(tmp_path, monkeypatch, changed):
    archiver, kit, _, _, calls = delivery_fixture(tmp_path, monkeypatch)
    previous = previous_delivery(archiver.DIST)
    before = {path: path.read_bytes() for path in kit.rglob('*') if path.is_file()}
    prepare = archiver.prepare_staged_kit
    def damaged_staging(staged, version):
        prepare(staged, version)
        path = staged / {'recipe': 'rebuild.md', 'manifest': 'SOURCE_MANIFEST.json',
                         'archive': 'sources/pygame-ce.tar.gz'}[changed]
        if changed == 'manifest':
            value = json.loads(path.read_text())
            value['candidate_sha256'] = 'c'*64
            path.write_text(json.dumps(value))
        else:
            path.write_bytes(b'changed after input validation')
    monkeypatch.setattr(archiver, 'prepare_staged_kit', damaged_staging)
    expected = {'recipe': 'rebuild recipe: pygame-ce', 'manifest': 'does not match candidate',
                'archive': 'archive hash mismatch: pygame-ce'}[changed]
    with pytest.raises(ValueError, match=expected):
        archiver.main()
    assert not calls
    assert all(path.read_bytes() == data for path, data in previous.items())
    assert all(path.read_bytes() == data for path, data in before.items())


def test_execution_permission_is_rechecked_before_delivery_publication(tmp_path, monkeypatch):
    from scriptfall.version import __version__
    archiver, _, _, _, _ = delivery_fixture(tmp_path, monkeypatch)
    previous = previous_delivery(archiver.DIST)
    executable = archiver.DIST/f'Scriptfall-macOS-{__version__}/Scriptfall.app/Contents/MacOS/Scriptfall'
    ditto = archiver.subprocess.run
    def changed_after_archiving(command, **kwargs):
        ditto(command, **kwargs)
        executable.chmod(0o644)
    monkeypatch.setattr(archiver.subprocess, 'run', changed_after_archiving)
    with pytest.raises(ValueError, match='entry executable is not executable'):
        archiver.main()
    assert all(path.read_bytes() == data for path, data in previous.items())
