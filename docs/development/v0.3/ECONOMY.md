# Town economy — v0.3

[Equipment Sets](../../gameplay/SETS.md) use Rare enhancement costs, ordinary
Rare salvage (2 Scrap + 1 Dust), and normal carried-item sale (8 × level Gold).
Regular Merchant stock has no Sets. Set pieces cannot receive Legendary powers.

Blacksmith: approach and press F (or G). V selects the existing Forge; H selects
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

Merchant: F nearby, B Buy/S Sell, E Equipment/C Consumables, Up/Down, Enter twice
to preview/confirm. Stable unlimited offers include Health Potion at 15 Gold.
Potion facts live in `game/consumables.py`: ID `health_potion`, heals 30% maximum
HP (capped at maximum), carries at most five, cooldown 30 simulation seconds.
The stack is separate from equipment slots. Potions are purchased one at a time,
are not sold back, and have no monster drops. Full stacks reject purchases before
Gold is spent. A living injured owner may use them in town, dungeon or combat.
Full health, empty stack and cooldown reject use without consumption.

H in gameplay submits `UseConsumable`; Python `player.use_consumable()` submits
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

Equipment Sets and full control redesign remain deferred. Future set membership
should be a separate identity/classification field, independent of rarity;
enhancement operates on base stats and can apply to future set equipment without
changing set bonuses. Phase 4 should resolve H's contextual Enhance/use meanings,
V's Forge switch and the existing service letter/focus conflicts with an explicit
contextual binding map. This phase adds only the named potion action.
