# Current source review process and evidence

2026-10-07, Asia/Tokyo. Baseline `e5791ee78af0ac3529e35f058201548f84d30f3b`.

The requested outcome was a detailed repository and game review, including minor
findings, followed by a comprehensive consolidated assessment. The work produced
the [final report](REPORT.md), [120 individual records](FINDINGS.md), machine-readable
`FINDINGS.json`, compact `EVIDENCE.json` and an
[individual reconciliation of the earlier 88 findings](BASELINE_RECONCILIATION.md).
No production game code, balance data, save or historical review was changed.
The documentation index adds the new current assessment.

## Scope and method

Repository discovery found 172 Python files under `src`, 69 under `tests`, 54 under
`scripts` and 105 under `tools`. This was a subsystem-oriented review, not a claim
of line-by-line inspection of all 400 files. Directly inspected current catalogs,
control flow, persistence, presentation, documentation and test/tool contracts,
then used complete-suite execution and focused experiments to check conclusions.

The existing historical review describes `7631d7b`; subsequent maintenance and
follow-up repairs are already present at HEAD. Historical receipts were treated
as attributed observations, never as current reproductions. The initial working
tree was clean. Findings were recorded individually during successive passes:
first 20 technical and 53 design records, then UI/documentation findings, with a
final audit-matrix limitation and evidence/path reconciliation bringing the total
to 120. No minor record was discarded during consolidation.

## Individual review passes

| Pass | Material inspected or exercised | Findings recorded and outcome |
| --- | --- | --- |
| Baseline and scope | Git history/status, README, contributor/architecture/roadmap rules, documentation index, original findings and both follow-ups | Preserve prior reports; distinguish repaired and open issues; use repository review destination |
| Engine and script boundary | Simulation snapshots, command handling, runtime/API, targeting/actions, navigation, batching, training, limits and editor lifecycle | Shared authoritative/detached contracts; trusted Python boundary; callback and integration concerns |
| Persistence and economy | Application capture/save, database/repository/mappers, migration contracts, item identity, transaction rollback, presets, crafting and services | Repairs retained; remaining history growth/retry timing; fresh XP durability fixture |
| Classes and progression | Nine-class definitions, all skill/passive catalogs, ranks/points, attributes, Talents, Paragon, tiers and Trials | Choice-space counts, rank/tier/XP pacing, finite endpoints and access prerequisites |
| Combat mechanics | Damage/armor/resistance, cooldown/resource rules, evade, DoT, Knight, Barbarian, Assassin, summons and ordinary attacks | Exact rules and class-specific tradeoffs; balance hypotheses qualified |
| Items and rewards | Bases, affixes, loot tables, powers, both Sets/class, enhancement, reroll, extraction, potions, Gold and merchant stock | Level/power ceiling, Set dilution/duplicates, currency/consumable incentives and protection scope |
| World and replay | Themes/generation, monsters/AI/elite roles, boss phases, objectives/interactions, mutators, events and topology | Encounter breadth, objective payoff, capped rewards, chamber boundaries and navigation readability |
| Player interface | Game draw/input/panels, Build and items, services, settings/remaps, display/font paths, editor/windows, assets/audio and title | Measured Build overflow, town collisions, overlay composition, wrong exit/remap hints and inspection/accessibility opportunities |
| Runnable examples | Maintained full bot and preserved legacy script, templates/example browser, runner and terminal-state diagnostic | Legacy bot reproducibly stalls on unused seals after complete exploration and boss death |
| Validation and release | Whole suite, documentation/reference/control/example checks, audits, CI/release workflow, packaging/provenance records | Clean current source result; representative audit limits; native/frozen acceptance unverified |
| Consolidation | Each record reviewed for evidence/status; source paths checked; original 88 IDs reconciled individually | Final assessment includes complete 120-record index; historical records remain untouched |

## Fresh checks

| Check | Result | What it establishes |
| --- | --- | --- |
| `python -m tools.run_tests --workers 1` | 4,996 passed; 0 failures/errors/skips; 137.36s; each collected test executed once | Clean source regression baseline on this Mac; no retry or timeout relaxation |
| `python tools/check_docs.py` before adding reports | 86 Markdown files; two API copies; 51 examples; 367 Python snippets; notices passed | Existing links/anchors/reference/copy/syntax correspondence |
| `python -m tools.controls_docs --check` | Passed | Canonical/generated control correspondence |
| `python -m tools.sync_examples --check` | 51 examples passed | Canonical/package example correspondence |
| `python -m tools.catalog_audit` | 50 affixes and 33 powers passed | Declared persistence/crafting/reference scenarios |
| `python -m tools.build_audit` | 15 initialized fixtures and 130 skill/passive entries at ten ranks passed; 1.95s fixture time | Exact observed fixture replay/rank legality; initialized builds represent five classes |
| `python -m tools.save_layouts` | 23 current-schema representative layouts passed | Declared original-five-class layouts, not every current subsystem combination |
| Offscreen source probes | Nine starter scenes and Summon Guard draw passed | Current asset/presentation path with actual Mac font selection and dummy SDL |
| XP crash-boundary experiment | Live/reopened XP both 20; pending false | Successful tick-save durability after database-only abrupt close |
| Boss loot fixture | 2,000 equipment outcomes/class, nine classes; seed 20261007; item level 40 | All class Legendary eligibility; category output, not campaign acquisition time |
| Legacy runner | Failed completion at 18,000 ticks, seed 5 Warrior | Preserved legacy bot cannot complete this current Seal Breaker run |
| Separate legacy terminal diagnostic | Exploration complete; boss dead; no live enemies; three unused seals; empty runtime error | Objective work, rather than crash or combat failure, explains the stall |

All commands used the repository `.venv/bin/python`. Raw tests are retained under
`build/validation/current-review/full-tests/`; probe JSON, screenshots and scripts
are under `build/validation/current-review/`. The compact tracked `EVIDENCE.json`
contains counts, exact outcomes, scope limits and SHA-256 values for local artifacts.
Raw receipts, screenshots and temporary saves remain ignored as CONTRIBUTING
requires. They are useful in this workspace but are not promised as package assets.

## Specific experiments and their limits

The Build-width experiment measures every class catalog entry at rank ten against
232 available pixels using the selected Mac UI font. Ice Lance measured 239 pixels.
The Barbarian screenshot exercises the actual detail view and shows vertical fact/
tag overlap and compressed next-rank rows. Town images show service-label collisions.
These are observations of actual rendered geometry, not a human readability score.

The objective experiment places a locked exit in interaction range with a completed
boss flag and three unfinished seals. It returns the incorrect boss-only prompt.
The remap experiment accepts J for focus-minions while source rendering still uses
literal G/H. The display experiment computes a 480x270 canvas inside a 320x200
window, producing negative origin (-80,-35) and cropped content.

The retention experiment processes 1,000 unique monster IDs with a zero-drop loot
table and clears ground/schedule state, then observes 1,000 deduplication IDs. Source
search found no prune/reset of this set. It establishes unbounded per-kill retention,
not measured process exhaustion or a claimed immediate crash.

Loot sampling starts a fresh seeded RNG per class, uses the boss **equipment**
table with item level fixed at 40 and counts 2,000 outcomes. It does not simulate
travel, kills, complete-run rewards, build acquisition or time to a chosen Set.
The two legacy executions are separately labeled: the first is the failing public
runner result; the second is a diagnostic reproduction exposing terminal state,
not a passing retry. The full suite was executed once without a passing retry.

During source navigation, several guessed filenames were absent; they were resolved
using `rg --files` and actual modules. Those reads were not validation passes.
Evidence paths in the final findings were checked against the workspace, and
inline Skills/HUD references were corrected to their actual `draw` methods.

## Unperformed checks

The actual environment was macOS 26.6.2 arm64, CPython 3.13.2, pygame-ce 2.5.8,
SDL 2.32.10, SQLAlchemy 2.1.1 and pytest 9.1.1. Unlike earlier repair sessions,
this was not Linux. Native Mac capability does not mean native acceptance was
performed: dummy SDL/offscreen rendering does not exercise physical input,
Cocoa window routing, clipboard or IME composition/candidate placement.

No human playthrough/fun study, new frozen artifact, signing/install/relink test,
remote workflow result, real audio listening session, default-parallel equivalence
study or production p95/p99 save-latency measurement was performed. Prior F27
campaign results and prior release measurements remain explicitly historical.
New balance claims require the acquisition-aware matched study and visible first
session described in the [assessment](REPORT.md).

## Final report checks

Post-write `tools/check_docs.py` passed all 90 Markdown files, two API copies,
51 examples and 367 Python snippets. Documentation/release regressions passed
41 tests in 1.49 seconds. Structured-record checks confirmed all 120 records have
the requested fields, appear in the detailed log and final index, cite existing
paths, and preserve individual reconciliation of all 88 earlier IDs.
`git diff --check` passed. These validate review artifacts and retain the game
assessment scope above. Results are also recorded in `EVIDENCE.json`.

The deliverable consists of four Markdown reports and two JSON records under this
folder, plus a current-assessment link in `docs/README.md`. Production code and
historical reports remain unchanged. No commit, external publication or message
to another person was made.
