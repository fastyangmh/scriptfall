# F15 — Pathfinding and navigation performance / reliability

> Historical baseline record. Counts, outcomes and task-scope statements describe
> this report’s original run. Use [the current index](../../README.md) for present rules;
> prior results do not establish current native or gameplay acceptance.

Verified starting state: clean worktree, nine classes, schema 16, public API 1.0,
3,261 collected tests. No versions, gameplay coefficients, generation, original
user data, Git state or integration candidates changed. Historical F7 attribution
remains E — unresolved. All fixtures are in-memory or disposable temporary data.

## Verified implementation and decision

Terrain is immutable tile data with world-space coordinates (16-unit tiles in the
measurement fixtures). Routes follow tile centers; `_move` performs two-unit axis
sweeps with three-unit terrain clearance. Entity/minion collision is resolved by
existing movement callers. Walkability includes bounds, walls and current doors;
player/minion searches additionally restrict cells to discovery.

`find_path` is four-neighbor Manhattan A*, with heap entries `(f, g, cell)`, fixed
up/left/right/down neighbor order and coordinate tie-breaking. Each request
allocates a validation closure, heap, cost/predecessor dictionaries and reconstructed
path; Navigator additionally builds a waypoint deque and player discovery snapshot.
The immutable map owns bounded static-neighbor/visibility caches. Search itself is
unchanged; no algorithm replacement, global route cache or runtime diagnostics.

Main call graph:

- `Simulation.tick` (normally 1/60s) → Navigator for MoveTo/Explore and visible
  attack pursuit. Repeated unchanged destinations already reuse successful routes.
- `MonsterAI.update` → Navigator for chase/return, after existing AI decisions.
  Optional encounter enemies use this same roster/AI/movement machinery.
- `Minions.update` → Navigator separately for Guard/Spirit; target planning and
  failed-search attempts already use a 0.25s planning interval. Focus/Regroup
  commands clear each minion's route and retain their existing combat hooks.
- Public `WorldAPI.path_to` independently searches detached known-map terrain,
  returns immutable coordinate tuples and approaches closed-door destinations
  through adjacent cells. It does not use or expose Navigator state.
- Generation uses A* for reachable-room distances/boss placement. Explore uses
  a separate known-cell BFS/frontier policy with existing world-owned caches
  (512 origins, eight exhausted components). Objectives and portal/door commands
  compose that policy; opening doors changes world revision, transitions clear
  navigation. No topology or fog API added.
- Accepted Evade performs direct collision/fog-restricted displacement and cancels
  player destination, pursuit, direction, exploration and route. Rejected Evade
  preserves movement. Neither resumes navigation automatically or requests a path.

Classification: **A for ordinary search workloads; B/E for unreachable pursuit**.
Ordinary routes were already reused; repeated failed searches were the demonstrated
hot path. Correctness probes also found stale waypoints after a failed replan,
insufficient cache isolation/invalidation, and dead/removed enemy state retention.
Route following includes authoritative collision movement; its larger share in
successful pursuit does not justify changing collision or AI architecture.

## Bounded changes and cache contract

One mutable route **or failed request** per stable entity ID, owned by the simulation
Navigator; no history, entity keys/references or shared mutable minion waypoints.
Weak world/terrain identities and run identity clear all state on context changes.
Per-request inputs include destination coordinates, world revision, closed-door
cells, player/discovery movement mode and origin/last followed position. Successful
routes retain required path cells; losing any of those discovered cells invalidates
reuse. Failed player requests retain the discovery snapshot so additions and
same-size knowledge edits retry immediately. Geometry/discovery are never reused
across an incompatible map or run.

Identical failures wait **0.25 seconds of active navigation simulation time**;
changed destination, origin cell, doors, knowledge, revision or context retries
immediately. Sparse callers accumulate their supplied simulation deltas, so this
is an upper bound on search frequency, not a wall-clock retry deadline. Failed
replans replace old waypoints. Pursuit's existing one-cell Chebyshev target jitter
threshold remains while waypoints exist; explicit navigation honors exact changed
destinations. External displacement invalidates a successful route. Speed changes
need no replan: current callers share the same fixed collision radius/rules.

Damage death handling clears routes immediately; AI also handles directly dead
roster entries and prunes removed brains/routes. Brains for owned corpses remain
bounded by the current roster. Missing/dead player pursuit targets release state;
temporarily unseen living targets preserve prior resume semantics and never cause
movement using cached hidden coordinates. Character/run/death/portal lifecycle
cleanup calls Navigator reset. Guard/Spirit death, replacement, Focus and Regroup
retain existing lifecycle and command semantics; F11/F12 combat remains exact.

## Measurements

Evidence and instrumentation are ignored under `build/validation/batch-f15/`.
`baseline.json` was collected **before production edits**, ten scenarios × 600
simulation steps, five deterministic instrumented repetitions and five separate
uninstrumented repetitions. Counters include searches, heap pops (search-work
proxy), returned route cells, request reuse and peak route/waypoint/map-neighbor
entries. Timing splits search from Navigator advance-minus-search, including
movement/collision. Full-step measurements exclude rendering, disk and native UX;
the retained-state sampling harness itself runs in both arms.

Initial baseline total milliseconds per 600 steps: idle 4.086; one request 5.241;
repeated destination 8.215; eight pursuing enemies 20.235; dense 64 enemies 129.259;
Summoner with both types 32.017; narrow open-door passage 4.792; closed-door
unreachable pursuit 87.863; alternating destinations 19.131; navigation then Evade
4.747. Dense search cost was only 0.986ms, versus 64.035ms in following/movement.
Unreachable pursuit spent 82.745ms instrumented in search (4,800 searches and
168,000 heap pops), versus 3.720ms following/update overhead.

`after-final.json` repeats that protocol. Because timing drift affects small costs,
`paired-complete.json` additionally interleaves original HEAD/current implementations
in alternating order, seven repetitions per arm using identical fixtures. Every
paired player/enemy/minion position/health/event receipt matches exactly. The
following table uses paired uninstrumented full-step medians; search counts and
heap pops agree with the original baseline.

| Scenario | Searches before → after | Heap pops before → after | Search ms before → after | Following ms before → after | Full-step ms before → after |
| --- | ---: | ---: | ---: | ---: | ---: |
| Idle | 0 → 0 | 0 → 0 | 0.000 → 0.000 | 0.000 → 0.000 | 4.222 → 4.289 |
| One player request | 1 → 1 | 11 → 11 | 0.028 → 0.021 | 0.426 → 0.491 | 5.551 → 5.646 |
| Repeated player destination | 1 → 1 | 11 → 11 | 0.022 → 0.021 | 0.667 → 1.053 | 8.161 → 8.665 |
| Eight pursuing enemies | 8 → 8 | 156 → 156 | 0.160 → 0.163 | 8.210 → 9.206 | 20.942 → 22.020 |
| Dense 64 enemies | 64 → 64 | 1277 → 1277 | 0.986 → 1.006 | 64.035 → 74.074 | 128.045 → 137.104 |
| Guard + Spirit | 31 → 31 | 390 → 390 | 0.393 → 0.371 | 4.543 → 5.023 | 31.801 → 33.091 |
| Narrow open-door passage | 1 → 1 | 11 → 11 | 0.027 → 0.022 | 0.387 → 0.478 | 5.004 → 5.160 |
| Unreachable closed-door pursuit | 4800 → 320 | 168000 → 11200 | 82.745 → 5.794 | 3.720 → 4.195 | 92.675 → 21.502 |
| Changing destinations | 600 → 600 | 13090 → 13090 | 9.761 → 10.459 | 3.425 → 4.151 | 20.478 → 21.081 |
| Navigation then Evade | 1 → 1 | 11 → 11 | 0.020 → 0.021 | 0.097 → 0.126 | 5.094 → 5.235 |

Unreachable search work falls **93.33%**; search CPU falls **93.00%**. Paired full-step time falls **76.80%**, from 0.15446 to 0.03584ms/step. Dense successful pursuit increases **7.07%** (0.01510ms/step), consistent with added invalidation/cleanup work. No universal speedup is claimed.

Returned path-cell totals before/after are identical for all successful scenarios; peaks are ten waypoints for player navigation, 79 for eight enemies, 639 for dense pursuit and 85 for Summoner. Unreachable pursuit returns no path cells in either arm. Search heap pops are a bounded work proxy, not a claim of distinct visited cells or allocated bytes.

Search reuse for unreachable requests increases from zero to 4,480 cached
rejections in 4,800 calls. Explicit destination changes still make 600 searches:
they represent real changed requests. Repeated player requests still need just
one search in 600 calls; ordinary pursuit retains eight searches, dense pursuit
64, Summoner 31, narrow passage one, Evade one before cancellation and zero after.
No moving-target tolerance increase or combat/movement speed change was needed.

The correctness checks have a measurable successful-navigation cost; this is a
bounded failed-search improvement, **not an overall navigation speedup claim**.
No microsecond assertions or render-smoothness claims are made.

## Retained state

`memory-complete.json` compares original HEAD/current navigation and AI in isolated
fixtures. After 200 enemy death/spawn/roster-replacement cycles with a one-enemy
roster, routes/waypoints/brains improve **200/1,400/200 → 0/0/1**. Removing the final
roster clears the last brain; before, 200 brains/routes remained. One thousand
destination changes retain one route and nine waypoints in both arms. One hundred
Guard/Spirit replacement cycles peak at two routes, clear to zero on reconciliation
and retain only the two live minions. One hundred disposable town-map transitions and thirty generated dungeon
transitions clear to zero routes/brains. Unreachable pursuit now retains eight constant-sized failed enemy
requests and zero waypoints, instead of no failed state and repeated search churn.

Successful state scales with current entities and one current path per entity;
failed player/minion knowledge snapshots are bounded by current map cells, enemy
failures have no discovery snapshot. Search allocation-work proxies fall with
search count/heap pops; no retained path history, old entity/world references or
session-sized failed-route cache is introduced. Immutable map neighbor entries
remain bounded by map area; existing visibility/discovery/exploration limits are
unchanged. These are meaningful object/entry counts, not a process RSS claim.

## Validation, failures and limits

Final complete command:
`.venv/bin/python -m tools.run_tests --workers 4 --timings build/validation/batch-f15/full-suite/full.xml --output build/validation/batch-f15/full-suite-complete`

**3,288 passed**, zero failures/errors/skips; every collected case executed exactly
once, four zero worker exits, 46.93s elapsed. **27 new navigation tests**; focused
navigation/dungeon/Summoner/F14 check **159 passed**. Final fourteen maintained
validators all exit zero (`maintained-final/summary.json`): **47 headless flows**
(25 campaigns, three mobility, ten natural economy, nine Set/economy), **51
examples**, **23 save layouts**, **15 strategy fixtures** plus six build fixtures,
generated API/controls and example synchronization. Exact historical comparisons:
**15 legacy combat**, **12 F11**, **36 F12**, **ten F14** dictionaries unchanged
(`comparisons-final.json`). Warrior, Summoner, Knight, Barbarian, Assassin, dungeon
objectives, optional encounters, enemy pursuit and F13 loot are covered by the
complete maintained suite; lifecycle/character-switch coverage is retained there.
Final report-aware docs and whitespace checks pass. No golden expectations changed.

Initial probes and bounded corrections are retained, without widened budgets,
skips or weakened assertions:

- Baseline Summoner setup initially tried to learn/equip in dungeon context;
  corrected the disposable fixture to perform those commands in town first.
- `correctness-before.txt`: ten failures / ten passes. Nine failures demonstrated
  missing retry/stale-route/invalidation/death guards; one Spirit fixture was
  already inside attack range. `focused-first.txt`: 150 passed / two minion fixture
  failures after moving the target outside perception; corrected to a visible
  target with minions placed outside both attack ranges. `focused-retry.txt`:
  152 passed; `focused-final.txt`: 158 passed.
- Initial maintained controls check ran from an isolated directory without its
  relative docs/resources: FileNotFoundError. Read-only root retry passed; final
  isolated validator setup supplies those paths and passes.
- Initial full suite: 3,287 passed. Review then narrowed player target cleanup to
  dead/removed targets and added temporary-occlusion/resume coverage. Final focused
  suite: 159 passed; final full suite and maintained validators rerun afterward.

**Native/frozen acceptance remains pending.** No unchanged display blocker was
probed and no prior integration candidate was rebuilt or overwritten. Measurements
cover initialized deterministic fixtures, including an already-acquired chase
across a closed door; they do not establish natural workload prevalence, visible
smoothness or all hardware costs. API observations, fog, attacks, targets, speeds,
cooldowns, F13 loot and procedural generation retain their prior contracts.

Stop at F15. No staging, commits, tags, push, publication or F16 work.
