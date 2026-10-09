"""Source-kit preflight must finish before distribution files are modified."""
import hashlib
import json
import io
import tarfile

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
