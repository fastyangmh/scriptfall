# F8 Knight core gameplay

> Historical baseline record. Counts, outcomes and task-scope statements describe
> this report’s original run. Use [the current index](../../README.md) for present rules;
> prior results do not establish current native or gameplay acceptance.

Implemented 2026-10-03. Baseline HEAD:
`8b18dba71fb07f4ddf73a2717cec1320664b889e`. Initial staged/unstaged Git
status and both patches were empty; read-only HEAD collection confirms **2,519**
tests. Final collection has **2,645**. Application **0.4.0**, scripting API **1.0**,
SQLite schema **16** remain unchanged. No migration is necessary: class/build
validators use the static catalog. No staging, commits, tags, pushes, publication,
version changes or next feature were performed.

Evidence is under `build/validation/batch-f8/run-20261003/`. Baseline identity,
patches, every full-suite attempt, failed focused checks and measurement attempts
are retained separately. Existing release/integration receipts were not replaced.
Tests use disposable pytest paths; flow tools ran in a new isolated working
directory with read-only script inputs, so their relative output paths cannot
replace earlier receipts. Wheel builds used temporary source copies. Original
user saves, backups, settings and player scripts were not used as execution inputs.
The read-only archived HEAD supplies the six-class comparison baseline.

## Rules and integration

Actives: **Knight Strike**, **Shield Guard**, **Judgment**, **Sanctuary**.
Passives: **Tempered Blade**, **Steadfast**, **Resolve Discipline**.
Only Strike and Guard are free starter grants, learned/equipped at level one.
They cost zero Resolve; ordinary Attack retains the existing equipped-rank or
unequipped-rank-one basic semantics. Judgment learns at level 3, Sanctuary at 5.
Seven skills share four active/passive slots and the existing point economy.

Resolve uses the existing primary-resource field: **60 base capacity, 3/second**,
plus **1 capacity per level**. Guard adds at most **6 per qualifying hit and 18
per window**, limited by prevented damage and the normal resource cap. A full
resource pool still consumes the window generation budget. No secondary ledger,
health-payment gain, observation gain, retaliation or reflection was added.

Guard commits a normalized cast direction immediately, covering **120 degrees**:
source-facing dot product >= 0.5, inclusive at +/-60 degrees with floating-point
boundary tolerance. Movement is allowed at half speed; facing never follows an
attacker or pointer after casting. Eligible hits are visible, direct physical
attacks from a living hostile in the current roster, with nonzero displacement.
Coordinates come from the authoritative source at hit resolution. Missing,
coincident or hidden sources are excluded. Armor/type/critical resolution runs
once; guard then reduces damage **50%**. DoT, ground blasts, friendly effects,
self-damage, event payments and zero-damage probes do not generate Resolve.

Sanctuary is one owner-only refreshable effect centered at the cast position,
radius **32**, applying **20%** reduction to eligible visible direct damage.
Leaving removes protection and Steadfast armor. Recasting replaces the instance;
no repeated tick application or multiplication occurs. Combined reduction caps
at **60%**, never immunity. Guard duration caps at **2s**, zone at **4s**; both
also cap at **60% of the effective new-cast cooldown**, guaranteeing downtime at
uncapped attack speed without changing global cooldown semantics. Previews and
execution use the same preparation and final-build position modifier helper.

Ranks retain the shared 1–10 level gates and incremental costs
1/1/1/1/1/2/2/3/3/4. Free starter rank one is excluded from investment. Shared
rank scaling applies, subject to defense bounds. Rank-ten passives give **7.5
attack power**, **22.5 Sanctuary armor**, or **30% Resolve skill cost reduction**;
the existing efficiency cap remains 50%. Exact formulas are in the
[Knight gameplay contract](../../gameplay/CLASS_MECHANICS.md#knight-core-f8).

Knight allocation-only bonuses: Strength +2 HP/+0.25 armor; Dexterity +0.002
critical chance; Intelligence +1 capacity/+0.1 regeneration per point, alongside
unchanged shared conversions (primary Strength +0.5 attack power). Level-40
allocation budget remains 39. Strength favors melee/durability; Intelligence
favors Resolve spending. Shared stat caps and Paragon +10 HP/+1 armor/+2 capacity/
+0.2 regeneration nodes remain unchanged; neither system grants extra points.

Three character-owned presets validate all learned ranks and four slots.
Saving a recipe leaves combat state alone. Successful application retains surviving
instances with their original duration, facing and generation budget; removing
the relevant slot cancels the instance after commit. Failed build/reset/preset or
restart saves preserve the prior effects, stats/vitals and cooldowns, including
unrelated pending saves. Preset A→B→A does not recreate a removed defense or reset
cooldowns/resources. Conditional Sanctuary/passive previews match final stats.

Progression, recipes, items and Paragon persist; guard/zone instances do not.
Death (including DoT death), map exit/entry, character/application teardown and
successful restart clear transient defenses. Reload restores the ordinary town
vitals/build policies. Kills retain exactly-once XP/Paragon/loot/objective handling;
defensive events do not count as kills or advance Purge.

Ordinary equipment remains compatible. A shield is optional armor equipment,
not an ability grant or mandatory starter gate. There are no Knight Sets or
class Legendary powers. Knight Legendary loot rolls convert to ordinary Rare
gear using the existing Summoner core policy; existing item identities and
explicit generic-power eligibility remain unchanged. This is core gameplay,
not dedicated-equipment content parity.

## Controls, examples and documentation

Manual controls use existing directional skill slots. Python submits the same
`player.cast('shield_guard', direction=(1, 0))` or explicit visible target,
normal Attack, Judgment target cast and self Sanctuary cast. HUD uses Resolve
quantity/cap; world overlay shows guard readiness/time, committed cone and fixed
zone boundary. Actor and skill icons reuse original placeholder assets through
five manifest aliases. No new global binding was added.

Immutable `player.effects()` exposes guard direction, cone cosine, remaining time
and consumed Resolve budget; zone position/radius/time are similarly factual.
Reads retain callback snapshot reuse and reveal no hidden intent. The fog-safe
`knight_guarded` event has no hostile identity. No rotation/build/direction advice
API was introduced.

Added exactly two canonical/package examples:
[starter](../../../scripts/examples/knight_starter.py) and
[Resolve position](../../../scripts/examples/knight_resolve.py). Their F7 catalog
requirements identify the equipped loadouts and minimum levels 1/5. Loading stays
a buffer operation; explicit Run/Reload starts execution. User `player.py` was
not replaced or automatically run.

Updated README, SCRIPTING, class mechanics, builds, skill/progression guides,
example guide and both generated API references. Regeneration also included the
already-existing `world.nearest_material()` method in the references; no new
API method was required for Knight. Expected metadata changes: seven classes,
47 examples (previously 45), 98 class/skill rank-audit entries (previously 91),
127 asset validation entries (previously 122). Historical rank-one-to-five
content digest remains the original value, excluding new class content and
new neutral metadata fields. Four-slot fixtures remain legal with only three
Knight passives; assertions were not skipped or runtime budgets widened.

## Controlled measurements

Initialized, gear-free, seed-123 ordinary dungeon fixtures. Paired builds use
the same initial level, tier, map seed, rank-three equipped skills and allocation
budget. Guard allocates Strength, using Strike/Guard/Sanctuary/Steadfast; spender
allocates Intelligence, using Strike/Judgment/Sanctuary/Resolve Discipline.
The level-one fixture uses ordinary rank-one grants and no test resource grants.
These samples do **not** prove natural progression balance or equal DPS.

| Fixture | Result / ticks | Damage dealt / received | Guarded hits | Resolve generated / spent | Guard / zone / Judgment casts |
| --- | --- | --- | --- | --- | --- |
| Fresh L1, tier 1 | Death / 3,695 | 716.270 / 102.045 | 4 | 2.000 / 0 | 5 / 0 / 0 |
| Guard L20, tier 3 | Complete / 8,077 | 2,344.014 / 61.457 | 10 | 88.500 / 85.500 | 6 / 5 / 0 |
| Spender L20, tier 3 | Complete / 6,373 | 2,502.510 / 54.256 | 0 | 282.832 / 260.832 | 0 / 4 / 10 |
| Guard L40, tier 10 | Complete / 6,319 | 5,217.039 / 294.196 | 8 | 68.400 / 68.400 | 7 / 4 / 0 |
| Spender L40, tier 10 | Complete / 6,403 | 6,493.023 / 349.193 | 0 | 308.112 / 280.896 | 0 / 4 / 11 |

Generation totals include capped time regeneration plus actual combat-hook gain,
excluding town restoration. Guard budget consumption was 5.112/15.343/0/19.403/0;
stored guard gain was 0/14.317/0/11.818/0 because of resource caps. Only the fresh
fixture died; all five consumed zero Potions. Callback/simulation seconds were
0.244/0.146, 0.654/0.339, 0.502/0.260, 0.548/0.313 and 0.519/0.298 respectively.
These are local timing facts, not native performance certification. Final
measurement receipt: `knight-measurements-final.json`. Runtime errors and combat
defeats have separate outcomes; no runtime deadline was classified as defeat.

## Validation and retained failures

- Final `.venv/bin/python -m tools.run_tests --workers 8 --output
  build/validation/batch-f8/run-20261003/full-suite-verified`: **2,645 passed,
  0 failures/errors/skips**, 25.032s. Every collected case executed exactly once.
  Includes 51 focused Knight cases and existing progression/equipment/service,
  immutable/fog-safe observations and scripting/lifecycle checks.
- All **43** maintained headless flows passed: campaigns 25 (plus two exact
  replays), mobility 3, natural economy 10, Set economy 5 (plus warrior replay).
  Outputs are under `isolated-flows/build/validation/`.
- **12** six-class optional-encounter fixtures match archived HEAD exactly in
  combat, ticks, deaths, completions and reward-attribution facts.
- **47** matching-class public-runtime examples passed; **23** maintained save
  layouts passed, supplemented by isolated Knight creation, character isolation,
  preset A→B→A, restart and failed-persistence tests.
- Build audit: **15** deterministic fixtures; **98** skill entries × ten ranks.
  Catalog audit: **50** affixes, **25** powers. Both passed.
- Documentation, generated controls, canonical/package correspondence and
  `git diff --check` passed. Docs check: 57 Markdown files, 47 example syntax/API
  checks, 177 Python snippets. Asset validation: **127** entries.
- Isolated final wheel built successfully. A fresh extracted-wheel process resolves
  Knight class, actor/icon aliases and all **47** packaged examples. Wheel/resource
  evidence is under `wheel-final/`; no frozen package was built or replaced.

Retained attempts: initial focused check had 302 passes/1 generated-reference
failure. First Knight collection exposed a mechanical replacement syntax error;
next checkpoint had 26 passes/17 fixture errors (missing terrain/incorrect
level-growth expectations), then 42 passes/1 incorrect point expectation.
Corrections were verified by 451 passing focused checks and later full suites.

First full suite: **2,637 executed, 5 failures** (two example distance-signature
errors, missing Knight Legendary fallback, expected asset count and a generic
passive fixture assumption). Corrected full suite: **2,644 passed**. Adding restart
cleanup/rollback coverage produced **2,645 executed, 1 failure**: the injected
exception was RuntimeError rather than the persistence boundary's PersistenceError.
The corrected injection passed its targeted check; final full suite above passes.
No failing assertion was skipped or deadline increased.

Initial five measurement fixtures stopped on the incorrect public distance call;
these remain runtime-error receipts, not combat losses. One corrected retry ran
all five; a separate final accounting pass added gross time-regeneration metrics
with identical combat outcomes. No seed/gear/rank/callback-budget tuning occurred.

## Native/frozen status and remaining limitations

Native/frozen interaction remains **pending** under the separately recorded display
limitation. There is no new evidence that desktop capability changed, so the old
handoff loop was not restarted. Headless pygame and wheel resource discovery do
not establish native/frozen acceptance. When a usable display is available, use
`.venv/bin/python -m scriptfall --user-data <new disposable directory>` and check:

1. Create Knight; verify free Strike/Guard, Resolve HUD and four slot controls.
2. Aim Guard, move without rotating it, and compare visible frontal/flank/rear hits.
3. Learn Sanctuary/Judgment; leave/re-enter the zone, apply presets, die and reload;
   verify costs/cooldowns, cancellation and no restored defense instances.
4. Load either bundled example into the buffer and explicitly Run/Reload; repeat
   these checks on a separately built frozen candidate with isolated data.

The fresh bare level-one sample died; natural 1→40 balance and native usability
remain unproven. Knight has no dedicated Legendary/Set content. Provisional values
and initialized fixture success do not establish content parity or balance.

Historical F7 discrepancies remain **E — unresolved attribution / insufficient
baseline evidence**, separately retained. This feature does not infer a writer,
data loss, harmlessness or resolution and does not reopen that investigation.
Work stops after F8.

## Starter Validation — 2026-10-05

Bounded headless check at HEAD `ecced0971307b5866d4bb54d60eef34f3f18cf7b`.
Initial index and working tree were clean. HEAD, both empty patches, initial status
and SHA-256 hashes of actual tracked files are retained under
`build/validation/knight-starter-20261005/`, alongside the disposable probe and raw
`results.json` (encounters, combat events, incoming vectors, lethal hits and terminal
states). This section is the only tracked change. Output is independently verified
Git-ignored; new databases and runtime script copies used a resolved temporary
root, never normal user-data paths. Original saves, backups, settings and Python
scripts were not modified. F7 remains **E — unresolved attribution**.

**Reconciliation.** The old “Fresh L1” fixture was `Simulation('knight', 123,
start='town', progression=Progression(1))`, with free rank-one Strike/Guard equipped,
no gear/allocation/Paragon grants, 100 HP, 60 Resolve, 60 capacity and 3/s regeneration.
It ran the maintained starter example, including target-directed Guard within 35
units, ordinary attacks, and Potion attempts below 40% only when owned. It started
with zero Potions. Tier 1, seed 123 is ordinary Ashen Catacombs, no challenge:
19 initial enemies including Fast Skeleton, Armored Zombie and Grave Warden;
full roster/positions and later spawned Skeletons are retained in raw evidence.
It naturally reached level 3; “L1” describes its start, not a locked level.

The normal title-screen host uses `Application.open`, which constructs a fresh
`SaveState`, restores it through the shared simulation and captures/saves it.
The existing `test_fresh_creation_save_reload_character_isolation` already covers
Knight grants, four slots, resource defaults, save/reload and isolation. Existing
three-run progression campaigns cover Warrior/Ranger/Mage, not default Knight;
example-runtime validation does not establish starter dungeon completion.
Both Knight examples were reviewed: the Resolve example requires its documented
level-five loadout and is not a default starter policy.

**Missing coverage.** New cases called `Application.open(new=True, class_id='knight')`
with disposable databases. All default build/vitals facts match the bare fixture:
Strike/Guard rank one in slots 0/1, two empty slots, two unspent skill points,
zero allocated attributes, no equipment, zero Potions. No extra grants, purchases,
loot pickup/equipment or build edits were made. Ordinary XP/level growth remained
active. Seeds **123, 7, 42** were selected before execution. Both policies used
identical navigation, callback cadence (six ticks), 30,000-tick limit and Potion
policy. A removes only Guard casting from the starter source; B is the unchanged
public starter example. Entry placement is headless setup, not title-screen acceptance.

| Seed | Policy | Outcome / ticks / simulation seconds | Damage dealt / received | Guard casts / guarded hits | Guard budget / stored gain / time regeneration |
| --- | --- | --- | --- | --- | --- |
| 123 | A attack | Death / 3,675 / 61.250 | 716.270 / 101.017 | 0 / 0 | 0 / 0 / 2.000 |
| 123 | B starter | Death / 3,695 / 61.583 | 716.270 / 102.045 | 5 / 4 | 5.112 / 0 / 2.000 |
| 7 | A attack | Death / 5,667 / 94.450 | 786.555 / 100.921 | 0 / 0 | 0 / 0 / 3.000 |
| 7 | B starter | Death / 5,753 / 95.883 | 824.111 / 100.888 | 6 / 11 | 10.364 / 0 / 3.000 |
| 42 | A attack | Complete / 3,619 / 60.317 | 801.285 / 91.938 | 0 / 0 | 0 / 0 / 3.150 |
| 42 | B starter | Complete / 3,115 / 51.917 | 753.821 / 89.751 | 4 / 6 | 6.881 / 0 / 3.100 |

Each death row has exactly one death; completion rows have none. Every case spent
zero Resolve and used zero Potions, with no runtime errors or rejection events.
The event/log receipts retain command rejection checks. Guard budget is consumed
at full resource even when no gain can be stored; time generation follows natural
capacity growth. These totals are not DPS comparisons.

One instrumented bare-seed-123 replay exactly matches the old 3,695-tick defeat,
damage totals, five casts/four guards and resource accounting. At tick 3,635 a
visible Grave Warden hit from `(19.808, 0)`, dot 1 against committed `(1, 0)`,
was halved to 1.472 damage. At 3,661 a Skeleton dealt 1.472 with Guard inactive;
at 3,695 the Warden dealt lethal physical damage 2.945 from the same frontal
vector, with Guard inactive and 0.900 HP remaining. This is combat defeat, not a
timeout or execution limit. The default application case reproduces it exactly.
Seed-7 A dies to Warden; B dies to a frontal Skeleton with Guard inactive.
Active-window fire hits and seed-7 rear physical hit (dot -0.479) correctly remain
unguarded. No direction/eligibility defect was demonstrated. Death returns to town
with restored HP/Resolve: seed 123 ends level 3 at 120/62; seed 7 level 4 at 130/63;
seed 42 completes at level 5 and 140/64. Town vitals are not survival HP.

**Disposition and checks.** No demonstrated starting-grant, example prerequisite,
Guard/resource or early-game correctness defect warrants source/example changes.
Design question: should an unchanged, gear-free starter policy reliably finish
ordinary Tier-1 boss encounters on seeds 123/7, or should it teach legal equipment
and build progression? This bounded check does not answer that numerical design
question or validate human reaction/readability.

Reused the F8 2,645-case complete-suite receipt and existing 43-flow/12 six-class
comparison evidence for the implemented F8 commit; source/tests remain unchanged.
Reran the focused Knight checks: **51 passed**. The repository has targeted pytest
checks, not a configured separate fast/full marker split; `tools.run_tests` collects
and verifies the complete suite. The 51-case run is a subset, not a full-suite rerun.
The first disposable probe failed at application close because direct simulation
ticks had omitted entry observation before return-to-town. Its original harness
and error are retained; one bounded harness retry observed/saved entry while its
layout existed. This is a harness correction, not a production root-cause repair;
no seed, gameplay rule or execution budget changed. Documentation and whitespace
checks were rerun after this append.

Native/frozen acceptance remains **pending**; no new desktop evidence or repeated
blocked display probe. Knight core now has sufficient automated default-starter
creation, legal XP progression, Guard accounting and completion/defeat evidence
to close this bounded validation. This does not establish natural full-game
progression, human balance/usability or release acceptance. No Git/release/version
operations or next-feature work were performed. Stop after this check.
