"""Build Scriptfall with a marked libsndfile, restore the environment, then probe it.
Run after following RELINKING.md's libsndfile configure/build commands.
"""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--library', type=Path, required=True)
    parser.add_argument('--probe-only', action='store_true')
    args = parser.parse_args()
    output = ROOT / 'build/lgpl-smoke/rebuilt'
    bundle = output / 'Scriptfall.app'
    import pygame
    destination = Path(pygame.__file__).parent / '.dylibs/libsndfile.1.0.37.dylib'
    if not args.probe_only:
        with tempfile.TemporaryDirectory() as directory:
            backup = Path(directory) / destination.name
            shutil.copy2(destination, backup)
            try:
                shutil.copy2(args.library, destination)
                subprocess.run(['install_name_tool', '-id', '@rpath/' + destination.name, str(destination)], check=True)
                subprocess.run(['codesign', '--force', '--sign', '-', str(destination)], check=True)
                subprocess.run([sys.executable, str(ROOT/'tools/build_release.py'), '--platform', 'macos', '--output-dir', str(output)], check=True)
            finally:
                shutil.copy2(backup, destination)
    controller = ROOT / 'build/lgpl-smoke/probe.py'
    controller.write_text('''import ctypes as C, json, hashlib, sys, struct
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
Path(__file__).with_suffix('.json').write_text(json.dumps(dict(version=version, library=str(p), sha256=hashlib.sha256(p.read_bytes()).hexdigest(), decoded_pcm=list(samples), frozen=bool(getattr(sys, 'frozen', False)), driver=pygame.display.get_driver()), indent=2)+'\\n')
def update(): pass
''')
    with tempfile.TemporaryDirectory(prefix='scriptfall-lgpl-data-') as directory:
        subprocess.run([str(bundle/'Contents/MacOS/Scriptfall'), '--training', '--auto', '--script', str(controller), '--user-data', directory, '--frames', '30'], check=True)
    evidence = json.loads(controller.with_suffix('.json').read_text())
    assert evidence['frozen'] and evidence['driver'] == 'cocoa'
    evidence.update(environment_restored=True, rebuilt_with_existing_release_command=True,
                    scope='Modified libsndfile WAV decode; optional external codecs disabled for smoke only')
    (ROOT/'build/validation').mkdir(parents=True, exist_ok=True)
    (ROOT/'build/validation/lgpl-rebuild-smoke.json').write_text(json.dumps(evidence, indent=2)+'\n')
    print(json.dumps(evidence, indent=2))

if __name__ == '__main__':
    main()
