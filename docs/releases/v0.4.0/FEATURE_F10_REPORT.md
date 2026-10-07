# F10 Assassin core gameplay

> Historical baseline record. Counts, outcomes and task-scope statements describe
> this report’s original run. Use [the current index](../../README.md) for present rules;
> prior results do not establish current native or gameplay acceptance.

Implemented 2026-10-05 from HEAD `d71ba7a58b7b53029ddc2064e0b3b39a1f8b4bdb`.
The actual index/worktree were clean; HEAD, status and both empty patches are
retained in ignored `build/validation/f10-20261005/`. Source remains **0.4.0**,
schema **16**, API **1.0**. The F9 report and authoritative catalogs, ranked
casts, Rogue/status/proc paths, movement, transactions, observations, progression
and text class-ID persistence were inspected. No migration is needed. No Git,
release/version or prior-artifact operation was performed. Barbarian's definitions
and balance are unchanged. F7 remains **E — unresolved attribution**.

## Playable contract

Nine playable classes. Assassin actives: **Assassin Cut, Patient Mark, Precision
Strike, Measured Step**. Passives: **Patient Focus, Energy Reserve, Light Footwork**.
Cut/Mark are legal free level-one grants in slots 0/1; two empty slots and the
ordinary two Skill Points remain. Precision learns at three, Step at five.
Energy starts **70 capacity / 7 per second**; ranked costs at one are **0/8/18/10**.
Normal gear, allocation and Paragon effects remain; there is no second meter.

One current-owner/run mark targets a visible hostile or training dummy within
**100 units**. It prepares **1 simulation second**, then offers **2 seconds** ready.
Active recasts reject without replacement/spend. The first positive owner primary
Cut/Precision hit on that selected target adds **75% resolved damage** once.
Range 20/24, geometry, armor and critical validation remain ordinary; no execute.
Preparation attacks do ordinary damage. Multi-hit actions amplify one hit only;
DoT, procs, other area/chain victims, summons, self damage/payments and rejected
or zero-effect actions never consume. One damage calculation/RNG roll enters the
shared `apply_damage` boundary; ownership clears before downstream proc/reward
hooks. Queue order follows clock advance; ready/end boundaries are tested.

Rogue actually uses Energy, three Combo Points, poison/traps and point-spending
finishers. Assassin instead commits to one finite opportunity. No stealth,
facing redesign, dual wield, extra slots, damage types or content/cap expansion.

Ranks 1–10 and paid/free accounting reuse existing gates. Patient Focus adds up
to .75s ready time; preparation never shortens. Energy Reserve adds up to 4.5/sec;
Light Footwork adds up to 15% movement through the normal resolver. All need one
of the same four slots. Allocation-only Strength adds 2 HP/.25 armor per point,
Dexterity .005 critical damage, Intelligence 1 capacity/.1 regeneration, alongside
common conversion. Final previews use execution caps/rounding. Other eight
profiles and shared Paragon nodes/reward limits are unchanged.

Timing/bonus are cast snapshots; ordinary strike stats remain live. Successful
skill, preset (even identical), attribute or Paragon changes cancel the mark only
**after save success**; failure restores build/vitals/exact mark and preserves
unrelated pending autosave work. Saving/previewing presets is pure. Cooldown and
resource policies remain ordinary. Transient references/timers never persist;
death, target loss, expiry, run/map exit, training reset, switch/restart/teardown
clean up. IDs replace enemy references. Kills use exactly-once loot, XP, Paragon
and Purge handling; mark events do not progress objectives.

`player.mark` is an immutable factual timer or None; hidden targets have no public
ID/position/HP. HUD shows preparing/ready time and a ring only on visible targets.
Normal slots/controls expose costs/cooldowns/rejections and effective Build facts.
No free mark key or strategy oracle. Existing Rogue licensed sprite/icon aliases
and VFX are reused. Equipment, stash/protection/crafting/optional content stay on
shared paths. No dedicated Assassin Legendary/Set content; Legendary rolls use
the existing bounded-core Rare fallback rather than Rogue powers.

## Real default starter measurements

Seeds **123, 7, 42** were fixed before execution, with the inherited **30,000-tick**
limit and six-tick callback cadence. `Application.open(new=True,class_id='assassin')`
uses resolved disposable databases: level one, **88 HP/70 Energy**, Cut/Mark rank
one, two Skill Points, zero equipment/attributes/Paragon/Potions. Tier one, no
fixture XP or build edits. Entry placement is headless setup; ordinary XP/growth
remain enabled. Attack policy removes only mark casting from the public starter.

| Seed | Policy | Outcome / ticks / final level | Dealt / received | Applied / matured / consumed / expired marks | Energy spent |
| --- | --- | --- | --- | --- | --- |
| 123 | attack | death / 5167 / 4 | 755.496 / 89.008 | 0 / 0 / 0 / 0 | 0 |
| 123 | starter | death / 5189 / 4 | 806.871 / 88.974 | 10 / 5 / 5 / 5 | 80 |
| 7 | attack | death / 2951 / 4 | 708.827 / 90.690 | 0 / 0 / 0 / 0 | 0 |
| 7 | starter | death / 6473 / 4 | 805.502 / 90.048 | 8 / 7 / 7 / 1 | 64 |
| 42 | attack | complete / 3109 / 5 | 718.419 / 79.995 | 0 / 0 / 0 / 0 | 0 |
| 42 | starter | complete / 4585 / 5 | 847.746 / 85.804 | 9 / 6 / 5 / 4 | 72 |

Each death case has one death; completions zero. Qualifying bonus hits exactly
match consumed marks. All six have zero skill rejections/runtime failures/Potion
use. Expired counts include target/owner/run cleanup. Combat defeats are retained;
no buff, seed selection, skip or deadline expansion forces successful clears.

## Controlled builds (initialized, not natural progression)

Both: **level 20, seed 123, tier 3**, no equipment/Potions/Paragon, Strength **10**
and Intelligence **9**, four equipped skills rank **3**. Initial current HP/Energy
**259/70**, capacity **79** (allocation does not refill); normal XP reaches 23.
A slots Cut/Mark/Precision/Focus; B Mark/Precision/Step/Reserve, with the normal
unequipped rank-one basic fallback. Legal paid investment is 10/11 points,
remaining points 30/29. No extra points are granted. B repositions during
preparation, then resumes ordinary pursuit; its regeneration is 9.7/sec versus
A's 7.9/sec. Neither script guarantees an enemy's behavior or a successful window.

| Build | Outcome / ticks | Dealt / received / deaths | Applied / matured / consumed / expired | Energy spent / regen stored | Precision / Step casts |
| --- | --- | --- | --- | --- | --- |
| preparation | complete / 5815 | 2996.479 / 89.828 / 0 | 9 / 5 / 5 / 4 | 119.700 / 128.700 | 3 / 0 |
| mobile sustain | complete / 5743 | 3169.426 / 73.040 / 0 | 9 / 5 / 5 / 4 | 260.300 / 269.300 | 9 / 4 |

Both have five qualifying bonus hits, zero rejections/runtime failures. These are
controlled tactical samples, not equal-DPS requirements or human balance claims.
The first B policy never used Step; its retained results are 5701 ticks,
3204.639/70.737 damage and 214.700 Energy spent. The final public example instead
retreats during preparation and exercises four legal movements. Starter/A totals
reproduce exactly across retained completed runs.

## Validation and retained attempts

Final complete command uses `.venv/bin/python -m tools.run_tests --workers 8
--output build/validation/f10-20261005/full-suite-verified`. There is no configured
fast/full marker split; focused selections are subsets.

- Complete suite: **2,912 passed**, zero failures/errors/skips; every collected
  case executed once in **35.434s**. **62** focused Assassin tests pass, including offscreen
  actor/VFX/HUD, fog, same-tick/multi-hit/recursive-proc, transaction, isolation,
  Paragon/resource and exactly-once objective/reward coverage.
- **43** maintained flows: campaigns 25 (+two replays), mobility parity three,
  natural economy ten, Set economy five (+Warrior replay).
- **51** matching-class examples; **23** maintained save layouts.
- Build audit: **15** deterministic fixtures and **112** class skill entries ×
  ten ranks; catalog audit **50** affixes/**25** powers. **137** asset entries.
- **16** fixed optional-encounter comparisons across the previous eight classes
  exactly match a disposable read-only HEAD archive. Source imports were verified.
- Example synchronization, generated API docs, local documentation/snippets and
  whitespace checks pass. Metadata grows 49→51 examples, 105→112 ranked entries,
  132→137 asset aliases. Historical rank hash remains unchanged; Assassin is
  excluded from historical membership like previous bounded additions.

Retained initial attempts: edit helper missing its Path import; broad text edit
indented the secondary-proc branch incorrectly (two collection errors), corrected
before gameplay checks. First old-class/catalog subset: **316 passed/one failed**
for generated API docs, corrected by generation. First Assassin subset:
**49 passed/four failed**: a real missing training counter, plus incorrect fixture
calls to effect advance/public API and fog setup; corrected **53 passed** before
additional coverage. First starter measurement stopped with a real Legendary
loot fallback failure; fixed narrowly, with original traceback retained.
First complete suite: **2,901 passed/five failed**, no errors/skips: unsynced
canonical/bundled catalog (two failures), new asset count, mark's rank-table/fixed
preparation expectation and hook-only passive expectation. Corrected assertions
retain actual effect checks. First flows passed 43/layouts/catalog but examples
failed catalog synchronization and rank audit exposed Step's unchanged rank two;
Step now uses the established movement cooldown progression. Correction subset
**309 passed**. Later focused subset **249 passed/one failed** caught missing
presentation VFX entries; corrected **250 passed**. Initial comparison runner
omitted the measurement module's class tuple; corrected run matches all 16.
An intermediate full suite passed **2,912** before final example refinement;
final verified suite/flows follow it. No removed meaningful assertions, budget
widening or skips. Original logs and bounded retry outputs remain in ignored data.

Flows run in fresh temporary cwd/user-data roots with canonical scripts as
read-only inputs; databases/scripts for measurements use verified temporary
containment. Original saves/backups/settings/player scripts are not execution
inputs or writes. This independently verifies current isolation without resolving
historical F7 attribution. No prior validation/release artifact was overwritten.

## Examples, documentation and native status

Exactly two new public examples: [starter](../../../scripts/examples/assassin_starter.py)
and [mobile sustain](../../../scripts/examples/assassin_mobile.py), in canonical
and bundled F7 catalogs with verified legal prerequisites. Neither automatically
runs/loads or overwrites player.py. README, class/build/skill guides, scripting/API
references and example/tool guides document the actual contracts.

Native readability, human balance and frozen/package certification remain
**pending** under the recorded unchanged display limitation; no repeated display
probe or frozen build occurred. Offscreen checks do not replace acceptance.
When a desktop becomes available, verified syntax is
`.venv/bin/python -m scriptfall --user-data <new-disposable-directory>`:

1. Create Assassin; inspect Energy, Cut/Mark starter slots, slot keys and focus.
2. Mark visible enemy/dummy; check preparation/ready labels, one bonus, rejected
   recast, expiration and fog-safe ring/timer. Test zero-Energy basic attack.
3. At legal levels three/five check Precision range/cost, Step walls/fog/cooldown,
   passive/rank/attribute previews and explicit example loading.
4. Check preset save/apply/failure, death/town/run cleanup, save/Continue/switch;
   repeat on a separately prepared frozen candidate.

Stop after the playable Assassin core. No subsequent feature is started.
