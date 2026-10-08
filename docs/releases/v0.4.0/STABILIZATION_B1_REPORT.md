# Scriptfall Stabilization Batch B1

> Historical baseline record. Counts, outcomes and task-scope statements describe
> this report’s original run. Use [the current index](../../README.md) for present rules;
> prior results do not establish current native or gameplay acceptance.

The snapshot optimization is **already implemented at the supplied HEAD**.
This batch verifies its benefit and lifecycle, adds focused regressions and a
bounded measurement tool, and documents the existing boundary. No runtime
optimization, deadline change, version change or release operation was made.
Historical ordinary-workload deadline causes remain unresolved.

## Source and environment

On 2026-10-02 the initial working tree was clean at
`78d290cd76f07981a4097b11daa4c1c1945a02a8`. The commit and existing `v0.4.1`
tag identify the owner's release work, but `scriptfall.version.__version__`
actually returns **0.4.0**, persistence schema is **11**, and API is **1.0**.
These values were preserved. The maintained release/fix document is
`docs/releases/v0.4.0/RELEASE_REPORT.md`; no v0.4.1 documentation directory exists.
The source identity receipt records Python-file hashes, interpreter, dependencies
and collection. Task changes are limited to architecture/tool documentation,
this report, `tests/test_observation_lifecycle.py` and
`tools/observation_profile.py`. No original saves or scripts were written.

Environment: `.venv/bin/python`, CPython **3.13.2**, macOS **26.6.2 arm64**,
14 logical CPUs; pygame-ce **2.5.8**, SQLAlchemy **2.1.1**, platformdirs **4.12.0**,
pytest **9.1.1**, PyInstaller **6.22.3**. Dependencies were not changed.
Measurements ran sequentially without other task-owned CPU-heavy validation.
Host load averages are recorded per probe; unrelated process inspection was
denied by the environment, so individual contention cannot be attributed.
No unrelated process was terminated. Ordinary samples are single bounded runs,
not statistically independent replications or load-controlled host benchmarks.

## Existing semantics and historical findings

`bind()` wraps the simulation's snapshot reader once and shares it among player,
world and events. `ScriptRuntime._execute()` enters a fresh observation context
for each module load and callback. Construction is lazy; the dictionary key is
the read provider, scoped to its simulation. Deferred command batches commit
only after success; public commands do not execute or advance simulation during
a callback. Public path queries may build facade terrain data but do not mutate
domain state. Reading after an equipment or movement command therefore continues
to see pre-command state. No predicted command effects were introduced.

The context resets in `finally` on success, exception, timeout and reload failure.
Nested scopes restore the parent. Reload/stop, tick advancement, map transitions,
character rebinding, restore and same-tick host/build changes occur across these
boundaries and receive fresh observations. Direct host reads outside callbacks
are fresh even within the same tick. UI rendering uses `simulation.snapshot()`
directly; editor-driven runtime callbacks and headless callbacks use the same
runtime/provider path. This cache is not tick keyed and does not scan fingerprints.
It retains no dictionary after a callback; ordinary facade bindings still retain
the active simulation by design. Multiple independent providers are tested.
Detached retained views and fog filtering remain unchanged. Arbitrary direct
domain mutations from trusted Python inside a callback are outside the public API
contract; no new support for them is claimed.

The historical Batch A Ranger **seed 7**, fresh three-run progression at
45,000 ticks with the default player script, has an exact maintained test.
The bounded replay here completes in both modes at **21,199 ticks**, level 14,
XP 604, HP 208, three completed runs, zero deaths. That failure did not reproduce.
Earlier Ranger/Mage deadlines and persistence-continuation incompletion remain
investigation inputs. Their passing historical retries do not establish repair.
Repeated snapshot rebuilding reproduces only when existing reuse is deliberately
disabled in the measurement process, not in the current normal runtime.

## Bounded measurements

Command: `.venv/bin/python -m tools.observation_profile --output
build/validation/batch-b1/final-profile`. It runs the same sources/fixtures in
two modes: current HEAD with reuse, and a process-local counterfactual disabling
only `observation_batch`. This is verification of an existing optimization,
**not a before/after production patch**. Default **0.1s / 20,000 lines** protection
remains enabled in both modes, including engine observation work.

| Workload | Fixed inputs and boundary | Callbacks |
| --- | --- | ---: |
| Scalar | Warrior level 1, seed 123, town 384×256, one dummy, empty inventory; 100 repetitions of four public scalar reads per callback, no simulation advance | 31 |
| Maintained automation | Warrior level 1, seed 123, `08_full_bot.py`; town start, empty inventory; 1,800 simulation ticks | 300 |
| Historical Ranger | Ranger level 1, seed 7, maintained `scripts/player.py`; town start, empty inventory; three-run target, maximum 45,000 ticks | 3,534 |
| Dense scalar | Legal initialized level-40 Warrior Whirlwind, Trial 15, seed 123, Ashen Catacombs 1024×768; 27 enemies, four visible, empty inventory; held observation with scalar workload | 31 |
| Dense encounter | Same declared dense fixture, maintained `warrior_whirlwind.py`; 1,800 ticks after placement | 300 |

Warm distributions below exclude the first callback. Times are ordinary runtime
`_execute` elapsed milliseconds, including lazy snapshot work and command commit,
without counting/profiling instrumentation. Cold load-plus-first-update wall time
is recorded separately. Snapshot counts come from separate count-only runs.

| Workload | Constructions without → with reuse | Warm n | Mean ms without → with | p95 ms without → with | Max ms without → with |
| --- | ---: | ---: | ---: | ---: | ---: |
| Scalar | 12,400 → 31 | 30 | 17.119 → 0.270 | 17.364 → 0.283 | 17.935 → 0.293 |
| Maintained automation | 4,332 → 300 | 299 | 1.287 → 0.278 | 1.850 → 0.838 | 2.436 → 1.034 |
| Ranger | 148,733 → 3,534 | 3,533 | 4.402 → 0.336 | 6.226 → 0.872 | 12.431 → 2.447 |
| Dense scalar | 12,400 → 31 | 30 | 41.951 → 0.417 | 42.343 → 0.409 | 43.085 → 1.848 |
| Dense encounter | 8,613 → 300 | 299 | 3.332 → 0.344 | 4.874 → 0.878 | 5.060 → 1.564 |

Cold load-plus-update ms without → with reuse: scalar **17.482 → 0.581**,
automation **1.217 → 0.788**, Ranger **1.131 → 0.837**, dense scalar
**41.949 → 0.586**, dense encounter **1.983 → 0.872** (one sample each).
Full p50/p95/p99/max distributions and host load are retained in JSON.

All **10 ordinary timing** and **10 count-only** workload attempts pass without
deadline errors. Current reuse also passes all **four profiled** attempts.
The profiled uncached scalar and dense-scalar attempts each time out during their
first callback; uncached automation and encounter profiling pass. Thus **two of
eight profiled attempts fail**. These profiler/tracemalloc failures are retained,
not treated as ordinary runtime latency or a reproduced historical deadline.
Ranger profiling was deliberately omitted; its separate count-only runs retain
the full exact callback cadence and completion bound.

In the instrumented automation counterfactual, snapshot construction consumes
**2.099s** of **2.238s** cumulative `_execute` time; with reuse it consumes
**0.186s** of **0.309s**. Skill catalog view construction is a material component
(**0.315s** without reuse). Current whole-workload profiling is instead dominated
by simulation ticking/discovery, which is outside this batch's refactoring scope.
Profiled CPU time is not ordinary callback latency. No work was moved out of
the measured interval and no pathfinding or saving redesign was made.

Whole-workload traced peak bytes, measured separately under cProfile/tracemalloc:
automation **2,380,446 → 2,179,024**, encounter **2,128,464 → 1,939,287**.
These include simulation/profiler allocations and are not snapshot allocation
counts or RSS measurements. Scalar profile peaks are incomparable because the
uncached attempt times out early. No leak conclusion is drawn.

All five ordinary mode pairs match the measured deterministic gameplay fields
and retained log digest: ticks, level, XP, HP, completed/failed run state, map and
deaths. Ranger completes all three runs. Automation is a bounded partial run;
dense encounter remains in the dungeon after 1,800 ticks, alive, without a clear
claim. Raw detached snapshots are retained for inspection; generated opaque item
identities mean fresh-world snapshots are not claimed byte-identical. Full-suite
public API and deterministic replay assertions supply broader compatibility.

## Regression and validation receipts

Baseline collection is **1,560 tests**. Seven focused lifecycle cases increase
the current collection to **1,567**, without exclusions or removed tests.
The added cases cover independent providers, same-tick host changes, queued
equipment/movement visibility, retained immutable views, fog, map transition,
exception/real timeout cleanup, Save/reopen/database integrity/script-byte
preservation, Reload/Run/Stop and cache release across 100 bounded scopes.
Existing scripting tests cover nested scope/rebinding, advancing observations,
runaways/helpers and timer/trace restoration. Batch A pending-save retries,
transaction rollback, targeting, eligible pickup, death counts and dirty-buffer
protection remain covered by the focused and full suites.

Focused command: `.venv/bin/python -m pytest -q
tests/test_observation_lifecycle.py tests/test_scripting.py
tests/test_stabilization.py tests/test_economy_transactions.py
tests/test_programming_ui.py tests/test_programming_window.py`:
**210 passed in 3.04s** after the final test additions. Earlier development runs
retain **204 passed/four failed**, then **206 passed/two failed**. These failures
were new test errors: nonexistent snapshot field, collectible domain cycles
requiring GC, and comparing the deliberately refreshed last-played timestamp.
Corrections retain the gameplay/persistence assertions and add script-byte and
SQLite integrity checks. An intermediate corrected run passed **208/208** before
the final two cases. These are test-development corrections, not hidden retries
of product failures.

Measurement development receipts are also retained: the first harness import
failed because no `capture` mapper exists; the corrected draft then failed on
deep-copying an immutable mappingproxy. Later exploratory runs exposed an extra
initial callback and a too-short encounter bound. The final harness preserves
the exact Ranger cadence and a 1,800-tick encounter. Earlier receipts are not
substituted for the final table and their instrumented deadline failures remain
visible. No repeat-until-pass loop exists.

Full validation command: `.venv/bin/python -m pytest -q
--junitxml=build/validation/batch-b1/full.xml`. This repository's default pytest
collection includes long campaigns; it has no fast/full exclusion split.
The single complete run passes **1,567/1,567 in 77.69s**, with zero failures,
errors or skips. All collected case IDs match the JUnit receipt exactly once;
the long campaigns and maintained historical Ranger assertion are included.
No complete-suite retry was run.
Documentation validation `.venv/bin/python -m tools.check_docs` passes.
Raw logs, profiles, source identities, collection and snapshots remain under
ignored `build/validation/`; no raw evidence was added under `docs/`.

## Native and frozen limitations

The maintained `tools.programming_acceptance --class warrior --label
batch-b1-source --output-dir build/validation/batch-b1/native` driver uses the
real `.venv/bin/python -m scriptfall` entry with the existing `--user-data`
temporary-directory isolation. Its first launch fails before interaction with
**The video driver did not add any displays**, alongside macOS service-connection
errors. No native normal automation, Programming Window Save/Reload,
error/recovery or character/map transition is certified here. Headless/UI-model
tests cannot substitute for those checks. OS permissions and input sources were
not changed. No repeated native launch attempt was made.

No production runtime code changed, so the conditional requirement to rebuild
a frozen candidate was not triggered. No packaged smoke or frozen certification
is claimed, and released artifacts were not overwritten.

## Remaining issues and Batch B2 input

Confirmed: current source version metadata differs from its v0.4.1 release
identity; native display access is unavailable in this environment; instrumented
uncached scalar probes can exceed the unchanged deadline. Historical ordinary
Ranger/Mage execution limits and persistence-continuation incompletion remain
unresolved observations, not repaired findings. Host contention as a historical
deadline cause remains a hypothesis. Current bounded measurements establish
snapshot savings, not a causal explanation for those failures.

Recommended B2 input: the original four assessment receipts and exact source,
script, class/build/seed and error context, paired with this batch's callback
counts/distributions. Investigate deadline time-versus-line exhaustion under
recorded host load using one fixed ordinary workload, including failure-path
callback stack and save/recovery evidence. Do not start another caching layer or
pathfinding rewrite from these results alone. Batch B1 stops here; version choice,
risk acceptance and all Git/release operations remain with the owner.
