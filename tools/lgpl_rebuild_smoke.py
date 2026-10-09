"""Rebuild/probe a marked libsndfile with fresh, candidate-bound receipts."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from uuid import uuid4

from tools.source_identity import candidate_identity

ROOT = Path(__file__).resolve().parents[1]
MARKER = 'libsndfile-1.2.2-scriptfall-rebuild-smoke'
LIBRARY = 'libsndfile.1.0.37.dylib'


def validate_probe(evidence, *, nonce, candidate, library):
    expected = dict(nonce=nonce, completed=True, candidate_identity=candidate,
        version=MARKER, library=str(library),
        sha256=hashlib.sha256(library.read_bytes()).hexdigest(),
        decoded_pcm=[0, 1000, -1000, 0], frozen=True, driver='cocoa')
    for key, value in expected.items():
        if evidence.get(key) != value:
            raise ValueError(f'Probe receipt mismatch: {key}')
    return evidence


CONTROLLER = r'''import ctypes as C, json, hashlib, sys, struct
from pathlib import Path
import pygame
p = Path(sys.executable).parents[1] / 'Frameworks/pygame/__dot__dylibs/libsndfile.1.0.37.dylib'
lib = C.CDLL(str(p))
lib.sf_version_string.restype = C.c_char_p
version = lib.sf_version_string().decode()
assert version == 'libsndfile-1.2.2-scriptfall-rebuild-smoke', version
class Info(C.Structure):
    _fields_ = [('frames', C.c_longlong), ('samplerate', C.c_int), ('channels', C.c_int), ('format', C.c_int), ('sections', C.c_int), ('seekable', C.c_int)]
lib.sf_open.argtypes = [C.c_char_p, C.c_int, C.POINTER(Info)]
lib.sf_open.restype = C.c_void_p
lib.sf_readf_short.argtypes = [C.c_void_p, C.POINTER(C.c_short), C.c_longlong]
lib.sf_readf_short.restype = C.c_longlong
lib.sf_close.argtypes = [C.c_void_p]
wav = Path(__file__).with_suffix('.wav')
wav.write_bytes(b'RIFF' + struct.pack('<I', 44) + b'WAVEfmt ' + struct.pack('<IHHIIHH', 16, 1, 1, 22050, 44100, 2, 16) + b'data' + struct.pack('<I4h', 8, 0, 1000, -1000, 0))
info = Info()
handle = lib.sf_open(str(wav).encode(), 0x10, C.byref(info))
assert handle
samples = (C.c_short * 4)()
assert lib.sf_readf_short(handle, samples, 4) == 4
assert list(samples) == [0, 1000, -1000, 0]
assert lib.sf_close(handle) == 0
Path(__file__).with_suffix('.json').write_text(json.dumps(dict(nonce=NONCE, completed=True, candidate_identity=CANDIDATE_IDENTITY, version=version, library=str(p), sha256=hashlib.sha256(p.read_bytes()).hexdigest(), decoded_pcm=list(samples), frozen=bool(getattr(sys, 'frozen', False)), driver=pygame.display.get_driver()), indent=2)+'\n')
def update(): pass
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--library', type=Path, required=True)
    parser.add_argument('--probe-only', action='store_true')
    parser.add_argument('--executable', type=Path, help='Existing marked candidate, for --probe-only')
    parser.add_argument('--output-dir', type=Path, help='New receipt directory (never overwritten)')
    args = parser.parse_args()
    if args.executable and not args.probe_only:
        parser.error('--executable requires --probe-only')
    nonce = uuid4().hex
    run = args.output_dir or ROOT / 'build/validation' / ('lgpl-smoke-' + nonce)
    run = run.resolve()
    run.mkdir(parents=True, exist_ok=False)
    output = run / 'rebuilt'
    executable = (args.executable.resolve() if args.executable else
        (ROOT / 'build/lgpl-smoke/rebuilt/Scriptfall.app/Contents/MacOS/Scriptfall'
         if args.probe_only else output / 'Scriptfall.app/Contents/MacOS/Scriptfall'))
    evidence = dict(status='running', nonce=nonce, probe_only=args.probe_only,
        environment_restored=False, rebuilt_with_existing_release_command=False)
    receipt = run / 'summary.json'
    receipt.write_text(json.dumps(evidence, indent=2) + '\n')
    try:
        if not args.probe_only:
            import pygame
            destination = Path(pygame.__file__).parent / '.dylibs' / LIBRARY
            with tempfile.TemporaryDirectory() as directory:
                backup = Path(directory) / destination.name
                shutil.copy2(destination, backup)
                try:
                    shutil.copy2(args.library, destination)
                    subprocess.run(['install_name_tool', '-id', '@rpath/' + destination.name, str(destination)], check=True)
                    subprocess.run(['codesign', '--force', '--sign', '-', str(destination)], check=True)
                    subprocess.run([sys.executable, str(ROOT/'tools/build_release.py'), '--platform', 'macos', '--output-dir', str(output)], check=True)
                    evidence['rebuilt_with_existing_release_command'] = True
                finally:
                    shutil.copy2(backup, destination)
                    evidence['environment_restored'] = destination.read_bytes() == backup.read_bytes()
        bundle = executable.parents[2]
        library = bundle / 'Contents/Frameworks/pygame/__dot__dylibs' / LIBRARY
        candidate = candidate_identity(bundle)
        if args.probe_only and args.library.read_bytes() != library.read_bytes():
            raise ValueError('--probe-only --library must identify the exact bundled replacement bytes')
        controller = run / 'probe.py'
        controller.write_text(f'NONCE = {nonce!r}\nCANDIDATE_IDENTITY = {candidate!r}\n' + CONTROLLER)
        with tempfile.TemporaryDirectory(prefix='scriptfall-lgpl-data-') as directory:
            result = subprocess.run([str(executable), '--training', '--auto', '--script', str(controller),
                '--user-data', directory, '--frames', '30'], capture_output=True, text=True, timeout=60)
            (run / 'stdout.txt').write_text(result.stdout)
            (run / 'stderr.txt').write_text(result.stderr)
            result.check_returncode()
        probe = json.loads(controller.with_suffix('.json').read_text())
        validate_probe(probe, nonce=nonce, candidate=candidate, library=library)
        if candidate_identity(bundle) != candidate:
            raise ValueError('Candidate changed during probe')
        evidence.update(probe, status='passed',
            scope='Modified libsndfile WAV decode; optional external codecs disabled for smoke only')
    except BaseException as error:
        evidence.update(status='failed', error=f'{type(error).__name__}: {error}')
        raise
    finally:
        receipt.write_text(json.dumps(evidence, indent=2) + '\n')
    print(receipt)


if __name__ == '__main__':
    main()
