# Third-party notices

Versions are pinned by `uv.lock`. This document identifies dependencies; it is
not a legal opinion or a substitute for their complete license texts.

| Component | Role | Upstream license / notice |
| --- | --- | --- |
| CPython | bundled runtime | Python Software Foundation license; https://docs.python.org/3/license.html |
| pygame-ce | graphics/input/audio | LGPL 2.1; https://github.com/pygame-community/pygame-ce/blob/2.5.8/docs/LGPL.txt |
| FreeSansBold (bundled by pygame) | default font | upstream font notices require distribution review |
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

This wheel supplies no pygame-ce license file through its installed distribution
metadata, so automatic collection alone is incomplete. FreeSansBold and the native
codec/font/library notices still require distribution review and complete texts
where applicable. These are outstanding public-distribution tasks, not a claim
that the recorded inventory has cleared licensing review.

Scriptfall assets are original CC0 placeholders, with no external art or samples.
No user scripts or saves are bundled. The application has no chosen source license.
