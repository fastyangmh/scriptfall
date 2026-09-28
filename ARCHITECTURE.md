# Scriptfall architecture

Scriptfall is an offline Python 3.12+ ARPG. MVP-0 established manual and programmed
play sharing game rules. MVP-1 added class and skill combat; MVP-2 adds generated
loot, inventory and equipment. MVP-3 adds authoritative tile maps, seeded dungeons,
world interactions, discovery and navigation. MVP-4 adds a separate SQLite/
SQLAlchemy persistence boundary owned by the application. MVP-5 adds centralized
progression and difficulty without moving database logic into gameplay. MVP-6
adds a file-backed editor, structured observation events and bounded Python execution.
MVP-7 adds typed Legendary effects and content configurations through these same
boundaries, with no scripting-runtime redesign. MVP-8 adds a presentation-only
animation/VFX/audio layer with original cached pixel assets.

## Boundaries

Input / trusted local script → immutable command → bounded FIFO queue → fixed
60 Hz simulation → immutable snapshot → pygame renderer / scripting facade.
The simulation imports neither pygame nor database libraries. Only simulation
systems mutate entities. Commands are intentions, validated when consumed; stale
targets, dead actors and out-of-range attacks cannot bypass rules. Latest movement
intent wins within a tick. Attacks have simulation-time cooldowns. Manual movement
cancels automatic pursuit. A target attack pursues until in range.

## Domain

Entity composes CharacterStats and temporary StatusEffects with ID, position,
reach and enemy attack timer. CharacterStats owns immutable base/derived Stats,
modifiers and current health/resource. Entity hp/max_hp/damage/speed are aliases
into that composition, not independent copies. The simulation owns SkillBook
cooldowns, class definition, bounded damage events and an explicit random.Random.
Snapshot contains detached frozen entity/effect/skill views and frozen derived
stats, plus map bounds, class/resource labels and current resource values.
Dungeon enemies are spawned from immutable content definitions and seeded room
placements; combat critical hits use their own RNG.

Stat formula: apply flat and percent modifiers to primary attributes first; add
0.5×primary attribute to flat-modified attack power; apply its percent sum. Other
stats use (base + flat sum) × (1 + percent sum). Negative stats clamp to zero, max
health to at least one, attack speed to at least 0.1, crit chance to [0,1], and crit
damage to at least one. Recalculation clamps current vitals without healing. Equipment
now supplies a separate modifier tuple through this same calculation, preserving
intrinsic modifiers and recalculating from base values without accumulation. Class tables
select base stats, primary attribute, resource/regen and four skill IDs.
Adding class definitions does not require engine subclasses.
ItemSystem composes Inventory, Equipment and ground item ownership. Progression is an independent domain component. ItemInstance stores reproducible UUID, base ID, rarity, level,
rolled prefix/suffix IDs/tier/values and generated modifiers, without copying the
base definition. Static item/affix content uses immutable Python tables, alongside
the existing class/skill tables. External JSON validation can use Pydantic later.
Loot owns an explicit random.Random separate from the combat RNG. Dungeon geometry and population own independent explicit RNGs. Dungeon output is plain walkability/content
placement data independent of generation algorithm, combat and rendering.

## Commands and API

MoveTo(x,y), Move(dx,dy), Stop(), Attack(target_id), and CastSkill(skill_id,
target_id=None, position=None, direction=None, target_self=False). Both controllers
use these frozen dataclasses. The shared queue validates transport types/shapes
and freezes numeric coordinate pairs before accepting them; malformed script
arguments raise at submission, while gameplay eligibility remains in simulation.
Attack is a persistent pursuit intention which calls
the learned primary skill through the same executor as explicit CastSkill. Cast
validates immediately; it does not pursue. The input adapter maps skill slots and
cursor aim to CastSkill, while the scripting facade only submits commands. Queue
capacity bounds accidental script spam. Positions must be finite; movement is
normalized and clamped inside the room. MVP-2 adds PickupItem(item_id),
DropItem(item_id), EquipItem(item_id,slot=None), UnequipItem(slot). MVP-3 adds Interact(entity_id), EnterDungeon(seed=None), ExitDungeon() and
Explore() through the same validation boundary. Read APIs return frozen copies, never engine entities.
`from scriptfall import player, world` exposes stable facades bound by the host.

Local scripts define update(), compiled from current UTF-8 source into a fresh
module without stale bytecode. A validated load swaps the active module; failures
retain the previous healthy module and enter Error. Runtime states are
Stopped/Running/Paused/Error with Run/Reload/Pause/Resume/Stop controls. Running
and Error watch disk revisions; F5 always reloads saved code. Explicit resume
can use the healthy module after a failed edit, including failure of its first
callback. The runtime keeps only the current candidate and last successfully
executed module, not an unbounded revision archive. Successful reload resets globals.

Execution stays on the main game thread at 10 Hz, inside scoped stdout, tracing,
POSIX interval timer and command-batch contexts. Defaults bound one execution to
20,000 script-origin Python lines/100 ms, stdout to 8,192 characters and source to 256 KiB. The
queue remains capacity 128. Only successful calls commit their frozen commands;
compile/runtime/budget errors discard staged intentions, report a normal traceback
and leave simulation alive. Host stdout/trace/signal settings are restored.
This protects ordinary accidental loops; it is trusted local Python, **not a
security sandbox**. Background work, memory allocation and uninterruptible native
extensions are not isolated. Existing host interval timers are not replaced;
non-POSIX/non-main-thread hosts use trace fallback. See SCRIPTING.md limitations.
Private introspection/imports are not a security boundary.

The gameplay EventBuffer retains 512 recursively frozen EventViews with monotonic
session IDs and simulation ticks. Combat/progression/item/world transitions emit
structured facts, independently of text logs. Discovery publishes enemy/boss and
loot events only under existing visibility/known-tile rules. Hidden incoming damage
sources are redacted. Snapshot carries a detached tuple; EventsAPI only filters it.
Events persist across map changes as historical knowledge, reset on runtime load,
and never enter SQLite. Cursor-by-ID handles multiple events per tick; eviction
means snapshots remain the authority for current state.

ProgrammingUI owns CodeEditor text/selection/scroll/undo and panel controls, not
simulation objects. Saves atomically replace the selected normal script file;
external-file conflicts require an explicit overwrite. A missing file is created
exclusively with a minimal starter, so new characters preserve user code. Templates
replace only a buffer. API discovery reflects live facade signatures/return types
and centralized descriptions/examples; the same catalog generates API_REFERENCE.md.
Editor/console/automation preferences use existing validated settings rows, with
False defaults for schema-3 saves. Cursor, code buffers, runtime modules, traceback
state and event history are never ORM data. F7/F8 reuse the fixed-step accumulator;
a step executes exactly one tick. No wall-clock gameplay rules or speed changes
were added. All existing names remain; api_version is a lightweight "1.0" constant.

## MVP-1 combat modules

- stats.py: centralized derivation and current vitals.
- classes.py / skills.py: immutable data-driven Python definition tables.
- combat/targeting.py: pure victim selection; single, position, direction cone,
  around-player and explicit self-centered area targeting. Rejects missing,
  ambiguous, stale, unsupported, nonfinite or out-of-range targets.
- combat/actions.py: SkillBook, validation, atomic costs/cooldown and skill execution.
- combat/damage.py: damage requests and frozen damage events using injected RNG.
- combat/effects.py: short-lived slow state and detached views.
- simulation.py: advances timers/resources/effects, executes commands, pursuit and
  enemy AI, applies damage events to the log and exposes snapshots.

Execution validates life, learned skill, cooldown, resource and targeting before
spending or rolling damage. Successful area/cone casts may hit zero victims and
still cost resource/start cooldown. Damage: max(0, base damage + attack power ×
multiplier), then seeded critical multiplier, then physical armor mitigation
100/(100+armor). Matching physical/fire/cold bonus fractions multiply damage by
1+bonus. Fire/cold then use 100/(100+their resistance rating); lightning bypasses
these defenses. Resistances are nonnegative ratings with no penetration/cap system.
All player skills and enemy attacks apply health changes through this pipeline.
Cooldown duration is base × (1-cooldown_reduction) / attack_speed; reduction clamps
to 75%. Final resource_regeneration starts at the class rate and includes normal
flat/percent modifiers. Both advance only on simulation ticks.

Frost Nova refreshes one frost_slow effect per victim. Effects track id, original
duration, source, remaining time and movement multiplier. Timers advance at tick
start; expired effects are removed before movement. Multiple movement effects use
the strongest slow, not multiplicative stacking. No broader status framework is
introduced. Instant ranged hits deliberately avoid a projectile subsystem.

The public API adds class/resource reads, frozen SkillViews, cast, skill_ready,
cooldown and enemies_in_range. Readiness excludes target/range validation. Class
selection and RNG seed are host launch settings, not runtime entity mutations.

## MVP-2 item boundary and ownership

Static content lives in items/definitions.py (20 bases), items/affixes.py (48
weighted definitions and tiers), and items/loot.py (shared development loot table).
items/slots.py centralizes types, slots and compatibility. items/models.py holds
frozen definitions/instances/views; items/views.py resolves IDs for names and
presentation. No content is embedded in UI code; UI only maps rarity to colors.

items/generation.py filters affixes by item type and minimum level, selects a
configured count by rarity, then repeatedly chooses by weight while removing
that entire family (across both prefix/suffix kinds). Strongest eligible tier
wins. Integer ranges roll whole values; other ranges round to four decimals.
Ordinary tiers unlock at 1/10/20; advanced definitions start at 10/20/30. Names
use the first selected prefix and suffix, but every affix modifies stats.
Legendary has four affixes plus a power ID. UUID bits come from the same supplied
RNG as rolls; replaying a seed reproduces IDs too. Never restart an identical RNG
sequence for unrelated items in the same inventory.

The simulation owns ItemSystem, which owns ground items, a 30-slot Inventory and
Equipment. Items move between these collections as immutable instances rather
than being copied. Ground entities have their own sequential IDs and positions;
commands reference instance UUIDs. Monster death events roll once per monster ID
and place loot at its position. Loot RNG is Random(seed XOR 0x5C71FA11), separate
from Random(seed) for combat, so dropping loot never consumes critical-roll RNG.

Pickup validates life, ground ownership, inclusive 24-unit distance and capacity
before transferring. Drop requires inventory ownership; equipped gear must be
unequipped first. Equip validates ownership/slot before removing the incoming
item; removal creates room for replaced gear even at full capacity. Unequip first
adds to inventory, so a full inventory leaves equipment unchanged. Rings fill
ring_1 then ring_2; with both full, an explicit slot is required. No class weapon
restrictions or progression requirements beyond the level-1 content exist yet.
Rejected item commands log once per submitted command.

Equipment emits base and affix StatModifiers to CharacterStats.set_equipment_modifiers.
The pre-existing recalculate method still replaces intrinsic modifiers while
preserving equipment. All paths calculate from base + intrinsic + equipment + temporary effects,
then clamp current vitals without healing. Damage/skill code needs no equipment
branches. Changed equipment emits Item and Stats logs, never per-frame stat logs.

Snapshots contain frozen ground/inventory ItemViews, EquipmentViews, and the
base/primary/intrinsic stat inputs needed for comparisons. Public API returns
immutable tuples/read-only maps; no inventory dictionaries, ground collections,
mutable entities or engine item handlers escape. ItemView.stats aggregates flat
bonuses and separate *_percent values; modifier tuples retain exact semantics.
compare(item,slot) resolves its UUID in the latest snapshot, runs calculate_stats
for before/after equipment and returns only changed FINAL character stat values.
It cannot mutate or enqueue commands and assigns no subjective score. Even a
manually constructed supplied view cannot substitute its own modifiers.

ui/input.py and scripting/api.py produce the same item command dataclasses.
ui/items.py owns only panel selection/scroll state and renders snapshot values.
The automation example uses public API calls, checks capacity/proximity, equips
according to its own no-negative-difference policy and waits for command effects
before acting on dependent state. No privileged example-script path exists.

## MVP-3 world and dungeon systems

- dungeon/generation.py returns frozen DungeonLayout data: terrain, ordered rooms,
  object placements and monster placements. DungeonConfig defaults to 64×48 tiles
  of 16 units, 8–10 rooms, with bounded rejection attempts. Non-overlapping rooms
  connect through L-shaped corridors; the boss room has the greatest start-path
  distance. Doors connect rooms to corridors. Impossible packing fails explicitly
  before replacing the active world. No renderer dependency exists.
- dungeon/maps.py owns immutable WALL/FLOOR/DOOR terrain and frozen discovered
  MapViews. dungeon/world.py owns map transitions, object states and discovery.
  Object IDs include the run number. Town is a fixed small map with a portal.
- Simulation applies authoritative radius-aware, small-step axis collision to all
  movement. Line of sight checks grid corners as well as walls/closed doors.
  dungeon/pathfinding.py uses deterministic four-neighbor A* with stable ties.
  dungeon/navigation.py caches tile-center routes; chase routes tolerate small
  target shifts to avoid pursuit oscillation. Explicit destinations replan.
- Exploration searches known reachable frontiers, then door approaches. It uses
  normal navigation, pauses for enemies and never opens doors or teleports.
  Player paths see discovered tiles; monster navigation sees authoritative terrain.
- monsters/definitions.py defines Skeleton, Fallen, Zombie, Skeleton Archer,
  Cultist and Grave Warden. Fast/Armored elite modifiers use CharacterStats.
  monsters/spawning.py applies placements; monsters/ai.py owns compact idle,
  chase, attack, return, reposition and dead states. Ranged actors maintain distance.
  The boss melees and periodically summons Skeletons, capped at six summons per encounter.
- dungeon/interactions.py validates life, discovery, range and line of sight for
  every world command. Doors open explicitly, chests roll once via ItemSystem,
  healing shrines heal once, and power shrines add a 12-second +10 attack-power
  effect. Temporary modifiers remain separate from equipment/intrinsic modifiers
  and feed the same stat calculation; expiration preserves equipment bonuses.
  Boss death rolls existing loot and activates the exit. Town return heals/refills,
  retains carried/equipped items and clears ground loot and temporary effects.
- Snapshot filtering hides unknown geometry/content. Static discovered objects and
  loot persist in queries; enemies need current 112-unit line-of-sight perception.
  Immutable facade paths reconstruct known terrain only. ui/world.py renders tiles,
  camera, objects, monsters, boss HP and the discovered-only minimap from snapshots.
  Input and scripts submit identical commands; there is no privileged script path.

RNG ownership: geometry uses Random(seed XOR 0xA11CE), population uses
Random(seed XOR 0x5A0A). On dungeon entry combat uses Random(seed XOR 0xC0B47),
loot uses Random(seed XOR 0x5C71FA11 XOR (run_number << 32) XOR loot_namespace). The persisted run number keeps
item IDs distinct when replaying a layout with retained inventory. Persistent
applications use the character UUID integer as loot_namespace to prevent collisions
between characters; standalone simulation/runner use zero for compatibility. Training keeps
its original combat/loot streams. AI/summon choices and path ties are deterministic
without consuming these streams. Same seed/class/input timing, namespace and run number
reproduce layouts, placements, combat, item IDs and logs; unrelated loot rolls
cannot perturb geometry or combat. Configurable loot profiles specify chances,
roll counts, levels and rarity weights in items/loot.py.

The headless scripting/runner.py uses the public sample at the same 10 Hz cadence
as the graphical host and fixed 60 Hz simulation. It changes only host log
retention, not gameplay privileges. Tests run every class on three seeds and compare
replayed final stats and event logs. Simulation() still defaults to the original
training room for compatibility; the UI/runner explicitly request town.

## MVP-4 persistence boundary

Application → immutable SaveState → repository/ORM rows → SQLite.
SQLite → validated SaveState → fresh Simulation in town.

application.py owns identity, preferences, run-history observation and safe save
points. It ticks the existing simulation before observing entry/boss/return and
ownership changes. Gameplay models import no ORM/session code, and scripting
facades expose no persistence objects. Fresh runtime reconstruction uses normal
Inventory/Equipment methods and centralized stats; a temporary staging inventory
allows equipped items to restore even when the saved inventory is full.

persistence/mappers.py defines detached frozen SaveState, Preferences and RunRecord,
validates static content/ownership/rolls and reconstructs ItemInstances without RNG.
Inventory maintains stable occupied indices; omitted indices represent empty slots.
Capacity remains runtime configuration. Item UUID, base ID, rarity, level and ordered
affix definition/tier/value rows are authoritative. Base definitions, names,
modifiers and derived stats stay outside SQLite. Missing/incompatible definitions
or corrupt rolls fail with PersistenceError before a runtime is exposed.

persistence/models.py contains storage-only SQLAlchemy 2.x models:

| Table | Stored data / structural constraints |
| --- | --- |
| schema_version | Singleton id=1, current version 5 |
| characters | UUID PK, name/class, UTC creation/last-played timestamps, seed, nonnegative entry/completion counters, level/current XP |
| item_instances | UUID PK, owning character FK, base ID, rarity, positive item level, nullable Legendary power ID |
| item_affixes | Item FK + ordered position PK, definition ID, positive tier, rolled value |
| inventory_slots | Character + nonnegative position PK, unique item FK |
| equipment_slots | Character + named slot PK, unique item FK, allowed-slot CHECK |
| waypoints | Character + waypoint ID PK; town currently discovered |
| dungeon_runs | UUID PK, unique character/run number, seed/class/theme, timestamps, boss/return/failure flags, tier and start/completion levels |
| settings | Installation preference key + JSON value; active-character ID, automation, show_log |

Ownership rows use composite foreign keys to ensure the item belongs to the same
character. Item deletion cascades to affixes/ownership; character deletion cascades
to owned rows. Cross-inventory/equipment duplicate ownership and content compatibility
remain mapper validation rather than a complicated SQL trigger framework.

persistence/database.py creates the relative path and short-lived session factory,
enables PRAGMA foreign_keys on every connection, and explicitly begins SQLite
transactions (including DDL). repositories.py loads detached rows and validates
before constructing runtime state. Saving replaces the selected character's owned
item/history/waypoint rows and preferences inside one session.begin transaction;
other characters are retained. Any failure rolls back the entire save. No global
mutable session, asynchronous worker or server-oriented pooling configuration exists.

persistence/migrations.py applies ordered functions under engine.begin. Version 1
creates character/item/affix/ownership tables; version 2 adds history, settings and
waypoints, initializes town discovery for existing characters and selects the oldest
character as active. The version row advances only after each function succeeds;
failed upgrades roll back schema and version together. Current upgrades are
idempotent. Unknown future versions or unversioned data are refused without deleting
or rebuilding the database. Migration logs are emitted after a successful commit.

Release startup shows the title; Continue loads the active character and an absent
save waits for explicit named character creation.
--new creates a separate UUID character and changes the active preference without
deleting previous characters. The title also offers character selection. --database selects
another local database; --training bypasses persistence. Class mismatch during
continue fails clearly. Load failures leave data unchanged; explicit --new can create
a separate character while retaining old rows.

Autosave: after tick-boundary inventory/equipment changes, entry, boss defeat,
level-up, death recovery and return; also settings changes, Ctrl+S, restart and clean
shutdown. Ordinary non-leveling XP gains do not write every kill. No idle-tick saves.
Failures log and retain the previous commit; a manual/later save retries. Runtime
restart retains the build and returns to town. Application.close releases the engine.
Dungeon history tracks run UUID/number, seed/class, start/return timestamps and boss/
return flags; abandoned runs remain incomplete. The persisted entry counter and
character loot namespace prevent rerolling the same item-ID sequence after reload.

Active dungeons are deliberately not serialized. Loading restores owned gear and
metadata into a fresh town with full vitals. Commands, targets, effects, AI, caches,
monsters, ground loot, fog and cooldowns are transient. Timestamps use UTC ISO text;
combat continues using tick time. Tests compare a deterministic logical snapshot,
force mid-save and migration failures, load incompatible saves without mutation and
exercise public automation across save → destroy runtime → load → next dungeon.

## MVP-5 progression and difficulty

progression.py owns validated Progression and immutable ProgressionView, a level-20
cap, deterministic XP_TABLE and per-class growth profiles. Simulation death events
grant configured MonsterDefinition XP once per entity ID; scaling remains pure and
contains no RNG. Progression.grant centralizes threshold/multiple-level/cap handling.
Simulation applies the resulting level modifier tuple, updates SkillBook level and
logs unlocks/notices. CharacterStats keeps level growth separate from intrinsic,
equipment and temporary modifiers, so equipment/effect recalculation cannot erase
progression. Snapshot comparison includes growth through the same final-stat formula.

SkillDefinition now describes unlock level, movement, buff and bounded-chain
parameters. SkillBook exposes all four class skills with immutable lock metadata;
cast_skill rejects locked actions before spending resource or starting cooldown.
Existing targeting/damage/effect code executes new attacks/buffs. Movement callbacks
are prepared by the simulation before costs: discovered geometry, finite position,
range and collision are authoritative. Charge/Dash/Teleport use swept movement and
cannot cross walls/closed doors; player navigation is cleared without resetting AI.
War Cry refreshes a normal temporary stat effect; Chain Lightning selects a stable
nearest/id-tied chain bounded to four victims. There is no parallel skill engine.
Training deliberately retains the original two-skill regression configuration.

Difficulty.py owns seven DungeonTier records, access thresholds, health/damage/XP
scaling and monster-level-derived loot-table ranges. Generation accepts a tier and
returns level/tier placements; geometry still depends only on seed. A separate
Random(seed XOR 0x1E7E1 XOR (tier << 16)) stream chooses monster levels and extra
elite encounters, leaving geometry and existing population ordering independent.
Spawning composes scaling and existing elite modifiers through CharacterStats;
bosses and summons share this path. Existing loot generation receives a derived
level-range table, never manually increased affix rolls. Chest ranges use the tier's
upper monster level. Snapshot reports enemy level and current/available tiers;
unknown content remains filtered by discovery. EnterDungeon(seed=None,tier=1)
validates access and is shared by scripts and manual portal entry.

Schema migration 3 adds level/experience defaults (1/0), plus dungeon history tier,
start/completion levels and failed flag. schema_v2.py freezes the historical table
metadata so migrations 1/2 create the original schema even as current ORM models
change; their migration functions remain unchanged. Migration 3 uses transactional
ALTER TABLE additions, preserving rolled items and ownership. Mappers validate
canonical level/current-XP state and history, restore Progression before equipment,
and derive skills/tiers/stats rather than saving duplicate unlock/final-stat data.
Application captures progression and saves on level-up plus existing boundaries;
ordinary non-leveling kills alone do not cause database writes.

Dungeon death fails the run, clears transient encounter/commands/effects and
returns to town with full vitals. XP and carried items remain; no penalty applies.
Application records failure and final level outside gameplay database access. Boss
completion metadata survives a same-tick death. Incomplete interrupted runs remain
incomplete; active encounters are still not serialized.

Public APIs provide immutable progression/skill/tier facts with no mutation setters.
The sample chooses its own highest-tier and conservative-equipment policy, uses
new unlocked attack/buff skills, and runs three successful dungeons per load. The
runner can verify one or three runs without database access. Tests retain existing
coverage (updating explicit schema-version/level-derived expectations), compare
seed/state/tier replays, migrate populated MVP-4 builds, and drive all classes across
higher-tier loot and save → fresh runtime → continued combat.

## MVP-7 build and content integration

`items/powers.py` defines 12 immutable LegendaryPowerDefinitions with class/type/
level/weight eligibility, typed PowerHooks and factual detached views. ItemInstance
stores only `legendary_power_id`; ItemView exposes ID/name/description/class.
Generation rolls four ordinary affixes, an RNG UUID, then an eligible weighted
power from the explicit loot stream. Class-aware loot reselects an eligible base
only when the first base cannot hold a class-compatible power. Static definitions
are never ORM rows and loading never invokes RNG.

`combat/legendary.py` caches unique class-active definitions when Equipment.revision
changes. It scans nine equipped slots only after equip/unequip/restoration, never
ground or inventory items on ticks. Cast preparation can adjust chain/slow metadata
or a primed multiplier; successful casts can create bounded extra DamageRequests
or refresh ordinary StatusEffects. Kill refunds use actual selected-target deaths.
Iron Fortress checks nearby visible enemies while active and feeds normal armor
modifiers. Unequipping removes power-owned effects; duplicate IDs do not stack.
Costs, range, discovery and movement validate before triggering/consuming powers.
Additional damage uses the same critical/defense/death/loot/XP pipeline. Death facts
are processed once per monster even when multiple same-cast hits finish it.

No generic event-script hook bus, recursive proc chain, subclass or item-name
conditional is added. Echoes and the second Rain strike are immediate reduced hits;
they are deliberately not persistent projectile/pulse entities. Generic damage
events carry an optional `legendary_power_id`, so scripts can observe actual hits
without a new event type or per-tick trigger flood. Existing bounded history and
fog redaction remain authoritative, including unseen Frozen-effect sources.
`compare()` uses ordinary item modifiers in the current effect context and does
not simulate potential power triggers or assign a score.

`dungeon/themes.py` configures Ashen Catacombs and Infernal Crypt with ID/name,
level unlock, pool/boss, palette and decoration metadata. DungeonGenerator consumes
the configuration without theme branches or a copied generator. Geometry remains
seed-only; population uses the theme pool and its existing stream. A separate
elite-selection Random(seed XOR 0xE117E XOR (tier << 16)) chooses distinct modifiers
at tiers 3+, and two at tiers 6–7, without changing geometry or level-roll streams.
Theme and tier locks derive from character level and validate on EnterDungeon.
Manual T / [ ] and public `enter_dungeon(theme=..., tier=...)` submit the same command.

MonsterDefinition data now includes optional summon, reposition and ground-attack
periods. Grave Warden retains summons. Ash Tyrant uses ranged fire, legal deterministic
repositioning, and a one-second ground warning followed by ordinary fire damage.
MonsterAI produces frozen, visibility-filtered HazardViews for rendering; no hidden
brain/location is exposed. `world.hazards()` exposes the same visible warnings for
ordinary scripted dodging. Normal Wraiths reuse repositioning. EliteDefinition
composes passive modifiers and on-hit healing/fire/slow/reposition behavior, using
the existing damage pipeline, clamped healing helper and refreshable statuses.

Tiers 6/7 unlock at levels 18/20; monster levels 29–31 / 34–36 yield item ranges
28–32 / 33–37. Previously future-only minimum-30 affix tiers now have a reachable
endgame source. Existing tier ranges and the level-20 character cap are unchanged.

Migration 4 leaves migrations 1–3 unchanged, adds nullable item power ID and run
theme, and copies dungeon_runs transactionally to widen its tier CHECK to 1–7.
No other table is rebuilt. Row identities, ordered rolls, ownership, progression,
settings and run metadata are preserved. Old Legendaries remain explicitly
powerless. Unknown/ineligible power IDs fail validation without altering saves.
Restore equips through normal ownership methods and rebuilds the power cache.

API additions retain the lightweight 1.0 constant: this repository has no formal
minor-version policy, and existing signatures remain usable with a defaulted
keyword theme. The shared API catalog documents new methods and immutable view
fields. The trusted scripting runtime itself is unchanged.

## Risks and decisions

Trusted scripts can hang the host; process isolation is a later milestone.
Command fairness and manual override need consistent ordering and cancellation.
Determinism requires stable iteration, tick time and explicit RNGs; rendering time
must not affect rules. Save/content migration must preserve rolled items.
Navigation remains cardinal and AI intentionally small; additional themes and
more sophisticated movement require new gameplay validation.
Use small modules and composition, introducing systems only when milestones need
them. Placeholder tiles are drawn at 480×270 and scaled to a 16:9 window.

Reference reviewed: https://github.com/kaansoral/adventureland_mongodb — its
programmable-character idea and separate design definitions inform this project;
no source or network architecture is copied.

## MVP-8 presentation boundary

Simulation → frozen snapshots / existing structured EventBuffer → Presentation →
Assets / animation / VFX / Audio / pygame UI. Rendering has no entity mutation,
combat callbacks, collision decisions, persistence sessions or gameplay RNG calls.
The domain and public headless runner import no pygame/rendering/audio modules.

`ui/presentation.py` observes visible actor displacement and successful cast,
damage, death, healing, interaction and boss facts. `ActorAnimation` owns visual
state/direction/time only. `AnimationClip` describes frame indices, FPS and loop
policy; `Assets.animation` crops and caches atlas frames. Corpses survive only
45 simulation ticks (32 max); effects cap at 128 and notices at three. Historical
facts older than 60 ticks are not replayed as new effects, and map transitions
clear transient visuals. Sound catch-up caps at eight events per frame.

Two additive facts use the existing EventBuffer: `skill_cast` records successful
skill/origin/destination/known aim/direction/hits/actually triggered matching powers;
`boss_ability` records a visible boss's actual summon/ground warning. Rejected
casts emit no success fact. Aim is retained before a lethal hit so presentation
can still reach the known victim. Hidden boss sources are not published. Generic
damage facts continue to identify actual Legendary extra hits. No gameplay API
method/signature changed and no alternate event bus was introduced.

Visual projectiles represent already resolved instant damage. Ranger arrows,
Fireball, cold/fire monster bolts and Ash Tyrant fire travel visually; lightning
uses angular target links. They cannot hit entities or schedule damage. Matching
Legendary cast/buff badges are descriptive; gold secondary effects follow actual
damage power IDs. Combat RNG, cooldowns, damage, collision, loot and progression
are unchanged. Decorative floor variation uses only tile-coordinate hashing.

`ui/display.py` supplies a single integer transform and inverse pointer mapping.
480×270 gameplay / 640×400 coding are letterboxed in resizable/fullscreen windows.
Camera follows the player within bounds with optional tick-based smoothing,
rounding only presentation coordinates. Shake is a tiny event-driven offset;
HUD/UI are drawn afterward outside that transform. Paused ticks freeze animation,
camera and effects; single-step advances them without altering the fixed accumulator.

`ui/audio.py` optionally uses mixer channels: reserved channel 0 for looping
ambient/boss music, bounded remaining channels for effects/UI. No callbacks reach
gameplay. Asset/sound loading is cached and absent audio devices degrade to silent
play. `--no-audio` skips mixer initialization entirely. Four original synthesized
ambient loops establish infrastructure, not a finished soundtrack.

Preferences adds master/music/effects/UI volume, shake, damage text, reduced
flashes, smoothing and integer UI/window scale. Existing installation settings
rows store them atomically with character/preferences. Old saves use dataclass
defaults, numeric ranges/boolean types are validated, and schema remains 4.
Application preference updates use replace() so coding/automation controls preserve
comfort settings. The renderer cannot save preferences; host input owns that action.

Inventory comparisons call the existing objective `compare_item` calculation on
snapshots, retaining effect context and explicit ring selection. Panel selection
never equips automatically. Loot labels use sorted independent vertical lanes.
Minimap uses only MapView.discovered and existing visible object views.

ProgrammingUI distinguishes visible panels from keyboard focus. F4/F10 focus
coding; clicks in game/coding panels transfer ownership. Entering coding focus
cancels queued manual movement; held-key polling is also blocked while coding,
inventory or settings owns input. Editor rows adapt to panel height. Full error
tracebacks remain scrollable; a compact summary retains filename/line and the
exception/message independently of long paths. Console categories use colors and
F12 retains the existing log/event switch. Runtime budgets/lifecycle remain intact.

## MVP-9 domain integration

Audit boundaries: ItemInstance remains a frozen instance; BaseItem, AffixDefinition
and LegendaryPowerDefinition stay static. Inventory owns carried gear, Equipment
owns equipped gear, and simulation commands are the only gameplay write path.
Application captures detached SaveState; SaveRepository commits all ownership,
resources, power unlocks and item provenance in one SQLAlchemy transaction.
No ORM/pygame import enters the domain; combat receives ordinary item modifiers
and the existing typed Legendary hooks.

`game/crafting.py` centralizes three balances, deterministic rarity salvage yields,
rising reroll cost, preview generation and explicit town operations. Inventory
replacement retains item UUID/position. Crafting rejects equipped/foreign/stale
items, outside-town actions, invalid slots/choices, ineligible powers and missing
materials before any write. Salvage destroys an owned item and coherently grants
materials/unlocks. Runtime changes survive a failed save for a later retry; SQLite
retains the previous complete transaction. A successful gameplay salvage has no
undo. UI confirmation occurs before submission; trusted Python actions are explicit.

Generation and crafting share eligible_affixes/roll_affix/item_modifiers and static
family/type/minimum-level/tier rules. Rerolls preserve prefix/suffix kind, all other
rolls and the base/power. `reroll_slot`, `reroll_count`, `power_changed` are lightweight
provenance; natural/old items default to None/0/False. Three candidates are weighted
without replacement by family, and candidate rolls use the normal strongest
eligible tier and integer/fractional roll rules.

Preview RNG is a fresh Random seeded from SHA-256 of the persisted character UUID
integer (loot_namespace), item UUID, crafting sequence and selected affix index.
Preview consumes no global/combat/loot RNG. Only successful rerolls increment the
persisted character sequence. Saving/loading or repeatedly previewing cannot change
choices at the same state; stale sequence commits reject. Other crafting actions
are deterministic and do not advance the sequence. Slot selection is an explicit
player decision, not an engine score.

`game/challenges.py` applies bounded challenge configuration to the existing Tier 7
layout. Geometry/population streams are untouched; challenge elite/shrine choices
use `Random(seed XOR 0xAB755 XOR (challenge << 24))`. Monster levels increase by
2 × challenge; spawning composes normal tier modifiers with challenge modifiers,
including bosses/summons. Existing loot tables receive the resulting monster levels;
chests receive the same bounded high level. Challenge completion sets are runtime
caches derived from returned, nonfailed RunRecords on load, without persisted
unlock booleans. EnterDungeon carries a default-zero challenge; normal API signatures
remain unchanged and manual/Python challenge selection uses this command.

`game/training.py` accumulates actual damage facts from ordinary combat against an
inert, zero-armor town dummy over exactly ten simulation seconds. It grants no XP
or loot and never attacks. Reset clears test cooldowns/effects, restores vitals and
resets a dedicated combat seed for comparable measurements; results are transient.
Dummy damage uses the existing skill/power calculation and is observed separately
from enemy death/loot. No crafting branch or item score is added to combat.

Migration 5 leaves migrations 1–4 untouched, appends crafting sequence/provenance
and challenge history columns, and creates material_balances and legendary_unlocks
with character FKs/composite primary keys. Nonnegative balances and bounded challenge
CHECKs plus detached mapper validation reject corrupt state. Definitions remain
outside SQLite. Autosave fingerprints include resources/library/sequence and
modified inventory instances, and failed crafting saves retry on later ticks.

Frozen Snapshot fields feed both ForgePanel and scripting facades. Materials are
read-only maps; candidates, power library, challenge progress and training results
are frozen values. Existing bounded EventBuffer carries salvage/material/power/
reroll/challenge/training facts. Presentation draws a cached dummy target sprite;
rendering consumes no gameplay RNG. API version remains 1.0 because additions are
compatible and the repository has no formal minor-version policy.

## Release host (MVP-10)

Version lives in version.py; build metadata resolves it dynamically. API version
remains separate. paths.py centralizes package resources and platformdirs player
data. Repository developers use explicit/local paths; frozen apps use writable
platform data. Static resources remain in the package and build resources include
API/tutorial docs and examples, excluding user scripts.

The release title validates all saved characters without creating one. Selection
opens Application with a character ID; creation adds a named UUID record. The
pause menu freezes both simulation and Python, while F6 remains script-only.
Return to Title saves before stopping the runtime; the next selection constructs
new simulation, programming and presentation objects. Global settings are shared.

SQLite preflight checks structure/schema/foreign keys before opening the engine.
Before upgrades SQLite.backup creates one retained coherent .bak. Legacy import
uses a staged coherent copy, validates all records, then exclusively publishes it;
source files are preserved. No repair, deletion, network updater or telemetry.
Local rotating logs record host startup/failures without source-line contents;
ordinary Python errors remain in the scripting UI. See RELEASE_AUDIT.md and
MVP10_REPORT.md for validation scope and limitations.

## v0.2 Phase 2 combat hooks

`SkillBook.mechanics` owns centralized `CombatMechanics` state configured by
class metadata. `cast_skill()` prepares rank/tag/passive/power effects, validates
targets/geometry/resources, then commits damage and class state. Periodic poison
uses `StatusEffect` and `advance_effects()` on the simulation clock. Traps snapshot
ranked cast facts and advance on the same clock; simulation gates targets through
visibility and geometry. Counter enters the same incoming damage path used by
monster hits and boss hazards. Immutable snapshots/API views and bounded events
carry factual state to scripts/UI. Durable build persistence remains schema 6;
transient combat mechanics follow existing reset/town resume semantics.

## v0.2 Phase 3 graphical host

`ui/programming_window.py` owns a lazy native pygame-ce `Window`, its surface,
visibility, panel selection and SDL window identity. `ProgrammingUI` and its
`CodeEditor` remain the shared model/controller for detached rendering and the
embedded fallback. The display-module main window uses a narrow compatibility
bridge for SDL identity; no second process, simulation, runtime or command queue
is created. Event routing runs before gameplay/menu handlers and requires the
correct focused window for input. Held movement additionally requires game focus.

SDL text input follows focused editor visibility, independently of simulation
pause. Hiding programming retains its window and editor object; application quit
stops the runtime, remembers layout, destroys the secondary window and closes the
application normally. Native usable display bounds validate saved placement;
unavailable bounds use OS default placement. Layout settings are existing settings
JSON rows, with schema 6 retained. Secondary rendering runs at 15 Hz while idle,
with immediate repaint on input/resize; the main loop remains authoritative.
