# Scriptfall v0.3 Phase 2 report

Development version **0.3.0.dev0**, scripting API **1.0**, save schema **8**.
**Phase 2 is complete.** All automated completion checks pass. Phase 3 has not
started.

## 1. Enhancement material model

Reuse **Scrap** and **Arcane Dust** from the Phase 1 material audit. No new
material definitions or currencies. Legendary Essence remains reserved for
Legendary power replacement. Material balances remain the existing crafting
balances, with signed-64-bit overflow checks on pickup/salvage and save validation.

## 2. Material acquisition

Existing salvage yields remain unchanged. Normal monsters independently drop
one Scrap with seeded probability 1/4; elites yield two Scrap and one Arcane Dust;
bosses yield three Scrap and one Arcane Dust. Each defeated monster rewards once.
The dummy never rewards. Material drops share `ItemSystem.ground`, discovery,
visibility, pickup range/geometry and `PickupItem`. They occupy no equipment slot,
grant no XP and are excluded from equipment APIs/filters. Hash inputs reuse the
explicit run seed, character namespace, run and monster identity with a separate
`materials` stream, leaving combat/equipment/Gold RNG untouched.

## 3. Enhancement cap and guarantee

All owned equipment, including equipped and Legendary items, progresses from
+0 through **+5** at the nearby Blacksmith. Every valid paid enhancement succeeds.
No random success rate, destruction, downgrade or endless progression.

## 4. Enhancement formula

For enhancement `n`, original base modifiers multiply by `1 + 0.10 × n`.
Compute from original definitions each time; no compounding or cumulative
rounding. Values round to eight decimal places. Affixes are appended unchanged.
One formula in `game/enhancement.py` serves reconstruction, domain and preview.

## 5. Gold/material costs

For target step `s`, rarity factor `r` is Common 1, Magic 2, Rare 3, Legendary 4;
level band `b = 1 + floor((item_level - 1)/5)`.

- Gold: `10 × s × r × b`.
- Scrap: `2 × s`.
- Arcane Dust: `max(0, s - 3)`.

| Target | Common level 1–5 Gold | Scrap | Arcane Dust |
| --- | ---: | ---: | ---: |
| +1 | 10 | 2 | 0 |
| +2 | 20 | 4 | 0 |
| +3 | 30 | 6 | 0 |
| +4 | 40 | 8 | 1 |
| +5 | 50 | 10 | 2 |
| Total | 150 | 30 | 3 |

Rarity and level bands multiply Gold only. Material requirements stay compact.
Costs are centralized, always positive for valid progression and previewed before
confirmation. Ownership, eligibility, cap, life/town/range/line of sight, sequence,
Gold and materials validate before mutation. The existing economy callback saves
all related state in one repository transaction. Failure restores exact inventory
positions, equipped instances/revision/stats, Gold, material quantities and sequence.

## 6. Item-stat scaling and comparison

Flat and percentage **base** modifiers scale, including armor, weapon attack,
primary stats, resource, health, attack speed and movement speed where defined.
For example Iron Sword attack power 8 becomes 8.8 at +1 and 12 at +5. This does not
scale the player's entire final stat. Equipped enhancement refreshes derived stats
immediately without unequipping. Immutable views expose enhancement level,
`Name +N`, enhanced `base_stats` and final `modifiers`. Existing comparison reads
those modifiers and continues to report factual stat deltas without ranking.

## 7. Legendary interaction

Legendary equipment uses the identical +5 system with rarity Gold factor four.
Power IDs and effects stay unchanged. Applying another unlocked power preserves
enhancement. Salvage/extraction destroys the instance and extracts its power as
before; enhancement is not attached to or transferred through the power library.
The extracted power's behavior is unchanged. Save/load and equip/unequip preserve
both item enhancement and power identity.

## 8. Crafting/reroll interaction

Reroll preserves enhancement and rebuilds modifiers with the enhanced original
base plus the new affix rolls. Its existing slot/count and resource rules remain.
Salvage and sale produce the same yields/prices as +0; invested resources are
never refunded. Enhancement changes no affix, socket, reroll provenance or item ID.
Forge remains the existing service in the same Blacksmith host. V selects Forge,
H selects Enhance; preview and confirmation use ordinary domain commands.

## 9. Potion model

One data-driven consumable: `health_potion`, **Health Potion**, price **15 Gold**,
heals **30% maximum HP**, capped at maximum; maximum carried stack **five**;
cooldown **30 simulation seconds**. Quantities are bounded per-character balances
separate from equipment slots. Merchant sells one per transaction, with unlimited
fixed stock. No monster potion drops or potion buyback.

## 10. Potion restrictions

Allowed in town, dungeon and combat for a living injured owner with quantity and
ready cooldown. Empty inventory, death, full health and cooldown reject without
consumption. Successful use consumes one and saves stack/cooldown atomically;
save failure restores HP, quantity and cooldown. Cooldown advances in simulation
time, including town. Reload/restart restores saved remaining seconds with no
offline expiry; the existing save model still restarts in town at full health.
Encounter HP does not become a new persisted field.

## 11. Merchant and UX changes

Existing fixed equipment offers remain. Equipment/Consumables categories use E/C;
B/S selects Buy/Sell. Potion purchase uses the same Gold, service, sequence and
save transaction as gear buying. Full stack rejects before payment even with a
full equipment inventory. Preview shows healing, cooldown, carried count, price,
Gold balance and requirements. Blacksmith preview shows selected owned gear,
current/next level and base values, Gold/material costs and balances, readiness
and guaranteed success. Enter previews then confirms; no UI state mutations.

## 12. Persistence/schema result

Schema 8 is necessary: schema 7 has no extension fields on item instances and no
per-character consumable stack/cooldown storage. Migration 8 adds zero-default
`item_instances.enhancement_level` (0–5) and default-empty
`characters.consumables_json`. Migrations 1–7 are unchanged. Material tables need
no changes. Save validation checks exact definitions, enhancement bounds, stack
caps and finite cooldown bounds. Schema 5/6 fixtures generated by the actual
frozen v0.2.0 code migrate with unchanged original item/affix/ownership projections
and default +0. A populated schema-7 migration test preserves gear and Gold.
The stable v0.2.0 tag is unchanged; no user save was modified for acceptance.

## 13. Scripting/API and controls

Additive API 1.0 facts: `world.material_drops()`, `player.consumables()`,
`player.potion_count()`, `player.enhancement_cost(item)` and
`item.enhancement_level`. Python `player.use_consumable(id)` and gameplay H submit
the identical `UseConsumable` command. Enhancement and merchant mutations remain
manual-only; scripts cannot remotely enhance in a dungeon. Existing crafting
still enforces Blacksmith proximity. New material pickup accepts frozen material
views through ordinary `player.pickup`. Both API reference copies are regenerated.

Only the named gameplay action `use_health_potion` was added. Full control
redesign is deferred. H is contextual (Enhance inside Blacksmith, potion in game),
V changes Blacksmith service and E changes Merchant category versus game pickup.
These join the existing modal-letter and Programming Window focus conflicts for
Phase 4. Controls and the economy documentation describe the active contexts.

## 14. Economy measurements

Seed 123, fixed character namespace, ordinary public combat controller and nearby
Gold/material pickups. One normal dungeon per class, followed by enhancement,
potion purchase, second dungeon monster damage, potion use and save/reload.
Warrior replays exactly. Measurements are factual, with no tuning or ranking.

| Class | First-dungeon ticks | Gold | Scrap | Dust | +1 Gold | Saved Gold |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Warrior | 7897 | 104 | 10 | 3 | 30 (Rare level 3) | 59 |
| Ranger | 7039 | 104 | 10 | 3 | 10 (Common level 2) | 79 |
| Mage | 7927 | 102 | 10 | 3 | 10 (Common level 1) | 77 |

Average collected Gold 103.33; each flow collects ten Scrap and three Dust. For
these samples, a Common level 1–5 full +5 costs 150 Gold/30 Scrap/3 Dust: roughly
three dungeons without salvage or spending elsewhere, limited by Scrap. A Rare
level 1–5 costs 450 Gold with the same materials: roughly five dungeons, limited
by Gold. These are extrapolations from the observed single-run controller, not
promised earnings. One dungeon funds six potions but only five can be carried;
30-second cooldown limits combat healing. Existing sell prices are 2/4/8/16 ×
item level, unchanged by enhancement; Phase 1 observed carried sale values 2–64
Gold and average 14.29 across 35 items. Merchant gear remains 30 Gold.
Evidence: `build/validation/phase2-scenarios.json`, `phase2-economy.json` (all
rarities at representative item levels 1/10/20), and Phase 1 measurements.

## 15. Exploit regression tests

Tests cover insufficient Gold/Scrap/Dust, missing/foreign/equipped ownership,
location/town/life, stale replay, maximum cap, false/exception save rollback,
base-stat rounding, Legendary/reroll preservation, positive costs, unchanged
sell/salvage values, buy/enhance/sell losses, material overflow and unchanged
salvage yields. Enhanced Common salvage returns one Scrap after spending two
on +1, producing a net loss. Potion coverage includes full stack, full equipment
inventory, purchase replay, attempted sale, empty/full-health/dead/cooldown/unknown
use, save failure, bounded healing and persistent cooldown. Shared material
pickup rejects duplicates and overflow, gives no XP and preserves seeded streams.

## 16. Exact pytest result

**Phase 1 baseline: 1,237 collected, 1,237 passed, zero failed/skipped/errors.**
The untouched Phase 1 snapshot ran `.venv/bin/python -m tools.run_tests`; wall
time 1274.43 seconds. Evidence is preserved under
`build/validation/phase2-baseline/`.

**Final Phase 2: 1,284 collected, 1,284 passed, zero failed/skipped/errors.**
There are 47 new Phase 2 cases; all prior cases remain present. The clean final
sweep partitions the complete collected node-ID list into six disjoint shards of
214 tests each and verifies coverage/uniqueness before execution. Every process
exited zero. Wall time **415.01 seconds**. This is a fresh full-suite run, not an
aggregate that substitutes individual reruns for failures.

Actual launcher: `.venv/bin/python /private/tmp/phase2_final_suite.py`; the same
launcher is preserved as `tools/phase2_tests.py` with a dynamic collected-count
check. Reproduce using `.venv/bin/python -m tools.phase2_tests`. Exact subprocess
pytest commands, counts and logs are in `build/validation/phase2-final-suite/`
and `build/validation/phase2-pytest-final.json`.

The earlier four-group sweep recorded 1,277 passes and seven obsolete assertions:
one equipment-count test included new material drops, and six historical schema-5
fixtures compared the newly added enhancement column against old row widths.
Those checks now count equipment explicitly and compare every original column,
then separately assert +0 enhancement and empty consumables. Full affected-file
reruns passed (40 dungeon / 136 skill-build cases) before the clean final sweep.
The original result remains in `build/validation/pytest.json`; no failure history
was replaced or hidden. Final targeted economy/Forge/documentation checks also
pass (82 cases).

## 17. Headless and fixture result

Three new class flows and exact Warrior replay pass. Schema 5/6 → 8 migration
fixtures pass; populated schema 7 → 8 is covered in pytest. All **15** existing
build fixtures replay exactly; all **84** ranked definitions pass their audit.
All **25** existing campaign flows pass, including 15 normal builds, five fresh
three-run class campaigns and five Trial-1 builds, with two exact replays. The
three existing movement/manual–Python parity scenarios also pass: **28** existing
headless scenarios total. All 15 build results and observations were additionally
compared against the clean Phase 1 source and remain identical; all 84 rank
records are identical. Evidence: `phase2-scenarios.json`,
`economy-migrations.json`, `audit.json`, `rank-headless.json`, `campaigns.json`,
`phase2-fixture-compatibility.json` in `build/validation`.

## 18. Cocoa/package result

Native Cocoa acceptance passes, **276 frames**: Merchant sale and potion purchase,
Blacksmith factual preview/+1, manual equip, actual dungeon monster damage,
manual H potion, detached Programming Window, native game focus/inventory input,
save/restart and restored enhancement/cooldown. Fixture resources and starting
sale gear are explicit acceptance setup; HP damage comes from ordinary monsters.
Evidence: `build/validation/phase2-cocoa/result.json`, screenshots and programming
surface. Preview screenshot was inspected for legibility.

macOS arm64 development candidate builds and passes strict ad-hoc signature
verification. Frozen Cocoa acceptance passes from a foreign directory with an
isolated save: bundled consumable/material/enhancement definitions, Merchant UI
purchase, Blacksmith UI enhancement, equipped +1, dungeon damage/manual H use,
Programming Window opening, save/reload Gold 55, +1 and empty stack/active cooldown.
Evidence: `build/validation/phase2-packaged.json`. Candidate:
`dist/Scriptfall-macOS-phase2-candidate/Scriptfall.app`. No publication/notarization.

## 19. Known limitations

Prices/drop rates remain provisional; no large shop catalog or rotation. Native
acceptance uses an automated controller, not an external human playtest. Persistent
encounter HP/location remain outside this phase. Cooldown persistence favors
conservative reload behavior, with no offline expiry. Merchant/enhancement script
mutations are intentionally absent. NPC/material presentation reuses simple
existing placeholders. Caps, classes, skills, monster types/density/themes,
Training Dummy mechanics and difficulty remain unchanged.

## 20. Equipment Set integration considerations

No Equipment Sets are implemented. Future membership should be an independent
classification/definition field, not inferred from rarity. Enhancement only scales
base item modifiers and can coexist with set bonuses without rerolling membership
or scaling set powers. Save reconstruction should combine enhanced bases, affixes,
Legendary effects and future set effects in distinct responsibilities.

## 21. Recommendation for Phase 3

After reviewing these factual economy measurements and playtesting the bounded
potion/+5 progression, separately authorize the deferred Equipment Sets phase.
Keep set classification independent and add focused set/enhancement interaction
coverage. Do not increase caps or begin full controls redesign as part of sets.
**Phase 3 has not begun and will not begin automatically.**
