# MVP-7 implementation report

MVP-7 extends the existing command/simulation architecture with programmable
Legendary builds and a second content theme. MVP-8 is not started.

## 1. Test count and validation

Pre-edit baseline: **303 passed in 569.95 seconds**. The expanded suite contains
**387 tests**, all passing in **748.08 seconds**: all prior cases, five additional
example parameters, and 79 new build/content cases. A focused continued-save idle
controller check also passes, verifying the runner respects restored run counters.

Tests measure actual damage, cooldowns, critical frequency, regeneration, slows,
defense, equip/unequip/re-equip, combined and duplicate powers, eligibility,
weighted generation, theme connectivity/fog, elite behaviors, dodgeable ground
attacks, schema-3 migration/rollback, corrupt power rejection and public campaigns.
Catalog/schema/API signature and changed seeded-loot expectations were updated;
existing behavioral and exact persistence assertions remain.

Native **Cocoa** smoke passed for both themes, 120 frames each: I/B item/build
inspection, manual T theme selection and F entry, F5 public controller, fog,
palette and exactly one F8 paused step. Captures were inspected. This validates
real input/rendering, not extensive human balance/playtesting or a full graphical
boss fight. Compilation and whitespace checks also pass.

## 2. Files added

Four domain modules:

- `src/scriptfall/game/items/powers.py`
- `src/scriptfall/game/combat/legendary.py`
- `src/scriptfall/game/dungeon/themes.py`
- `src/scriptfall/game/monsters/elite.py`

Player-authored examples/helper:

- `scripts/build_strategy.py`
- `scripts/examples/09_whirlwind_build.py`
- `scripts/examples/10_crit_ranger.py`
- `scripts/examples/11_fire_mage.py`
- `scripts/examples/12_frost_mage.py`
- `scripts/examples/13_fire_loot_filter.py`

Tests/report/captures:

- `tests/test_builds.py`, `MVP7_REPORT.md`
- `docs/mvp7-ashen.png`, `docs/mvp7-infernal.png`
- `docs/mvp7-legendary.png`, `docs/mvp7-build-stats.png`

## 3. Files changed

Documentation: README, ARCHITECTURE, ROADMAP, SCRIPTING and generated API_REFERENCE.

Domain/application: `application.py`; game `classes.py`, `commands.py`,
`difficulty.py`, `equipment.py`, `models.py`, `simulation.py`, `skills.py`,
`stats.py`; combat `actions.py`, `damage.py`; dungeon `generation.py`,
`interactions.py`, `world.py`; items `affixes.py`, `generation.py`, `loot.py`,
`models.py`, `system.py`, `views.py`; monsters `ai.py`, `definitions.py`,
`spawning.py`.

Persistence: `mappers.py`, `migrations.py`, `models.py`, `repositories.py`.
Scripting: `api.py`, `reference.py`, `runner.py`.
UI: `app.py`, `input.py`, `items.py`, `world.py`.
Existing tests: dungeon, items, persistence, progression and scripting.

There are **44 modified files and 16 new repository files** relative to the
pre-existing staged MVP-6 tree. Earlier staging and `scripts/player.py` are retained.
No runtime rewrite, asset production, external service or commit was added.

## 4. Legendary architecture

Frozen definitions describe class/type/level/weight eligibility and a small typed
hook. Instances persist one nullable ID separately from four rolled affixes.
Views expose detached ID/name/description/class. Generation uses the injected loot
RNG, including UUID, rolls and weighted power; class-aware loot selects an eligible
base/power combination. Generation with the same initial state is reproducible.

Equipment.revision invalidates a cache of unique class-active powers. Only changed
equipment scans the nine equipped slots; ticks never scan ground/inventory items
for powers. Proximity checks inspect visible enemies only when Iron Fortress is
active. Successful casts produce ordinary damage requests, status modifiers or
bounded metadata changes; actual kills refund cooldown. Validation precedes costs
and triggers. Unequipping removes power-owned effects; duplicate IDs do not stack.

All damage shares critical/armor/resistance/death/XP/loot. Extra-hit events identify
their power in the existing generic damage event, without a new flood of event
types or recursive procs. Monster death is processed once even for multi-hit casts.
No item-name branch, general scripting hook bus or subjective item score exists.

## 5. Legendary power list

| ID / name | Class | Measurable effect |
| --- | --- | --- |
| whirlwind_echo / Echoing Blades | Warrior | One immediate 50% Whirlwind echo per surviving selected victim |
| blood_rush / Blood Rush | Warrior | Charge kill refunds 75% of remaining Charge cooldown |
| iron_fortress / Iron Fortress | Warrior | +35 armor with two visible enemies within 60 units |
| battle_cry / Battle Rhythm | Warrior | War Cry also grants +40% attack speed for 6s |
| splitting_arrows / Splitting Arrows | Ranger | Basic Shot hits one additional visible target within 40 units of its aim for 60% damage |
| endless_volley / Endless Volley | Ranger | Multishot hitting two targets grants +35% attack speed for 3s |
| shadow_step / Shadow Step | Ranger | Dash grants +30 percentage points crit chance for 3s |
| storm_of_arrows / Storm of Arrows | Ranger | Immediate second 50% Rain strike on surviving victims |
| twin_flame / Twin Flame | Mage | Immediate second 40% Fireball explosion with radius 24, versus primary radius 12 |
| frozen_heart / Frozen Heart | Mage | Nova slow: 25% speed for 3.5s; +20 armor/+25 cold resistance for 4s |
| arcane_momentum / Arcane Momentum | Mage | Teleport primes next damaging cast within 5s for +50% skill damage |
| chain_reaction / Chain Reaction | Mage | Chain Lightning gains one additional bounce: up to five targets |

Charge/War Cry/Dash/Rain/Teleport/Chain powers require item level 10; other powers
start at 1. Each class's powers allow its weapon/offhand types plus armor/accessories.
Off-class gear remains wearable under existing rules, but its class power is inactive.

## 6. Build examples and factual comparison

The four named build controllers share the public navigation/loot loop from
example 08. Equipment preference weights and power choices are in player code,
including explicit ring-slot comparison. Strategies inspect equipped powers,
print actual extra-hit facts, select skills/targets and can dodge visible hazards
using known paths and normal movement. `tank` and `arrows` style variants demonstrate
defensive Warrior and Multishot/Rain Ranger policies. Example 13 teaches fire filtering.

Controlled combat tests compare identical ordinary gear with/without its power:

| Build | Skill / key stats | Power | Demonstrated difference |
| --- | --- | --- | --- |
| Whirlwind Warrior | Whirlwind / physical, speed, resource | Echoing Blades | Additional 50% damage request per survivor; disappears on unequip, returns on re-equip |
| Crit Ranger | Basic Shot / crit, speed, Dexterity | Splitting Arrows | One additional 60% target hit; higher crit/speed equipment changes real crit frequency/cooldown |
| Fire Mage | Fireball / intelligence, fire, regen | Twin Flame | Additional 40% explosion with doubled radius; works deterministically with Arcane Momentum |
| Frost Mage | Frost Nova / cold, CDR, armor | Frozen Heart | Slow changes from 40%/2s to 25%/3.5s, with temporary defense; expires normally |

Public find → pickup → equip → detect → altered combat → clear scenarios start
from a valid, unequipped **level-10 SaveState**, seed 123, Ashen Catacombs Tier 3.
Only the test's normal-monster loot profile guarantees the target power; ordinary
generation still rolls affixes/values, and all gameplay uses public controllers.
Production does not guarantee a chosen power. There is no live private stat/HP
mutation in these full-dungeon scenarios.

| Controller | Tier | Ticks | Final HP | Final crit chance | Final attack speed | Result |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| Whirlwind | 3 | 7,825 | 314 | 0% | 1.0300 | Complete |
| Crit Ranger | 3 | 6,775 | 249 | 20.42% (base 15%) | 1.1227 (base 1) | Complete |
| Fire Mage | 3 | 7,735 | 200 | 5% | 1.1767 | Complete |
| Frost Mage | 3 | 7,339 | 195 | 5% | 1.1696 | Complete |

Ticks include exploration, interactions and loot, and final HP is restored on
town return. Classes/loot policies differ: this is evidence of functioning builds,
not a ranking or a fair DPS contest. Independent critical rolls can affect echoes.

## 7. New affixes and formulas

18 new definitions bring the catalog to **48**:

| IDs | Actual stat |
| --- | --- |
| cleaving, of_force | physical_damage |
| searing, of_embers | fire_damage |
| glacial, of_winter | cold_damage |
| focused | cooldown_reduction |
| of_renewal | resource_regeneration |
| flameward, of_flameward | fire_resistance |
| iceward, of_iceward | cold_resistance |
| relentless | attack_speed |
| keen | critical_chance |
| of_merciless_strikes | critical_damage |
| grounded | armor |
| of_pilgrimage | movement_speed |
| abundant | max_resource |

All new tiers use 1/10/20, with existing type/family filtering and strongest eligible
tier selection. No unsupported stat exists. Final derivation remains centralized.
Matching damage bonus fractions multiply by `1 + bonus`; fire/cold mitigation is
`100 / (100 + resistance)`. Physical armor retains its formula; lightning bypasses
these defenses. Resistances are ratings, without penetration/cap machinery.
Cooldowns use `base × (1-CDR) / attack_speed`, CDR limited to 75%. Final regeneration
is class base plus ordinary modifiers, in resource units/second.

## 8. Second theme

**Infernal Crypt**, ID `infernal_crypt`, unlocks at level 10. Ashen Catacombs remains
the default. Frozen DungeonTheme configures pool/boss, palette, display name and
decoration metadata. Both use the same seed/room/corridor/door/chest/shrine generator.
Geometry stays seed-only; themes change content and placeholder palette. There is
no second generator, theme-specific simulation branch or third theme.

![Ashen Catacombs native capture](docs/mvp7-ashen.png)
![Infernal Crypt native capture](docs/mvp7-infernal.png)

## 9. New normal monsters

- Imp: fragile fast melee, speed 45.
- Hellhound: melee attack speed 1.3, speed 36 and fire resistance.
- Cultist Pyromancer: fire range 95, maintains distance 64, fire resistance.
- Bone Knight: slow melee with armor 20 and stronger health/hits.
- Wraith: cold range 55, maintains distance 32, cold resistance and legal reposition.

The original five remain. All ten share Entity/CharacterStats/AI/damage/loot/XP.

## 10. Elite modifiers

Fast and Armored retain their original stat modifiers. Vampiric heals for 25% of
damage dealt through the healing helper. Fire Enchanted grants 30 fire resistance
and an additional 50% fire hit. Frozen grants 30 cold resistance and applies a
refreshable 65%-movement slow for 1.5s. Teleporting repositions on a four-second
simulation clock to a legal, unoccupied, line-clear nearby location.

One modifier appears normally; tiers 6–7 choose two distinct modifiers. All six
are mutually composable here; duplicate selections are excluded. A separate seeded
elite stream keeps selection reproducible without changing geometry/level RNG.

## 11. Second boss

**Ash Tyrant** uses ranged fire, maintains distance, repositions every six seconds,
and periodically marks the player's observed position for a radius-32 fire blast.
The warning lasts one simulation second and can be dodged; damage uses the shared
pipeline at 2× attack power. The first warning starts after three aggro seconds,
then the configured period is five seconds after the previous blast cycle.
It does not summon. Grave Warden retains its bounded Skeleton summons.
Both bosses share death → loot/XP → exit unlock and run history.

## 12. Difficulty and item levels

| Tier | Unlock | Monster levels | Item levels | Extra elite chance |
| --- | ---: | --- | --- | ---: |
| 6 | 18 | 29–31 | 28–32 | 70% |
| 7 | 20 | 34–36 | 33–37 | 80% |

Existing tiers 1–5 and their scaling remain. Character cap remains 20.
Minimum-30 third tiers of mighty/nimble/learned/reinforced/of_endurance/
of_discipline/of_celerity/of_guarding are now reachable; their old definitions
are unchanged. Boss rarity weights are centralized at 25 Magic / 55 Rare /
20 Legendary, versus normal weights 60/28/10/2. Desired powers remain random.

## 13. Persistence migration

Migration **4** adds nullable `item_instances.legendary_power_id` and
`dungeon_runs.theme`. SQLite cannot alter the old tier CHECK, so only dungeon_runs
is copied transactionally with a 1–7 constraint and every prior column/value.
Migrations 1–3 are unchanged. Static definitions/unlocks/final stats are not saved.

A genuinely populated schema-3 fixture preserves character identity, progression,
exact old Legendary rolls/equipment, preferences and waypoints. Its old Legendary
loads with no power, then a new powered item equips/saves/restores correctly.
Tier-7 Infernal history round-trips. An injected failure after the complete table
copy rolls back the item column, copied table and version byte-for-byte logically.
Missing/incompatible power IDs fail clearly without replacing data.

## 14. Public API and manual parity

- `item.legendary_power`: frozen ID/name/description/class_id, or None.
- `skill.damage_type`, `skill.tags`: actual immutable metadata.
- `world.available_dungeon_themes()`, `current_dungeon_theme()`.
- `world.enter_dungeon(seed=None, *, tier=1, theme='ashen_catacombs')`.
- `world.hazards()`: frozen visible position/radius/remaining/damage-type warnings.
- New final stats and objective ordinary-stat comparison through existing APIs.
- Generic damage event data includes nullable legendary_power_id; run events include theme.

API catalog/reference regenerated. Existing calls remain valid; lightweight API
version **1.0** is retained because there is no established minor-version policy.
Manual T/[ ]/F/click and Python entry submit identical validated EnterDungeon.
I/B exposes item details and final stats/powers. No gameplay mutation setter or
best-build/score API was added. Scripting runtime/editor budgets remain unchanged.

![Legendary inspection](docs/mvp7-legendary.png)
![Final stats and equipped powers](docs/mvp7-build-stats.png)

## 15. Deterministic validation

All three classes complete both themes at **7, 123, 12345**: nine existing public
Ashen runs start at level 1; nine new Infernal runs start from valid level-10 saves
to meet its normal lock and enter Tier 1. Population/content differs intentionally.

| Infernal seed | Warrior ticks | Ranger ticks | Mage ticks |
| --- | ---: | ---: | ---: |
| 7 | 7,795 | 4,921 | 5,731 |
| 123 | 7,069 | 6,661 | 7,267 |
| 12345 | 7,135 | 9,655 | 10,333 |

All finish alive and back in town after Ash Tyrant defeat. Infernal Mage replay
compares the complete result, final stats, XP, loot and text log. Original
Ashen/full progression replay and continued-save campaigns remain in the suite.
Both themes at tiers 1/6/7 replay layouts/population/connectivity across all three
seeds. Fixed power seeds reproduce power, UUID, affixes and values. Geometry,
population, level/elite, combat and loot streams remain explicitly owned.

## 16. Known limitations

Placeholder art and final balance remain. Echoes/second Rain hits are immediate,
not persistent pulses/projectiles. There are no reactive damage-taken proc chains,
general event scripting hooks, skill trees or formal subclasses. Theme selection
is transient and unlocks are derived. Saves restore safely in town, not an active
dungeon. Old Legendaries are intentionally powerless; there is no automatic retrofit.
`compare()` holds the current effect context and does not forecast power behavior.
Examples are illustrative player policies, not optimal or guaranteed for every seed.
Full endgame balance and sustained human ergonomics testing remain unclaimed.
Existing trusted-code runtime limitations still apply.

## 17. Exact launch and verification commands

```sh
.venv/bin/python -m scriptfall
.venv/bin/python -m scriptfall --new --class warrior --auto --script scripts/examples/09_whirlwind_build.py
.venv/bin/python -m scriptfall --new --class ranger --auto --script scripts/examples/10_crit_ranger.py
.venv/bin/python -m scriptfall --new --class mage --auto --script scripts/examples/11_fire_mage.py
.venv/bin/python -m scriptfall --new --class mage --auto --script scripts/examples/12_frost_mage.py
.venv/bin/python -m scriptfall --theme infernal_crypt
.venv/bin/python -m pytest
.venv/bin/python -m scriptfall.scripting.reference --write API_REFERENCE.md
```

Infernal requires a continued level-10+ character. `--theme` selects manual entry;
scripts choose their own theme through the public entry keyword. T cycles themes,
[ ] tiers, F enters; I/B inspects gear/stats. Build examples default to Ashen.
The headless runner's new host-only `starting_state` and `loot_profiles` options
restore validated saves/configuration for tests without privileged controller code.

## 18. What remains for MVP-8

MVP-8 is **not started**. Possible future work needs its own scope: balance and
human playtesting, editor ergonomics, character selection, or stronger runtime
isolation. No crafting, enchanting/rerolls, sockets/gems/sets, skill trees,
subclasses, Paragon, seasons, trading, multiplayer, quests, third theme, final
art/audio or LLM-controlled characters were implemented.
