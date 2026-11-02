"""Read-only notice/font inventory for the actual macOS artifact."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

FAMILIES = {
    'libpython': ['PYTHON-LICENSE.txt'],
    'libSDL2-': ['native/LICENSE.sdl2.txt'],
    'libSDL2_image': ['native/LICENSE.sdl2_image.txt'],
    'libSDL2_mixer': ['native/LICENSE.sdl2_mixer.txt'],
    'libSDL2_ttf': ['native/LICENSE.sdl2_ttf.txt'],
    'libFLAC': ['native/LICENSE.FLAC.txt'],
    'libbrotli': ['native/LICENSE.brotli.txt'],
    'libfluidsynth': ['native/LICENSE.fluidsynth.txt', 'native/LICENSE.gcem.txt', 'native/NOTICE.gcem.txt'],
    'libfreetype': ['native/LICENSE.freetype.txt'],
    'libharfbuzz': ['native/LICENSE.harfbuzz.txt'],
    'libjpeg': ['native/LICENSE.jpeg-turbo.txt', 'native/LICENSE.jpeg-turbo-readme.txt'],
    'libmpg123': ['native/LICENSE.mpg123.txt'],
    'libogg': ['native/LICENSE.ogg-vorbis.txt'],
    'libvorbis': ['native/LICENSE.ogg-vorbis.txt'],
    'libopusfile': ['native/LICENSE.opusfile.txt'],
    'libopus.': ['native/LICENSE.opus.txt'],
    'libpng': ['native/LICENSE.png.txt'],
    'libsndfile': ['native/LICENSE.sndfile.txt'],
    'libtiff': ['native/LICENSE.tiff.txt'],
    'libwavpack': ['native/LICENSE.wavpack.txt'],
    'libwebp': ['native/LICENSE.webp.txt'],
    'libsharpyuv': ['native/LICENSE.webp.txt'],
    'libxmp': ['native/LICENSE.xmp.txt'],
    'libz.': ['native/LICENSE.zlib-ng.txt'],
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bundle', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    bundle = args.bundle.resolve()
    notices = bundle / 'Contents/Resources/scriptfall/resources/licenses'
    source = Path('src/scriptfall/resources/licenses')
    libraries = sorted({p.name for p in bundle.rglob('*.dylib')})
    mapping = {}
    for name in libraries:
        matching = [paths for prefix, paths in FAMILIES.items() if name.startswith(prefix)]
        assert len(matching) == 1, (name, matching)
        mapping[name] = matching[0]
        for path in matching[0]: assert (notices / path).is_file(), path
    copied = {}
    for path in source.rglob('*'):
        if path.is_file():
            relative = path.relative_to(source)
            assert (notices / relative).read_bytes() == path.read_bytes(), relative
            copied[str(relative)] = hashlib.sha256(path.read_bytes()).hexdigest()
    assert (notices / 'PYGAME-LGPL.txt').is_file()
    assert (notices / 'PYGAME-COPYRIGHT.txt').is_file()
    fonts = [str(p.relative_to(bundle)) for p in bundle.rglob('*') if p.suffix.lower() in ('.ttf', '.ttc', '.otf')]
    assert not fonts, fonts
    signed = subprocess.run(['codesign', '--verify', '--deep', '--strict', str(bundle)], capture_output=True, text=True)
    assert signed.returncode == 0, signed.stderr
    executable = bundle / 'Contents/MacOS/Scriptfall'
    output = {'bundle': str(bundle), 'native_library_count': len(libraries), 'native_notice_mapping': mapping,
        'bundled_fonts': fonts, 'notice_source_hashes_match': True, 'notice_sha256': copied,
        'cpython_static_inventory': json.loads((notices / 'python-native/inventory.json').read_text()),
        'codesign_deep_strict_passed': True, 'executable_sha256': hashlib.sha256(executable.read_bytes()).hexdigest(),
        'project_license_selected': (bundle / 'Contents/Resources/scriptfall/resources/LICENSE').is_file(), 'mapped_license_text_coverage_passed': True,
        'legal_clearance_claimed': False,
        'source_delivery_record': 'LGPL_DISTRIBUTION.md (source kit and rebuild evidence are reviewed separately)'}
    args.output.write_text(json.dumps(output, indent=2) + '\n')


if __name__ == '__main__':
    main()
