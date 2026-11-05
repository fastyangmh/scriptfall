# Scriptfall architecture

Scriptfall is an offline Python 3.12+ ARPG. The current application version is
`1.0.0rc4` in `src/scriptfall/version.py`; scripting API 1.0 is independent.

## Desktop responsibilities

`ui/app.py` is the composition root: it resolves the session and assembles the
desktop. `host_state.py` separates session, view, input and frame state, with
explicit factories for restarts. `host_input.py` owns event routing and nested
decisions; `host_frames.py` owns fixed-step scheduling and post-command rendering.
These modules submit the same authoritative commands and reuse one post-tick
snapshot for a frame. `lifecycle.py` handles partial assembly and shutdown:
each cleanup is attempted even if an earlier one raises, including final save,
database release and pygame shutdown. Exceptions retain their chained causes.
The native controls driver uses the scoped `host_state.current_host()` context to
observe active panels, without scanning GC objects or reading caller locals.
The context remains available during cleanup and is released even on failure.
Render profiling hooks the rendering module directly, including hooks installed
by a controller after desktop assembly.

Application receives the already initialized `SaveRepository`; only the
repository maintains loaded timestamps and committed run acknowledgements.
Preference-field validation is a public operation beside the immutable save
values, shared by Application and persistence. The bounded `Console` implements
the writable text-stream contract, including closed-state checks and idempotent
close; a player closing it does not close host stdout or mask a callback failure.

## Simulation and command boundary

Manual input and trusted local Python submit immutable intentions to the same
bounded FIFO command queue (`game/commands.py`). The fixed 60 Hz simulation
(`game/simulation.py`) validates and applies them. It publishes detached immutable
snapshots for pygame rendering and scripting reads. Rendering and Python reads
do not advance simulation time. The domain imports neither pygame nor SQLAlchemy.

Commands validate payloads and detach coordinates; casts, movement, interactions,
loot and build changes obey authoritative range, geometry, resources, cooldowns,
visibility and ownership. Latest movement intent wins within a tick. Manual movement
cancels pursuit; Attack defaults to pursue=True and repeats the basic action for
Python. Manual Attack(pursue=False) validates and executes once, preserving the
held direction without pursuing. Explicit casts do not pursue. There is no separate Python combat or persistence path.

A tick snapshots its initial intentions and removes each from the queue immediately
before execution. Unprocessed intentions still count against capacity; commands
submitted during execution follow them and wait until a later tick. A successful
dungeon exit ends the command pass so Application records the completed run before
a queued next entry. Rejected exits continue the pass. Entry followed by voluntary
retreat also spans two ticks, preserving both run-history boundaries.

`game/dungeon/interactions.py` keeps world actions behind `WorldActions.execute`.
That boundary checks the living actor, validates entry options, resolves the target
and applies shared range/geometry checks before dispatching object interactions.
Private handlers own exploration, entry, completion, abandonment and individual
object effects. Event choices take precedence over the target's ordinary action.
Rejected commands retain the resolved target for portal-specific Evade cleanup;
the same boundary reports the rejection. Completion rewards and voluntary retreat
remain separate handlers, while both use the simulation's town cleanup.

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

`game/seeds.py` owns the supported signed 64-bit seed range and rejects booleans
and non-integers. Simulation construction, launch options, entry validation and
save mapping use that boundary before creating persistent state. Implicit entry
uses the character seed plus the number of entered runs, wrapping within the
signed range at overflow. Ordinary seeds keep their previous value and RNG
streams. Both town Trial previews use the same next-run calculation as entry.

Items retain exact rolled affixes, ownership and Legendary IDs. Inventory/equipment
revision invalidates cached power effects. Normal enemy slam/chant preparation uses the existing small AI and simulation clock.
Two-member encounter tables substitute roles; bounded density profiles add up to
three ordinary melee enemies at tiers 8–10 and Trials 11–15; warning
circles and observable effects feed both rendering and scripting. See
[monster roles](docs/gameplay/MONSTERS.md). Maps own collision/discovery and seeded
room/corridor content; navigation and interactions use domain geometry. Challenge,
progression, crafting and training components compose the same simulation.

Line-of-sight obstruction checks are reciprocal: both ray directions must pass
wall, closed-door and diagonal-corner checks. Reversed queries share one bounded
cache entry; closed-door state is part of its key. Discovered terrain is not a
promise of current actor visibility. Four-neighbor pathfinding remains separate
from the line-of-sight check used by combat, interactions and movement skills.
Ordinary enemy hits revalidate living source/target, range, cooldown and current
geometry in `Simulation._enemy_attack()` after AI movement. A newly blocked ray
does not consume attack RNG or recovery and cannot trigger damage or on-hit effects.

`World.visible()` remains a physical range/line-of-sight query independent of
player fog. For dungeon disclosure, `Simulation._can_observe(position)` also
requires the position's tile to be discovered; current sight is limited to 112
world units. Enemy views, first-discovery events, Explore interruption and
identity-bearing combat/reward feedback share this boundary. Hazard views check
the warning's position, not the caster's visibility, so a visible warning from a
hidden caster remains available to the HUD and scripts. Minion positions use the
same disclosure check, while owned health and identity remain readable. The
helper does not discover terrain. Event/log redaction does not decide AI,
incoming damage, Guard, Counter or retaliation eligibility. Historical frozen
events retain the facts observable when they were published.

Known terrain, current sight and reachability are distinct. The scripting
`world.is_visible()` query checks the known map's geometry within the same
112-unit distance limit; `world.path_to()` uses known walkable terrain. An
observable enemy is not a promise of a navigable route to its position. Reads
never extend discovery to manufacture a path or emit a first-discovery event.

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

Warrior/Ranger/Mage have ten actives and nine passives each. Rogue/Martial Artist
have ten actives and eleven passives each. Summoner/Knight/Barbarian/Assassin have six actives
and four passives. The earned point budget is two per character level, with ranks 1–10 and
one authoritative 5×5 gem board per character. `game/gems.py` owns footprints,
placements, orthogonal links, inventory and shape variants. The equipped roster comes
from socketed skill gems. Four quick bindings point into that roster for manual use.
Living characters learn, rank and rearrange gems in town. Ordinary attack remains
available even when its skill has no socket. Both script and manual casts use the
same resolved definitions and combat checks as gem autocast.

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
migrations; domain objects contain no ORM state. Current save schema is **17**,
computed by the migration registry. It stores gem placements, bindings, inventory,
shape variants, Ash and autocast preference, together with points and ranks along with characters, exact gear and Set identity, Gold, consumables,
materials, unlocks, progression,
settings and run history. Final stats are recomputed after restore.

Application construction and restart share `_restore_simulation()`, which restores
the character, applies current loot preferences and attaches the transaction-save
adapter to economy, talents, attributes, paragon, presets, skills and stash.
The adapter saves the application's current simulation; each initiating domain
retains ownership of rollback. Restart must save successfully before discarding
the old encounter and replacing the simulation, so a transient save failure leaves the
current encounter available. Restart and close share transient teardown for
Evade, class mechanics, minions, the objective and queued commands. Close runs
that teardown and closes the database even when saving reports failure.

Active dungeon and transient combat/editor-runtime state are not durable saves;
characters resume safely in town. Transaction failure retains the previous durable
commit and logs/retries pending ownership work. Save preflight checks schema and
integrity, retains one coherent `.db.bak` before migration, and exposes recovery
for unsupported/corrupt data without resetting it. Legacy imports validate a
staged SQLite copy and retain the source. Full audits validate global preferences
even when no characters remain; invalid settings reject an import before its
destination database is published.

Title/character selection creates a fresh simulation/runtime on each selection.
Named UUID characters own separate strategies and progression; settings are global.
Character autosaves, transactional gameplay, restart and close write only preference
fields changed locally or explicitly selected by the host. An unrelated save from
another character cannot replace the last committed value of an untouched field.
Settings and Controls carry their actual field selection even when the chosen
value equals the current session's value. Different fields merge; the latest
successful explicit write to the same field wins. Failed commits retain pending
field intentions for retry with the latest local values, alongside the existing
character rollback and stale-reader checks. Creating a character initializes only
missing preference rows and preserves existing global values. A repository caller
that omits `preference_fields` retains the explicit whole-preferences write API.
Running hosts retain their local presentation and loot settings; this is durable
field merging, not live synchronization between windows. Reopening reads the merged
global preferences, and ordinary saves do not add a global-preferences refresh.
`paths.py` resolves package resources and external writable player data. Existing
scripts are preserved; packaged apps never write user state inside the bundle.
An explicit character ID without `new=True` always loads an existing character,
including when the database is empty. `MissingCharacterError` retains its type
through repository load/save/delete error wrapping. If a save confirms that a
loaded character was removed, Application becomes permanently invalidated,
disables save retries and halts the simulation's current and queued commands.
The host stops Python and gameplay while retaining editor access and dirty-buffer
exit decisions. Transient persistence failures keep the ordinary retry/exit gate;
an invalidated save returns failure and never recreates the character.
An invalid implicit active-character setting remains a save recovery error.
`character_summaries()` supplies detached immutable UUID, name, class, level,
timestamps and Gold for read-only selection; the existing four-field
`characters()` tuples remain compatible.

## Scripting runtime and catalog

`scripting/api.py` exposes immutable snapshot reads and ordinary queued writes.
`scripting/runtime.py` loads trusted local Python and calls `update()` normally at
10 Hz. Callbacks must be synchronous: async/generator functions and deferred
results are rejected within the command transaction instead of being reported as
successful work. Source reads enforce the byte limit even if an external writer
changes the file after its revision was inspected. Runtime and editor accept an
optional initial UTF-8 BOM; its bytes count toward that limit. Loading preserves
the file on disk, while explicit editor Save writes UTF-8 without the signature.
States are Stopped, Running, Paused and Error. Successful callbacks commit
command batches; failures discard them. Nested callbacks validate their complete
merge before extending the parent batch, so a caught child failure cannot leave
partial intentions in a successful parent. Failed reloads retain the healthy module
for explicit recovery, while errors suspend execution. Simulation pause and script
pause are separate controls.

Each runtime owns a private player-module identity. `_execute()` temporarily
registers the candidate or active module in `sys.modules` for standard dataclass
and annotation lookup, then restores the preceding registration in `finally`.
Nested runtimes retain separate module globals; failed loads and callbacks keep
the existing healthy-module recovery and command rollback rules. Registration
does not retain inactive player modules globally between executions.

`scripting/observations.py` reuses one detached snapshot per bound read provider
within each module-load or update callback. For updates, the host primes the bound
player provider before the user execution timer starts; module-load reads and
independent providers remain lazy. The scope starts inside `ScriptRuntime._execute`
and is reset in `finally`, including errors and deadlines. See
[execution budgets](#read-caches-and-execution-budgets) for what the timer measures.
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

`ui/launch_options.py` owns CLI definitions and the data-directory, legacy-source
and initial title-screen policies. Bootstrap and full parsers share the definitions
of `--user-data`, `--database`, `--script` and `--frames`. Bootstrap reads only those
options before logging and recovery are available; the full parser remains inside
the host launch flow. `--auto`/`--no-auto` and `--log`/`--no-log` use an unset value
to distinguish retained preferences from an explicit override. Returning to Title
forces a fresh selection even when the original CLI requested direct play or
training.

`ui/app.py` owns session startup/recovery, the event loop and fixed-step accumulator.
`ui/programming_window.py`
owns a lazy native pygame-ce SDL window, surface, visibility and window identity.
It shares `ProgrammingUI`, `CodeEditor`, runtime, command queue and simulation with
the main game. Initialization failure logs a warning and uses the embedded fallback.

Window-aware routing precedes gameplay handlers. Held movement requires game focus;
programming focus consumes coding keys. SDL text input follows the focused editor.
F4 opens/focuses programming. F5 runs the saved file; F6 pauses/resumes scripts; B opens the Skills section of the character workspace with game focus. F9 stops automation.
F7/F8 pause/step simulation independently.

Hiding programming retains unsaved buffer, undo/redo, scroll and runtime state.
Command/Ctrl+S saves atomically, with external-edit conflict protection. Quit saves
game state and closes both windows, but does not implicitly save editor buffers.
Validated size/position/tab preferences use the shared settings store.
Secondary rendering runs at 15 Hz while idle and repaints on input/resize.

Presentation consumes snapshots/events for camera, pixel assets, animation, VFX,
audio and bounded feedback. Projectiles visualize already resolved damage; animation
never controls combat timing. Scene changes use ordered transition event IDs to
exclude outgoing combat effects and sounds even when commands share a tick;
current-scene effects and character-level notices retain their normal handling.
`ui/game_screen.py` composes main gameplay on a
1280×720 surface. Its 360×210 scene scales into `(16, 16, 936, 546)` with
nearest-neighbor pixels; HUD text renders separately with antialiased 16/18-pixel
fonts. Essential world labels project onto the enlarged scene. The main window
defaults to 1280×720 via `display.game_window_size(2)`; persisted scale
values 1/2/3 select 640×360, 1280×720 and 1920×1080 without a settings migration.
`DisplayTransform` uses the complete aspect-preserving fit, including fractional
enlargement, with nearest-neighbor pixels and centered letterboxing. Its pointer
inverse uses the exact rendered rectangle. Logical-canvas changes do not trigger
physical window resizing; only explicit window-size/fullscreen settings or native
user resize do. Embedded Programming retains its legacy 640×520 combined canvas
fitted in the current window; it does not use GameScreen. The detached window
retains its independent native geometry.

GameScreen owns the right sidebar, bottom vitals/skill/Potion/Evade controls and
the interaction/runtime strip beneath the scene. In town, active or recorded
dummy measurements show DPS and elapsed time in a fixed panel beside the
interaction prompt, independent of sidebar scrolling and new feedback.
`ui/game_info.py` supplies the
complete snapshot-derived information used by the scrollable sidebar and paused
World details. Sidebar scrolling is live and read-only. World pointer conversion
first inverts the complete presentation fit, then the scene rectangle offset and
scale; sidebar controls and letterboxes never produce world input. Button drawing
and hit testing use the same controls and current keymap labels.
Shared pixel wrapping measures complete candidate words first and splits only
overlong tokens character by character. This avoids repeated font measurements
on each HUD frame while preserving complete IDs, CJK text and explicit newlines.

`ui/character_workspace.py` owns one 1280×720 character surface and the seven
sections Overview, Inventory, Skills, Attributes, Presets, Paragon and Talents.
I selects Inventory and B selects Skills, even when another section uses the same
underlying ItemPanel or BuildPanel controller. Only a fresh press in the requested
section closes Character; switching sections keeps world and Python paused.
[ / ] cycles that outer section list;
Tab/Shift+Tab stays within the selected section. Searches, names and pending
management confirmations own events before section navigation and cannot be
abandoned by a header click. The workspace shares the existing management pause
contract: simulation and Python remain frozen while permitted commands validate,
apply and save without advancing time.

`ui/character_overview.py` reads detached snapshots to show all nine gear slots,
all final stat groups and the four quick bindings in parallel. Selection changes the
same-page, scrollable details region; management actions submit existing domain
commands or select a workspace section. Other sections reuse the existing
480×270 Inventory/Build controllers in a 960×540 pane at (16, 88), alongside a
persistent stats/skills or equipment summary. `ContentTransform` maps physical
pointer coordinates through the workspace fit, pane offset and 2× enlargement;
header gaps, sidebar and letterbox never act on the embedded management pane.
Each presentation retains one transparent minimap tile layer for its latest
immutable map view, drawing-area size and legacy/centered geometry mode. A new view after discovery, door
or map changes, a changed size or geometry mode rebuilds the layer; player and
object markers are drawn fresh each frame. Unmapped scenes clear the layer, and
replacing it releases the previous view. Fractional tile projection rounds in
canvas coordinates before translating into the cached layer. Custom rectangles
center map contents within their border; relocating an equal-sized area reuses
the layer. The default legacy rectangle preserves its existing pixel geometry.
See [art direction](ART_DIRECTION.md) for scaling and asset conventions.

## Town services and ownership transactions

`game/town.py` defines NPC identity, role, position, range and services. Town
objects reuse world discovery, `Interact` and geometry. `require_service` guards
crafting and merchant operations independently of panel visibility.

`game/economy.py` owns the integer Wallet, fixed offers, prices and validated
buy/sell transitions. `enhancement.py` owns bounded costs and original-base stat
scaling; `consumables.py` owns quantities, cooldowns and healing commands. Gold and
materials share ground discovery/pickup authority with equipment while remaining
independent of inventory capacity and equipment display filters. Gold generation
uses a separate seed without consuming combat or equipment RNG.

Purchases, sales, crafting, enhancement, protection, stash and build operations
validate before mutation and use the Application persistence callback. Failures
restore exact canonical items, slot positions, balances, library, sequences,
modifiers and vitals. Success events follow successful persistence. A provisional
transaction is never added to the ordinary autosave retry queue for replay.

`ItemSystem.stash` has 60 character-owned equipment slots beside 30 carried slots.
`DepositItem`/`WithdrawItem` carry the issuing character ID and validate town,
proximity, geometry, source and capacity. Each canonical item has exactly one
carried/equipped/stashed location. Corrupt, duplicate or foreign ownership fails
load instead of being discarded. Stored gear contributes no equipped effects.

`game/item_safety.py` calculates pure sale/salvage quotes. Explicit IDs are bounded
by carried capacity. Quote equality checks current item facts, access, protection,
character and economy/crafting sequence. A batch applies aggregate rewards and
persists once; failure restores the whole batch. Protection blocks sale/salvage
without changing stats or acting as a universal item-loss lock.

`organized_items` and the UI's `Organization` produce detached sorted/filtered
rows. Rendering, focus and actions resolve the same stable IDs. Sorting and
scrolling retain valid selections; filtering/removal clears hidden IDs. New items
never silently join a pending quote. Character/service changes clear UI selections
and pending decisions. See [economy](docs/gameplay/ECONOMY.md).

## Growth, presets and transient combat state

`game/progression.py` owns normal XP thresholds and growth through level 40.
`Simulation.grant_xp` applies the normal portion of an award before sending cap
overflow to character-local Paragon. `game/paragon.py` owns finite thresholds and
investments through level 20. Dummies grant no XP. Allocation previews use the
same final-stat resolver as execution and do not draw RNG or spend points.

`game/attributes.py` owns class allocation profiles and level-derived budgets.
Attribute and Paragon modifier layers feed `CharacterStats` exactly once.
Allocating/resetting clamps absolute HP/resource downward without healing or
resetting cooldowns. Their commands revalidate living-town eligibility, budgets
and caps at execution and roll back on persistence failure.

`game/talents.py` owns immutable path/node definitions, point accounting and pure
skill/stat preparation. Conditional action/command tokens are bounded transient
state. Talent and class effects use the shared damage/preparation pipeline;
Talents introduce no separate combat engine, skill slot or persistent timer.
Successful build changes reconcile affected windows after persistence.

`game/presets.py` owns up to three immutable, character-owned named recipes with
attributes, learned ranks, ordered skill slots and captured Talents. Optional
exact equipment references live in the same versioned JSON recipe.
`game/preset_equipment.py` plans final inventory/stash/equipped locations without
mutation: incoming items free storage, then displaced items use inventory and
stash in fixed slot order. Full apply installs the final ownership/build under one
transaction; Build-only mode keeps current gear. Missing exact items reject full
application without substitution. Protection, current rolls/enhancements and
Paragon progression stay current; scripts are never changed by preset application.

Supported older recipes without Talent data preserve current Talents; a captured
empty recipe intentionally clears them. Missing equipment data means Build only.
Well-formed future-invalid content remains inspectable; malformed structure is
rejected. Migrations remain append-only even when current documentation is cleaned.

## Input ownership and manual combat

`ui/bindings.py` owns defaults, validated overrides, action IDs and input contexts.
`GameKeys` separates held arrows from edge-triggered actions. Window focus,
confirmation/rebinding, text entry, current panel/focus and gameplay form the
ownership order. A consumed event cannot act on the world. Transitions clear held
manual movement and suppress held tokens until release; they do not cancel
unrelated script navigation. Editor text uses TEXTINPUT; navigation uses KEYDOWN.
SDL text input starts/stops only on ownership transitions, preserving composition.

Arrow movement is fixed. Combat actions and supported mouse buttons can be remapped;
labels and generated [controls](docs/controls/CONTROLS.md) derive from bindings.
Management uses Tab/Shift+Tab for focus, brackets for pages, Enter for actions and
Esc for the innermost cancel. Programming uses Ctrl/Cmd+Tab for its top-level tabs,
leaving ordinary Tab/brackets available to code. Search, names and pending decisions
retain ownership before section switching. Inventory search exposes Done in its
owned bottom row and hides destructive/protection/ring controls. Merchant/Forge
quotes block service tabs/shortcuts until explicit confirm/cancel; switching
cannot silently discard them. No keypress scripting API is exposed.

`ManualCombat` retains selected target, facing and bounded ground-aim distance.
Tab/Shift+Tab or Z cycles living visible enemies by distance/ID; dead or occluded
targets clear. Single-target actions can fall back to the nearest visible enemy.
Directional skills use movement, selected target, then facing; ground skills use
the selected position or bounded facing aim. Evade uses movement then facing.
Shift+skill or a remapped mouse combat action explicitly uses a valid world pointer.
Sidebar controls and letterboxing cannot become world coordinates.

Manual attacks execute once without pursuit; floor clicks produce no movement.
Item/object clicks still validate range and geometry. Pickup orders use distance,
then currency/materials before equipment at equal distance, then stable ID.
Python Attack retains pursuit/repetition. Held manual arrows defer Python callbacks;
manual commands own their tick and missed callbacks are not replayed on resumption.

Normal Quit, Return to Title and main-window close use a shared dirty-buffer
Save/Discard/Cancel guard across both windows. Save uses the conflict-safe atomic
editor writer; failure retains the dialog and buffer. Hiding Programming retains
its buffer. Forced termination and diagnostic `--frames` shutdown do not guarantee
unsaved editor preservation. Native input checks must state their actual input
source and distinguish SDL injection from physical keyboard/IME interaction.

## Management pause and persistence scheduling

Character sections, World details, town services, Settings and Pause discard
accumulated combat time and pause Python. `Simulation.flush_management` applies
permitted equipment/build/crafting/economy/stash/protection/allocation commands,
plus Stop, through ordinary validators. Combat, movement, pickups, world transitions
and Potions remain queued until a tick. Closing resumes without catch-up. Dungeon
event decisions retain a live simulation but own manual input. Programming keeps
its independent live/pause/step controls.

Application tracks observed revisions separately from the last durable revision,
including sub-level normal XP. Failed ordinary autosaves retain pending state and
retry the latest live snapshot after 60 simulation ticks or one second of host
time. Management passes also retry while ticks are paused. Identical repeated
errors are suppressed and the HUD indicates pending persistence. Idle frames do
not save; transaction rollback remains distinct from this deferred retry policy.

Save and run timestamps use a per-session increasing floor initialized from the
loaded last-played timestamp. New values use UTC; repeated or backward wall time
advances the previous value by one microsecond. During a clock correction these
values preserve logical save/run order and may stay ahead of the corrected wall
clock until it catches up. Repository stale-save checks compare aware datetimes,
including accepted timezone offsets. The exact loaded-timestamp check
still rejects another session's newer character state. Simulation time is unchanged.
Loaded values normalize to UTC before range checks; unrepresentable values or an
exhausted UTC revision range enter recovery before starting a session.

Repository saves batch owned affix reads and retain unchanged rows. Unique slot
and preset constraints are released before replacement inside the transaction.
A one-character committed history checkpoint, checked against the database
character timestamp, avoids unchanged-history queries; changed IDs use bounded
batches. A load acknowledges the character timestamp, known identity, committed
runs and validated history only after its read transaction exits successfully.
A failed read commit preserves all prior acknowledgments, so retrying an older
state cannot overwrite another session's newer progress. Successful save commits
advance their checkpoints; rollback does not.

Run validation reuses only identical immutable records from the acknowledged
character/class checkpoint when the entered-run bound has not decreased. Changed
history still checks duplicate IDs/run numbers globally and validates new/replaced
records. Loads and standalone validation check every record; other save fields
are validated each time. Full history remains in memory, so loading or changing
it retains work proportional to its size. Stale readers cannot overwrite a newer
committed character.

## Read caches and execution budgets

Skill catalog previews share one immutable preparation context per catalog pass,
while preserving per-skill conditions. Active Set derivation keys on equipment
contents/class; actual values invalidate it through mutation and rollback.
Snapshots and public API observations remain detached and immutable.

For update callbacks, the host primes the bound observation provider inside the
observation/command scopes before starting the 100 ms user timer. Bounded command
commit also occurs outside that timer. Top-level module execution and independent
lazy providers retain their own observation behavior. Scope teardown and failed
batch rollback run on errors. `last_observation_ms` records input preparation;
`last_execution_ms` covers the whole boundary, including host work.

The per-callback tracer enforces script-origin line limits and restores prior
tracing/timers. Automatic cyclic collection is deferred during bounded user
execution, then its prior policy is restored. Explicit script `gc.collect()` is
still timed; reference counting continues. These limits do not imply a fixed
frame-time cap or isolation of arbitrary trusted native code.

## Run-local objectives and presentation facts

Normal dungeon objectives keep bounded run-local IDs/counts in WorldState.
A dedicated selection/placement stream leaves other generators independent.
First-death authority and Interact update progress; completion unlocks the exit
without a second reward pipeline. Snapshot exposes only aggregate ObjectiveView
and fog-filtered seal/object/event views.

The remappable `restart` input keeps its saved action ID: during living dungeon
gameplay it submits `ReturnToTown`, also exposed as `world.return_to_town()`.
The command validates the living dungeon state and returns through the current
simulation without restarting Python or restoring a character. It retains earned
XP/possessions, heals/refills the player and clears run-local encounters, ground
loot, minions, navigation and effects. It marks the run failed and emits one
`run_failed` with `reason='returned_to_town'`, without `player_died`. Run history's
`returned_to_town` remains a completion marker and stays false for this retreat;
no clear, unlock or completion bonus is granted, including when the exit is active.
`ExitDungeon` and exit interaction keep their objective, range and geometry checks
and normal completion pipeline. Living town/training R is a no-op; dead-player
R retains the existing host restart, and panels/editors retain input ownership.
Manual return pauses a running Python runtime while preserving its script state
so it cannot immediately re-enter a dungeon; F6 resumes. The scripting API leaves
automation state unchanged. A successful return drops later commands from the
pending queue so stale dungeon actions cannot execute in town. Presentation shows
this outcome as an abandoned run with no clear; death labels, damage causes and
the death sound are reserved for actual death.

Death emits one `player_died` and, during a dungeon, one `run_failed` before town
cleanup. Context retains the preceding run and known cause/layout facts without
revealing unseen identities. EventBuffer lifetime type counts survive bounded
detail eviction and reset with a new simulation. Public event history stays
bounded and is not a durable death ledger.

Presentation feedback covers the active catalog. Animations represent resolved
facts; they never delay authority. All nine classes use class/type/level-eligible
Legendary drops, with a Rare fallback when a restricted table lacks a compatible
weighted base. See [class mechanics](docs/gameplay/CLASS_MECHANICS.md),
[objectives](docs/gameplay/DUNGEON_OBJECTIVES.md) and [art direction](ART_DIRECTION.md).

## Packaged resources

`tools/build_release.py` packages current guides, required notices and generated
example resources. `tools/prepare_release_assets.py` prepares source/rebuild
delivery. Package resources stay under `src/scriptfall/resources/`; writable user
data stays outside the bundle. Root/docs/tool/example guides keep their relative
link structure. Source paths not shipped as guide files are code-formatted rather
than linked. See [distribution obligations](LGPL_DISTRIBUTION.md),
[rebuilding](RELINKING.md) and [the tool guide](tools/README.md).
