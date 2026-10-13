# Skill points, ranks and loadouts

Warrior/Ranger/Mage have nine actives and nine passives;
Rogue/Martial Artist have nine actives and eleven
passives. Summoner/Knight/Barbarian/Assassin have five actives and four passives.
Each catalog includes an optional sequencing active/passive pair; starter grants remain free.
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

B with game focus opens **Skills** in the Character workspace. Up/Down selects a
skill; Left/Right or 1–4 selects a slot. Enter learns/upgrades, E equips and U clears.
R previews a respec; Enter confirms and Esc cancels. Every operation has a clickable
control. [ / ] cycles the seven Character sections; Tab/Shift+Tab changes focus.
Full details scroll with PageUp/PageDown or the wheel over their region. Opening
Character pauses simulation and Python; F6 in Programming instead pauses scripts.

Python reads `skill_points`, `available_skills()`, `learned_skills()`,
`equipped_skills()`, `skill_slots()` and `skill_rank(id)`. Writes use
`learn_skill`, `upgrade_skill`, `equip_skill`, `unequip_skill`, `respec_skills`.
These commands are queued, then validated and applied by a simulation tick or
paused management processing. Views are immutable detached facts. See the
[API reference](../../API_REFERENCE.md).

Saved builds persist validated learned ranks and exactly four slots. Loading
resumes in town with transient combat mechanics reset.

Earned budgets and rank-ten loadout costs are recorded in the
[progression rules](PROGRESSION.md#skill-point-budget). Four slots and rank 10 remain fixed.

Build inspection labels ranked nominal cost/cooldown as Base and current prepared
cost/new-cast cooldown as Now. Remaining is the already-started countdown; changing
attack speed or cooldown reduction does not restart it. Next-rank base facts remain separate from current-context effective cast previews and equipped-passive stat previews, including capped fields. The dungeon skill bar shows current
prepared cost or the existing countdown. Passives remain non-castable.

The immutable skill views retain nominal fields and add `effective_definition`,
`effective_resource_cost`, `effective_cooldown` and `preview_reason`. Preparation
uses current gear, equipped passives, Sets, Combo/Flow and active priming buffs.
Missing Combo/Flow or a required owned preparing Mark produces no prepared value and an explicit reason shared by Skills and the skill bar. Damage facts
in Build are base multipliers; target status, isolation, critical hits, triggered
extra hits and post-hit refunds remain conditional and are not predicted DPS.

## Rank progression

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
An equipped passive's next-rank stat preview uses the current base stats and all
modifier sources, not only the current displayed total. Changing a flat bonus
into a percentage bonus can leave today's total unchanged while changing the
next-rank result. Inspection refreshes that result without spending points,
changing vitals or mutating an earlier returned view.

## Universal Evade

All nine classes have Evade outside their four skill/passive slots. Press **C**
along held arrow movement or the last facing direction, or submit `player.evade("east")` / `player.evade((dx, dy))`.
Direction is explicit, finite and normalized; diagonal intent has the same distance.
Zero script directions reject without cost. Keyboard Evade does not depend on pointer position.
There is no target selection or automatic dodge policy.

Evade performs up to **40 world units** immediately using ordinary two-unit axis
collision sweeps. It slides along walls, stops at map boundaries, closed doors and
undiscovered tiles, and rejects fully blocked movement without consuming a charge.
Narrow passages use the existing three-unit actor clearance. It does not teleport,
pathfind, move minions or extend visibility. Only the existing discovery routine
runs at the resulting position. Its fixed displacement ignores speed/slow scaling;
status effects remain active afterward.

The pool starts at **2 charges**. Each accepted action consumes one; missing charges
restore **sequentially every 4 simulation seconds** from the first consumption.
Spending the second charge does not restart the first recharge. Haste, cooldown
reduction, attributes, Paragon, gear and presets do not alter or refill this state.
Town permits Evade and recharge. Successful and rejected map transitions, and training resets,
clear the active window; successful transitions preserve charges and recharge, like
ordinary skill cooldowns. Death, host shutdown and character switching clear the
window without refilling. Process load/restart creates a fresh full pool, following
non-persistent skill cooldowns. Active windows are never saved.
Stopping/pausing Python alone does not cancel a manually initiated action.

The defensive window is **[start, start + 0.20 seconds)**. Timer boundaries use the
existing simulation tolerance of 1e-9 seconds. Each tick advances old timers and
DoT first, drains explicit commands FIFO, then performs movement and enemy attack
resolution. Thus an accepted Evade precedes enemy hits on that tick, while a DoT
that already resolved cannot be undone. Hits at expiry land normally. Multiple
qualifying hits within one window can dodge without additional charge consumption.
The reposition finishes immediately; the remaining window continues at the new
position. Repeating Evade during an active window rejects without refreshing it.

Only authoritative direct hits from living, owned hostile enemies against the
living player qualify, including direct enemy specials and elemental hits. DoT,
persistent ground hazards, self/friendly/invalid sources, event HP costs and scripted
health changes do not qualify. Dodge resolves before damage calculation and RNG,
Counter consumption, Guard/Resolve, Berserk incoming modification and hit procs.
A dodged attack consumes the enemy's normal attack/recovery; it deals zero damage,
heals no attacker and applies no successful-hit slow, retaliation or resource proc.
One `evade_dodged` fact reports the outcome with a source ID only when currently
visible. No future attacks, trajectories or hidden sources become public.

Current casts/basic attacks commit immediately; there is no pending cast/channel
lock to interrupt or refund. Evade is legal during ordinary movement, Guard,
Berserk, Mark preparation and minion orders. It clears only player movement/pursuit;
later explicit movement/attack commands may resume normally, even in the same tick.
It changes no skill cooldown, cost or harmful effect. Dead-player attempts reject.
Evade is separate from Shield Guard and Measured Step; Counter remains armed on a
dodged hit, Mark and Berserk remain active, and Summoner minions keep their orders.

The bottom Evade card shows charges and recharge status; the sidebar holds
rejection/dodge feedback and the world shows a short active ring. Held/repeated keys do not retrigger; text
fields, modal panels and Programming Window focus own their keys. The immutable
`player.evade_state` exposes charge/window/distance/recharge/status facts without
incoming-attack prediction. Existing scripts behave identically without Evade input.


Encounter damage follows the same authoritative path. Grave Warden's
Phase-2 cleave is a qualifying physical direct hit (Evade/Guard/eligible Berserk).
Volatile and Arcane Zone are fire ground hazards (no Evade direct-hit avoidance,
no Shield Guard or Resolve, existing Berserk exclusion). Evade never cancels a
phase, deletes a hazard, interrupts recovery or grants class successful-hit hooks.
Warden protection halves already calculated incoming damage once, including
minion hits and DoT; it does not mutate base armor or run the damage RNG twice.
See [exact timings and geometry](MONSTERS.md).

## Sequencing and positioning

The nine sequencing actives unlock at level 8 and cost one point to learn. Their
passives use the level-one passive gate. Each uses ranks 1–10, the same
incremental costs and level gates, and the same four shared slots. Discrete hit,
chain and Combo milestones remain unchanged; sequencing skills add no rank-based target
counts. Continuous damage, cost, cooldown, duration and passive magnitudes use
the existing ranked resolver. Six conditional cost passives and applicable
Talents contribute to the same 50% percentage-discount ceiling as tag efficiency.
Spirit Discipline first subtracts its fixed Spirit amount, with a minimum cost
of 1 before percentage discounts; this fixed reduction does not consume the
percentage budget. Existing Set/Legendary cost rules retain their usual order.
Post-hit refunds stay outside previews.

`player.cast(id, ...)` remains the generic interface. `skill_ready(id)` uses the
observed effective cost and current mechanic rejection reason when the skill is
equipped. It does not predict range, visibility, target burn/poison, placement or
future procs. A ready Directed
Ward still requires living eligible owned summons. Prepared Dart readiness requires
an owned preparing Mark, while casting also validates its visible target.

Successful persisted build changes cancel sequencing temporary windows and minion wards;
failed persistence retains the prior build, vitals, cooldowns and effects. Saves
persist validated learned IDs/ranks and slots. These optional skills are learned
with the same point budget and never granted automatically.
See [the roster and contracts](BUILDS.md#sequencing-and-positioning) and
[point budgets](PROGRESSION.md#skill-point-budget).

The Build Skills catalog has a seven-row viewport. Arrows, the mouse wheel and
row clicks select a skill; scrolling stops at the first/last entry for the wheel.
Long row names use measured ellipsis while rank/type remain visible, and the
selected full name appears below the list. Selection alone never learns/equips a
skill. Exactly four slots remain shared by active and passive skills.

## Visibility and level notices

Skill range is theoretical. Enemy selections and hit candidates must be alive,
on discovered terrain and currently visible. Terrain maps limit perception to
112 units and require line of sight;
training without terrain has no perception cap. Direction casts may succeed
without hitting an unseen enemy; a position center and its visible victims remain
separate facts. Inspection never reveals hidden enemy IDs or positions.

Dash, Teleport, Reposition and Measured Step use the explicit position as their
movement destination, including when a visible enemy occupies that point. The
requested point receives the normal range, discovered-floor and clear-geometry
checks. Charge, Pressing Advance, Shadowstep and Dash Strike instead approach
their selected enemy with a 12-unit standoff; an enemy already within 12 units
requires no approach. Actor occupancy does not turn a position cast into an
enemy-targeted approach. These immediate skill displacements do not scale with
ordinary movement speed or slow multipliers. They retain the existing collision
sweeps, do not pass through walls or closed doors, and do not remove slow effects.
Normal walking remains subject to movement speed and slows. Costs, cooldowns,
range limits and post-cast passive triggers are unchanged.

Crossing a catalog skill's level requirement emits `skill_unlocked` once with
`skill_id` and `learned`. `learned=False` means available to purchase in Skills,
not automatically learned or equipped. Starter skills already owned instead show
Usable. Loading or repainting does not grant these notices again.
