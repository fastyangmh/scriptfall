# Town economy — v0.4

[Equipment Sets](SETS.md) use Rare enhancement costs, ordinary
Rare salvage (2 Scrap + 1 Dust), and normal carried-item sale (8 × level Gold).
Regular Merchant stock has no Sets. Set pieces cannot receive Legendary powers.

Gold is a nonnegative integer balance capped at `2**63 - 1`; new characters
start at zero. Each defeated non-dummy monster drops a uniformly selected 1–3
multiplied by monster level, doubled for elites or tripled for bosses. The
independent deterministic currency stream does not consume equipment/combat RNG.
Gold pickup uses ordinary discovery, range and line-of-sight checks, consumes no
inventory space and cannot grant twice. Equipment-only item queries remain
separate from `world.gold_drops()`.

The Merchant also sells Common level-1 Iron Helmet, Copper Ring and Oak Staff
for 30 Gold each. Carried Common/Magic/Rare/Legendary equipment sells for
2/4/8/16 multiplied by item level. Equipped, foreign or missing items cannot be
sold. Town, life, NPC proximity/geometry, sequence, funds, capacity and ownership
checks precede mutation; a failed save restores exact state. Bought level-1 Common
equipment sells for 2 Gold, so buy/sell cycles cannot generate Gold.

Blacksmith: approach and press E. V selects the existing Forge; H selects
Enhance. Up/Down selects owned carried or equipped equipment; Enter previews,
then Enter confirms. The mouse title button switches Forge/Enhance; the enhancement
navigation and confirmation controls also accept clicks. Preview shows current
and next base values, every cost, balances and whether requirements are met.

All equipment, including Legendary gear, may advance from +0 to +5. Each level
scales original base flat and percentage modifiers by `1 + 0.10 × level`.
Calculations use the original definition, round to eight decimal places, and never
compound. Affixes, rolls, identity, item level, rarity and Legendary powers remain
unchanged. Equipped gear refreshes derived stats immediately. Reroll and Legendary
replacement preserve enhancement. Salvage destroys the item and extracts its
Legendary power as before; enhancement is not transferred to the extracted power
or refunded. Sell and salvage values do not increase with enhancement.

For target step `s = current + 1`, rarity multiplier `r = 1/2/3/4` for
Common/Magic/Rare/Legendary. The pricing level is the smaller of the stored item
level and the last power/eligibility threshold in that base/rarity's definitions.
Currently this ceiling is **1 for Common**, **40 for Magic/Rare/Legendary and Sets**.
It considers every applicable affix tier and, for Legendary gear, power eligibility,
including future rerolls/replacements; it does not score this item's rolls or the
owner's build. With `b = 1 + floor((pricing_level - 1)/5)`:

- Gold: `10 × s × r × b`.
- Scrap: `2 × s`.
- Arcane Dust: `max(0, s - 3)`.

Costs and stat scaling live in `game/enhancement.py`. Enhancement is guaranteed,
without random failure, downgrade, destruction or affix changes. Ownership,
town, life, Blacksmith range and line of sight, cap, transaction sequence and
all resources are checked before mutation. Save failure restores gear, balances,
sequence and equipped stats. A repeated transaction sequence is rejected.

These are next-step costs, not totals. +0→+5 sums steps 1–5: **30 Scrap + 3 Dust**,
and **150/2,400/3,600/4,800 Gold** for Common/Magic/Rare/Legendary at their current
pricing ceilings (Sets: 3,600). A level-67 Rare item's next +1 costs 240 Gold;
its +3→+4 step costs 960 Gold. UI and `player.enhancement_cost(item)` use the same
pure resolver as the action. Inspection does not save, emit events, spend or roll.
The action revalidates service access, ownership, sequence and resources.

Batch C3 applies this rule prospectively to old and new gear alike. Historical
charges are neither refunded nor reconstructed. Stored levels, exact rolls,
enhancement and saved balances are unchanged; no schema migration is needed.
Before C3, level-derived prices continued past the verified power plateaus:
level-67 Rare/Legendary totals were 6,300/8,400 Gold. Current totals are 3,600/4,800.
The bounded audit found no documented sink rationale supporting that extra
charge for equivalent attainable power. This is a pricing policy change, not a
claim that all high-level loot is balanced. Higher levels still increase sale
value and source rewards; sell/salvage formulas are unchanged.

## What item level controls

All twenty bases have an item-generation minimum of 1 and fixed base modifiers;
equipment has no character-level gate or base class restriction. Source level,
stored item level, eligible distribution, exact RNG rolls and enhancement +N are
separate facts. A larger displayed level never guarantees a better roll.

| Category / bases | Power and eligibility boundaries | Enhancement effect / pricing | Sale / salvage | Reachable stored level |
| --- | --- | --- | --- | --- |
| Common, every base | Fixed original base at 1; no affixes | Original base × (1 + .1N); pricing ceiling 1 | 2 × level Gold / 1 Scrap | Dungeon 1–67, training 1–12; Merchant Helmet/Ring/Staff 1 |
| Magic/Rare weapons: Sword/Axe/Bows/Staff/Wand | Ordinary affixes 1/10/20; applicable advanced attribute/health/resource tiers 10/20/30/40 | Same base scaling; ceiling 40 | 4/8 × level; 2 Scrap / Rare adds 1 Dust | Dungeon 1–67; training 1–12 |
| Magic/Rare defense: Shield/Helmet/Chest/Gloves/Boots/Focus | Same tier boundaries, restricted by item type; fixed armor/attributes/resource/speed bases | Same; ceiling 40 | Same Magic/Rare yields | Dungeon 1–67; training 1–12 |
| Magic/Rare accessories: Copper Ring/Silver Amulet | Same tier boundaries; applicable accessory families, fixed HP/resource base | Same; ceiling 40 | Same Magic/Rare yields | Dungeon 1–67; training 1–12 |
| Legendary, every base | Four affixes; same type-specific tiers; eligible powers start at 1 or 10, with type/class filters; powers do not scale with item level | Base only; power unchanged; ceiling 40 includes full applicable power eligibility | 16 × level / 2 Dust + 1 Essence; extracts power | Dungeon 1–67; training 1–12; replacement inherits level |
| All five Sets / twenty pieces | Rare rolls (3–4), fixed membership and class-conditioned 2/4-piece bonuses; no extra level threshold; Legendary drops reserved | Base only; bonuses unchanged; Rare ceiling 40 | 8 × level / 2 Scrap + 1 Dust | Configured dungeon profiles 1–67; no Merchant or default training Sets |

Magic rolls 1–2 affixes, Rare 3–4, Legendary exactly four. Family exclusion and
type restrictions apply; strongest eligible tier is selected before its value
is rolled. Ordinary families finish at 20; eight advanced definitions finish at
40. Affix-count weights do not improve with stored level. Loot-source profiles
control rarity/drop/Set probabilities separately. Set classification uses a
detached deterministic stream and preserves the source item level/ID. There is
no Set-piece crafting recipe; existing Forge rerolls are supported, Legendary
power application to a Set is rejected. Ordinary item comparison evaluates
actual character stat differences with the shared stat system, not an item score.

Source tiers have gaps: normal dungeon sources reach 1–51, items 1–52; Trial
sources reach 36–66, items 35–67. Original elites/Bosses/chests use the tier upper
endpoint, Trial adds 2N; promoted enemies retain their placement level. The ±1
item variance has minimum 1. Training profiles are separate, and the town dummy
gives no loot. These ranges are envelopes, not promises of every intermediate
level or rarity from every source. See [progression](PROGRESSION.md) for bands.

At +5 Iron Sword's original +8 AP becomes +12; Plate Chest +12 armor becomes +18;
Leather Gloves +3% attack speed becomes +4.5%; Ring +5 HP and Amulet +5 resource
become +7.5. Rolled contributions are unchanged. Gloves add 1.5 percentage points
to the item contribution; this is not a guaranteed 1.5% DPS gain. Total stats
use `(base + flat + primary AP bonus) × (1 + summed percentages)` with existing
caps and conditional Set/Legendary mechanics. Character context determines the
result; the preview's base values must not be read as total character power.

No new material is introduced. Existing salvage yields remain unchanged. Normal
monsters have an independent seeded 25% chance to drop one Scrap; elites drop two
Scrap and one Arcane Dust; bosses drop three Scrap and one Arcane Dust. Drops use
ordinary ground loot, discovery, range, line of sight and pickup commands. They
consume no equipment capacity, grant no XP and never enter equipment rarity or
affix filters. The dummy drops nothing. `world.material_drops()` exposes factual
views; `player.materials()` reports the existing persistent balances.

Merchant: E nearby, Left Buy/Right Sell, E Equipment/C Consumables, Up/Down, Enter twice
to preview/confirm. Stable unlimited offers include Health Potion at 15 Gold.
Potion facts live in `game/consumables.py`: ID `health_potion`, heals 30% maximum
HP (capped at maximum), carries at most five, cooldown 30 simulation seconds.
The stack is separate from equipment slots. Potions are purchased one at a time,
are not sold back, and have no monster drops. Full stacks reject purchases before
Gold is spent. A living injured owner may use them in town, dungeon or combat.
Full health, empty stack and cooldown reject use without consumption.

Q in gameplay submits `UseConsumable`; Python `player.use_consumable()` submits
the identical command. `player.consumables()` exposes frozen definition, quantity
and remaining cooldown; `player.potion_count()` reports quantity. Successful use
saves quantity and cooldown atomically; save failure also restores HP. Cooldowns
advance in simulation time, including town. Reload/restart preserves the saved
remaining cooldown (no offline expiry), preventing reload-based healing loops.
The existing save model restores full HP in town; encounter HP is not saved.

Schema 8 adds default-zero item enhancement and per-character consumable stack /
cooldown JSON. Migrations 1–7 are unchanged. Schema 5/6/7 gear becomes +0 with
unchanged identity, rolls and powers. No material schema changes are necessary.
API remains 1.0 with additive factual views. Merchant and enhancement mutations
remain manual service actions; Python cannot upgrade remotely. Python crafting
retains its existing Blacksmith eligibility checks.

Equipment Sets apply without changing these economy rules. Named controls use Q potion, E interaction, I Inventory and B Build. Local service
keys remain in the Blacksmith modal; Merchant Left/Right chooses Buy/Sell.
See the [authoritative controls reference](../controls/CONTROLS.md).

## Bounded-density reward measurements

Tiers 8–10 and Trials 11–15 add at most three melee placements per dungeon.
Per-source drop rates and rarity/material rules are unchanged. In twelve paired,
fixed-gear level-40 runs, collected Gold rose from 36,780 to 40,204 (+9.3%),
items from 281 to 298 (+6.0%), and total simulated time from 1,389.4 to 1,410.3
seconds (+1.5%). Nominal kill XP rose 6.1%; capped characters retain zero XP.
These initialized public-script fixtures collect currencies between fights and
use no potions; they do not establish natural funding or human balance. See the
[current release report](../releases/v0.4.0/RELEASE_REPORT.md) for measurement scope and remaining risks.
No economy tuning or new transaction loop was introduced. Item levels now reach
67, but affix strength still saturates at the existing item-level-40 thresholds.

The dungeon HUD shows the current Potion binding, quantity and Ready, cooling
countdown or unavailable reason. Cooldown completion alone does not mean usable:
living, owned and injured checks still apply. Readiness is an observed fact, and
the command revalidates it. `player.consumables()` includes `ready` and
`rejection_reason`; reading these facts never consumes or saves a Potion.


## F6.2 protected items and explicit batches

Protection blocks single/bulk sale and salvage only; dropping, equip/unequip,
stash transfers, enhancement and reroll remain allowed. Owned items can be
explicitly protected/unprotected while alive in town; stored items require chest
access. Schema 16 retains the flag with the canonical item ID and defaults old
items to false without rarity-based rewrites.

Merchant sale and Blacksmith salvage accept only 1–30 unique explicit carried
IDs. Their current pricing/yields and Legendary extraction rules are unchanged.
Manual Space/click selection never selects through filters automatically.
Sort/scroll preserve valid IDs; filters clear hidden IDs. Pure previews list exact
IDs, names, rarity/Set/enhancement warnings, per-item output/rejection and aggregate
rewards. One invalid member blocks the complete batch. Explicit confirmation
revalidates living town service proximity, owner/location/protection, item facts
and transaction sequences. Stale intent requires repreview; new loot cannot join.
One synchronous save commits aggregate rewards or restores the entire batch.
Receipts acknowledge success only after persistence and failed replay grants
nothing. See [the scripting contract](../../SCRIPTING.md#item-protection-and-bulk-salesalvage).


F12's four dedicated Sets reuse the existing class-filtered Set drop category and
Rare service rules. Stable membership survives stash, enhancement and rerolls;
protected pieces obey the same bulk-action exclusions. No Set crafting, new
currency, retroactive assignment or collection reward is added. See [Sets](SETS.md).


### Ground Loot Filter and Auto-Loot (F13)

The existing settings panel provides separate Show ground and Auto-Loot rules for
Common, Magic, Rare, Legendary, Set, Gold and materials. Show ground defaults to
all categories. Set metadata takes precedence over rarity; hiding Sets or
Legendary requires its own explicit toggle. There are no presets or scoring rules.
Hide changes presentation only: markers, labels and manual click/F-key selection.
Known ground drops remain in scripting queries, and `player.pickup(drop_or_id)`
can explicitly collect a filtered drop under normal sight/range/capacity rules.
Fog discovery and current line of sight remain separate from display filtering.

Auto-Loot defaults off. Its independent category policy initially allows Gold and
materials only. It examines at most 64 live candidates every 250 ms and uses the
normal 24-unit pickup radius, current sight and canonical pickup command. Full
inventory leaves equipment in the world; independently eligible currency/materials
continue. Status appears on the ground HUD without repeated pickup notifications.
Potions have no ground-drop representation and therefore no ground policy toggle.
Auto-Loot never equips, protects, stashes, sells or salvages items.

Rules persist in existing global game settings, shared between characters using
the same database, with no gameplay schema or API version change. Existing settings
load show-all and Auto-Loot off. Python exposes frozen `player.loot_filter`,
`player.auto_loot_policy`, `player.auto_loot_enabled` and `player.auto_loot_status`;
configuration changes use the manual settings panel. Ordinary pickup and Auto-Loot
share the existing deferred application-save lifecycle: failed saves retain live
ownership for retry, rather than rolling back or acknowledging durable storage.

Equipment base profiles, F20 tradeoffs and RNG selection are documented in the
[equipment-base catalog](EQUIPMENT_BASES.md). Base choice does not change sale
value or salvage yield at the same rarity and item level. The six new bases use
their existing type eligibility boundaries for enhancement pricing.

Enhance and Forge reroll/power inspection retain the selected item ID across
owned-list reorderings. Removal cancels a pending quote and asks for explicit
reselection; it does not silently choose another item. Character changes clear
pending quotes. Existing preview/confirm costs and domain revalidation still apply.


F24 equipment presets may reference exact items in the same character's stash.
Full apply moves those items directly to equipped state in one build/equipment
transaction. Displaced gear uses inventory first, then stash; capacity is checked
against the complete final ownership map. Full bags do not block legal exchanges.
No transfer changes protection or rolls, and missing items are never recreated.
See [Build Presets](BUILDS.md#saved-build-presets-f11) for capture and apply modes.

F26 expands the Set identity catalog from nine to eighteen using the same Rare pieces, bases, enhancement/reroll/sale/salvage rules and Set-category weights. It changes eligible Set identity selection, without increasing Set frequency or changing ordinary, Legendary, Gold, material or Potion rules.
