# Scriptfall Stabilization Batch C2

> Historical baseline record. Counts, outcomes and task-scope statements describe
> this report’s original run. Use [the current index](../../README.md) for present rules;
> prior results do not establish current native or gameplay acceptance.

Boss mechanics and counterplay validation is complete at the domain/public-runtime
level. **No production balance change is justified by this bounded sample.**
Bare level-40 starter duels remain forgiving, including isolated Trial-15 Bosses;
observable spatial and defensive responses nevertheless have measurable benefits.
Native/frozen engineering acceptance and human playtesting remain pending.

## Source identity and boundaries

Started 2026-10-02 (Asia/Taipei), HEAD
`f57e2b7ef8336f7fd2ab04b76dadfeabea56a8c6`, with **16 staged C1 paths** and no
unstaged changes. HEAD alone is not the tested baseline. Ignored
`build/validation/batch-c2/start-identity.json` records actual file SHA-256 hashes
and status; `start-index.patch` and `start-working.patch` preserve the starting
diffs. Source version **0.4.0**, persistence schema **11**, scripting API **1.0**
were verified from their authoritative modules, not the report directory.

C1's full 1,598-test receipt, 20 deterministic measurements, 42 public examples,
and B1/B2 lifecycle/death guarantees were reused; no full starting suite was run.
Every production source hash matches C1's final identity and the C2 starting
snapshot. New work is one measurement tool, 12 contract tests, gameplay/tool
documentation and this report. Existing staged bytes/index are preserved.
No Git mutation, version/release operation, cleanup, original database/script
write, saved-build alteration or C3 execution occurred. Generated fixtures use
temporary directories; maintained headless tools ran with separate output trees,
retaining prior validation receipts.

## Audit and provisional design goals

Actual paths inspected: monster definitions/spawning/AI; simulation basic-action,
damage/death/reward paths; progression/Trial modifiers; immutable/fog-safe views;
hazard presentation; public examples and maintained fixture runners.

Before coefficients were considered, goals were: preserve committed escapable
Tyrant circles; make Warden source-versus-add priority and ordinary defense
worth considering; retain lower-tier accessibility and bounded state. No equal
DPS/clear-time, compulsory undergear death or predetermined health multiplier
was a goal. No AI architecture change was proposed.

| Mechanic | Observable cue | Response | Cost of ignoring it |
| --- | --- | --- | --- |
| Warden ordinary physical melee | Visible reach/position/cooldown | Kite, defend/Counter, damage source | Repeated melee damage |
| Warden summons | Visible action event/new visible Skeletons; no advance warning | Kill source or threatening adds, kite | Additional damage; indiscriminate add-first play can extend exposure |
| Tyrant fixed ground blast | BLAST circle: fixed center, radius 32, one-second timer | Move outside and stay out until expiry; mobility/defense/source kill | Double-power fire hit inside the circle with clear sight |
| Tyrant ordinary fire/retreat/reposition | Visible position/cooldown and actual movement | Break sight, approach during useful windows, budget defense | Fire damage and pursuit time |

Both Bosses: base HP 180/AP 3/attack speed 1/detection 112. Warden:
armor 8/speed 26/reach 20. Tyrant: armor 6/speed 24/fire resistance 30/reach 90.
Ordinary attacks resolve immediately at the live target, then use `1 / speed`
cooldown. They have no committed attack windup or projectile collision.

Warden starts summoning after two active AI seconds, then every five, up to two
walkable horizontal neighbors per wave and six lifetime adds including dead
ones. There is no prep/recovery pause. Adds use source level/tier/Trial with
Skeleton stats, not Boss-only scaling; they survive source death.

Tyrant's first blast acquisition is after three active seconds with clear sight;
the player-position aim locks immediately. At one-second expiry, inclusive
radius/center-to-player LOS determines a single 2× AP fire hit through ordinary
resistance/defensive resolution. It continues moving/shooting while warning.
Five seconds after resolution precede the next acquisition. Reposition starts
after four seconds, repeats every six, chooses a legal unoccupied nearby offset
farthest from the player, and does not move a committed blast. No dedicated
recovery pause or general interrupt framework exists. Slows affect movement;
source death cancels preparation/future waves. Legacy idle/perception/distant
return gates can pause clocks, so these are active AI times. Run teardown clears
brains, effects and hazards.

HP factor is `1 + .07(M−1) + .12(T−1) + .12C`; AP factor is
`1 + .035(M−1) + .08(T−1) + .06C`. Tier Boss level is the upper endpoint;
Trials use tier 7 and `M=36+2C`. No timer/radius/reach scaling. Presentation and
Python use the same immutable fog-filtered hazard facts. Visible enemy snapshots
and begun-action events expose current facts, not future summon clocks/targets.
Detailed rules and counterplay are now in `docs/gameplay/MONSTERS.md`.

## Historical construction and legal matrix

The supplied historical conditions were reproduced with the current maintained
Simulation/spawning paths: level 40, full HP/resources beside the Boss (12 units),
no equipment/Potions, default free rank-one learned skills and first four slots,
ordinary public `player.attack`, initial other monsters removed, AI/blasts/later
summons retained. Seed 123; ten tier-10 and ten Trial-15 isolated duels, covering
both Bosses/all five classes. Trial unlock history is declared initialization,
not earned progression. Historical seed/tier/numerical receipts were not supplied;
these explicitly selected current difficulties are **not an exact historical
numeric replay** or a complete Trial clear.

| Class | Bare HP | AP | Armor | Max resource | Repeating basic skill |
| --- | ---: | ---: | ---: | ---: | --- |
| Warrior | 568 | 73.5 | 49 | 60 | slash |
| Ranger | 397 | 112.5 | 4 | 80 | basic_shot |
| Mage | 343 | 112.5 | 0 | 256 | fireball |
| Rogue | 439 | 114 | 5 | 70 | quick_strike |
| Martial Artist | 495 | 75.5 | 28.5 | 99 | jab |

Attack is the existing repeating first-starter skill action: auto-approach,
ordinary ranked cast/resource/cooldown semantics, not an invented resource-free
weapon hit. Rogue/Martial Artist learn six free starters but equip four. Full
actual ranks/slots/stats/equipment/seed/damage/HP/resource/special counters are
retained per row in `duels-final.json`.

Paired matrix: Warrior Defensive and Martial Counter, level 40/Trial 15, both
themes/seed 123, same fixed gear/ranks/slots/Potion policy across attack-only and
cue-responsive runs (12 duels). Reuses `density_scenarios.initialize`: legal
four-slot builds, rank-five equipped skills, source-level-57 generated gear
(slot seeds 100–108), five existing enhancements, fixture Legendary powers,
no Sets/Potions. Source IDs/affixes/slots appear in each receipt. Responsive
policy observes only public enemies/hazards/path/walkability, defends against
visible threats, removes nearby threatening adds and holds outside a warning.
It runs every .1 second; blast movement begins .3 or .6 seconds after detecting
danger. Defensive decisions are sampled every .1 second, not delayed by those
blast-specific values. These are robustness probes, not simulated humans.

Four additional bare Warrior duels use the same tier-10 fixture with .3/.6-second
blast reactions. Total final isolated matrix: **36**, one sample per cell.

Complete matrix: **12**, preserving every initial placement and ordinary
encounter composition. Warrior Defensive/Martial Counter at level 20/tier 3,
both themes/seed 123 (four); Warrior Defensive level 40/tier 10, both themes/seeds
7 and 123 (four); Martial Counter level 40/Trial 15, both themes/seeds 7 and 123
(four). Lower/normal gear is the existing nine source-level-37 benchmark items;
Trial gear is source 57/enhancement 5. Equipped skills are rank five. Existing
public build scripts explore/interact/collect currencies with fixed gear/no
Potions. This complements isolated duels; it is not a paired-policy comparison
or natural level-1→40 progression. Complete encounter measurements include
pre-town health/resource, Boss-defeat health/resource, initial population,
damage by source, peaks, deaths and runtime failure separately from defeat.

## Measurements and interpretation

Every final duel defeated the Boss; zero deaths, Potions or runtime failures.
Bare attack-only results below are duration/received damage (one sample each):

| Class | Tier-10 Warden | Tier-10 Tyrant | Trial-15 Warden | Trial-15 Tyrant |
| --- | --- | --- | --- | --- |
| Warrior | 8.42s / 125.76 | 8.65s / 114.51 | 12.62s / 279.67 | 12.27s / 237.41 |
| Ranger | 4.82s / 80.08 | 4.82s / 72.87 | 7.22s / 182.80 | 7.22s / 139.65 |
| Mage | 4.82s / 67.66 | 6.02s / 83.28 | 7.22s / 163.98 | 9.02s / 153.62 |
| Rogue | 5.02s / 84.27 | 4.82s / 72.87 | 7.02s / 167.76 | 6.82s / 125.69 |
| Martial Artist | 8.57s / 145.82 | 8.40s / 114.51 | 12.17s / 309.04 | 12.60s / 237.41 |

| Same-build Trial-15 pair | Attack-only duration / received | Responsive .3s duration / received | Special result |
| --- | --- | --- | --- |
| Defensive/Warden | 2.82s / 16.82 | 2.92s / 15.19 | Two summons in both |
| Defensive/Tyrant | 2.42s / 26.86 | 2.52s / 26.86 | Defeated before either first blast |
| Counter/Warden | 3.92s / 29.81 | 4.32s / 23.30 | Two summons in both |
| Counter/Tyrant | 4.28s / 62.66 | 4.02s / 33.12 | One resolved hit → one resolved spatial miss |

.6-second reactive pairs produce the same received damage and rounded times in
these geared cells. The Counter/Tyrant response avoids a resolved blast rather
than merely killing/canceling its source. The stronger Defensive build bypasses
that window; it establishes no avoidance/readability result.

Bare Warrior/Warden add-first play costs **15.62s/143.22**, versus
**8.42s/125.76** when focusing source: prioritization has a tradeoff, not a universal
add-first optimum. Bare Tyrant response takes 10.85/.3 or 10.83/.6 seconds,
receives 114.51 in both and spatially misses **two resolved blasts**, versus one
hit in attack-only. Longer shot exposure offsets avoided special damage.

All twelve complete encounters clear without deaths/runtime failures/Potions.
Lower received damage spans **8.57–30.54**, tier 10 **74.61–117.57**, Trial 15
**124.77–159.24**. Initial non-Boss enemies contribute most damage in the selected
high fixtures. Warden summons contribute 2.73 per tier-10 sample and 4.75 per
Trial-15 sample. Most selected Bosses die before a first blast; Trial-15 Infernal
seed 123 starts one warning canceled by source death. This is not counted as
avoidance. Complete pre-town health spans 518.12–763.39; `hp` in the inherited
runner is restored town HP and is explicitly distinguished from that measurement.
Repeated seeds are separate layouts, not population statistics. A second complete
measurement with terminal-vitals instrumentation matches all first-run combat
damage/duration outcomes exactly.

Telemetry is host-only: bounded scalar totals and currently owned IDs/context,
never decision input or an archive of discarded enemies/runs. Incoming ordinary
Boss/blast/summon/initial-other categories sum to received damage within floating
roundoff; any residual is explicit. Gross damage includes ordinary pipeline
overkill, not only HP removed. Observed resource decreases are net per tick and
can undercount spending alongside regeneration. Attempt/wave counters derive
from visible begun-action events; off-screen acquisition is not counted by those
counters. Resolution telemetry is authoritative host state, never script input.
No overall build score/rank.

## Changes, compatibility and judgments

**Production coefficients, AI, encounters and presentation remain unchanged.**
The historical forgiving-duel condition reproduces; it does not establish a
defect requiring every bare character to die. Existing response windows produce
measurable spatial/defensive/priority tradeoffs. Coherent strong legal builds can
finish before specials, which limits this sample's high-end difficulty claim.
Whether those windows are frequent enough for intended human Boss experience is
a provisional balance question; no arbitrary health increase follows.

Added `tools/boss_measurements.py` makes the bounded matrix reproducible and
refuses existing output paths. Added 12 `test_boss_counterplay.py` cases validate
fixed aim, immutable/fog-safe observations, radius/LOS, initial/post-resolution
timing, concurrent ordinary damage, source-death cancellation, Counter fatal
retaliation/exactly-once rewards and lifetime summon limits. No golden fixture
was regenerated or assertion/budget reduced. Gameplay documentation now describes
actual rules rather than inferred mechanics. No persistent requirement or schema
change exists. Batch A/B1/B2/C1 targeting, saves, dirty scripts, death measurement,
snapshot lifecycle, discarded-run cleanup and feedback retain their existing
implementation and regression coverage. All unrelated classes/items/loot/economy,
skill timing, density, caps and access rules remain unchanged.

## Validation receipts and limitations

Raw outputs/scripts/logs remain ignored under `build/validation/batch-c2/`.
The full command is `.venv/bin/python -m pytest -q`; it includes long campaigns,
with no fast/full exclusion split. Collection increases **1,598→1,610**, solely
the twelve added Boss contract cases; no removed/skipped coverage.

- Initial 26-row duel tool: eighteen rows completed; eight
  responsive geared rows failed with an incorrect `EntityView.attack_range`
  field. Corrected to public `reach`, retaining `duels-before.json`/first log.
- Corrected exploratory 26-row matrix passed, but review found that fatal
  Counter retaliation could mislabel a resolved blast as canceled and that the
  dodge policy could pursue back before expiry. Fixed telemetry ordering and
  hold-outside policy; retained that receipt, then ran the final 36-row matrix.
  These are probe defects/policy revisions, not production mechanics fixes.
- First focused contracts: **8 passed/4 failed**. Synthetic fixtures lacked
  the Boss exit portal, started a pending warning in impossible idle state,
  and allowed a summoner to chase next to a wall. Corrected valid initialization;
  **92 passed in 2.14s** across Boss, encounter and dungeon tests.
- Maintained headless modules all exit zero: `campaigns` (25 plus two exact
  replays), `mobility_parity` (three public/manual pairs),
  `natural_economy_campaigns` (ten flows), `set_economy_scenarios` (five plus
  replay), `progression_scenarios` (15 campaigns/five service flows),
  `encounter_scenarios` (20), `density_scenarios` (22, including Trial 15).
  Exact runner/arguments, separate generated outputs and return codes are in
  `run_maintained.py` and `maintained/results.json`; no assertion/budget override.
- First complete test receipt: **1,610 passed in 102.18s**, zero failures/skips.
  Terminal-vitals instrumentation was completed during that run; the final
  complete suite receipt is recorded below after all tool changes.

- Final complete command:
  `.venv/bin/python -m pytest -q --junitxml=build/validation/batch-c2/final-full.xml`:
  **1,610 passed in 102.09s**, zero failures/errors/skips. Collection/JUnit case
  IDs match exactly once (`validation-receipt.json`). Two full attempts total,
  both passing; final attempt follows all test/tool changes.
- Final 20 deterministic build/Set dictionaries match C1's retained final
  receipt exactly; no changed Boss golden or regeneration. The first comparison
  assertion mistakenly compared in-memory tuples with JSON lists. The retained
  serialized output compares exactly after JSON normalization, without a
  simulation rerun (`gameplay-final.json`, `gameplay.log`).
- `.venv/bin/python -m tools.validate_examples`: **42** matching-class public
  runtime examples pass, 600 ticks each, with isolated output (`examples.json`).
- `.venv/bin/python -m tools.check_docs`: passes **41 Markdown files**, generated
  API references, 42 syntax/API examples, 136 snippets and license resources.
  `.venv/bin/python -m tools.controls_docs --check` and `git diff --check` pass.

Initial failures and revised matrices remain separate; they are not hidden as
combat defeats or repeated-until-green evidence. The second full attempt was
validation after terminal measurement instrumentation, not a failed-suite retry.

The 0.1-second/20,000-line public runtime budget is unchanged. No final C2 matrix
or maintained runner hit its deadline; historical Ranger/Mage deadline causes
remain unresolved. These fixed seeds/builds are engineering samples, not proof
of impossibility for other builds or human-validated balance.

## Native/frozen acceptance and C3 recommendation

Verified `UserPaths.resolve`, existing `--user-data` override and real entry
`.venv/bin/python -m scriptfall`. One fresh temporary-data launch used
`--no-audio --frames 1` and failed before interaction with **The video driver did
not add any displays** plus macOS service errors (`native.log`). No environment
retry, original-data use, dummy-render acceptance claim, package rebuild or
released-artifact overwrite. Native/frozen acceptance remains pending; older
package acceptance does not certify this working tree or C1 changes.

Remaining source and separate frozen-candidate checklist when display is available:
observe fixed Boss warnings/actual hit areas and movement/defense; verify C1
Potion/effective-stat/death facts; Programming Window focus/Save/Reload; quit and
fresh-process Continue with isolated data. Use final source and a separate
validation candidate. Human readability/balance playtesting remains deferred.

C3 recommendation: first obtain native/frozen and human counterplay evidence,
especially whether fast legal builds skipping specials matches the intended
Boss experience. Preserve C2 raw receipts and unresolved deadline diagnostics.
Any progression/itemization design needs a separately authorized scope; no
automatic C3 work begins. C2 stops here.
