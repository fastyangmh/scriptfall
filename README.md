# Scriptfall: Code Your Destiny

Scriptfall is an offline action RPG you can play manually or control with Python.
Choose a Warrior, Ranger, Mage, Rogue or Martial Artist, explore procedural dungeons, collect gear, and
edit your strategy while the game runs. Python submits the same actions as manual
controls; combat, cooldowns, movement and ownership follow the same rules.

```python
from scriptfall import player, world

def update():
    enemy = world.nearest_enemy()
    if enemy:
        player.attack(enemy)
```

## Play a release build

The initial public v0.1.0 platform is **macOS on Apple Silicon only**.
Stable version: **0.1.0**. MIT Scriptfall source and the separate LGPL source kit
accompany the binary; see [source delivery](LGPL_DISTRIBUTION.md) and
[rebuild instructions](RELINKING.md).
Windows is not supported in v0.1.0. No public download is configured yet.

Open `Scriptfall.app` from the release folder; packaged players do not need
Python, uv or a terminal. Start at the title, create a named character, and find
Learn to Play, Controls and Settings there or through the Escape pause menu.
F4 opens the separate Programming Window for the character strategy; Command/Ctrl+S saves it and F5 runs it.
[SCRIPTING.md](SCRIPTING.md) explains the programming loop.

Scriptfall's project code is licensed under the [MIT License](LICENSE),
Copyright (c) 2026 Austin Yang. Bundled dependencies retain their own licenses;
see [third-party notices](THIRD_PARTY_LICENSES.md).

Placeholder visuals/audio and trusted local Python limits remain. There are no
accounts, telemetry, uploads, internet requirements or automatic updates. See
[release notes](RELEASE_NOTES_0.1.0.md), [credits](CREDITS.md) and the
[human playtest checklist](PLAYTEST_CHECKLIST.md).

## Run the development version

Python 3.12+ and uv are development tools:

```sh
uv sync --locked --extra dev --extra build
.venv/bin/python -m scriptfall
.venv/bin/python -m pytest -q
```

Repository launches keep data under `saves/`. Explicit `--database` / `--script`
paths remain supported. `--new --class mage --auto` and `--play` are developer
shortcuts; ordinary launches show the title. `--training` is nonpersistent.
Use `--user-data /path` or `SCRIPTFALL_USER_DATA` to isolate runtime data.

## Build a standalone release

Build on an Apple Silicon macOS host using the locked environment:

```sh
.venv/bin/python tools/build_release.py --platform macos
```

Output: `dist/Scriptfall-macOS-0.1.0/Scriptfall.app`.
No Windows stable artifact is built or distributed for v0.1.0.

The direct-download distribution strategy uses an ad-hoc signature and is not
Apple-notarized. No valid signing identities are available on the preparation
host. A quarantined download may be blocked by Gatekeeper; after attempting
launch, macOS may offer Open Anyway under System Settings → Privacy & Security
if local policy permits. See [Apple's instructions](https://support.apple.com/en-us/102445).
Local packaged tests do not establish acceptance of a quarantined download.

## Saves, scripts and updates

Packaged runtime data lives outside the application, without version subfolders:

- macOS: `~/Library/Application Support/Scriptfall/`
- Future Windows development paths: `%LOCALAPPDATA%\Scriptfall\` (unsupported in v0.1.0).
- Linux development installs: platformdirs' XDG data location when explicitly used.

The directory contains `scriptfall.db`, `scripts/<character UUID>/player.py` and
bounded local `logs/`. Settings remain in SQLite and are shared across characters.
Items, XP, materials, Legendary unlocks and run/Trial history belong to individual
characters. Switching restores a fresh simulation in town; no encounter state leaks.

Existing repository saves stay in place. The active legacy `scripts/player.py` is
copied byte-for-byte once into the active character's script folder; its original
is retained. New characters get separate starters. Existing code is never replaced
by startup. For a legacy folder elsewhere, `--legacy-root /old/Scriptfall` imports
its `saves/scriptfall.db` by coherent SQLite copy, validates the copy, and retains
the source. An existing destination is never replaced. Explicit `--user-data`
launches only import when `--legacy-root` is supplied.

Before a schema upgrade, one coherent `.db.bak` safety backup is retained. Corrupt
or unsupported saves open recovery rather than resetting data. Full technical
errors are local. Normal quits and Return to Title save; a forced OS kill cannot
guarantee a final save. Autosaves cover ownership, level and dungeon boundaries.
Unsaved editor buffers require Ctrl+S. Replace the application to update; retain
its user-data directory. Back it up before an update or manual recovery operation.

## Play

- WASD / arrows move; release to stop.
- Left-click floor to move; left-click an enemy or press Space to pursue and attack.
- 1–4 cast the corresponding skill. Targeted skills aim at the nearest enemy;
  Whirlwind and Frost Nova affect the area around the player.
- Shift+1 casts Fireball at the cursor position; Shift+2 aims Multishot toward the
  cursor. Shift+2 for Mage explicitly selects self as Frost Nova's area center.
- E attempts to pick up the nearest ground item within 24 units. Clicking a nearby
  loot marker picks it up; clicking a distant marker moves toward it.
- I toggles the inventory/equipment panel. Up/Down scroll/select inventory items;
  mouse clicks select inventory rows or equipment slots. Enter equips, D drops an
  inventory item, U unequips the selected equipment slot. F1/F2 equip a selected
  ring explicitly into ring_1/ring_2. Combat and automation continue in the panel;
  movement keys are disabled while it is open. `--inventory` opens it on launch.
- F interacts with the nearest nearby world object; clicking an object interacts
  when nearby or moves toward it. Doors must be opened explicitly.
- F4 opens/focuses the Programming Window; F5 runs/reloads saved code; F6 pauses/resumes automation.
  F9 stops automation. `--auto` starts it on launch. F10 opens the API browser.
- Ctrl+S saves the script inside the editor, or the character outside it. L toggles
  the compact log. Backtick toggles console; F12 switches logs/events.
- F7 pauses/resumes simulation; F8 pauses and steps one tick.
- R restarts in town with the current build retained (training restarts its room);
  Escape opens the pause menu with Save, Return to Title and Quit.
- Held movement keys cancel pursuit and override scripted movement; scripts may
  still cast while moving. Disable scripts for fully manual play.

Start beside the town portal. Enter, explore connected rooms and corridors, open
doors and chests, use shrines, defeat elites and the theme's boss, then use the
unlocked exit. Town return restores health/resource and retains inventory and
equipment; ground loot and temporary effects are cleared at map transitions.
The example automation chooses the highest unlocked tier and completes up to three
runs per script load, then stops in town. Dungeon death returns to town with XP and
carried items retained, without an XP penalty. Training retains its original death
and restart behavior. A basic attack pursues and repeats the
class's first skill. An explicit cast rejects an out-of-range target rather than
moving. Both use the same skill, cost, damage and cooldown rules.

The resizable 960×540 window scales a 480×270 pixel canvas with nearest-neighbor
integer scaling and letterboxing. Coding uses a separate resizable OS window,
leaving the game canvas and viewport unchanged.
The HUD shows health/resource bars, skill icons/cooldowns/costs, status timers and XP.
F3 opens persisted audio/comfort settings; Tab toggles ground-loot labels.
`--scale 1|2|3`, `--fullscreen` and `--no-audio` are available.
In inventory, C compares current/candidate gear with factual final-stat deltas;
J/K selects ring_1/ring_2 for comparison. Click the game or editor to choose keyboard
focus. F4 opens/focuses the Programming Window; its Editor, Console, API and Events
tabs share the same script runtime. Escape or its close button hides it without
losing unsaved code or stopping Python. Gameplay continues while editing unless
explicitly paused; F7/F8 pause/step the simulation.
In town, `[` / `]` selects an unlocked tier; F or clicking the portal enters that
tier through the shared command queue. T cycles unlocked themes; Infernal Crypt
unlocks at level 10. Manual selection defaults to Tier 1 / Ashen Catacombs.
I opens equipment; B switches between item details and final stats/equipped powers.

## Classes and combat

| Class | Health | Resource / regen per second | Speed | Primary stat | Skills |
| --- | --- | --- | --- | --- | --- |
| Warrior | 100 | 60 Rage / 5 | 85 | Strength | Slash, Whirlwind, Charge, War Cry |
| Ranger | 85 | 80 Energy / 8 | 100 | Dexterity | Basic Shot, Multishot, Dash, Rain of Arrows |
| Mage | 70 | 100 Mana / 10 | 85 | Intelligence | Fireball, Frost Nova, Teleport, Chain Lightning |
| Rogue | 88 | 70 Energy / 9 | 108 | Dexterity | Quick Strike, Fan of Knives, Shadowstep, Finisher, Poison Blade, Poison Trap |
| Martial Artist | 105 | 60 Spirit / 0 | 103 | Dexterity | Jab, Roundhouse Kick, Dash Strike, Counter, Flurry, Spirit Burst |

Resources start full. Rage currently uses simple regeneration; hit-generated rage
is deferred. Class and skill definitions are immutable Python data tables.

| Skill ID | Cooldown | Cost | Range / shape | Damage |
| --- | --- | --- | --- | --- |
| slash | 0.6s | 0 | Single, 18 | 1× attack power, physical |
| whirlwind | 3s | 20 | Radius 45 around player | 1.5× attack power, physical |
| basic_shot | 0.6s | 0 | Single, 160 | 1× attack power, physical |
| multishot | 2s | 20 | Cone, 160; cosine threshold 0.75 | 0.8× attack power, physical |
| fireball | 0.6s | 5 | Target or position, 160; splash radius 12 | 1× attack power, fire |
| frost_nova | 4s | 25 | Radius 55 around player/self | 0.8× attack power, cold |

Damage remains instant and authoritative in simulation. MVP-8 projectiles are
visual-only effects of successful casts/damage, with no collision or damage callbacks. Frost Nova slows surviving
victims to 40% movement speed for two simulation seconds; reapplication refreshes
rather than stacks. Attack speed divides skill cooldowns. Physical damage is
multiplied by `100 / (100 + armor)`. Fire/cold use the same formula with their
resistance rating; lightning bypasses these defenses. Damage bonuses are fractions:
`damage *= 1 + physical_damage/fire_damage/cold_damage` for the matching type.
Critical hits multiply by critical damage, using the simulation-owned RNG.
Cooldowns use `base × (1 - cooldown_reduction) / attack_speed`; cooldown reduction
clamps to 75%. Resource regeneration is a final stat in units per second.

## Items, loot and equipment

The catalog contains 20 base items and 48 prefixes/suffixes. Definitions live in
Python content tables, separate from instances and rendering. Nine slots cover
helmet, chest, gloves, boots, weapon, offhand, amulet, ring_1 and ring_2.
All classes can equip any compatible item type; equipment does not change the
class's attack skill. Current bases require level 1; generated item level governs
affix eligibility; dungeon difficulty now controls the generated item level.
No additional character-level equipment requirement is imposed in this milestone.

| Rarity | Affixes | Development weight |
| --- | --- | --- |
| Common | 0 | 60 |
| Magic | 1–2 | 28 |
| Rare | 3–4 | 10 |
| Legendary | 4 | 2 |

The training skeleton table guarantees one development drop. Dungeon normal
monsters roll a 35% chance, elites 90%, bosses guarantee three drops and chests
generate two. Elite/boss tables increase rarity weights. These
values live in `game/items/loot.py`; they are development tuning, not fixed engine
probabilities. Boss rarity weights are 25 Magic / 55 Rare / 20 Legendary.
New Legendaries have four ordinary affixes plus one eligible weighted power;
class-aware loot chooses compatible power/base combinations. Power selection
uses the supplied loot RNG; IDs and affixes replay with the same initial state.
Old saved Legendaries retain four affixes and no power; loading never rerolls them.

Affixes are weighted choices without replacement by **family**: a Strength prefix
and Strength suffix cannot both roll on one item. Types and minimum levels filter
eligibility first. The strongest eligible tier wins: ordinary definitions use
levels 1/10/20; later definitions use 10/20/30. Integer ranges roll whole values;
fractional ranges retain four decimals. Names use the first selected prefix and
first selected suffix, while every rolled affix contributes modifiers.

Each generated instance stores a reproducible UUID, base definition ID, rarity,
item level, rolled affixes and modifiers. All rolls and IDs use the supplied RNG;
restarting an identical RNG sequence intentionally reproduces the same items/IDs.
Monster loot appears on the ground, never directly in inventory.

Inventory holds 30 individual instances. Equipped items occupy separate slots.
Equipping requires ownership in inventory and a compatible slot. Replacing gear
returns the old instance to inventory; the incoming item frees enough room even
when inventory starts full. Unequipping into a full inventory rejects safely.
Rings automatically fill ring_1, then ring_2; when both are occupied, specify a
slot to equip or compare. Drop applies to inventory items: unequip gear first.

Equipment base stats and affixes feed the existing centralized StatModifier
calculation. Recalculation preserves non-equipment modifiers, clamps current
health/resource, and never heals or refills them. Equipped powers use cached typed
cast/kill/proximity hooks and ordinary damage requests or refreshable effects.
Duplicate powers do not stack; class-specific powers activate only for that class.

## Programmable builds

Read `item.legendary_power.id/name/description/class_id`, `skill.damage_type/tags`
and `player.stats`. Choose gear and skills in your own Python policy. There is no
engine item score or recommended build. `compare()` calculates ordinary item stat
deltas in the current effect context; it does not predict power triggers.

| Example | Main skill / power | Policy |
| --- | --- | --- |
| `09_whirlwind_build.py` | Whirlwind / Echoing Blades | Physical damage, speed and resource; use `tank` for armor/Iron Fortress |
| `10_crit_ranger.py` | Basic Shot / Splitting Arrows | Crit and speed; use `arrows` for Multishot/Rain powers |
| `11_fire_mage.py` | Fireball / Twin Flame | Fire damage, intelligence and regeneration |
| `12_frost_mage.py` | Frost Nova / Frozen Heart | Cold damage, cooldown reduction and defense |
| `13_fire_loot_filter.py` | Item filtering | Pick up useful fire stats or Twin Flame; teaching fragment |

The four build controllers share example 08's public navigation/loot loop through
`scripts/build_strategy.py`. Their weights are editable player choices. Examples
are intentionally simple and do not promise victory with arbitrary gear/seeds.
See [MVP7_REPORT.md](MVP7_REPORT.md) for power effects and measured build comparisons.

```sh
.venv/bin/python -m scriptfall --new --class warrior --auto --script scripts/examples/09_whirlwind_build.py
.venv/bin/python -m scriptfall --new --class ranger --auto --script scripts/examples/10_crit_ranger.py
.venv/bin/python -m scriptfall --new --class mage --auto --script scripts/examples/11_fire_mage.py
.venv/bin/python -m scriptfall --new --class mage --auto --script scripts/examples/12_frost_mage.py
.venv/bin/python -m scriptfall --theme infernal_crypt  # Requires a continued level-10+ character; F enters.
```

Infernal Crypt adds Imp, Hellhound, Cultist Pyromancer, Bone Knight, Wraith and Ash
Tyrant. Its shared room/corridor generator uses warm infernal stone sprites and
different population. Ash Tyrant fires at range, repositions, and marks a ground
blast one second before damage. Move outside its circle to avoid it. Elites may be
Fast, Armored, Vampiric, Fire Enchanted, Frozen or Teleporting; tiers 6–7 combine
two distinct modifiers. Original tiers 1–2 retain Fast/Armored encounters.

## Playing Scriptfall with Python

![Editor, structured event console and paused simulation](docs/mvp6-programming.png)

Open **F4** (or launch with `--editor --console`), edit your character's `player.py`,
**Ctrl+S** save, **F5** run/reload, **F6** pause/resume. External-file changes also
reload while Running. State, tick, last execution, queued commands, stdout and
tracebacks appear in programming panels. **F10** browses live API signatures,
return types and examples. Read [SCRIPTING.md](SCRIPTING.md) for the six-lesson
tutorial, controls, parity inventory and event semantics, and
[API_REFERENCE.md](API_REFERENCE.md) for the generated reference.

A missing script receives a minimal basic-combat starter; new characters never
overwrite existing code. F11 offers opt-in templates in the editor buffer. The
existing repository script is preserved; `scripts/examples/01_basic_combat.py`
through `08_full_bot.py` and Warrior/Ranger/Mage build examples are educational
strategies. The complete example uses only public APIs and works with all classes. It
enters the dungeon, fights, collects loot, equips conservative upgrades, opens
doors/chests, uses shrines, explores, defeats the boss and returns to town. It checks inventory capacity and waits
for commands to take effect before issuing dependent actions. Use
`--script path/to/file.py` for another trusted local script.

```python
from scriptfall import player, world

def update():
    enemy = world.nearest_enemy()
    if enemy:
        player.attack(enemy)  # Pursues and repeats the class's primary skill.
```

Existing API: `player.move_to(x,y)`, `move("north"|"south"|"east"|"west")`,
`stop()`, `attack(enemy_or_id)`, `hp`, `max_hp`, `hp_percent`, `position`;
`world.enemies()`, `nearest_enemy()`, `current_map()`.

MVP-1 API: `player.class_name`, `resource_name`, `resource`, `max_resource`,
`skills()`, `cast(skill_id, target=None, *, position=None, direction=None,
target_self=False)`, `skill_ready(skill_id)`, `cooldown(skill_id)`;
`world.enemies_in_range(radius)`.

```python
player.cast('fireball', enemy)
player.cast('fireball', position=(150, 100))
player.cast('multishot', direction=(1, 0))
player.cast('frost_nova')
player.cast('frost_nova', target_self=True)
```

Only learned skills may be cast. Supply at most one target selector. Skills and
enemies are frozen views; `skills()` returns a tuple of SkillViews containing
`id`, `name`, frozen `definition`, `remaining_cooldown`, `unlocked`, `unlock_level`,
`cooldown` and `resource_cost`. Locked skills remain visible. `skill_ready()` checks learned
unlock state, life, cooldown and resource, not range or target validity. Unknown skills
return false for readiness; `cooldown()` raises ValueError for unknown skills.
Rejected casts appear in the log without spending resource or starting cooldown.

MVP-2 API:

```python
world.items()                  # Tuple of ground ItemViews.
world.nearest_item()           # ItemView or None.
player.inventory()             # Tuple of inventory ItemViews.
player.equipment()             # Read-only map: EquipmentSlot -> ItemView or None.
player.pickup(item)            # Also accepts item UUID string.
player.drop(item)
player.equip(item, slot=None)
player.unequip('weapon')
player.compare(item, slot=None)  # Read-only map of changed FINAL character stats.
```

`player.stats` is frozen derived Stats; `pickup_range` and `inventory_capacity`
help automation respect action rules. `EquipmentSlot` is exported from scriptfall.
Every action queues a command; reads still show the old state until simulation
consumes it. Invalid actions are logged and leave ownership/equipment intact.

Item views expose `id`, `base_id`, `name`, `base_name`, `rarity`, `item_level`,
`item_type`, `slot`, `affixes`, `base_stats`, `modifiers`, `stats`, `position` and
`ground_id` and `legendary_power`. `id` is the item UUID used by commands; `ground_id` is a separate
world entity number. Position/ground_id are None outside the ground. Affixes and
modifier tuples are deeply immutable. `stats` aggregates item bonuses into a
read-only map; percentage modifiers have separate `_percent` keys, represented
as fractions (0.05 = 5%). Critical chance/damage are also fractional values.

Comparison uses the same stat formula as actual equipment. For a Warrior, a
+8 attack power / +10 Strength sword yields `{'attack_power': 13, 'strength': 10}`
against an empty weapon slot. It includes negative differences and no subjective
score. Unknown/stale IDs and incompatible slots raise ValueError. Supplied views
are resolved by ID against the latest snapshot rather than trusting their data.
The example script's own policy accepts positive differences with no negatives;
players can write strategies that trade stats or prioritize their class.

Scripts run at 10 Hz; commands are consumed by the fixed 60 Hz simulation.
`from scriptfall import events` gives frozen structured gameplay facts; consume
`events.after(last_id)` to avoid duplicate same-tick events. `print()` appears as
`[Python]` in the console. Errors include normal file/line tracebacks and suspend
the revision without stopping gameplay. A bad reload retains the healthy module
for explicit F6 resume; fixing disk code allows recovery.

**Player scripts are trusted local Python code, not a security sandbox.** They
retain normal file/import permissions. A 20,000-Python-line/100 ms execution budget
protects ordinary infinite loops; POSIX timers also interrupt sleeps. Output,
commands and source size are bounded, and failed executions discard their command
batches. Native calls/background threads are not isolated; see the precise
limitations in [SCRIPTING.md](SCRIPTING.md). Facades expose immutable facts and
ordinary commands, not mutable entities/database sessions or engine-defined strategy.

## Dungeon API and discovery

```python
world.current_map()             # Human-readable map name.
world.in_town(); world.in_dungeon()
world.doors(); world.chests(); world.shrines()  # Frozen ObjectView tuples.
world.entrance(); world.exit()   # ObjectView or None.
world.exit_available(); world.exploration_complete()
world.completed_runs            # Completed-run count.
world.is_walkable(x, y); world.is_visible(x, y)
world.can_interact(door)
world.path_to(x, y)              # Known-tile waypoint tuple; () if unreachable.
world.enter_dungeon(seed=123, tier=2); world.exit_dungeon()
player.interact(door)            # ObjectView or ID; queued, never direct mutation.
player.explore()
player.interaction_range        # 26 world units.
```

Entry requires proximity to the town portal. Exit requires a defeated boss and
proximity to the active exit. Doors never open automatically: approach a closed
door and interact. Navigation respects walls, doors and movement speed. Exploration
chooses a deterministic reachable discovery frontier or door approach and stops
when visible enemies appear; scripts decide whether to fight or open doors.
`exploration_complete()` means no reachable frontier or door approach remains.

Dungeon discovery uses a 112-unit perception radius with wall/door line of sight.
Unknown tiles are hidden; static objects and ground loot remain queryable once
discovered, while enemies require current visibility. Boss/exit locations are
hidden until discovered. API paths use known tiles only; a closed-door destination
resolves to a reachable adjacent tile. The minimap follows the same discovery rule.
Healing shrines restore health once; power shrines grant +10 attack power for 12
simulation seconds through the centralized stat/effect system.

## Verification

```sh
.venv/bin/python -m pytest
SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy .venv/bin/python -m scriptfall --database /tmp/scriptfall-smoke.db --auto --frames 12
```

Deterministic full public-script dungeon runs (no pygame):

```sh
.venv/bin/python -m scriptfall.scripting.runner --class warrior --seed 123
.venv/bin/python -m scriptfall.scripting.runner --class ranger --seed 123
.venv/bin/python -m scriptfall.scripting.runner --class mage --seed 123
.venv/bin/python -m pytest tests/test_dungeon.py
```

The pre-MVP-8 baseline passed **387 tests**. **431 tests now pass**. MVP-8 adds presentation, focus,
settings/audio and read-only renderer contracts. See [MVP8_REPORT.md](MVP8_REPORT.md)
for final test counts, native graphical campaigns and measured rendering costs.
[MVP7_REPORT.md](MVP7_REPORT.md) records build/content validation, and the
historical [MVP-6 report](MVP6_REPORT.md) for programming-workflow results.
Gameplay regressions cover seeded geometry/population,
connectivity, collision, doors, deterministic A*, discovery, immutable APIs,
interactions, AI, elites, summons, chest loot and shrine expiration. Nine full
public-script runs cover every class at seeds **7, 123 and 12345**, including door,
chest, shrine, pickup/equip, both elites, boss unlock and town return. Replay checks
compare complete results, final stats and event logs. Pygame input/render checks cover the editor, save/reload, API browser and exact
simulation pause/step. Human ergonomics/balance playtesting remains useful.

Persistence tests add exact item/affix/ID round trips, sparse inventory positions,
both ring slots, recalculated stats, settings, migrations, foreign keys, transaction
rollback, corrupted content handling, safe town reload and a full public-script
dungeon → save → destroy runtime → load → next dungeon scenario.

The MVP-2 Legendary audit confirmed **four affixes**, all exposed by ItemView,
with distinct families and deterministic seed replay. The earlier abbreviated
report was not a generation defect; the complete seed-12345 example is below.

Run the loot flow alone with
`.venv/bin/python -m pytest tests/test_items.py -k 'example_kills or script_equips'`.
The deterministic generation example used seed 12345 at item level 12:

| Rarity | Generated name | Example bonuses |
| --- | --- | --- |
| Common | Iron Sword | +8 attack power |
| Magic | Vital Short Bow of Force | +7 attack power, +23 max health, +23.18% physical damage |
| Rare | Resolute Oak Staff of Intelligence | +7 attack power, +11 intelligence, +20 max resource, +5.91% crit chance, +11.53% attack speed |
| Legendary | Stalwart Copper Ring | +5 max health, +7 armor, +6 strength, +8 dexterity, +9.42% attack speed; Echoing Blades |

## Local saves

Repository launches use **`saves/scriptfall.db`**; packaged applications use the
platform user-data directory described above.
Directories are created automatically. SQLAlchemy 2.x maps detached save data;
gameplay entities and scripts receive no database/session objects.

```sh
.venv/bin/python -m scriptfall --database /tmp/scriptfall-test.db --new --class warrior
.venv/bin/python -m scriptfall --database /tmp/scriptfall-test.db
.venv/bin/python -m scriptfall --no-auto --log  # Override saved preferences.
```

Passing a different `--class` while continuing reports an error; use `--new` to
create and activate another character without overwriting the previous character.
Use Characters on the title screen to select a persisted character. Separate
`--database` paths remain useful for isolated development scenarios.

Autosave runs at tick boundaries after inventory/equipment changes, dungeon entry,
boss defeat, level-up, death recovery and town return. Preference changes, Ctrl+S, restart and clean shutdown
also save; idle frames/ticks do not write the database. Related rows and preferences
commit in one transaction. Failed saves log `[Save] Failed` and leave the previous
committed save intact; Ctrl+S can retry. Startup load errors open recovery without
discarding the save. Schema upgrades have a retained backup and remain transactional;
unsupported/unversioned databases are refused rather than recreated.

Saved state includes identity/class/timestamps, exact item UUIDs and affix rolls,
inventory indices (including gaps), equipment slots, settings, town waypoint,
dungeon history, entry/completion counters and level/current XP. Item display/modifier data and final
stats are rebuilt from current definitions, with compatibility validation. No item
is regenerated from RNG during loading. The UI/API still show occupied inventory
items in position order; empty positions remain explicit in the domain/save data.

**Every load begins in town with full health/resource.** Mid-dungeon saves retain
the carried build but abandon the encounter. Ground loot, opened doors, monster HP,
AI, fog, cooldowns, command queues and temporary buffs are not restored. Incomplete
history records remain incomplete. The sample script runs up to three successful dungeons per load, choosing tiers
using public progression facts. No crash/forced-kill shutdown save is
guaranteed; prior autosaves remain available.

Optional SQL inspection (the sqlite CLI is not a runtime dependency):

```sh
sqlite3 saves/scriptfall.db '.tables'
sqlite3 saves/scriptfall.db '.schema'
sqlite3 saves/scriptfall.db 'SELECT id, class_id, entered_runs, completed_runs FROM characters;'
sqlite3 saves/scriptfall.db 'SELECT seed, boss_defeated, returned_to_town FROM dungeon_runs;'
```

## Character and difficulty progression

Characters start at level 1 / XP 0, capped at 20. XP to the next level is
`100 + 40 × (level - 1)`, centralized in `game/progression.py`. Rewards are integer,
deterministic and processed once per monster death. Multiple level-ups are supported;
at level 20 further XP is discarded and current XP is zero. Level growth recalculates
from base stats through the existing stat system, alongside equipment and effects;
it does not heal/refill current vitals. Returning to town does.

| Class | Growth per level | Initial skills (level 1) | Level 6 | Level 10 |
| --- | --- | --- | --- | --- |
| Warrior | +12 health, +3 strength, +1 armor | Slash, Whirlwind | Charge | War Cry |
| Ranger | +8 health, +3 dexterity, +1 attack power | Basic Shot, Multishot | Dash | Rain of Arrows |
| Mage | +7 health, +3 intelligence, +4 resource, +1 attack power | Fireball, Frost Nova | Teleport | Chain Lightning |

Both original skills stay available at level 1 for compatibility. Charge attacks
and closes distance (80 range, 5s cooldown, 15 Rage, 1.8× damage). Dash moves up to
70 units (4s, 10 Energy); Teleport up to 80 (5s, 15 Mana). All movement skills
validate discovered destination/line of sight and sweep collision; none bypass
walls or closed doors. Position skills use cursor aim manually. War Cry grants
+20% attack power and +10 armor for 6s (10s cooldown, 20 Rage); it refreshes rather
than stacks. Rain of Arrows is a position attack with radius 48 (160 range, 6s,
25 Energy, 1.8× damage). Chain Lightning hits an initial target and at most three
additional nearby targets, with deterministic 50-unit links (160 range, 5s,
20 Mana, 1.5× lightning damage per hit). Damage uses the shared executor.

| Level | XP to next | New skills | Highest tier |
| --- | --- | --- | --- |
| 1 | 100 | Two original skills/class | 1 |
| 4 | 220 | — | 2 |
| 6 | 300 | Charge / Dash / Teleport | 2 |
| 8 | 380 | — | 3 |
| 10 | 460 | War Cry / Rain of Arrows / Chain Lightning | 3 |
| 12 | 540 | — | 4 |
| 16 | 700 | — | 5 |
| 18 | 780 | — | 6 |
| 20 | Cap | — | 7 |

| Dungeon tier | Required level | Monster levels | Item levels | Additional elite chance per room |
| --- | --- | --- | --- | --- |
| 1 | 1 | 1–3 | 1–4 | 0% |
| 2 | 4 | 9–11 | 8–12 | 15% |
| 3 | 8 | 14–16 | 13–17 | 30% |
| 4 | 12 | 19–21 | 18–22 | 45% |
| 5 | 16 | 24–26 | 23–27 | 60% |
| 6 | 18 | 29–31 | 28–32 | 70% |
| 7 | 20 | 34–36 | 33–37 | 80% |

Every dungeon retains its two guaranteed elite encounters; additional encounters
use the configured chance. Normal monsters and summons use the same scaling as
bosses: health multiplier `1 + .07 × (monster_level - 1) + .12 × (tier - 1)`;
damage multiplier `1 + .035 × (monster_level - 1) + .08 × (tier - 1)`. Fast/Armored
modifiers still flow through normal stats. XP starts at 20 per normal definition,
60 for a level-1 elite and 200 for the boss, then scales by
`(1 + .1 × (monster_level - 1)) × (1 + .15 × (tier - 1))`, rounded to an integer.
Loot uses monster level ±1 (minimum 1); chest levels use the tier's upper monster
level. Existing rarity/drop weights and affix eligibility remain authoritative.
Ordinary affix tiers at item levels 10/20 now become reachable naturally; advanced
tier-3 affixes requiring item level 30 are reachable in tiers 6–7. The level cap
remains 20; no affix eligibility or existing tier range was silently changed.

```python
player.level; player.xp
player.xp_to_next_level; player.progress_to_next_level
player.skills()                 # All class skills, including locked views.
player.unlocked_skills()         # Only usable skills.
world.available_dungeon_tiers()  # Immutable tuple; derived from level.
world.current_dungeon_tier()     # None in town.
world.enter_dungeon(tier=2)      # Queued; validates unlock/proximity.
world.available_dungeon_themes() # IDs; Infernal Crypt at level 10.
world.current_dungeon_theme()    # None outside a dungeon.
world.enter_dungeon(tier=3, theme='infernal_crypt')
```

These APIs expose facts, not XP/level setters or item scores. The example chooses
a conservative equipment policy and the highest unlocked tier itself. Training
keeps the two original skills and does not grant dungeon XP.

Schema version 3 adds character level/experience and tier/start/completion-level/
failure history fields. Existing MVP-4 characters migrate to level 1 / XP 0 with
all item IDs, rolls and equipment retained. Skills and tier access are derived,
never separately persisted. XP is saved with ordinary save boundaries and on
level-up, rather than on every kill. Failed runs keep progression and carried gear.
Schema 4 adds nullable owned-item power IDs and run theme, transactionally widens
the history tier CHECK to 1–7, and retains every existing character/item/affix and
ownership row. Definitions and unlock rules are never saved as duplicate data.

Deterministic progression checks:

```sh
.venv/bin/python -m scriptfall.scripting.runner --class warrior --seed 123 --runs 3 --ticks 45000
.venv/bin/python -m scriptfall.scripting.runner --class ranger --seed 123 --runs 3 --ticks 45000
.venv/bin/python -m scriptfall.scripting.runner --class mage --seed 123 --runs 3 --ticks 45000
.venv/bin/python -m pytest tests/test_progression.py
```

## Scope

MVP-0 through MVP-8 are implemented. There are two themes, a level-20 cap,
instant skills/AI, Legendary builds, original pixel placeholders and synthesized audio. Final balance and
sustained human playtesting remain. There are no skill trees/points, subclasses,
equipment attribute gates, vendors, crafting, quests or online systems.
Character selection UI and full active-dungeon saving
remain future work. See [ARCHITECTURE.md](ARCHITECTURE.md) and [ROADMAP.md](ROADMAP.md).

## MVP-8 presentation and visual checks

Read [ART_DIRECTION.md](ART_DIRECTION.md) for palette, sprite/animation conventions,
logical resolutions, asset layout and VFX rules. Animation, VFX, camera and floating
text consume detached snapshots/events and never mutate gameplay. They freeze on
simulation pause and advance when stepping. All projectiles are visual-only.

```sh
.venv/bin/python -m scriptfall --scale 2
.venv/bin/python -m scriptfall --editor --console --scale 2
.venv/bin/python -m scriptfall --no-audio
.venv/bin/python -m scriptfall --fullscreen
.venv/bin/python tools/visual_smoke.py --output /private/tmp/scriptfall-mvp8-smoke
SDL_VIDEODRIVER=dummy .venv/bin/python tools/presentation_bench.py
.venv/bin/python tools/generate_assets.py
```

The native smoke tool uses isolated temporary saves and public controllers. It
covers all three classes in both themes, boss abilities, gear comparisons, coding
focus/save/run, settings persistence and exactly one paused step. It accelerates
simulation to 15 normal fixed ticks per drawn frame for reproducible checking;
ordinary gameplay remains 60 Hz. The six runs are automated native-display
validation, not a claim of sustained human playtesting or final art/audio quality.

![MVP-8 Mage combat](docs/mvp8-combat.png)
![MVP-8 Infernal boss warning](docs/mvp8-infernal-boss.png)
![MVP-8 programming layout](docs/mvp8-programming.png)

## MVP-9 loot chase and finite endgame

In town, **G** opens the Forge. **S/R/P** selects Salvage / Reroll / Powers;
Up/Down selects carried gear, **A** changes the reroll affix slot, Left/Right
selects a candidate or power. **Enter** previews and a second Enter confirms;
Escape cancels. Click tabs/items, the current-affix row, choices or bottom
confirmation/cancel area for mouse control. Unequip gear before crafting.
The Forge shows factual costs, materials and all ten challenge completion states.
Inventory marks the rerolled affix `[R]`; crafting never changes definitions.

| Salvaged rarity | Scrap | Arcane Dust | Legendary Essence |
| --- | ---: | ---: | ---: |
| Common | 1 | 0 | 0 |
| Magic | 2 | 0 | 0 |
| Rare | 2 | 1 | 0 |
| Legendary | 0 | 2 | 1 |

Legendary salvage also extracts its power into the character library; duplicate
extraction grants the same materials without another library entry. Applying an
unlocked eligible power to a carried Legendary costs one essence and replaces
only its power. Rerolls present up to three legal same-kind candidates, preserve
other affixes, and lock the chosen slot after the first commit. Scrap costs
`2 × (1 + reroll_count)`; Rare/Legendary also cost `1 + reroll_count` dust.
Previews are stable through reload, and stale committed previews reject safely.

Complete normal Tier 7 at character level 20 to unlock **Abyss Trial 1**.
Each successful return unlocks the next trial, through 10. **N** switches between
normal/trial selection, **[ / ]** chooses level, **T** chooses theme, **F** or
clicking the portal enters. Existing death-to-town behavior retains XP and gear.
The ceiling is character 20 / normal tier 7 / challenge 10 / monster 56 / item 57.

**Y** starts/resets a town Training Dummy test. Attack/cast normally for ten
simulation seconds; the town display reports damage, hits, criticals, duration
and measured DPS. This is one test window, not a build rating. The reusable
`scripts/loot_filter.py` and examples 14–18 demonstrate explicit player policies.

```sh
.venv/bin/python -m scriptfall
.venv/bin/python -m scriptfall --auto --script scripts/examples/17_challenge_runner.py
.venv/bin/python -m scriptfall --auto --script scripts/examples/18_training.py
.venv/bin/python tools/balance_report.py --campaigns --salvage --output /private/tmp/scriptfall-balance.json
.venv/bin/python tools/forge_smoke.py --output /private/tmp/scriptfall-forge
.venv/bin/python tools/visual_smoke.py --output /private/tmp/scriptfall-native
.venv/bin/python -m pytest -q
.venv/bin/python -m scriptfall.scripting.reference --write API_REFERENCE.md
```

The balance tool uses isolated declared level-20/generated-gear fixtures;
`--salvage` explicitly destroys their carried loot through ordinary commands to
measure material income. It never changes the user's save. See
[MVP9_REPORT.md](MVP9_REPORT.md) for architecture, measurements and limitations.

## v0.2 Phase 1 development

Current source version is `0.2.0.dev0`; the stable `v0.1.0` tag is preserved.
Press **F6** for skill points, ranks, active/passive loadouts, and free town respec.
See [skill build documentation](docs/skill-builds.md) for progression, commands,
save migration, and factual build measurements. Later content and economy phases
remain deferred.

## v0.2 Phase 2 development

Rogue and Martial Artist use the shared ranked four-slot build framework. Rogue
uses Energy, Combo Points, poison and traps; Martial Artist generates Spirit and
chains Flow, multihits and timed counters. Each has six actives, seven class
passives and three Legendary powers. Schema remains 6. See
[mechanics and public examples](docs/phase2-classes.md) and
[Phase 2 validation report](V020_PHASE2_REPORT.md).

## v0.2 Phase 3 programming UX

**F4 opens the Programming Window.** It uses a separate native SDL window in the
same process. Focus it to edit; focus the game to use gameplay controls. Editor
text, selection, undo/redo and scrolling survive hiding/reopening within the session.
Use Command/Ctrl+S before quitting the application to save code. Open state, size,
validated position and selected tab use existing settings; save schema stays 6.

The OS handles monitor placement. Fullscreen gameplay stays fullscreen while the
programming window stays windowed and may take focus. A small single-monitor
desktop may require moving/resizing windows to see both at once. Unsupported
second-window initialization logs a warning and opens the existing embedded editor.
See [Phase 3 report](V020_PHASE3_REPORT.md) for acceptance evidence and limitations,
with [game](docs/v020-phase3-packaged-martial_artist-game.png) and
[Programming Window](docs/v020-phase3-packaged-warrior-programming-editor.png) captures.
Phase 4 has not started.

## v0.2 Phase 4 build expansion

Each of the five classes now has **eight active skills** and **eight to ten
passives**, competing for the same four slots. New actives cost one point to
learn; original starters, saved loadouts, free town respec and schema 6 remain
compatible. Rank 3/5 breakpoints add hits, splash radius, chain bounces or Combo
generation on selected skills. Builds combine ranked skills, conditional
passives, class mechanics, equipment, affixes, Legendary powers and Python.

Warrior supports Rage sweeps, Rally burst and retaliation; Ranger supports
precision, corridor volleys and repositioning; Mage supports burn, slow payoff
and lightning chains; Rogue supports Combo finishers, poison spread and traps;
Martial Artist supports alternating generators, multihits, Counter and Spirit
burst. Five additional Legendary powers and two damage affixes support these
choices through the existing loot and crafting systems.

See [factual roster and fixture inventory](docs/phase4-builds.md) and
[Phase 4 validation report](V020_PHASE4_REPORT.md). The detached Programming
Window retains its existing controls and focus behavior. Phase 5 has not begun.
