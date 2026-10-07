# Scriptfall Stabilization Batch B2

> Historical baseline record. Counts, outcomes and task-scope statements describe
> this report’s original run. Use [the current index](../../README.md) for present rules;
> prior results do not establish current native or gameplay acceptance.

Both historical inputs reproduce in the supplied implementation. This batch
bounds death/reward ID retention to the owned enemy roster and avoids rewriting
unchanged dungeon history within the existing synchronous transaction. It does
not establish a historical deadline cause or certify a release. Batch B2 stops
here.

## Baseline and source identity

2026-10-02, HEAD `78d290cd76f07981a4097b11daa4c1c1945a02a8`.
The initial index already contains B1 changes to `ARCHITECTURE.md`,
`docs/releases/v0.4.0/STABILIZATION_B1_REPORT.md`,
`tests/test_observation_lifecycle.py`, `tools/README.md`, and
`tools/observation_profile.py`. These were preserved, with no stage, commit,
tag, version, release, dependency or original-save/script operation.
The B1 report was read; snapshot reuse predates B1 and was not changed here.
Actual version **0.4.0**, schema **11**, API **1.0** remain unchanged.

Ignored evidence lives at `build/validation/batch-b2/`: before/after
`identity.json` record HEAD, actual working-tree status and SHA-256 of source,
test and tool Python files, pyproject and lockfile. The final identity also
records platform/time. Before/after production hashes identify the precise
code compared; final tests and tools have a later receipt. The comparison uses
CPython 3.13.2, SQLAlchemy 2.1.1, pygame-ce 2.5.8, macOS arm64 on the same local
storage and interpreter. Dependencies and host load are recorded. Samples run
sequentially without task-owned concurrent CPU-heavy work; external contention
was not controlled. Baseline includes B1's 1,567 cases.

## Ownership audit and lifecycle change

| Owner / collection | Entries, writers and readers | Scope and discard behavior |
| --- | --- | --- |
| Simulation `_processed_deaths` | Enemy IDs added by `_record_damage`; guards death event, loot/Gold/material generation and boss completion | Formerly simulation-lifetime accumulation; now intersects the owned enemy roster at entry, successful exit, death recovery, training replacement and observation |
| Simulation `_rewarded_monsters` | Enemy IDs added/read in the death path; XP guard | Same ownership and cleanup; dead enemies still in the current roster retain guards |
| Simulation `enemies`, entity effects | Live/dead encounter entities; spawning, combat and AI read them; status ticks process the current roster synchronously | Replaced at entry/training; cleared at exit/death; discarded entities and their effects lose ownership |
| `skills.mechanics.traps` | Delayed cast facts/positions, added by skills, advanced on simulation ticks | Existing `reset_mechanics` clears at dungeon boundaries; no callback queue survives the discarded encounter |
| AI `brains`, navigator `routes` | IDs to timers, positions and paths; AI/navigation writers/readers, including summons and delayed hazards | Existing `clear_navigation` clears both at entry/exit/death; no stored enemy object references |
| Simulation `_spotted`, `_observed_items` | IDs added/read by `observe` to deduplicate discoveries | Already intersect active enemies/ground items on observation; bounded by current ownership |
| `commands._pending`, script command batch | Detached intentions consumed by `tick`; successful callbacks submit their batches | Queue capacity 128; death drains pending commands; tick drains its tuple synchronously. Existing successful-exit queued-command semantics are unchanged |
| Events, logs, damage history | Detached frozen facts/views, strings and damage records; UI/scripts read them | Existing capacities 512/100/100; event type counters intentionally accumulate lifetime totals. Retained views contain values, not entity owners |
| Application `runs`, state and revisions | Persistent immutable run records from `_observe`/capture; repository/UI readers. `_revision`, `_persisted_revision`, `_retry_at` control acknowledgement/retry | Character history intentionally grows. Restore creates new simulation guards, commands, effects and AI. Save acknowledges only after repository transaction success |

No asynchronous damage callbacks or cross-run damage queue exists on these paths.
Status damage, traps, casts and summons run synchronously against the current
roster. Enemy IDs remain monotonically allocated within one simulation;
new simulations have independent sets. Existing observation callback scopes
and detached views remain unchanged. A stale queued attack with an old ID does
not target the next run; controlled ID reuse after roster discard is tested.
Private `_record_damage` is an immediate recorder, not an externally supported
late-event ingress; no new run-token architecture was needed.

Tests cover both themes and success/death boundaries, duplicate lethal damage,
retained views, entity weak-reference release without forced GC, discarded traps,
new runs and controlled ID reuse. Training replacement and the supported
Application restart path are covered. There is no unlocked voluntary dungeon
exit command: `ExitDungeon` requires an active boss portal. Restart saves the
current persistent build and reconstructs town; its existing history semantics
were retained. Character switching, runtime rebinding/recreation, load and
transition-save failure are verified through fresh readers/processes.

## Bounded retention measurements

Commands, sequentially:

```text
.venv/bin/python -m tools.session_save_profile --output build/validation/batch-b2/before
.venv/bin/python -m tools.session_save_profile --output build/validation/batch-b2/after
```

Each matched simulation probe uses **40 accelerated cycles**, alternating both
themes, 20 successes and 20 deaths; first five cycles are warm-up. Initialized
level-10 state, host-applied lethal damage twice per enemy, and host placement
at entrance/exit make this lifecycle validation, not natural progression or a
real-time soak. Exactly 40 simulation ticks (**0.667 simulated seconds**) occur;
world transitions and kills are host-driven. Gameplay summaries match:
level 37, XP 1,432, wallet Gold 0, 20 completed/20 failed, and identical retained
event type/source/target digest. Loot stays on discarded ground in this probe;
exact item/affix and ownership preservation is tested separately. Hidden deaths
are not public `enemy_died` events; that counter is not a total kill count.

| End-of-cycle sample | Before each death/reward set | After each set | Events / logs / damage |
| --- | ---: | ---: | --- |
| 5 (warm-up end) | 91 | 0 | 119 / 100 / 100 |
| 20 | 354 | 0 | 453 / 100 / 100 |
| 40 | 690 | 0 | 512 / 100 / 100 |

After each town tick both modes own one permanent dummy, zero effects/traps,
one spotted ID and zero observed ground IDs. The reproduced retention is
integer IDs, not proof of retained old enemy objects. Weak-reference regression
checks release of discarded entities; simulation/runtime references are also
legitimate while an application or facade owns them. No claim of universal
object-graph leak freedom is made.

Traced live allocation bytes at cycles 5→20→40:
before **1,004,476→1,764,396→2,368,283**;
after **988,138→1,698,459→2,301,097**. The probe retains its measurement rows and
bounded detail history, so whole-probe allocation growth is not a game leak
estimate. Peak RSS at cycle 40 is before **64,372,736**, after **66,633,728** bytes;
current RSS is unavailable from this sandbox's process reader and recorded as
null separately. Peak RSS alone supports no leak conclusion, and this short
probe does not establish indefinitely bounded memory.

An additional after-change persisted lifecycle probe calls `_observe` immediately
after accelerated entry, then saves each completed/failed transition. Its
`persisted/results.json` records history growing **1→40**, 20 completed/20 failed,
zero discarded death/reward IDs after every cycle, successful revision
acknowledgements and a fresh reload retaining all 40 records. This is legitimate
persistent growth, separate from the matched simulation comparison. The added
probe was invoked with `.venv/bin/python -` importing
`tools.session_save_profile.persisted_lifecycle`, then calling
`persisted_lifecycle(Path('build/validation/batch-b2/persisted'), 40)`;
`persisted-lifecycle.log` retains the output. Future ordinary tool invocations
also include this persisted probe after the matched simulation/save probes.

## Save cost and decision

Each history fixture contains valid current-schema rows and the same 24 seeded
rare iron swords with exact deterministic affix contents; opaque item UUIDs are
independently generated. Fixtures and history seeding are outside measured time.
All use SQLite **DELETE journal, synchronous=2 (FULL), foreign_keys=1**, unchanged
transaction boundaries/commits and the same storage/interpreter. One warm-up save
precedes **20 uninstrumented warm samples** per size. Capture and repository
samples are additional separately timed calls. SQL/cProfile work is a separate
instrumented save, not mixed into ordinary latency. No cold-save distribution
or visible UI/frame stutter measurement is claimed.

| Historical runs | Application save median ms before→after | p95 ms before→after | Capture median ms before→after | Repository median ms before→after |
| --- | --- | --- | --- | --- |
| 0 | 4.735→4.797 | 5.149→5.192 | .0123→.0126 | 4.746→4.695 |
| 100 | 7.017→5.436 | 7.532→5.644 | .0128→.0150 | 7.001→5.468 |
| 1,000 | 27.208→11.546 | 28.016→12.082 | .0192→.0183 | 27.347→11.536 |

At 1,000 rows this is approximately **58% lower median application-save latency**
for this fixed fixture. Upper percentile uses the sorted sample at
`int(.95*(n-1))`; n=20 is a small distribution. After-change maximum at 1,000 is
21.441 ms, so p95 does not imply an absolute latency bound.

| History size | SQL cursor calls before→after | Logical parameter executions before→after | History row work before→after |
| --- | --- | --- | --- |
| 0 | 33→33 | 162→162 | Delete 0 → select 0 |
| 100 | 34→33 | 262→162 | Delete+insert 100 → read 100, write 0 |
| 1,000 | 34→33 | 1,162→162 | Delete+insert 1,000 → read 1,000, write 0 |

Read counts are the valid fixture cardinality; SQLite cursor rowcount for SELECT
is -1, not a directly instrumented fetch count. Raw SQL, parameter execution
counts and affected DML rows are retained. All saves still rewrite the fixed
24 owned item rows and their rolls/ownership through the existing correct path.
The history regression independently measures append **one insert**, completion
or failure **one update**, unchanged **zero history DML**, and preserved older
rows. Removed/renumbered authoritative records retain prior replacement semantics.

Separate cProfile cumulative ORM flush ms for 0/100/1,000:
before **4.074/6.183/23.182**, after **4.070/4.198/4.022**.
Actual connection `_commit_impl` cumulative ms:
before **.256/.322/.694**, after **.183/.274/.263**.
These are one instrumented sample each, include instrumentation overhead and
are not latency distributions. The JSON's transaction-to-commit-event span
excludes the actual commit; `_commit_impl` supplies the commit evidence.
Database sizes are unchanged at **122,880/159,744/413,696 bytes**.

`SaveRepository._save_runs` compares transaction-local database history,
updates changed fields, inserts missing rows, and deletes only removed or
renumbered rows. No cache, dirty framework, asynchronous queue or schema change
was introduced. Full validation and history reads remain O(history); a larger
incremental validation/checkpoint design is not justified within this batch.
Items are mutable and not assumed append-only; their rewrite is deliberately
preserved. At zero history the difference is within ordinary sample variation.

## Correctness and validation

New tests verify unchanged history, append, supported in-progress update to
completion/failure, ID-preserving item modification with valid exact rolls,
addition/removal, first save after load, two characters, authoritative history
removal/renumbering, pre-commit rollback, retry and failure followed by newer
state. Failures injected at the real transaction commit boundary leave all
previous history/items intact through a fresh database/session. Acknowledged
revision stays unchanged and pending save survives. Retry captures latest
history, inventory and Gold, rather than replaying a stale snapshot. Transition
save failures and town reconstruction are checked in new Python processes.
Existing economy tests cover buying/selling/crafting and rollback of provisional
purchases; existing migrations cover supported schema upgrades and script
preservation. Existing deterministic/campaign assertions and B1 observation
lifecycle coverage are retained unchanged.

Development receipts:

- First measurement attempt failed before measurement because this uv-managed
  environment has no pip. Dependency identity now uses importlib.metadata;
  `before.log` and `before-corrected.log` remain separate.
- Broad focused run: **288 passed, 1 failed in 15.29s**. The new enhancement fixture
  incorrectly changed the level without rebuilding its derived modifiers;
  validation correctly rejected it. Fixture now uses `reconstruct_item`.
- Corrected initial B2 cases: **10 passed**; an added transition/runtime test run
  then recorded **10 passed, 2 failed in .48s** from a wrong `bind` import.
  Corrected to the existing `scriptfall.bind` API and added the Path import.
- Final focused command `.venv/bin/python -m pytest -q tests/test_session_save.py`:
  **12 passed in .87s**. No product deadline retry or weakened assertion occurred.

Full command `.venv/bin/python -m pytest -q
--junitxml=build/validation/batch-b2/full.xml`: **1,579 passed in 75.82s**,
zero failures/errors/skips, one complete attempt and no complete-suite retry.
Collection case IDs match JUnit exactly once (`validation-receipt.json`).
The broad focused command was `.venv/bin/python -m pytest -q
tests/test_session_save.py tests/test_stabilization.py tests/test_persistence.py
tests/test_economy_transactions.py tests/test_class_mechanics.py tests/test_dungeon.py`.
Documentation `.venv/bin/python -m tools.check_docs` passes (39 Markdown files,
generated references, 42 examples, 136 snippets and license resources).
`git diff --check` also passes.
Default pytest includes long campaigns; no fast/full collection exclusion exists.
B2 adds 12 cases: **1,567→1,579 collected**, with no removed coverage.

## Limits, deadlines and remaining work

B1 native display access failed before interaction with “The video driver did
not add any displays.” No evidence of restored access exists; the same launch
was not retried. Native transitions and Save/reload remain pending. The maintained
isolated `--user-data` mechanism and real `.venv/bin/python -m scriptfall` entry
were inspected through B1's acceptance receipt; original user data was untouched.
No frozen candidate was available/validated and no public artifacts were rebuilt.
Packaged risk remains for changed transition cleanup and SQLAlchemy history
updates until an isolated native/frozen smoke can exercise them. No release
certification is claimed.

`ScriptRuntime._execute` budgets the callback with 0.1 seconds/20,000 lines;
observation work occurs inside that elapsed deadline, while ordinary Application
save is called from the subsequent simulation/application tick, outside the
callback. Its synchronous latency can affect host frames but is not directly
evidence of exhausting that callback budget. No budget was altered. Historical
Ranger/Mage deadline causes and persistence-continuation incompletion remain
unknown; the maintained Ranger/campaign assertions are part of full validation,
not a new standalone repeat-until-green reproducer.

B2's reproduced ID-retention and history-rewrite objectives are resolved within
these measured paths. Remaining bounded follow-ups: native/frozen transition and
Save/reload smoke when display/package access is available; obtain original
deadline receipts and reproduce under recorded host load; revisit O(history)
validation/reads only if larger real history profiles justify a separate design.
Version/tag metadata mismatch remains the owner's existing release decision.
No Batch C, gameplay/balance changes, dependency upgrades or release operations.
