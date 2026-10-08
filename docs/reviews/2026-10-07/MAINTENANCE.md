# Repository maintenance follow-up

2026-10-07. Based on published review commit
`f4a1163a824a93f4f626aa2d3cb570b29a0fae3f`, whose game source baseline is
`7631d7b5628e8110b753ca187c6543d4eafcce32`. This follow-up implements confirmed
correctness fixes. The [88 original findings](FINDINGS.md) retain their baseline
observations; this record distinguishes implemented repairs from open hypotheses.

## Implemented changes and independent regression checks

| Area | Change | Verification contract |
| --- | --- | --- |
| Accepted skills (SF-001/002) | Define feedback for all 65 unique active IDs, including the 13 missing entries | Tests enumerate authoritative class catalogs; real starter commands commit and render for all nine classes without changing simulation |
| Legendary acquisition (SF-017) | Remove the obsolete four-class Rare conversion; preserve existing eligible class/type/level rules | Seeded class-matched drops for all nine classes, Set reservation, weighted eligibility and downstream RNG correspondence |
| Restricted loot tables | No eligible weighted base produces Rare rather than failing or inventing an off-class power | A restricted Mage/sword table with only Twin Flame power exercises the fallback |
| Normal XP durability (SF-004) | Track level and sub-level XP at the tick save boundary; preserve pending revisions and retry | Abrupt database-only close without normal quit, independent-reader load, injected commit failure and newer XP reward |
| Tooltip width (SF-052) | Shorten Tempered Fury, Ward Caller and Patient Edge wording without changing mechanics | All 18 Sets × carried/equipped states fit 468 pixels on the selected system font; thresholds and state labels retained |
| Observation work (SF-003) | Prime bound engine input before the user timer; share immutable catalog-preview context per pass; cache active Set derivation by actual equipment contents/class | Cache reuse, cooldown refresh, equipment changes, class changes and same-revision transaction rollback; existing buffs/Talents/high-rank preview checks |
| Automatic collection boundary | Defer automatic cyclic collection to host work after timed callbacks; restore prior collection policy on success/error | Host-cycle finalizer regression fails on original runtime and passes after repair; enabled/disabled policy checks; explicit collection remains timed |
| Tracer lifetime | Replace each self-referencing trace closure with a per-execution callable object | 100 completed budgets release all weak references with cyclic GC disabled; existing limits/trace/timer checks pass |
| Native acceptance tool (SF-088) | Replace nine-Set assertion with current class coverage and four-piece membership contracts | Controller compiles; catalog contracts checked by source tests; actual Cocoa/frozen run remains unperformed |
| Documentation (SF-079/080) | Maintained checker resolves local heading fragments and compiles Python snippets from every Markdown guide | Missing fragments, duplicate headings, reference-style links, Unicode and code-fence exclusion; packaging links and canonical API copies |
| CI (SF-014) | Add automatic push/PR source validation with full historical checkout and a single complete test worker | Docs/controls/examples checks, complete-case runner and retained JUnit artifacts; manual macOS packaging remains separate |
| Redundancy | Remove 106 unused imports in 35 test files, one unused production import and the unread ownership fingerprint; eliminate repeated preview work/imports | No baseline test deleted; no exact duplicate top-level test definition found in AST inventory; package/API mirrors and dated evidence remain necessary |

Natural Legendary acquisition intentionally changes the later four classes'
future equipment RNG consumption and reward stream. Existing saved identities,
owned equipment, schema/API/application versions and frozen release tags are
unchanged. The base-variant paired-stream contract remains required. Initialized
power fixtures alone are not the acquisition oracle anymore.

The XP contract is a successful tick-boundary autosave, not synchronous persistence
inside every grant. Failed saves retain pending work and retry the latest live
state on the existing cadence. Save write amplification and unbounded history
remain profiling opportunities; the context/Set optimization does not solve those
repository costs.

## Historical input and validation accounting

The actual remote annotated v0.2.0 tag object
`dac36fa3617019c133a937287e3ea3ae466cf9e6` and commit
`7425ef1ca014559f5229f88c6b6a1370836b182d` were restored locally with exact Git
object SHA matches, along with historical trees/blobs. This supplies the original
writer for schema-5/6 migration checks. No historical tag was fabricated or
changed remotely. Normal developer/CI checkouts need real history/tags.

The first complete maintenance run used two workers: **4,929 cases executed once,
4,917 passed, 12 failed, zero errors/skips, 223.51 seconds**. It exposed one obsolete
four-class drop assertion, three canonical-reference mismatches after tooltip
wording changed, and eight callback deadline/replay failures. The stale assertion
was corrected to require eligible Legendary output for every class, and both API
copies were regenerated. Further context-sharing and broader tooltip checks were
added before final validation. An intermediate single-worker run was stopped
while adding the two additional tooltip corrections; it has no completeness or
pass claim. Original failed outputs remain separately retained.

An input-preparation candidate then executed **4,970 cases once: 4,965 passed,
five failed, zero errors/skips, 315.95s**. All five involved callback limits; their
individual cases remain recorded below. Host-input preparation alone was not
sufficient evidence of a timing cure.

A diagnostic run of that candidate completed **4,970 cases once, all passed,
zero errors/skips, 339.69s**. Its external observer recorded CPU/wall/GC time on
limits without changing numeric budgets. Only intentionally limited fixtures
produced limit records, so this run did not reproduce the intermittent campaign
failures or establish their cause.

A separate resource-lifetime probe did establish an avoidable defect: with cyclic
GC disabled, 1,000 completed old budget contexts retained 1,000 self-referencing
trace functions (8,000 objects reclaimed by collection). The replacement callable
tracer retained **zero** after 1,000 completed contexts. The new weak-reference
regression verifies release without invoking collection. This reduces avoidable
cyclic allocation; it does not prove that earlier campaign limits were caused by
GC. All 170 focused runtime/observation/editor/browser checks passed after this
repair.

The first uninstrumented candidate with the non-cyclic tracer executed **4,971
cases once: 4,969 passed, two failed, zero errors/skips, 325.93s**:

| Individual failed case | Observed failure |
| --- | --- |
| `tests/test_builds.py::test_public_all_classes_three_seeds_complete_infernal_crypt[12345-ranger]` | Callback budget exhaustion; incomplete Infernal run |
| `tests/test_class_mechanics.py::test_new_classes_complete_abyss_trial_with_shared_rules[ashen_catacombs-rogue]` | Incomplete Trial; associated unraisable warning records a 0.1s deadline exception in `WeakKeyDictionary.remove` |

The latter warning establishes that a deadline was raised during weak-reference
cleanup and ignored by Python. It does not alone identify the object owner,
collection generation or all preceding work. Replacing the trace closure alone
was insufficient to make this candidate pass.

Automatic cyclic collection is now deferred only during bounded script execution,
and the prior enabled/disabled policy is restored after timers/tracing are
restored. Engine observation preparation and post-callback host work retain
automatic collection. Explicit player `gc.collect()` remains timed; ordinary
reference counting remains active. This reduces host-cycle finalization inside
user timing without raising the 0.1s/20,000-line defaults. Host collection can still
contribute frame latency after the callback.

A host-cycle finalizer fixture forces an automatic-collection trigger from inside
a callback and checks that finalization occurs outside it. It fails with the
original budget implementation and passes with this repair. Four policy cases
cover enabled/disabled collection and successful/failed callbacks. All **175**
focused runtime/observation/editor/browser checks passed after this repair.

## Final complete source validation

The final uninstrumented run completed **4,976 cases, all passed, zero failures,
errors or skips, 332.03 seconds end-to-end** (328.79s in pytest). The complete-case
runner verified that every collected case executed exactly once. The original
4,893-case inventory is preserved, with 83 added regression cases. No budget value
was enlarged, test deleted, timeout retried inside a test, skip or xfail added to
make this run pass. All earlier candidate failures remain documented above.

Maintained documentation checks passed for **85 Markdown files**, both generated
API references, **51 canonical/package examples** and **367 Python snippets**.
The focused documentation suite also passed all 14 cases. Source syntax and
native-controller compilation checks passed. Catalog/build/save/example audit
contracts are listed below; their ignored raw receipts remain in `build/validation/`.

| Additional contract | Scope |
| --- | --- |
| Public examples | 51 matching-class scripts, 600 ticks each, without script errors |
| Build/rank audit | 15 fixtures with exact observed replay; 130 per-class skills across ten ranks |
| Catalog audit | 50 affixes and 33 Legendary powers |
| Save layouts | 23 representative layouts preserve owned state, reload and script bytes |
| Asset inventory | 115 PNG/WAV files referenced by the manifest; zero orphaned or missing files |

Unused imports were removed; required assets, canonical/package resource copies,
licenses/provenance and historical review/release records were retained because
they have distinct runtime, packaging or evidence roles. Full source validation
establishes these tested contracts, not a proof that arbitrary scripts, future
content, every host timing tail or all native interaction are correct.


The 0.1-second/20,000-line default callback budget was not raised or disabled,
and no test was skipped or marked xfail. Moving host input preparation before
timed user code is an explicit boundary correction; it does not enlarge the user
budget. These checks do not prove all possible host latency tails are fixed. The original multi-worker failures remain observations, not erased results.

## Callback input preparation boundary

After the first complete maintenance run, a complete single-worker candidate run
executed **4,968 cases once: 4,961 passed, seven failed, zero errors/skips, 405.45s**.
Six failed reports contain callback deadline/budget exhaustion. The remaining
Mage/Ashen challenge reports only an incomplete run with truncated event output;
its independent cause is not established by that output. Several stacks ended
in the first public read building the detached engine snapshot, or on a script
line after that engine preparation. This is not proof that all seven shared a
single cause. Those observations remain retained individually below.

The host now primes its bound observation provider inside the scoped batch before
starting the user timer. Public reads reuse that same immutable snapshot for the
callback; the next callback gets a fresh scope. Numeric/time/line budgets remain
unchanged, and top-level module execution keeps its existing budget. This explicitly
separates engine input preparation from timed user code, matching the existing
post-timer bounded command-commit boundary. Engine input remains host work and
can still contribute frame latency; it is not made free or claimed instantaneous.

A deliberate 80ms host reader with a 30ms script budget now prepares exactly once
and permits a fast callback. A user sleep in the same fixture still interrupts,
discards staged commands and records the limit. Host-input errors prevent callback
execution and release the scope. All 151 scripting/observation/editor/example-browser
focused checks passed, including existing sleep/runaway/trace/timer regressions.

### First complete maintenance run

| Individual failed case | Observed failure |
| --- | --- |
| `tests/test_progression.py::test_three_run_progression_campaign[123-mage]` | Callback deadline/budget exhaustion; dependent completion/replay assertion failed |
| `tests/test_progression.py::test_progression_campaign_replay` | Cached interrupted campaign differs from a fresh replay; the assertion lists state/tick differences |
| `tests/test_builds.py::test_weighted_power_selection_and_off_class_bases` | Stale Legendary rarity assertion |
| `tests/test_builds.py::test_public_all_classes_three_seeds_complete_infernal_crypt[123-assassin]` | Callback deadline/budget exhaustion; dependent completion/replay assertion failed |
| `tests/test_builds.py::test_public_all_classes_three_seeds_complete_infernal_crypt[12345-warrior]` | Callback deadline/budget exhaustion; dependent completion/replay assertion failed |
| `tests/test_progression.py::test_three_run_progression_campaign[7-mage]` | Callback deadline/budget exhaustion; dependent completion/replay assertion failed |
| `tests/test_skill_catalog.py::test_shipped_api_reference_contains_current_rank_and_attack_timing_facts` | Generated API correspondence after wording change |
| `tests/test_builds.py::test_public_all_classes_three_seeds_complete_infernal_crypt[7-knight]` | Callback deadline/budget exhaustion; dependent completion/replay assertion failed |
| `tests/test_builds.py::test_public_all_classes_three_seeds_complete_infernal_crypt[123-martial_artist]` | Callback deadline/budget exhaustion; dependent completion/replay assertion failed |
| `tests/test_documentation.py::test_documentation_links_api_and_examples` | Generated API correspondence after wording change |
| `tests/test_progression.py::test_three_run_progression_campaign[123-warrior]` | Callback deadline/budget exhaustion; dependent completion/replay assertion failed |
| `tests/test_scripting.py::test_public_api_names_signatures_and_reference_are_stable` | Generated API correspondence after wording change |

### Pre-input-preparation complete run

| Individual failed case | Observed failure |
| --- | --- |
| `tests/test_builds.py::test_public_all_classes_three_seeds_complete_infernal_crypt[12345-knight]` | Callback deadline/budget exhaustion; dependent completion/replay assertion failed |
| `tests/test_builds.py::test_public_find_equip_detect_build_and_clear_higher_tier[ranger-splitting_arrows-10_crit_ranger.py]` | Callback deadline/budget exhaustion; dependent completion/replay assertion failed |
| `tests/test_class_mechanics.py::test_each_strategy_clears_normal_dungeon_from_valid_build[martial_counter]` | Callback deadline/budget exhaustion; dependent completion/replay assertion failed |
| `tests/test_class_mechanics.py::test_fresh_new_class_campaign_progresses_without_benchmark_equipment[7-martial_artist]` | Callback deadline/budget exhaustion; dependent completion/replay assertion failed |
| `tests/test_endgame.py::test_public_all_classes_complete_challenge_both_themes[mage-ashen_catacombs]` | Incomplete challenge; truncated event representation does not establish its independent cause |
| `tests/test_progression.py::test_three_run_progression_campaign[7-mage]` | Callback deadline/budget exhaustion; dependent completion/replay assertion failed |
| `tests/test_progression.py::test_three_run_progression_campaign[12345-ranger]` | Callback deadline/budget exhaustion; dependent completion/replay assertion failed |

### Input-preparation complete run

| Individual failed case | Observed failure |
| --- | --- |
| `tests/test_builds.py::test_public_all_classes_three_seeds_complete_infernal_crypt[7-ranger]` | Callback deadline/budget exhaustion; dependent completion/replay assertion failed |
| `tests/test_builds.py::test_public_all_classes_three_seeds_complete_infernal_crypt[123-ranger]` | Callback deadline/budget exhaustion; dependent completion/replay assertion failed |
| `tests/test_class_mechanics.py::test_fresh_new_class_campaign_progresses_without_benchmark_equipment[7-rogue]` | Callback deadline/budget exhaustion; dependent completion/replay assertion failed |
| `tests/test_progression.py::test_three_run_progression_campaign[7-mage]` | Callback deadline/budget exhaustion; dependent completion/replay assertion failed |
| `tests/test_progression.py::test_three_run_progression_campaign[12345-ranger]` | Callback deadline/budget exhaustion; dependent completion/replay assertion failed |


## Remaining evidence boundaries

Linux CPython 3.12.14 is the local verification environment. The owner-local macOS
candidate predates these repairs; native font, focus, IME, physical input and frozen
resource acceptance require a newly built exact candidate and separate observations.
Source CI is configured here; its remote execution result must be inspected after
push. No human verdict on balance, fun or native usability is inferred from tests.

Potential redesigns in the original review—slot tradeoffs, Set collection pacing,
late currency sinks, campaign breadth, accessibility and save optimization—remain
hypotheses or scoped follow-ups. They do not justify deleting working systems or
making unmeasured balance changes. Dated review/release records, license/provenance
files and package-specific generated copies retain a distinct purpose.
