# F19 — Skill Expansion and Synergy

> Historical baseline record. Counts, outcomes and task-scope statements describe
> this report’s original run. Use [the current index](../../README.md) for present rules;
> prior results do not establish current native or gameplay acceptance.

Verified start: **3,592 tests passed**, clean worktree, nine classes, **108 unique
skill definitions / 112 class-catalog entries**. Inventory was captured from live
classes/definitions before design in `build/validation/batch-f19/current-skill-inventory.json`,
including every stable ID, starter grant, cost, gate, effect and passive hook.
F19 adds exactly **nine actives and nine passives**, yielding **126 unique
definitions / 130 class-catalog entries**. No class, slot, rank cap, point source,
resource, damage type, attribute, Paragon node, power or Set was added.

Application **0.4.0**, schema **16**, API **1.0** remain unchanged. Original
saves/backups/settings/scripts and prior integration candidates were untouched.
All save fixtures use temporary databases; validators use isolated work/data roots.
No Git/release operation or candidate rebuild occurred. F7 remains **E — unresolved**.
Stop at F19.

## Inventory and contracts

| Class | Before active/passive | After active/passive | Free starter IDs (unchanged) |
| --- | --- | --- | --- |
| Assassin | 4/3 | 5/4 | `assassin_cut`, `patient_mark` |
| Barbarian | 4/3 | 5/4 | `fury_strike`, `heavy_swing` |
| Knight | 4/3 | 5/4 | `knight_strike`, `shield_guard` |
| Summoner | 4/3 | 5/4 | `spirit_bolt`, `summon_guard` |
| Warrior | 8/8 | 9/9 | `slash`, `whirlwind`, `charge`, `war_cry` |
| Ranger | 8/8 | 9/9 | `basic_shot`, `multishot`, `dash`, `rain_of_arrows` |
| Mage | 8/8 | 9/9 | `fireball`, `frost_nova`, `teleport`, `chain_lightning` |
| Rogue | 8/10 | 9/11 | `quick_strike`, `fan_of_knives`, `shadowstep`, `finisher`, `poison_blade`, `poison_trap` |
| Martial Artist | 8/10 | 9/11 | `jab`, `roundhouse`, `dash_strike`, `counter`, `flurry`, `spirit_burst` |

The [current roster](../../gameplay/BUILDS.md#f19-skill-expansion-and-synergy)
and both generated API references contain exact targeting, cost, cooldown,
reach, effects, gates and synergy/non-trigger contracts. Every active unlocks
at level **8**; new passives use the existing level-one gate. All remain optional.

| Class | New active ID / name | New passive ID / name | Existing-skill synergy and bounded magnitude |
| --- | --- | --- | --- |
| Warrior | `pressing_advance` / Pressing Advance | `tempered_rhythm` / Tempered Rhythm | Bulwark or War Cry lowers Heavy Strike / Pressing Advance costs by 4% per rank through five, 2% thereafter; only during the owned buff. |
| Ranger | `spacing_shot` / Spacing Shot | `ranging_discipline` / Ranging Discipline | Reposition lowers Aimed Shot / Spacing Shot costs by the same ranked 4%/2%; Binding Arrow helps retain the new shot’s >=75-unit, +50% damage spacing. |
| Mage | `thermal_exchange` / Thermal Exchange | `spell_conservation` / Spell Conservation | Positive primary Ice Lance / Thermal Exchange hit on pre-existing burn refunds 1 Mana per rank through five, 0.5 thereafter, once/cast, <=half paid. Flame Wave supplies burn; Thermal Exchange gains +80% damage on it. |
| Rogue | `venom_throw` / Venom Throw | `poison_extension` / Poison Extension | Primary Finisher / Venom Burst / Venom Throw hit extends pre-existing owned poison from Poison Blade/Trap by 0.2s per rank through five, 0.1s thereafter; extends toward 6s remaining, leaving longer poison unchanged; once/victim/cast, tick phase unchanged. |
| Martial Artist | `turning_sweep` / Turning Sweep | `counter_cadence` / Counter Cadence | Owned Counter readiness lowers Flurry / Turning Sweep costs by ranked 4%/2%. Jab/Palm builds Flow; Sweep spends it on a forward cone without refreshing Counter. |
| Summoner | `directed_ward` / Directed Ward | `paired_binding` / Paired Binding | Both Summon Guard and Summon Spirit equipped lowers Spirit Ward / Directed Ward costs by ranked 4%/2%. Directed Ward gives existing eligible summons +25% attack/+20% movement speed for a ranked 2–3.5s; no heal, new summon or order change. |
| Knight | `resolve_wave` / Resolve Wave | `sanctuary_momentum` / Sanctuary Momentum | Inside owned active equipped Sanctuary lowers Judgment / Resolve Wave costs by ranked 4%/2%; no discount outside. Wave spends Resolve on a forward hit/slow, with no Guard/zone/mitigation. |
| Barbarian | `fury_surge` / Fury Surge | `calm_cycle` / Calm Cycle | Positive Fury Strike outside Berserk readies one refreshable 2s token. Next paid positive Heavy Swing/Ground Slam, or Fury Surge, outside Berserk consumes it: refund 0.8 Fury per rank through five, 0.4 thereafter, <=half paid. |
| Assassin | `prepared_dart` / Prepared Dart | `mobile_preparation` / Mobile Preparation | Measured Step opens one refreshable 2s window lowering Patient Mark / Prepared Dart costs by ranked 4%/2%. Dart requires the visible owned preparing Mark target and never consumes/extends Mark. |

Conditional discounts combine with existing tag efficiency under its **50% cap**;
existing power/Set cost rules retain their order. Refund caps use the final paid
cost. Multihit/area victims share authoritative committed action identity and
collapse to unique victim IDs for extension. F19 outcomes run once before
secondary power/Set resolution; ticks, minion damage and secondary procs never
re-enter them. No RNG is consumed for trigger detection, duplicate damage
calculation, recursive casting or retained event history was added. Evade activates
none of these passives and retains all its original parameters.

## Ranks, persistence and integrations

Ranks remain **1–10**, incremental point costs **1/1/1/1/1/2/2/3/3/4**,
with upper gates **21/25/30/35/40**. Continuous effects use the existing resolver;
F19 adds no rank-dependent hit/chain/Combo/target-count milestones. One fully
ranked paid skill costs **19** points; free starter rank one still deducts one.
Only equipped passives apply; replacing a skill uses an existing slot, preserving
ordering and learned/equipped separation. No retroactive grants/equips occur.

Generic learned IDs/ranks and four slots already persist safely: **no migration**.
All nine classes round-trip mixed F19 ranks/presets/attributes/Paragon in disposable
saves, with fresh characters retaining original defaults. Save, rename, overwrite,
preview, apply, delete, failed-persistence rollback, removal, death, real map
entry/return, character reopen/switch and Application teardown are covered.
Applying a preset preserves cooldowns and vitals; committed changes cancel F19
windows/wards only after persistence. Failed saves preserve the previous legal
build and transients. Fury Surge preview excludes the bonus that commit clears;
preset, attribute and Paragon preview results match committed final stats.

All three original allocation profiles per class remain usable and unchanged.
Damage uses final stats through the existing pipeline. Paragon remains cap 20,
node cap 10, with its four existing nodes: relevant final HP/armor/capacity/regen
apply normally; nine-class capacity +20 and regen allocations are verified without
free resource restoration. Generic `player.cast(id, ...)` and manual commands have
complete outcome parity; F19-equipped loadouts use authoritative prepared cost/reason, while legacy loadouts retain exact original readiness.
No strategy helper, bespoke skill API or example was added; all 51 examples validate.

F11/F12 explicit action triggers are unchanged: no new action masquerades as
Guard, Sanctuary, Berserk, Measured Step, Focus, Regroup or ready-Mark consumption.
Existing semantic categories intentionally apply: next-damaging-cast primes;
Venom Throw’s Combo-finisher bonuses; Turning Sweep’s Spirit/Flow bonuses;
new ranged attacks’ ranged efficiency; ordinary spender efficiency for Fury Surge.
Directed Ward may accelerate ordinary Guard/Spirit hits, whose existing concord
cooldown/source bounds remain. All class powers with full matching Sets are
exercised in bounded F19 fixtures; old no-F19 comparisons remain exact.

## Controlled three-build matrix

`tools.f19_measurements` runs **135 initialized encounters and exact replays**:
nine classes × A/B/C × direct Skeleton, Brute+Hexer/Arcane Zone, moving Skirmisher,
Warden Keeper+supported Skeleton, phased Grave Warden. Level 20, rank three in
selected slots, other free starters rank one, no equipment/allocations/Paragon,
seed 16; same initial encounter/position/policy within each class’s three arms.
Sustained fixtures explicitly multiply initial enemy HP by ten, with ordinary
AI/damage/affixes/phases unchanged; Ranger starts at 80 units in all three arms
so spacing resolves before approach. Other classes start at 32. These are fixture
conditions, not production enemy rebalancing or natural-progression evidence.

A uses existing skills, B integrates the new active with existing skills, and C
uses the new passive with old/new skills. Four-slot tradeoffs are documented in
[Builds](../../gameplay/BUILDS.md#f19-skill-expansion-and-synergy).

| Class | A slots | B slots | C slots |
| --- | --- | --- | --- |
| Warrior | `slash`, `cleave`, `heavy_strike`, `bulwark` | `cleave`, `bulwark`, `pressing_advance`, `heavy_strike` | `cleave`, `bulwark`, `pressing_advance`, `tempered_rhythm` |
| Ranger | `basic_shot`, `binding_arrow`, `aimed_shot`, `reposition` | `binding_arrow`, `aimed_shot`, `spacing_shot`, `reposition` | `binding_arrow`, `spacing_shot`, `reposition`, `ranging_discipline` |
| Mage | `fireball`, `flame_wave`, `ice_lance`, `arcane_pulse` | `flame_wave`, `thermal_exchange`, `ice_lance`, `arcane_pulse` | `flame_wave`, `thermal_exchange`, `arcane_pulse`, `spell_conservation` |
| Rogue | `quick_strike`, `poison_blade`, `finisher`, `venom_burst` | `poison_blade`, `quick_strike`, `venom_throw`, `finisher` | `poison_blade`, `quick_strike`, `venom_throw`, `poison_extension` |
| Martial Artist | `jab`, `palm_strike`, `flurry`, `counter` | `jab`, `palm_strike`, `turning_sweep`, `counter` | `jab`, `turning_sweep`, `counter`, `counter_cadence` |
| Summoner | `summon_guard`, `summon_spirit`, `spirit_bolt`, `spirit_ward` | `summon_guard`, `summon_spirit`, `directed_ward`, `spirit_bolt` | `summon_guard`, `summon_spirit`, `directed_ward`, `paired_binding` |
| Knight | `knight_strike`, `shield_guard`, `judgment`, `sanctuary` | `knight_strike`, `shield_guard`, `resolve_wave`, `sanctuary` | `shield_guard`, `resolve_wave`, `sanctuary`, `sanctuary_momentum` |
| Barbarian | `fury_strike`, `heavy_swing`, `ground_slam`, `berserk` | `fury_strike`, `heavy_swing`, `ground_slam`, `fury_surge` | `fury_strike`, `heavy_swing`, `fury_surge`, `calm_cycle` |
| Assassin | `assassin_cut`, `patient_mark`, `precision_strike`, `measured_step` | `patient_mark`, `prepared_dart`, `precision_strike`, `measured_step` | `patient_mark`, `prepared_dart`, `measured_step`, `mobile_preparation` |

All **135 completed**, **zero deaths/potions/time-limit failures**, within the
unchanged 40s limit. Every C build triggers its intended passive in the boss case;
Ranger B/C also record spacing bonuses. Summoner C gives up equipped owner offense
and relies on existing summons plus the existing ordinary Attack fallback.
The full receipt retains all ranks, slots, budgets, casts, damage, capped restoration,
regeneration, triggers and outcomes. Below are all 27 boss build results; dealt
includes ordinary phase adds and overkill, so total damage is not a build score.
Generated combines actual capped restoration and actual regeneration. Trigger
counts include priming and consumption where relevant, not just refunds.

| Class / arm | Points spent | Dealt | Received | Generated / spent resource | F19 triggers | Duration s |
| --- | ---: | ---: | ---: | --- | ---: | ---: |
| Assassin / A | 10 | 2702.40 | 91.25 | 107.33 / 161.50 | 0 | 15.333 |
| Assassin / B | 11 | 2609.16 | 104.29 | 114.92 / 184.30 | 0 | 16.417 |
| Assassin / C | 11 | 2456.92 | 140.79 | 138.51 / 159.30 | 7 | 22.517 |
| Barbarian / A | 10 | 2770.08 | 105.23 | 292.00 / 304.00 | 0 | 17.933 |
| Barbarian / B | 10 | 2771.05 | 104.29 | 309.75 / 323.00 | 0 | 18.067 |
| Barbarian / C | 10 | 2804.88 | 109.03 | 268.40 / 285.00 | 48 | 19.817 |
| Knight / A | 10 | 2492.84 | 118.35 | 82.57 / 148.20 | 0 | 24.883 |
| Knight / B | 10 | 2420.53 | 125.81 | 93.91 / 148.20 | 0 | 26.800 |
| Knight / C | 11 | 2652.92 | 166.81 | 119.76 / 181.64 | 2 | 34.017 |
| Summoner / A | 10 | 2506.04 | 10.53 | 88.50 / 85.50 | 0 | 15.333 |
| Summoner / B | 10 | 2471.09 | 10.53 | 92.30 / 89.30 | 0 | 14.667 |
| Summoner / C | 11 | 2663.39 | 10.53 | 90.59 / 101.46 | 3 | 17.517 |
| Warrior / A | 11 | 2512.32 | 61.88 | 128.65 / 136.80 | 0 | 14.150 |
| Warrior / B | 12 | 2795.22 | 77.49 | 160.58 / 220.40 | 0 | 16.717 |
| Warrior / C | 12 | 2569.92 | 109.95 | 121.98 / 127.00 | 2 | 20.517 |
| Ranger / A | 11 | 2404.41 | 36.85 | 81.73 / 152.00 | 0 | 10.217 |
| Ranger / B | 12 | 2430.05 | 52.64 | 102.53 / 174.80 | 1 | 12.817 |
| Ranger / C | 12 | 2385.05 | 57.91 | 105.73 / 167.50 | 5 | 13.217 |
| Mage / A | 11 | 2295.00 | 60.23 | 119.73 / 223.25 | 0 | 9.333 |
| Mage / B | 12 | 2230.25 | 49.27 | 106.40 / 258.10 | 0 | 8.000 |
| Mage / C | 12 | 2442.75 | 76.65 | 162.77 / 235.60 | 3 | 11.417 |
| Rogue / A | 9 | 2478.75 | 83.43 | 129.60 / 195.70 | 0 | 14.500 |
| Rogue / B | 9 | 2452.55 | 83.43 | 120.45 / 184.30 | 0 | 13.483 |
| Rogue / C | 10 | 2438.90 | 75.61 | 114.45 / 176.70 | 1 | 12.817 |
| Martial Artist / A | 9 | 2410.62 | 59.60 | 157.90 / 159.60 | 0 | 13.967 |
| Martial Artist / B | 10 | 2644.06 | 71.96 | 100.90 / 106.40 | 0 | 15.700 |
| Martial Artist / C | 10 | 2541.42 | 87.32 | 121.98 / 127.38 | 1 | 19.600 |

## Skill Point budgets

**81 legal budgets** use all A/B/C recipes at levels 20/30/40 and their highest
available focused rank: **5/8/10**. Earned points stay **40/60/80**. Each cell lists
A/B/C spent; remaining is earned minus that number. All unselected starter grants
stay rank one for zero investment. Additional learned investments reduce flexibility.

| Class | Level 20 spent (of 40) | Level 30 spent (of 60) | Level 40 spent (of 80) | Full catalog at rank 10 |
| --- | --- | --- | --- | ---: |
| Assassin | 18/19/19; left 22/21/21 | 46/47/47; left 14/13/13 | 74/75/75; left 6/5/5 | 169 |
| Barbarian | 18/18/18; left 22/22/22 | 46/46/46; left 14/14/14 | 74/74/74; left 6/6/6 | 169 |
| Knight | 18/18/19; left 22/22/21 | 46/46/47; left 14/14/13 | 74/74/75; left 6/6/5 | 169 |
| Summoner | 18/18/19; left 22/22/21 | 46/46/47; left 14/14/13 | 74/74/75; left 6/6/5 | 169 |
| Warrior | 19/20/20; left 21/20/20 | 47/48/48; left 13/12/12 | 75/76/76; left 5/4/4 | 338 |
| Ranger | 19/20/20; left 21/20/20 | 47/48/48; left 13/12/12 | 75/76/76; left 5/4/4 | 338 |
| Mage | 19/20/20; left 21/20/20 | 47/48/48; left 13/12/12 | 75/76/76; left 5/4/4 | 338 |
| Rogue | 17/17/18; left 23/23/22 | 45/45/46; left 15/15/14 | 73/73/74; left 7/7/6 | 374 |
| Martial Artist | 17/18/18; left 23/22/22 | 45/46/46; left 15/14/14 | 73/74/74; left 7/6/6 | 374 |

Starter progression remains legal, and selected skills can reach meaningful ranks.
A focused four-skill capped recipe remains affordable, while full catalog maxing
is impossible. Tested new recipes leave **20–22 / 12–14 / 4–6** points at the three
levels. The measured tension is alternate high-rank learning at level 40, especially
in the larger catalogs; no point generation or old costs were changed to relieve it.

## Performance

Fresh sequential HEAD/current runs, five repeats/workload, 600 steps each, fixed
boss fixture and ordinary bounded state. Active/synergy rows include actual
manual cast resolution plus simulation tick cost; policy/snapshot decisions and
process startup are excluded. HEAD uses an isolated read-only-source archive,
with the same measurement fixture. These local medians are not universal speed
or human-balance guarantees. No material inactive overhead was observed: maximum
positive median delta is about **0.001ms/step**; variation includes small negatives.
Summoner active cost includes two owned minions. No new inactive per-frame
world/enemy/history scan or retained combat history exists; tokens/windows are
bounded and reset, and all measured minions are zero after cleanup.

| Class | HEAD inactive ms/step | F19 inactive | New-active use | Synergy-heavy |
| --- | ---: | ---: | ---: | ---: |
| Assassin | 0.0171 | 0.0173 | 0.0333 | 0.0339 |
| Barbarian | 0.0167 | 0.0169 | 0.0331 | 0.0350 |
| Knight | 0.0174 | 0.0184 | 0.0331 | 0.0350 |
| Summoner | 0.0203 | 0.0172 | 0.0779 | 0.0779 |
| Warrior | 0.0179 | 0.0174 | 0.0337 | 0.0348 |
| Ranger | 0.0187 | 0.0182 | 0.0360 | 0.0361 |
| Mage | 0.0168 | 0.0172 | 0.0345 | 0.0339 |
| Rogue | 0.0170 | 0.0172 | 0.0347 | 0.0341 |
| Martial Artist | 0.0170 | 0.0172 | 0.0348 | 0.0334 |

## Validation and retained retries

After final source changes, complete maintained command:

```text
.venv/bin/python -m tools.run_tests --workers 4 --timings build/validation/batch-f19/full-suite-source-final/full.xml --output build/validation/batch-f19/full-suite-legacy-completion
```

**3,836 passed**, zero failures/errors/skips, four zero worker exits, every
collected case executed exactly once, **50.98s**. F19 has **206 focused
cases**; total maintained collection grows by **244** including automatically
expanded catalog/rank parametrizations. No gameplay/source change followed that run.

The earlier broad F19/skills/presets/attributes/Paragon/F11/F12/F14/F16/F18 focus
passed **1,294** cases; final source checks additionally cover icons, preserved
historical ranks and committed preview cleanup. All **16 isolated maintained
validators exit zero**: **47 headless flows** (25 campaigns, 3 mobility, 10 natural
merchant/progression, 9 Set/economy), **51 examples**, **23 save layouts**, generated
API/docs/controls/example synchronization, **15 strategy fixtures**, **six build
fixtures**, F11/F12/F14 measurements, **130 class-catalog entries × ten ranks**,
and **50 affixes / 33 powers** in the catalog audit.

Final comparisons retain **85 combat dictionaries** exact against actual archived
HEAD, including **12 F11 / 36 F12** cases. **Ten F15 navigation receipts/work**,
**38 F16 receipts** (actual prior reference `35d0310`) and **51 F18 receipts** remain
exact. F18 also reruns eight bounded performance cases and **288 natural maps**;
its spawn facts are unchanged. No historical goldens were rewritten.

All failures and corrected retries remain under `build/validation/batch-f19/`:
initial F19 focus **30 failed / 93 passed** (fixtures exhausted Combo/Flow before
resource rejection; incorrect API/Evade invocation); retry **1 failed / 122 passed**
(rank-five Dart cost expectation), corrected **123 passed**, then expanded
**168 passed**. Two broad-focus commands referenced nonexistent test filenames
and executed no tests; corrected broad focus **1,294 passed**. Lifecycle expansion
**18 failed / 184 passed** used a nonexistent WorldObject position field; first
edit retry retained one collection indentation error, corrected **202 passed**.
First complete suite **4 failed / 3,828 passed** exposed three missing skill-icon
registrations and additive IDs/metadata in the historical rank hash. Added nine
existing icon aliases, kept the old hash verbatim, and limited that historical
receipt to its original skills/fields, separately verifying old spacing defaults.
Corrections focus **1 failed / 792 passed**, then **1 failed / 438 passed**, retained
the stale exact asset-entry count; corrected count 150 (141+9) passed, followed
by **3,834 passed** in both complete completion/source-final runs. Final readiness compatibility focus initially **1 failed / 425 passed**, then **1 failed / 205 passed**, used an incorrect nominal Heavy Swing fixture expectation; corrected **426 passed** and final F19 focus **206 passed**. The final source suite **3,836 passed** verifies exact legacy readiness with new skills unlearned, learned but unequipped, and removed. F16 and the
standalone historical completion runner initially lacked module search paths;
corrected isolated invocations passed. An intermediate navigation comparison
inspection incorrectly indexed a case dictionary; corrected exact comparison passed.
No weakened assertion, skip, increased runtime budget or unrelated golden rewrite.

Initial ordinary-HP matrix (**135 exact completions**) ended too quickly to
establish sequencing; it is retained. Sustained initial/final/completion matrices
are also retained. Final ranged matrix deliberately fixes all Ranger arms to the
same 80-unit start and measures actual spacing triggers; all **135** still complete
and replay exactly. Fresh five-repeat performance receipts supersede the earlier
concurrent timing samples, with unchanged gameplay. Evidence paths: inventory,
`measurements-legacy-completion.json`, `performance-*-completion.json`,
`historical-completion-comparison.json`, `navigation-historical-comparison.json`,
`encounter-historical-comparison.json`, `maintained-completion/summary.json`, and
`full-suite-legacy-completion/summary.json`, all in the F19 validation directory.

## Native/frozen and balance limits

**Native/frozen acceptance remains pending.** The unchanged display blocker was
not reprobed, and prior integration candidates do not contain F19. Existing icon
shapes are reused; headless surface/layout checks and initialized policy fights
cannot establish human readability, natural progression balance or build quality.

Single owner checklist on a usable desktop: scroll both new entries in every
class; read ranked tooltips/effective costs and inspect four-slot equip/removal;
try one mixed old/new sequence per class, including Counter timing and Ranger
spacing; observe Directed Ward on existing summons with Focus/Regroup unchanged;
verify Mark preparation/Dart versus ready-Mark Cut/Precision; cast through the
Programming Window; inspect preset preview/apply/rollback and death/map cleanup.
Evaluate natural Skill Point pressure, class tradeoffs and reused-icon readability.
Stop after F19.
