# Scriptfall v0.3.0 final repository cleanup

## Baseline and preserved work

Frozen behavioral reference and starting HEAD both resolve to
`9d35695fc1138e86d7133582afa2eebbd9c0c227` (`v0.3.0-rc1`). The annotated tag
object is `49ba4d95dcd945ae9d552fbbd4e46012220b5659`.
The starting tree contained nine staged stable-release files and existing
unstaged economy-document/test moves and two obsolete test-wrapper deletions.
Initial status, staged/unstaged patches and content hashes were captured under
ignored `build/cleanup/`. No stable work was discarded; no commit/tag was made.

Stable work comprises the 0.3.0 version, release notes/report, packaging metadata,
README and LGPL delivery/relinking version updates. Cleanup changes are separate:
documentation, tools, test naming, generated audit removal and proven unused UI
symbols. There is no gameplay, balance, public scripting or migration change.

## Inventory and decisions

The complete starting tracked-file inventory is classified file by file in
ignored `build/cleanup/tracked-file-inventory.csv`; every changed candidate path
is classified in `build/cleanup/diff-audit.csv`. Categories follow the twelve
requested runtime/documentation/release/compliance/compatibility/test/tooling/
unique-history/generated/obsolete/dead/duplicate classes. Metrics count the
starting tracked index and final present, nonignored release-source candidate;
new/moved files await staging, so the unchanged Git index alone is not the final
source inventory.

| Metric | Before | Cleaned candidate |
| --- | ---: | ---: |
| Release-source files | 462 | 433 |
| Python files | 239 | 228 |
| Production Python LOC | 11,640 | 11,637 |
| Tool files | 74 | 64 |
| Test modules | 27 | 27 |
| Test Python LOC | 8,114 | 8,114 |
| Files under docs | 50 | 31 |
| Maintained examples | 42 | 42 |

Nine tracked JSON outputs were removed: seven old notice-review records,
`macos-license-review-artifact-inclusion.json` and `v010-archive-layout.json`.
Their pass/fail results are summarized in stable release records; the maintained
notice audit regenerates current bundle evidence. Tracked RC1 generated outputs
and tracked validation screenshots were already zero at the start; zero were
removed in this pass. Untracked ignored historical evidence was left alone.

The six v0.3 phase/RC reports and old input audit were superseded by permanent
gameplay/controls/architecture docs and the stable release report. Current
ECONOMY moved to `docs/gameplay/ECONOMY.md`. Empty v0.2 playtest report/checklist
and redundant v0.2 RC1 report were removed. Long RC2/RC3 and detached-window
milestone reports were condensed into `docs/history/EDITOR_INPUT.md` and
`PROGRAMMING_WINDOW.md`, preserving root causes, input-source/font findings,
fallback rationale and physical-display validation limits. The actual human
clipboard retest, v0.2 balance investigation and reversible input-source helper
remain. Original full reports remain in Git history.

Eleven obsolete/redundant tools were removed: the phase2/phase3/phase4 test
aggregators, old economy Cocoa/frozen controllers, phase2 Cocoa/frozen wrappers,
and phase3 Cocoa/controller/frozen/scenario tools. The later integrated validators
cover their service, Potion, enhancement, Set threshold/removal and reload paths.
Fifteen unique phase/RC validators were renamed to permanent product names;
`tools/README.md` maps all maintained entry points. Script stress, Set measurements,
natural campaigns, controls, clean-install economy and real stable-save upgrade
logic were retained. The catalog validator now approaches the Blacksmith through
ordinary public movement before salvage/apply; its obsolete remote fixture had
correctly been rejected by the current service guard. The release archiver takes a reviewed `--lgpl-kit` instead
of depending on an old local v0.2 kit. Reproducible font/editor/LGPL probes now
write under ignored build validation. The native content harness uses current
B for Build instead of the obsolete F6 binding.

Production changes remove only unused `Interact` imports in Forge/services and
the unused `GAMEPLAY_ACTIONS` constant. All other runtime AST nodes equal RC1,
apart from the stable version. No private helper was proven dead; zero removed.
Type-only imports, public exports, dynamic registries and historical migrations
remain. Embedded fallback is reachable on native-window creation failure and
has a regression test. All 115 raster/audio assets are manifest-referenced;
zero assets and zero dependencies were removed, and the lock is unchanged.

`test_phase2.py` became `test_economy_transactions.py`. All 1,386 test identities
match RC1 after that filename substitution: no test was deleted or consolidated.
Milestone docstrings/comments were replaced with feature terminology; migration,
determinism, licensing and non-obvious native input comments remain. No stale
TODO/FIXME/HACK or phase/RC1 identifiers remain in current source/tests/tools.

All 42 examples remain. Starter and complete policies have distinct documented
educational purposes. `build_strategy.py` and `loot_filter.py` are supported
helpers; `scripts/player.py` remains the legacy compatibility strategy. Developer
saves and local egg-info were preserved, remain ignored and are excluded from
release archives. Both API-reference copies remain canonical and unchanged.
Current guides match version 0.3.0, schema 9, API 1.0, five classes/Sets, Gold,
Potion, +5 enhancement, town services, named controls and Programming Window.

## Final layout

- Root: current README, architecture, art direction, scripting/API guides,
  roadmap, build inputs and required license/distribution/relinking documents.
- `docs/`: authoritative controls/gameplay, stable v0.1/v0.2/v0.3 release records,
  five unique history files and required source/runtime/rebuild provenance.
  No tracked development or generated-evidence directory remains.
- `scripts/examples/`: 42 examples and progression/starter/helper documentation.
- `tests/`: 27 permanent feature modules, including economy transactions.
- `tools/`: 63 Python tools/hooks and the maintained validation guide.

## Validation and disposition

| Gate | Final result |
| --- | --- |
| Complete single-process pytest | **1,386 collected, 1,386 passed, 0 failed, 0 skipped, 0 errors; 1,871.39 seconds** |
| Test coverage preservation | All 1,386 RC1 test identities preserved after one module rename; zero removed |
| Headless behavior | **43/43**: 25 campaigns, 3 movement parity, 10 natural economy/service, 5 integrated Set flows |
| RC1 deterministic equality | All 43 gameplay results, 15 build fixture results/observations and 84 ranked-skill audits equal fresh RC1 runs; only wall-clock measurements excluded |
| Examples/API/docs | **42/42** public-runtime examples; both API references match the generator and RC1; 136 documentation snippets; all local Markdown links pass |
| Transactions and persistence | **233/233** focused tests passed in **30.86 seconds**; atomic Blacksmith/Merchant rollback and supported schema 5–9 coverage preserved |
| Historical save upgrades | Actual v0.2 schema-5/schema-6 fixtures migrate to 9; frozen real schema-6 upgrade preserves owned rows and script bytes |
| Native Cocoa/editor | Source and frozen five-class content/editor checks passed under confirmed ABC; final windowed/fullscreen controls, Merchant, Blacksmith, dummy, Programming Window and Set/economy/save-reload checks passed |
| Frozen clean installs | **5/5** classes: dungeon rewards, Potion purchase, Blacksmith +1, save and fresh relaunch; script bytes and owned rows preserved |
| Script reliability | **5/5** quiet higher-tier Warrior deadline repeats, **35.58–36.48 seconds**; **100/100** reloads and **20/20** town/dungeon/death/save transitions; unchanged 0.1-second deadline |
| Catalog and reusable measurements | 50 affixes and 23 Legendary powers round-trip; 23 save layouts, six build-fixture replays and +0/+3/+5 weapon measurements pass |
| Compliance | 51 protected license/provenance files retain initial bytes; 28 native-library notice mappings and deep strict signing pass; six source archives verify and four pinned upstream recipes match |
| Package hygiene | Current guides/API/licenses and 42 scripts match source; no local saves/DBs/backups/logs/screenshots/egg-info/ordinary generated validation output |

Artifacts are regenerated under `dist/`: `Scriptfall-macOS-0.3.0.zip`,
`Scriptfall-0.3.0-source.zip`, `Scriptfall-LGPL-Source-0.3.0.tar.gz`, and
`SHA256SUMS.txt`. The app is `Scriptfall-macOS-0.3.0/Scriptfall.app`.
The sidecar is authoritative for fresh SHA-256 values; a source archive cannot
contain its own final checksum. Six unmodified corresponding-source inputs were
reconstructed because no prior distribution was present. The full pygame tar
container has a fresh hash and the same pinned upstream commit; all five upstream
release archives match the historical hashes. Legal provenance is retained rather
than treated as ordinary generated test evidence.

Known Blockers: **0**. Known High issues: **0**. The existing wall-clock deadline
contention risk remains **Medium**. Physical-keyboard human playtesting, full IME
composition and physical multi-monitor acceptance remain deferred; automated ABC
acceptance now resolves the previous stable editor automation gate. Balance and
ad-hoc signing/notarization scope are unchanged. No gameplay feature or v0.4 work
was introduced.

Final archives passed CRC/integrity, exact-source and SHA-256 verification:
2,258 binary ZIP entries, 433 exact source files and 59 LGPL kit entries with
all six component hashes verified. An app extracted with `ditto` into an isolated
ignored directory passed strict signing/notices, fullscreen controls,
Set/economy/save-load and five-class ABC editor/content acceptance. Its extra
windowed check initially failed a fixed-frame movement assertion: the trace
contained key-down/up followed by focus loss in the same SDL batch, clearing held
movement before a tick. The unchanged archive passed the isolated windowed retry;
both attempts are retained under `build/cleanup/`. This is recorded as native
harness timing evidence, not a zero-failure claim for the initial ZIP batch.
No production code, expectation or package bytes were changed for the retry.

The cleaned **v0.3.0 is technically ready for review, commit and tag**. No commit
or tag has been made.
