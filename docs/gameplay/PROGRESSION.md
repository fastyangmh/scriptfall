# Progression in 0.4.0

These are prepared v0.4 rules; balance remains provisional. API remains 1.0;
save schema is 16. Nine classes, four shared active/passive slots, rank 10,
+5 enhancement, four [dungeon themes](DUNGEON_THEMES.md) and fifteen finite Abyss Trials.

## Character experience and growth

Character levels run from 1 to 40. At level L below 40, the next level costs
`100 + 40 × (L − 1)` XP. One reward may cross multiple thresholds. At level 40,
character XP is zero; overflow and further rewards enter Paragon. Levels 1–19 retain their old thresholds;
level 20 now requires 860 XP to advance instead of discarding rewards.

| Level | Cumulative XP from level 1 | Next-level XP |
| --- | ---: | ---: |
| 19 | 7,920 | 820 |
| 20 | 8,740 | 860 |
| 21 | 9,600 | 900 |
| 30 | 19,140 | 1,260 |
| 39 | 31,920 | 1,620 |
| 40 | 33,540 | 0 (cap) |

Growth continues additively per gained level, without changing old growth:
Warrior +12 HP/+3 Strength/+1 Armor; Ranger +8 HP/+3 Dexterity/+1 Attack Power;
Mage +7 HP/+3 Intelligence/+4 Mana/+1 Attack Power; Rogue +9 HP/+3 Dexterity/+1
Attack Power; Martial Artist +10 HP/+3 Dexterity/+0.5 Armor/+1 Spirit.
Derived stats combine class, level, gear and effects. Level-up preserves current
HP/resource amounts and clamps to maxima; it does not refill or preserve percentages.

| Class | HP at 20 / 30 / 40 | Attack Power at 20 / 30 / 40 |
| --- | --- | --- |
| Warrior | 328 / 448 / 568 | 43.5 / 58.5 / 73.5 |
| Ranger | 237 / 317 / 397 | 62.5 / 87.5 / 112.5 |
| Mage | 203 / 273 / 343 | 62.5 / 87.5 / 112.5 |
| Rogue | 259 / 349 / 439 | 64 / 89 / 114 |
| Martial Artist | 295 / 395 / 495 | 45.5 / 60.5 / 75.5 |

These figures exclude equipment/passives/effects. Growth from 20 to 40 increases
these base-derived HP/damage values by approximately 66–80%; the formula is additive,
with no new compounding. Production campaign pacing and encounter balance remain provisional.

## Skill-point budget

Earned points remain `2 × level`. Original starter rank-one grants remain free:
four for Warrior/Ranger/Mage, six for Rogue/Martial Artist, two for
Summoner/Knight/Barbarian/Assassin. Learning costs one;
ranks 2–5 cost one each, while ranks 6–10 cost 2/2/3/3/4. The accounting invariant includes every learned investment; four slots are unchanged.

| Level | Earned | Four free starters to rank 5: cost / remaining | Four nonstarter skills to rank 5: cost / remaining | Additional nonstarters learnable with remaining points* |
| --- | ---: | --- | --- | --- |
| 20 (old cap) | 40 | 16 / 24 | 20 / 20 | 14 or 10 |
| 30 | 60 | 16 / 44 | 20 / 40 | 14 or 10 |
| 40 | 80 | 16 / 64 | 20 / 60 | 14 or 10 |

*After F19, the five established classes have 14 nonstarter catalog entries:
14 after a starter loadout, 10 after a nonstarter loadout. The four later classes
have seven nonstarter entries and only two free starter grants. Remaining points also
rank alternate skills; learned skills do not increase equipped slots. Four arbitrary
rank-5 slots cost 16–20 depending on free starter membership.

After F19, full rank-ten catalog investment costs 338 points for
Warrior/Ranger/Mage, 374 for Rogue/Martial Artist and 169 for the four later classes;
the retained 80-point supply
requires selection, including costs of unequipped ranks. No extra point supply
or retroactive cost is introduced. The rank-five loadouts above retain their costs.

| Level | Earned (all nine classes) | Highest new rank gate | Four free starter slots cost / left (five established classes) | Four paid slots cost / left |
| --- | --- | --- | --- | --- |
| 1 | 2 | 1 | 0 / 2 | 4 / insufficient |
| 10 | 20 | 5 | 16 / 4 | 20 / 0 |
| 20 | 40 | 5 | 16 / 24 | 20 / 20 |
| 21 | 42 | 6 | 24 / 18 | 28 / 14 |
| 25 | 50 | 7 | 32 / 18 | 36 / 14 |
| 30 | 60 | 8 | 44 / 16 | 48 / 12 |
| 35 | 70 | 9 | 56 / 14 | 60 / 10 |
| 40 | 80 | 10 | 72 / 8 | 76 / 4 |

These are representative investments, not grants or upgrade recommendations.
Each skill must satisfy its own unlock level. All other free starters remain at
rank one for zero cost. Learning one unequipped passive at rank two consumes two
additional points at every level; additional unequipped investments reduce the
listed remainder by their authoritative cumulative costs. See
[rank progression](SKILL_SYSTEM.md#f2-high-ranks).

The [F19 report](../releases/v0.4.0/FEATURE_F19_REPORT.md) records 81 actual legal
old/new build budgets at levels 20/30/40. Four focused capped skills remain
affordable at level 40, leaving 4–7 points in the tested recipes; catalog-wide
maxing remains impossible. Extra learned ranks outside those four slots consume
the same budget. No point supply or existing costs were changed.

## Normal tiers and loot sources

Use [ and ] in town to choose any unlocked tier, then E at the entrance. Python
`world.enter_dungeon(tier=...)` obeys the same town, proximity and level rules.
Unlocks depend on character level; entry is not forced to the highest unlocked tier.

| Normal tier | Character requirement | Ordinary monster levels | Elite/boss/chest source level | Ordinary item levels | Elite/boss/chest item levels | Extra elite chance |
| --- | ---: | --- | ---: | --- | --- | ---: |
| 1 | 1 | 1–3 | 3 | 1–4 | 2–4 | 0% |
| 2 | 4 | 9–11 | 11 | 8–12 | 10–12 | 15% |
| 3 | 8 | 14–16 | 16 | 13–17 | 15–17 | 30% |
| 4 | 12 | 19–21 | 21 | 18–22 | 20–22 | 45% |
| 5 | 16 | 24–26 | 26 | 23–27 | 25–27 | 60% |
| 6 | 18 | 29–31 | 31 | 28–32 | 30–32 | 70% |
| 7 | 20 | 34–36 | 36 | 33–37 | 35–37 | 80% |
| 8 | 25 | 39–41 | 41 | 38–42 | 40–42 | 80% |
| 9 | 30 | 44–46 | 46 | 43–47 | 45–47 | 80% |
| 10 | 35 | 49–51 | 51 | 48–52 | 50–52 | 80% |

Guaranteed elite rooms remain, with two existing elite modifiers at tiers 6+.
Room count, themes, boss IDs and original RNG streams are unchanged. Tiers 8–10
add at most three ordinary melee monsters across distinct nonspecial rooms;
room limits rise from three to four. Extra elite chance stays at 80%. See the
[density and composition limits](MONSTERS.md#bounded-density-profiles).

At monster level M and normal tier T, health uses the existing additive multiplier
`1 + .07 × (M−1) + .12 × (T−1)`; damage uses
`1 + .035 × (M−1) + .08 × (T−1)`. Bosses use their existing boss base stats with
these multipliers; elites add their existing modifiers in the shared stat calculation.
XP is `round(base_XP × (1 + .1 × (M−1)) × (1 + .15 × (T−1)) × elite_factor)`;
elite_factor is 3 for elites and 1 otherwise, including bosses with their own base XP.

| New tier | Ordinary health multiplier | Ordinary damage multiplier | XP multiplier before rounding (elite ×3) |
| --- | --- | --- | --- |
| 8 | 4.50–4.64 | 2.89–2.96 | 9.84–10.25 |
| 9 | 4.97–5.11 | 3.145–3.215 | 11.66–12.10 |
| 10 | 5.44–5.58 | 3.40–3.47 | 13.63–14.10 |

Current ordinary monster definitions have base XP 20, and both bosses have base
XP 200. Tier 8/9/10 ordinary rewards are 197–205 / 233–242 / 273–282 XP;
elites award 615 / 726 / 846, and bosses 2,050 / 2,420 / 2,820.

Elite and boss levels use the upper endpoint; chest levels use the same upper
endpoint. All four loot profiles share item-level variance ±1 (minimum 1).
Normal tiers collectively reach monster levels 1–51 and item levels 1–52,
with gaps between tier bands. Trials still require level 20 plus completed normal
Tier 7 and unlock sequentially; completing tiers 8–10 does not replace Tier 7 history.
Trial N adds `2 × N` to tier-7 source levels: ordinary monsters 36–66 collectively,
elite/boss/chest sources 38–66, ordinary items 35–67, elite/boss/chest items 37–67.
Thus the overall dungeon maximum is monster level 66 / item level 67.
Merchant equipment remains item level 1; training's old loot profile remains 1–12,
and the permanent town dummy has no rewards. Legendary forging inherits the owned
item's level; reroll/replacement/enhancement do not raise item level. No service
adds a higher item source ceiling. Base required level is distinct from item level;
existing equipped gear stays usable.

## Affixes and existing saves

At item level 40, eight existing advanced affixes gain tier 4: mighty, nimble,
learned, reinforced, of_endurance, of_discipline, of_celerity and of_guarding.
Their first three tiers and IDs remain unchanged; tier 4 has four times the
rank-one roll range, compared with tier 3's three times. Other affixes retain
three tiers. Strongest eligible tier selection consumes no extra RNG draw.
New high-level Trial drops and explicit rerolls of item-level-40+ gear also qualify; no new affix tiers unlock above 40. Higher Trials reward additional combat, existing
elite-profile drop quality/volume and higher sale values, rather than a new gear ecosystem.

Schema 10 is necessary because schema 9's SQLite constraints cap characters/run
levels at 20 and normal tiers at 7. A transactional forward migration replaces
only those constrained columns, copies exact values and retains foreign keys.
It requires SQLite 3.35+ (the locked native runtime uses 3.47.1). Historical
migrations remain unchanged, and the existing preflight backup/recovery applies.
A level-20 v0.3 save loads at level 20 with its saved XP, ranks, points and gear;
no discarded XP is reconstructed and no level is granted during migration.
Owned items keep exact IDs, affix rolls, enhancement, Sets and Legendary powers.
Characters resume in town with the existing full-health restore policy.
History, settings, scripts, currencies and consumables retain existing semantics.
Forward migration does not imply backward compatibility: a current schema-16 save cannot
be opened by v0.3. Use copies of real save folders for development testing.

## Economy at higher levels

Source reward formulas remain unchanged. At source level 51, ordinary Gold is 51–153 per kill,
elites 102–306 and bosses 153–459. At Trial 15 source maximum 66, ranges are
66–198, 132–396 and 198–594. Scrap/Dust drop and salvage quantities are unchanged.
Historical pre-C3 measurements: for item levels 42/47/52/57, Rare sale values are 336/376/416/456 Gold; total Rare
+0→+5 enhancement costs are 4,050/4,500/4,950/5,400 Gold, always 30 Scrap + 3 Dust.
Legendary sale values are 672/752/832/912, with enhancement totals
5,400/6,000/6,600/7,200. Reroll costs retain their existing item/reroll-count formula;
Legendary services retain their existing material costs and power identities.
Current C3 enhancement pricing caps the definition-derived level factor at 1 for
Common and 40 for the other categories, including Sets. Rare/Legendary +0→+5
now costs 3,600/4,800 Gold at all these levels, with the same 30 Scrap + 3 Dust.
Sale values remain as measured above. See [current economy rules](ECONOMY.md).
All transactions still validate funds, materials, ownership, proximity and sequence,
and roll back on persistence failure. Level-1 Merchant buy/sell remains 30/2 Gold.

Health Potions still cost 15 Gold and heal 30% of maximum HP: at unmodified level
40 this is 170.4/119.1/102.9/131.7/148.5 HP in class order above. Gear modifies the
same maximum-based healing; stack five and cooldown 30 seconds remain. No zero-cost
or automatic high-level purchase path was introduced. The [F27 natural progression report](../releases/v0.4.0/FEATURE_F27_REPORT.md)
records automated 1→40 pacing, funding, failures and policy limits. Human pacing
and long-term service value still need observation; those receipts are not a
global retuning mandate.

## Trials 11–15 and historical schema-11 migration

All Trials require character level 20 and successful normal Tier 7 history, then
sequential completion of the preceding Trial. Recorded Trial 10 completions
immediately unlock 11; migration grants no completions. Entry commands, theme
choice, town return, failure and loot generation remain shared with old Trials.
New Trials use tier-7 geometry, up to three extra ordinary melee enemies, capped
70% promotion of ordinary placements, two elite modifiers and one fewer shrine.
There is no infinite scaling or additional difficulty mode.

| Trial | Additional access requirement | Ordinary/source monster levels | Ordinary items | Boss/chest items | Added health / damage | Boss extra health / damage |
| --- | --- | --- | --- | --- | --- | --- |
| 11 | Completed 10 | 56–58 | 55–59 | 57–59 | 88% / 44% | 44% / 22% |
| 12 | Completed 11 | 58–60 | 57–61 | 59–61 | 96% / 48% | 48% / 24% |
| 13 | Completed 12 | 60–62 | 59–63 | 61–63 | 104% / 52% | 52% / 26% |
| 14 | Completed 13 | 62–64 | 61–65 | 63–65 | 112% / 56% | 56% / 28% |
| 15 | Completed 14 | 64–66 | 63–67 | 65–67 | 120% / 60% | 60% / 30% |

Promoted ordinary elites retain their placement level; original room elites use
the upper endpoint. Source level also controls XP, Gold and item level ±1. Trial
health/damage percentages add in the existing shared stat system rather than
multiply each other. At Trial 15 ordinary health is 7.33–7.47× base and damage
4.285–4.355×; boss health/damage are 8.07×/4.655× before any unrelated effects.
Existing elite modifiers remain additional shared modifiers. Drop probabilities,
rarity weights, salvage and crafting rules are unchanged. Item-level 67 Rare
sale is 536 Gold; Legendary sale is 1,072. Historical pre-C3 +0→+5 enhancement
costs were 6,300/8,400 Gold plus 30 Scrap/3 Dust. Current C3 totals are
3,600/4,800 Gold with those same materials. No stronger affix than the existing level-40
tier is promised merely from the displayed item level.

Schema 10 restricted `dungeon_runs.challenge` to 0–10. The forward schema-11
migration replaces only that CHECK with 0–15, copying exact history values/IDs
inside the existing transaction. Historical migrations are unchanged. All owned
rolls, loadouts, balances, settings and script bytes retain their existing storage.
No transient entities or active dungeon resume are saved. Older applications
cannot open current schema 16. Balance remains provisional and human playtesting deferred.

## Attribute Points (F1)

Each level after level 1 adds one Attribute Point, separately from Skill Points.
Total earned is `max(level - 1, 0)`; available is earned minus validated
allocations. Existing characters start with zero allocations and their saved
level's budget. No XP is reconstructed and points are never granted on reload
or town return. Automatic class growth remains unchanged. See
[Builds](BUILDS.md#attribute-allocation-f1) for the exact class benefits, pure
preview, living-town restriction, free confirmed reset and provisional tuning.

## Knight (F8)

Knight began with four actives and three passives; F19 adds one of each, for
five actives/four passives. Two free starter grants remain. It uses the
existing rank 1–10 gates, four shared slots, allocation/Paragon rules and three
character-owned presets. See [the complete Knight contracts](CLASS_MECHANICS.md#knight-core-f8)
for exact rank values, directional eligibility, attribute benefits and lifecycle.

F23 Abyss Trial rules and completion XP policy: [Dungeon Mutators](DUNGEON_MUTATORS.md).
