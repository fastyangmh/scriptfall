# Maintained validation tools

Run modules from the repository root with the locked `.venv/bin/python`.
The legacy `forge_smoke` and `release_soak` drivers use file entry points:
`python tools/forge_smoke.py` and `python tools/release_soak.py --output …`.
Generated results belong under ignored `build/validation/` or `build/cleanup/`.
Native controllers are trusted host acceptance scripts, not public scripting APIs.

| Purpose | Entry points |
| --- | --- |
| Complete tests | `python -m pytest -q`; `python -m tools.run_tests` provides isolated groups |
| Public scripting and docs | `tools.check_docs`, `tools.controls_docs --check`, `tools.validate_examples` |
| Deterministic builds and skills | `tools.build_audit` (15 original-five-class build fixtures; its `rank_audit` helper covers all current classes), `tools.strategy_measurements`, `tools.build_measurements`, `tools.starter_measurements` |
| 56 release headless flows | `tools.campaigns` (25), `tools.mobility_parity` (3), `tools.natural_economy_campaigns` (10), `tools.set_economy_scenarios` (18) |
| Initialized high-level progression | `tools.progression_scenarios` (15 level-40 campaigns and five service/save flows; not natural 1→40) |
| F19 skill/build synergy | `tools.f19_measurements --output build/validation/batch-f19/<fresh>.json` (135 initialized encounters and exact replays, 81 legal budgets, 27 three-repeat timing cases; sustained enemies use declared ×10 HP fixtures; refuses existing output) |
| F18 archetype measurements | `tools.f18_measurements --output build/validation/batch-f18/measurements.json` (51 initialized encounters and exact replays, eight performance cases, 288 natural maps; fresh output required) |
| Monster/encounter variety | `tools.encounter_scenarios` (20 initialized tier-3 fixtures: five classes, two themes, two layout seeds; `--set --output …` runs two additional fixed Stormforged fixtures) |
| Boss counterplay | `tools.boss_measurements --output …` (36 isolated duels: bare rank-one level-40 starters at tier 10/Trial 15, paired legal defensive builds, .3/.6-second blast reactions); `--complete --output …` runs 12 complete lower/higher/Trial-15 density fixtures with scalar Boss telemetry. Refuses an existing output; no natural progression or human-acceptance claim. |
| Bounded density/Trials | `tools.density_scenarios --output …` (22 current cases, 12 paired baseline via archived source; `--set` runs two additional legal Trial-15 Set fixtures); `tools.density_soak --output …` (8 save/editor/runtime iterations by default; `--iterations 20 --services` adds earned-reward buy/enhance/sell between runs) |
| Dense native performance | `tools.native_density_performance --output …` (four 300-frame public-runtime probes; add `--executable …` for frozen); `tools.density_queries --output …` (four fog-limited observation fixtures) |
| Native density/Trials | `tools.programming_acceptance --controller tools/native_density_controller.py --fixture-level 40 --completed-trial-fixture 14` (add `--executable …` for frozen; declared history and two four-enemy rooms per class) |
| Economy and Set facts | `tools.economy_scenarios`, `tools.enhancement_scenarios`, `tools.set_measurements`, `tools.enhancement_measurements`, `tools.economy_soak` |
| C3 item distributions and prospective enhancement | `tools.item_value_measurements --output build/validation/batch-c3/<fresh-name>.json` (80 base/rarity categories, three selected seeds, all Set pieces, +0/+1/+3/+5 facts and every step cost; refuses existing receipts) |
| F1.1 presets | `tools.preset_scenarios --baseline <isolated-F1-HEAD-gameplay.json> --output build/validation/batch-f1-1/scenarios.json` (20 zero/save-only fixtures, ten allocated save-only comparisons and ten five-class A→B→A training scenarios) |
| F1 attributes | `tools.attribute_measurements --baseline <isolated-HEAD-gameplay.json> --output build/validation/batch-f1/measurements.json` (20 exact zero-allocation comparisons, ten same-build allocated training profiles); `tools.historical_save_fixture` is an isolated-test helper, not a player-save editor |
| Saves and migrations | `tools.economy_migrations`, `tools.save_audit`, `tools.save_layouts` (23 original-five-class representative layouts), `tools.build_migration_smoke`, `tools.catalog_audit` |
| Script stress | `tools.script_reload_stress`, `tools.script_runtime_transitions`, `tools.release_soak` |
| Callback observation profiling | `tools.observation_profile --output build/validation/batch-b1/profile` (sequential timing, snapshot counts and separate instrumented probes; disables existing reuse only in a diagnostic process) |
| Native controls | `tools.controls_acceptance` (source or `--executable`; optional `--fullscreen`) |
| Native Set/economy loop | `tools.set_economy_cocoa`; `tools.set_economy_packaged --executable …` |
| Five-class editor/content | `tools.programming_acceptance --controller tools/native_content_controller.py` (add `--executable …` for frozen validation) |
| Native encounter/editor acceptance | `tools.programming_acceptance --controller tools/native_encounter_controller.py` (two isolated theme rooms per class, initialized level 20; add `--executable …` for the final package) |
| Clean frozen economy/relaunch | `tools.clean_install_economy --executable … --class warrior --output …` (repeat for all nine current classes; verify controller coverage) |
| Frozen upgrades/scripts | `tools.stable_save_upgrade`, `tools.release_upgrade`, `tools.script_preservation_smoke` (`--executable … --output …`) |
| Packaging/compliance | `tools.build_release --platform macos`; `tools.review_notice_artifact --bundle … --output …`; `tools.prepare_release_assets --lgpl-kit …` |

The remaining native/editor/clipboard, forge, mobility, rendering, performance,
font and visual probes exercise distinct host paths. Asset generation and the
PyInstaller hook remain build inputs. `balance_report` and `build_fixtures` supply
shared deterministic setup; reports measure facts without tuning gameplay.

`python -m tools.run_tests --workers 14` runs every collected test in separate
pytest processes, with independent temporary directories and pytest caches.
The default and CI use one worker to avoid worker contention in callback wall-clock
checks. Parallel execution is opt-in; record the worker count when comparing results.
Shard IDs travel through UTF-8 JSON files, avoiding OS command-line length limits.
Use `--timings previous-full.xml` to balance
groups using a previous JUnit receipt; this never filters the collection.
Known campaign/replay pairs stay in the same worker so they share the first
immutable result; the replay still runs a fresh simulation and runtime.
Use `--output build/validation/parallel-tests` to choose the receipt directory.
The merged `full.xml` and `summary.json` verify every collected case was reported
exactly once. Missing, duplicate, failed, errored or skipped cases fail the command.
Script execution budgets and simulation tick counts remain unchanged.

Use ABC/U.S. for focused native editor automation and record the input source.
The historical reversible helper is `tools/macos_acceptance_latin_input.py`;
import it only for an explicitly requested input-source switch. It restores the
original source at exit. Acceptance runners do not change OS settings.
The accepted scripting deadline remains 0.1 seconds; run timing-sensitive sanity
repetitions without other heavy validation. Native checks use temporary user data.

`tools.save_audit SAVE.db …` audits historical schemas 5 through the current
schema using temporary database copies. It compares original fields by column
name (forward migrations can reorder columns), validates restored builds and
integrity, and checks original database/script hashes. It never saves to the
supplied paths. `tools.build_migration_smoke` retains the specialized schema-5
starter-allocation checks and derives its target from the current schema.

Campaign receipts distinguish fresh three-run samples from initialized builds
and record the tiers reached. Density receipts include damage dealt/received
and observed net resource decreases per tick; the latter can undercount gross
spending when regeneration occurs in the same tick.
`tools.density_scenarios --lower --output …` adds five explicitly initialized
level-20, tier-3 samples using the same legal four-slot builds and measurement
fields. Their retained XP is measured across level-ups; high-end capped fixtures
retain zero XP. This mode does not change the maintained 22-case default matrix.

Release archives require a reviewed corresponding-source kit with `sources/`
and `SOURCE_MANIFEST.json`; packaging verifies every source hash. Obtain the
unchanged upstream inputs and exact pygame tag from the retained provenance
manifest and recipes. The full-tag archive container can differ on reconstruction;
record its new hash and the exact pinned commit. Do not commit generated archives
or validation output, and do not commit/tag as part of running these tools.

Native content acceptance accepts `--fixture-level 40` with the maintained content
controller to validate the development cap and unlocked tiers. Saves are isolated;
these are declared initialized fixtures. `tools/build_release` validates sprites
and audio inside the asset directory and includes current progression rules and
v0.4 release notes. Guides, contributing instructions and historical reports keep
their repository directory structure inside the bundle and beside the app.
Convenient root copies and historical release-note aliases have adjusted links;
the builder validates all staged Markdown links. Candidate builds use CPython
3.13.2 on Apple Silicon to match retained runtime provenance; the manual GitHub Actions workflow creates a
macOS candidate, without publication or native interaction acceptance.

Visual/forge probes default to `build/validation/visual-smoke/`,
`build/validation/elite-gallery.png` and `build/validation/forge-smoke/`.
Initialized progression and encounters write `build/validation/progression/` and
`build/validation/encounters/`; use explicit outputs to distinguish runs.
`check_docs` checks maintained tool path literals against ordinary `docs/` output
and verifies physical documentation hygiene. API and controls generators remain
intentional documentation producers. Current-guide schema claims and example
counts are checked against the authoritative migration and example catalogs;
dated release and review records retain their original numbers.

Historical frozen-upgrade tools require the existing local version tags as read-only
source inputs. `release_upgrade` produces schema 5 with the actual v0.1 writer;
`stable_save_upgrade` produces schema 6 with the v0.2 writer. Their receipts record
the peeled source commit. These are declared generated fixtures, not owned saves.

Death measurements in campaigns, balance, density and encounter reports use the
simulation EventBuffer lifetime count, surviving eviction of the 512 detailed
facts. Counts reset on load/restart; historical reports that relied on missing
`player_died` events cannot establish zero deaths and are not retroactively fixed.
Campaign failures include bounded world/run/pending-command/action context and a
source digest. Runtime execution-limit diagnostics retain callback and traceback
coordinates, budgets and elapsed time without complete player script contents.
Keep original receipts and at most one separately labelled retry for investigation;
a passing retry does not establish the cause. Snapshot cost remains a hypothesis.

### Bounded session and save-cost probe

`python -m tools.session_save_profile --output build/validation/batch-b2/new-probe`
creates isolated current-schema fixtures, runs 40 accelerated lifecycle cycles
and measures 20 warm saves each at 0/100/1,000 history rows with 24 fixed seeded
items. SQL/cProfile instrumentation is separate from timing; lifecycle fixtures
are initialized, not natural progression. It refuses existing database fixtures.
See `docs/releases/v0.4.0/STABILIZATION_B2_REPORT.md` for boundaries and results.

F3 controlled measurements: `python -m tools.f3_measurements` writes only to
`build/validation/batch-f3/` and compares an archived HEAD receipt at
`head-zero-combat.json`. It measures 15 fixed combat dictionaries, five classes
with zero/durability/resource profiles at tier 10 and one legal Trial-15 XP sample.
These are initialized fixtures, not natural progression or native certification.
Focused `pytest tests/test_paragon.py` is a fast feature check; it is not the full
suite. The complete maintained test command remains `tools.run_tests`, followed by
all four headless-flow tools, examples, save layouts, build audit and docs checks.

F5.2 optional encounter facts: `python -m tools.f5_2_measurements` runs twelve
initialized six-class public-runtime room fights and 1,000 completion reward samples.
It uses temporary scripts, no player saves, unchanged runtime budgets, and refuses
an existing output receipt. Default output: `build/validation/batch-f5-2/measurements.json`.

### Maintained example resources

`python -m tools.sync_examples` generates the bundled catalog, allowlisted example
texts and two supported helpers from canonical `scripts/` material. Use
`python -m tools.sync_examples --check` after edits; native build configuration
checks correspondence before packaging. `tools.validate_examples` uses the same
catalog and checks correspondence before public-runtime validation. Source and
frozen apps use `resource_path`, without browsing the workspace or importing
examples to enumerate them. Focused `pytest tests/test_example_browser.py` checks
browser/document/resource behavior; the full suite is still `tools.run_tests`.

F9: `python -m tools.f9_measurements --output build/validation/f9-new/measurements.json`
refuses existing evidence. It uses actual disposable Application creation for
level-one attack/starter policies on preselected seeds 123/7/42, then two declared
initialized level-20/tier-3/no-gear rank-three builds with matching allocations.
It records capped and eligible Fury, damage/deaths/outcomes, active seconds,
rejections and callback/simulation timings without changing runtime budgets.

F10: `python -m tools.f10_measurements --output build/validation/f10-new/measurements.json`
uses disposable databases, real new Assassin defaults, fixed seeds 123/7/42,
attack and legal-mark starter policies, and two initialized level-20 builds.
All outcomes and mark/resource/damage/rejection/runtime evidence are retained;
these fixtures do not establish natural progression or native acceptance.

F11: `python -m tools.f11_measurements --output build/validation/batch-f11/new.json`
refuses existing evidence. It runs twelve fixed 12-second initialized comparisons
(four classes × no dedicated power/Power 1/Power 2), then requires exact replay.
Identical level/rank/allocation/Paragon/ring-roll/seed/encounter inputs isolate the
power. Damage and resource/Guard/Mark/minion/order facts are measurements, not
natural progression or native/frozen certification.


F12: `python -m tools.f12_measurements --output build/validation/batch-f12/new.json`
refuses existing evidence and requires exact replay of 36 initialized 12-second
comparisons (four classes × no power/each F11 power × 0/2/4 Set pieces). Four Rare
armor bases/rolls/modifiers remain identical across each class, so only membership
changes between thresholds. It records damage, resource, minion, Guard, Berserk,
Mark, cooldown-refund and outcome facts; it is not natural progression acceptance.
The headless Set/economy driver enumerates the current 18-Set catalog; the old
43→47 flow total described its nine-Set baseline and is not a newly measured
current total. The shared native/frozen controller now validates current class
coverage and four-piece membership instead of a fixed nine-Set count. Actual
Cocoa/frozen acceptance of repaired source remains separate. See the
[maintenance record](../docs/reviews/2026-10-07/MAINTENANCE.md).


F16: `python -m tools.f16_measurements --output build/validation/batch-f16/new.json`
refuses existing evidence. Thirty-eight initialized seed-16 encounters cover each
new affix with melee/ranged/Summoner/Knight/Evade policies and prior/Phase-1/full
Grave Warden references. Exact replays accompany eight bounded performance cases.
These fixtures do not establish natural progression, human readability or native
acceptance. Focused checks: `pytest tests/test_f16_encounters.py`.

F17: `python -m tools.f17_measurements --output build/validation/batch-f17/new.json`
records 45 fixed-seed theme/objective cases with exact replays, room/corridor
connectivity proxies, placement attempts, generation timing and A* reachability
work. `python -m tools.f17_traversal --output build/validation/batch-f17/traversal.json`
runs 18 initialized public-runtime Warrior/Ranger/Summoner floor traversals through
ordinary fog, doors and combat, recording navigation work and cleanup. Both refuse
existing receipts and use no original player data. Focused checks:
`pytest tests/test_f17_themes.py`; native visual/replayability acceptance is pending.

F20: `python -m tools.f20_measurements --output build/validation/batch-f20/<fresh>.json`
records 36 natural map/drop-generation cases at tiers 1/4/10, four themes and three
seeds, plus 48 initialized old/new base comparisons with exact replays (four
classes, +0/+5). Monster deaths are invoked directly; this is not natural played
progression. Receipts retain all base/slot/rarity/Set/power counts, economy and
resource/combat facts, isolated-stream comparisons and five-repeat timings.

F23: `python -m tools.f23_measurements --output build/validation/batch-f23/<fresh>.json`
runs 24 controlled exact replays, three dense timing profiles and twelve natural
Trial runs under maintained policies. It refuses existing receipts and uses no
original user data. See [Dungeon Mutators](../docs/gameplay/DUNGEON_MUTATORS.md).

F26: `python -m tools.f26_measurements --output build/validation/batch-f26/<fresh>.json` records 54 initialized ten-second comparisons with exact replay (no/old/new Set at zero Talents, new Set with A/B/mixed), bounded timings and 180,000 deterministic drop rolls. New Set armor uses identical fixed rolls across arms. The integrated Set driver now collects each of 18 Sets with a public visible-item policy that ignores duplicates and unrelated Sets; generation, run limits and runtime budgets remain unchanged.

## Natural progression and repository review

`python -m tools.f27_measurements --output <new-directory>` runs the disposable
natural 1→40 policies and ledger/replay audits. See its CLI for fresh output and
worker limits. Preserve policy/seed/fixture distinctions; do not replace prior
failures with passing retries. The 2026-10-07 [review](../docs/reviews/2026-10-07/REPORT.md)
records current validation and remaining native/gameplay limitations.

Historical migration tools require the actual `v0.1.0`/`v0.2.0` tags and source
objects. Fetch repository history/tags in a normal developer checkout before
running them. A contents-only connector snapshot cannot satisfy `git archive`
provenance; do not manufacture tags or silently skip their assertions.


The maintained documentation check resolves local Markdown heading fragments,
including duplicate/Unicode/reference-style headings, and compiles Python snippets
from all current and historical Markdown files. Package/API and controls copies
remain generated from their canonical registries. Automatic source CI fetches full
history/tags and runs every collected case once with one worker, preserving logs
and JUnit output. Multi-worker diagnostics are separately labelled; no execution
budget is relaxed to suppress a failure.
