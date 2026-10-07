# F25 Class Talent Specializations

> Historical baseline record. Counts, outcomes and task-scope statements describe
> this report’s original run. Use [the current index](../../README.md) for present rules;
> prior results do not establish current native or gameplay acceptance.

2026-10-07 (Asia/Tokyo). F25 only. Application/API versions unchanged; schema 16 retained. No Git/release operations, original user-data writes, candidate overwrite or F26 work. F7 remains **E — unresolved**. Native/frozen acceptance remains pending; earlier candidates do not represent F25.

## Verified architecture and point economy

Current source: 9 classes, 126 skills (65 active / 61 passive), 18 F19 additions, four shared slots, ranks 1–10, level cap 40. Two Skill Points per level; existing attribute formulas and Paragon 0–20/caps unchanged. Three character-owned presets with optional exact nine-slot equipment capture. XP curve: 100 + 40 × (level − 1), 33,540 normal XP to level 40. Actual SQL schema 16; API 1.0.

Talent grants are exactly levels **20, 24, 28, 32, 36, 40**. Earned points derive from current normal level; old level-40 saves start with zero spent and six available. Tier costs **1/1/2** implement the owner clarification: four points complete one path, eight would complete both, six allow one full path plus the other Tier 1+2. Each node allocates once and requires its previous tier. No extra class, slot, resource, rank or Paragon tier.

## Exact 18 paths and 54 nodes

All IDs below are fully qualified, stable catalog IDs. Each path has tiers 1/2/3, costs 1/1/2, and each tier after the first requires the listed preceding node. Affected skill IDs and exact field/magnitude/cap are explicit; descriptions state trigger/window contracts. Positive duration additions never shorten an already longer ranked/Legendary duration; the ceiling limits the Talent addition. Existing Guard/Sanctuary preparation applies its own stricter caps afterward.

### Vanguard — `warrior.vanguard`

| Tier / cost | Node ID / name | Exact effect; affected skill IDs |
| --- | --- | --- |
| 1 / 1 TP | `warrior.vanguard.measured_spending` — Measured Spending | Heavy Strike and Pressing Advance cost 10% less Rage. Field `discount`, magnitude 0.1; bound 0.5; `heavy_strike`, `pressing_advance`. |
| 2 / 1 TP | `warrior.vanguard.cleaving_rhythm` — Cleaving Rhythm | Successful Cleave generates 2 additional Rage once per action. Field `resource_gain`, magnitude 2; `cleave`. |
| 3 / 2 TP | `warrior.vanguard.advance_commitment` — Advance Commitment | Within 3s after Pressing Advance, the next Heavy Strike or Whirlwind costs 30% less Rage; any intervening cast ends the sequence. Field `discount`, magnitude 0.3; bound 0.5; `heavy_strike`, `whirlwind`. |

### Juggernaut — `warrior.juggernaut`

| Tier / cost | Node ID / name | Exact effect; affected skill IDs |
| --- | --- | --- |
| 1 / 1 TP | `warrior.juggernaut.stout_frame` — Stout Frame | Gain 20 maximum HP; allocation never heals. Field `max_health`, magnitude 20; owner Stats. |
| 2 / 1 TP | `warrior.juggernaut.lasting_bulwark` — Lasting Bulwark | Bulwark lasts 0.5s longer, capped at 6s. Field `buff_duration`, magnitude 0.5; bound 6; `bulwark`. |
| 3 / 2 TP | `warrior.juggernaut.tempered_drive` — Tempered Drive | While Bulwark or War Cry is active, Heavy Strike and Pressing Advance cost 30% less Rage. Field `discount`, magnitude 0.3; bound 0.5; `heavy_strike`, `pressing_advance`. |

### Marksman — `ranger.marksman`

| Tier / cost | Node ID / name | Exact effect; affected skill IDs |
| --- | --- | --- |
| 1 / 1 TP | `ranger.marksman.patient_aim` — Patient Aim | Aimed Shot and Spacing Shot cost 10% less Energy. Field `discount`, magnitude 0.1; bound 0.5; `aimed_shot`, `spacing_shot`. |
| 2 / 1 TP | `ranger.marksman.binding_patience` — Binding Patience | Binding Arrow slow lasts 0.5s longer, capped at 4s. Field `slow_duration`, magnitude 0.5; bound 4; `binding_arrow`. |
| 3 / 2 TP | `ranger.marksman.bound_sight` — Bound Sight | Aimed Shot and Spacing Shot deal 20% more direct damage to already slowed targets; no extra attack. Field `target_damage`, magnitude 0.2; `aimed_shot`, `spacing_shot`. |

### Pathfinder — `ranger.pathfinder`

| Tier / cost | Node ID / name | Exact effect; affected skill IDs |
| --- | --- | --- |
| 1 / 1 TP | `ranger.pathfinder.light_step` — Light Step | Dash and Reposition cost 15% less Energy. Field `discount`, magnitude 0.15; bound 0.5; `dash`, `reposition`. |
| 2 / 1 TP | `ranger.pathfinder.firing_window` — Firing Window | Reposition firing window lasts 0.5s longer, capped at 4s. Field `buff_duration`, magnitude 0.5; bound 4; `reposition`. |
| 3 / 2 TP | `ranger.pathfinder.distant_efficiency` — Distant Efficiency | During Reposition, Aimed Shot and Spacing Shot cost 30% less Energy. Field `discount`, magnitude 0.3; bound 0.5; `aimed_shot`, `spacing_shot`. |

### Arcanist — `mage.arcanist`

| Tier / cost | Node ID / name | Exact effect; affected skill IDs |
| --- | --- | --- |
| 1 / 1 TP | `mage.arcanist.mana_reserve` — Mana Reserve | Gain 10 maximum Mana; allocation never refills it. Field `max_resource`, magnitude 10; owner Stats. |
| 2 / 1 TP | `mage.arcanist.pulse_economy` — Pulse Economy | Successful Arcane Pulse generates 2 additional Mana once per action; empty pulses generate none. Field `resource_gain`, magnitude 2; `arcane_pulse`. |
| 3 / 2 TP | `mage.arcanist.arcane_sequence` — Arcane Sequence | Within 3s after Arcane Pulse, the next Fireball, Flame Wave, Ice Lance or Thermal Exchange costs 35% less Mana; any intervening cast ends the sequence. Field `discount`, magnitude 0.35; bound 0.5; `fireball`, `flame_wave`, `ice_lance`, `thermal_exchange`. |

### Elementalist — `mage.elementalist`

| Tier / cost | Node ID / name | Exact effect; affected skill IDs |
| --- | --- | --- |
| 1 / 1 TP | `mage.elementalist.lingering_flame` — Lingering Flame | Flame Wave burn lasts 0.5s longer, capped at 8s. Field `burn_duration`, magnitude 0.5; bound 8; `flame_wave`. |
| 2 / 1 TP | `mage.elementalist.thermal_control` — Thermal Control | Thermal Exchange slow lasts 0.5s longer, capped at 3s. Field `slow_duration`, magnitude 0.5; bound 3; `thermal_exchange`. |
| 3 / 2 TP | `mage.elementalist.thermal_precision` — Thermal Precision | Ice Lance and Thermal Exchange deal 20% more direct damage to already burning targets; burn ticks do not trigger it. Field `target_damage`, magnitude 0.2; `ice_lance`, `thermal_exchange`. |

### Venom — `rogue.venom`

| Tier / cost | Node ID / name | Exact effect; affected skill IDs |
| --- | --- | --- |
| 1 / 1 TP | `rogue.venom.lasting_venom` — Lasting Venom | Poison Blade and Poison Trap poison last 0.5s longer, capped at 8s. Field `poison_duration`, magnitude 0.5; bound 8; `poison_blade`, `poison_trap`. |
| 2 / 1 TP | `rogue.venom.venom_economy` — Venom Economy | Venom Burst and Venom Throw cost 10% less Energy. Field `discount`, magnitude 0.1; bound 0.5; `venom_burst`, `venom_throw`. |
| 3 / 2 TP | `rogue.venom.toxic_finish` — Toxic Finish | Finisher and Venom Throw deal 20% more direct damage to already poisoned targets; no additional poison stack. Field `target_damage`, magnitude 0.2; `finisher`, `venom_throw`. |

### Duelist — `rogue.duelist`

| Tier / cost | Node ID / name | Exact effect; affected skill IDs |
| --- | --- | --- |
| 1 / 1 TP | `rogue.duelist.quick_economy` — Quick Economy | Quick Strike and Crippling Cut cost 15% less Energy. Field `discount`, magnitude 0.15; bound 0.5; `quick_strike`, `crippling_cut`. |
| 2 / 1 TP | `rogue.duelist.close_finish` — Close Finish | Finisher base cooldown is 0.3s shorter, minimum 0.5s. Field `cooldown`, magnitude -0.3; bound 0.5; `finisher`. |
| 3 / 2 TP | `rogue.duelist.complete_cycle` — Complete Cycle | At three Combo Points, Finisher and Venom Throw cost 30% less Energy; the ordinary finisher still spends all Combo Points. Field `discount`, magnitude 0.3; bound 0.5; `finisher`, `venom_throw`. |

### Flow — `martial_artist.flow`

| Tier / cost | Node ID / name | Exact effect; affected skill IDs |
| --- | --- | --- |
| 1 / 1 TP | `martial_artist.flow.flowing_flurry` — Flowing Flurry | Flurry costs 10% less Spirit. Field `discount`, magnitude 0.1; bound 0.5; `flurry`. |
| 2 / 1 TP | `martial_artist.flow.sweeping_arc` — Sweeping Arc | Turning Sweep cone cosine falls by 0.1, minimum zero; geometry remains frontal. Field `cone_cosine`, magnitude -0.1; bound 0; `turning_sweep`. |
| 3 / 2 TP | `martial_artist.flow.complete_flow` — Complete Flow | At three Flow, Flurry, Turning Sweep and Spirit Burst cost 30% less Spirit; ordinary Flow consumption remains. Field `discount`, magnitude 0.3; bound 0.5; `flurry`, `turning_sweep`, `spirit_burst`. |

### Retaliation — `martial_artist.retaliation`

| Tier / cost | Node ID / name | Exact effect; affected skill IDs |
| --- | --- | --- |
| 1 / 1 TP | `martial_artist.retaliation.counter_patience` — Counter Patience | Counter readiness lasts 0.15s longer, capped at 2s. Field `counter_window`, magnitude 0.15; bound 2; `counter`. |
| 2 / 1 TP | `martial_artist.retaliation.ready_sweep` — Ready Sweep | While Counter is ready, Flurry and Turning Sweep cost 10% less Spirit. Field `discount`, magnitude 0.1; bound 0.5; `flurry`, `turning_sweep`. |
| 3 / 2 TP | `martial_artist.retaliation.counter_followthrough` — Counter Followthrough | A successful class Counter opens 3s for the next Flurry or Turning Sweep to cost 35% less Spirit; consumed once, never triggered by Evade. Field `discount`, magnitude 0.35; bound 0.5; `flurry`, `turning_sweep`. |

### Commander — `summoner.commander`

| Tier / cost | Node ID / name | Exact effect; affected skill IDs |
| --- | --- | --- |
| 1 / 1 TP | `summoner.commander.ward_orders` — Ward Orders | Directed Ward costs 10% less Mana. Field `discount`, magnitude 0.1; bound 0.5; `directed_ward`. |
| 2 / 1 TP | `summoner.commander.coordinated_ward` — Coordinated Ward | With both summon skills slotted, Directed Ward lasts 0.5s longer, capped at 4s. Field `buff_duration`, magnitude 0.5; bound 4; `directed_ward`. |
| 3 / 2 TP | `summoner.commander.command_window` — Command Window | Focus or Regroup opens a 3s window, at most once per 6s; next Directed Ward or Spirit Ward costs 35% less Mana. No minion cap change. Field `discount`, magnitude 0.35; bound 0.5; `directed_ward`, `spirit_ward`. |

### Binder — `summoner.binder`

| Tier / cost | Node ID / name | Exact effect; affected skill IDs |
| --- | --- | --- |
| 1 / 1 TP | `summoner.binder.guard_binding` — Guard Binding | Summon Guard costs 15% less Mana. Field `discount`, magnitude 0.15; bound 0.5; `summon_guard`. |
| 2 / 1 TP | `summoner.binder.spirit_binding` — Spirit Binding | Summon Spirit costs 15% less Mana. Field `discount`, magnitude 0.15; bound 0.5; `summon_spirit`. |
| 3 / 2 TP | `summoner.binder.paired_protection` — Paired Protection | With both summon skills slotted, Spirit Ward and Directed Ward cost 30% less Mana; no new summon or ward stack. Field `discount`, magnitude 0.3; bound 0.5; `spirit_ward`, `directed_ward`. |

### Bastion — `knight.bastion`

| Tier / cost | Node ID / name | Exact effect; affected skill IDs |
| --- | --- | --- |
| 1 / 1 TP | `knight.bastion.guard_patience` — Guard Patience | Guard base cooldown is 0.5s shorter, minimum 5s; existing duration and frontal geometry limits remain. Field `cooldown`, magnitude -0.5; bound 5; `shield_guard`. |
| 2 / 1 TP | `knight.bastion.sanctuary_economy` — Sanctuary Economy | Sanctuary costs 15% less Resolve. Field `discount`, magnitude 0.15; bound 0.5; `sanctuary`. |
| 3 / 2 TP | `knight.bastion.anchored_resolve` — Anchored Resolve | Casting Guard inside your Sanctuary shortens its base cooldown by 2s, minimum 5s; frontal geometry, duration limits, 6-per-hit and 18-per-window Resolve caps remain. Field `cooldown`, magnitude -2; bound 5; `shield_guard`. |

### Arbiter — `knight.arbiter`

| Tier / cost | Node ID / name | Exact effect; affected skill IDs |
| --- | --- | --- |
| 1 / 1 TP | `knight.arbiter.judgment_economy` — Judgment Economy | Judgment costs 10% less Resolve. Field `discount`, magnitude 0.1; bound 0.5; `judgment`. |
| 2 / 1 TP | `knight.arbiter.wave_control` — Wave Control | Resolve Wave slow lasts 0.5s longer, capped at 3s. Field `slow_duration`, magnitude 0.5; bound 3; `resolve_wave`. |
| 3 / 2 TP | `knight.arbiter.sanctuary_sentence` — Sanctuary Sentence | Inside your active Sanctuary, Judgment and Resolve Wave cost 30% less Resolve; leaving immediately loses the benefit. Field `discount`, magnitude 0.3; bound 0.5; `judgment`, `resolve_wave`. |

### Berserker — `barbarian.berserker`

| Tier / cost | Node ID / name | Exact effect; affected skill IDs |
| --- | --- | --- |
| 1 / 1 TP | `barbarian.berserker.commitment_economy` — Commitment Economy | Berserk costs 10% less Fury; drawback and recovery remain. Field `discount`, magnitude 0.1; bound 0.5; `berserk`. |
| 2 / 1 TP | `barbarian.berserker.committed_swing` — Committed Swing | During Berserk, Heavy Swing and Ground Slam cost 10% less Fury. Field `discount`, magnitude 0.1; bound 0.5; `heavy_swing`, `ground_slam`. |
| 3 / 2 TP | `barbarian.berserker.surging_commitment` — Surging Commitment | Casting Fury Surge during Berserk extends its speed window by 1s, capped at 4s; does not extend Berserk or remove its drawback. Field `buff_duration`, magnitude 1; bound 4; `fury_surge`. |

### Ravager — `barbarian.ravager`

| Tier / cost | Node ID / name | Exact effect; affected skill IDs |
| --- | --- | --- |
| 1 / 1 TP | `barbarian.ravager.controlled_swing` — Controlled Swing | Outside Berserk, Heavy Swing costs 10% less Fury. Field `discount`, magnitude 0.1; bound 0.5; `heavy_swing`. |
| 2 / 1 TP | `barbarian.ravager.controlled_slam` — Controlled Slam | Outside Berserk, Ground Slam and Fury Surge cost 10% less Fury. Field `discount`, magnitude 0.1; bound 0.5; `ground_slam`, `fury_surge`. |
| 3 / 2 TP | `barbarian.ravager.calm_commitment` — Calm Commitment | Outside Berserk, within 3s after Fury Strike the next Heavy Swing, Ground Slam or Fury Surge costs 30% less Fury; any intervening cast ends the sequence. Field `discount`, magnitude 0.3; bound 0.5; `heavy_swing`, `ground_slam`, `fury_surge`. |

### Precision — `assassin.precision`

| Tier / cost | Node ID / name | Exact effect; affected skill IDs |
| --- | --- | --- |
| 1 / 1 TP | `assassin.precision.patient_economy` — Patient Economy | Patient Mark costs 10% less Energy; one Mark remains one opportunity. Field `discount`, magnitude 0.1; bound 0.5; `patient_mark`. |
| 2 / 1 TP | `assassin.precision.prepared_economy` — Prepared Economy | Prepared Dart costs 15% less Energy; preparing-owned-Mark requirements remain. Field `discount`, magnitude 0.15; bound 0.5; `prepared_dart`. |
| 3 / 2 TP | `assassin.precision.ready_precision` — Ready Precision | While your single Mark is ready, Precision Strike costs 35% less Energy; ordinary positive-hit Mark consumption remains. Field `discount`, magnitude 0.35; bound 0.5; `precision_strike`. |

### Wayfarer — `assassin.wayfarer`

| Tier / cost | Node ID / name | Exact effect; affected skill IDs |
| --- | --- | --- |
| 1 / 1 TP | `assassin.wayfarer.measured_economy` — Measured Economy | Measured Step costs 15% less Energy. Field `discount`, magnitude 0.15; bound 0.5; `measured_step`. |
| 2 / 1 TP | `assassin.wayfarer.measured_recovery` — Measured Recovery | Measured Step base cooldown is 0.5s shorter, minimum 1s; no cooldown refresh. Field `cooldown`, magnitude -0.5; bound 1; `measured_step`. |
| 3 / 2 TP | `assassin.wayfarer.travel_preparation` — Travel Preparation | Within 3s after Measured Step, the next Patient Mark, Prepared Dart or Precision Strike costs 35% less Energy; any intervening cast ends the sequence. Field `discount`, magnitude 0.35; bound 0.5; `patient_mark`, `prepared_dart`, `precision_strike`. |

## Authority, transactions and compatibility

Existing stat calculation and skill preparation own Talent effects and previews. Static capacity modifiers join ordinary effects; conditional contracts use existing owned buffs, statuses, Combo/Flow, Mark and Sanctuary geometry. Only one previous action is retained for three seconds; any intervening cast replaces it. Counter follow-through is consumed once and universal Evade never primes it. Accepted Focus/Regroup opens one three-second command window per six seconds. No new attacks, RNG draws, hidden observations, minion cap changes or world/history scans.

Talent discounts share the existing passive 50% reduction ceiling before Set discounts. Allocated Talent builds use a single action-local refund ceiling of 75% of the actual paid cost across ordinary, F19 and Set refunds; generators/restores remain separate and retain their positive-primary-action gate. Legendary source/trigger definitions remain unchanged. Target Talent damage scales the primary request once, before the existing damage resolver; multi-hits reuse one target factor. DoT, minion attacks and Legendary secondary requests cannot re-enter Talent preparation or establish sequence tokens. Set piece count and source windows remain equipment-owned.

Free reset requires a living character in town. It refunds weighted costs, removes static effects, uses absolute HP/resource clamping without refill, preserves skills/attributes/Paragon/equipment/cooldowns, and persists before invalid boosted windows/tokens are reconciled. Failed saves restore allocation, SkillBook read state, exact derived stats/vitals, pre-existing effects/tokens and unrelated pending-save state. Removed duration Talents cancel affected owner/minion class buff/readiness windows only after success; existing resolved poison/burn/slow snapshots remain cast-earned outcomes under the ranked-skill contract. No Talent transient persists.

New presets capture Talents, including explicit empty allocation, in both Build-only and Build + Equipment modes. Old recipes with **no Talent field** preserve current allocation. Present empty recipes intentionally clear it. Preview exposes Talent changes, contracts and weighted remaining points. F24 Full applies skills/slots/attributes/Talents/exact equipment in one save; intentional Build-only retains current equipment while applying Talents. Paragon survives both. The F24 ownership planner, storage positions, canonical identity, source rebinding and failure rollback are reused.

Character `skill_build_json` safely extends its validated generic object with an optional `talents` map (node → 1). Zero-Talent serialization keeps the historical character JSON shape. Preset generic version-1 JSON adds an optional `talents` recipe; new captures always include it, including `[]`. Readers reject duplicate keys/nodes, wrong classes/types, missing prerequisites and weighted over-budget maps. Schema 16 remains valid: no tables/columns/migration/version bump or redundant earned-point storage. Independent-process reloads cover all nine classes.

Build Tab follows Skills → Attributes → Presets → Paragon → Talents. Keyboard, mouse row/button selection, scrolling, preview/confirm/cancel and name-focus isolation share existing modal navigation. Text states distinguish locked/available/allocated. Python exposes immutable `talents()`, `talent_points`, `preview_talent()`, `allocate_talent()`, `reset_talents()`; commands are identical to manual input. Combined Stats include ordinary base/growth/attributes/equipment/Paragon/Talent modifiers. Conditional effects are explicit factual contracts rather than duplicated UI formulas.

## Controlled four-build matrix

Authoritative receipt: `build/validation/batch-f25/measurements-source-final.json`. All 36 initialized level-40/rank-five encounters complete with **zero deaths, potions and Evades**, and replay exactly. Each class holds equipment, slots/ranks, attributes, Paragon, seed and level-40 tier-3 Grave Warden ×10 HP encounter fixed. Same declared factual control policy across arms. A = path A full + other Tier 1+2; B = path B full + other Tier 1+2 (six spent/five nodes). Mixed = Tier 1+2 of each path (four spent; leaves two intentionally unused). Six allocated nodes would cost eight and are illegal. Exact allocations, casts, mechanic/individual-node triggers and regenerated resource are in the receipt. Every focused capstone triggers at least once.

Cells below: **damage dealt / received; resource generated / spent; seconds; focused capstone triggers**. Zero and mixed have no capstone. Different overkill/casts and durations are factual encounter results, not balance rankings.

| Class | Zero | A focused | B focused | Mixed |
| --- | --- | --- | --- | --- |
| Warrior | 3076.315/35.836; 36.000/129.200; 6.817; 0 | 3076.315/35.836; 43.840/111.860; 6.817; 1 | 3076.315/35.836; 33.520/88.400; 6.817; 5 | 3076.315/35.836; 48.000/119.000; 6.817; 0 |
| Ranger | 2393.229/7.284; 0.000/108.800; 3.717; 0 | 2340.625/7.284; 0.000/87.380; 3.417; 4 | 2393.229/7.284; 0.000/79.220; 3.617; 4 | 2393.229/7.284; 0.000/99.620; 3.617; 0 |
| Mage | 2412.000/7.575; 0.000/132.000; 3.417; 0 | 2412.000/7.575; 0.000/125.455; 3.417; 1 | 2345.175/7.575; 0.000/115.000; 3.417; 4 | 2412.000/7.575; 0.000/132.000; 3.417; 0 |
| Rogue | 2709.083/14.429; 0.000/96.900; 3.117; 0 | 2417.370/14.429; 0.000/76.160; 2.700; 2 | 2657.783/14.429; 0.000/76.670; 2.717; 3 | 2657.783/14.429; 0.000/91.460; 2.717; 0 |
| Martial Artist | 2696.049/26.822; 83.300/83.300; 5.850; 0 | 2696.049/26.822; 73.780/73.780; 5.850; 2 | 2651.396/26.822; 78.540/78.540; 5.583; 1 | 2696.049/26.822; 81.940/81.940; 5.850; 0 |
| Summoner | 2673.094/14.567; 0.000/79.900; 7.717; 0 | 2673.094/14.567; 0.000/57.715; 7.717; 2 | 2673.094/14.567; 0.000/59.415; 7.717; 2 | 2673.094/14.567; 0.000/69.615; 7.717; 0 |
| Knight | 3663.431/117.338; 23.468/180.200; 19.717; 0 | 3615.656/122.388; 16.041/167.450; 20.367; 1 | 3724.544/98.624; 31.488/180.710; 17.617; 4 | 3568.017/99.218; 30.894/172.805; 17.767; 0 |
| Barbarian | 2710.823/54.323; 110.500/127.500; 6.517; 0 | 2733.792/54.323; 101.150/116.450; 6.317; 1 | 2710.823/54.323; 96.050/106.250; 6.517; 2 | 2710.823/54.323; 101.150/116.450; 6.517; 0 |
| Assassin | 2667.250/57.714; 0.000/100.300; 7.267; 0 | 2667.250/57.714; 0.000/87.465; 7.267; 1 | 2667.250/57.714; 0.000/87.465; 7.267; 1 | 2667.250/57.714; 0.000/92.820; 7.267; 0 |

All nine classes also pass equipment-aware A → B → A: different skill/passive ranks/slots, attributes, Talents, four Set pieces/two same-power Legendary rings versus nine ordinary items; carried and stashed targets, exact canonical item conservation, preview/final stats, no duplicate powers/pieces, HP/resource 19/2, cooldowns 7.5s and Paragon level 3/XP 123 preserved. Separate tests inject full-apply failure with Talent capstones and check exact equipment/storage/stat/effect rollback plus intentional Build-only gear preservation.

## Progression and performance

Point tests cover level 19, each grant and intervening pre-grant boundary, level 40/cap, repeated resets and level/load defaults. One full path plus the other first two tiers spends six; both full paths reject; a three-point character with two spent cannot buy a two-point capstone. Resets refund exactly the weighted spend, never duplicate earned points.

Local simulation median milliseconds per step, three 600-step samples per class. Idle zero versus idle six spent points measures passive overhead; active zero versus trigger-heavy measures the action policy with and without Talents. No runtime budget is widened. Initialized 1e9-HP actors prevent premature termination during timing; source simulation timings do not measure native UI latency.

| Class | Idle zero | Idle six points | Active zero | Trigger-heavy |
| --- | --- | --- | --- | --- |
| Warrior | 0.01789 | 0.01934 | 0.03341 | 0.03715 |
| Ranger | 0.01726 | 0.01795 | 0.03752 | 0.03676 |
| Mage | 0.01767 | 0.01928 | 0.03119 | 0.03741 |
| Rogue | 0.01783 | 0.01885 | 0.04439 | 0.04863 |
| Martial Artist | 0.01775 | 0.01806 | 0.03368 | 0.03557 |
| Summoner | 0.01804 | 0.01897 | 0.07709 | 0.08176 |
| Knight | 0.01860 | 0.02031 | 0.03173 | 0.03557 |
| Barbarian | 0.01708 | 0.01841 | 0.03257 | 0.03607 |
| Assassin | 0.01783 | 0.01798 | 0.03346 | 0.03563 |

## Validation and retained corrections

Added **195 focused F25 tests**. Final focused catalog check: **195 passed** (3.14s); expanded build/attribute/preset/loadout integration: **489 passed** (14.81s). The final maintained suite on the final production catalog: **4,659 passed**, zero failures/errors/skips, four workers, **54.20685s**, each collected case executed once (`full-source-final/summary.json`). The F24 starting count of 4,464 is verified; final increase is exactly 195. Earlier complete runs also passed 4,659 in 54.80614s and 54.35577s, retained because subsequent telemetry/rank review changed production.

Both maintained-validator passes: **21/21 passed** (20 existing commands plus F24 loadout measurements). Includes 47 headless flows, 51 runtime examples, 23 save layouts, generated API/controls/examples, catalogs/ranks/builds, equipment/preset validation, F11/F12/F19/F20. F19 completes all 135 encounters with zero deaths. Historical retry matches **63 combat, 36 layout/currency and 10 navigation** dictionaries exactly; separate F23 zero-mutator comparison matches **six** controlled receipts exactly. Nine class loadout matrices provide 27 successful full applies; F25 provides 36 controlled encounters and 36 three-repeat performance workloads. `measurements-source-final.json` is authoritative; earlier measurement receipts are retained as superseded.

Retained corrections: `integration-initial.log`: 293 passed/one failed because the historical-payload fixture made a new F25 recipe. It now explicitly constructs the old omitted-field recipe while keeping exact payload assertions. `focused-initial.log`: 430 passed/two failed; registered new commands in the shared checked queue and corrected that fixture's expected legacy record. `focused-expanded.log`: 455 passed; `focused-final-preflight.log`: 476 passed. `focused-final.log`: 194 passed/one failed because the Counter fixture omitted the required damage-type argument; corrected expanded integration passes 489. `historical.log` initially failed solely because a new zero-valued training field altered receipt shape; removed that field and kept Talent facts in events, then exact historical retry passed. `f23-zero.log` retained a helper import-path failure; run through the repository Python path, all six exact comparisons passed (`f23-zero-retry.log`). Final F25-only telemetry/catalog retries each pass 195.

Receipt review corrected the originally ineffective Arcane Pulse discount (the actual skill is free) to +2 Mana per successful primary action, without changing an existing coefficient. Added explicit empty-cast trigger suppression. Final rank-10 review found Flame/poison/Counter duration ceilings saturated before contributing: the new Talent ceilings are now 8s/8s/2s, with longer pre-existing ranked/power durations never reduced. Guard retains its existing duration cap; the first Bastion node instead reduces new-cast base recovery by 0.5s with a 5s floor. These changes triggered the final focused/matrix/full-suite reruns. Every focused capstone now has a positive controlled trigger receipt. No assertions, skips, existing coefficients, unrelated goldens or runtime budgets were weakened.

Final evidence stays under `build/validation/batch-f25/`, including all earlier failed logs and corrected retries. Idle six-point versus zero-Talent overhead medians span **0.00015–0.00171 ms** per step (approximately 0.15–1.71 microseconds); active comparisons include differing cast/resource decisions and timing noise and do not imply path balance.

## Native/frozen owner checklist

Native/frozen acceptance remains pending; no unchanged display blocker was reprobed and no existing candidate overwritten. A future manually prepared F25 candidate must check: five-tab order and name focus; mouse/keyboard selection/scrolling and readable descriptions; textual prerequisites/1/1/2 costs; capstone confirm/cancel and insufficient-point rejection; below-max-HP/resource reset; both preset capture modes and Full/Build-only preview/apply; restart persistence. Human readability, input/focus on desktop and class/path balance are unaccepted by headless results. Earlier candidates do not represent F25. Stop at F25.
