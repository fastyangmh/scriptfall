# Feature F11: dedicated Legendary powers

> Historical baseline record. Counts, outcomes and task-scope statements describe
> this report’s original run. Use [the current index](../../README.md) for present rules;
> prior results do not establish current native or gameplay acceptance.

HEAD remains `1cb5bd83f10bc93891c05455461c806834a972d9`. Initial staged and
unstaged baseline was clean. Actual archived collection: **2,921 tests**; nine
classes, schema **16**, scripting API **1.0**, application **0.4.0**, 51 examples
and 25 powers. F11 adds exactly eight powers using existing item IDs, eligibility,
StatusEffect clocks, stats, crafting, persistence and combat commands. No version,
Set, class, slot, currency, release candidate or historical report changes.

## Exact additions and eligibility

| Class | Stable ID | Trigger and bounded effect |
| --- | --- | --- |
| Summoner | `bound_concord` | Positive owned Spirit hit on the same enemy within 2s of a positive owned Guard hit; Guard must remain alive/owned. Consume marker, grant owner +4 Mana regen/s for 2s; once per 4s. |
| Summoner | `regrouping_stride` | Accepted Regroup grants existing owned minions +50% movement speed for 2s; once per 6s. Focus and new summons do not inherit it. |
| Knight | `guarded_rebuke` | First positive frontal physical Shield Guard prevention per guard primes one damaging cast for +35% damage within 2s. |
| Knight | `sanctified_advance` | Accepted Sanctuary primes one damaging cast for +30% damage within 3s; one opportunity per cast. |
| Barbarian | `berserk_economy` | Each accepted Heavy Swing costs 50% less Fury during active Berserk; ordinary cooldown, duration, recovery and incoming drawback remain. |
| Barbarian | `measured_slam` | Each accepted Ground Slam costs 25% less Fury outside Berserk; ordinary cooldown remains. |
| Assassin | `patient_followthrough` | Authoritative positive primary consumption of a ready owned Mark primes one subsequent damaging cast for +25% damage within 2s; remaining multihits of the consuming cast do not use it. |
| Assassin | `measured_reserves` | Accepted Measured Step grants +4 Energy regen/s for 2s; one refreshable effect per cast, ordinary cost/movement validation/cooldown. |

All eight start at item level one and require their matching class for activation.
All support existing armor/accessories; Summoner also supports staff/wand/focus,
the other three sword/axe/shield. Normal generation filters by class/type/level.
Unsupported equipment keeps the existing Rare fallback. The
[generated 33-power catalog](../../../API_REFERENCE.md#legendary-power-catalog)
includes every exact tooltip and supported type.

## Stacking, lifecycle and transactions

Canonical equipment policy is one activation per unique power ID, independent of
slot order; two equipped copies do not multiply effects. Item and stats views
show class-inactive and duplicate states. Off-class items keep their exact power
identity and ordinary stats. Stash is character-local and rejects foreign-owner
commands. Existing Forge replacement is deliberately class-neutral: an unlocked,
type/level-eligible off-class power may be explicitly attached, but cannot activate.

Different Knight primes multiply (1.35 × 1.30) once together. Summoner gates are
independent; regrouping neither attacks nor procs Concord. Barbarian cost conditions
are exclusive. Assassin Step regeneration coexists with the Mark followup without
consuming it. No interaction automatically casts, summons, consumes another Mark,
generates Fury/Resolve, or loops damage.

Guard uses the already resolved guarded-hit outcome; Mark uses the primary
consumption outcome after the consuming cast. Minion attacks use owned actor/action
sequence identity; replay cannot renew a marker or reward. Mark grant and use each
have one authoritative telemetry outcome, including same-duration reprime. No new
RNG draw or second damage calculation detects any power. Rejected actions award
nothing; observation/preview calls remain immutable and do not proc.

Normal effect clocks expire buffs/markers/gates. Unequip, owner death, run/training
reset and teardown remove F11 state; discarded minions are not retained for dedup.
Successful skill/preset applications, attribute changes/resets and Paragon changes
clear F11 transients after persistence succeeds. Failed transactions preserve
previous effects, minions, resources and stats. Final preset/attribute/Paragon
previews exclude the modifiers that successful application clears. Presets still
exclude gear; saving a recipe alone does not alter combat state.

Schema remains **16**. Items already serialize stable power IDs generically.
There is no migration, retroactive attachment or load-time reroll. Effects and
cooldown gates are combat state, absent from saves. Public scripts inspect existing
item/equipment/power views; no recommendation or automatic equipment API was added.

## Controlled three-way comparisons

Fixed seed seven, rank-one level-40 skills, zero attributes/Paragon, identical
Legendary ring base/rolls/modifiers and identical scripted 12-second immortal-dummy
encounter per class. Columns follow **no dedicated power / Power 1 / Power 2**.
All twelve fixtures complete the declared encounter, with zero deaths/potions.
They are initialized comparisons, not natural progression or human balance proof.

| Class | Total damage | Intended mechanic |
| --- | --- | --- |
| Summoner | 2623.192 / 2623.192 / 2623.192 | Activations 0/3/2; Concord gives 6s bonus regen; peak minion speed 90/90/135. Nine Focus/Regroup orders and 1156.5 minion damage in every arm. |
| Knight | 843.350 / 907.645 / 868.400 | Two qualifying guards in every arm; power activations 0/2/2 (grant/use), spending 90 Resolve in every arm. |
| Barbarian | 1874.575 / 1874.575 / 1874.575 | Fury spent 120/110/116.25; capped explicit generation 105/95/105; Berserk active 3s in every arm. Three fixed cooldown rejections per arm award nothing. |
| Assassin | 833.625 / 944.775 / 833.625 | Two Marks matured/consumed, none expired; Energy spent 72 in every arm. Activations 0/4/2; Step power gives 4s bonus regen. |

Incoming damage is 16.941 per Knight arm and zero elsewhere. Capped ordinary tick
regeneration totals are 54 Mana, 34.5 Resolve, zero Fury and 72 Energy per arm;
regen powers change recovery timing/windows but these fixtures reach capacity.
Duration is measured; table values are total damage, not mislabeled DPS. All twelve
comparisons require exact independent replay. Final **15** previous-class combat
fixtures and **four** zero-dedicated-power class fixtures match archived HEAD
exactly; all **25** legacy power definitions match, with unordered type sets
compared semantically. Set definitions/behavior remain covered and unchanged.

## Validation and initial failures

Final `.venv/bin/python -m tools.run_tests --workers 4 --output build/validation/batch-f11/full-suite-final`:
**3,051 passed**, zero failures/errors/skips; every collected case executed once.
F11 focused file: **122 passed**. Relevant preview/transaction regression subset:
**437 passed** before final telemetry/Forge coverage. Initial complete suite was
**3,041 passed** before those final checks.

Maintained validation: **43** headless flows (25 campaigns, three mobility parity,
ten natural economy, five Set/economy), **51** matching-class public-runtime
examples, **23** current-schema save layouts, **15** build fixtures, **112** skills
× ten ranks, **50** affixes/**33** powers through extraction/application/equipment
and persistence. API Markdown copies, all 51 canonical/bundled examples, required
license resources and controls generation correspond. Final documentation check
also validates this report; no public examples were added.

Initial failures were retained and corrected: existing proc test double missing
its new hook (200 passed/one failed); new fixture constructor omissions (62/16);
service fixture Wallet/sequence/persistence setup errors (98/8 checks, then 106
passed); a wrong focused filename; unconditional cleanup of unrelated stat effects
(409/28, corrected 437); an incorrect new Forge-rejection assumption (114/8,
corrected 122). Measurement setup first used the wrong TrainingView field and
referenced new IDs against old HEAD; corrected initialized neutral fixtures replay
exactly. A repr-only comparison differed in unordered set order. The isolated
controls check lacked its cwd-relative docs path; unchanged root-cwd retry passed.
No tolerances, execution deadlines or tick budgets were widened; no skips or
meaningful assertions were removed, and no combat goldens were rewritten.

Receipts, original failures and bounded corrections remain under ignored
`build/validation/batch-f11/`, including final suite XML/summary, exact HEAD
comparisons, three-way results and isolated maintained-flow receipts. Flows use
fresh temporary cwd/user-data directories; scripts are canonical read-only inputs.
Original saves/backups/settings/player scripts were neither read as test inputs
nor modified. No prior integration artifact was overwritten.

## Native/frozen status and limits

Native/frozen interaction remains **pending**. No blocked desktop probe was
repeated, and no integration candidate was rebuilt. The older F10 candidate does
not certify packaged F11. Historical F7 attribution remains **E — unresolved**.

Focused checklist for a real desktop, using a new disposable user-data root:

1. Inspect all eight tooltips, class restrictions and duplicate equipped labels;
   check stable carried/stash/equipped identity and Save/Continue.
2. Exercise Guard/Spirit timing and Regroup speed/expiry, frontal-only Guard and
   Sanctuary opportunities, Berserk/calm spender costs and unchanged drawback,
   ready-Mark followup and legal/blocked Measured Step regeneration.
3. Check unequip, death/run/reset, successful and failed build/preset changes;
   repeat on a separately prepared F11 frozen candidate when available.

Initialized short encounters do not establish drop frequency balance, long-run
build viability, human readability or packaged acceptance. Stop after F11; Git
and release operations remain manual, with no staging/commit/tag/push/publication.
