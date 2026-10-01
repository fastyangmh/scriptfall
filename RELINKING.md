# Rebuilding Scriptfall with compatible LGPL changes

Use an Apple Silicon macOS host, Xcode Command Line Tools, uv and Python 3.13.2
(the tested runtime). Extract `Scriptfall-0.4.0-source.zip`, which contains the exact local candidate snapshot. No stable tag is required for this local source snapshot. Work from the Scriptfall source root.
The source archive includes `uv.lock`, release tooling, hooks and original assets.

## Baseline application build

```sh
uv sync --locked --extra dev --extra build
PYINSTALLER_CONFIG_DIR="$PWD/build/pyinstaller-cache" .venv/bin/python tools/build_release.py --platform macos
codesign --verify --deep --strict dist/Scriptfall-macOS-0.4.0/Scriptfall.app
open dist/Scriptfall-macOS-0.4.0/Scriptfall.app
```

The builder ad-hoc signs the application. It does not notarize it. After the
locked sync, install your replacement before building; another sync can restore
the locked upstream wheel. This reproduces build inputs/commands, not a promise
of byte-identical signatures or archives across hosts.

## Tested libsndfile replacement

Place the separate LGPL kit at `dist/Scriptfall-LGPL-Source-0.4.0`.
The following commands were validated in the v0.1 release session; dependency versions remain unchanged:

```sh
uv pip install cmake --python .venv/bin/python
mkdir -p build/lgpl-smoke
tar -xf dist/Scriptfall-LGPL-Source-0.4.0/sources/libsndfile-1.2.2.tar.xz -C build/lgpl-smoke
.venv/bin/python - <<'MODIFY'
from pathlib import Path
p = Path('build/lgpl-smoke/libsndfile-1.2.2/src/sndfile.c')
s = p.read_text()
p.write_text(s.replace('return PACKAGE_NAME "-" PACKAGE_VERSION ;',
                       'return PACKAGE_NAME "-" PACKAGE_VERSION "-scriptfall-rebuild-smoke" ;'))
MODIFY
.venv/bin/cmake -S build/lgpl-smoke/libsndfile-1.2.2 -B build/lgpl-smoke/sndfile-build -DCMAKE_POLICY_VERSION_MINIMUM=3.5 -DCMAKE_BUILD_TYPE=Release -DBUILD_SHARED_LIBS=ON -DBUILD_PROGRAMS=OFF -DBUILD_EXAMPLES=OFF -DBUILD_TESTING=OFF -DENABLE_EXTERNAL_LIBS=OFF -DENABLE_MPEG=OFF -DCMAKE_OSX_ARCHITECTURES=arm64 -DCMAKE_OSX_DEPLOYMENT_TARGET=11.0
.venv/bin/cmake --build build/lgpl-smoke/sndfile-build -j 4
PYINSTALLER_CONFIG_DIR="$PWD/build/pyinstaller-cache" .venv/bin/python tools/lgpl_rebuild_smoke.py --library build/lgpl-smoke/sndfile-build/libsndfile.1.0.37.dylib
open build/lgpl-smoke/rebuilt/Scriptfall.app
```

The helper saves the original environment library, installs the replacement at
`pygame/.dylibs/libsndfile.1.0.37.dylib`, sets its `@rpath` install name, ad-hoc
signs it, and invokes the existing release builder with `--output-dir`. It then
restores the original environment library even if the build fails. The rebuilt
app retains the replacement. A frozen native launch calls the replacement's
version function and decodes a known WAV through its public API. Evidence:
`docs/compliance/v0.1.0/v010-lgpl-rebuild-smoke.json`. The version marker proves changed source is
running; packaged library SHA-256 identifies its exact bytes.

Optional external codecs are disabled only for this WAV-focused smoke. This is
not a full-featured codec replacement. For a replacement retaining compressed
format support, build matching codec dependencies and use upstream CMake options
and recipes in the complete pygame tag archive. Preserve the original arm64 ABI,
exported symbols, library names and compatible dependency install names. The
stable application keeps its original full-featured libraries.

## pygame-ce and the other included libraries

`pygame-ce-2.5.8-full-tag.tar.gz` contains the complete pygame source, headers,
setup/meson configuration and tagged macOS dependency recipes. A technically
capable user can modify this source, build an arm64 CPython 3.13-compatible wheel
using its upstream build instructions and compatible SDL development libraries,
then install that wheel into Scriptfall's build environment. Install the wheel
with `uv pip install --no-deps --reinstall --python .venv/bin/python PATH_TO_WHEEL`
and run the baseline application build above. The installer was tested with the
original 2.5.8 wheel; a modified pygame source build was not part of the single
replacement smoke. Keep wheel metadata compatible with the project requirements.
There is no in-app pygame replacement mechanism.

For FluidSynth/mpg123, use their included CMake/configure build files and the
matching pygame tagged recipes. Extract GCEM into FluidSynth's `gcem/` directory
before building FluidSynth. Install a compatible arm64 library into the matching
`pygame/.dylibs/` path in the build environment, with matching load names and
resolved dependencies, then rebuild. Those replacements were not exhaustively
tested. No changes to Scriptfall gameplay are necessary.

If a rebuilt bundle is subsequently edited, sign changed Mach-O files and the
app again with an ad-hoc identity (`codesign --force --sign -`), then verify it.
The helper and release builder perform those exact signing steps. Launch normally
with `open`; packaged saves/scripts remain in the external user-data directory.
MIT Scriptfall source permits rebuilding/debugging the application. This document
records tested engineering evidence and does not assert legal clearance.
