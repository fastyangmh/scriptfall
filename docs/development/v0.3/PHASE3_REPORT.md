# Scriptfall v0.3 Phase 3 report

Development version **0.3.0.dev0**, scripting API **1.0**, save schema **9**.
Phase 3 Equipment Sets implementation and full-suite/headless/native/frozen
validation are complete. All **1,339 tests pass**. Phase 4 has not begun.

## 1. Set data model

Immutable `ItemInstance` and `ItemView` add independent nullable `set_id` and
`set_piece_id`. Views resolve `set_name` and `set_piece_name` from static IDs.
Ordinary base, rarity, affixes, enhancement, crafting provenance and Legendary
state retain their responsibilities. No name inference, new rarity, equipment
engine or new stat formula. `items/sets.py` owns definitions, identity validation,
equipped facts, cumulative thresholds and stat/cost contributions.

## 2. Initial Set catalog

Five sets, exactly one per existing class: **Stormforged** (Warrior),
**Volleyguard** (Ranger), **Ashwalker** (Mage), **Venomknife** (Rogue),
**Flowweaver** (Martial Artist). Twenty piece identities reuse existing bases.
No additional class, skill, monster, theme, level or dungeon cap.

## 3. Set pieces by class

All sets occupy helmet, chest, gloves and boots. Piece IDs use `set_id:slot` and
display names use set name plus slot. Central definitions specify allowed bases;
the [gameplay Set catalog](../../gameplay/SETS.md) lists all twenty actual pieces.
Stormforged uses Iron Helmet/Plate Chest/Iron Gauntlets/Iron Boots; Ashwalker uses
Cloth Hood/Mage Robe/Leather Gloves/Travel Boots; the other three sets use Leather
Hood/Leather Armor/Leather Gloves/Travel Boots.

## 4. Threshold model

One piece: none. Two: 2-piece. Three: 2 + 3. Four: 2 + 3 + 4. Bonuses require the
set's class. Only valid, distinct equipped piece identities in designated slots
count. Carried items, duplicate instances/slots and wrong-slot entries cannot
increase counts. Other classes may wear ordinary piece stats, but receive no
threshold bonuses. Equipment changes and restoration recalculate stats through
the existing domain; combat and scripting derive current thresholds on demand.
There is no stale bonus cache. Applied finite burn/poison/trap snapshots retain
their ordinary duration after removal; subsequent casts lose removed bonuses.

## 5. Set bonuses

| Set | 2-piece | 3-piece | 4-piece |
| --- | --- | --- | --- |
| Stormforged | Cleave +3 Rage on hit | Whirlwind radius +12 | Whirlwind +4 Rage per hit target, max 8 per cast |
| Volleyguard | Damaging ranged casts cost 10% less Energy | Multishot cone cosine −0.15 | Multishot +2 Energy per hit target, max 6 per cast |
| Ashwalker | Existing fire burn duration +2 seconds | Maximum Mana +15 | Fire cast hitting a previously burning target +5 Mana once |
| Venomknife | Combo generators +1 point, cap remains 3 | Poison duration +2 seconds | Finishers at 3 Combo cost 50% less Energy |
| Flowweaver | Spirit generators +2 Spirit on hit | Successful non-spending Flow techniques +1 second retention | Multihit casts at 3 Flow +1 hit |

`combat/sets.py` is one small typed-data hook consumer, called from the existing
ranked skill cast path after passive/class preparation. It reuses target selection,
damage, statuses, Combo/Flow and clamped resource restoration. No scattered
per-set player flags or new class-mechanic engine. Refunds count direct successful
targets once and respect their caps; Legendary follow-up hits cannot multiply
refunds. Flame Wave establishes burn; Fireball can consume the factual burning
condition for Ashwalker. Sets do not invent a new burning skill or raise mechanic
caps. Full Combo and Flow breakpoints change factual affordability/hit behavior,
giving Python strategies timing decisions through existing facts.

## 6. Drop rules

Normal/elite/boss/chest profiles enable Set weight **4**, ordinary weight **96**
within non-Legendary equipment results. Existing drop chances and roll counts are
unchanged; Legendary results are reserved exactly. A hash of original generated
UUID, class and `equipment-set` creates a detached stream for category, eligible
piece choice and Rare affixes. Original UUID and item level are retained. Only
positive-weight source bases qualify; pieces have equal weight and match the
character class. Explicit seeds replay exactly. The ordinary equipment RNG state
and Legendary instances remain identical to a zero-Set-weight table.

Custom tables and the original training table default to zero Set weight. There
is no extra equipment roll, missing-piece targeting, completion guarantee, pity
or crafting. Gold and Scrap/Dust remain their existing independent drops; Health
Potions remain Merchant-only. No currency-drop volume was added for Sets.

## 7. Enhancement interaction

Every Set piece supports guaranteed +0 → +5 using the existing Rare cost factor
three and the original-base-only scaling formula. Both carried and equipped
enhancement preserve IDs, affixes and crafting provenance. Set bonuses are not
scaled by enhancement. Failure restores exact equipment, revision, stats, Gold,
materials and sequence. Full progression tests cover every Set; equipped
enhancement and false/exception persistence rollback are covered separately.

## 8. Reroll interaction

Normal eligible affix rerolls work through the existing Blacksmith command and
locked affix slot. They preserve membership, piece identity and enhancement, and
cannot directly alter thresholds or convert Sets. Existing costs/sequences and
deterministic previews remain authoritative. Items must be unequipped first.

## 9. Salvage interaction

Set equipment uses ordinary Rare salvage: **2 Scrap, 1 Arcane Dust, 0 Legendary
Essence**, independent of enhancement. It must be unequipped. Destruction removes
ownership once; enhancement investment is never refunded. No Set currency or
Set power extraction. Tests verify exact material changes for every Set.

## 10. Legendary interaction

**Set pieces cannot carry or receive an applied Legendary power in v0.3.**
Central membership validation rejects double identity during reconstruction and
equipment operations; the application command and Forge preview explain the
prohibition. Set salvage unlocks no power. Existing Legendary items and library
behavior remain unchanged. Legendary equipment in other slots can coexist with
Set bonuses; an actual Whirlwind echo + Set refund test covers this bounded
stacking. No partial double-power item behavior exists.

## 11. Merchant interaction

Player-owned carried Set equipment sells normally for **8 × item level Gold**.
Equipped pieces must be unequipped. Regular fixed Merchant stock contains no
Sets; purchases remain the existing definitions. Enhancement does not raise sell
price. No Set vendor, recipe, smart stock or buyback loop.

## 12. Scripting API and UI

Additive API 1.0: immutable `item.set_id`, `item.set_piece_id`, `item.set_name`,
`item.set_piece_name`; `player.equipment_sets()` returns frozen counts, required
class, qualifying flag, worn piece IDs and all active/locked thresholds;
`player.active_set_bonuses()` returns only active frozen bonus facts.
`player.skill_ready()` uses the same Set resource-discount formula as combat.
Manual and Python equipping submit the same domain command; Python cannot toggle
bonuses. No ranking, build score or recommendation API.

Inventory details show Set piece/enhancement, ordinary bases/affixes/modifiers,
equipped count, selected-item contribution and all three `[ACTIVE]`/`[LOCKED]`
descriptions. Factual comparison includes the Mana threshold delta but does not
forecast conditional effects. The existing comparison page remains. Forge power
preview explains the restriction; enhancement/service rows use resolved piece
names. Both API references are regenerated, preserving the user's pre-existing
staged scripting edits. No new equipment control or full action-map redesign.

## 13. Persistence/schema result

Schema **9** is necessary: schema 8 has no extensible item-identity storage.
Forward migration 9 adds nullable `set_id` and `set_piece_id`; migrations 1–8 are
unchanged. Old equipment gets null membership, never a guessed Set. Repository
transactions preserve both IDs alongside +5 enhancement and other item state.
Identity/base/rarity/Legendary consistency is validated on reconstruction/save.

Populated schema 6/7/8 round-trip tests preserve equipment, inventory gaps, skills,
Gold where present, materials, consumables/cooldowns where present and Legendary
library; custom script bytes remain unchanged. Actual frozen v0.2.0 schema 5/6
fixtures also migrate safely to 9 with original item/affix/ownership projections
unchanged and default +0/null membership. Stable tag
`dac36fa3617019c133a937287e3ea3ae466cf9e6` is unchanged. No personal save was modified.
Evidence: `build/validation/economy-migrations.json` and `tests/test_sets.py`.

## 14. Economy measurements

Seed 123, Warrior class, **20,000 attempted rolls per production profile**.
These measure table samples, not promised dungeon earnings or optimized farming.

| Source | Equipment results | Set results | Sets per attempted roll | Measured Set items per source |
| --- | ---: | ---: | ---: | ---: |
| Normal | 7,010 | 282 | 1.410% | 0.01410 (one roll) |
| Elite | 17,969 | 662 | 3.310% | 0.03310 (one roll) |
| Boss | 20,000 | 583 | 2.915% | 0.08745 (three rolls) |
| Chest | 20,000 | 781 | 3.905% | 0.07810 (two rolls) |

Each comparison uses the same seed with Set weight zero and verifies unchanged
equipment volume, ordinary RNG state and exact Legendary identities. Four pieces
occur naturally with duplicates; no completion guarantee.

Potential gear sell totals, if every generated item were sold, change as follows:

| Profile / 20,000 rolls | Without Sets | With Sets | Gold difference |
| --- | ---: | ---: | ---: |
| Normal | 72,334 | 76,512 | +4,178 |
| Elite | 655,448 | 668,012 | +12,564 |
| Boss | 1,115,032 | 1,120,052 | +5,020 |
| Chest | 444,346 | 468,954 | +24,608 |

Normal gear sale potential increases about 5.78%; its salvage potential changes
from 9,608 → 9,784 Scrap and 967 → 1,222 Dust across the same samples. This is an
increase in Rare material availability, not extra drop volume or direct currency.
It excludes existing monster Gold/material rewards and the alternative of keeping
gear. No automatic rarity-target balancing was performed; playtesting remains
appropriate. Legendary Essence totals stay exactly unchanged for all profiles.

| Set item level | Sell Gold, +0 or +5 | Full +5 Gold | Scrap | Dust |
| --- | ---: | ---: | ---: | ---: |
| 1 | 8 | 450 | 30 | 3 |
| 10 | 80 | 900 | 30 | 3 |
| 20 | 160 | 1,800 | 30 | 3 |
| 37 (existing fixture level) | 296 | 3,600 | 30 | 3 |

Salvage always returns 2 Scrap/1 Dust, never enhancement costs. Buy/enhance/sell
cannot refund investment; Set stock cannot be repeatedly purchased. Evidence:
`phase3-economy.json`, `phase3-loot-value.json`; reproduce with
`.venv/bin/python -m tools.phase3_measurements`.

## 15. Build measurements

Five additional Set fixture layers reuse existing public class strategies.
Each tests 0/2/3/4 membership on **identical bases, Rare affixes, gear level 37,
ranked build, seed, Legendary effects in other slots and 600-tick configuration**.
Each sample replays exactly. No original fixture is replaced or implicitly made
a Set. Results below compare zero and four pieces; the artifact includes every
threshold and actual Set events.

| Strategy / Set | Damage, 0 → 4 pieces | Other measured facts, 0 → 4 |
| --- | --- | --- |
| Warrior Whirlwind / Stormforged | 8,866.09 → 8,866.09 | Resource generated 51.00 → 83.16; six refund casts |
| Ranger AoE / Volleyguard | 11,042.22 → 11,042.22 | Resource spent 269.896 → 242.9064; generated 0 → 66; eleven refund casts |
| Mage Fire / Ashwalker | 20,202.89 → 20,177.30 | Resource generated 0 → 125; 26 burning-target refund casts |
| Rogue Poison / Venomknife | 5,971.63 → 6,542.77 | Combo generated 7 → 8; spent 4 → 5; resource spent 194.8 → 183.75 |
| Martial Flurry / Flowweaver | 5,019.11 → 5,381.81 | Hits 77 → 84; 53 Flow-retention activations |

The Mage measurement illustrates why these are factual measurements rather than
rankings: longer burn changes status timing, without guaranteeing more damage in
the fixed window. Warrior/Ranger resource differences need not change hit counts
when that controller is not resource-limited. Actual edge-radius/cone targets,
full-Combo affordability, poison refresh, full-Flow hit breakpoints and removal
are independently verified in combat tests. Evidence: `phase3-builds.json`.

All **15 original deterministic fixture results and observations are identical**
to the before-implementation audit; all **84** ranked definitions are identical.
Evidence: `phase3-fixture-compatibility.json`, `phase3-baseline/audit.json`,
`audit.json`. Five new layers are measured separately, not inserted into old gear.

## 16. Exact pytest result

Before implementation: **1,284 collected; 1,281 passed; three failed; zero
skipped/errors**, 398.63 seconds. All three were generated API-reference drift
from pre-existing staged scripting edits, reproduced by the documentation checker.
Baseline logs are preserved in `build/validation/phase3-baseline/`.

Phase 3 adds **55** Set cases. Targeted Set suite: **55 passed**. Existing targeted
items/crafting/Phase 2/Forge/persistence/scripting/documentation checks pass. The
first complete Phase 3 sweep: **1,339 collected; 1,338 passed; one failed**,
437.18 seconds: the Programming Window preference test hard-coded schema 8.
That assertion now uses `CURRENT_VERSION`, preserving its full preference checks;
all **17** Programming Window cases pass. Historical schema-7 fixture construction
also explicitly removes Phase 3 columns before testing migration. Failure history
is preserved in `phase3-first-suite/` and `phase3-first-suite-summary.json`.

The next six-worker sweep also recorded 1,338 passes and one existing Ranger
save/reload campaign timeout. That campaign passed the first sweep and passed
alone with unchanged simulation bounds and script budget (**55.01 seconds**).
Campaign tests now assert script health immediately and include recent logs on
timeout. No gameplay or script limit was relaxed. This attempt is preserved in
`phase3-second-suite/` and `phase3-second-suite-summary.json`.

Final fresh four-worker full-suite result: **1,339 collected; 1,339 passed;
zero failed, skipped or errors**, **540.97 seconds**. Reproduce with
`.venv/bin/python -m tools.phase3_tests`. Four disjoint collected-node partitions
contain 335, 335, 335 and 334 cases and cover all cases exactly once. Complete
subprocess commands/logs and counts are
written to `phase3-final-suite/` and `phase3-pytest-final.json`. No aggregate of
selective reruns was used to establish this result.

## 17. Headless result

All **28 existing headless scenarios** pass: 25 campaigns (15 normal builds,
five fresh three-run class campaigns, five Trial-1 builds), with two exact
campaign replays, plus three rank-2 movement/manual–Python parity scenarios.
The three Phase 2 economy/enhancement/potion flows and exact Warrior replay pass
on the Phase 3 source as well.

Five new Set flows, one per class, pass; Warrior replays exactly. They run an
ordinary tier-1 dungeon with a **declared validation Set weight of 100**, preserving
normal roll budgets, Legendary reservation and natural piece choice. Production
probability is measured separately above; these flows do not claim natural
completion in one run. Declared level-20 benchmark combat gear lets the existing
public controller safely acquire actual dungeon rewards. Those rewards fund Set
enhancement without fixture Gold/material grants.

| Class | Dungeon ticks | Distinct pieces acquired | +1 Gold | Saved Gold |
| --- | ---: | ---: | ---: | ---: |
| Warrior | 6,895 | 4 | 30 | 67 |
| Ranger | 6,121 | 4 | 30 | 68 |
| Mage | 7,321 | 4 | 30 | 59 |
| Rogue | 5,827 | 4 | 30 | 68 |
| Martial Artist | 5,917 | 4 | 30 | 74 |

Each equips three pieces, verifies [2,3], enhances an equipped piece, atomically
saves/reloads both membership and enhancement, removes one piece, and verifies
[2] remains. Evidence: `phase3-scenarios.json`, `campaigns.json`,
`rank-headless.json`, `phase3-phase2-regression.log`. Entry points:
`tools.phase3_scenarios`, `tools.campaigns --workers 4`, `tools.mobility_parity`.

## 18. Cocoa/package result

Native source Cocoa acceptance **passes, 287 frames**: Merchant sale, Blacksmith
Set +1, carried Set inspection, manual equipping at every threshold, dungeon
Whirlwind refund through the public cast path, manual removal of fourth/third
pieces, detached Programming Window, native game focus and save/restart/reload.
The inspected screenshots show legible names/counts/active and locked bonuses.
Fixture items and 1,000 Gold/30 Scrap/3 Dust are declared acceptance setup; dungeon
damage and refund use ordinary gameplay. Final save: 1,020 Gold, enhanced helmet
and two worn Set pieces, only the 2-piece bonus active.

The controller establishes real Cocoa app/window focus using the repository's
existing activation technique and lets SDL process focus events. Earlier test
attempts lost manual input while the main window was inactive, or explored without
approaching targets; these were controller corrections, not a control redesign.
Evidence: `build/validation/phase3-cocoa/`, `phase3-cocoa.log`.

macOS arm64 frozen candidate builds and passes strict ad-hoc signature verification:
`dist/Scriptfall-macOS-phase3-candidate/Scriptfall.app`. Frozen Cocoa acceptance
**passes** from an isolated foreign working directory, with no development
PYTHONPATH/VIRTUAL_ENV. It verifies five bundled Sets, actual Set UI and thresholds,
Merchant sale, Blacksmith enhancement, dungeon refund, Programming Window opening,
removal and schema-9 persistence with the same final state. Evidence:
`phase3-package-build.log`, `phase3-packaged/result.json`, screenshots/process log.
No publication, stable release replacement or notarization was performed.

## 19. Known limitations

One set per class validates five archetypes; alternate elemental/Counter/trap/
mobility sets are not claimed or implemented. Loot uses natural equal piece
choice, so completion can duplicate pieces or take many runs. Drop/economy numbers
are seeded measurements, not optimized farming or final balance promises.
Set visuals reuse existing base assets and Rare colors, with green bonus text.
The fixed-size detail area and comparison do not forecast conditional combat
effects. Applied finite status/trap snapshots expire normally after removal.
Native acceptance is an automated controller, not an external human playtest.
The macOS build is a development candidate with ad-hoc signing.

## 20. Control/UX findings for Phase 4

No new binding was needed for Sets. Existing inventory Enter/U and slot clicks
serve equip/removal; enhancement and Forge retain their contextual H/V/R/P keys.
Set details occupy the lower inspection area, so common equip/unequip/comparison
prompts are also shown at the top. The comparison page remains separate from
conditional Set descriptions. Four-piece inspection can require selecting a worn
slot after inventory becomes empty; selecting an emptied slot shows no item until
another carried/worn item is selected.

Retain the earlier focus/context conflicts (F6, save shortcuts, E/H/service
letters). Main-window input correctly requires native focus, and tests must
activate the actual window rather than assuming it. Phase 4 should make focus,
selection, contextual actions, current contribution and service restrictions
discoverable without conflating power scores with factual information.

## 21. Recommendation for Phase 4

Use the accumulated Phase 1/2/3 control audit to design named actions, one binding
table, explicit window/modal contexts and consistent selection/confirmation/cancel
prompts. Preserve the shared command/domain authority and immutable factual APIs.
Playtest the Set detail/comparison layout and provisional economy. Do not expand
caps or start v0.4 content as part of that work. **Phase 4 is not started here.**
