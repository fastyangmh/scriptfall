import hashlib
import io
import json
from pathlib import Path
import tarfile
import subprocess

import pytest

from tools.collect_dependency_sources import download, recipe_bytes, git_source_archive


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


def test_git_source_archive_preserves_export_ignored_build_material(tmp_path):
    repo = tmp_path/'upstream'; repo.mkdir()
    subprocess.run(['git', 'init', '-q', str(repo)], check=True)
    (repo/'buildconfig').mkdir()
    (repo/'buildconfig/recipe.sh').write_text('echo never executed\n')
    (repo/'.gitattributes').write_text('buildconfig export-ignore\n')
    subprocess.run(['git', '-C', str(repo), 'add', '.'], check=True)
    subprocess.run(['git', '-C', str(repo), '-c', 'user.name=Fixture', '-c', 'user.email=fixture@localhost',
                    'commit', '-qm', 'isolated source fixture'], check=True)
    revision = subprocess.check_output(['git', '-C', str(repo), 'rev-parse', 'HEAD'], text=True).strip()
    target = tmp_path/'complete.tar.gz'
    git_source_archive(target, revision, str(repo))
    with tarfile.open(target) as archive:
        assert f'pygame-ce-{revision}/buildconfig/recipe.sh' in archive.getnames()


@pytest.mark.parametrize('damage', ['none', 'source', 'recipe', 'escape'])
def test_reconstruction_verifies_source_and_recipe_before_execution(tmp_path, damage):
    from tools.reconstruct_dependencies import verified_components
    kit = tmp_path/'kit'; (kit/'sources').mkdir(parents=True)
    (kit/'sources/a.tar').write_bytes(b'archive bytes')
    (kit/'recipe.sh').write_bytes(b'build instructions')
    item = dict(name='a.tar', sha256=hashlib.sha256(b'archive bytes').hexdigest(),
                recipe=dict(path='recipe.sh', sha256=hashlib.sha256(b'build instructions').hexdigest()))
    if damage == 'source': (kit/'sources/a.tar').write_bytes(b'corrupt')
    if damage == 'recipe': (kit/'recipe.sh').write_bytes(b'corrupt')
    if damage == 'escape':
        (tmp_path/'outside.sh').write_bytes(b'build instructions')
        item['recipe']['path'] = '../outside.sh'
    manifest = dict(components=[item])
    (kit/'SOURCE_MANIFEST.json').write_text(json.dumps(manifest))
    if damage == 'none': assert verified_components(kit) == manifest
    else:
        with pytest.raises(ValueError): verified_components(kit)


def test_compiled_gcem_notices_match_pinned_upstream_blobs():
    from tools.review_notice_artifact import FAMILIES
    expected = {'LICENSE.gcem.txt': '7a4a3ea2424c09fbe48d455aed1eaa94d9124835',
                'NOTICE.gcem.txt': 'bf289e4f2ceff76e10696c06732d6585faca5508'}
    for name, digest in expected.items():
        assert 'native/'+name in FAMILIES['libfluidsynth']
        data = (Path('src/scriptfall/resources/licenses/native')/name).read_bytes()
        assert hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest() == digest


@pytest.mark.parametrize('change', ['none', 'archive', 'recipe', 'reviewer', 'reference', 'pending'])
def test_native_input_review_is_bound_to_archive_and_recipe(change):
    from tools.prepare_reconstructed_release import inputs_digest, validate_review
    manifest = dict(components=[dict(component='fixture', sha256='a'*64,
                                    recipe=dict(path='recipe.sh',sha256='b'*64))])
    review = dict(schema_version=1,status='reviewed',reviewer='Fixture review',reference='fixture',
                  inputs_sha256=inputs_digest(manifest))
    if change=='pending': review['status']='pending'
    if change=='archive': manifest['components'][0]['sha256']='c'*64
    if change=='recipe': manifest['components'][0]['recipe']['sha256']='d'*64
    if change in ('reviewer','reference'): review[change]=''
    if change=='none': validate_review(manifest, review)
    else:
        with pytest.raises(ValueError,match='matching explicit review'): validate_review(manifest,review)


@pytest.mark.parametrize('digest', ['a'*64, 'b'*64, None])
def test_reconstructed_candidate_requires_installed_wheel_provenance(digest):
    from tools.prepare_reconstructed_release import validate_candidate_wheel
    metadata = dict(dependency_inventory=dict(distributions=[dict(name='pygame-ce',installed_archive_sha256=digest)]))
    if digest=='a'*64: validate_candidate_wheel(metadata,'a'*64)
    else:
        with pytest.raises(ValueError,match='reconstructed wheel'): validate_candidate_wheel(metadata,'a'*64)


@pytest.mark.parametrize('escape', ['parent', 'symlink'])
def test_reconstruction_receipt_cannot_bind_external_wheel(tmp_path, escape):
    from tools.prepare_reconstructed_release import inputs_digest, prepare

    kit = tmp_path / 'kit'
    kit.mkdir()
    manifest = {'components': []}
    (kit / 'SOURCE_MANIFEST.json').write_text(json.dumps(manifest))
    review = tmp_path / 'review.json'
    review.write_text(json.dumps(dict(schema_version=1, status='reviewed', reviewer='fixture',
        reference='test only', inputs_sha256=inputs_digest(manifest))))
    reconstruction = tmp_path / 'rebuild'
    reconstruction.mkdir()
    wheel = tmp_path / 'external.whl'
    wheel.write_bytes(b'outside')
    path = reconstruction / '..' / wheel.name
    if escape == 'symlink':
        path = reconstruction / 'alias.whl'
        path.symlink_to(wheel)
    (reconstruction / 'reconstruction.json').write_text(json.dumps(dict(
        status='passed', input_manifest=manifest, wheel=str(path),
        wheel_sha256=hashlib.sha256(wheel.read_bytes()).hexdigest())))
    with pytest.raises(ValueError, match='wheel escapes'):
        prepare(kit, reconstruction, review, tmp_path / 'unused.json')
