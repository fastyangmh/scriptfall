# Equipment bases and loot generation

The canonical catalog is `game/items/definitions.py`: 26 immutable ordinary
bases, all class-neutral and available at integer item levels 1 and above (no
base-specific upper limit). Base stats stay constant with item level; affix tiers
supply level progression. Four rarities remain Common, Magic, Rare and Legendary.
Nine slots remain weapon, offhand, helmet, chest, gloves, boots, amulet and two
rings. Ring bases fit either ring slot. Shields are optional offhands.

| Base ID | Name | Type / slot | Unenhanced base stats |
| --- | --- | --- | --- |
| iron_sword | Iron Sword | sword / weapon | attack power 8 |
| battle_axe | Battle Axe | axe / weapon | attack power 10 |
| wooden_shield | Wooden Shield | shield / offhand | armor 8 |
| iron_helmet | Iron Helmet | helmet | armor 5 |
| plate_chest | Plate Chest | chest | armor 12 |
| short_bow | Short Bow | bow / weapon | attack power 7 |
| long_bow | Long Bow | bow / weapon | attack power 9 |
| leather_hood | Leather Hood | helmet | dexterity 3 |
| leather_armor | Leather Armor | chest | armor 6, dexterity 2 |
| oak_staff | Oak Staff | staff / weapon | attack power 7, intelligence 2 |
| apprentice_wand | Apprentice Wand | wand / weapon | attack power 6, resource capacity 10 |
| arcane_focus | Arcane Focus | focus / offhand | intelligence 4 |
| cloth_hood | Cloth Hood | helmet | resource capacity 10 |
| mage_robe | Mage Robe | chest | intelligence 3, resource capacity 10 |
| leather_gloves | Leather Gloves | gloves | attack speed +3% |
| iron_gauntlets | Iron Gauntlets | gloves | armor 4 |
| travel_boots | Travel Boots | boots | movement speed 5 |
| iron_boots | Iron Boots | boots | armor 4 |
| copper_ring | Copper Ring | ring / either ring | health 5 |
| silver_amulet | Silver Amulet | amulet | resource capacity 5 |
| balanced_sword | Balanced Sword | sword / weapon | attack power 6, attack speed +3% |
| warding_focus | Warding Focus | focus / offhand | intelligence 2, armor 4 |
| padded_chest | Padded Chest | chest | armor 6, health 10 |
| duelist_gloves | Duelist Gloves | gloves | attack speed +1.5%, attack power 1 |
| guard_ring | Guard Ring | ring / either ring | health 2, armor 2 |
| flow_amulet | Flow Amulet | amulet | resource capacity 2, resource regeneration 0.2/s |

## Base-stat tradeoffs

Several same-slot alternatives trade damage, durability and resource stats.
Compare their actual effects on your character rather than using an item score:

- Balanced Sword trades 2 Iron Sword attack power for the existing glove-sized
  3% cadence bonus. Lower per-hit strength remains visible as attack power rises.
- Warding Focus trades half of Arcane Focus's intelligence for half of Wooden
  Shield's armor. Intelligence also contributes primary-stat damage for casters.
- Padded Chest trades half of Plate Chest's armor for 10 health (two Copper Ring
  health profiles). Armor mitigates repeated physical hits; health also covers
  damage armor cannot mitigate.
- Duelist Gloves trade half of Leather Gloves' cadence bonus for 1 attack power,
  half the sword's exchanged attack-power amount.
- Guard Ring trades 3 of Copper Ring's 5 health for 2 armor, half an Iron Gauntlets
  armor profile. This favors repeated physical hits over raw health capacity.
- Flow Amulet trades 3 of Silver Amulet's 5 resource capacity for 0.2 regeneration
  per second. Recovering that capacity takes 15 uncapped seconds; full-resource
  time wastes regeneration, and burst spending can favor capacity.

All six keep a disadvantage against their reference at +0 through +5. These
budget conventions do not establish equal DPS or overall balance across builds.
Enhancement multiplies all base flat and percentage values by `1 + .1 * level`,
rounded to eight decimals, using the existing +5 cap and unchanged stat caps.
Affixes are separately listed and unaffected by enhancement.

## Selection and RNG ownership

`BASIC_LOOT` has total base weight 20. Iron Sword/Balanced Sword,
Arcane Focus/Warding Focus, Plate Chest/Padded Chest, Leather Gloves/Duelist
Gloves, Copper Ring/Guard Ring and Silver Amulet/Flow Amulet each share a
same-type interval at weight 0.5 per base. Each other base has weight 1.
A half-weight base has 2.5% ordinary base-selection probability before Legendary
fallback or Set replacement. Normal/elite/boss/chest profiles inherit this table.
There is no separate slot roll: selecting a base selects its type and slot.
The shared pipeline rolls drop chance, weighted base, weighted rarity, then item
level, affix count, each affix family/value, UUID and eligible Legendary power.
An ineligible Legendary base can require the existing eligible-base replacement
draw. Affix families cannot duplicate; pools/tiers remain type-based. All nine
classes use their eligible power catalogs for natural Legendary drops. A
restricted table without any compatible positive-weight base falls back to Rare;
ordinary profiles provide compatible alternatives.

Equipment RNG is separate from combat, map geometry/population and encounter AI.
Base, affixes, UUID and powers share one equipment stream. Different item types
can consume different affix-value draws. The paired same-type intervals also
apply to eligible-base fallback. Gold and materials use independent monster-keyed
streams. Fixed seeds are reproducible for a fixed content version and generation
schedule; equipping different gear can change later combat and loot outcomes.
Health Potions have fixed merchant supply, rather than a random drop table.
Dangerous-event equipment rewards have their existing detached reward stream.

Sets retain fixed piece/base mappings to existing ordinary base IDs. Classification
uses a UUID-derived detached stream and existing category weight, without consuming
the equipment stream. Set pieces use their catalogued fixed bases; owned pieces retain their identity.
Legendary power eligibility is type/class/level based.

## Services, ownership and observations

The merchant has three fixed Common equipment offers and a Health Potion offer,
not rotating ordinary-base stock. Those offers remain unchanged. Forge services
salvage, reroll affixes and apply unlocked powers; they do not generate bases.
All bases use the same sale, salvage, enhancement and reroll formulas described
in [Economy](ECONOMY.md). Protection blocks sale/salvage, including bulk operations;
it does not block enhancement or affix reroll. Reroll never changes base identity.

Inventory, equipment and character stash retain one stable instance ID and one
location. Text search matches the presented item/base name; existing name, rarity,
level and slot sorting/filtering apply, including both ring slots. Ground filtering and Auto-Loot use separate
rarity/Set/category policies. Auto-Loot can collect eligible equipment, Gold and
materials; it never equips, stashes, sells or salvages them.
Tooltips separate effective base stats, affixes and total item stats, show slot
and enhancement, and retain Legendary/Set details. Comparisons use final-stat
deltas, including both sides of a tradeoff, without an equipment score.

Immutable public `ItemView` exposes `base_id`, `base_name`, slot, rarity,
level, base stats, affixes, enhancement and power/Set identity. Saves retain
canonical base IDs and exact rolls; loading does not reroll gear.
