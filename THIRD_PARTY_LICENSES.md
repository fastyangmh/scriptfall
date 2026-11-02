# Third-party notices — macOS Apple Silicon

Scriptfall project code is MIT licensed (see LICENSE). Dependencies retain the
licenses below. This inventory describes the locked macOS build environment;
each build also records the actual installed packages in `licenses/inventory.json`.
Dependency source delivery and rebuilding are described in
[LGPL_DISTRIBUTION.md](LGPL_DISTRIBUTION.md) and [RELINKING.md](RELINKING.md).

## Redistributed runtime

| Component | Version | License / complete bundled text |
| --- | --- | --- |
| CPython | 3.13.2 | PSF and historical licenses, `licenses/PYTHON-LICENSE.txt` |
| pygame-ce | 2.5.8 | LGPL 2.1, `licenses/PYGAME-LGPL.txt`, `PYGAME-COPYRIGHT.txt` |
| SQLAlchemy | 2.1.1 | MIT, installed LICENSE under `licenses/SQLAlchemy/` |
| platformdirs | 4.12.0 | MIT, installed LICENSE under `licenses/platformdirs/` |
| typing_extensions | 4.16.0 | PSF-2.0, installed LICENSE under `licenses/typing_extensions/` |
| PyInstaller bootloader | 6.22.3 | GPL with bootloader exception, installed notices under `licenses/pyinstaller/` |

Build helpers and pytest are not listed as redistributed runtime components.
Original placeholder assets are CC0 (`scriptfall/assets/LICENSE.md`). No external
art/audio assets or font binaries are redistributed. UI prefers Arial and code
prefers Menlo, with discovered installed sans/fixed-width fallbacks.

## Native libraries actually bundled

`tools.review_notice_artifact` maps the candidate's dylib filenames to complete
notice texts and rejects unmapped libraries or missing texts. Names are ABI identifiers,
not necessarily upstream versions. Notice paths below are relative to
`Contents/Resources/scriptfall/resources/licenses/`.

| Family | License / notice file under `native/` |
| --- | --- |
| SDL2, SDL_image, SDL_mixer, SDL_ttf | zlib, `LICENSE.sdl2.txt`, `LICENSE.sdl2_image.txt`, `LICENSE.sdl2_mixer.txt`, `LICENSE.sdl2_ttf.txt` |
| FluidSynth | LGPL 2.1 or later, `LICENSE.fluidsynth.txt` |
| GCEM (headers compiled into FluidSynth) | Apache 2.0, `LICENSE.gcem.txt`, `NOTICE.gcem.txt`; revision `012ae73c6d0a2cb09ffe86475f5c6fba3926e200` |
| mpg123 | LGPL 2.1 with source exceptions, `LICENSE.mpg123.txt` |
| libsndfile | LGPL 2.1 or later, `LICENSE.sndfile.txt` |
| FLAC | BSD notices, `LICENSE.FLAC.txt` |
| FreeType | FreeType license, `LICENSE.freetype.txt` |
| HarfBuzz | MIT-style notices, `LICENSE.harfbuzz.txt` |
| Brotli | MIT, `LICENSE.brotli.txt` |
| libjpeg-turbo | BSD/IJG/zlib notices, `LICENSE.jpeg-turbo.txt`, `LICENSE.jpeg-turbo-readme.txt` |
| Ogg / Vorbis | BSD, `LICENSE.ogg-vorbis.txt` |
| Opus / opusfile | BSD and applicable notices, `LICENSE.opus.txt`, `LICENSE.opusfile.txt` |
| libpng | libpng license, `LICENSE.png.txt` |
| TIFF | libtiff license, `LICENSE.tiff.txt` |
| WavPack | BSD, `LICENSE.wavpack.txt` |
| WebP / sharpyuv | BSD, `LICENSE.webp.txt` |
| libxmp | MIT, `LICENSE.xmp.txt` |
| zlib-ng | zlib, `LICENSE.zlib-ng.txt` |

libpython is covered by CPython notices.
System frameworks and system-only bzip2 are not redistributed by pygame.

## Embedded CPython components

`licenses/python-native/inventory.json` records matching standalone CPython
20250317 aarch64 build provenance and static links: bzip2, libffi, mpdecimal,
Expat, liblzma, SQLite (public domain), OpenSSL 3 (Apache 2.0), Tcl/Tk and UUID.
Their full texts accompany that inventory. CPython core notices include mimalloc,
HACL, SipHash, dtoa, Mersenne Twister and GUS. Runtime machine-code section hashes
match the recovered full archive; complete binary hashes differ. These limits
are documented in `licenses/README.md`.

This software is based in part on the work of the Independent JPEG Group.
Portions of this software are copyright © The FreeType Project
(www.freetype.org). All rights reserved.

The builder embeds LICENSE, these notices, CREDITS, API docs, current guides and
LGPL_DISTRIBUTION.md in `Contents/Resources/scriptfall/resources/`, and copies
player-facing license/notices beside the app. Complete dependency texts are
inside the app. Exact source archives, tagged build recipes and hashes are supplied in the
separate LGPL source kit.
