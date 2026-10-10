# Rebuilding with replacement dependencies

Use an Apple Silicon macOS host, Xcode Command Line Tools, uv and Python 3.13.2
for the maintained macOS build. Work from the Scriptfall project source root.
The project source archive includes `uv.lock`, release tooling, hooks and assets.
Source enumeration uses the same maintained-path policy in a Git checkout and an
export. Editable installation metadata (`*.egg-info`, `*.dist-info`) and declared
generated/cache directories do not change source identity. New and changed
maintained files still count, including files hidden only by a Git ignore rule;
Git metadata records provenance separately.

## Application build

```sh
uv sync --locked --extra dev --extra build --python 3.13.2
PYINSTALLER_CONFIG_DIR="$PWD/build/pyinstaller-cache" .venv/bin/python -m tools.build_release --platform macos
codesign --verify --deep --strict dist/Scriptfall-macOS-0.4.0/Scriptfall.app
```

The builder ad-hoc signs the app; it does not notarize or publish it. Output names
use the application version from `src/scriptfall/version.py`. The commands above
use the current version, 0.4.0. Results and signatures can differ across hosts.

Install a compatible replacement into the locked environment **after** syncing,
then build. Another locked sync can restore the original dependency wheel.

## pygame-ce

Obtain complete source and matching build material from the dependency source kit
described in [LGPL_DISTRIBUTION.md](LGPL_DISTRIBUTION.md). Use pygame's included
instructions and SDL dependencies to build an arm64 CPython 3.13-compatible wheel.
Keep component recipes under a separate path such as `recipes/`; kit-root
`README.md`, `LGPL_DISTRIBUTION.md` and `RELINKING.md` are generated delivery guides
and cannot be recipe targets.
Install it with:

```sh
uv pip install --no-deps --reinstall --python .venv/bin/python PATH_TO_WHEEL
```

Then run the application build. Keep wheel metadata compatible with the project
requirements. Replacement is performed in the build environment; the game has no
in-app dependency installer.

## Native libraries

Build replacements using the sources and recipes matching the supplied kit.
Preserve the arm64 ABI, exported symbols, library names and compatible dependency
install names. FluidSynth also requires the matching GCEM sources. Install the
replacement at the corresponding `pygame/.dylibs/` path and rebuild the app.

The maintained `tools.lgpl_rebuild_smoke` helper exercises a specific libsndfile
replacement and restores the original environment library, even on build failure.
For its marker test, unpack the kit's libsndfile 1.2.2 source under
`build/lgpl-smoke/` and apply the following isolated change:

```sh
uv pip install cmake --python .venv/bin/python
mkdir -p build/lgpl-smoke
tar -xf PATH_TO_KIT/sources/libsndfile-1.2.2.tar.xz -C build/lgpl-smoke
.venv/bin/python - <<'MODIFY'
from pathlib import Path
p = Path('build/lgpl-smoke/libsndfile-1.2.2/src/sndfile.c')
s = p.read_text()
p.write_text(s.replace('return PACKAGE_NAME "-" PACKAGE_VERSION ;',
                       'return PACKAGE_NAME "-" PACKAGE_VERSION "-scriptfall-rebuild-smoke" ;'))
MODIFY
.venv/bin/cmake -S build/lgpl-smoke/libsndfile-1.2.2 -B build/lgpl-smoke/sndfile-build -DCMAKE_POLICY_VERSION_MINIMUM=3.5 -DCMAKE_BUILD_TYPE=Release -DBUILD_SHARED_LIBS=ON -DBUILD_PROGRAMS=OFF -DBUILD_EXAMPLES=OFF -DBUILD_TESTING=OFF -DENABLE_EXTERNAL_LIBS=OFF -DENABLE_MPEG=OFF -DCMAKE_OSX_ARCHITECTURES=arm64 -DCMAKE_OSX_DEPLOYMENT_TARGET=11.0
.venv/bin/cmake --build build/lgpl-smoke/sndfile-build -j 4
PYINSTALLER_CONFIG_DIR="$PWD/build/pyinstaller-cache" .venv/bin/python -m tools.lgpl_rebuild_smoke --library build/lgpl-smoke/sndfile-build/libsndfile.1.0.37.dylib
```

The helper configures the install name, signs the replacement, invokes the normal
builder in an isolated output directory, then launches the frozen app to check the
marker and decode known PCM samples. Each run creates a fresh nonce and receipt
directory under `build/validation/lgpl-smoke-<nonce>/`; `--output-dir NEW_DIR` can
select an unused path. The host checks completion, nonce, complete candidate identity,
actual library hash, marker and PCM samples. Missing/stale results fail even if the
application exits successfully. `--probe-only --executable APP --library BUNDLED_LIBRARY`
checks an existing marked candidate and explicitly records that no rebuild or
environment restoration took place.

This smoke covers WAV decoding with optional external codecs disabled. A complete
replacement needs its matching codec dependencies and upstream build options.
Running the helper establishes results for that run only; it does not verify
other replacements. Re-sign and verify the bundle after changing Mach-O files.
Player saves and scripts remain in the external user-data directory.
