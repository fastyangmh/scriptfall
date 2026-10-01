> Superseded release-preparation history. Current v0.1.0 evidence and decision: [RELEASE_REPORT_0.1.0.md](RELEASE_REPORT.md).

> Historical record: facts and results describe v0.1 release preparation, not the current development build. Generated acceptance outputs have been removed; reproduction tools and compliance evidence remain.

# macOS v0.1.0 release preparation — 2026-09-28

**Stable gate: not passed. Do not publish or tag v0.1.0.** Project MIT licensing
is integrated. LGPL corresponding-source provenance/delivery and successful
modified-library replacement remain the public-distribution blocker. Windows
is explicitly outside the initial release gate. No v0.2 feature was implemented.

## Baseline

Initial working tree was clean. HEAD was `813caba` (`release: prepare v0.1.0-rc3`),
authored by Austin Yang. `git show-ref --tags` found no tags: the requested
`v0.1.0-rc3` tag does not exist locally. No tag was invented or created.
Before edits, focused release/version checks passed 24 tests in 0.69s.
Authoritative game version remains `0.1.0-rc3`; scripting API remains `1.0`;
save schema remains `5`. No simulation, persistence or editor implementation changed.

## License and actual inventory

Canonical MIT LICENSE: `Copyright (c) 2026 Austin Yang`, using existing Git author
metadata. README and Python distribution metadata identify MIT; source builds
require setuptools 77+ for SPDX license metadata (locked environment uses 84).
The final internal candidate physically includes the project license, credits,
third-party notices, full dependency texts, API reference and release notes.
Copies of player-facing license/notices also accompany the app.

`docs/macos-release-preparation-notice-review.json` maps all **28 distinct dylib
names** and verifies copied notice bytes, CPython static inventory, absence of
font binaries and strict deep signature verification. Native extension paths are
recorded in `docs/macos-license-review-artifact-inclusion.json`. The inventory
covers CPython 3.13.2, pygame-ce 2.5.8, SQLAlchemy 2.1.1, platformdirs 4.12.0,
typing_extensions 4.16.0 and the PyInstaller 6.22.3 bootloader, plus SDL2/image/
mixer/ttf, FLAC, Brotli, FluidSynth, FreeType, HarfBuzz, JPEG, mpg123, Ogg/Vorbis,
Opus/opusfile, PNG, libsndfile, TIFF, WavPack, WebP/sharpyuv, libxmp and zlib-ng.
libxmp's collected notice is MIT. No bundled font licensing requirement was added.

Embedded CPython dependencies and core notices are in
`licenses/python-native/`: bzip2, libffi, mpdecimal, Expat, liblzma, SQLite,
OpenSSL 3, Tcl/Tk, UUID and CPython core notices including mimalloc/HACL.
Existing runtime machine-code section provenance matches the recovered archive;
complete runtime file hashes differ. These limits were retained, not converted
into an unsupported claim of complete source provenance.

The LGPL-covered distributed components requiring source/replacement review are:

| Component | Version evidence | Status |
| --- | --- | --- |
| pygame-ce | 2.5.8 installed/source metadata | LGPL 2.1; complete source delivery not provided |
| FluidSynth | **2.5.7 runtime probe**, matching tagged recipe | LGPL 2.1; ABI filename 3.5.6 is not upstream version |
| mpg123 | **1.33.7 binary string and tagged recipe** | LGPL 2.1/source exceptions; exact wheel provenance still needs verification |
| libsndfile | **1.2.2 runtime probe**, matching tagged recipe | LGPL 2.1; ABI filename 1.0.37 is not upstream version |

Runtime hashes/linkage are in `docs/compliance/v0.1.0/macos-lgpl-runtime-probe.json`; reviewed
upstream recipe copies and their hashes are in `docs/lgpl-provenance/`.
FluidSynth links to libsndfile and bundled codecs through rpaths. No source kit,
public source endpoint or binding written source offer accompanies this candidate.
No modified-library replacement test passed. The concrete proposed delivery set
and acceptance procedure are in **LGPL_DISTRIBUTION.md**, also included with the
app; they remain pending, not a claim of LGPL compliance. Reference: bundled
LGPL 2.1 sections 4/6 and [GNU FAQ](https://www.gnu.org/licenses/gpl-faq.en.html#LGPLStaticVsDynamic).

## Packaging and acceptance

Internal candidate, not stable:

`/Users/austin_yang/Desktop/scriptfall/dist/Scriptfall-macOS-0.1.0-rc3-license-review/Scriptfall.app`

Exact successful final build command:

```sh
PYINSTALLER_CONFIG_DIR=/private/tmp/scriptfall-pyinstaller-release-cache .venv/bin/python tools/build_release.py --platform macos --output-dir dist/Scriptfall-macOS-0.1.0-rc3-license-review
```

The default cache was outside the writable sandbox; using an isolated temporary
cache resolved that failure. The builder now accepts an isolated output directory,
embeds/copies project license and documentation, rejects stale installed game
metadata, sets numeric macOS bundle versions, records the full RC label in
`ScriptfallVersion`, and ad-hoc re-signs/verifies the finished bundle.

The environment's editable package metadata was stale at RC2; it was refreshed
using `UV_CACHE_DIR=/private/tmp/scriptfall-uv-release-cache uv pip install --python .venv/bin/python --no-build-isolation --no-deps -e .`.
The final installed and packaged metadata report normalized `0.1.0rc3`, MIT.
Numeric Apple bundle versions report `0.1.0`, while game diagnostics and
`ScriptfallVersion` retain `0.1.0-rc3`. This does not promote the game to stable.

Artifact byte comparisons verify current version, fonts and programming source,
release documentation and project license. The application contains no player
save database, legacy `player.py`, or test user-data directory. Declarative
example/starter scripts remain intentionally packaged.

| Check | Result / evidence |
| --- | --- |
| Frozen editor/clipboard | Final rebuilt RC3 candidate passed native ASCII typing, external pbcopy/pbpaste, Unicode/line endings, copy, cut/undo, Save/Run, syntax repair and focus isolation; `docs/macos-license-review-clean-install.json` (removed reproducible validation output) |
| Clean title/new/starter/clipboard/restart | Passed in final rebuilt candidate; fresh-process Continue uses `--play`, explicitly recorded |
| Full clean-install gameplay/save/relaunch | Passed in 126.18s, 20 owned items, unchanged persistent rows; `docs/macos-license-review-packaged-campaign.json` (removed reproducible validation output) (before metadata-only rebuild) |
| Existing-user upgrade | Final rebuilt candidate passed logical database state, settings, inventory/history/materials/library preservation and unchanged source legacy database; `docs/macos-license-review-upgrade.json` (removed reproducible validation output) |
| Script preservation / switching fixtures | Final rebuilt candidate preserved three character scripts plus legacy `player.py` byte-for-byte across title, Continue and editor launches; `docs/macos-license-review-script-preservation.json` (removed reproducible validation output) |
| LICENSE / notices / fonts / versions | Passed actual bundle checks; `docs/macos-license-review-artifact-inclusion.json`, notice-review JSON |
| Final stable packaged full acceptance | **Not run: stable artifact does not exist.** Required after LGPL gate and stable version/build |
| Native title → Continue UI and human workflow | Prior RC3 evidence remains in `docs/rc3-final-title-continue-clipboard.json` (removed reproducible output) and `docs/releases/v0.1.0/HUMAN_CLIPBOARD_RETEST.md`; not represented as fresh human/stable acceptance |

Initial sandbox GUI execution aborted; authorized native GUI execution succeeded.
The first clipboard re-test failed under the host's Zhuyin input source. The
existing native controller assumes Latin shortcuts; a temporary Latin input
selection then passed and restored the original Zhuyin source on exit.
`tools/macos_acceptance_latin_input.py` records that test-only setup. No editor
IME redesign was made. This is a limitation of available acceptance evidence,
not a claim that full CJK composition works or a newly diagnosed data-loss bug.
TextEdit automation is restricted by Accessibility permissions; current external
clipboard evidence uses separate OS pbcopy/pbpaste processes. Prior human
TextEdit/external-editor acceptance remains separate evidence.

## Regression

Complete test run: **656 collected, 656 passed, 0 failed, 0 skipped in
948.36s (0:15:48)**. Command: `.venv/bin/python -m pytest -q`, recorded in
`docs/macos-release-preparation-pytest.txt` (removed reproducible output).
Collection: **656 tests**, `docs/macos-release-preparation-collection.txt` (removed reproducible output).
Final focused packaging/clipboard/font checks: **54 passed in 0.92s**, zero failed
or skipped, `docs/macos-release-preparation-focused.txt` (removed reproducible output). The full run began on
the preserved runtime baseline; changes during it were release docs/build tools
and editable package metadata, not runtime/game code. Final focused checks
exercise the resulting packaging configuration. No stable tag is authorized by
these results alone.

## Signing, input, scaling and scope

`security find-identity -v -p codesigning` returned **0 valid identities**.
The application is ad-hoc signed and **not Apple-notarized**; strict deep signature
verification passes. Intended distribution is a direct download after the
remaining gate passes. Quarantined downloads may be blocked by Gatekeeper;
macOS may offer per-app Open Anyway in Privacy & Security where policy allows.
No downloaded/quarantined Gatekeeper acceptance was run. See
[Apple's current instructions](https://support.apple.com/en-us/102445).

Normal ASCII Python and Unicode clipboard input work in the tested Latin-input
native workflow. Full CJK IME composition/preedit/candidate behavior remains
unverified; the earlier Zhuyin controller failure is recorded above. Default
2× is exercised by current native acceptance. Fullscreen retains prior RC3/RC2
evidence; true native 3× remains unverified. No font binaries are bundled: UI
prefers Arial with discovered sans fallbacks, code prefers Menlo with validated
installed monospace fallbacks.

Windows is not supported or shipped in v0.1.0 and does not block this macOS gate.
README/release notes state that scope; ROADMAP uses version-based future planning
and records Windows, detached editor, Rogue, Martial Artist, additional active
skills, passives and deeper Legendary/build synergies as unimplemented candidates.
No Windows stable artifact was built.

## Decision and required remaining work

**Remaining Blocker:** verified complete LGPL corresponding-source delivery and
usable modified-library replacement acceptance for the intended macOS binary.
No known High runtime issue, data-loss, launch or save-migration blocker was found
in the tested scope. Full IME/native 3× remain documented follow-ups.

After resolving that blocker, promote the authoritative game version to `0.1.0`,
keep API `1.0` and schema `5`, rebuild, and pass the complete requested final stable
native title/Continue/editor/clipboard/gameplay/persistence/upgrade acceptance
and final regression before tagging. Release notes are accurate but deliberately
retain pending-release wording until those gates pass.

**Version changed to stable: no. Stable artifact: none. Repository ready to
commit/tag v0.1.0: no.** Expected future stable path is
`/Users/austin_yang/Desktop/scriptfall/dist/Scriptfall-macOS-0.1.0/Scriptfall.app`.
Preparation changes are available for review; no commit or tag was created.
