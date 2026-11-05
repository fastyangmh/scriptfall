"""Bind explicitly reviewed native inputs to a freshly rebuilt, exercised candidate.

The review record is separate from execution: unknown or changed inputs fail.
This never changes the retained original kit or marks its old candidate reviewed.
"""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys

from tools.reconstruct_dependencies import verified_components
from tools.prepare_release_assets import copy_source_kit, validate_source_kit
from tools.source_identity import validate_candidate

ROOT = Path(__file__).resolve().parents[1]


def inputs_digest(manifest):
    return hashlib.sha256(json.dumps(manifest['components'], sort_keys=True,
                                    separators=(',', ':')).encode()).hexdigest()


def validate_review(manifest, review):
    if (review.get('schema_version') != 1 or review.get('status') != 'reviewed' or not review.get('reviewer')
            or not review.get('reference') or review.get('inputs_sha256') != inputs_digest(manifest)):
        raise ValueError('Native source inputs have no matching explicit review')


def validate_candidate_wheel(metadata, digest):
    pygame = next((d for d in metadata['dependency_inventory']['distributions']
                   if d['name'].lower()=='pygame-ce'), None)
    if not digest or pygame is None or pygame.get('installed_archive_sha256') != digest:
        raise ValueError('Candidate was not built with the reconstructed wheel')


def prepare(kit, reconstruction, review_path, acceptance):
    from scriptfall.version import __version__
    manifest = verified_components(kit)
    review = json.loads(review_path.read_text())
    validate_review(manifest, review)
    rebuilt = json.loads((reconstruction/'reconstruction.json').read_text())
    if rebuilt.get('status') != 'passed' or rebuilt.get('input_manifest') != manifest:
        raise ValueError('Reconstruction does not prove these source inputs')
    wheel = Path(rebuilt['wheel']).resolve()
    if not wheel.is_relative_to(reconstruction.resolve()):
        raise ValueError('Rebuilt wheel escapes reconstruction directory')
    if hashlib.sha256(wheel.read_bytes()).hexdigest() != rebuilt['wheel_sha256']:
        raise ValueError('Rebuilt wheel changed')
    bundle = reconstruction/'candidate/Scriptfall.app'
    receipt = json.loads(acceptance.read_text())
    metadata = validate_candidate(bundle, root=ROOT, receipt=receipt)
    validate_candidate_wheel(metadata, rebuilt['wheel_sha256'])
    destination = ROOT/'dist'/f'Scriptfall-macOS-{__version__}'
    if destination.exists(): raise FileExistsError(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    reviewed = reconstruction/'reviewed-source-kit'
    copy_source_kit(kit, reviewed)
    manifest.update(source_sha256=metadata['source_identity']['sha256'],
        candidate_sha256=metadata['candidate_identity']['sha256'],
        content_review=dict(status='reviewed', reviewer=review['reviewer'],
                            reference=review['reference']))
    (reviewed/'SOURCE_MANIFEST.json').write_text(json.dumps(manifest,indent=2)+'\n')
    (reviewed/'REVIEW_REQUIRED.md').unlink(missing_ok=True)
    shutil.copy2(review_path, reviewed/'REVIEW_RECORD.json')
    shutil.copy2(ROOT/'docs/NATIVE_SOURCE_REVIEW.md', reviewed/'SOURCE_REVIEW.md')
    for name in ('recipe-original.sh','recipe-adapted.sh','reconstruction.json'):
        shutil.copy2(reconstruction/name, reviewed/name)
    validate_source_kit(reviewed, candidate=metadata)
    shutil.copytree(bundle.parent, destination, symlinks=True)
    subprocess.run([sys.executable,'-m','tools.prepare_release_assets','--lgpl-kit',str(reviewed),
                    '--acceptance',str(acceptance)],cwd=ROOT,check=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--kit', type=Path, required=True)
    p.add_argument('--reconstruction', type=Path, required=True)
    p.add_argument('--review', type=Path, required=True)
    p.add_argument('--acceptance', type=Path, required=True)
    a=p.parse_args()
    prepare(a.kit.resolve(),a.reconstruction.resolve(),a.review.resolve(),a.acceptance.resolve())


if __name__=='__main__': main()
