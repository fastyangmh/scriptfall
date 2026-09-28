> Superseded release-preparation history. Current v0.1.0 evidence and decision: [RELEASE_REPORT_0.1.0.md](RELEASE_REPORT_0.1.0.md).

> Current macOS-only preparation: see [MACOS_RELEASE_REPORT.md](MACOS_RELEASE_REPORT.md). MIT licensing is now integrated. LGPL source/replacement delivery still blocks stable publication; Windows is outside the v0.1.0 gate. Everything below is historical RC evidence.

> RC3 update (2026-09-28): Human packaged clipboard re-test passed. Current internal candidate is **0.1.0-rc3**, API **1.0**, schema **5**; see [RC3_REPORT.md](RC3_REPORT.md). Project licensing and LGPL source/relinking review still block public stable distribution. The RC2 audit below is historical.

# Stable release gate — 2026-09-28

**The v0.1.0 stable gate is not satisfied. The repository is not ready to tag
v0.1.0.** Audited version was **0.1.0-rc2**, API **1.0**, schema **5**. No stable
artifact, tag, commit, license selection or v0.2 feature was made.

Project license decision still blocks public distribution.

## Preservation and regression results

Initial `git status --short` was empty. HEAD was
`36f9f44817a6a292670d08f24b79055e64bc2f1a` (`release: prepare v0.1.0-rc2`).
`git tag --list` returned no tags; no RC2 tag exists. The authoritative version
is `src/scriptfall/version.py`; scripting API and migrations remain separate.

Before changing code, complete pytest passed **626 tests in 938.10s** without
failures or skips. After the font fix, focused editor/presentation/release/item
and font checks passed **143 tests in 2.13s**. The complete suite result applies
to the preserved baseline; it was not rerun after the font-only change. A final
complete suite remains required on the eventual stable candidate before its
version change/rebuild and again as requested after that change.
`docs/stable-gate-pytest.txt` records the exact command/results summary.

No persistence, migration, deterministic simulation, scripting runtime, frozen
budget guard, character script creation or package-resource code was changed.
The focused release tests include migration and script protection. Prior frozen
clean-install, upgrade and byte-preservation evidence remains in
`docs/rc2-packaged-clean-install.json`, `docs/rc2-upgrade.json` and
`docs/rc2-script-preservation.json`; those campaigns were not repeated this
session. No personal save or script was used.

## Actual macOS artifact and notices

Preserved artifact:
`dist/Scriptfall-macOS-0.1.0-rc2/Scriptfall.app`.
No build was run; this artifact does not contain the new source font fallback.

The fresh read-only audit is `docs/stable-gate-notice-review.json`. It verifies
28 distinct dylib names, the mapped notice files, checked-in notice byte equality,
CPython static inventory inclusion, absence of TTF/TTC/OTF files, and
`codesign --verify --deep --strict`. Executable SHA-256:
`d5662804dfa92cd081948c44c6617377b57c76fce6378cff985cdd954447eb80`.

The native families actually mapped are libpython, SDL2/image/mixer/ttf, FLAC,
Brotli, FluidSynth, FreeType, HarfBuzz, JPEG, mpg123, Ogg/Vorbis, Opus/opusfile,
PNG, libsndfile, TIFF, WavPack, WebP/sharpyuv, libxmp and zlib. The JSON records
each exact filename and corresponding notice path. Runtime package inventory
records pygame-ce 2.5.8, SQLAlchemy 2.1.1, platformdirs 4.12.0,
typing_extensions 4.16.0 and PyInstaller 6.22.3 bootloader notices; CPython is
3.13.2. Notice collection is not proof that every listed package is imported.

CPython also statically embeds bzip2, libffi, mpdecimal, Expat, liblzma, SQLite,
OpenSSL 3, Tcl/Tk and UUID according to the existing matching-runtime provenance
review. Their texts and embedded-core notices are present. This session checked
inventory/text inclusion, not a new source-to-binary rebuild. Existing provenance
limits in `src/scriptfall/resources/licenses/README.md` remain applicable.

`otool -L` confirms FluidSynth depends on bundled libsndfile, and libsndfile on
bundled codec libraries via `@rpath`. Separate dylibs alone do not establish a
usable modification/replacement mechanism. No replacement or relinking trial
was performed. No verified corresponding-source delivery set or written source
offer accompanies this candidate. Upstream URLs and license texts alone do not
clear that gate.

Concrete actions before intended public distribution:

1. The owner must explicitly choose a project license and add the applicable
   project notice/metadata. No license was chosen automatically.
2. Verify exact source provenance, versions, build flags and patches for
   pygame-ce, FluidSynth, mpg123, libsndfile and any additional applicable
   transitive/static components in the intended artifact. A library filename
   or compatible upstream notice version is insufficient source provenance.
3. Select and review an applicable corresponding-source delivery method.
   Prepare the exact source, patches, interface definitions and build/install
   material needed for that method; publish/deliver and test access alongside
   the binaries. No written offer or delivery method was adopted here.
4. Review application distribution terms and a usable modified-library
   replacement/relinking procedure. Test it on an isolated frozen app, including
   library paths, launch, Python/editor execution and macOS signature handling;
   supply any application/build material required by the selected approach.
5. Recheck all notices, acknowledgments and delivery material on the final
   rebuilt artifact. Repeat actual-component inventory on Windows separately.

These are unresolved review/delivery actions, not legal clearance. The bundled
LGPL text's sections 4/6 and the [GNU licensing FAQ](https://www.gnu.org/licenses/gpl-faq.en.html)
provide primary reference material for source delivery and library replacement
review. Distribution of an LGPL binary library requires review even when it is
dynamically linked. Obtain an appropriate review of the intended distribution.

## Font policy and validation

UI: Arial → Segoe UI → Helvetica → DejaVu Sans → Liberation Sans → generic
sans alias → other installed sans families → remaining readable system fonts.

Code: Menlo → Consolas → DejaVu Sans Mono → Liberation Mono → Courier New →
generic monospace alias → any installed font with fixed advances and complete
tested Python punctuation/glyph metrics. Windows does not depend on Menlo.
Unreadable files are skipped. UI visible ink remains constrained to existing
row heights. No font files were added or bundled.

`tests/test_font_fallback.py` verifies title and training/game startup with
Arial/Menlo unavailable, and with every named preferred family unavailable.
The latter exposes only unknown installed sans/fixed families. It also checks
an unreadable preferred file and rejection of a proportional code font. These
are simulations on macOS, not native Windows acceptance. A system with no
discoverable readable monospace font still receives an explicit installation
error; using pygame's default font would require the excluded font resource.

Pygame documents system font discovery/matching and its default-font fallback
in [pygame.font](https://www.pygame.org/docs/ref/font.html). This implementation
uses discovered file paths rather than relying on that excluded default.

## Native execution, playtests and limitations

The preserved RC2 frozen app was retested using a fresh disposable copy of
`tools/native_editor_acceptance.py`. Evidence is
`docs/stable-gate-packaged-editor.json` and its PNG: RC2, Cocoa, frozen execution,
ASCII/punctuation/Unicode committed input, editing, Save/Reload, execution and
syntax-error repair passed. An earlier launch reused an overwritten controller;
it is excluded from acceptance evidence. Automated native NSEvents are not
physical keyboard or IME composition testing.

Source Cocoa acceptance after the font fix is recorded separately in
`docs/stable-gate-source-editor.json` and its PNG. The preserved frozen app
remains distinct from this updated source; rebuilding and accepting the final
artifact is still necessary before a stable release.

No native Windows environment is available in this Darwin arm64 workspace.
**Windows native validation remains outstanding.** Path configuration uses
`platformdirs.user_data_path('Scriptfall', appauthor=False, roaming=False)`,
intended as `%LOCALAPPDATA%\Scriptfall\`; actual Windows filesystem/runtime
behavior has not been observed. The corrected `PLAYTEST_CHECKLIST.md` requires
RC2 clean launch/title/create/fonts/editor/punctuation/Save/Reload/error repair,
dungeon/combat/loot/equip/save/quit/relaunch/Continue/switch/settings checks,
without checkout, Python, uv or development environment dependencies.

No second human report was supplied or found. The first report's High typing
and Medium readability issues were addressed in RC2. The second intake remains
pending; no ratings/results were invented. The checklist requests severity,
reproduction and evidence, prioritizing editor/first-run/readability/data
preservation/controls/onboarding. Detached editor/classes/skills/build requests
remain explicitly deferred to v0.2 in ROADMAP.md.

ASCII Python and committed Unicode native events passed without a crash.
Full CJK IME composition, preedit/candidate UI and CJK glyph fallback remain
unverified. The editor does not draw SDL TEXTEDITING preedit. No IME system was
implemented. Default 2× packaged editor acceptance passed again (1280×800).
Prior fullscreen evidence remains `docs/rc2-fullscreen-editor.json`; true native
3× remains unverified because macOS clamps this display's requested size.
Scaling remains a follow-up absent a supported-display failure.

## Remaining severity and release decision

**Blocker:** project license unselected; LGPL corresponding-source/relinking
delivery/provenance review unresolved. These block public distribution and the
requested stable gate. No known data-loss, launch, migration or script-overwrite
bug was found in the tested scope.

**High runtime issues:** none known from the available evidence. Native Windows
acceptance is an outstanding platform gate for shipping Windows, not a fabricated
runtime defect. A rebuilt final package and final complete pytest are required
acceptance work before stable tagging. Second human playtesting is pending;
full IME and true 3× remain documented limitations/follow-ups.

`RELEASE_NOTES_0.1.0.md` is prepared around player functionality and limitations,
explicitly marked pending. Version was **not** changed to 0.1.0. Neither
`Scriptfall-macOS-0.1.0` nor `Scriptfall-Windows-0.1.0` was built. Native macOS
RC2 is validated within the scopes above; Windows is not. **Do not tag v0.1.0.**

## Exact validation commands

Run from `/Users/austin_yang/Desktop/scriptfall` unless stated otherwise:

```sh
git status --short
git tag --list
git log -1 --format='%H %s'
uname -sm
.venv/bin/python -m pytest -q
.venv/bin/python tools/review_notice_artifact.py --bundle dist/Scriptfall-macOS-0.1.0-rc2/Scriptfall.app --output docs/stable-gate-notice-review.json
otool -L dist/Scriptfall-macOS-0.1.0-rc2/Scriptfall.app/Contents/Frameworks/pygame/__dot__dylibs/libfluidsynth.3.5.6.dylib
otool -L dist/Scriptfall-macOS-0.1.0-rc2/Scriptfall.app/Contents/Frameworks/pygame/__dot__dylibs/libsndfile.1.0.37.dylib
cp tools/native_editor_acceptance.py /private/tmp/rc2-final-packaged-acceptance.py
./dist/Scriptfall-macOS-0.1.0-rc2/Scriptfall.app/Contents/MacOS/Scriptfall --training --auto --script /private/tmp/rc2-final-packaged-acceptance.py --user-data /private/tmp/rc2-versioned-packaged-data --frames 70 --no-audio
.venv/bin/python -m pytest -q tests/test_font_fallback.py tests/test_programming_ui.py tests/test_presentation.py tests/test_release.py tests/test_items.py
cp tools/native_editor_acceptance.py /private/tmp/rc2-source-acceptance.py
.venv/bin/python -m scriptfall --training --auto --script /private/tmp/rc2-source-acceptance.py --user-data /private/tmp/stable-gate-source-data --frames 70 --no-audio
git diff --check
```

The notice tool internally invokes `codesign --verify --deep --strict` on the
resolved bundle path. GUI execution used authorized sandbox escalation.
Read-only exploratory `cat`, `rg` and `sed` inspected the listed source,
reports, tools and notices. One initial `otool` path used `.dylibs` instead of
PyInstaller's `__dot__dylibs` and failed; the exact corrected commands above
provided the evidence. A sandboxed process-list query was denied and did not
affect validation. No build, source delivery, publish or tagging command ran.
