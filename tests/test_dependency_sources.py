import hashlib
import io
import json
from pathlib import Path
import tarfile

import pytest

from tools.collect_dependency_sources import download, recipe_bytes


def test_download_rejects_wrong_bytes_and_http(tmp_path, monkeypatch):
    target = tmp_path/'source.tar.gz'
    def fetch(command, **kwargs):
        Path(command[-1]).write_bytes(b'wrong archive')
    monkeypatch.setattr('tools.collect_dependency_sources.subprocess.run', fetch)
    with pytest.raises(ValueError, match='checksum mismatch'):
        download('https://example.invalid/source', target, 'sha256', '0'*64)
    with pytest.raises(ValueError, match='HTTPS'):
        download('http://example.invalid/source', target, 'sha256', '0'*64)


def test_recipe_is_read_not_executed_and_bound_to_upstream_blob(tmp_path):
    content = b'echo recipe only\n'
    blob = hashlib.sha1(b'blob '+str(len(content)).encode()+b'\0'+content).hexdigest()
    path = tmp_path/'source.tar'
    with tarfile.open(path, 'w') as archive:
        member = tarfile.TarInfo('root/buildconfig/build.sh'); member.size = len(content)
        archive.addfile(member, io.BytesIO(content))
    with tarfile.open(path) as archive:
        assert recipe_bytes(archive, 'buildconfig/build.sh', blob) == content
        with pytest.raises(ValueError, match='pinned Git blob'):
            recipe_bytes(archive, 'buildconfig/build.sh', '0'*40)
        with pytest.raises(ValueError, match='unique upstream recipe'):
            recipe_bytes(archive, 'missing.sh', blob)


def test_download_pins_cover_mac_recipes_with_unique_names():
    pins = json.loads(Path('tools/dependency_sources.json').read_text())
    rows = pins['downloads']
    assert len({r['name'] for r in rows}) == len(rows) == 26
    assert all(r['url'].startswith('https://') and len(r['sha512']) == 128 and len(r['recipe_blob_sha']) == 40 for r in rows)
    assert {'fluidsynth-2.5.7.tar.gz', 'libsndfile-1.2.2.tar.xz', 'mpg123-1.33.7.tar.bz2'} <= {r['name'] for r in rows}
