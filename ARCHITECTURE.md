# Scriptfall architecture

Scriptfall is an offline Python 3.12+ ARPG. The current application version is
`0.4.0` in `src/scriptfall/version.py`; scripting API 1.0 is independent.

## Simulation and command boundary

Manual input and trusted local Python submit immutable intentions to the same
bounded FIFO command queue (`game/commands.py`). The fixed 60 Hz simulation
(`game/simulation.py`) validates and applies them. It publishes detached immutable
snapshots for pygame rendering and scripting reads. Rendering and Python reads
do not advance simulation time. The domain imports neither pygame nor SQLAlchemy.

Commands validate payloads and detach coordinates; casts, movement, interactions,
loot and build changes obey authoritative range, geometry, resources, cooldowns,
visibility and ownership. Latest movement intent wins within a tick. Manual movement
cancels pursuit; Attack pursues and repeats the basic action. Explicit casts do not
pursue. There is no separate Python combat or persistence path.

## Domain and determinism

Entities compose centralized base/derived stats, modifiers, vitals and temporary
effects. Equipment, class growth, passives, Legendary effects and timed buffs feed
shared stat/damage calculations. Cooldowns and effects advance on simulation time.
Poison/burn each refresh one stack while retaining its tick phase; periodic ticks
cannot crit or draw RNG. Slow refreshes instead of multiplying.

Combat and loot use separate explicitly seeded `random.Random` instances. Dungeon
geometry/population use explicit seeded generation. Crafting previews use persisted
character/item/sequence facts, so reload does not change a preview. Presentation
uses cached assets and coordinate-based variation without consuming gameplay RNG.
Deterministic tests compare identical commands and seeds within the same content
version; future balance changes can change results.

Items retain exact rolled affixes, ownership and Legendary IDs. Inventory/equipment
revision invalidates cached power effects. Normal enemy slam/chant preparation uses the existing small AI and simulation clock.
Two-member encounter tables substitute roles; bounded density profiles add up to
three ordinary melee enemies at tiers 8–10 and Trials 11–15; warning
circles and observable effects feed both rendering and scripting. See
[monster roles](docs/gameplay/MONSTERS.md). Maps own collision/discovery and seeded
room/corridor content; navigation and interactions use domain geometry. Challenge,
progression, crafting and training components compose the same simulation.

Navigation uses deterministic four-neighbor Manhattan A* with heap ties ordered
by cost and cell coordinates. Each simulation Navigator retains one route or
failed request per entity ID. World/terrain identity and run changes clear its
state; weak identity references do not retain discarded maps. Routes also track
world revision, closed doors, discovery needed by the path, player movement rules,
and last followed position. Changed inputs or displacement replan; pursuit keeps
the existing one-cell target tolerance while waypoints remain. Identical failed
requests retry after 0.25 seconds of active navigation simulation time, with
immediate retry on destination/origin-cell, geometry, run or knowledge changes.
A failed replan replaces old waypoints. Death, roster removal and lifecycle
cleanup release navigation state. Accepted Evade cancels player navigation;
it does not request a path or automatically resume movement.

## Nine classes and builds

`game/classes.py` contains immutable definitions for Warrior, Ranger, Mage, Rogue,
Martial Artist, Summoner, Knight, Barbarian and Assassin. Composition selects resource, growth, starter skills and
mechanic metadata. `game/skills.py` owns skill/passive definitions, rank resolution
and `combat/actions.py` owns `SkillBook`; no class-specific engine subclasses are required.

Warrior/Ranger/Mage have nine actives and nine passives; Rogue/Martial Artist
have nine actives and eleven passives. The four later classes have five actives
and four passives. The earned point budget is two per character level, with ranks 1–10 and
exactly four persistent active/passive slots. Living characters learn, upgrade,
equip, unequip and freely respec in town through shared commands. Only equipped
passives apply. Ordinary attack works without occupying a slot. Loadout changes
retain cooldowns; legacy starter grants/loadouts are preserved on migration.

`game/combat/mechanics.py` centralizes Rogue Combo Points and Martial Artist Flow
state. Rogue uses Energy, poison and traps; Martial Artist uses hit-generated
Spirit, Flow, multihit and Counter. Traps, effect ticks and reactive incoming-hit
hooks use the authoritative clock, visibility and damage pipeline. Immutable
views/events expose factual state to scripts without direct mutation.

See the [build roster](docs/gameplay/BUILDS.md) and
[skill system](docs/gameplay/SKILL_SYSTEM.md) for player-facing rules.

## Persistence and application ownership

`application.py` owns simulation startup, durable capture/restore and autosave.
`persistence/` owns SQLAlchemy/SQLite models, mapping, validation and transactional
migrations; domain objects contain no ORM state. Current save schema is **16**,
computed by the migration registry. It stores explicit points, ranks and four-slot
loadouts along with characters, exact gear and Set identity, Gold, consumables,
materials, unlocks, progression,
settings and run history. Final stats are recomputed after restore.

Active dungeon and transient combat/editor-runtime state are not durable saves;
characters resume safely in town. Transaction failure retains the previous durable
commit and logs/retries pending ownership work. Save preflight checks schema and
integrity, retains one coherent `.db.bak` before migration, and exposes recovery
for unsupported/corrupt data without resetting it. Legacy imports validate a
staged SQLite copy and retain the source.

Title/character selection creates a fresh simulation/runtime on each selection.
Named UUID characters own separate strategies and progression; settings are global.
`paths.py` resolves package resources and external writable player data. Existing
scripts are preserved; packaged apps never write user state inside the bundle.

## Scripting runtime and catalog

`scripting/api.py` exposes immutable snapshot reads and ordinary queued writes.
`scripting/runtime.py` loads trusted local Python and calls `update()` normally at
10 Hz. States are Stopped, Running, Paused and Error. Successful callbacks commit
command batches; failures discard them. Failed reloads retain the healthy module
for explicit recovery, while errors suspend execution. Simulation pause and script
pause are separate controls.

`scripting/observations.py` lazily reuses one detached snapshot per bound read
provider during each module-load or update callback. The scope starts inside
`ScriptRuntime._execute` and is reset in `finally`, including errors and deadlines.
Reads after queued commands still see pre-command state. Simulation ticks and
host mutations occur outside this scope; even same-tick host reads are fresh.
Rebinding uses a new provider, nested callbacks use a separate scope and restore
their parent, and no snapshot survives in the cache across callbacks. UI snapshot
reads outside the public facade do not share this cache.

`WorldAPI.path_to` reads current state on every call and retains only the latest
tile-centered path result. Reuse requires the same immutable map view, player tile
and destination tile. New map views clear the result, including failed searches,
so changes to doors, discovery or terrain trigger a fresh search. Closed-door
destinations keep the existing adjacent-tile selection and tie-breaking rules.
Terrain and path cache entries publish their lookup keys and values together so
interrupted script callbacks cannot leave a mismatched cache entry.

The UI constructs one detached snapshot after the frame's commands and ticks,
then shares it with presentation and drawing. Input handlers still request fresh
state, and the rendered snapshot is never reused across frames. Each snapshot
computes enemy visibility once for enemy, mark, minion and minion-focus views. Service
event synchronization reads the event stream directly.

Execution, source, output and queue budgets bound common mistakes. Python remains
trusted local code with ordinary process permissions; this is not a security
sandbox. Trace/POSIX timer guards do not isolate arbitrary native code or processes.
Structured bounded events carry fog-safe observations and monotonically increasing
IDs; scripts use cursors and snapshots instead of assuming unlimited event history.

`scripting/reference.py` is the canonical API catalog; signatures are introspected
from the live API classes. Root and packaged `API_REFERENCE.md` are generated copies,
and tests compare both to `markdown()`. Regeneration commands are in
[SCRIPTING.md](SCRIPTING.md). The in-game browser uses the same catalog.

## UI and detached Programming Window

`ui/app.py` owns the event loop and fixed-step accumulator. `ui/programming_window.py`
owns a lazy native pygame-ce SDL window, surface, visibility and window identity.
It shares `ProgrammingUI`, `CodeEditor`, runtime, command queue and simulation with
the main game. Initialization failure logs a warning and uses the embedded fallback.

Window-aware routing precedes gameplay handlers. Held movement requires game focus;
programming focus consumes coding keys. SDL text input follows the focused editor.
F4 opens/focuses programming. F5 runs the saved file; F6 pauses/resumes scripts; B opens Skills/Build with game focus. F9 stops automation.
F7/F8 pause/step simulation independently.

Hiding programming retains unsaved buffer, undo/redo, scroll and runtime state.
Command/Ctrl+S saves atomically, with external-edit conflict protection. Quit saves
game state and closes both windows, but does not implicitly save editor buffers.
Validated size/position/tab settings use existing settings rows in schema 6.
Secondary rendering runs at 15 Hz while idle and repaints on input/resize.

Presentation consumes snapshots/events for camera, pixel assets, animation, VFX,
audio and bounded feedback. Projectiles visualize already resolved damage; animation
never controls combat timing. The game canvas stays 480×270 when programming opens.
Each presentation retains one 95×65 transparent minimap tile layer for its latest
immutable map view. A new view after discovery, door or map changes rebuilds the
layer; player and object markers are drawn fresh each frame. Unmapped scenes clear
the layer, and replacing it releases the previous view. Fractional tile projection
rounds in canvas coordinates before translating into the cached layer.
See [art direction](ART_DIRECTION.md) for scaling and asset conventions.

## Release resources

`tools/build_release.py` packages notices, player guides and example strategies;
`tools/prepare_release_assets.py` prepares source/rebuild delivery. Runtime resource
paths remain under `src/scriptfall/resources/`, including required license texts.
See [LGPL distribution](LGPL_DISTRIBUTION.md) and [relinking](RELINKING.md).
Historical release records describe their original baseline, not current behavior.


## Town services and economy foundation (v0.3)

`game/town.py` defines frozen NPC identity, role, position, range and services.
Town objects reuse `WorldState` discovery, `Interact`, range and geometry checks.
`require_service` guards crafting and merchant operations independently of UI
visibility. `ui/services.py` hosts the existing Forge and the Merchant panel.
There is one input/command queue for manual and Python intentions.

`game/economy.py` owns the integer Wallet, fixed merchant offers, deterministic
prices and validated buy/sell transitions. The persisted sequence rejects stale
or replayed transactions. All preconditions are checked before mutation; save
failure restores inventory positions, Gold and sequence. `Application` supplies
the existing transactional repository save callback. Currency pickup remains
an ordinary item command, independent of inventory capacity.

`Gold`/`GoldView` share `ItemSystem.ground`, discovery and geometry with equipment.
An independent hashed seed produces per-monster amounts/IDs without consuming
the equipment or combat random streams. Equipment APIs keep returning equipment;
`world.gold_drops()` exposes currency facts independently of equipment filters.
Schema 7 adds zero-default Gold and economy sequence to characters; migrations
1–6 remain unchanged. NPC/shop definitions are Python data bundled by the existing
package collection. Permanent and fixed-window dummy tests share combat and
`TrainingMeasurement`; the permanent town target uses reserved ID -1 so dungeon
entity allocation remains unchanged.

The economy supports `Economy.execute` with enhancement and consumable purchases.
The same sequence and repository callback protect Gold, resources and ownership.
`enhancement.py` centralizes bounded step costs and original-base stat scaling;
rerolls reconstruct enhanced bases and preserve identity. `consumables.py` owns
bounded quantities/cooldowns and `UseConsumable`, shared by named manual input
and Python. Successful use rolls back HP and stack on save failure. Shared ground
material loot feeds the existing crafting balances without equipment filters or
new RNG engines. Schema 8 adds enhancement and consumable state; earlier
migrations remain unchanged. Rules are in
[the economy documentation](docs/gameplay/ECONOMY.md).

## Named input actions

`ui/bindings.py` owns the fixed default keymap, validated internal overrides and
explicit modal/editor contexts. SDL events resolve to named UI/game intentions,
then existing input translators submit authoritative commands. `GameKeys` keeps
held movement separate from edge-triggered commands and clears/suppresses held
keys across window transitions. Programming routing still verifies actual SDL
window identity and focus; editor typing cannot enter the game command path.

Major panels switch directly and NPC confirmations are canceled on close or
switch. Binding labels drive contextual prompts and the generated
[controls reference](docs/controls/CONTROLS.md). Named input adds no domain/save
fields, persisted binding preferences, keypress scripting or gameplay systems.


## Transaction and native input invariants

Blacksmith salvage, reroll and Legendary replacement save synchronously through
`Application.save`, just as enhancement and Merchant transactions do. A failed
callback or SQL transaction restores the exact live ownership, materials,
library and sequence state; transaction events follow successful persistence.
The ownership fingerprint refreshes after an explicit successful save. Deferring
these mutations until a later tick previously left unsaved mutations active in
memory after a database failure.

Window focus transitions must be processed in event order, including transitions
and typing in the same SDL event batch. Held movement is cleared at transitions;
modifier shortcuts and coding keys cannot leak into gameplay. Native acceptance
must establish actual Cocoa key-window status and record the input source.
The embedded Programming Window fallback remains reachable when native window
creation fails and is covered by `test_programming_window.py`.

## Progression expansion

`game/progression.py` retains the linear XP thresholds and additive class growth,
now capped at 40. `game/difficulty.py` appends normal tiers 8–10 without changing
tiers 1–7. Trials now append levels 11–15 with capped elite promotion. All monster, elite, boss and chest sources use
`progression_loot`; eight advanced affixes append a fourth tier at item level 40.
Schema 10 widens historical SQLite level/tier checks transactionally by replacing
only the constrained columns (SQLite 3.35+); ownership tables and IDs are retained.
Migrations 1–9 are unchanged. Current HP/resource amounts remain unchanged on
level-up, subject to ordinary maximum clamping. See [progression](docs/gameplay/PROGRESSION.md).

Schema 11 widens only the Trial history CHECK from 10 to 15, preserving exact
rows. Migrations 1–10 remain frozen. Normal density uses a separately owned RNG
stream after complete layout generation; new Trials use the same bounded profile.

## Retained editor investigation findings

The v0.1 title → Continue typing defect came from stopping SDL text input without
restarting it for the editor. `ProgrammingUI.sync_text_input` now owns transitions:
TEXTINPUT supplies committed characters; KEYDOWN supplies navigation and shortcuts.
Repeatedly restarting text input on unchanged frames would disrupt composition.
External clipboard handling uses pygame scrap with the display lifecycle, retains
text on failed cut, and normalizes CRLF/CR through the undo path. These historical
root causes do not establish current physical-keyboard or IME acceptance. The dated
[v0.1 human clipboard retest](docs/releases/v0.1.0/HUMAN_CLIPBOARD_RETEST.md) is retained.

The detached window uses public `pygame.Window` and the narrow
`Window.from_display_module()` bridge for main-window identity. Secondary rendering
never ticks simulation. Placement accommodates negative monitor origins and usable
area/title-bar margins, restores visibly when a saved display is missing, and uses
OS defaults when bounds APIs are unavailable. Close hides the shared buffer; Quit
closes the application. Native initialization failure retains the live embedded
editor fallback. Physical multi-monitor movement and full IME composition remain
unverified; the current release report records actual measured display conditions.

## Stabilization Batch A contracts

Application observation revisions are separate from the last successfully
persisted revision. Normal failed autosaves keep a pending revision and retry the
latest live state after 60 simulation ticks or one second of monotonic host time,
whichever comes first. Management passes retry even while panels freeze ticks,
with repeated identical errors suppressed. The HUD shows pending persistence.
Idle ticks do not save. Economy
persistence explicitly uses the transaction path: its existing synchronous rollback
owns provisional purchases/payments/upgrades; failed provisional ownership is
never queued for replay. Pending normal history remains eligible for retry.

Manual single-target slot/basic actions hit-test the current pointer in world
coordinates after display scaling/letterboxing and camera conversion. Enlargement
uses an integer scale; windows smaller than the logical canvas fit the whole canvas
with a fractional downscale and inverse input based on its rounded pixel bounds.
Live visible hits within 12 world units win, with distance then entity ID breaking ties. There
is a persistent target ring showing the last visible target intent; it does not
lock subsequent targeting. Nearest-player fallback applies only when no
live visible pointer hit exists. Explicit hits retain their ID through authoritative
validation: a slot cast logs invalid/out-of-range rejection; basic attacks retain
the existing chase behavior. Position/direction/Shift alternate casts are unchanged.
Panels, programming focus and exit confirmation consume gameplay input.

Pickup candidates follow current sight/geometry, range and existing balance/capacity
rules. Distance is primary; at equal distance currency/materials precede equipment,
then item ID breaks ties. Clicks apply the same eligibility at the pointer and may
move toward visible eligible loot outside pickup range. Domain commands remain the
final authority and stale/rejected pickups do not credit rewards.

The death transition emits one `player_died` and, in dungeons, one `run_failed`
before town cleanup. Context captures the preceding run, position and available
layout facts. Damage type/source appear only when known; unseen attacker IDs remain
hidden. EventBuffer lifetime type counts survive bounded detail eviction and reset
with a new simulation. Report tools use these counts for deaths; the public event
history remains bounded and is not a durable death ledger.

Normal Quit/Return to Title/main-window-close requests share a dirty-buffer
Save/Discard/Cancel guard. Save uses CodeEditor's existing conflict-safe atomic
writer; failure/conflict keeps the modal and buffer. Cancel keeps the session;
Discard explicitly authorizes exit. Hiding Programming retains its buffer as
before. Character selection occurs only after guarded Return to Title. Diagnostic
`--frames` termination and exceptional/forced process termination are not normal
interactive exits and do not guarantee dirty-buffer preservation.

F1 attribute allocations live in `game/attributes.py`: central class profiles,
validated finite budgets and pure previews call the same `calculate_stats`
resolver as the separate allocation modifier layer in `CharacterStats`.
Manual/Python `AllocateAttribute` and `ResetAttributes` commands execute through
`Simulation._command`. `Application` binds transactional persistence and includes
allocations in capture/ownership tracking. Schema 12 adds only the per-character
allocation JSON column; historical migrations stay frozen. Preview snapshot
modifiers exclude allocations and retain resolver ordering; the detached snapshot
includes allocations without per-label snapshot rebuilding.

F1.1 centralizes immutable owned recipes, pure whole-build validation and preview
in `game/presets.py`. SkillBook's existing investment accounting is reused;
`CharacterStats.set_build_modifiers` resolves final passives/allocations once.
Preset commands apply and persist atomically through the existing Application
transaction callback, preserving cooldowns/effects/vitals and rollback semantics.
Schema 13 adds `build_presets` with a foreign-key owner, stable UUID, one of three
positions and versioned payload. Well-formed future-invalid content is retained;
structural corruption is rejected. The existing Build panel owns Unicode name
entry, sharing SDL text-input ownership with the Programming Window router.
F24 extends that same immutable model with optional `(slot, item ID, name)` entries.
`game/preset_equipment.py` plans final inventory/stash/equipped ownership without
mutation. Incoming items free storage first; displaced items use inventory then
stash in fixed slot order. Full apply installs the whole final arrangement and
build under one existing persistence callback; failure restores exact locations,
revisions, modifiers and vitals. Reconciliation runs only after save success.
Protection and current canonical enhancements/rolls stay attached to items.
Schema 16 is unchanged: the existing generic JSON payload accepts an optional
`equipment` key; absence remains Build only, including every historical preset.
No migration or SQL layout change is needed, and old Build-only payloads serialize
without the new key. Presets intentionally contain no item snapshot or FK that
would delete missing references. Paragon remains excluded and preserved.

## F3 progression authority

`Simulation.grant_xp` splits eligible awards before normal-cap overflow is discarded.
`game.paragon` owns finite thresholds and validated character-local investments;
`CharacterStats.paragon_modifiers` participates once in the common resolver, including
build recalculation and previews. Shared commands own execution-time validation and
transaction rollback. `Application` observes the frozen Paragon fingerprint so ordinary
progress remains pending on save failure. Schema 14 persists only level, XP and
stable node investments; presets exclude Paragon (F24 adds only optional equipment references). Repository readers
acknowledge committed timestamps only after save success and reject stale writes.

F5.3 [normal dungeon objectives](docs/gameplay/DUNGEON_OBJECTIVES.md) attach bounded
run-local ID/count accounting to WorldState. Their dedicated selection/placement
stream leaves existing generator/event/combat/item streams intact. The existing
first-death authority and Interact routing update progress; objective completion
unlocks the existing exit without a second reward pipeline. Snapshot publishes
only a frozen aggregate ObjectiveView and fog-filtered seal ObjectViews.


## Character stash and item organization (F6.1)

`ItemSystem.stash` reuses bounded equipment storage at capacity 60; carried capacity
remains 30. `DepositItem`/`WithdrawItem` include the issuing character ID, validate
ordinary town-service eligibility and move one existing immutable instance.
Application wires `persist_stash` to the established synchronous transaction save.
Location snapshots restore exact gaps/order on failure; retry captures current
state and never retains provisional transfer payloads. Ownership fingerprints and
capture/restore include stash, retaining unrelated pending-save revision state.

Schema 15 introduces only `stash_slots`: per-character stable positions 0–59 and
composite foreign keys to canonical `item_instances(character_id, id)`. Repository
save includes stash in the canonical item/affix transaction (now synchronized
incrementally; see the persistence section below);
load/validation requires exactly one carried/equipped/stashed location for every
owned instance, rejects foreign references and invalid capacity, and refuses
corruption without dropping data. Historical migrations are unchanged. Older saves
start with empty stash. Combat, Set and carried-service paths retain their explicit
inventory/equipment boundaries.

`organized_items` builds deterministic detached views, preserving slot order unless
sorting is requested. The shared `Organization` controls apply text/rarity/slot
filters and primary sort direction, name/ID ties. ItemPanel and the StashPanel
within TownServicePanel resolve pointer, keyboard and actions through those rows
and stable IDs. Filtered/removed selections clear; character changes reset controls.
Cached stash views join Snapshot and the existing observation-batch cache, avoiding
per-rendered-item snapshots. Public API 1.0 adds stash inspection/capacity and
single-ID transfer commands; no live mutable collections or automatic bulk policy.


## Item protection and bounded destructive batches (F6.2)

Schema 16 adds deterministic `item_instances.protected` (false for old items).
Canonical immutable instances/views and repository reconstruction retain the flag
in every owned location. It affects only sale/salvage authority, never stat resolution.
`game/item_safety.py` shares pure preview calculations over immutable observations
with manual and Python callers; existing sale/yield helpers remain authoritative.
Snapshot includes current destructive service availability. Explicit ID payloads
are bounded by the supported 30 carried slots and validated at transport and live
execution. Frozen quote equality checks item facts and existing economy/crafting
sequences, without history scans or a new deduplication service.

One outer batch transaction uses the established economy persistence callback.
Original canonical instances, inventory positions, balances, power library and
sequences are restored on failure; Application retains its existing pending-save
contract. Only post-persistence receipts acknowledge success. Protection management
uses the same callback and replaces immutable metadata in the existing location.
`ui/item_safety.py` reuses ItemPanel/Organization for stable IDs and distinguishes
filtered results from the viewport; controllers contain no reward formulas.

### F25 Talent build state

`game/talents.py` is a bounded immutable 18-path/54-node catalog plus pure point,
recipe and skill/stat helpers. Allocated maps are tuples of `(stable_node_id, 1)`;
earned points derive from normal level. Existing `CharacterStats` modifiers and
`prepare_skill` own all calculations; no parallel stat system or active slot is
introduced. A class SkillBook reads the domain allocation for factual preparation
and cached observations. Primary action identity owns finite sequence/counter/
command tokens and an action-local refund budget; these do not serialize or
retain actors/history. Talent changes reconcile invalid windows only after the
required save, with exact rollback of provisional stat/vital changes on failure.

F24's outer preset transaction also snapshots/restores both Talent recipe/read
state and includes Talent modifiers in its one final calculation. Its existing
location planner, canonical ownership, Paragon preservation and post-save class/
Legendary/Set reconciliation remain authoritative. Old recipes omit Talent
capture and preserve current allocation; newly captured empty recipes explicitly
clear it. Generic character/preset JSON accepts validated optional Talent data
within schema 16; no migration, new table, version bump or earned-point column.


## Correctness maintenance (2026-10-07)

Application observes `(normal level, normal XP)` alongside persistent ownership at
tick boundaries. A sub-level reward alone now marks the save dirty; failures retain
the existing retry cadence and capture latest live state. The unread duplicate
fingerprint field was removed.

Skill catalog previews share one immutable input context within a pure catalog
pass, with per-skill preparation/Berserk conditions retained. Active Set derivation
holds one contents/class-keyed result; actual equipment values, rather than only a
revision counter, invalidate it across mutations and transaction rollback. No
snapshot or public API is made mutable by these optimizations.

Presentation feedback enumerates the complete current active roster; tests use
class catalogs rather than the feedback table as the coverage oracle. Loot uses
class/type/level eligibility for all nine classes, with a Rare fallback for
restricted tables without a compatible weighted base. See the
[maintenance evidence](docs/reviews/2026-10-07/MAINTENANCE.md).


For runtime updates, the host primes the bound public observation provider inside
the observation/command scopes before entering the user execution timer. This
keeps detached engine input construction outside the callback's 0.1-second budget,
just as bounded command commit already occurs after timer removal. Lazy independent
providers and top-level module execution retain their existing behavior. Public
reads share the primed snapshot; scope teardown and command rollback run on errors.
`last_observation_ms` and timeout diagnostics distinguish input preparation from
user limits. Slow-input and actual-user-sleep regressions test both boundaries.

The budget tracer is a per-callback callable object, so completed callbacks do not
leave a self-referencing trace closure for cyclic collection. Tracer construction precedes
the deadline; prior tracing and POSIX timers retain their restoration contracts.
This removes avoidable cyclic allocation without changing script budget values.

Automatic cyclic collection is deferred during bounded script execution and its
previous enabled/disabled policy is restored after tracing/timers are restored.
Host input preparation and post-callback work retain collection. Explicit player
`gc.collect()` remains timed; reference counting continues normally. Host collection
still contributes frame latency, so this does not establish a fixed frame-time cap.

`last_execution_ms` measures the whole execution boundary, including observation
preparation and command commit. `last_observation_ms` identifies host input cost;
it is not a separate measurement of every remaining user/host phase.

## Overlay management and incremental persistence

Inspection overlays discard accumulated combat time. `Simulation.flush_management`
uses the same domain validators as tick-bound commands for equipment, builds,
crafting, town economy, stash, protection and allocation operations, plus Stop.
Combat, world transitions, pickups/drops and potions remain queued until a tick.
`Application.flush_management` observes ownership and persists changed state
without advancing damage, cooldowns, regeneration, movement or the simulation clock.
Programming retains its existing live, pause and single-step modes.

The repository batches owned affix reads and retains unchanged rows during saves.
Slot and preset replacements release uniqueness before insertion inside the same
transaction. Run-history comparison uses a one-character committed checkpoint,
checked against the database character timestamp; unchanged history requires no
run query, while changed IDs are read in batches of at most 900. Fresh repositories
fall back to complete comparison. Successful load/commit acknowledges the checkpoint;
rollback does not.

A separate one-character validation checkpoint retains fully validated immutable
run records after successful load or commit. Saves skip the history checks only
when every record is the same object, the character and class match, and the
entered-run bound has not decreased. Changed history still checks duplicate IDs
and run numbers across the whole history, then validates each new or replaced
record. Reused records must be identical objects from the acknowledged checkpoint,
with the same character and class and an entered-run bound that has not decreased.
Every load and standalone validation checks all records; all other save fields
are validated on every save. Run comparison also skips field comparisons for
identical records, retaining value comparison for replaced records. Rollback never
acknowledges new history. Full history still resides in memory, and loading or
changing it retains work proportional to its size.
