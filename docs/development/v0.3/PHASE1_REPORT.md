# Scriptfall v0.3 Phase 1 report

Development version: **0.3.0.dev0**. Scripting API: **1.0**. Save schema: **7**.
Phase 1 is complete. Phase 2 has not begun. Validation results are recorded below.

## 1. NPC architecture

`game/town.py` holds frozen definitions for Blacksmith, General Merchant and
Training Dummy: IDs, display names, roles, town cells/positions, interaction range
26 and service IDs. Definitions are compiled Python data and use existing bundle
collection. Town objects reuse authoritative `Interact`, discovery, range and
line-of-sight validation. Domain services independently enforce proximity, town
and a living actor, even if a client never opened a panel. No dialogue or quests.

Layout: Blacksmith (120,104), Merchant (264,104), Dummy (120,168), with the existing
portal at (200,136). Town terrain remains the original 24×16 map. Simple NPC
placeholders and existing dummy/loot assets suffice.

## 2. Blacksmith integration

The Blacksmith is the sole owner of the existing Forge service. Salvage, affix
rerolls and Legendary extraction/replacement reuse `Crafting.execute`, existing
commands, costs, deterministic previews and UI. `TownServicePanel` hosts the Forge
and Merchant instead of introducing unrelated full-screen frameworks. F opens a
nearby service; G requests the Blacksmith through `Interact`, subject to range.
No enhancement service is advertised as available. Future enhancement can add a
service ID to the Blacksmith and reuse transaction patterns.

## 3. Merchant architecture

Three explicit fixed offers: Common Iron Helmet, Copper Ring and Oak Staff, each
30 Gold, item level 1. Offers are immutable and unlimited; no rotating stock.
B/S switches Buy/Sell; Up/Down selects, Enter previews then confirms, Escape closes.
Only carried equipment can be sold. Price display is factual. Purchased item IDs
are deterministic from character identity and persisted economy sequence.

## 4. Gold model

One Wallet per simulated character, restored from its save. Nonnegative integers
only, capped at SQLite signed-64-bit maximum. Central gain/spend methods validate
amounts, insufficiency and overflow. UI never edits balances. Initial Gold is zero
for new characters and all migrated saves. Merchant changes emit Gold and item
transaction events through the existing bounded 512-event buffer.

## 5. Gold drops and loot filtering

Once per defeated non-dummy monster: uniform integer 1–3 × monster level, doubled
for elites or tripled for bosses. Gold uses an independent deterministic hash of
explicit run seed, run number, character loot namespace and monster identity;
equipment and combat RNG streams remain unchanged. `Gold` shares `ItemSystem.ground`,
ground IDs, discovery, visibility, pickup range 24 and ordinary `PickupItem`.
Currency consumes no inventory capacity. Duplicate pickup grants nothing.

Equipment filtering keeps its existing contract: `world.items()` and
`world.nearest_item()` return equipment only. `world.gold_drops()` separately
exposes known currency; affix/rarity policies cannot accidentally reject Gold.
The manual view and nearest pickup include both kinds. Observed currency emits
`gold_dropped`, preserving the equipment-only `item_dropped` event contract.
Existing materials are salvage balances, not a second ground-drop system.

## 6. Buy/sell transaction rules

All operations validate town, NPC range/geometry, living actor and current sequence.
Buy validates offer, price, Gold, inventory capacity and unique ownership before
deducting and adding. Sell resolves owned carried equipment, computes a deterministic
price, checks overflow, removes the item and grants Gold. Equipped/foreign/missing
IDs fail; no item-lock/protection concept exists in v0.2. Eligible inventory contains
only equipment. Common/Magic/Rare/Legendary sell for 2/4/8/16 × item level.

The persisted monotonic sequence rejects duplicate/stale commands, including
replayed buys. Fresh sequence plus sold ID still fails ownership validation.
A repository transaction saves Gold, inventory, equipment and sequence together.
The application supplies its save callback; failed persistence restores the exact
inventory positions, Gold and sequence, and publishes rejection. Standalone
simulations use the same transitions without requiring a database. Gold pickup
uses the existing tick-boundary ownership save path. No existing crafting costs
were changed to Gold.

## 7. Persistence/schema impact

Schema 7 adds zero-default `characters.gold` and `characters.economy_sequence`.
Migrations 1–6 are unchanged. Save mapping validates integers/bounds and restores
wallet, ownership and sequence. Existing characters retain all gear, rolls, gaps,
crafting and skill builds. Actual v0.2.0 code from the frozen tag creates populated
schema-6 fixtures; a schema-5 fixture omits the skill-build column. Both migrate to
7 with zero Gold, unchanged item/affix/ownership rows and valid foreign keys.
A read-only backup of the current `saves/scriptfall.db` (schema 6) also migrated
to 7 with zero Gold and unchanged item/affix/ownership rows; the original save
remained at schema 6. Evidence: `build/validation/economy-current-save.json`.
The v0.2.0 tag remains `dac36fa3617019c133a937287e3ea3ae466cf9e6`.

## 8. Current material audit

| Material | Current acquisition | Current use |
| --- | --- | --- |
| Scrap | Common 1, Magic 2, Rare 2 per salvage | Affix reroll: 2 × (1 + prior rerolls) |
| Arcane Dust | Rare 1, Legendary 2 per salvage | Rare/Legendary reroll: 1 × (1 + prior rerolls) |
| Legendary Essence | Legendary 1 per salvage | Legendary power replacement: 1 |

Legendary salvage also extracts an eligible power once into the persistent library.
There are no direct monster-material drops and no consumable material items.
Crafting balances already have persistence, read-only facts and structured events.

## 9. Enhancement-material recommendation

For Phase 2, begin with Gold + Scrap for ordinary enhancement, optionally Arcane
Dust at later steps. Keep Legendary Essence associated with Legendary services
unless a measured design need emerges. Add conservative drops for existing
materials through shared loot if required. Define step costs, cap, rollback and
ownership rules before implementation. No new enhancement currencies or mechanics
were implemented here.

## 10. Potion/consumable audit

Inventory and persisted item instances currently represent immutable equipment,
affixes and powers. There is no reusable consumable definition, stack, item-use
command or potion cooldown. Healing skills/shrines do not constitute an item-use
architecture. Merchant offers therefore use ordinary equipment only.

Smallest Phase 2 extension: data-driven consumable definitions with effect and
cooldown facts; one authoritative use command validating ownership, life and
cooldown; bounded inventory stack/position representation and transactional
persistence. Reuse combat healing/resource effects and normal event/view patterns.
Do not create a separate potion simulation or expose purchase recommendations.

## 11. Training Dummy result

The existing target restored HP after each hit, rejected normal combat rewards and
used `TrainingMeasurement`, but town access was a hotkey-created ten-second session.
A permanent town target now exists on entry/reload/return and uses reserved ID -1,
so it does not shift dungeon entity IDs. Attacking starts unlimited measurement;
F/Y nearby resets vitals, effects/cooldowns and metrics for another unlimited test.
Damage, status, resources and class/Legendary instrumentation reuse existing code.
It never attacks, dies permanently, grants XP/loot/Gold or advances dungeon/Trials.
`world.start_training()` retains the bounded ten-second lesson near the dummy.
Build scripts check active measurement before choosing dummy combat, preventing
idle targets from diverting dungeon strategies. Metrics remain transient on reload.

## 12. Controls audit

| Area | Current input | Findings |
| --- | --- | --- |
| Movement | WASD/arrows, click, authoritative Move/MoveTo | Input translation helpers exist; no configurable action map |
| Combat | Space, 1–4, aim modifiers | Basic attack/skills share domain queue; contextual skill targeting |
| Interaction/loot | F and click; E pickup, Tab labels | Existing F reused for NPCs; no new interaction binding |
| Inventory | I, Enter/U/D, arrows, J/K and F1/F2 ring selection | Arrow/letter meanings overlap modal panels |
| Build | F6 with game focus | F6 means pause/resume with programming focus |
| Programming | F4/F5/F6/F7/F8/F9/F10/F12, backtick, save shortcut | Focus-dependent actions; Cmd/Ctrl+S differs by window |
| Town | F, G smith, Y dummy, brackets tiers, T theme, N Trials | G/Y now require proximity; several shortcuts remain hard-coded |
| Merchant/Forge | B/S, arrows, Enter twice, Escape; Forge S/R/P/A | Common service host; duplicated contextual letters still exist |

Keys are hard-coded across app, panels and ProgrammingWindow; translation functions
centralize gameplay intentions but are not a remapping system. NPC interaction adds
no key condition: it uses existing F/click. For the later Controls/UX phase, introduce
named actions with explicit focus/context resolution and a single bindings table;
then remapping, contextual prompts and consistent confirmation/cancel/navigation.
Prioritize F6 and save-shortcut discoverability, inventory/merchant letter overload,
and keyboard-only town approach. No full remapping or controls redesign occurred.

## 13. Scripting/API changes

Additive factual API: `player.gold`, `world.gold_drops()`, `world.town_npcs()`,
`world.merchant_offers()`. `player.pickup` also accepts frozen GoldView; string IDs
and equipment views retain existing behavior. NPC interaction and crafting reuse
existing Python commands and identical domain range/ownership checks. API 1.0
remains unchanged; town crafting/training now enforce their service locations.
Merchant buy/sell are intentionally manual-only for Phase 1: routine automation
needs currency facts/pickup, while shopping policy/API design can wait. No strategy
recommendation helpers or NPC mutation endpoints were added. Trusted Python remains
trusted local code, as in v0.2; the scripting facade is not a security sandbox.

## 14. Economy measurements

Seed 123, fresh characters, one normal dungeon, explicit ordinary public combat
controller plus nearby currency pickup. This measures collected currency, not
all theoretically generated drops. The Warrior scenario replayed exactly.

| Class | Dungeon ticks | Gold collected | Sold item | Saved Gold after buying for 30 |
| --- | --- | --- | --- | --- |
| Warrior | 7765 | 104 | 24 | 98 |
| Ranger | 6991 | 104 | 2 | 76 |
| Mage | 7867 | 102 | 2 | 74 |

Merchant prices are 30 for each offer. Carried-item prices in these fixtures span
2–64 Gold; average carried sell values are 16.73 (Warrior), 9.17 (Ranger) and
17.17 (Mage), or 14.29 across all 35 carried items. These are provisional measurements, not final balancing or optimized
values. The controller then salvages its bought equipment at the Blacksmith,
saves/reloads and verifies the full logical save snapshot.

## 15. Exact pytest result

**1,237 collected, 1,237 passed, 0 failed, 0 skipped, 0 errors**.
Command: `.venv/bin/python -m tools.run_tests`. Four disjoint groups cover every
test file; wall duration **1216.54 seconds**. Group totals: builds 96, combat 44,
dungeon 40, remaining integration/UI/persistence/economy tests 1057. All 1,210
existing tests remain represented, with 27 new economy/NPC cases. Evidence:
`build/validation/pytest.json`, `collection.txt`, and `pytest-1.txt` through
`pytest-4.txt`. Final targeted item/economy/Forge checks also passed (80 tests).
No graphical display was required for domain tests.

## 16. Headless result

Economy: three class flows and exact Warrior replay passed. Real schema 5/6
migration fixtures passed. Fifteen deterministic build fixtures and 84 ranked
skills passed their existing audit. Existing 28 headless scenarios passed: 25 campaigns plus three rank-2
movement/manual–Python parity scenarios. Evidence: `build/validation/economy-scenarios.json`,
`economy-migrations.json`, `audit.json`, `campaigns.json`, `rank-headless.json`.

## 17. Cocoa/package result

Native Cocoa source acceptance passed with 208 frames: approach Blacksmith/open/
exit, approach Merchant/sell/buy, approach dummy/attack >11 seconds, open detached
Programming Window, return game focus/input, save/reload 50 Gold. The final layout rerun also verifies that opening inventory works after native
game focus returns and that services reopen after Restart; the Programming Window
renders through its real secondary surface. macOS arm64 development bundle builds and
passes ad-hoc signature verification. Frozen economy acceptance passed from a foreign directory using a temporary
save: bundled three NPC definitions/three offers, sale, purchase, Blacksmith
salvage, >11-second dummy measurement and reload with 50 Gold and sequence 2.
Evidence: `build/validation/economy-cocoa/` and `economy-packaged.json`.

## 18. Known limitations

Shop stock/prices are small fixed provisional data; NPC art uses placeholders.
Merchant mutations are manual-only. The dummy measures factual DPS without ranking
builds, and no metrics persist. Existing control conflicts are audited, not redesigned.
All current caps, monsters, density, difficulty, themes/classes/skills remain intact.
Enhancement, sets, rotating shops, potions and new material drops are not implemented.
The macOS build is ad-hoc signed and not a published/notarized release.

## 19. Phase 2 recommendation

Review the provisional currency measurements, then design bounded enhancement
using Gold + existing materials and reuse service/transaction preconditions and
rollback. Decide consumable ownership/stack persistence before adding potion stock.
Keep equipment sets and full Controls/UX work in their separately authorized phases.
Do not begin Phase 2 automatically.
