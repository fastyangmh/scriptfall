# Character progression

Character level caps at **40**, skill rank at **10**, enhancement at **+5** and
Paragon at **20**. All nine classes fit active, passive and support gems on a 5×5 board. The four manual shortcuts can address a subset of those gems. Normal
dungeons have ten tiers and four [themes](DUNGEON_THEMES.md); Abyss Trials form
fifteen finite, sequential challenges.

## Character experience and growth

At level L below 40, the next level costs `100 + 40 × (L − 1)` XP. One award can
cross several thresholds. Reaching 40 sets normal XP to zero and passes only the
unused part of that award to Paragon; later eligible XP advances Paragon.

| Level | Cumulative XP from level 1 | Next-level XP |
| --- | ---: | ---: |
| 1 | 0 | 100 |
| 10 | 2,340 | 460 |
| 20 | 8,740 | 860 |
| 30 | 19,140 | 1,260 |
| 40 | 33,540 | 0 |

Automatic growth adds the following once per gained level, before ordinary
percentage modifiers and caps. It is separate from allocated Attribute Points.

| Class | Growth per level |
| --- | --- |
| Warrior | +12 maximum HP, +3 Strength, +1 armor |
| Ranger | +8 maximum HP, +3 Dexterity, +1 attack power |
| Mage | +7 maximum HP, +3 Intelligence, +4 maximum resource, +1 attack power |
| Rogue | +9 maximum HP, +3 Dexterity, +1 attack power |
| Martial Artist | +10 maximum HP, +3 Dexterity, +0.5 armor, +1 maximum resource |
| Summoner | +8 maximum HP, +3 Intelligence, +3 maximum resource, +1 attack power |
| Knight | +10 maximum HP, +3 Strength, +0.5 armor, +1 maximum resource |
| Barbarian | +10 maximum HP, +3 Strength, +0.5 armor, +1 maximum resource |
| Assassin | +9 maximum HP, +3 Dexterity, +1 attack power |

Derived stats combine class, growth, allocations, gear, equipped passives and
active effects. Level-up preserves current absolute HP/resource and clamps to
maxima; it does not heal, refill or preserve a percentage.

## Skill-point budget

Earned Skill Points equal **2 × level**, including two points at level one and
80 at level 40. Warrior/Ranger/Mage have four free rank-one starter grants;
Rogue/Martial Artist have six; Summoner/Knight/Barbarian/Assassin have two.
Other learning costs one point. Ranks 2–5 cost one each; ranks 6–10 cost
2/2/3/3/4 and require character levels 21/25/30/35/40, plus the skill's own gate.

`unspent + all learned investments after free starter discounts = 2 × level`

Unequipped ranks consume points. Four paid rank-ten skills cost 76 points; four
free starters at rank ten cost 72. These figures assume no other paid investments.
Having more learned skills never adds equipped slots. Free town respec restores
the starter configuration and refunds investments. See [skill ranks](SKILL_SYSTEM.md#rank-progression).

## Attribute Points and Talents

Each level after one earns one Attribute Point: `max(level − 1, 0)`, up to 39.
Every allocation adds +1 Strength, Dexterity or Intelligence, plus its class's
allocation-only effects. The primary attribute also contributes through the
normal +0.5 attack-power conversion. Inspect the full
[class benefit table](BUILDS.md#attribute-allocation) before confirming.

Talent Points arrive at levels **20/24/28/32/36/40**. Each class has two paths of
three nodes costing **1/1/2** points, with the prior node required. Six total
points cannot complete both paths. Talents change documented conditions of
existing skills; they add no skill slot or automatic attack. See
[Talent rules](../../SCRIPTING.md#class-talents).

B opens Skills; select Attributes or Talents directly in the Character workspace.
[ / ] cycles sections, Tab changes focus, Enter previews/confirms and R previews
a free reset. Mutations require a living character in town and a successful save.
Resets clear the chosen allocation system only, preserving earned points. Current
vitals only clamp to the resulting maxima; allocation and reset never refill.

## Paragon

Paragon unlocks at normal level 40. Eligible XP crossing the cap contributes its
unused remainder once; later eligible monster rewards and completion bonuses use
the same XP pipeline. Dummies grant none. Requirements for Paragon transitions
0→1 through 19→20 are `10,000 + 2,000 × current Paragon level`, totaling 580,000 XP.
At Paragon 20, progress becomes zero and additional eligible XP is discarded.
There is no hidden XP bank or reconstruction of previously discarded rewards.

Each Paragon level earns one point, for **20 total**. Every node caps at ten:

| Node | Flat bonus per point | Maximum investment |
| --- | --- | ---: |
| Maximum health | +10 HP | 10 |
| Armor | +1 armor | 10 |
| Maximum resource | +2 primary resource | 10 |
| Resource regeneration | +0.2 primary resource/second | 10 |

Select Paragon in Character to inspect and preview these final-stat changes.
Allocation/reset require a living level-40 character in town. Reset keeps earned
Paragon level/XP, and vitals never refill. Presets preserve current Paragon;
Paragon grants no extra normal levels, skills, attributes, slots or dungeon access.
See [Paragon observations and commands](../../SCRIPTING.md#paragon).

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

Guaranteed elite rooms remain, with two elite modifiers at tiers 6+. Tiers 8–10
add at most three ordinary melee monsters across distinct nonspecial rooms;
room limits rise from three to four. Extra elite chance stays at 80%. See the
[density and composition limits](MONSTERS.md#bounded-density-profiles).

At monster level M and normal tier T, health uses the existing additive multiplier
`1 + .07 × (M−1) + .12 × (T−1)`; damage uses
`1 + .035 × (M−1) + .08 × (T−1)`. Bosses use their existing boss base stats with
these multipliers; elites add their existing modifiers in the shared stat calculation.
XP is `round(base_XP × (1 + .1 × (M−1)) × (1 + .15 × (T−1)) × elite_factor)`;
elite_factor is 3 for elites and 1 otherwise, including bosses with their own base XP.

Elite and boss levels use the upper endpoint; chest levels use the same upper
endpoint. All four loot profiles share item-level variance ±1 (minimum 1).
Normal tiers collectively reach monster levels 1–51 and item levels 1–52,
with gaps between tier bands. [Abyss Trials](#abyss-trials) extend the overall
dungeon maximum to monster level 66 / item level 67.
Merchant equipment remains item level 1; training's loot profile remains 1–12,
and the permanent town dummy has no rewards. Legendary forging inherits the owned
item's level; reroll/replacement/enhancement do not raise item level. No service
adds a higher item source ceiling. Base required level is distinct from item level;
existing equipped gear stays usable.

## Affixes, rewards and services

At item level 40, eight advanced affixes can roll tier 4: mighty, nimble, learned,
reinforced, of_endurance, of_discipline, of_celerity and of_guarding. Tier 4 uses
four times the rank-one roll range; tier 3 uses three times. Other affixes retain
three tiers. Item-level-40+ drops and explicit rerolls qualify; no further affix
tier unlocks above 40. Owned items keep their exact rolls until an explicit service
changes them. Required equip level is distinct from item level.

At source level 51, ordinary Gold is 51–153 per kill, elites 102–306 and bosses
153–459. At Trial 15's source maximum of 66, the ranges are 66–198, 132–396 and
198–594. Higher-level item sale prices grow; enhancement pricing has a
category-dependent ceiling. For item-level-40+ Rare/Legendary gear, +0→+5 costs
3,600/4,800 Gold plus 30 Scrap and 3 Arcane Dust. See [economy rules](ECONOMY.md)
for quotes, materials and transaction validation.

Health Potions cost 15 Gold, stack to five and normally heal 30% of maximum HP
with a 30-second cooldown. Thin Vials reduces the fraction to 24% in that Trial.
Gear changes the same maximum-based amount; see [Potion rules](ECONOMY.md) and
[Dungeon Mutators](DUNGEON_MUTATORS.md).

## Abyss Trials

Trials require level 20 and a recorded normal Tier 7 completion. They unlock
sequentially: Trial N requires completion of N−1. Normal tiers 8–10 do not replace
Tier 7 history. Trial N uses tier-7 source levels plus `2 × N`: across Trials 1–15,
ordinary monster levels span 36–66 and room elite/boss/chest source levels 38–66.
With item variance ±1, their item-level envelopes are 35–67 and 37–67 respectively.
Trial 15 therefore reaches monster level 66 and item level 67. Promoted ordinary
elites keep placement levels; room elites, bosses and chests use the upper endpoint.

Only a completed return through the active exit counts toward Trial access.
R or `world.return_to_town()` ends the current run without completion, even after
defeating the boss; it retains earned XP/items/currencies but grants no completion
bonus or unlock. The same rule applies to normal Tier 7's Trial prerequisite.

Trial health/damage bonuses add through the shared stat system. They do not add
new affix tiers, increase character caps or create infinite scaling. Density,
shrines, deterministic mutators and completion reward rules are described in
[Monster encounters](MONSTERS.md) and [Dungeon Mutators](DUNGEON_MUTATORS.md).

## Existing characters and saves

Forward migration preserves saved levels, history, item IDs/rolls, learned ranks,
allocations, settings, script bytes and currencies. It grants no levels or Trial
completions and reconstructs no discarded XP. Available points are derived from
validated earned budgets, so loading or returning to town never grants them again.
Characters resume in town using the normal restoration policy. Transient enemies,
active dungeons, ordinary skill cooldowns and class effects are not resumed.
Health Potion quantity and its saved remaining cooldown are durable exceptions:
loading restores both, with no offline cooldown expiry; see [Potion rules](ECONOMY.md).
Older applications cannot read current saves. Test migrations on copies of complete
save folders.
