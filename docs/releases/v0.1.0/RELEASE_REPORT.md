# Scriptfall 0.1.0 release preparation — 2026-09-28

> Historical record: facts and results describe v0.1 release preparation, not the current development build. Generated acceptance outputs have been removed; reproduction tools and compliance evidence remain.

Stable candidate: **0.1.0**, scripting API **1.0**, save schema **5**.
Platform: **macOS Apple Silicon only**. No gameplay changes or v0.2 work.
All requested release gates passed. **Ready to commit/tag v0.1.0.**

## Sources and rebuild evidence

The actual stable bundle contains pygame-ce 2.5.8, FluidSynth 2.5.7,
mpg123 1.33.7 and libsndfile 1.2.2. Exact sources are present in
`dist/Scriptfall-LGPL-Source-0.1.0/sources/`, with full license texts,
SHA-256 manifest, full pygame tagged checkout/recipes and FluidSynth's required
pinned GCEM source. Native source archives match all three SHA-512 values in
the exact pygame tag recipes. No Scriptfall library source changes are shipped.
See `docs/compliance/v0.1.0/v010-lgpl-source-manifest.md` and `docs/compliance/v0.1.0/v010-lgpl-bundle-probe.json`.

`RELINKING.md` gives the tested macOS build, libsndfile modification, replacement,
rebuild/sign/launch commands and the compatible pygame wheel installation route.
`tools/lgpl_rebuild_smoke.py` builds an isolated app through the existing release
command with a source-built marked libsndfile. The frozen Cocoa app reported
`libsndfile-1.2.2-scriptfall-rebuild-smoke` and decoded known WAV samples
`[0, 1000, -1000, 0]`. The build environment's original library was restored.
Optional codecs are disabled only for that smoke; the public stable bundle's
native LGPL libraries are byte-identical to accepted RC3. Evidence:
`docs/compliance/v0.1.0/v010-lgpl-rebuild-smoke.json`. No exhaustive dependency replacement matrix.

The MIT application source ZIP includes the lock, release builder, hooks,
examples, original assets and notices. A separate extraction restored the locked
environment and built/signed Scriptfall.app without Git metadata or the original
checkout environment. All 241 application/asset/notice/build inputs matched;
see `docs/compliance/v0.1.0/v010-source-rebuild.json`. Final source evidence additions do not change
those build inputs. `dist/Scriptfall-0.1.0-source-files.sha256` identifies every
archived file. The prepared source snapshot can be committed/tagged; no commit,
tag or public upload has been performed.

## Final artifact acceptance

- `docs/v010-clean-clipboard.json` (removed reproducible output): frozen Cocoa native title/Continue → F4 →
  native Python expression typing → external pbcopy/pbpaste → Save/Reload/error repair → execution,
  quit and fresh Continue; clean character creation and saved script preservation.
  This uses native events, not a repeated physical-keyboard or IME playtest.
- `docs/v010-packaged-gameplay.json` (removed reproducible output): real campaign completion, level 5,
  18 owned items, save/normal quit, fresh title and Continue in a foreign working
  directory with checkout environment removed; persisted rows unchanged.
- `docs/v010-upgrade.json` (removed reproducible output): schema-5 existing-user logical data and legacy
  database/script bytes preserved.
- `docs/v010-script-preservation.json` (removed reproducible output): all three character scripts plus the
  legacy script preserved byte-for-byte across title/Continue/editor launches.
- `docs/v010-normal-launch.json` (removed reproducible output): ordinary LaunchServices clean title launch,
  without temporary application preference changes.
- `docs/v010-artifact-inclusion.json` (removed reproducible output) and `docs/v010-notice-review.json`: stable
  version, MIT LICENSE/notices/rebuild instructions included, 28 native dylib
  filenames covered, source notice bytes equal, no fonts or user saves/scripts
  bundled, and deep/strict signature verification passed.

An initial LaunchServices clipboard-controller run produced no evidence file
and is excluded from acceptance. The direct native title/Continue controller and
ordinary LaunchServices title launch above provide the successful final evidence.
The first full-expression typing harness used an incorrect single-character undo
assumption; its corrected per-character undo is test-controller-only work.

## Public release layout

- `dist/Scriptfall-macOS-0.1.0/Scriptfall.app`
- `dist/Scriptfall-macOS-0.1.0.zip`
- `dist/Scriptfall-0.1.0-source.zip`
- `dist/Scriptfall-LGPL-Source-0.1.0.tar.gz`
- `dist/SHA256SUMS.txt`

Publish the binary, MIT application source and LGPL kit together with equivalent
access. The source ZIP supplies the release source even before a hosting service
provides an automatic archive of the eventual v0.1.0 tag. These are prepared local
assets, not evidence of a completed public upload or legal clearance.

The application is **ad-hoc signed, not notarized**. CJK IME composition and
quarantined-download Gatekeeper acceptance remain unverified. Original graphics
and audio are placeholders. Windows is unsupported in v0.1.0. These limitations
are in README/release notes and are not additional release gates in this scope.

## Final regression and decision

Command: `.venv/bin/python -m pytest -q`.
Result: **656 passed in 965.24s (0:16:05)**, recorded in
`docs/v010-stable-pytest.txt` (removed reproducible output). No failures or skips.
Remaining Blockers: **none**. Remaining High runtime issues: **none known**.
**Ready to commit/tag v0.1.0.**
