# v0.2.0 Phase 1 — skill build foundation

> Implementation snapshot for this development phase. Counts and validation results below describe that stage; see [current builds](BUILDS.md) and [current playtest status](PHASE5_REPORT.md) for the present baseline.

Development version: **0.2.0.dev0** (PEP 440 prerelease). Scripting API remains
**1.0**. Save schema is **6**. The existing `v0.1.0` tag is preserved; no v0.2 tag
has been created. Phase 2 has not begun.

## Release preservation and validation

The working tree was clean and `v0.1.0` existed before development. The untouched
baseline passed **656 tests in 960.81 seconds**. See
baseline evidence (generated evidence removed; see reproduction commands).

Final full pytest: **722 passed in 1042.41 seconds (17:22)**, including all
656 existing regression tests and 66 new build tests. No failures or skips.
See full-suite output (generated evidence removed; see reproduction commands). The 66 new tests independently
passed in 0.74 seconds. A separate compatibility pass covered 154 tests in the
isolated checkout before repository integration; a focused final-source
regression pass covered **254 tests in 167.15 seconds**.

Native Cocoa build smoke **passed**: F6 panel, manual learning/equipping, Python
rank upgrade, native rendering, normal quit and persisted build reload. See
JSON (generated evidence removed; see reproduction commands) and
screenshot (generated evidence removed; see reproduction commands). Cocoa requires desktop access;
the sandbox-only attempt could not access displays. The final check used an
isolated temporary save, not real player data.

The existing native title/editor/campaign smoke also passed creation, editor
save/run, first dungeon completion, level 5, loot/equipment and script preservation.
Creation evidence (generated evidence removed; see reproduction commands).
Native fresh-process Continue also **passed**, preserving the character/script,
completing a second dungeon and reaching level 10.
Continue evidence (generated evidence removed; see reproduction commands).
The full headless campaign matrix **passed** in the final pytest run: all three
classes and original seed combinations, three-run progression, deterministic
replay, and public save/reload/continue campaigns.

Existing regression assertions remain intact. The release-version expectation
and migration-backup expectation track the new version/schema. One existing
character-switching fixture explicitly replaces level 1 with level 20; its new
skill-point field now declares the corresponding 40 points. Its ownership,
Trials, scripts and settings assertions are unchanged. No runtime validation was
relaxed to accommodate that fixture.

## Architecture

`Simulation.skills` owns a `SkillBook` aggregate containing the class catalog,
learned rank map, exactly four skill IDs/empty slots, points and cooldowns.
`Progression` owns level/XP and the shared points-per-level constant. Existing
`Entity`, equipment, Legendary powers and Python strategy retain their owners.
Frozen `Snapshot` fields expose build facts; `SaveState` carries detached build
persistence. Definitions and views remain immutable.

`LearnSkill`, `UpgradeSkill`, `EquipSkill`, `UnequipSkill` and `RespecSkills` are
immutable intentions transported by the existing bounded command queue. UI and
Python submit identical commands; `SkillBook.execute()` performs authoritative
eligibility and spending checks on the simulation thread. All build changes
require a living character in town. Script batches retain commit/rollback behavior.
Failed operations leave points, ranks and slots intact and emit factual rejection
messages. Fog and observation rules are unchanged.

## Progression, ranks and slots

The deterministic earned budget is **2 × character level**: 2 points at level 1,
2 per gained level, 40 at the unchanged level-20 cap. All four existing active
skills are free rank-1 starter grants, still gated at their original levels
1/1/6/10. Learning a passive costs 1 point; each upgrade costs 1 point. Every
skill currently has five ranks. Saving/loading validates:

`available points + sum(rank - free starter rank) = 2 × level`

Rank-resolved definitions use data adjacent to skill content. Current damage
factors are 1/1.10/1.20/1.35/1.50, cost and cooldown factors
1/1/.95/.90/.85, and buff/slow-duration factors 1/1.10/1.20/1.30/1.50. Passive
modifiers multiply their rank-1 magnitudes by rank. Tables can differ by skill;
no rank or passive branches were scattered through simulation damage code.
Rank 1 preserves existing combat values. No level or content caps changed.

Active/passive skills share exactly four slots with no ratio requirements.
Slots are 0–3 in Python, 1–4 in the UI, and can be empty. Replacement/movement
never deletes learning or ranks. Cooldowns survive swaps and respec. Four-passive
and empty loadouts retain ordinary attack: the original basic action uses rank 1
when unequipped, and the learned rank when equipped. Explicit casts require an
equipped active skill. Mage ordinary attack retains Fireball's existing cost.
Free town respec restores starter ranks/loadout and all earned points; no gold.

The original transient training room retains its two starter actions and empty
remaining slots. It follows the same point formula and supports inspection;
build mutation requires town.

## Skills, tags and passives

All twelve Warrior/Ranger/Mage active skills are retained and ranked. Each class
has three new class passives plus shared Endurance, allowing four-passive builds:

| Class | Passive | Rank-1 effect |
| --- | --- | --- |
| Warrior | Battle Training | +5 percentage points physical damage |
| Warrior | Iron Skin | +3 armor |
| Warrior | Rage Flow | +1 Rage regeneration per second |
| Ranger | Keen Eye | +2.5 percentage points critical chance |
| Ranger | Volley Training | +5 percentage points physical damage |
| Ranger | Fleet Foot | +3% movement speed |
| Mage | Burning Soul | +6 percentage points fire damage |
| Mage | Frozen Heart | +6 percentage points cold damage |
| Mage | Arcane Flow | +1 Mana regeneration per second, +1 percentage point cooldown reduction |
| All | Endurance | +5 maximum health |

Passive modifiers join the centralized stat effect hook with timed effects,
growth and equipment. Only equipped passives contribute; they cannot be cast.
Unequipping/respec removes contributions immediately, and death/normal town
return refreshes equipped passives before healing. Existing Legendary preparation,
cast/kill/proximity hooks operate on ranked definitions and combined stats.
No duplicate power system was added.

Factual tags retain damage/melee/ranged/aoe/movement metadata and add area,
mobility, frost and defensive vocabulary. Passive tags describe their actual
effects. No scores or recommendations are exposed in the game.

## Manual and Python management

F6 opens the skills panel. Up/Down chooses a skill; Left/Right or 1–4 chooses a
slot. Enter learns/upgrades, E equips/replaces, U clears, R performs free respec,
and F6/Escape closes. Current/next-rank facts, rank, category, point count and
all four slots are visible. Results/rejections appear in the panel and log.
Combat hotkeys/HUD use actual slot indices even when earlier slots are empty;
passive hotkeys do not cast. No new passive sprites are required by packaging.

API additions: `player.skill_points`, `available_skills()`, `learned_skills()`,
`equipped_skills()`, `skill_slots()`, `skill_rank(id)`, `learn_skill(id)`,
`upgrade_skill(id)`, `equip_skill(id, slot)`, `unequip_skill(slot)`,
`respec_skills()`. `skills()` returns nonempty equipped views in slot order;
`skill_ready()` rejects passives. Views contain rank, slot, category, learned/
equipped flags and immutable current/next-rank definitions. Existing public
signatures remain unchanged; starter loadouts preserve old script behavior.
The API browser/reference is regenerated, retaining API 1.0.

## Persistence and v0.1 migration

Only a forward schema-6 migration was added. Historical migrations 1–5 are
unchanged. The character table gains `skill_build_json` with points, ranks and
four slots. Migration initializes existing characters with free rank-1 actives,
original slot order and `2 × saved level` unspent points. Every previous table
and column stays intact; the existing pre-upgrade backup is retained. Legacy
SaveState fixtures with absent build fields get the same defaults. Normal saves
store explicit build data and autosave changes at tick boundaries.

Six populated schema-5 fixtures cover all three classes at level 12 with XP 17
and level 20 with Trial completion. They use actual historical DDL, equipped
Legendary items, carried rare items, material balances, Legendary unlocks,
history and settings. Tests compare every old database column/table before and
after migration and verify personal script bytes. Build corruption is rejected,
and an injected schema-6 failure rolls back DDL/version changes.

Additionally, **three real schema-5 acceptance databases** were copied and
migrated independently: the stable v0.1 Cocoa acceptance character, four prior
packaged Warrior campaign characters (including level 7/XP 64 and level 20), and
the native Mage campaign character at level 10/XP 106. All previous database
columns, source database bytes and two source Python scripts were preserved.
Each migrated character restored with the expected starter build and point budget.
These were temporary copies; the original databases/scripts were not changed.
Real-save migration evidence (generated evidence removed; see reproduction commands).

## Factual build measurements

Six fixtures use public Python build/combat commands, different mixed slots,
ranks, deterministic equipment/affixes and existing Legendary powers. Each
10-second zero-armor stationary dummy run is replayed exactly. Fixtures reuse
the pre-existing level-20 character and level-37 equipment benchmark. Full rank/loadout
and measurement facts are in JSON (generated evidence removed; see reproduction commands).

| Fixture | Damage | DPS | Hits | Crits | Resource spent | Casts with passives | Status seconds |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| whirlwind | 5141.84 | 514.18 | 31 | 9 | 95.00 | 26 | 0.00 |
| defensive_melee | 3458.30 | 345.83 | 21 | 6 | 38.00 | 23 | 0.00 |
| crit | 3196.74 | 319.67 | 20 | 8 | 0.00 | 20 | 0.00 |
| multihit | 3775.96 | 377.60 | 24 | 10 | 47.50 | 22 | 0.00 |
| fire | 9240.61 | 924.06 | 56 | 15 | 133.00 | 28 | 0.00 |
| frost | 5584.96 | 558.50 | 29 | 9 | 220.00 | 29 | 10.00 |

Resource spent measures net resource depletion by successful casts. Continuous
stat passives have no proc events: `passive_casts` counts successful casts while
passive modifiers are equipped, including ordinary attacks. Status seconds count
simulation time with at least one status on the dummy. No winner is selected.

## Limitations and Phase 2 recommendation

This is the build foundation, not the full v0.2 content expansion. Ranks currently
scale damage, costs, cooldowns, durations and passive magnitudes; no milestone
behavior changes are added. Volley Training currently affects all physical
damage rather than only multi-target attacks. Existing Legendary overrides
retain their behavior (for example Frozen Heart's fixed slow configuration).
Passives are continuous stat effects; event-triggered passives can be added to
the same centralized effect architecture later.

Dummy fixtures cannot evaluate mobility, multi-target area efficacy, incoming
damage mitigation or moving-target slow efficacy. The panel is compact and
keyboard-first; passive HUD entries use text rather than new artwork. Native
acceptance uses host-driven events, not a physical-keyboard human playtest, and
does not build a new distributable bundle. Existing release platform/IME/signing
limitations are unchanged.

Recommend a separate Phase 2 playtest/content pass focused on rank pacing,
loadout ergonomics and multi-target/incoming-damage fixtures, then deliberate
skill content expansion using these commands and definition tables. Rogue,
Martial Artist, equipment sets, gold, enhancement materials, enhancement, higher
caps, monster expansion and detached editor remain deferred. Phase 2 must be
requested separately.

Phase 1 completion criteria are satisfied. No Phase 2 work or v0.2 tag was started.

Detailed progression and command documentation: [skill builds](SKILL_SYSTEM.md).
