# Third-party notices

Current stable-gate artifact inventory and concrete unresolved source/relinking
delivery actions are in [STABLE_GATE_REPORT.md](STABLE_GATE_REPORT.md).
Project license decision still blocks public distribution.

Versions are pinned by `uv.lock`. This document identifies dependencies; it is
not a legal opinion or a substitute for their complete license texts.

| Component | Role | Upstream license / notice |
| --- | --- | --- |
| CPython | bundled runtime | Python Software Foundation license; https://docs.python.org/3/license.html |
| pygame-ce | graphics/input/audio | LGPL 2.1; https://github.com/pygame-community/pygame-ce/blob/2.5.8/docs/LGPL.txt |
| FreeSansBold (pygame wheel) | excluded from current app | no font files are redistributed by this candidate |
| SDL2 | pygame native dependency | zlib; https://github.com/libsdl-org/SDL/blob/SDL2/LICENSE.txt |
| SQLAlchemy | SQLite persistence | MIT; installed distribution LICENSE |
| platformdirs | platform data paths | MIT; installed distribution LICENSE |
| typing_extensions | bundled dependency support | PSF-2.0; installed distribution LICENSE |
| PyInstaller | build tool and bundled bootloader | GPL with bootloader exception; installed COPYING.txt |
| altgraph / macholib | build helpers | MIT; installed distribution LICENSE |
| packaging | build helper | Apache 2.0 or BSD 2-clause; installed license texts |
| setuptools | build tool | MIT and notices for vendored components; installed license texts |
| pyinstaller-hooks-contrib | build hooks | installed LICENSE (mixed project/hook licensing) |

Pydantic is not used. pytest is development-only. SQLite and native libraries
included by Python/pygame carry their upstream notices. Native pygame wheels can
include SDL_image, SDL_mixer, SDL_ttf, FreeType, HarfBuzz, image/audio codecs and
compression libraries; their exact inventory varies by platform. The build
copies installed license files and records native-library names for review.
Review that inventory before public distribution, especially on a new platform.

The current macOS inventory records pygame-ce 2.5.8, SQLAlchemy 2.1.1,
platformdirs 4.12.0, typing_extensions 4.16.0 and CPython 3.13.2. Build tools are
PyInstaller 6.22.3, hooks-contrib 2026.7, altgraph 0.17.5, macholib 1.16.4,
packaging 26.3 and setuptools 84.0.0. Build-tool notice collection does not mean
every build helper is imported by the running game. Exact bundled native library
names and copied notices are in `Contents/Resources/scriptfall/resources/licenses/`
inside the macOS application (`inventory.json`).

The RC1 wheel supplied no pygame-ce license file through installed distribution
metadata, so the original automatic collection was incomplete. At RC1, FreeSansBold and native codec/font/library notice texts were missing. These are outstanding public-distribution tasks, not a claim
that the recorded inventory has cleared licensing review.

Scriptfall assets are original CC0 placeholders, with no external art or samples.
No user scripts or saves are bundled. The application has no chosen source license.

## RC artifact review — 2026-09-28

The existing macOS arm64 RC1 artifact was inspected directly. Its executable
SHA-256 matches `docs/mvp10-final-artifact.json`; its copied lock matches the
checkout. `docs/rc-notice-review.json` records the actual fonts, native libraries
and collected notice paths. The pygame inventory matches the 28 distinct bundled
pygame dylib names; `libpython3.13.dylib` is also present, separately from that
inventory. FreeSansBold is present as `pygame/freesansbold.ttf`.

The collected directory has installed notices for SQLAlchemy, platformdirs,
typing_extensions and build tools, but no pygame-ce license text. No separate
FreeSansBold or native-library license texts were found in the artifact. The
bundle also lacks `PYTHON-LICENSE.txt`: the builder's optional source path
`sys.base_prefix/LICENSE.txt` does not exist in this environment. The CPython
link above identifies an upstream source; it is not a bundled license text.

These are factual collection gaps. Obtain the complete texts and applicable
notices for the exact runtime/font/native components, review them against the
actual artifact, and verify their inclusion in a subsequent build before clearing
the notice gate. This inventory review does not establish license compliance.
The project license remains unselected; public distribution remains blocked.

## Typing/readability candidate notice update

The candidate now carries complete CPython 3.13.2 runtime license text from
`lib/python3.13/LICENSE.txt` and pygame-ce 2.5.8's LGPL text. Native notice texts
cover the actual pygame dylib families: SDL2/image/mixer/ttf, FLAC, FluidSynth,
FreeType, HarfBuzz, Brotli, libjpeg-turbo (including its IJG and BSD material),
mpg123, Ogg/Vorbis, Opus/opusfile, PNG, TIFF, WavPack, WebP/sharpyuv, libxmp and
zlib-ng. Sources and review limits are recorded in the bundled
`scriptfall/resources/licenses/README.md`; artifact hashes/inventory are in
`docs/rc2-notice-review.json`.

The custom pygame packaging hook excludes unused FreeSansBold. Game/menu/HUD/
inventory text uses installed UI fonts; Python/console/API/traceback text uses
installed monospace fonts (Arial and Menlo on this macOS host). No font files
are redistributed. Windows/Linux font alternatives require native verification.

This software is based in part on the work of the Independent JPEG Group.
Portions of this software are copyright © The FreeType Project
(www.freetype.org). All rights reserved.

Only runtime dependencies and the redistributed PyInstaller bootloader's notices
are collected now; pytest and development/build helpers are excluded. The pygame FreeType link to system bzip2 does not redistribute that system
library. CPython embeds native extension dependencies statically; its SQLite and
other embedded-component notice inventory requires separate review.
The previous artifact review above remains historical evidence.

License-text collection alone does not clear public release. Review exact
transitive/static component provenance and LGPL corresponding-source/relinking
obligations before public distribution. The application license remains
unselected. No claim of complete legal clearance is made.

Standalone CPython's embedded native component texts have now also been recovered
from the matching 20250317 aarch64 full archive: bzip2, libffi, mpdecimal, Expat,
liblzma, SQLite, OpenSSL 3, Tcl/Tk and UUID. Metadata and code-section hash
comparison are in `docs/rc2-python-native-notices.json`. Additional compiled-core
notices, including mimalloc and HACL, come from CPython v3.13.2's own licensing
documentation/source. The final bundle includes them under `python-native/`.
This closes the identified license-text collection gaps for mapped components;
LGPL source/relinking and full public-distribution review remain separate gates.
