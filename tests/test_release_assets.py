"""Source-kit preflight must finish before distribution files are modified."""
import hashlib
import json

import pytest

from tools.prepare_release_assets import validate_source_kit


def source_kit(tmp_path):
    kit = tmp_path / 'kit'
    (kit / 'sources').mkdir(parents=True)
    data = b'isolated corresponding source fixture'
    (kit / 'sources/dependency.tar.gz').write_bytes(data)
    entries = [{'name': 'dependency.tar.gz', 'sha256': hashlib.sha256(data).hexdigest()}]
    (kit / 'SOURCE_MANIFEST.json').write_text(json.dumps(entries))
    return kit, entries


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
    kit, _ = source_kit(tmp_path)
    (kit / 'SOURCE_MANIFEST.json').write_text(json.dumps(invalid))
    with pytest.raises(ValueError):
        validate_source_kit(kit)


@pytest.mark.parametrize('invalid', ['missing', 'hash', 'external', 'duplicate'])
def test_source_kit_rejects_missing_changed_external_or_duplicate_archives(tmp_path, invalid):
    kit, entries = source_kit(tmp_path)
    path = kit / 'sources/dependency.tar.gz'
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
        (kit / 'SOURCE_MANIFEST.json').write_text(json.dumps(entries * 2))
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
    monkeypatch.setattr('sys.argv', ['prepare_release_assets', '--lgpl-kit', str(kit)])
    calls = []
    monkeypatch.setattr(archiver.subprocess, 'run', lambda *args, **kwargs: calls.append(args))
    with pytest.raises(ValueError, match='nonempty'):
        archiver.main()
    assert calls == []
    assert list(dist.iterdir()) == [previous]
    assert previous.read_bytes() == b'previous artifact'


def test_source_kit_rejects_empty_archive_even_with_matching_digest(tmp_path):
    kit, entries = source_kit(tmp_path)
    archive = kit/'sources/dependency.tar.gz'
    archive.write_bytes(b'')
    entries[0]['sha256'] = hashlib.sha256(b'').hexdigest()
    (kit/'SOURCE_MANIFEST.json').write_text(json.dumps(entries))
    with pytest.raises(ValueError, match='Empty source archive'):
        validate_source_kit(kit)
