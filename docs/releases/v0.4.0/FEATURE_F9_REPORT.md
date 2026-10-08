# F9 Barbarian core gameplay

> Historical baseline record. Counts, outcomes and task-scope statements describe
> this report’s original run. Use [the current index](../../README.md) for present rules;
> prior results do not establish current native or gameplay acceptance.

Implemented 2026-10-05 against HEAD `22763d5a5287889fb95d2031afb6670e355cd1cf`.
Initial index and working tree were clean; actual status, HEAD and both empty
patches are retained under `build/validation/f9-20261005/`. Application **0.4.0**,
SQLite schema **16**, API **1.0** remain unchanged. Older class-documentation
schema/roster text was stale; authoritative migration/catalog code was inspected.
No migration is required: database class IDs are text, validated by the catalog.
No staging, commits, tags, pushes, publication, version/release-artifact changes
or automatic next feature. Knight balance and its closed starter validation are
unchanged. F7 remains **E — unresolved attribution**, without a new attribution claim.

## Implemented contracts

Actives: **Fury Strike, Heavy Swing, Ground Slam, Berserk**. Passives:
**Thick Hide, Measured Fury, Reckless Power**. Strike/Swing are the two free
learned/equipped level-one grants; Slam learns at three, Berserk at five. The
existing primary resource, synchronous cast/damage/effect pipeline, four shared
slots, ranks 1–10, point/free-grant accounting, attributes, three atomic presets,
equipment/stash/crafting, objectives/rewards and shared bounded Paragon are reused.

Fury: **60 base capacity**, +1 per level, **zero intrinsic regeneration**, existing
full-resource creation/load/town policy. Strike gains **10 at rank one**, +5% per
rank step, **15 aggregate maximum per action**, only from positive owner direct
hits. Monotonic source/action facts reject duplicate/old grants without storing
enemies or consuming RNG. Empty/zero/rejected/unrelated periodic/minion/self/health
payment/read actions give none. Dummy hits follow the same rules, without rewards.
Gear/Intelligence/Paragon regeneration investments still work. Costs at rank one:
Swing **20**, Slam **15**, Berserk **30**; normal rank tables apply.

Berserk pairs **+25% attack-power modifier** with **+20% eligible incoming combat
damage** in one effect, after normal damage calculation, with no reroll. Eligible
means direct damage from living current-roster visible hostiles; periodic, ground,
unknown/hidden/friendly and event-health paths are excluded. Rank-one duration is
**3s** (rank ten **5.25s**), nominal cooldown **14s**, with actual new countdown
`max(shared ranked haste/CDR result, duration + 4s)`. No active recast or permanent
extreme-haste uptime. Views/UI expose actual active time and post-window remaining
recovery separately, alongside ordinary total cooldown and current prepared costs.
Coefficients are conservative provisional commitments, not human balance findings.

Strength allocation adds +2 HP/+0.25 armor, Dexterity +0.002 crit chance,
Intelligence +1 capacity/+0.1 Fury/sec, in addition to common attribute conversion.
Final previews reuse execution formulas/caps; old profiles are unchanged.
Thick Hide adds armor, Measured Fury reduces ordinary spender costs (not Berserk),
and Reckless Power adds attack. No passive is required to generate/spend Fury.

Successful presets/manual build changes preserve existing window/countdown when
Berserk stays equipped; removing/respeccing its source cancels both sides only
**after save success**, retaining recovery. Saving a preset alone changes nothing.
Failed persistence restores build/stats/exact vitals and preserves transient state;
preview predicts removal accurately. Unequipped ranks and current Paragon survive
presets/reload. Build switching never restores HP/Fury. Death, town/map/training
reset, runtime replacement/teardown use existing cleanup/restoration, with no
persistent penalty. Active effects/actions/cooldowns are never serialized.
Ordinary gear works; no dedicated Barbarian powers/Sets are added or reassigned.
Legendary loot uses the existing bounded-core Rare fallback. Licensed Warrior/icon
aliases and existing VFX are reused. Complete contracts are in
[Class mechanics](../../gameplay/CLASS_MECHANICS.md#barbarian-core-f9).

## Actual default starter evidence

Seeds **123, 7, 42** were fixed before execution. `Application.open(new=True,
class_id='barbarian')` used newly created databases in verified resolved temporary
roots. Each starts level one, 110 HP/60 Fury, Strike/Swing rank one in slots 0/1,
two empty slots/two Skill Points, zero attributes/Paragon/equipment/Potions.
No fixture XP/gear/points or build edits. Normal XP/level growth stays active;
entry placement is declared headless setup, not title-screen acceptance. A removes
only Swing casting from B; B is the maintained starter. Shared six-tick callback
cadence, navigation/Potion policy and **30,000-tick** limit are unchanged.

| Seed | Policy | Outcome / ticks / final level | Dealt / received | Eligible Fury / stored / spent | Strike / Swing casts |
| --- | --- | --- | --- | --- | --- |
| 123 | attack | combat death / 3758 / 4 | 705.516 / 111.977 | 480 / 2 / 0 | 48 / 0 |
| 123 | starter | completed / 7537 / 5 | 1031.238 / 63.802 | 330 / 252 / 280 | 33 / 14 |
| 7 | attack | combat death / 5593 / 4 | 773.667 / 110.351 | 510 / 3 / 0 | 51 / 0 |
| 7 | starter | completed / 3805 / 5 | 798.357 / 49.080 | 240 / 221 / 240 | 24 / 12 |
| 42 | attack | completed / 3805 / 5 | 813.541 / 105.680 | 530 / 3 / 0 | 53 / 0 |
| 42 | starter | completed / 4459 / 5 | 843.825 / 53.784 | 260 / 223 / 240 | 26 / 12 |

Each defeat has one death, each completion zero. All cases have zero rejected
skills, runtime errors, time regeneration and Potion use. Attack-only pool waste
explains small stored gains; eligible hits still consume their action opportunity.
Town restoration is excluded from generation metrics. Starter policies clear all
three sampled seeds; attack-only defeats are combat deaths, not deadlines/harness
failures. No mechanics/start-grant/example defect or numerical buff was required.
These samples do not establish every-seed clears or full natural progression.

## Controlled builds (initialized, not natural progression)

Both start **level 20**, seed **123**, ordinary **tier 3**, no gear/Potions/Paragon,
all four equipped skills **rank 3**, Strength **10**/Intelligence **9** allocations.
A: Strike/Swing/Measured Fury/Thick Hide; B: Strike/Swing/Berserk/Reckless Power.
Legal ordinary learning/upgrades/allocation commands configure fixtures. Normal
XP remains active; both finish level 23. Same navigation/cadence/limit.

| Build | Outcome / ticks | Dealt / received / deaths | Eligible / stored / spent Fury | Additive regen | Berserk casts / active seconds | Callback ms/call / simulation ms/tick |
| --- | --- | --- | --- | --- | --- | --- |
| controlled | completed / 6091 | 2583.929 / 63.777 / 0 | 275.000 / 148.980 / 167.200 | 30.220 | 0 / 0.000 | 0.389 / 0.042 |
| burst | completed / 6013 | 2868.182 / 61.686 / 0 | 253.000 / 242.915 / 304.000 | 73.085 | 4 / 14.400 | 0.432 / 0.042 |

Both cast Swing ten times, with no rejections/runtime failures/deaths. Callback and
simulation times are wall-clock diagnostics, not balance scores or formal
performance certification. Initial and final measurement receipts reproduce all
eight gameplay outcomes/totals exactly; final adds eligible-budget event evidence.

## Validation and retained attempts

Commands use project `.venv/bin/python`. There is no configured fast/full marker
split; focused pytest selections are subsets. Final complete suite uses
`-m tools.run_tests --workers 8 --output build/validation/f9-20261005/full-suite-verified`.

- Final **2,775 passed**, 0 failures/errors/skips, **26.291s**; every collected
  case executed once. Includes **55** focused Barbarian cases. The 555-case
  integration subset also passed.
- **43** maintained flows passed: `tools.campaigns` 25 (plus two exact replays),
  `tools.mobility_parity` 3, `tools.natural_economy_campaigns` 10,
  `tools.set_economy_scenarios` 5 (plus Warrior replay).
- `tools.validate_examples`: **49** matching-class examples;
  `tools.save_layouts`: **23** current-schema layouts.
- `tools.build_audit`: **15** deterministic fixtures, **105** class skill entries
  × ten ranks; `tools.catalog_audit`: **50** affixes/**25** powers.
- **14 seven-class** fixed optional-encounter fixtures exactly match read-only
  archived HEAD, including all **12** prior six-class cases and two added Knight
  cases. Source-import paths were verified; no expected combat totals changed.
- Assets: **132** entries. Canonical/package examples and generated API/controls,
  documentation and whitespace checks pass. Catalog counts intentionally rise
  47→49 examples, 98→105 skill entries, 127→132 asset aliases.

Retained attempts: first Barbarian run **23 passed/28 failed**, exposing the new
hook's over-broad replacement (uninitialized gain on Berserk) and an incorrect
fixture equipment member. Corrected **51 passed**, then **55 passed** after added
persistence/UI/cap checks. A subset command used the nonexistent
`tests/test_presets.py`, collected no tests, and was corrected to
`tests/test_build_presets.py` (**555 passed**). Initial complete suite executed
**2,775**, with **2 catalog-only failures** (2,773 passed): new bounded-core roster
and historical hash membership. The old expected hash was preserved; only new
Barbarian membership was excluded from historical content, matching existing
Summoner/Knight treatment. Nine corrected catalog checks passed; the next full
suite passed **2,775**. The final full run above followed an explicit strengthening
of the kill test to assert exactly-once **Paragon XP and Purge progress**; its
55-case subset also passed. No deadline widening, skipped failures or removed
assertions. Initial/final measurement runs both completed successfully with exact
gameplay reproduction. Archive preparation initially used an older host Python
without `tarfile` data-filter support; nothing extracted, then project Python
completed the isolated read-only archive. No other flow/comparison retries.

Raw evidence stays in the independently verified Git-ignored F9 output root.
Test databases use disposable pytest paths; flow tools run in a fresh cwd with
explicit isolated user-data environment and read-only canonical scripts. Actual
creation/measurement fixtures assert resolved temporary database containment.
No original saves/backups/settings/player scripts were execution inputs or writes.
This verifies current isolation independently of unresolved historical F7 evidence.

## Examples, docs and acceptance limits

At most two new public examples: [legal starter](../../../scripts/examples/barbarian_starter.py)
and [level-five burst](../../../scripts/examples/barbarian_berserk.py), with verified
F7 catalog prerequisites and matching bundled resources. Neither automatically
loads/runs, edits builds or overwrites player.py. README, class/build/skill guides,
example/tool guides and generated API reference document actual contracts.

Native/frozen usability and packaged certification remain **pending**. Existing
unchanged display-blocked evidence was not repeatedly probed; offscreen asset/HUD
checks are automated coverage only. No frozen/release artifact was overwritten.
When a real display is available, use the verified `--user-data` syntax with a
new disposable root and launch `.venv/bin/python -m scriptfall`:

1. Create/select Barbarian; check starter slots, HP/Fury labels, example prerequisites.
2. Manually generate at zero Fury, spend Swing, test range/resource rejections and Slam slow.
3. At legal level five check Berserk benefit/drawback, active/recovery labels and expiry;
   verify source removal/preset failure preserves the paired-effect contract.
4. Check preset preview/apply, save/Continue/character switch, death/town cleanup and
   explicit example loading; repeat with a separately prepared frozen candidate.

Stop after this playable Barbarian core. No next-feature work is started.
