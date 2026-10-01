# v0.2 Phase 5 balance baseline

> Historical v0.2 development record; stable v0.2.0 is complete. Version and result claims below describe the original session.

Historical Phase 5 measurements below were taken at `0.2.0.dev0`, API 1.0, schema 6. Current scope remains frozen for `0.2.0-rc1`; see the RC1 validation report (superseded; retained in Git history). Automated validation complete; human playtesting deferred by release decision. Only the three empty movement Rank 2 cooldown steps have been corrected. Human-tested builds: **0**; human balance conclusions remain pending.

## Reproduction and measurement boundaries

Current independent reproduction: `.venv/bin/python -m tools.build_audit` and `.venv/bin/python -m tools.campaigns` from the repository root. Results go to ignored `build/validation/`. Historical Phase 4 JSON is not shipped; retained equality statements below describe the original measurement session. This table preserves fixture declaration order, with no tiers or rankings.

Campaign source: `docs/v020-phase5-campaigns.json` (removed reproducible output). Training measurements were rerun twice; exact Phase 4 equality: **True**. Character level is **20**, equipment item level **37**; the old fixture description calls the equipment level 37, not the character level.

DPS, paid/generated resources, passive and Legendary counters come from the ten-second dummy scenario. Clear duration, incoming damage and deaths come from the normal campaign. These are separate experiments. Single/group/reactive dummy setups differ; lightning has five targets, other groups three, reactive builds have a sparring attacker. Dummy DPS cannot establish class superiority.

Explicit generated resource is capped restoration and excludes continuous regeneration. Net depletion differs from gross payment. Continuous passives/powers are not activation events; zero activations do not establish uselessness. Status seconds mean any affected dummy, not summed victim-seconds.

## Fifteen fixtures

| Class | Build | Dummy scenario | Active/passive | DPS | Normal result | Run ticks / seconds | Damage taken | Deaths | Resource paid / explicit generated | Mechanic usage | Passive / Legendary activations |
| --- | --- | --- | --- | ---: | --- | --- | ---: | ---: | --- | --- | --- |
| warrior | warrior_whirlwind | group | 2/2 | 822.91 | clear | 8173 / 136.22 | 56.49 | 0 | 74.80 / 44.92 | Combo 0/0; Flow 0/0; counter 0; trap 0; burn 0; retaliation 0 | 16 / 5 |
| warrior | warrior_burst | group | 3/1 | 756.59 | clear | 8455 / 140.92 | 60.46 | 0 | 47.60 / 34.00 | Combo 0/0; Flow 0/0; counter 0; trap 0; burn 0; retaliation 0 | 12 / 4 |
| warrior | warrior_defensive | reactive | 2/2 | 216.32 | clear | 9091 / 151.52 | 82.07 | 0 | 27.20 / 0.00 | Combo 0/0; Flow 0/0; counter 0; trap 0; burn 0; retaliation 9 | 9 / 0 |
| ranger | ranger_crit | single | 2/2 | 446.98 | clear | 7117 / 118.62 | 11.21 | 0 | 81.60 / 0.00 | Combo 0/0; Flow 0/0; counter 0; trap 0; burn 0; retaliation 0 | 25 / 0 |
| ranger | ranger_aoe | group | 3/1 | 792.45 | clear | 7003 / 116.72 | 13.30 | 0 | 209.88 / 0.00 | Combo 0/0; Flow 0/0; counter 0; trap 0; burn 0; retaliation 0 | 14 / 9 |
| ranger | ranger_mobility | group | 3/1 | 415.52 | clear | 7333 / 122.22 | 12.27 | 0 | 48.40 / 0.00 | Combo 0/0; Flow 0/0; counter 0; trap 0; burn 0; retaliation 0 | 1 / 2 |
| mage | mage_fire | group | 2/2 | 1706.82 | clear | 8581 / 143.02 | 14.15 | 0 | 137.15 / 0.00 | Combo 0/0; Flow 0/0; counter 0; trap 0; burn 6; retaliation 0 | 66 / 2 |
| mage | mage_frost | group | 3/1 | 1702.13 | clear | 8383 / 139.72 | 13.64 | 0 | 266.10 / 0.00 | Combo 0/0; Flow 0/0; counter 0; trap 0; burn 0; retaliation 0 | 78 / 3 |
| mage | mage_lightning | group | 3/1 | 1719.28 | clear | 8401 / 140.02 | 11.95 | 0 | 225.94 / 0.00 | Combo 0/0; Flow 0/0; counter 0; trap 0; burn 0; retaliation 0 | 9 / 3 |
| rogue | rogue_crit | single | 3/1 | 846.19 | clear | 7177 / 119.62 | 86.20 | 0 | 285.20 / 0.00 | Combo 27/27; Flow 0/0; counter 0; trap 0; burn 0; retaliation 0 | 0 / 9 |
| rogue | rogue_poison | group | 2/2 | 475.12 | clear | 7123 / 118.72 | 54.27 | 0 | 170.80 / 59.00 | Combo 7/4; Flow 0/0; counter 0; trap 0; burn 0; retaliation 0 | 28 / 4 |
| rogue | rogue_trap | group | 3/1 | 782.58 | clear | 6949 / 115.82 | 40.59 | 0 | 309.70 / 0.00 | Combo 13/11; Flow 0/0; counter 0; trap 3; burn 0; retaliation 0 | 0 / 3 |
| martial_artist | martial_flurry | single | 3/1 | 361.44 | clear | 7243 / 120.72 | 58.86 | 0 | 119.70 / 119.70 | Combo 0/0; Flow 3/0; counter 0; trap 0; burn 0; retaliation 0 | 7 / 7 |
| martial_artist | martial_counter | reactive | 3/1 | 221.51 | clear | 7345 / 122.42 | 62.83 | 0 | 27.20 / 20.40 | Combo 0/0; Flow 3/0; counter 3; trap 0; burn 0; retaliation 0 | 3 / 4 |
| martial_artist | martial_spirit | group | 4/0 | 492.22 | clear | 7273 / 121.22 | 65.27 | 0 | 85.50 / 85.50 | Combo 0/0; Flow 12/9; counter 0; trap 0; burn 0; retaliation 0 | 0 / 4 |

## Equipment, ranks and statuses

The JSON records every slot, learned rank, equipped rank, deduplicated fixture power and every item base/affix roll. Burn/poison/slow uptime, crits, hits and resource net depletion are retained. Normal damage and clear/fail are in each `normal` record. Human session records use the template in the blank human report (removed; retained in Git history); unavailable metrics remain unknown.

## Within-class observations and investigations

- Warrior: compare Whirlwind, Rally burst and guarded defense. Defensive retaliation resolves nine times against the sparring attacker, whose damage is outside dummy DPS. Defense tradeoffs need matched incoming-threat human tests.
- Ranger: compare isolated crit, area volleys and mobility windows. Splitting Arrows has zero dummy activations in an isolated single-target setup; test groups before calling it broken.
- Mage: fire and frost use three targets; lightning uses five. Fire/frost dummy damage is over twice Warrior area damage, but normal campaign damage and duration do not reproduce that ratio. No 3× class advantage without downside is established. Match geometry, equipment and incoming threats before judging this outlier.
- Rogue: finisher uses one target; poison/trap use groups. Combo generation/spending, poison and trap counters show functioning paths, but cannot establish strict domination across differing contexts.
- Martial Artist: Flurry uses one target; Counter uses a reactive attacker; Spirit Burst uses a group. Equal explicit paid/generated Spirit in two fixtures is intended hit generation with a cap, not evidence of an infinite loop. Sustained missed-hit/starvation tests and human threat timing remain pending.

## Four slots and passive selection

- warrior: warrior_whirlwind 2 active/2 passive, warrior_burst 3 active/1 passive, warrior_defensive 2 active/2 passive. Passive fixture frequency: battle_reserves 2/3, sweeping_discipline 1/3, retaliatory_guard 1/3, iron_skin 1/3. Catalog passives absent from this fixture sample: battle_training, rage_flow, endurance, cry_discipline.
- ranger: ranger_crit 2 active/2 passive, ranger_aoe 3 active/1 passive, ranger_mobility 3 active/1 passive. Passive fixture frequency: keen_eye 1/3, lone_marksman 1/3, efficient_volley 1/3, skirmisher 1/3. Catalog passives absent from this fixture sample: volley_training, fleet_foot, endurance, binding_focus.
- mage: mage_fire 2 active/2 passive, mage_frost 3 active/1 passive, mage_lightning 3 active/1 passive. Passive fixture frequency: burning_soul 1/3, elemental_exposure 2/3, storm_discipline 1/3. Catalog passives absent from this fixture sample: frozen_heart, arcane_flow, endurance, mana_recovery, blink_guard.
- rogue: rogue_crit 3 active/1 passive, rogue_poison 2 active/2 passive, rogue_trap 3 active/1 passive. Passive fixture frequency: deadly_precision 1/3, venom_mastery 1/3, toxic_momentum 1/3, prepared_traps 1/3. Catalog passives absent from this fixture sample: energy_discipline, opportunist, elusive_steps, endurance, control_exploit, finisher_discipline.
- martial_artist: martial_flurry 3 active/1 passive, martial_counter 3 active/1 passive, martial_spirit 4 active/0 passive. Passive fixture frequency: thousand_hands 1/3, patient_guard 1/3. Catalog passives absent from this fixture sample: swift_hands, flowing_form, spirit_discipline, measured_sequence, iron_counter, fleet_stance, endurance, burst_discipline.

No passive appears in all three fixtures of its class. Hand-authored selections are not human pick rates. Catalog passives absent from these fifteen fixtures are untested by this selection sample, not rejected by players. Continuous modifiers need controlled removal comparisons before judging value. Human testing should attempt all five active/passive ratios, retaining ordinary attack; no slot-count change is justified.

## Rank, resource, Legendary and Python findings

Existing Phase 4 tests cover ranks 1–5, selected 3/5 breakpoints, slot ratios, bounded resource restoration and non-recursive proc paths. A full rank-definition audit (generated evidence removed; see reproduction commands) records every active/passive at ranks 1–5 and the exact fields changed at each step. These are resolved definitions, not combat measurements or subjective value scores. Baseline fixtures use ranks 3/5, so they do not alone prove rank pacing or absence of starvation at low level. Resolved before human playtest: the three formerly Medium empty Rank 2 findings for Ranger Dash, Mage Teleport and Rogue Shadowstep. Final Legendary/class-mechanic resolution confirmed Rank 1 and Rank 2 were identical: zero damage/duration fields multiplied by rank scaling remain zero, movement distance/range are unscaled, and default cost/cooldown factors are both 1 at ranks 1/2. Only these skills now use cooldown factors `(1, .975, .95, .9, .85)`. Dash Rank 2 changes 4 to 3.9 seconds; Teleport and Shadowstep change 5 to 4.875 seconds. Costs, range, geometry, mechanics and ranks 3–5 stay intact. Each adjacent rank now has a distinct cooldown. The cast applies the same ranked cooldown with existing CDR/attack-speed factors; the build panel, next-rank preview and public SkillView share its definition. The HUD shows its actual remaining countdown; no separate skill-hover tooltip exists. Focused regressions are in `tests/test_mobility_ranks.py`; stable validation is recorded in [the release report](../../releases/v0.2.0/RELEASE_REPORT.md). No global rank model is changed.

The fifteen shipped public strategies differ in generator/spender order, status refresh, setup windows, positioning and observed counter threats. Shared navigation/loot logic is intentional. Human judgment of meaningful strategy differences and API sufficiency is pending; no convenience API or fog exposure is added.

## Difficulty and performance limits

The existing 25 scenarios cover 15 equipped normal fixtures, five fresh three-run campaigns and five selected Trial 1 builds. They do not establish mid-progression archetype coverage or highest-Trial balance. Human early/mid/high-normal observations are still required; Trial 10 is not a tuning target.

Fresh dummy measurements and exact replay took 4.09s locally. Per-fixture wall timings are in JSON, host/load dependent and unsuitable for performance regression claims. Campaign wall timings are retained in the campaign records. JSON also records resource min/max and empty ticks, emitted/retained events, peak enemy status count and peak traps for the observed dummy replay. Emitted events exclude the first sampled tick. These finite ten-second samples do not establish sustained performance or low-rank resource health. VFX accumulation, UI frame-time and multi-monitor human measurements remain pending; no optimization is justified by this dataset.

## Changes and before/after evidence

The three empty Rank 2 cooldown steps are corrected as described above. The retained Rank 3/5 dummy baseline is unaffected; no DPS, cost, range or mechanic coefficient changed. Future corrections require problem evidence, controlled before measurement, smallest adjustment, after measurement and focused regression coverage. No automated tuning is performed.

## Read-only ten-second observations

| Build | Resource min / max / capacity | Empty-resource ticks | Emitted / peak retained events | Peak enemy statuses / traps |
| --- | --- | ---: | --- | --- |
| warrior_whirlwind | 263.04 / 278.00 / 278.00 | 0 | 130 / 158 | 0 / 0 |
| warrior_burst | 254.20 / 278.00 / 278.00 | 0 | 116 / 139 | 0 / 0 |
| warrior_defensive | 264.40 / 278.00 / 278.00 | 0 | 71 / 94 | 0 / 0 |
| ranger_crit | 277.60 / 298.00 / 298.00 | 0 | 73 / 94 | 0 / 0 |
| ranger_aoe | 163.32 / 283.62 / 298.00 | 0 | 120 / 143 | 0 / 0 |
| ranger_mobility | 281.00 / 298.00 / 298.00 | 0 | 59 / 83 | 3 / 0 |
| mage_fire | 338.10 / 361.30 / 378.00 | 0 | 185 / 212 | 3 / 0 |
| mage_frost | 210.57 / 357.58 / 378.00 | 0 | 189 / 211 | 3 / 0 |
| mage_lightning | 248.06 / 362.11 / 378.00 | 0 | 157 / 187 | 0 / 0 |
| rogue_crit | 91.00 / 279.25 / 288.00 | 0 | 109 / 129 | 1 / 0 |
| rogue_poison | 253.20 / 283.55 / 288.00 | 0 | 131 / 156 | 3 / 0 |
| rogue_trap | 67.40 / 265.95 / 288.00 | 0 | 157 / 180 | 4 / 1 |
| martial_flurry | 285.90 / 297.00 / 297.00 | 0 | 119 / 139 | 1 / 0 |
| martial_counter | 290.20 / 297.00 / 297.00 | 0 | 96 / 119 | 1 / 0 |
| martial_spirit | 268.50 / 297.00 / 297.00 | 0 | 103 / 125 | 1 / 0 |

Empty-resource ticks are sampled after each simulation tick, not failed-cast counts. A build can lack enough resource for a skill while still above zero. No empty ticks in heavily geared fixtures do not establish low-level usability. Continuous regeneration rate is recorded separately in JSON; explicit generation in the main table excludes it.
