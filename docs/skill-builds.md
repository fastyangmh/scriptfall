# Skill builds — v0.2 Phase 1

Application version: `0.2.0.dev0` (PEP 440 prerelease); scripting API: **1.0**.
Level cap remains 20. No new classes, economy, equipment sets, enhancement,
monster expansion, cap changes, or detached editor.

Each class receives its four existing active skills at rank 1 for free. Their
existing level gates (1, 1, 6, 10) still apply to casting, upgrading and equipping.
Locked starter skills reserve their original slots for compatibility. They are
learned but unavailable until their level gate opens. Initial/migrated loadouts
preserve the four original active slots.

The earned skill-point budget is **2 × character level**: two points at level 1,
two more for every gained level, 40 at level 20. Learning a new passive costs one
point and grants rank 1. Upgrading a learned skill costs one point per rank.
Maximum rank is 5. Starter rank 1 costs no points. The invariant is:

`unspent + sum(rank - free_starter_rank) = 2 × level`

Skill definitions own rank tables. Current active damage multipliers by rank are
`1, 1.10, 1.20, 1.35, 1.50`; cost/cooldown factors are
`1, 1, 0.95, 0.90, 0.85`; buff/slow duration factors are
`1, 1.10, 1.20, 1.30, 1.50`. Per-definition tables may differ in future.
Range, area, chain count and movement distance remain unchanged this phase.
Passive flat/percentage contributions scale linearly with rank.

There are exactly four persistent slots, indexed **0–3** in Python and **1–4** in
the UI. Each slot is a learned skill ID or empty. Active and passive skills share
these slots with no ratio restriction. Equipping replaces the occupant; moving
an already-equipped skill clears its old slot. Unequipping never removes ranks.
Cooldowns remain when swapping or respeccing. Ordinary attack remains available
without occupying a skill slot, using the class's original basic action at rank 1
when unequipped (its learned rank applies only while equipped); an
explicit `cast()` still requires an equipped active skill. Mage ordinary attack
retains the original Fireball mana cost.

Build changes require a living character in town. Free respec refunds all earned
points, restores starter ranks/loadout and removes learned passives. There is no
gold cost. UI and Python queue the same immutable commands, and the simulation
checks class, level, points, learned state, ranks and slot limits before mutation.

Passives use the existing centralized stat modifier pipeline alongside growth,
equipment and timed effects. Only equipped passives contribute. They are never
cast and consume no cooldown or resources. Existing Legendary hooks receive the
rank-resolved active definition and existing stat modifiers; no parallel power
implementation is added.

| Class | Passive | Rank-1 effect |
| --- | --- | --- |
| Warrior | Battle Training | +0.05 physical damage modifier |
| Warrior | Iron Skin | +3 armor |
| Warrior | Rage Flow | +1 resource regeneration per second |
| Ranger | Keen Eye | +0.025 critical chance |
| Ranger | Volley Training | +0.05 physical damage modifier |
| Ranger | Fleet Foot | +3% movement speed |
| Mage | Burning Soul | +0.06 fire damage modifier |
| Mage | Frozen Heart | +0.06 cold damage modifier |
| Mage | Arcane Flow | +1 resource regeneration, +0.01 cooldown reduction |
| All | Endurance | +5 maximum health |

Volley Training currently affects all physical damage, including ordinary ranged
attacks; it is not an area-only hook. The shared Endurance passive allows four
passive builds without adding a fourth class-specific passive. Tags describe
physical/fire/cold/frost/lightning, melee/ranged, area/aoe, mobility/movement and
defensive facts. No subjective build or item scores are exposed.

Press **F6** to open the skill panel. Up/Down selects a skill, Left/Right or 1–4
selects a slot, Enter learns/upgrades, E equips/replaces, U clears a slot, and R
respecs. The panel shows current and next-rank effects, point count, categories
and all four slots. Build results/rejections appear in the normal log (L).

Python inspection: `player.skill_points`, `available_skills()`, `learned_skills()`,
`equipped_skills()`, `skill_slots()`, `skill_rank(id)`. `skills()` remains the
slot-ordered list of nonempty equipped skill views, including locked starters.
Each frozen SkillView contains rank, slot (or None), category, learned/equipped
flags, effective definition and next_rank (or None at maximum). Returned
collections, definitions and modifiers are immutable detached facts.

Commands: `learn_skill(id)`, `upgrade_skill(id)`, `equip_skill(id, slot)`,
`unequip_skill(slot)`, `respec_skills()`. These are asynchronous intentions:
inspect their results after the next simulation tick. `skill_ready()` is false
for passives. The existing script transaction commits build commands only after
a successful bounded script callback.

Schema 6 adds one nullable JSON build column to characters. Schema-5 migration
writes the deterministic starter ranks, four original slots and `2 × level`
points. It leaves every previous column/table untouched and retains the existing
pre-upgrade backup. Legacy detached SaveState fixtures with absent build fields
receive the same defaults. Normal application saves always store explicit
points, sorted ranks and exactly four slots. Loading validates point budget,
class membership, rank limits, unique equipped IDs and learned-slot ownership.
Scripts and settings follow their existing storage paths.

Training records damage, DPS, hits, crits, net resource spent per cast, casts with
equipped passive stat effects, and seconds with at least one status on the dummy.
Continuous stat passives have no proc event; `passive_casts` counts successful
casts while their effects are equipped, including ordinary attacks. Measurements
use fixed simulation time and never rank builds. The fixture command is:

```sh
PYTHONPATH=src:. .venv/bin/python tools/build_measurements.py
```

Six fixtures cover offensive/defensive Warrior, crit/multihit Ranger, fire/frost
Mage. Each uses ranks, mixed slots, deterministic equipment/affixes, one existing
Legendary power and a public Python strategy. Results and exact deterministic
replays are written to `docs/v020-build-measurements.json`. The single stationary
zero-armor dummy cannot measure mobility, multiple-target AoE, incoming damage,
or status efficacy against moving monsters.

## Phase 2 rosters

Rogue and Martial Artist extend this framework with six free rank-1 actives each
(first four equipped), seven learnable class passives plus Endurance, and ranks
1–5 throughout. Their mechanic state, conditional hooks, four-slot examples and
Legendary interactions are documented in [Phase 2 classes](phase2-classes.md).
The F6 catalog now scrolls; slot count and point economy are unchanged.
