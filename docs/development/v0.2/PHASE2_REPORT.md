# v0.2 Phase 2 — Rogue and Martial Artist

> Implementation snapshot for this development phase. Counts and validation results below describe that stage; see [current builds](BUILDS.md) and [current playtest status](PHASE5_REPORT.md) for the present baseline.

Development version: **0.2.0.dev0**. Save schema: **6**. Scripting API: **1.0**.
Phase 2 completion criteria are satisfied. Phase 3 has not started.

## 1. Rogue design

Rogue is a Dexterity melee specialist with critical burst, poison maintenance,
validated mobility and preparation. Six actives and seven class passives use the
Phase 1 skill/rank/loadout catalog. Base stats: 88 HP, 70 Energy, 13 Dexterity,
5 armor, 10 attack power before primary scaling, movement speed 108 and 18% crit.
Growth: +9 HP, +3 Dexterity and +1 attack power per level.

## 2. Rogue resource and mechanic

Energy regenerates at 9/second intrinsically, with a finite 70 base cap. Combo
Points range 0–3; successful Quick Strike/Poison Blade casts generate one point,
and Finisher spends all points for `1 + 0.75 × points` ranked damage scaling.
Rejected casts change neither resource nor points. Cheap attacks support sustained
play; poison, traps and finishers create resource depletion and burst windows.

Poison is a single refreshable effect: latest application replaces potency and
refreshes duration while preserving the one-second tick phase. Final boundary
ticks resolve; tick damage snapshots potency, never crits and consumes no RNG.
Traps arm after 0.5s, last a finite ranked lifetime and are capped at two. Placement
and triggering obey discovery, visibility and geometry. No hidden target
information is exposed. [Exact timing and formulas](CLASS_MECHANICS.md).

## 3. Rogue active/passive roster

Actives: Quick Strike, Fan of Knives, Shadowstep, Finisher, Poison Blade,
Poison Trap. Shadowstep/Trap unlock at level 6; remaining actions are available
at level 1. Default slots are the first four; all six have free starter rank 1.

Passives: Deadly Precision, Venom Mastery, Toxic Momentum, Energy Discipline,
Opportunist, Prepared Traps, Elusive Steps. Endurance is shared. Conditional hooks
include prior-poison refunds (capped at half the paid cost), isolated-victim damage and temporary mobility armor.
All passives are learned/upgraded/equipped through the same skill-point commands.
Every new active/passive has ranks 1–5, scaling damage, cooldown, costs, durations,
Spirit generation or hook magnitudes as applicable.

## 4. Rogue build fixtures

Three standalone public strategies use different four-slot loadouts:

- Crit/Finisher: Quick Strike, Finisher, Shadowstep, Deadly Precision.
- Poison: Poison Blade, Fan of Knives, Venom Mastery, Toxic Momentum.
- Trap/AoE: Poison Trap, Fan of Knives, Poison Blade, Prepared Traps.

Each script selects its build in town, falls back to starter slots until a level
gate opens, and controls combat/navigation/loot through public APIs. Dummy fixtures
upgrade selected slots to rank 3 through authoritative commands. Normal campaign
fixtures use the scripts' town-selected builds without injected combat outcomes.

## 5. Martial Artist design

Martial Artist is a Dexterity melee fighter organized around attack-generated
Spirit, alternating techniques, maintained Flow, multihits and timed defense.
Base stats: 105 HP, 60 Spirit, 12 Dexterity, 9 armor, 11 attack power before primary
scaling, movement speed 103 and 10% crit. Growth: +10 HP, +3 Dexterity, +0.5 armor
and +1 maximum Spirit per level.

## 6. Martial Artist resource and mechanic

Spirit has zero intrinsic idle regeneration. Successful Jab generates 7 Spirit
at rank 1; alternating successful Flow techniques gain Flow (cap 3), restoring
2 Spirit only when Flow actually rises. Repeating a technique maintains its
2.5s timer without additional Flow. Empty casts generate neither Flow nor Spirit.
Generic equipment regeneration remains available through the unchanged stat model.

Spirit Burst requires and consumes Flow for burst scaling. Flurry benefits from
maintaining Flow; passives alter retention, generation, efficiency and sequencing.
Counter creates a simulation-time window, consumes it on the next incoming hit,
reduces that hit to 35% before normal mitigation, and retaliates against a visible
living attacker if the player survives. Hidden attackers are not identified or
retaliated against. No real-time/frame-perfect input rule is introduced.

## 7. Martial Artist active/passive roster

Actives: Jab, Roundhouse Kick, Dash Strike, Counter, Flurry, Spirit Burst.
Dash Strike unlocks at level 6; the other actions are available at level 1.
The first four are default slots; all six use free starter rank 1.

Passives: Swift Hands, Flowing Form, Spirit Discipline, Measured Sequence,
Iron Counter, Thousand Hands, Fleet Stance. Endurance is shared. Effects include
Flow retention, attack generation/spender efficiency, damage at current Flow,
multihit refunds, reaction windows and temporary speed after mobility.

## 8. Martial Artist build fixtures

- Flurry: Jab, Flurry, Roundhouse Kick, Swift Hands.
- Counter: Jab, Counter, Roundhouse Kick, Iron Counter.
- Spirit/Flow: Jab, Roundhouse Kick, Spirit Burst, Spirit Discipline.

The Flurry policy spends after gaining Flow; Counter arms near incoming attacks;
Spirit alternates techniques then consumes three Flow. They share no alternate
command system. Measurements include single dummy, group and incoming-hit scenarios.

## 9. New Legendary powers and equipment audit

Three powers per class extend the existing typed power hooks:

| Class | Power | Effect |
| --- | --- | --- |
| Rogue | Assassin's Edge | +25% Combo-finisher tagged damage |
| Rogue | Lingering Venom | +2 seconds poison duration |
| Rogue | Prepared Ambush | +12 trap radius, +2 seconds lifetime |
| Martial Artist | Flowing Fists | One extra multihit |
| Martial Artist | Counter Rhythm | Counter grants 20 armor for one second |
| Martial Artist | Spirit Crescendo | +20% Spirit-tagged damage |

There are 18 powers total; the original 12 definitions remain unchanged. Extraction,
library unlocking, application, equipment activation, duplicate-ID handling and
persistence use existing systems. Tests exercise each new power's concrete hook
and extraction→application→equip→save/reload.

The 20 existing base items have no class restriction and are all still usable.
New powers are eligible on swords, axes, shields, armor and accessories.
The existing 48 affixes remain unchanged: generic attack, Dexterity on armor/
accessories, crit, speed, cooldown, defense, resource capacity and regeneration
provide useful interactions. No new items, item types, affix currencies or loot
systems were necessary. Off-primary equipment retains generic benefits.

## 10. Scripting, manual parity and UI

New factual views: `player.combo_points`, `max_combo_points`, `flow`, `max_flow`,
`flow_remaining`, `traps()` and `effects()`. Mechanic properties are zero for other
mechanics. Status/trap views are frozen detached snapshots. `skill_ready()` now
checks Combo Point/Flow requirements and equipped Spirit-spender efficiency.
API 1.0 and existing cast/build/equipment signatures remain intact.

All 12 active parity checks (generated evidence removed; see reproduction commands) compare
manual hotkey and public Python command queues and full authoritative outcomes.
The public strategies never import internal simulation state. Build mutations
retain Phase 1's town/living-character restrictions and shared command path.

Character creation cycles the five-class catalog; selection uses factual display
names. Creation descriptions are wrapped to fit the canvas. F6 scrolls the larger
catalog while keeping exactly four slots, categories, ranks, points and current/
next-rank facts visible. HUD shows mechanic state alongside resources and ranks
inside skill slots. Native review corrected first-run hint/HUD overlap.

Existing presentation consumes authoritative events for poison, traps, finishers,
Flow and counters. Two original placeholder actor atlases and 12 skill icons were
added through the existing offline asset generator. Sound reuses existing cues.

## 11. Persistence/schema impact

Schema remains **6**; no migration or ORM change was introduced. Class IDs and
rank/loadout JSON already support the additions. Existing class definitions,
point budgets and durable saved builds are unchanged. Combo Points, Flow, traps,
reaction windows and mobility passive buffs reset on transition/death/training
reset; loading resumes in town under existing save semantics.

New-character tests cover creation, learning, upgrading, four slots, equipment,
autosave, quit and exact reload. Power tests additionally cover material balances
and Legendary library persistence. Personal Python bytes are retained.

## 12. Migration results

Historical schema-5→6 migration is untouched. Existing populated v0.1 fixtures
cover Warrior/Ranger/Mage at level 12 and 20, equipment, carried loot, materials,
Legendary library, history, settings and scripts. Historical migration tests remain
restricted to the three classes that existed in v0.1. Current schema-6 autosave/
reload tests expand automatically to all five classes. Existing build data and
non-build database rows are preserved by the established compatibility checks.

The all-passive regression fixture now selects the first four catalog passives,
matching the invariant of four slots; separate Phase 2 cases exercise every new
passive at all learned ranks. Runtime persistence validation was not relaxed.

## 13. Balance and training measurements

All six new ten-second measurements replay exactly. They use declared level-20,
generated level-37 equipment fixtures and ordinary public strategy commands.
Different scenarios expose different mechanics; these figures are not rankings.

| Build | Scenario | Damage | DPS | Hits | Crits | Net resource depletion |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| rogue_crit | single dummy | 7791.53 | 779.15 | 34 | 19 | 222.30 |
| rogue_poison | single dummy | 3328.35 | 332.83 | 36 | 12 | 73.60 |
| rogue_trap | three dummies | 7782.20 | 778.22 | 79 | 23 | 356.50 |
| martial_flurry | single dummy | 4555.90 | 455.59 | 60 | 22 | 117.70 |
| martial_counter | incoming-hit dummy | 2553.71 | 255.37 | 30 | 9 | 37.80 |
| martial_spirit | three dummies | 10482.34 | 1048.23 | 65 | 23 | 152.00 |

| Build | Combo gained/spent | Poison applications | Traps triggered | Flow gained/spent/expired | Multihits | Counters | Damage taken |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| rogue_crit | 24/21 | 0 | 0 | 0/0/0 | 0 | 0 | 0.00 |
| rogue_poison | 3/0 | 2 | 0 | 0/0/0 | 0 | 0 | 0.00 |
| rogue_trap | 3/0 | 16 | 3 | 0/0/0 | 0 | 0 | 0.00 |
| martial_flurry | 0/0 | 0 | 0 | 3/0/0 | 28 | 0 | 0.00 |
| martial_counter | 0/0 | 0 | 0 | 3/0/0 | 0 | 3 | 33.27 |
| martial_spirit | 0/0 | 0 | 0 | 12/9/0 | 0 | 0 | 0.00 |

Full ranks/loadouts/measurement facts (generated evidence removed; see reproduction commands).
`resource_used` retains net successful-cast depletion semantics; generation/refunds
can lower it. `passive_triggers` counts explicit refunds/mobility buffs;
`passive_casts` counts casts with continuous stat passives. Dummy damage excludes
retaliation damage to the separate sparring partner in the Counter scenario.

Existing six build regression (generated evidence removed; see reproduction commands)
compares every prior measurement key: **all values are exactly unchanged**.
Existing single-dummy DPS ranges from 319.67 to 924.06; the new Crit and Flurry
single-target fixtures remain within that sanity range. Group and incoming-hit
results are measured separately. Both new classes clear fresh normal content,
all six strategies clear normal content with benchmark gear, and both classes
clear Trial 1 in both themes. No balance failure requiring an existing-class
change was found. A high-rank Toxic Momentum audit identified over-refunding on
cheap attacks; its refund is now capped at 50% of paid cost, with a rank-5
regression assertion and refreshed measurements. Values remain provisional rather than normalized to equal DPS.

## 14. Tests

Untouched baseline: **722 passed in 1039.51 seconds (17:19)**.
Baseline log (generated evidence removed; see reproduction commands).

Focused existing/build/presentation pass: **204 passed**. Focused new mechanics
and integration pass: **110 passed, 14 campaign cases deselected**. Separate initial
new strategy/Trial pass: **10 passed**. Final HUD-focused checks: **4 passed**.
No runtime rules were bypassed in campaigns; fixture state construction is
confined to isolated unit/benchmark preparation.

Final full suite: **914 passed**, no failures or skips. All 19
test files were assigned exactly once to four isolated pytest processes, with
separate temporary saves and caches. Wall time: **676.65 seconds**.
Group counts: **243 + 129 + 164 + 378 = 914**.
Exact commands/file coverage (generated evidence removed; see reproduction commands).

The prior serial run passed 913 tests and found one stale release-asset count
expectation (85). Its strict expectation now tracks **99 assets**, accounting for
the two new actor atlases and twelve new skill icons; asset validation and all
other release assertions remain intact. The complete suite was rerun after this
fixture correction.
Full-suite log (generated evidence removed; see reproduction commands).
Coverage includes creation/growth/resources, every new active at ranks 1–5,
every passive, point economy, mechanic caps/spenders/expiry, poison timing and
refresh/RNG, trap arming/cap/lifetime/fog, invalid geometry, multihit, Counter,
API immutability, shared commands, exact persistence, crafting/powers, dungeon
strategies, fresh seeds/progression, both themes and Trials.

## 15. Headless results

Six distinct public strategies complete normal content. Fresh new-class campaigns
exercise ordinary progression/equipment at seeds 7 and 123; the five-class
Infernal Crypt matrix extends the existing seeds 7/123/12345. Both new classes
complete Trial 1 under the shared rules in both themes. Additional recorded
three-run progression and deterministic class campaign replay results are in
headless evidence (generated evidence removed; see reproduction commands).

| Class/build | Scenario | Theme | Clear ticks | End level | Completed |
| --- | --- | --- | ---: | ---: | --- |
| rogue_crit | ranked four-slot strategy | ashen_catacombs | 7507 | 20 | True |
| rogue_poison | ranked four-slot strategy | ashen_catacombs | 7195 | 20 | True |
| rogue_trap | ranked four-slot strategy | ashen_catacombs | 6529 | 20 | True |
| martial_flurry | ranked four-slot strategy | ashen_catacombs | 7399 | 20 | True |
| martial_counter | ranked four-slot strategy | ashen_catacombs | 7561 | 20 | True |
| martial_spirit | ranked four-slot strategy | ashen_catacombs | 7471 | 20 | True |
| rogue | fresh three-run progression | ashen_catacombs | 19735 | 15 | True |
| rogue | Abyss Trial 1 | ashen_catacombs | 7309 | 20 | True |
| rogue | Abyss Trial 1 | infernal_crypt | 7213 | 20 | True |
| martial_artist | fresh three-run progression | ashen_catacombs | 21295 | 15 | True |
| martial_artist | Abyss Trial 1 | ashen_catacombs | 7573 | 20 | True |
| martial_artist | Abyss Trial 1 | infernal_crypt | 7711 | 20 | True |

Crit Rogue and Flurry Martial Artist campaign outcomes replay exactly, including
logs, stats, loot/progression facts and clear ticks. Three-run campaigns start
at level 1 with no injected gear and use ordinary equipment/progression commands.

## 16. Native Cocoa results

**Passed for both classes**, from the real title/character creation flow using
fresh temporary user data. Checks: class cycling/creation, F6 learning/equipping,
public Python rank upgrade, manual dummy combat, resource/mechanic HUD, dungeon
entry, F4 editor, F5 Python execution, normal quit and persisted reload.
The final smoke explicitly checks running runtime state and nonzero update count.

- Rogue facts (generated evidence removed; see reproduction commands), build (generated evidence removed; see reproduction commands), HUD (generated evidence removed; see reproduction commands), editor (generated evidence removed; see reproduction commands).
- Martial Artist facts (generated evidence removed; see reproduction commands), build (generated evidence removed; see reproduction commands), HUD (generated evidence removed; see reproduction commands), editor (generated evidence removed; see reproduction commands).

Sandbox-only Cocoa could not access displays. Native acceptance used desktop
access with isolated saves; real player saves/scripts were never used. Native
smoke uses host-injected events, rather than a physical-keyboard human playtest.

## 17. Known limitations

Balance is provisional. Benchmark equipment and stationary/group dummies cannot
represent all ordinary drop/build progressions, movement pressures or high Trials.
Trial 1 is verified in both themes; the entire ten-Trial ladder is not claimed
for every new archetype. No build is scored or ranked. Poison has one replaceable
stack and no new poison resistance/affix family. Traps intentionally cannot trigger
on unseen enemies; this preserves the information boundary. Flow has a small
state/timer rather than a fighting-game sequence interpreter.

Skill ranks use numerical/effect-duration/generation improvements; no rank-3/5
behavioral unlocks were necessary. All new actives follow the free-starter convention.
Art/audio are simple original placeholders using current architecture. HUD/panel
remain compact and keyboard-first. Native acceptance does not create a new
packaged distributable or replace sustained manual usability testing. Existing
platform/signing/IME release limitations remain unchanged.

## 18. Recommendation for Phase 3

Recommend a separately authorized Phase 3 only after a focused playtest of
Energy burst pacing, Flow retention, Counter windows and four-slot readability.
Keep these six deterministic fixtures as baselines and add longer movement/
incoming-damage scenarios when that phase is requested. No detached editor,
economy/loot expansion, equipment sets/enhancement, cap increase, new theme,
large monster expansion or sixth class has been implemented. **Phase 3 has not
begun automatically.**
