# Scriptfall v0.4.0-rc1 preparation report

**RC1 is technically ready for the user’s manual commit/tag**, with the residual
Medium/Low risks below. Final regression and frozen/extracted-ZIP acceptance pass. This is a release candidate, not a stable promotion.

Dedicated human playtesting of the complete v0.4 feature set was deferred. RC validation is based on automated, deterministic, headless, native macOS and frozen-package acceptance. Balance remains provisional.

## Candidate and build correspondence

Started 2026-10-01 at clean HEAD
`af36a3c31048033a261942fabe50b4224885b1c0`, with no staged or unstaged changes.
The candidate is HEAD **plus the actual unstaged RC changes**: authoritative
version and its release assertion; README/current progression/monster labels;
current architecture/roadmap/skill/Set/class version references;
LGPL delivery/rebuild instructions; release builder's current notes selection and pre-signing cache exclusion;
and the two new RC documents. No gameplay, API, save migration, dependency,
asset, example or execution-budget changes. No unrelated starting changes.

Application/source version is **0.4.0-rc1**, preserving the earlier RC convention.
Editable distribution metadata normalizes this to **0.4.0rc1** (PEP 440).
Schema remains **11**; scripting API remains **1.0**. Apple numeric bundle
versions are **0.4.0**, with `ScriptfallVersion=0.4.0-rc1`.

The fresh native build is `dist/Scriptfall-macOS-0.4.0-rc1/Scriptfall.app`.
`source-snapshot.json` and `build-metadata.json` beside the app record HEAD,
working changes, every build-time source hash, locked Python/platform, command
and lock digest. The build snapshot manifest SHA-256 is
`578e5a91fb4ac77dfc7080863b98d07b6e3ccbe06ba816936d1e1bdc72dae267`.
The executable SHA-256 is
`e337a7de5a943b911c9fc0de0e0e2c02dece8c35b3f925fa14acaf73a968a2a8`.
Only this unbundled report is completed after the final build. Final source
delivery includes the completed report and records all final source bytes separately.

## Evidence map

At the start, every hash in Phase 4's source manifest matched this checkout.
After RC edits, gameplay/host/editor, API/controls, assets, examples and lock
inputs still match. Historical reports retain their original development labels.
Generated receipts, failures and comparisons are in `build/validation/rc1/`.
Counts are per family; overlapping pytest, replays, setup and native observations
are not summed into an aggregate scenario count.

| Check | Identity / configuration | Result / RC applicability |
| --- | --- | --- |
| Progression/content limits | Phase 4 source manifest; unchanged production configuration | Level 40, normal tiers 1–10, Trials 1–15; monster/item maxima 66/67; reused |
| Highest-Trial/density | Phase 4 legal level-40 four-slot source-57 +5 builds, seed 123, both themes | 22/22 density cases plus two legal Stormforged Trial-15 clears; reused |
| Initialized progression/services | Phase 4, level-40 tier-8/9/10 fixtures; separately granted service resources | 15 campaigns + five item-52 service/save/history flows; reused |
| Natural progression/economy | Phase 4 production-policy fresh three-run samples and copied developed Ranger | Fresh characters reach 15; developed level-20 Ranger reaches 40 via tiers 7/8/10; reused, not natural 1→40 proof |
| Encounter/query contracts | Phase 4 20 tier-3 encounters + two fixed Set cases; four fog-safe fixtures | All pass with deterministic comparisons; reused |
| Economy/soak/performance | Phase 4 unchanged formulas; 20-iteration services soak; source/frozen 300-frame probes | 15 clears/five explicit forced deaths, 1,808.55 simulation seconds; exact saves/scripts and earned-reward transactions; reused |
| Source Cocoa | Phase 4 source manifest, ABC, one display, windowed scale 2, audio off | 5/5 classes and town/Set services; host/editor code unchanged; reused |
| Frozen RC acceptance | Fresh RC executable above; isolated saves/foreign directories, ABC, same display configuration | 5/5 classes, both themes, Trial 15, loadouts/mechanics, save/quit/fresh-process Continue; rerun |
| Shared editor | Frozen Warrior only; native NSEvents/Quartz and external clipboard | Open/focus, typing, clipboard, Save/Reload, syntax recovery, focus isolation, close/reopen; rerun once |
| Compatibility | Real schema-8 backup, real stable schema-9 copy, actual Phase-3-produced schema-11 copy | Named fields, IDs/rolls/builds/economy/history/settings/scripts preserved; schema 9/11 also frozen; rerun |
| Historical/rich compatibility and rollback | Phase 4 three actual phase-source initialized rich saves plus three ordinary copies; retained pytest migration/transaction coverage | Rich rank-5/+5/Set/library/Potion fields and failed-save rollback remain applicable; reused plus final tests |
| Dependency/resources | RC package compared with Phase 4 package and notices | Exact dependency/native/license inventory and canonical packaged docs match; rerun |
| Final pytest | Current RC working snapshot after final builder change | 1,512/1,512; zero failed/skipped/errors; 1,564.95s; rerun |
| Final maintained headless | RC source, unchanged maintained fixture/script policies; one orchestration | 25 campaigns + three mobility + ten natural economy/service + five accelerated Set flows: 43/43; exact Phase 4 results |
| Deterministic builds/examples | RC source, established fixed fixtures and matching-class public runtime | 15/15 fixtures; 84 skills × five ranks; 42/42 examples; exact Phase 4 results |
| Final docs | RC source and packaged canonical copies | 45 Markdown files, two generated API references, 136 snippets, 42 syntax/API examples, controls and notices: pass |
| Extracted final ZIP | Exact final app/distribution file bytes, symlinks and modes; foreign directory with checkout environment removed | Deep strict signature, clean create/title/Continue, real stable upgrade and actual RC1/schema-11/API-1.0 diagnostics: pass |

## Compatibility and native observations

Real stable data is only read or copied. Its original SHA-256 remains
`2f1eb0c9288a846c3bed4ad78ee41940cdcb582d1db1341a27070ad97dec8d5e`.
The schema-8 backup audit also passes. Stable schema 9→11 and existing v0.4
schema 11→11 copies preserve all original named fields except the permitted
last-played timestamp through title, play and fresh-process title launches.
All four real custom scripts retain bytes; original database/scripts are unchanged.
The frozen older schema-6 upgrade and five independent character scripts plus
one legacy CRLF/Unicode script also pass. Historical schema-2–11 and economy
rollback assertions remain in the final pytest collection. No new migration,
backward conversion, XP reconstruction or active-dungeon resume.

Frozen class setup uses the maintained `--new --class` creation path, then actual
Quartz Return at Continue. High-end scenes declare level 40 and completion
history through Trial 14; room repositioning and HP-zero cleanup are fixtures,
not legal clear or natural progression claims. The inherited `phase2_fixture`
receipt label still says level 20; the actual input and asserted
`progression_fixture.level` are 40. Four abbreviated class controllers
retain the maintained content/encounter/density assertions and declared dummy
proximity; the full shared editor workflow is covered once on Warrior.
Native town/Set acceptance passes sale, enhancement, Potion purchase, thresholds
and removal, focus and restart persistence using declared fixture resources.
Screenshots show MAX/Trial-15/loadouts; dense labels still overlap.

Actual input source: `com.apple.keylayout.ABC`, measured and unchanged. Host:
Apple M4 Pro / 14 logical CPUs, macOS 26.6.2 arm64, Python 3.13.2. One display;
Cocoa 960×540, scale 2/logical 480×270, no audio; editor 800×500.
These are automated/AI observations, not physical-keyboard, IME or human tests.

## Failures, retries and remaining risk

- Initial sandboxed frozen launch returned nonzero with empty stderr; desktop
  retry passed. Exact launch cause is unconfirmed, consistent with retained
  Phase 1–4 launch observations, not classified as a scripting deadline.
- Initial abbreviated Ranger run and one diagnostic retry produced no acceptance
  receipt: the abbreviated harness omitted the base training-dummy proximity
  fixture. Restoring that declared setup makes all four abbreviated classes pass.
  This is a harness setup/stall, not proof of a harmless focus root cause.
- The copied-save runner first lacked its import path; its corrected-path retry
  passes. Initial uv cache access and source-download sandbox denials are retained
  in task output; local editable reinstall and permitted downloads then succeeded.
- Phase 1's historical focus assertion/pass retry remains unresolved. Phase 2
  launch retries and Phase 3 scene-budget/stage harness fixes remain in their
  reports. Phase 3 also had a genuine Mage tier-2 runtime deadline failure;
  isolated retries and Phase 4's two exact 24,361-tick/4,061-callback repeats pass
  without establishing its root cause. No budget/assertion is widened or removed.
- Initial complete RC pytest collected 1,512: **1,511 passed / one failed**,
  zero skips/errors, **1,552.12 seconds**. Ranger seed-123 three-run progression
  hit a real 0.1-second scripting deadline: incomplete at 45,000 ticks, level 14,
  tiers 1/2/3, with the character still alive. The gate correctly stopped.
  Bounded RC and actual Phase-4-HEAD probes then both pass: **19,531 ticks**,
  level 15, tiers 1/2/3 and **3,256 callbacks**, exact matching events. Maximum
  callback wall/CPU time is 42.85/42.20 ms for RC and 41.26/41.25 ms for HEAD.
  Passing probes do not establish the initial deadline's cause or fix it.
  The ensuing quiet run was interrupted after **295 passes**, zero observed
  failures/skips/errors, **306.81 seconds**, when package cache exclusion was
  found to require a builder change. It is not credited as a complete pass.
  The final complete run after that packaging fix and fresh native acceptance
  passes **1,512/1,512 in 1,564.95 seconds**, zero failures/skips/errors.
  Collected IDs are identical to Phase 4: no additions, removals or new skips.
  The only intentional test expectation change is the application version label;
  fixed gameplay expectations remain unchanged.
- A strict whole-distribution hygiene audit found copied example `__pycache__`
  directories in the first package. The builder now removes generated caches
  before its final signature. The first signed app is preserved separately at
  `dist/Scriptfall-macOS-0.4.0-rc1-initial/`; it was not edited in place. A fresh
  final build passes whole-distribution hygiene and native acceptance is rerun
  against its new executable identity. Initial package results are retained but
  do not substitute for final acceptance. No example source was removed.
- No RC frozen deadline failure was observed. Syntax-error recovery is an
  intentional editor test, distinct from deadline, launch and harness failures.

| Severity | Residual issue |
| --- | --- |
| Blocker / High | None known after all completed final gates |
| Medium | Historical and initial RC isolated wall-clock deadline causes remain unconfirmed; automation requires explicit reload/run after a deadline |
| Medium | Balance, natural 1→40 pacing and long-term enhancement/Potion funding remain provisional |
| Medium | Long-session memory is unmeasured; Phase 4 short soak has small RSS growth with history/allocator contributions unisolated |
| Low | Dense label overlap and warning readability; native evidence covers one display/window/input configuration |

## Distribution and final gate

Locked Python 3.13.2; pygame-ce 2.5.8, SQLAlchemy 2.1.1, platformdirs 4.12.0,
typing_extensions 4.16.0 and PyInstaller 6.22.3. Build inputs also record
pyinstaller-hooks-contrib 2026.7, setuptools 84.0.0 and packaging 26.3;
pytest is 9.1.1 and SQLite 3.47.1. Full installed versions are in build metadata. Lock SHA-256 remains
`ba5b38d896bf350d01b66f96726d8cbf84273b94240d5418281c6f5931d20a2e`.
All 28 native-library notices and CPython static provenance match Phase 4;
all 95 frozen native-library/extension file paths match byte for byte.
Canonical/API/control/current release docs, assets/content definitions and intended
example/template scripts are included. Developer saves/private scripts/databases,
backups/logs/caches and general validation evidence are excluded from the app.
Build-source correspondence metadata is intentionally included beside the app.

Deep strict signature verification passes; signature is **ad-hoc**, not Apple
notarization. Intended scope remains macOS Apple Silicon; no Windows work.
The missing old source kit was reconstructed using the existing pinned inputs:
FluidSynth 2.5.7, mpg123 1.33.7, libsndfile 1.2.2, pinned GCEM and pygame-ce 2.5.8.
All five recorded upstream archive SHA-256 values match. The complete pygame tag
at `c8200a9eaa530f884a0a4c3384cefc48006e58be` is reconstructed with all **783 blobs**
verified against its retained Git tree; its new archive-container digest is
recorded in `SOURCE_MANIFEST.json`. Recipes, verbatim notices and source/rebuild
instructions are included. Existing replacement/provenance evidence is reused;
no unrelated licensing project or legal-clearance claim.

Final assets:

- `dist/Scriptfall-macOS-0.4.0-rc1/Scriptfall.app`
- `dist/Scriptfall-macOS-0.4.0-rc1.zip`
- `dist/Scriptfall-0.4.0-rc1-source.zip`
- `dist/Scriptfall-LGPL-Source-0.4.0-rc1.tar.gz`
- `dist/Scriptfall-0.4.0-rc1-source-files.sha256` and `dist/SHA256SUMS.txt`

The tested macOS ZIP SHA-256 is
`18270620f6d2a71bcb09dc1107ca97c8ab2e65012be330cd92bf5059b8bf42c7`.
The LGPL source archive SHA-256 is
`6f6bad11f95a83ced7d324927aeb1704d4e7afd107dd474f22cb7f65b7feb7de`.
The source ZIP includes this completed report; its checksum is in the external
checksum manifest to avoid a self-referential archive digest. Source ZIP members
are checked against both the current working-tree files and the per-file source
manifest. All build-time files match the delivered source except this report’s
post-build completion. The tested binary ZIP and LGPL archive remain unchanged.

Representative real stable and current saves, older migration paths, complete
transaction rollback tests and custom script bytes pass. Frozen acceptance covers
five unique classes, with the shared editor workflow once; source acceptance is
reused from Phase 4. Archive-container/launch checks and deterministic replays
are not counted as additional unique class/headless scenarios. No further natural
1→40 campaign, long soak, rebalance or human balance claim.

Final working state: HEAD plus **13 modified tracked files and two new requested
RC documents**, all unstaged; no unrelated starting work or staged changes.
The only demonstrated product-delivery fix is pre-signing package cache removal.
All original failed/interrupted runs and retries remain in ignored receipts.

**Ready for manual RC1 commit/tag, with explicit provisional balance and unresolved
Medium risks.** This is not human-validated stable readiness. No staging, commit,
tag, push, publication, stable promotion or new development phase. Work stops at
RC1 preparation.
