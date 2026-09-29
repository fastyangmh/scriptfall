# v0.2 Phase 4 — expanded build archetypes

> Implementation snapshot for this development phase. Counts and validation results below describe that stage; see [current builds](BUILDS.md) and [current playtest status](PHASE5_REPORT.md) for the present baseline.

Phase 4 completion criteria are satisfied. Development version **0.2.0.dev0**, public API **1.0**, save schema **6**. **Phase 5 has not begun.**

## 1–2. Active and passive counts

| Class | Active skills | Passives including Endurance | Legendary powers |
| --- | ---: | ---: | ---: |
| Warrior | 8 | 8 | 5 |
| Ranger | 8 | 8 | 5 |
| Mage | 8 | 8 | 5 |
| Rogue | 8 | 10 | 4 |
| Martial Artist | 8 | 10 | 4 |

Sixteen actives and sixteen passives were added. Historical free starter IDs, unlock gates and defaults remain unchanged. New actives cost one point to learn, as passives do; they are not auto-learned or auto-equipped. `ClassDefinition.skills` deliberately retains the free starter tuple; `active_skills` and the skill-book catalog expose the complete roster. Exactly four shared slots remain. All five active/passive ratios are tested for all five classes, and a fifth slot is rejected atomically. Ordinary attack remains available in every mix.

## 3. Rank milestones

Ranks remain 1–5 with the existing point budget and nonlinear numerical tables. Data adds selected mechanical breakpoints without per-rank simulation branches:

| Skill | Rank 1 | Rank 3 | Rank 5 |
| --- | --- | --- | --- |
| Heavy Strike | Single target | 12-radius splash | 20-radius splash |
| Piercing Shot | 2 hits/victim | 3 hits/victim | 4 hits/victim |
| Binding Arrow | 14 radius | 21 radius | 28 radius |
| Lightning Orb | 2 hits, 1 bounce | 3 hits, 1 bounce | 3 hits, 2 bounces |
| Arcane Pulse | 38 radius | 47.5 radius | 57 radius |
| Crippling Cut | 1 Combo Point | 2 Combo Points | 2 Combo Points, stronger/longer control |
| Venom Burst | 35 radius | 42 radius | 52.5 radius |

All new actives are tested at every rank. Unmodified numerical tables and existing rank-one behavior remain covered. The full [roster/rank documentation](BUILDS.md) describes costs, targets and effects.

## 4. Build archetypes

- Warrior: Rage/Whirlwind area pressure; Rally/Heavy Strike setup and burst; Bulwark/retaliation defense. Cleave generates Rage once per successful cast; armor windows enable guarded responses.
- Ranger: isolated precision and critical attacks; narrow piercing multihits and wide volleys; slow/reposition firing windows. Ranger remains ranged and has no Combo system.
- Mage: fire/burn maintenance; prior-slow Ice Lance payoff; repeated lightning chains and close-range Mana generation. All spells use the existing Mana resource.
- Rogue: faster Combo setup and priority finishers; poison spreading via an area Combo spender; prepared traps and controlled approaches. Combo remains capped at three.
- Martial Artist: alternating hit generators and Flurry; visible-threat Counter timing and capped Spirit restoration; Centering followed by Flow spending. Flow stays capped at three and Spirit has no new intrinsic idle regeneration.

Conditional passives share explicit centralized hooks for cost efficiency, existing status payoff, isolated victims, generator restoration, mobility windows, buff refunds, guarded retaliation and successful Counter restoration. Reductions/refunds are bounded, generator restoration happens once per cast, and retaliatory damage does not re-enter incoming-hit hooks. No generalized rules engine was added.

## 5. Legendary additions

| Power | Class | Behavior |
| --- | --- | --- |
| Rallied Impact | Warrior | Rally primes the next damaging cast within 3s for +40% damage. |
| Moving Sights | Ranger | Reposition primes the next damaging cast within 3s for +35% damage. |
| Lasting Embers | Mage | Burn applications last 2s longer. |
| Shadow Opportunity | Rogue | Shadowstep primes the next damaging cast within 3s for +35% damage. |
| Centered Force | Martial Artist | Centering primes the next damaging cast within 3s for +40% damage. |

There are 23 powers total. Original powers count toward archetype coverage. Existing eligible drops, item generation, deduplicated equipment activation, extraction, Legendary library, application, crafting and persistence own all additions. Each new power has drop→extract→apply→equip→save/reload coverage. Priming can be consumed by ordinary attack; setup strategies explicitly stop automatic pursuit when preserving a chosen spender window.

## 6. Affix/equipment audit

Two conservative prefixes expand the existing pool from 48 to **50**: **Venomous** supplies poison damage on offensive items; **Charged** supplies lightning damage on intelligence-compatible items. Both retain the existing tier thresholds, family exclusion, weights, drop generation, reroll and persistence paths. Generic primary stats, attack, crit, speed, cooldown, resources and defense already support Flow and the remaining archetypes. No separate Flow affix family is needed. All 20 base items remain available under existing equipment rules.

Elemental bonuses resolve once through the common damage pipeline, including periodic damage. Trap snapshots no longer pre-apply poison bonuses before that pipeline. No equipment sets, gold, upgrade materials, enhancement, new classes/themes, cap increases or monster expansion were introduced. Existing v0.1 crafting resources were retained.

## 7. Factual scripting and instrumentation

Visible frozen enemy views add `reach` and `attack_cooldown`; they expose observation facts, not predicted actions or hidden attackers. The Counter strategy uses these with distance and current effects. Manual and Python casts share authoritative targeting, ranked definitions, passive cost calculation, geometry and mechanics. All sixteen new actives have exact command/snapshot parity coverage.

Rank-resolved definitions/next-rank views expose hits, radius, chaining, Combo generation, burn duration/potency, resource generation/restoration and conditional payoff. Readiness uses the same cost helper as actual casts. API reference, scripting guide, gameplay README, roadmap, examples and shipped API resource are updated. The detached Programming Window architecture and five-class creation roster are retained.

Training adds gross paid resources, capped explicit resources generated, burn applications, separate burn/poison/slow uptime, guarded retaliations and resolved Legendary activations. Existing net-depletion and continuous-passive metrics remain. Explicit conditional hooks emit bounded factual events, while continuous stats and proximity armor are not represented as cast procs. Status uptime is time with at least one affected dummy, not summed victim-seconds.

Burn reuses the existing deterministic status clock: one independently refreshable stack, replacement of potency/duration, preserved one-second tick phase, final boundary ticks, no tick crit/RNG. Poison, bounded traps, refreshable slows, Combo and Flow retain their established rules. Transient status/mechanic state resets under existing transition/load semantics.

## 8. Fixture inventory

Fifteen immutable declarations in [phase4_builds.py](../../../tools/phase4_builds.py) provide four slots, active/passive mix, exact rank targets, generated level-37 equipment using per-slot seeds 100–108, a deduplicated power, a standalone public Python strategy and expected mechanic use. Their complete inventory is in [phase4-builds.md](BUILDS.md); equipment bases and every affix roll are recorded in the measurement JSON.

- Warrior: `warrior_whirlwind`, `warrior_burst`, `warrior_defensive`.
- Ranger: `ranger_crit`, `ranger_aoe`, `ranger_mobility`.
- Mage: `mage_fire`, `mage_frost`, `mage_lightning`.
- Rogue: `rogue_crit`, `rogue_poison`, `rogue_trap`.
- Martial Artist: `martial_flurry`, `martial_counter`, `martial_spirit`.

The scripts share ordinary navigation/loot policies but make different combat choices: setup windows, isolated priority targets, poison/burn refresh, control before payoff, group chains, trap preparation, threat timing and alternating generators. They import only public gameplay APIs. Existing Phase 1/2 examples and fixtures remain tested.

## 9. Factual build measurements

All fifteen ten-second fixtures replay exactly under explicit seeds. Single, group and reactive scenarios are declared separately; lightning uses five dummies to exercise the extra bounce, other groups use three, and reactive fixtures add a visible sparring attacker. Damage counts dummy damage; retaliation against the sparring attacker is recorded separately through its trigger count. No build is ranked.

| Build | Scenario | Damage | DPS | Hits/crits | Gross paid / generated | Mechanic evidence |
| --- | --- | ---: | ---: | --- | --- | --- |
| warrior_whirlwind | group | 8229.12 | 822.91 | 84/13 | 74.80 / 44.92 | Conditional/buff casts |
| warrior_burst | group | 7565.94 | 756.59 | 65/9 | 47.60 / 34.00 | Conditional/buff casts |
| warrior_defensive | reactive | 2163.17 | 216.32 | 22/3 | 27.20 / 0.00 | Retaliations 9 |
| ranger_crit | single | 4469.79 | 446.98 | 25/11 | 81.60 / 0.00 | Conditional/buff casts |
| ranger_aoe | group | 7924.48 | 792.45 | 69/27 | 209.88 / 0.00 | Conditional/buff casts |
| ranger_mobility | group | 4155.20 | 415.52 | 34/14 | 48.40 / 0.00 | Conditional/buff casts |
| mage_fire | group | 17068.21 | 1706.82 | 96/18 | 137.15 / 0.00 | Burns 6 |
| mage_frost | group | 17021.26 | 1702.13 | 81/19 | 266.10 / 0.00 | Conditional/buff casts |
| mage_lightning | group | 17192.76 | 1719.28 | 126/28 | 225.94 / 0.00 | Conditional/buff casts |
| rogue_crit | single | 8461.90 | 846.19 | 39/23 | 285.20 / 0.00 | Combo generated 27; Combo spent 27 |
| rogue_poison | group | 4751.18 | 475.12 | 60/15 | 170.80 / 59.00 | Combo generated 7; Combo spent 4 |
| rogue_trap | group | 7825.82 | 782.58 | 78/22 | 309.70 / 0.00 | Combo generated 13; Combo spent 11; Traps 3 |
| martial_flurry | single | 3614.39 | 361.44 | 66/18 | 119.70 / 119.70 | Flow gained 3 |
| martial_counter | reactive | 2215.15 | 221.51 | 37/12 | 27.20 / 20.40 | Flow gained 3; Counters 3 |
| martial_spirit | group | 4922.19 | 492.22 | 47/14 | 85.50 / 85.50 | Flow gained 12; Flow spent 9 |

Full factual metrics, ranks, powers and gear: measurement JSON (generated evidence removed; see reproduction commands). Explicit resource generation excludes continuous regeneration and is capped by available capacity. Legendary activations require resolved cast changes; continuous Iron Fortress is excluded, and Splitting Arrows does not activate against an isolated single dummy. These are measurement limitations, not hidden scores.

## 10. Persistence/schema result

**Schema remains 6.** No SQLite migration, static-content table or ORM change was added. New actives are paid catalog entries, so historical free-grant budget validation and saved learning/ranks/four slots stay valid. Existing saves do not acquire or equip new skills. Free town respec restores original starter grants/default slots and the earned point budget.

Current five-class autosave/reload and populated schema-5 v0.1 migration tests pass. A separate read-only audit copied a real schema-6 database with four characters and a schema-5 backup with two characters into temporary directories. All existing schema-6 rows, builds and source bytes were preserved; the schema-5 migration preserved pre-existing columns, created the established backup and retained scripts. Real-save evidence (generated evidence removed; see reproduction commands).

## 11. Exact test count

Untouched baseline: **931 passed in 1228.90s (20:28)**, no failures or skips. Baseline log (generated evidence removed; see reproduction commands).

Final complete suite: **1191 passed**, no failures or skips. Every test file is covered exactly once in the accepted groups: **275 + 134 + 172 + 610**. Exact commands/file coverage (generated evidence removed; see reproduction commands). Coverage includes every new active at ranks 1–5, selected breakpoints, every new passive, all slot ratios, tags, Legendary/crafting interactions, bounded status timing, readiness/parity, fog-safe attack facts, deterministic fixtures, schema/save compatibility and shipped documentation.

After the full suite, the final build-panel cost caption passed all three targeted UI cases. The Burst Warrior fixture now uses Battle Reserves so its fourth slot contributes on-hit Rage; all **184 Phase 4 tests** passed again, and its measurements, normal campaign, exact replay and Trial record were regenerated. These follow-up commands and logs are included in the validation manifest.

The first heavily concurrent attempt overlapped four pytest workers with four campaign workers. One old Frost example hit the unchanged 100ms wall execution deadline; its isolated rerun passed in 24.46s, and its entire 134-test group passed under lower contention. Initial deadline evidence (generated evidence removed; see reproduction commands). Runtime budgets, assertions and gameplay requirements were not relaxed. The final content/resource group was rerun after adding slot-mix and shipped-reference checks.

## 12. Headless result

**Passed:** all 15 declared build fixtures clear normal content, all five classes finish fresh level-one three-run campaigns without benchmark equipment, and one selected build per class clears Trial 1. All 25 scenarios record damage, damage taken, duration, deaths and mechanic events; all clear with **zero deaths** and no script errors. Warrior Burst and Fire Mage complete campaign records replay exactly, beyond dummy replay. Campaign JSON (generated evidence removed; see reproduction commands).

| Build/class | Scenario | Ticks | Damage | Damage taken | Deaths |
| --- | --- | ---: | ---: | ---: | ---: |
| warrior_whirlwind | normal fixture | 8173 | 4987.69 | 56.49 | 0 |
| warrior_burst | normal fixture | 8455 | 7495.96 | 60.46 | 0 |
| warrior_defensive | normal fixture | 9091 | 4418.37 | 82.07 | 0 |
| ranger_crit | normal fixture | 7117 | 5812.33 | 11.21 | 0 |
| ranger_aoe | normal fixture | 7003 | 3941.02 | 13.30 | 0 |
| ranger_mobility | normal fixture | 7333 | 4786.80 | 12.27 | 0 |
| mage_fire | normal fixture | 8581 | 5260.74 | 14.15 | 0 |
| mage_frost | normal fixture | 8383 | 4601.30 | 13.64 | 0 |
| mage_lightning | normal fixture | 8401 | 5734.55 | 11.95 | 0 |
| rogue_crit | normal fixture | 7177 | 8139.48 | 86.20 | 0 |
| rogue_poison | normal fixture | 7123 | 6420.11 | 54.27 | 0 |
| rogue_trap | normal fixture | 6949 | 4972.43 | 40.59 | 0 |
| martial_flurry | normal fixture | 7243 | 3620.03 | 58.86 | 0 |
| martial_counter | normal fixture | 7345 | 3785.63 | 62.83 | 0 |
| martial_spirit | normal fixture | 7273 | 6415.63 | 65.27 | 0 |
| warrior | fresh three-run | 23431 | 4678.72 | 167.62 | 0 |
| ranger | fresh three-run | 20179 | 5178.15 | 65.65 | 0 |
| mage | fresh three-run | 23371 | 4853.84 | 64.48 | 0 |
| rogue | fresh three-run | 19579 | 5017.48 | 135.32 | 0 |
| martial_artist | fresh three-run | 20041 | 4474.19 | 160.12 | 0 |
| warrior_burst | Trial 1 | 8353 | 7242.16 | 61.89 | 0 |
| ranger_mobility | Trial 1 | 7321 | 4546.00 | 10.31 | 0 |
| mage_lightning | Trial 1 | 8401 | 5822.28 | 10.80 | 0 |
| rogue_trap | Trial 1 | 6919 | 4932.92 | 41.45 | 0 |
| martial_spirit | Trial 1 | 7201 | 6036.41 | 61.03 | 0 |

Every scenario stays within its declared finite tick budget; fixtures and full regressions reveal no unbounded proc/resource recursion. Campaign wall timings are included as local runtime facts, not hardware-independent performance promises. Trial 10 was not retuned.

## 13–14. Native Cocoa and packaged macOS results

**Passed for all five classes, in source and frozen apps.** The existing native Continue/creation and two-window acceptance was extended with isolated declared level-20 content fixtures: learn/equip/upgrade new skills, inspect the build panel, decode every active icon, equip a new Legendary, execute native manual and public Python casts, and reload the persisted build. The manual generator must resolve before Combo/Flow spenders; the harness waits for authoritative successful events instead of assuming native input delivery order.

Existing checks retain editor/game focus isolation, native typing, Unicode clipboard, Save/Run, syntax repair, tabs, hide/reopen/runtime retention, resize/movement, Command+Tab, simulation stepping and clean main-window shutdown. No production test hooks or detached-window redesign were introduced. Native checks require desktop access; sandbox-only Cocoa cannot enumerate displays.

| Class | Source facts | Frozen facts |
| --- | --- | --- |
| Warrior | JSON (generated evidence removed; see reproduction commands) | JSON (generated evidence removed; see reproduction commands) |
| Ranger | JSON (generated evidence removed; see reproduction commands) | JSON (generated evidence removed; see reproduction commands) |
| Mage | JSON (generated evidence removed; see reproduction commands) | JSON (generated evidence removed; see reproduction commands) |
| Rogue | JSON (generated evidence removed; see reproduction commands) | JSON (generated evidence removed; see reproduction commands) |
| Martial Artist | JSON (generated evidence removed; see reproduction commands) | JSON (generated evidence removed; see reproduction commands) |

Candidate: `dist/Scriptfall-macOS-phase4/Scriptfall.app`. It passes `codesign --verify --deep --strict`. Frozen acceptance uses temporary foreign working directories with checkout PYTHONPATH/VIRTUAL_ENV removed. The bundle contains all fifteen Phase 4 examples, all sixteen new icons, updated README/SCRIPTING, and an API reference byte-identical to the generated current reference. A stale duplicate packaged API resource was corrected and is protected by a regression check. New definitions are exercised from the frozen package.

```sh
PYINSTALLER_CONFIG_DIR=/private/tmp/scriptfall-phase4-pyinstaller \
  .venv/bin/python tools/build_release.py --platform macos \
  --output-dir dist/Scriptfall-macOS-phase4
.venv/bin/python tools/run_phase3_acceptance.py \
  --controller tools/native_phase4_controller.py --phase phase4
.venv/bin/python tools/run_phase3_acceptance.py \
  --controller tools/native_phase4_controller.py --phase phase4 --label packaged \
  --executable dist/Scriptfall-macOS-phase4/Scriptfall.app/Contents/MacOS/Scriptfall
```

## 15. Known balance/validation limitations

- Balance is provisional. Level-20/level-37 benchmark fixtures do not represent every ordinary drop progression or all rank allocations. Larger catalogs legitimately change seeded loot distributions; old saved items/loadouts remain valid.
- Different single/group/reactive measurements have different strengths and cannot be compared as rankings. Uptime counts any affected dummy; retaliation damage against the sparring attacker is outside dummy damage.
- Burn/poison snapshot attack-derived potency; current elemental bonuses resolve at tick damage time. They each use one refreshable stack; no new resistance family, true freeze or general status rules engine was introduced.
- Selected Trial 1 builds are functional; every archetype at the highest Trial is not claimed. Perfect balance and exhaustive manual playthroughs are outside this phase.
- Native smoke is automated host/native-event acceptance, not sustained physical-keyboard or IME playtesting. One physical monitor was available. Existing ad-hoc signing/notarization and Windows/Linux native limitations remain.
- Strict wall-clock script deadlines remain sensitive to heavily oversubscribed validation hosts; the accepted full-suite groups avoid overlapping the extra campaign workload.

## 16. Recommendation for Phase 5

Recommend separately authorized v0.2 integration/playtesting: rank/point pacing, slot tradeoffs, control/burst timing, incoming-threat readability, ordinary gear progression and sustained detached-editor usability. Use these deterministic fixtures and recorded measurements as factual baselines. Fix confirmed failures before tuning broad power coefficients. Keep gold, equipment sets, enhancement/upgrade materials, higher caps, additional classes/themes and large monster expansion in post-v0.2 planning. **Do not start Phase 5 automatically; none has been started.**
