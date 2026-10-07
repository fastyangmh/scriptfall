# Equipment Sets

Eighteen Sets exist, two per playable class. Each has four pieces: helmet, chest, gloves and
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
| Concordant Host / Summoner (`concordant`) | Summon Guard/Spirit cost 10% less Mana | Owned Guard/Spirit maximum health +15%; refresh never heals | Accepted Focus with both living types gives current minions +20% attack speed for 2s, once per 6s |
| Vigilant Bastion / Knight (`vigilant`) | Judgment costs 10% less Resolve | Sanctuary radius +8 | First positive frontal guarded hit primes one Sanctuary cast within 2s: duration +1s, capped at 4s and 60% of cooldown |
| Tempered Fury / Barbarian (`tempered`) | Heavy Swing costs 10% less Fury | Ground Slam radius +6 | A positive paid Heavy Swing/Ground Slam outside Berserk primes Berserk within 3s: duration +1s including drawback; once per 8s; at least 4s recovery |
| Wayfarer's Measure / Assassin (`wayfarer`) | Measured Step costs 20% less Energy | Precision Strike range +6 | Positive primary consumption of a ready owned Mark reduces equipped Measured Step remaining cooldown by 2s once, floored at zero |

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
| Concordant Host | Cloth Hood | Mage Robe | Leather Gloves | Travel Boots |
| Vigilant Bastion | Iron Helmet | Plate Chest | Iron Gauntlets | Iron Boots |
| Tempered Fury | Iron Helmet | Plate Chest | Iron Gauntlets | Iron Boots |
| Wayfarer's Measure | Leather Hood | Leather Armor | Leather Gloves | Travel Boots |

Piece names combine set name and slot. IDs use `set_id:slot`, such as
`ashwalker:chest`. These reuse existing bases and equipment slots. No class,
skill, level, monster or dungeon cap changes accompany sets.

The first tables describe the original nine identities; the [F26 second wave](#f26-second-equipment-wave)
adds the other nine. Bonuses count matching pieces within one identity, never
across both class Sets.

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

**Set pieces cannot carry or receive Legendary powers in v0.4.** Blacksmith power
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

The original schema **9** added two nullable item identity columns through a forward-only
migration. Schema 5/6/7/8 equipment defaults to non-Set membership, preserving
enhancement, Gold, materials, potions, builds, Legendary libraries and scripts.
Current version is **0.4.0**, scripting API **1.0**.


## Dedicated class timing and lifecycle

F12 uses the existing canonical equipped count with no second cache. Removing a
threshold clears its pending Set opportunities, gates and minion effects through
the authoritative equipment refresh. Minion health refresh clamps current health,
never heals. Newly summoned minions do not inherit an existing Focus window.
Rejected/hidden-target orders grant nothing, and Focus spam cannot refresh its gate.
Guard geometry and normal skill-slot requirements remain unchanged.

Accepted Sanctuary and Berserk consume their pending opportunities. Already cast
zones/Berserk retain their finite durations; future casts use current thresholds.
Berserk's +20% incoming damage applies throughout its extended window and its
cooldown still reserves at least four seconds after that window. Ready Marks are
consumed only by the existing positive primary hit boundary, once for multihits;
no secondary damage or DoT can refund Step. No Set automatically casts a skill,
creates minions, consumes another Mark or generates Fury/Resolve.

F11 powers remain optional and independent. Concord/Regroup effects coexist with
Focus attack speed; Knight damage primes coexist with the Sanctuary extension;
Barbarian cost discounts multiply with ordinary Set efficiency while calm/Berserk
conditions stay exclusive; Assassin followthrough and Step regeneration coexist
with the one Mark cooldown refund. These hooks never re-enter damage resolution
or draw RNG to detect a trigger.

Death, map/run/training reset and character teardown clear transient Set state.
Successful skill/preset/attribute/Paragon changes clear pending opportunities after
persistence succeeds; failed transactions preserve prior state. Saving/previewing
a preset grants no gear and never refreshes effects. Observation remains immutable.

Current schema remains **16**: generic Set IDs already serialize, so F12 requires
no migration. Existing items retain their identities; no automatic conversion,
reroll, historical migration edit or application/API version change occurs.

## F26 second equipment wave
Each class now has two Sets. Original definitions remain unchanged. All new pieces use the existing dedicated four-piece model: `set_id:helmet`, `set_id:chest`, `set_id:gloves`, `set_id:boots`. Rare quality, cumulative thresholds, class-owned activation and no automatic protection remain unchanged.
| Class / stable Set ID / name | 2 pieces | 3 pieces | 4 pieces |
| --- | --- | --- | --- |
| warrior / `ironpromise` / Iron Promise | Heavy Strike costs 10% less resource. | Bulwark duration +0.5s. | Bulwark: next Heavy Strike costs 30% less, within 3s; once/8s. |
| ranger / `trailbinding` / Trailbinding | Spacing Shot costs 10% less resource. | Binding Arrow slow duration +0.5s. | Binding Arrow: next Spacing Shot costs 30% less, within 3s; once/8s. |
| mage / `pulsekeeper` / Pulsekeeper | Ice Lance costs 10% less resource. | Arcane Pulse radius +6. | Arcane Pulse: next Ice Lance costs 30% less, within 3s; once/8s. |
| rogue / `duelistweave` / Duelist Weave | Finisher costs 10% less resource. | Quick Strike range +4. | Quick Strike: next Finisher costs 30% less, within 3s; once/8s. |
| martial_artist / `returninghand` / Returning Hand | Turning Sweep costs 10% less resource. | Counter readiness window +0.2s. | Counter: next Turning Sweep costs 30% less, within 3s; once/8s. |
| summoner / `wardcaller` / Wardcaller | Directed Ward costs 10% less resource. | Directed Ward duration +0.5s. | Summon Guard: next Directed Ward costs 30% less, within 3s; once/8s. |
| knight / `oathbreaker` / Oathbreaker | Resolve Wave costs 10% less resource. | Judgment range +6. | Judgment: next Resolve Wave costs 30% less, within 3s; once/8s. |
| barbarian / `stillfury` / Still Fury | Fury Surge costs 10% less resource. | Heavy Swing range +4. | Heavy Swing: next Fury Surge costs 30% less, within 3s; once/8s. |
| assassin / `patientedge` / Patient Edge | Precision Strike costs 10% less resource. | Prepared Dart range +6. | Prepared Dart: next Precision Strike costs 30% less, within 3s; once/8s. |

Four-piece contract: an accepted primer opens one 3-second opportunity, gated for 8 seconds from opening. Damaging primers require at least one positive primary hit; Bulwark, Counter and Summon Guard use accepted support actions. The next accepted named follow-up consumes the opportunity, including a miss; rejected actions preserve it. Other skills do not consume it. Multihit/AoE primes once per committed action. No RNG, extra damage request or refund is introduced. Discounts multiply the already prepared cost: 2 pieces ×0.9, opportunity ×0.7 (combined ×0.63). Expiry and existing equipment/build/death/transition cleanup remove actor-local effects. Talents and Legendary powers are optional and use their unchanged contracts. Counter readiness remains distinct from Evade and does not generate a retaliation.

| Class | Existing Set favors | New Set favors |
| --- | --- | --- |
| warrior | Cleave/Whirlwind generation and multi-target refunds | Bulwark then Heavy Strike; defensive preparation funds a single spender |
| ranger | Multishot cone and multi-target refunds | Binding Arrow then Spacing Shot; control precedes spacing offense |
| mage | burn duration and repeat-fire refunds | Arcane Pulse then Ice Lance; generator-to-cold economy |
| rogue | poison duration, faster Combo and capped finisher economy | Quick Strike then Finisher; physical dueling sequence |
| martial_artist | Flow retention and extra multihit | Counter readiness then Turning Sweep; defensive-to-cone opportunity |
| summoner | paired durability and Focus coordination | Guard summon then Directed Ward; summon-cycle support economy |
| knight | frontal Guard into Sanctuary | Judgment then Resolve Wave; offensive Resolve sequence |
| barbarian | calm paid hit extends Berserk | Heavy Swing then Fury Surge; spender-to-speed sequence without extending Berserk |
| assassin | ready Mark consumption recovers Step | Prepared Dart then Precision Strike; preparation-to-precision economy |

New heavy armor Sets reuse Iron Helmet / Plate Chest / Iron Gauntlets / Iron Boots. Mage and Summoner reuse Cloth Hood / Mage Robe / Leather Gloves / Travel Boots. Others reuse Leather Hood / Leather Armor / Leather Gloves / Travel Boots. No F20 base substitution occurs. Static catalog additions retain schema 16 and API 1.0; persisted membership uses the existing IDs. Set drop category weights and ordinary RNG streams are unchanged; the eligible identity pool doubles within each class.
