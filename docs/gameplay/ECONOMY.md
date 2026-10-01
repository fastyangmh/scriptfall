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
Common/Magic/Rare/Legendary and level band `b = 1 + floor((item_level - 1)/5)`:

- Gold: `10 × s × r × b`.
- Scrap: `2 × s`.
- Arcane Dust: `max(0, s - 3)`.

Costs and stat scaling live in `game/enhancement.py`. Enhancement is guaranteed,
without random failure, downgrade, destruction or affix changes. Ownership,
town, life, Blacksmith range and line of sight, cap, transaction sequence and
all resources are checked before mutation. Save failure restores gear, balances,
sequence and equipped stats. A repeated transaction sequence is rejected.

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
