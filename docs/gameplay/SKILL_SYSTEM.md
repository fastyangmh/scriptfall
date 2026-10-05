# Skill points, ranks and loadouts

Current version `0.4.0`, API 1.0, schema 16. The five established classes each have eight
actives; passive counts are 8/8/8/10/10 for Warrior/Ranger/Mage/Rogue/Martial Artist.
Summoner adds a bounded four-active/three-passive core with two free starter grants.
Summoner adds a bounded four-active/three-passive core with two free starter grants.
See the [complete roster](BUILDS.md) and [class mechanics](CLASS_MECHANICS.md).

The earned point budget is **2 × character level**, up to 80 at level 40.
Original class starter skills receive rank 1 free. Learning another active or
passive costs one point; ranks 2–5 cost one point. Ranks 6–10 cost 2/2/3/3/4 points at character levels 21/25/30/35/40. Level gates
still apply. The budget invariant is:

`unspent + sum(cumulative_rank_cost - free_starter_rank_one_cost) = 2 × level`

Exactly four slots, indexed 0–3 in Python and 1–4 in the UI, hold learned active
or passive IDs or remain empty. Only equipped passives contribute. Equipping
replaces the occupant and clears the skill's previous slot. Unequipping retains
learned ranks. Ordinary attack is available outside the slots, using the original
basic action at rank 1 when unequipped. Its learned rank applies when equipped;
explicit `cast()` requires an equipped active. Mage basic attack still costs Mana.

Build changes require a living character in town. Free respec restores starter
ranks/loadout and refunds earned points; swaps/respec retain cooldowns. Manual
and Python build operations submit the same validated commands. New actives are
not auto-equipped into old saves. Rank effects come from each definition's resolved
tables, including mechanical milestones; use current/next-rank views rather than
assuming every skill scales identically.

B with game focus opens Skills/Build. Up/Down selects a skill, Left/Right or 1–4
selects a slot, Enter learns/upgrades, E equips, U clears and R respecs. F6 with
programming focus pauses/resumes automation instead.

Python reads `skill_points`, `available_skills()`, `learned_skills()`,
`equipped_skills()`, `skill_slots()` and `skill_rank(id)`. Writes use
`learn_skill`, `upgrade_skill`, `equip_skill`, `unequip_skill`, `respec_skills`.
They take effect on a later tick; views are immutable detached facts. See the
[API reference](../../API_REFERENCE.md).

Schema 6 persists explicit points, sorted ranks and exactly four slots. Migration
from schema 5 supplies deterministic starter defaults while preserving previous
ownership/progression/settings. Transient combat mechanics resume reset in town.

Level-20/30/40 budgets, catalog saturation and representative loadout costs are
recorded in [progression rules](PROGRESSION.md). Four slots and rank 10 remain fixed.

Build inspection labels ranked nominal cost/cooldown as Base and current prepared
cost/new-cast cooldown as Now. Remaining is the already-started countdown; changing
attack speed or cooldown reduction does not restart it. Next-rank base facts remain separate from current-context effective cast previews and equipped-passive stat previews, including capped fields. The dungeon skill bar shows current
prepared cost or the existing countdown. Passives remain non-castable.

The immutable skill views retain nominal fields and add `effective_definition`,
`effective_resource_cost`, `effective_cooldown` and `preview_reason`. Preparation
uses current gear, equipped passives, Sets, Combo/Flow and active priming buffs.
Missing Combo/Flow produces no prepared value and an explicit reason. Damage facts
in Build are base multipliers; target status, isolation, critical hits, triggered
extra hits and post-hit refunds remain conditional and are not predicted DPS.

## F2 high ranks

Ranks 1–5 preserve their exact effects and prices. All skills cap at learned rank
10. The following gates apply in addition to the skill's own unlock level:

| New rank | Character level | Incremental points | Cumulative paid skill cost | Starter investment |
| --- | --- | --- | --- | --- |
| 6 | 21 | 2 | 7 | 6 |
| 7 | 25 | 2 | 9 | 8 |
| 8 | 30 | 3 | 12 | 11 |
| 9 | 35 | 3 | 15 | 14 |
| 10 | 40 | 4 | 19 | 18 |

A level gate permits purchase; it does not provide points. All learned skills,
including unequipped skills, consume the same budget. Reset refunds those actual
investments. Preset validation and active saves use the same costs and gates;
locked or over-budget recipes remain inspectable and never partially apply.
Schema remains 13: active ranks and recipes already store validated JSON integers,
so no database constraint or forward migration needs changing.

For each rank beyond five, damage and periodic-damage coefficients add 0.10 to
the original-base multiplier (1.5 at five to 2.0 at ten); duration and capped
resource restoration add 0.05 (1.5 to 1.75); resource cost and base cooldown
multipliers subtract 0.02 (0.85 to 0.75). Hit generators retain their existing
0.05-per-rank gain (1.20 to 1.45). Passive coefficients gain half an original
rank per high-rank purchase (5.0 to 7.5). These are explicit continuous steps;
rank-five hit, chain, Combo and area milestones do not grow further. Movement
range, fixed buff magnitude and global stat caps remain unchanged. Counter is
still one consumed defensive response, not invulnerability. High-rank Thousand
Hands refunds at most 75% of paid cost; low-rank behavior remains unchanged.

Every high-rank skill has a benefit in an eligible context: damage, shorter
cooldown, stronger passive, longer control/buff or more capped resource gain.
Caps, full resources and rounding can suppress gains in a particular build.
Views expose `next_rank_level`, `next_rank_cost`, `upgrade_reason`,
`next_effective_definition`, `next_effective_cooldown`, `next_effective_stats`
and `capped_stat_fields`. Passive stat previews apply only while equipped;
conditional hooks retain their documented trigger conditions. None previews
future target selection or refunds. The existing cooldown countdown stays separate.
Balance is provisional; initialized level-40 fixtures do not establish natural
progression or human acceptance.

## Knight (F8)

Knight adds four actives, three passives and two free starter grants. It uses the
existing rank 1–10 gates, four shared slots, allocation/Paragon rules and three
character-owned presets. See [the complete Knight contracts](CLASS_MECHANICS.md#knight-core-f8)
for exact rank values, directional eligibility, attribute benefits and lifecycle.

## Barbarian (F9)

Fury Strike and Heavy Swing are free learned/equipped level-one grants.
Ground Slam learns at three, Berserk at five; Thick Hide, Measured Fury and
Reckless Power use ordinary passive learning and slots. All use current rank
1–10 costs/gates and four shared slots. See
[the complete class contracts](CLASS_MECHANICS.md#barbarian-core-f9).

## Assassin (F10)

Four actives: Assassin Cut, Patient Mark, Precision Strike, Measured Step. Three
passives: Patient Focus, Energy Reserve, Light Footwork. Two legal free starter
grants; normal four shared slots, ranks 1–10, attributes, presets and Paragon.
See [the complete Energy/mark/build contract](CLASS_MECHANICS.md#assassin-core-f10).
Prepared marks are transient and cancel only after successful build persistence.
F11 provides dedicated Assassin Legendary powers; no dedicated Sets are added.
Native/frozen acceptance remains pending. See [F11 rules](CLASS_MECHANICS.md#f11-dedicated-legendary-mechanics).
