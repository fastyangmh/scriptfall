# Skill points, ranks and loadouts

Current version `0.4.0.dev0`, API 1.0, schema 11. Five classes each have eight
actives; passive counts are 8/8/8/10/10 for Warrior/Ranger/Mage/Rogue/Martial Artist.
See the [complete roster](BUILDS.md) and [class mechanics](CLASS_MECHANICS.md).

The earned point budget is **2 × character level**, up to 80 at level 40.
Original class starter skills receive rank 1 free. Learning another active or
passive costs one point; each upgrade costs one point, up to rank 5. Level gates
still apply. The budget invariant is:

`unspent + sum(rank - free_starter_rank) = 2 × level`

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
recorded in [progression rules](PROGRESSION.md). Four slots and rank 5 remain fixed.
