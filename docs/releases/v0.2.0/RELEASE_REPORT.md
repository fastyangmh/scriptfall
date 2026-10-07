# Scriptfall v0.2.0 stable release report

> Historical baseline record. Counts, outcomes and task-scope statements describe
> this report’s original run. Use [the current index](../../README.md) for present rules;
> prior results do not establish current native or gameplay acceptance.

**Ready for owner review, commit and tag.** Direct promotion from RC1; no RC2,
gameplay changes, balance changes, commits, tags or publishing performed.

## Exact source and version

Frozen RC1 commit and current HEAD: `c279d73848c722d1ea9fb7b335604ff9947622b3`.
The annotated `v0.2.0-rc1` tag resolves to that commit. The initial
`git diff v0.2.0-rc1..HEAD` was empty. The initial working tree contained only
the previously blocked release report; that baseline blocker is resolved.

Stable application version: **0.2.0**, authoritative in `src/scriptfall/version.py`;
refreshed editable metadata, packaged diagnostics and Info.plist agree.
Save schema remains **6** and public scripting API remains **1.0**.

Stable source is this commit plus the uncommitted release changes delivered in
the source archive. No stable commit SHA exists yet. The source-files SHA-256
manifest identifies every included file; the source ZIP checksum identifies the
exact delivered snapshot. Do not interpret the frozen RC1 SHA as a committed
stable-version tree.

Every difference is classified:

| Files | Classification |
| --- | --- |
| `src/scriptfall/version.py`, `tests/test_release.py` | Required stable-release metadata and exact-version assertion |
| README, ROADMAP, ARCHITECTURE, release notes/report, dependency audit | Documentation |
| LGPL_DISTRIBUTION, RELINKING | Documentation / packaging provenance |
| `tools/prepare_release_assets.py` | Packaging: stable archive names |
| `tools/packaged_smoke.py` | Packaging validation: ranked passive and fresh-process build preservation |
| `tools/check_docs.py` | Packaging-tool bug fix: documented validation works in a source archive without Git metadata |

No gameplay bug fixes, unexpected changes or gameplay-source changes exist.
A bounded source-validation helper fix handles archives without Git metadata;
this does not change the packaged runtime or justify RC2. Only the
version constant differs under `src/scriptfall/`; `uv.lock` is unchanged.

## Final validation

| Gate | Stable result |
| --- | --- |
| Complete pytest | **1210 collected, 1210 passed, 0 failed, 0 skipped, 0 errors** |
| Pytest wall duration | **1097.84s**, four disjoint groups covering every test file |
| Headless scenarios | **28/28**: 25 campaigns + three rank-2 movement scenarios |
| Representative build fixtures | **15/15**, unchanged; exact results match fresh frozen-RC1 runs |
| Native Cocoa classes | **5/5**: Warrior, Ranger, Mage, Rogue, Martial Artist |
| Packaged Cocoa classes | **5/5**, actual stable frozen executable |
| Clean install | Passed: empty data, title, character creation, builds/editor/clipboard/automation, dungeon, loot, save, quit |
| Fresh-process relaunch | Passed: title/Continue coverage, character, inventory, equipment, ranks, points, four-slot loadout, custom Python |
| Real schema-5 migration | Passed through a read-only source copy; original bytes unchanged |
| Packaged schema-5 migration | Passed populated legacy layout, schema 6, equipment/inventory/materials/library/challenges/settings/scripts |
| Existing schema-6 compatibility | Actual existing four-character data plus 23 representative Phase 1–5 layouts passed fresh reload |
| Script preservation | Five character scripts and one legacy script byte-identical, including Unicode/CRLF |
| API references | Canonical, repository, resource and packaged copies byte-identical |
| Examples | **42/42** matching-class public-runtime validations passed |
| Catalog regression | 84 skills × five ranks, 50 affixes and 23 Legendary powers passed |
| Markdown/local links | All current Markdown checked; historical version context preserved |
| Source distribution | Unpacked, locked dependency sync and independent native macOS build passed without Git/check-out environment |
| License/compliance | Required assets included; unchanged dependencies; corresponding LGPL sources and rebuild material prepared |
| Signing | Deep/strict verification passed; **ad-hoc signed**, **not notarized** |
| Archive hygiene/checksums | Final app/source/LGPL archives verified; no local save, database, backup, tester script, log, egg-info or cache state |

The first full-suite run had 1,208 passes and two metadata failures: README used
a bold v-prefixed version while its existing assertion expects the numeric version,
and the release assertion still expected RC1. README was aligned to the existing
assertion, and the exact-version test was promoted to 0.2.0 without weakening API
or schema assertions. All 28 focused documentation/release tests passed, then the
complete suite was rerun successfully. The source-archive check also exposed
a Git-metadata dependency in the documented Markdown validation command;
the helper now enumerates shipped Markdown without Git. Focused tests and the
Git-free archive command passed. No gameplay defect or RC2 was required.

Acceptance composes the unchanged native five-class editor/build controller with
the clean packaged dungeon harness. Class creation uses supported startup options;
level-20 native build fixtures are explicitly declared. Native Continue uses Quartz
input. Dungeon relaunch uses `--play`, the same active-character loader, in a fresh
process; title Continue is independently exercised by the native harness. These
are automated native events, not human playtests. Transient class mechanics retain
their designed reset behavior; persisted class/build state is preserved.

The clean packaged dungeon character is Mage, level 5, with
19 owned items. The final relaunch also preserves Arcane Flow rank 2,
eight remaining points and exactly four slots (three active, one passive).
Phase-layout fixtures reproduce historical layouts; they are not claimed as
archived databases from every development phase. Actual local schema-5/schema-6
data was audited through temporary copies, without modifying developer saves.

## Compliance and performance

See [dependency audit](../../compliance/v0.2.0/DEPENDENCY_AUDIT.md). pygame-ce 2.5.8, FluidSynth 2.5.7,
mpg123 1.33.7 and libsndfile 1.2.2 are unchanged from v0.1 and RC1. All 27 pygame
native libraries are byte-identical to retained RC1. Existing notices/provenance
remain applicable; the stable LGPL kit includes actual pinned sources, verbatim
licenses, exact hashes and tagged build recipes. The freshly assembled full pygame
tag archive records its own hash and the same upstream commit. Historical legal
and replacement evidence was reused without claiming a new legal review.

Fifteen observed/unobserved fixture pairs: **4.36s**, versus
RC1 **4.59s**. Short Cocoa samples (300 frames/mode, 30 warmup excluded):

| Mean | Editor closed | Editor idle | RC1 closed/idle |
| --- | ---: | ---: | ---: |
| Frame interval | 16.968 ms | 16.938 ms | 16.980 / 16.963 ms |
| Game render | 0.357 ms | 0.364 ms | 0.331 / 0.330 ms |
| Editor repaint | — | 0.870 ms | — / 0.845 ms |

No clear measured regression. Small render differences are consistent with host
variation; no optimization or tuning was performed. Sustained combat/VFX and
multi-monitor performance are outside these short measurements.

## Human testing and current limitations

The complete v0.2 feature set was not subjected to a dedicated external human playtest cycle before release. Automated, deterministic, native Cocoa and packaged acceptance validation were completed. Balance may continue to evolve based on future player feedback.

- macOS Apple Silicon release only; no Windows artifact or support claim.
- Ad-hoc signing; no Apple notarization.
- Full CJK IME preedit/candidate composition and native 3× scaling remain unverified.
- One-monitor automated acceptance; physical-keyboard comfort and multi-monitor performance lack dedicated human validation.
- Balance remains provisional. Long skill names can clip in default HUD tiles.

Known Blockers: **0**. Known High issues: **0**. No release-blocking defect was
found, so no RC2 is required. Sandbox desktop access initially prevented Cocoa
launch; the authorized desktop run passed without changing application code or
relaxing assertions. A later packaged focus rerun hit the historical Cmd+Tab
timing assertion; isolated class runs with Finder available as the alternate
desktop app passed the unchanged assertions. No additional release gates were introduced.

## Final artifacts and checksums

All artifacts are under `dist/`:

- `Scriptfall-macOS-0.2.0/Scriptfall.app`
- `Scriptfall-macOS-0.2.0.zip`
- `Scriptfall-0.2.0-source.zip`
- `Scriptfall-LGPL-Source-0.2.0.tar.gz`
- `SHA256SUMS.txt`: final SHA-256 values for all three distributed archives,
  verified against finished files after packaging.
- `Scriptfall-0.2.0-source-files.sha256`: exact per-file source snapshot manifest.

Archive checksum values live in the final sidecar so the source report does not
contain a self-referential hash of its own archive. Generated validation evidence
remains ignored locally; no logs, JSON dumps or screenshots were added to tracked
release documentation. The source archive includes original tracked starter/example
scripts, not local user scripts or runtime state.

**v0.2.0 is ready to commit/tag after owner review.** Publication remains pending.
