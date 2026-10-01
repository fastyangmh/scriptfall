# Equipment Sets

Five sets exist, one per class. Each has four pieces: helmet, chest, gloves and
boots. Membership uses stable `set_id` and `set_piece_id` fields, independent of
names and rarity. Pieces are Rare equipment with ordinary 3–4 affixes and existing
base-stat formulas.

Only valid equipped pieces in designated slots count. Carried items, duplicate
instances, duplicate piece identities and incompatible slots do not. One piece
grants no bonus; two grant the 2-piece bonus; three grant 2 + 3; four grant 2 + 3 + 4.
Bonuses require the matching class. Other classes can wear pieces for ordinary
stats. Equip, replace, unequip and load update thresholds immediately. Already
applied burns, poisons and traps retain their finite snapshot effects; future
casts use the current thresholds.

| Set / class | 2 pieces | 3 pieces | 4 pieces |
| --- | --- | --- | --- |
| Stormforged / Warrior | Cleave generates 3 more Rage on a hit | Whirlwind radius +12 | Whirlwind restores 4 Rage per hit target, capped at 8 per cast |
| Volleyguard / Ranger | Damaging ranged skills cost 10% less Energy | Multishot cone cosine decreases by 0.15, widening its cone | Multishot restores 2 Energy per hit target, capped at 6 per cast |
| Ashwalker / Mage | Fire skills with burn extend that burn by 2 seconds | Maximum Mana +15 | Fire casts hitting an already burning target restore 5 Mana once |
| Venomknife / Rogue | Combo generators gain one extra point, still capped at 3 | Poison duration +2 seconds | Finishers cast at 3 Combo Points cost 50% less Energy |
| Flowweaver / Martial Artist | Spirit generators restore 2 more Spirit on a hit | Successful non-spending Flow techniques retain Flow one extra second | Multihit techniques cast at 3 Flow gain one hit |

Flame Wave establishes burn for Ashwalker; Fireball can then hit a burning target
for its four-piece refund. The set does not add burn to a skill without burn.
Flowweaver checks Flow before the cast; Venomknife checks Combo before spending.
Misses and rejected casts grant no on-hit refunds or generations. Class caps apply.

| Set | Helmet base | Chest base | Gloves base | Boots base |
| --- | --- | --- | --- | --- |
| Stormforged | Iron Helmet | Plate Chest | Iron Gauntlets | Iron Boots |
| Volleyguard | Leather Hood | Leather Armor | Leather Gloves | Travel Boots |
| Ashwalker | Cloth Hood | Mage Robe | Leather Gloves | Travel Boots |
| Venomknife | Leather Hood | Leather Armor | Leather Gloves | Travel Boots |
| Flowweaver | Leather Hood | Leather Armor | Leather Gloves | Travel Boots |

Piece names combine set name and slot. IDs use `set_id:slot`, such as
`ashwalker:chest`. These reuse existing bases and equipment slots. No class,
skill, level, monster or dungeon cap changes accompany sets.

## Acquisition and services

Normal monster, elite, boss and chest profiles retain their existing drop chances
and roll counts. Legendary results stay unchanged. Remaining generated equipment
results select ordinary/Set categories with weights **96/4** on an independent
seeded stream derived from the original item UUID and class. A set matches the
player's class; eligible pieces have equal weights, without checking missing pieces.
A Set result replaces that equipment result, retains its UUID and item level, and
rolls Rare affixes on the independent stream. Only pieces whose base has positive
weight in the source table qualify. Custom tables default to zero Set weight; the
original training table has no Set drops. No smart loot, pity or Set crafting.

Set items support guaranteed **+0 through +5** enhancement. Only base modifiers
scale; membership, affixes, reroll provenance and thresholds stay intact. Gold uses
the existing Rare factor of three. Full enhancement costs 30 Scrap and 3 Arcane
Dust plus level-dependent Gold. Rerolls follow the existing locked affix-slot rule
and preserve membership and enhancement.

Salvage requires unequipping and yields **2 Scrap + 1 Arcane Dust** at every
enhancement level. Carried Set equipment sells for **8 × item level Gold**.
Enhancement investments are never refunded. Regular Merchant stock has no Set
pieces. There is no Set currency or special vendor.

**Set pieces cannot carry or receive Legendary powers in v0.3.** Blacksmith power
preview and domain commands explain this restriction. Set salvage unlocks no
Legendary power. Existing Legendary items, libraries and replacement behavior stay
unchanged. Sets coexist with Legendary effects on other equipped items.

## Inspection and Python facts

Inventory details show piece name, enhancement, base stats and affixes. The lower
area shows Set name, count, selected-item contribution and `[ACTIVE]`/`[LOCKED]`
threshold descriptions. Comparison includes threshold stat deltas (such as Mana);
conditional combat hooks are described without scores or forecasts. Existing
equipment and service controls apply.

```python
from scriptfall import player

for item in player.inventory():
    print(item.set_id, item.set_piece_id, item.set_name, item.set_piece_name)

for equipment_set in player.equipment_sets():
    print(equipment_set.name, equipment_set.equipped_pieces, equipment_set.bonuses)

for bonus in player.active_set_bonuses():
    print(bonus.set_id, bonus.pieces, bonus.description)
```

Views are immutable detached facts. `player.skill_ready()` uses the same set cost
discounts and Combo/Flow requirements as combat. `player.equip()` submits the same
command as manual actions. Python cannot toggle bonuses. Strategies use existing
Combo, Flow, resources, effects and skills together with Set facts. Ranked
`skill.definition` remains a definition before equipment effects; there is no
best-set or build-score API.

Save schema **9** adds two nullable item identity columns through a forward-only
migration. Schema 5/6/7/8 equipment defaults to non-Set membership, preserving
enhancement, Gold, materials, potions, builds, Legendary libraries and scripts.
Current version is **0.4.0.dev0**, scripting API **1.0**.
