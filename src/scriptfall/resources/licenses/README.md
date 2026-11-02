# Bundled component notice texts

These texts accompany the macOS arm64 pygame-ce 2.5.8 / CPython 3.13.2 build.
PYTHON-LICENSE.txt is the complete license supplied by the installed CPython
runtime. PYGAME-LGPL.txt and the initial native notices are from the exact
pygame-ce 2.5.8 source archive (docs/LGPL.txt and docs/licenses).

Supplemental upstream texts:

- FreeType: freetype/freetype VER-2-14-3 docs/FTL.TXT
- libjpeg-turbo: libjpeg-turbo/libjpeg-turbo 3.1.4.1 LICENSE.md and README.ijg
- libpng: pnggroup/libpng v1.6.58 LICENSE
- SDL_ttf: libsdl-org/SDL_ttf release-2.24.0 LICENSE.txt
- Brotli: google/brotli v1.2.0 LICENSE
- HarfBuzz: harfbuzz/harfbuzz 14.3.0 COPYING
- libsndfile: libsndfile/libsndfile 1.2.2 COPYING
- WavPack: dbry/WavPack 5.9.0 COPYING
- libxmp: libxmp/libxmp libxmp-4.7.2 docs/COPYING
- zlib-ng: zlib-ng/zlib-ng 2.3.3 LICENSE.md (zlib ABI 1.3.1)

All repositories above are on https://github.com/. Runtime version functions
confirmed HarfBuzz 14.3.0, libsndfile 1.2.2 and WavPack 5.9.0. Remaining versions
are identified by wheel/library names or the pygame source notice inventory;
that evidence does not establish exact transitive source provenance.

Build collection adds installed notices for SQLAlchemy, platformdirs,
typing_extensions and PyInstaller's redistributed bootloader. Development-only
build helpers are excluded. CPython's SQLite and other native extensions are built into libpython on this
host; their static dependency notices are recorded in python-native/inventory.json.

The game reads installed system fonts (Arial and Menlo on the tested host).
No system font files are copied. The unused pygame FreeSansBold is excluded by
the packaging hook, so there is no bundled font in this candidate.

License-text coverage is distinct from legal distribution clearance. Before
public release, review LGPL corresponding-source/relinking obligations for
pygame-ce, FluidSynth, mpg123 and libsndfile, verify exact native-source
provenance and applicable supplemental notices, before public distribution. Scriptfall project code is MIT licensed.
No written source offer or unsupported legal clearance is made here.
Windows redistribution requires its own actual component inventory and review.

This software is based in part on the work of the Independent JPEG Group.
Portions of this software are copyright © The FreeType Project
(www.freetype.org). All rights reserved.

Standalone CPython static dependencies: python-native/ contains bzip2, libffi,
mpdecimal, Expat, liblzma, SQLite, OpenSSL 3, Tcl/Tk and UUID notices selected
from the 20250317 aarch64 pgo+lto full archive's PYTHON.json static link records.
The installed runtime and full archive have identical __TEXT/__text machine-code
section hashes; their complete file hashes differ (metadata/symbols/signing were
not assumed identical). See python-native/inventory.json. System-only ncurses,
libedit and zlib notices and unused archive licenses are excluded.

Embedded CPython core notices (including mimalloc, SipHash, dtoa, Mersenne
Twister and GUS) are selected from CPython v3.13.2 Doc/license.rst. HACL MIT
notice is copied from that tag's Modules/_hacl/Hacl_Hash_SHA2.c header.

GCEM headers compiled by FluidSynth use revision
`012ae73c6d0a2cb09ffe86475f5c6fba3926e200`. Its Apache 2.0 license and NOTICE are
preserved in `native/LICENSE.gcem.txt` and `native/NOTICE.gcem.txt`.
