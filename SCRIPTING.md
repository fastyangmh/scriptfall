# Playing Scriptfall with Python

Observe the world, change your strategy, run it, and inspect the result. All examples
use public facts and ordinary gameplay commands. Python is a controller; movement,
combat, resource costs, cooldowns, range, geometry, tier locks and ownership remain
simulation rules. `scriptfall.api_version` is `"1.0"`. Existing API names are retained.

[Equipment Sets](docs/gameplay/SETS.md) expose immutable `item.set_id`, piece/name
facts, `player.equipment_sets()` and `player.active_set_bonuses()`. Ordinary equip
commands activate thresholds; `skill_ready()` includes set resource discounts.

Use [Start coding](#start-coding) and [Examples](#browse-maintained-examples) for
the editor workflow, [Lifecycle](#lifecycle-errors-and-reload) for failures/reload,
and [immutable views](#api-discovery-and-immutable-views) for observation rules.
The [generated reference](API_REFERENCE.md) lists exact signatures. Later sections
cover [builds](#skill-gems-the-board-and-spellcasting), [presets](#saved-build-presets),
[Paragon](#paragon), [Talents](#class-talents), [events](#optional-dungeon-events)
and [item transactions](#item-protection-and-bulk-salesalvage).

## Start coding

In a packaged app, create or Continue a character from the title. Open Programming
from the Escape menu (or F4), save with Ctrl+S, then Run with F5. No terminal or
separate Python installation is needed. You can skip the introduction and play
manually. The visible Running state confirms that your strategy is active.

`world.nearest_enemy()` finds a visible enemy; `world.items()` inspects known ground
loot, and `player.inventory()` inspects carried gear. An error pauses your script
and shows its traceback in the programming UI while the game remains available.
Correct the code, Save, then Run again. The first example below demonstrates
`update()`, the function the game calls repeatedly while your script is Running.


Launch `.venv/bin/python -m scriptfall --editor --console`. F4 opens/focuses the separate Programming Window and its
file-backed editor, F5 runs/reloads the **saved** file, and F6 with programming focus pauses/resumes Python.
The default file is `<user-data>/scripts/<character UUID>/player.py`;
Diagnostics shows the user-data directory. `--script path.py` selects another normal
UTF-8 Python file, with or without its optional UTF-8 byte-order mark (BOM).
VS Code, vim and other external editors remain supported.

A missing file receives the small basic-combat starter. Existing files are never
replaced when creating a character or launching the game. This repository's existing
`player.py` is retained for compatibility; the complete educational bot is also
available explicitly as `scripts/examples/08_full_bot.py`. Beginners can select
Basic Combat using F11 and then explicitly save, or choose a new `--script` path.

```python
from scriptfall import player, world


def update():
    enemy = world.nearest_enemy()
    if enemy:
        player.attack(enemy)
```

`update()` normally runs every six simulation ticks (10 Hz). Commands take effect
on the next simulation tick. Define a synchronous function: `async def`, `yield`,
and callbacks returning an awaitable or generator are not supported. The runtime
reports these as Error and discards that execution's staged commands; it never
silently treats deferred work as a completed update. Correct the function and
use F5 to retry, or recover a previously healthy module through the normal
[reload controls](#lifecycle-errors-and-reload).

The host prepares one detached bound-game snapshot before
timing the callback, then shares it for that callback's public reads. The default
script budget remains 0.1 seconds/20,000 traced lines; sleeps/runaways and failed
command batches retain their limits. Host snapshot preparation and bounded command
commit run outside timed user execution; total callback timing includes host work.
Automatic cyclic collection is deferred until timed execution completes, then its
previous policy is restored. Explicit player `gc.collect()` remains timed. Snapshot scopes are
released after success or failure; they never persist across callbacks. The shared queue validates payload types/shapes and
detaches coordinate lists into numeric tuples, so malformed API arguments become
readable script errors instead of failing later inside the simulation. Reading after `player.equip()` still reads the current
snapshot; return and inspect the result on a later update. Attack pursues a visible
target and repeats the class's basic skill. Explicit casts do not pursue targets.

## Browse maintained examples

Open Programming with F4 and choose **Examples** or press Cmd/Ctrl+O.
Cmd/Ctrl+Tab (Shift reverses) cycles all five Programming tabs. The toolbar
exposes Save, Run, Pause/Resume Python, Stop, Pause/Resume game, Step, Template and Examples.
The embedded fallback uses the same controls on a 640×520 logical canvas fitted
inside the current game window, without resizing that window. Click
**Examples** in the editor header. Type in Search, press Enter to finish typing,
and click the category/class filters to cycle them. Tab/Shift+Tab moves through
Search, Category, Class and List; Left/Right changes the focused filter. Class filtering also includes
class-independent lessons. Select a row by clicking it, or use Up/Down and Enter.
Preview shows the stable example ID, purpose, class, prerequisites and read-only
code. Use the wheel or Up/Down/PgUp/PgDn to scroll. The visible Back button
returns from preview to the list, and from the list to Editor. Load has its own
button and retains the separate confirmation. Only fully drawn list rows can
be selected; the empty space below them has no action.
Search typing consumes programming input, including gameplay and runtime shortcuts.

**Snippet** means a teaching policy to combine with your own combat/navigation;
**standalone** means an intended complete strategy, with the limitations listed
in its metadata and code. Neither label guarantees success for every character.
Unknown minimum levels are marked as unspecified. Intended-build unlock levels
are suggestions for class strategies that can fall back to available skills;
the two Summoner strategies require their explicitly listed equipped loadouts.
The level-one Summoner needs Spirit Bolt and Summon Guard; the level-three mixed
strategy needs all four rank-one skills and two town learning points. The browser
never satisfies prerequisites for you. Some strategies configure skills/equip loot
when you later run them; review the code first. Economy snippets can spend resources
or salvage items only when run through ordinary gameplay authority.

**Load** opens a confirmation naming the example, then replaces only the current
character's editor buffer. It preserves the script path and is one undoable edit.
A dirty buffer uses the existing **Save / Discard / Cancel** guard. Save must succeed
without an external-edit conflict before replacement; failures retain the old
buffer. Discard is explicit; Cancel preserves the document and runtime. The dirty
marker compares the resulting buffer with the last saved file. Reading, previewing
and loading never execute code or write the selected example or user script.

After loading, switch to Editor: **Save** writes the current script; **F5 Run/Reload**
loads the saved file and starts it. Existing Running scripts also watch saved-file
changes, so Save can reload a running script on its next callback. Pause/stop first
if you want to inspect a saved revision before execution. Browsing/loading does
not change Python or simulation pause policy; preview shows runtime state. Pending
loads are canceled when leaving the browser, hiding the window or changing the
character/session. Existing character-switch dirty-script protection still applies.

Source and packaged apps read the same generated allowlisted resources: 52 examples
and their single canonical catalog in `scripts/examples/catalog.json`. The bundled
`build_strategy` and `loot_filter` helpers are generated from their maintained
repository sources, so examples 09–12 and 14 need no checkout imports. There is no
filesystem picker or automatic import during discovery. These remain trusted local
Python, with execution limits rather than a security sandbox.

## Controls and layout

| Control | Effect |
| --- | --- |
| F4 | Open the Programming Window, or focus it if already open |
| Cmd/Ctrl+S inside editor | Save script atomically; does not run it |
| Cmd/Ctrl+Shift+S inside editor | Explicitly overwrite an external edit after a conflict warning |
| Cmd/Ctrl+R inside editor | Reload saved file; unsaved changes require Save / Discard / Cancel |
| Cmd/Ctrl+D inside Programming | Open the complete read-only debug snapshot; Esc/Close returns |
| Cmd/Ctrl++ / - / 0 inside editor | Increase / decrease / reset code text size; 10–28 px, default 14 |
| F5 | Run/reload saved script; resets module globals on successful load |
| F6 | Pause/resume automation; Error can resume the retained healthy module |
| F7 | Pause/resume simulation independently of Python state |
| F8 | Pause simulation and advance exactly one tick, including one Python update if Running |
| F9 | Stop automation and cancel pending commands/movement |
| F10 | Open/select the API tab; [ / ] changes category; arrows/PageUp/PageDown scroll |
| F11 inside editor | Cycle Empty, Basic Combat, Loot Hunter, Dungeon Explorer into buffer; Ctrl+Z undoes |
| Backtick | Open/select the Console tab |
| F12 | Open/select the Events tab |
| PageUp/PageDown with only console focused | Scroll console history |
| Ctrl+A/C/X/V/Z inside editor | Select all, copy/cut/paste selection, undo; uses the system clipboard |
| Arrows/Home/End/PageUp/PageDown | Move cursor; Shift extends selection |
| Enter | Newline with simple indentation |
| Tab / Shift+Tab inside editor | Indent / unindent selected lines; one undoable edit. Without a selection, Tab inserts four spaces and Shift+Tab unindents the current line |
| Mouse click / wheel | Position cursor / scroll text; Shift+click extends selection; Shift+wheel or horizontal wheel scrolls long lines and filename |
| Left-button drag in editor body | Select text across lines in either direction; clamp to visible text edges |
| Ctrl+S outside coding panels | Save character |
| L | Toggle gameplay log messages in the scrollable sidebar information |
| Escape | Game focus: pause menu; programming focus: hide programming window |
| Ctrl/Cmd+Shift+Z (or Ctrl/Cmd+Y) | Redo an undone editor change |

The generated [controls reference](docs/controls/CONTROLS.md) lists current defaults.
Controls in title/pause menus or Settings lets you remap gameplay keys and supported
Mouse 2/3 combat/world actions. Enter captures then confirms; Esc cancels; Delete
previews reset-one and R previews reset-all. Conflicts reject the proposal without
changing other actions. Bindings persist globally by stable action ID. Fixed
arrow movement, menu arrows/Enter/Esc and Programming shortcuts preserve recovery and text editing.
Old movement overrides migrate to fixed arrows. Only invalid/conflicting entries
are repaired; legal custom controls and other preferences survive.
Main-window modals consume Programming shortcuts before window routing. Search
and rename fields own text entry, including gameplay keys.

Typing in the Programming Window never moves the character or triggers skills.
Focus the game window to restore manual keyboard and mouse controls. The Editor,
Console, API and Events tabs share the same editor state, bounded logs and runtime.
F11 still offers templates in the Editor tab. Examples are available through the Examples tab.
The Editor status area shows save errors, external conflicts and whether the buffer is
unsaved; F5 always runs the saved file. Reload reads and validates before replacing
the buffer, even after choosing Discard. A failed read leaves the buffer intact.
Selection ending at the next line's first column excludes that line from block
indentation. Empty selected lines are indented; unindent removes up to four leading
spaces or one leading tab. Undo/redo restores both text and selection direction.
Dragging uses the current scroll position and code text size. Release, focus
loss, panel/modal changes, close or detach cancels the drag. Selection alone does
not change the buffer, save a file or add an undo entry.
Code text size is stored with the other preferences. Zoom recalculates selection,
caret, scrolling and pointer positions; UI chrome and gameplay text keep their
existing sizes. Full UI text scaling is not part of editor zoom.

Opening or focusing programming does **not** pause simulation or Python. Use F6
for script pause/resume and F7/F8 for simulation pause/step. Main gameplay uses
a 1280×720 presentation with native 16/18-pixel antialiased HUD text outside the
enlarged 360×210 pixel-art scene. The physical window
defaults to 1280×720; Settings sizes 1/2/3 select 640×360, 1280×720 and 1920×1080.
The complete active canvas fits that window with nearest-neighbor scaling and
aspect-ratio letterboxing. Embedded programming retains its legacy combined
640×520 gameplay/editor canvas inside the same physical window; it does not use
the main gameplay layout. Switching back to gameplay does not resize it either.
Camera/world coordinates remain unchanged.

The programming close button and Escape hide the window. Reopening retains unsaved
text, cursor/selection, undo/redo, scrolling and runtime state within the session.
Main-window close, Quit and Return to Title prompt **Save / Discard / Cancel**
when code is dirty. Save continues only after the existing atomic save succeeds;
external-edit conflicts and write failures retain the buffer. Cancel retains the
session and windows. Discard is an explicit choice. The confirmation blocks input
in both windows. Forced termination and developer `--frames` shutdown do not
guarantee preservation. F5 reads the saved file; external edits retain conflict-safe
atomic write protection and a clean buffer refreshes on reopening.

Open state, size, selected tab and safely validated position persist in existing
SQLite settings. Off-screen saved positions fall back to visible desktop
placement. Let the OS move programming to a second monitor. Fullscreen gameplay
remains fullscreen; programming stays windowed and may take focus. On a small
single display, move/resize windows as needed. If native second-window creation
fails, an explicit log warning accompanies the existing embedded editor fallback.

## Lifecycle, errors and reload

States are **Stopped**, **Running**, **Paused**, **Error**. F5 validates a new module
and starts it. Stopped/Paused do not execute or watch edits; F5 reloads them. Running
watches file revisions; Error watches for a new revision so fixing the file can
recover automatically. F6 resumes existing module globals; F9 stops execution.
Host `ScriptRuntime` also exposes `run`, `reload`, `pause`, `resume`, `stop`.
`reload` preserves Running/Paused/Stopped; a successful reload from Error becomes
Paused, ready to resume. F5 always performs Run.

A failed compile or top-level module execution leaves the healthy module installed
but enters Error, suspending Python. F6 can explicitly resume that older revision;
F5 retries disk. Runtime exceptions also suspend the revision. If the first callback of an
automatically loaded edit fails, F6 can resume the last successfully executed
strategy, including its globals. This does not roll back arbitrary script I/O or
global mutations made during earlier successful executions. A successful reload
resets globals. Normal Python tracebacks include the file, line and exception;
syntax/name/attribute/type/API errors and `SystemExit` do not stop the game. For
example, nearest enemies come from `world.nearest_enemy()`, not `player`.

Ordinary `dataclass` definitions work with `from __future__ import annotations`,
including `ClassVar` and references to script-defined types. The current player
module is registered during its controlled load/update execution, so standard
annotation introspection also works in later callbacks. Each runtime has a
separate private module identity; execution restores the previous module
registration on success, error or timeout. Reload still replaces only the player
module and resets its globals after success.

`print()` is captured only during module/update execution and appears as `[Python]`.
The host's stdout and trace function are restored even on exceptions/timeouts.
The console wraps multiline tracebacks. Debugging shows state, tick, last execution
tick/duration, execution count, queued command types, and most recent error.
No hidden entities or private AI state are displayed.

## Responsiveness and trust

**Player scripts are trusted local Python code. This is not a security sandbox.**
They retain normal imports/filesystem permissions. The supported gameplay API
provides no direct state/database mutation, but Python introspection and arbitrary
imports are not security boundaries. Only run code you trust.

Each module load/update has a 20,000 script-origin Python-line and 100 ms execution budget.
A trace catches ordinary infinite loops, including imported Python helpers called
from the script. Engine API internals are excluded from line counting.
On POSIX main threads, a restored `SIGALRM`/interval timer also interrupts ordinary
blocking sleeps and imported Python loops. The runtime avoids replacing an already
active embedding timer. Other platforms/worker threads use the trace fallback.
Output is capped at 8,192 characters per execution; saved script source and editor
opening, refresh, insertion/replacement and save are limited to 256 KiB of UTF-8
bytes (not characters), including any initial BOM. Loading or refreshing a BOM
file preserves its bytes on disk; explicit editor Save writes UTF-8 without that
file signature. U+FEFF inside a string remains ordinary content. Oversized sources
are refused without replacing the buffer or file; repair/reduce them externally
and reload with Cmd/Ctrl+R. An initially invalid UTF-8 file has a bounded
replacement-character preview; the original file is preserved and ordinary Save
refuses to replace invalid bytes. Repair externally
or explicitly overwrite with Cmd/Ctrl+Shift+S. Runtime still rejects invalid UTF-8.
Command batches are bounded by queue capacity (128). Successful executions commit ordinary
commands; failed/over-budget executions discard their command batch. A timer/trace
error enters Error and leaves the main loop able to handle input and simulation.
Nested callback success merges its whole batch in order into the parent. If the
child fails or cannot fit, none of its intentions reaches the parent; a later
parent failure also discards successfully merged child intentions.

These limits protect common accidental scripts; they do not isolate memory use,
background threads, child processes, exception/timer manipulation or native
extensions that block without returning to Python. Trace-only fallback cannot
interrupt blocking native calls. Arbitrary uninterruptible native code requires a
future worker-process design, not a stronger claim about this trusted runtime.
Use `except Exception` for ordinary recovery: bare `except` or `BaseException`
handlers can swallow a budget exception. These guards are not tamper-proof.
Imported modules follow Python's normal import caching; hot reload replaces only
the player module. Simulation time remains fixed-step; arbitrary speed controls
are not available in the current runtime.

## API discovery and immutable views

F10 browses **player / world / events / items / skills / navigation** with names,
live signatures, return types, descriptions and examples. The same catalog produces
[API_REFERENCE.md](API_REFERENCE.md); it is checked against the source in tests.
The [regeneration instructions](#api-reference-source-and-regeneration) update both
the repository and packaged references from that catalog.

Player/entity views expose frozen IDs, position, health, effects, class/resource,
progression and derived stats. Skill views include definitions (targeting, range,
resource cost), unlock level/state and remaining cooldown. `skill_ready` checks
life/unlocks/resource/cooldown and current mechanic requirements, using the same
effective cost as cast preparation for every equipped active skill. Talent,
Legendary and conditional Set discounts apply; check range and targeting yourself.
`player.cooldown(skill_id)` reads the remaining time for any learned skill,
including while unequipped. The read neither resets nor advances its preserved
timer; unknown or unlearned IDs raise `ValueError`. Unequipped skills still fail
`skill_ready()` and ordinary cast validation.
`skill.damage_type` and `skill.tags` expose actual immutable damage/shape/movement
metadata; the same values are available on `skill.definition`.

Item views include ID, rarity, item level/type, slot, base stats, rolled affixes,
final modifiers and optional ground position. `item.stats` is read-only: flat
values use stat names, fractional percentages use `*_percent` names. Equipment
is a read-only slot mapping. `player.compare(item, slot=None)` gives final stat
**deltas** for a known candidate, accounting for class primary-stat scaling and
all current modifiers. No power score, best item/skill/enemy/build helper exists.
Ring comparisons/equipment can explicitly name `ring_1` or `ring_2`.
`item.legendary_power` is None or a frozen view with ID, name, description and
class_id. Old migrated Legendaries may be powerless. Powers activate only for
their class; duplicate IDs do not stack. `compare()` evaluates ordinary stat
modifiers in the current effect context, not future power triggers.

World observations respect fog. In dungeons, an enemy is observable only when its
tile is discovered and its position is within 112 world units with unobstructed
line of sight. `world.enemies()`, first-discovery events and the enemies that
interrupt `player.explore()` use this same rule. Reading an observation does not
discover tiles or publish discoveries. Town retains its open visibility.
Items and objects require discovered tiles; discovered terrain alone does not
make a distant or obstructed enemy observable. Ground warnings use their own
position for discovery and current sight, so a warning can remain observable
even when its caster is hidden. These disclosure rules do not change enemy AI,
damage, Guard or Counter eligibility; hidden identities are omitted from feedback.

Historical positions are facts, not live hidden tracking. `world.is_visible()`
checks sight within 112 world units through **known** geometry. Paths reconstruct
known terrain only; unknown tiles are walls. Discovery, current sight and a
reachable route are separate facts: seeing an enemy does not guarantee that
`world.path_to()` can reach it. `player.move_to(x, y)` additionally validates the
exact endpoint against the actor's collision footprint: an invalid endpoint
cancels that move with navigation feedback, even when `world.path_to()` can
return a route to the destination tile's center. Routes can bend around walls;
movement skills also require their own direct geometry and range checks. Use current
visibility/walkability facts when choosing a destination, then let the ordinary
cast command validate it.
`world.distance(a, b)` accepts known views or two-coordinate tuples. Nearest
chest/shrine/door helpers are factual and include used/open objects: filter state
in your strategy. Tier selection happens only on normal validated entry commands.
Theme selection uses the same boundary:

```python
print(world.available_dungeon_themes())  # IDs; Infernal Crypt unlocks at level 10.
if 'infernal_crypt' in world.available_dungeon_themes():
    world.enter_dungeon(tier=3, theme='infernal_crypt')  # Also check tier access.
print(world.current_dungeon_theme())  # None outside a dungeon.
for warning in world.hazards():
    print(warning.position, warning.radius, warning.remaining, warning.damage_type)
```

Manual T selects an unlocked theme in town; [ ] chooses tier, E/click enters.

`world.enter_dungeon(seed=...)` and `world.enter_challenge(..., seed=...)`
support exact Python integers from **-9223372036854775808 to 9223372036854775807**.
Booleans, non-integers and out-of-range values reject entry without changing the
run or its saved history. With `seed=None`, entry adds the number of previously
entered runs to the character's base seed and wraps within this signed 64-bit
range. New characters use base seed 0 unless overridden by `--seed`. Explicit
entry seeds do not replace that base. Town Trial previews use the same implicit
next-run seed; an explicit script seed can therefore produce a different roll.

R during active dungeon gameplay returns a living player to town from anywhere.
`world.return_to_town()` queues the same authoritative command. It retains earned
XP, owned items and currencies, restores HP/resource, and ends the current run
without a clear, progression unlock or completion XP bonus. Ground loot and
temporary encounters are discarded. This is still a retreat after completing the
objective; use E at the active exit or `world.exit_dungeon()` within its normal
interaction range to record a completion. A living player in town/training has
no manual R return action; panels and the focused editor own their local keys.
Manual return pauses running Python without resetting its script state; F6 resumes.
`world.return_to_town()` leaves automation running under the script's own policy.
The HUD and World details identify this as an abandoned run, without a death label
or invented damage cause.

A successful normal exit finishes the current tick's command pass. If a callback
queues an exit and the next entry together, the entry waits until the following
tick so the completed run and its unlocks are saved against the correct run.
Remaining intentions retain FIFO order and queue capacity accounting. An entry
followed by voluntary return likewise spans separate ticks; once the return
succeeds, it discards remaining intentions from the abandoned encounter. Rejected
exits do not delay the rest of the batch.

I opens Inventory and B opens Skills in the single Character workspace. Its
visible sections are Overview, Inventory, Skills, Attributes, Presets, Paragon and
Talents; [ / ] cycles those sections and Tab/Shift+Tab changes their focus regions.
Overview shows nine equipment slots, all grouped final stats and four manual skill shortcuts
side by side, with complete descriptions in the same scrolling details area.
Inventory/Skills retain a persistent gear or stats/skills summary. Search, names
and pending confirmations block section changes until completed or cancelled.
V in Inventory still shows final stats/equipped powers. Selection is transient;
inspection does not advance simulation or Python.
Ground warnings are frozen, currently visible facts. The build examples dodge
them through known paths and ordinary movement; hidden boss state is never read.

## Structured events

Events are frozen `EventView`s: `id`, `type`, `tick`, `source_id`, `target_id`, and
recursively immutable `data`. Item events also expose `event.item`; enemy discovery/
death carries `data['enemy']`, a frozen view at event time. No mutable entities,
inventory, dictionary or list leaks through the payloads.

| Event types | Payload facts |
| --- | --- |
| enemy_spotted, boss_spawned | target ID, frozen enemy view; first discovery requires a discovered tile and current sight, never hidden generation |
| enemy_damaged, player_damaged | amount, critical, damage_type, observed impact position, nullable legendary_power_id; an unseen incoming source has ID None |
| evade_started | player source ID, resulting position, actual distance and remaining charges |
| evade_rejected | player source ID and factual message; repeated identical rejection is suppressed |
| evade_dodged | player target ID, damage_type, source ID only if currently visible; no successful-hit damage event or proc |
| gem_board_changed, gem_board_rejected | successful edit action and gem_id (when applicable), or rejection message |
| enemy_died, boss_killed | observable target ID and frozen dead enemy view; an unobservable hostile source has ID None |
| player_died, run_failed | preceding run, map_kind, position; seed/tier/theme/challenge when a layout exists; death damage_type only when known, unseen/unknown source ID None; run_failed covers dungeon death and voluntary return, with `reason='returned_to_town'` on return and no player_died event |
| player_healed | amount; source shrine/exit ID, or player ID on voluntary return to town |
| item_dropped | target ID and frozen ground item at first discovery |
| item_dropped_by_player | source player ID, target ID and item |
| item_picked_up, item_equipped, item_unequipped | source player ID, target ID, item; equipment changes also carry slot |
| pickup_rejected | source player ID, target requested item ID, `data.message`; includes blocked visibility, range and capacity failures |
| crafting_rejected | source player ID, target requested item ID, `data.action` and `data.message`; failed crafting leaves ownership and materials unchanged |
| xp_gained | amount and source display name; an unobservable defeated enemy is reported as Unseen enemy |
| level_up, dungeon_tier_unlocked | level / tier |
| skill_unlocked | skill_id, learned (`False` means available to learn, not automatically learned/equipped) |
| dungeon_entered | seed, tier, theme, map_name |
| dungeon_completed | completed_runs, tier, theme |
| door_opened, chest_opened | source player ID and target object ID |
| shrine_activated | source/target IDs and effect |

The simulation retains **512 events** in chronological order; older events are
evicted by count, not age. This is recent observation history, not persistent
replay. `events.recent(limit=50)` returns the newest retained facts (request 512
for all). `events.since(tick)` is **strictly greater** than tick. Multiple events
share ticks, so `events.after(id)` is recommended for deduplication. IDs increase
within a simulation session and reset on restart/load. Slow consumers can miss
evicted events; use snapshots as the source of current truth. Historical events
may remain after map changes; their frozen payloads never track hidden movement.
Disclosure is checked when a fact is published. A retained fact is not removed
merely because its previously observed actor leaves sight. Combat and reward
logs use the same identity boundary: hidden enemy names and IDs are replaced by
`Unseen enemy` (or `Unseen boss` for the boss-defeat message).

```python
from scriptfall import events
last_id = 0


def update():
    global last_id
    for event in events.after(last_id):
        last_id = event.id
        if event.type == 'item_dropped':
            print(event.item.name, event.item.rarity)
        elif event.type == 'level_up':
            print('Reached level', event.data['level'])
```

## Manual and Python parity

Manual controls and Python share gameplay commands and validation. Their control
policies differ where shown below. Runtime/editor operations are host controls
rather than gameplay API actions.

| Meaningful action | Classification | Manual | Public Python / reason |
| --- | --- | --- | --- |
| Directional movement | Both | Arrow keys only | player.move(direction) |
| Navigate to position | Python only | Use held arrows; floor clicks do not walk | player.move_to(x, y) |
| Stop/pursuit cancel | Both | Release movement / F9 | player.stop() |
| Basic attack | Both | Click enemy / Space, once in range without pursuit | player.attack(target) retains pursuit and repeat |
| Cast unlocked skills | Both | 1–4 | player.cast(skill_id, target, ...) |
| Position/direction/self targeting | Both | Selected target / held arrows / last facing; -/= ground distance; Shift+skill pointer | cast position/direction/target_self keywords |
| Interact / open door/chest / use shrine | Both | E / click object | player.interact(object) |
| Enter dungeon | Both | E / click entrance | world.enter_dungeon() or interact entrance |
| Choose unlocked entry tier | Both | [ ] then E/click portal | world.enter_dungeon(tier=...) |
| Choose unlocked theme | Both | T then E/click portal | world.enter_dungeon(theme=...) |
| Exit completed dungeon | Both | E / click active exit | world.exit_dungeon() or interact exit |
| Return to town without completing the run | Both | R anywhere in a living dungeon; pauses running Python, F6 resumes | world.return_to_town(); no clear/unlock/completion bonus; script retains automation policy |
| Pick up item | Both | F / click nearby loot | player.pickup(item) |
| Drop carried item | Both | Inventory D | player.drop(item) |
| Equip item / select either ring | Both | Enter / F1/F2 | player.equip(item, slot) |
| Unequip item | Both | Equipment selection Enter or U | player.unequip(slot) |
| Observe vitals/resources/XP/skills/cooldowns | Both | HUD/panels | player properties / skills() / cooldown() |
| Observe items/affixes/equipment/final stats | Both | Inventory/equipment panels | inventory() / equipment() / stats / compare() |
| Observe discovered map/monsters/objects | Both | World/minimap | world read methods |
| Observe ground warnings | Both | Visible circle | world.hazards(); position/radius/timer/damage type |
| Observe history/errors/output | Both | Console/event/debug panels | events methods / print (errors are host reports) |
| Autonomous frontier exploration | Python only | No dedicated manual auto-explore key | player.explore(); manual navigation uses arrow keys |
| Exact distance/radius/path queries | Python only | Manual player estimates visible geometry | world.distance/enemies_in_range/path_to; read-only factual helpers |
| Class/new character, save/load/restart after death | Manual only | Launch flags / Ctrl+S / R while dead | Intentional application lifecycle boundary, no gameplay SQL API |
| Panels, templates, run/pause/stop, simulation step | Manual only | Programming controls above | Host UI/runtime operations, not gameplay commands |
| Potions/consumables | Both | Q Health Potion | player.use_consumable("health_potion") |
| Arbitrary teleport, award XP, change HP, instant boss death | Not currently supported | None | No direct mutation/cheat gameplay API |
| Town salvage/reroll/power replacement | Both | Approach Blacksmith; E, confirm action | player.salvage/reroll/apply_legendary_power |
| Finite challenge selection | Both | N, [ ], T, E/click | world.enter_challenge |
| Dummy measurement | Both | Approach dummy; E resets, ordinary attack/cast | world.start_training/training_dummy/training_results |
| Place/remove/bind/reroll skill or support gems | Both | Character skill board | player.place_gem/remove_gem/bind_gem/reroll_gem |
| Enable or disable native gem casting | Both | Character skill board | player.set_gem_autocast |
| Learn/upgrade/equip/respec skills | Both | B Skills in the Character workspace | player.learn_skill/upgrade_skill/equip_skill/unequip_skill/respec_skills |
| Merchant buy/sell | Buy manual; batch sell both | E near Merchant; [ / ] pages; select explicit IDs, Enter preview/confirm | preview_sell() / sell_batch(); read-only merchant_offers() |
| Change tier in an active dungeon | Not currently supported | None | Tier is fixed on validated entry |

## Six short lessons

1. **Move.** In the training room, write `player.move_to(100, 105)` in `update()`.
   F5 Run; F7 Pause; F8 Step. Watch the tick/queue and movement. Commands aren't
   teleports. Repeated movement intentions do not advance simulation time.
2. **Observe.** Assign `enemy = world.nearest_enemy()` and `print(enemy)`.
   Use F12 to see discoveries. `None` means no currently visible living enemy.
3. **Attack.** Guard with `if enemy:` then `player.attack(enemy)`. The basic action
   pursues until in range and obeys resource/cooldown rules. Try
   `scripts/examples/01_basic_combat.py` through `--script`.
4. **Branch.** Add `if player.hp_percent < 30:`. Choose a discovered unused healing
   shrine, approach it using a known path, then interact. A carried Health Potion
   can also be used with `player.use_consumable()` when injured and off cooldown.
   `02_health_and_survival.py` demonstrates a deliberately simple threshold policy.
5. **Loot/build.** `item = world.nearest_item()`. Approach a known item; pick up
   within `player.pickup_range` and sight. On a subsequent update evaluate
   `player.compare(item)` and queue `player.equip(item)` if your policy accepts
   the trade-offs. Read rarity/affixes yourself. Examples 04/05 show filtering
   and conservative upgrades; class examples choose different priorities.
6. **Automate the loop.** Approach town entrance, enter an unlocked tier, combine
   combat, explicit doors/chests/shrines, loot and `player.explore()`. Defeat the
   required objective and boss, approach the active exit and return. Example 06 covers navigation;
   example 08 combines the public API into a three-run bot. Example 07 consumes
   events without duplicate prints. Modify a single policy, reload and compare.

## Examples and a realistic session

The [example progression](scripts/examples/README.md) describes all 52 maintained examples.
`scripts/examples/` contains 01_basic_combat, 02_health_and_survival,
03_class_skills, 04_loot_pickup, 05_auto_equip, 06_dungeon_explorer, 07_events,
08_full_bot, plus warrior_build, ranger_build and mage_build. The latter teach
equipment policies; named class archetypes (for example mage_fire, ranger_crit
and rogue_poison) add full build/dungeon loops. Files ending in `_starter` retain
simpler skill policies for comparison with more involved archetypes. Small examples teach
one concern and are intentionally incomplete strategies. The full bot combines
those concerns without defining engine-side subjective scoring. Launch examples
with `--script scripts/examples/<name>.py --auto`, or copy into your editor buffer.

For example, after starting from Basic Combat, this Warrior strategy reports
levels, changes between combat and exploration, and explicitly opens nearby doors:

```python
from scriptfall import player, world, events
last_id = 0


def update():
    global last_id
    for event in events.after(last_id):
        last_id = event.id
        if event.type == 'level_up':
            print('Reached level', event.data['level'])

    if world.in_town():
        entrance = world.entrance()
        if entrance and world.can_interact(entrance):
            world.enter_dungeon(tier=max(world.available_dungeon_tiers()))
        elif entrance:
            player.move_to(*entrance.position)
        return

    enemy = world.nearest_enemy()
    if enemy:
        if player.class_name == 'Warrior' and player.skill_ready('whirlwind') and len(world.enemies_in_range(36)) >= 2:
            player.cast('whirlwind')
        else:
            player.attack(enemy)
        return

    item = world.nearest_item()
    if item and len(player.inventory()) < player.inventory_capacity:
        if world.distance(player.position, item) <= player.pickup_range and world.is_visible(*item.position):
            player.pickup(item)
            return
        path = world.path_to(*item.position)
        if path:
            player.move_to(*path[-1])
            return

    for door in world.doors():
        if door.state == 'closed' and world.can_interact(door):
            player.interact(door)
            return
    portal = world.exit()
    if portal and portal.state == 'active' and world.exploration_complete():
        if world.can_interact(portal):
            world.exit_dungeon()
        else:
            player.move_to(*portal.position)
        return
    player.explore()
```

This is an illustrative policy rather than a victory guarantee; add equipment and
survival trade-offs from the small examples, or start with example 08. This example
does not use the optional Health Potion, and assumes no perfect-build, hidden-map
or best-target API.

## Affix levels

Normal tiers 1–10 produce item levels 1–52; finite Trials reach 67.
Eight advanced affixes (`mighty`, `nimble`, `learned`, `reinforced`,
`of_endurance`, `of_discipline`, `of_celerity`, `of_guarding`) use minimum item
levels 10/20/30/40. Their fourth tier is reachable in normal tiers 8–10 and
higher Trials. The remaining 42 definitions use 1/10/20. Generation selects the
strongest eligible tier without an extra RNG draw. Character level caps at 40;
[progression rules](docs/gameplay/PROGRESSION.md) document exact source ranges.

## Equipment build lessons

Examples 09–12 run the full public dungeon loop with four different equipment and
skill policies. Their shared `scripts/build_strategy.py` loads example 08's normal
navigation, while overriding equipment preferences and combat using public APIs.
Power discoveries and actual extra-hit events print once per ID. Modify weights
and the style string yourself: `tank` emphasizes Iron Fortress/War Cry; `arrows`
emphasizes Multishot/Rain, alongside Whirlwind, crit, fire and frost policies.
Example 13 is a filter/pickup teaching fragment, not a full bot.

```python
for item in player.inventory():
    power = item.legendary_power
    if power and power.class_id == 'mage' and power.id == 'twin_flame':
        player.equip(item)  # Still validates ownership/slot; await the next tick.
        break
```

Useful final stats include physical_damage, fire_damage, cold_damage,
cooldown_reduction, resource_regeneration, fire_resistance and cold_resistance.
Damage/CDR/critical values are fractions; resistance is a rating. Matching damage
uses `1 + bonus`; fire/cold mitigation uses `100 / (100 + resistance)`. Skill
cooldown is `base × (1-CDR) / attack_speed`, with CDR limited to 75%. Regeneration
is units/second. Powers use normal costs, cooldowns, visible targets and effects.
Frozen Heart makes Nova's slow stronger/longer; Twin Flame adds a second immediate
explosion. Extra Rain/Whirlwind hits are immediate rather than persistent pulses.

## Editor limits and validation

The editor supports system clipboard copy/paste, undo/redo and conflict-safe saving.
Undo/redo retains edit deltas, with at most 100 combined edits and 1 MiB of retained
Python string storage; oldest history is discarded when either limit is reached.
Opening or reloading an oversized file is refused and keeps the current buffer.
Reduce the file externally, then reload with Cmd/Ctrl+R. See
[source limits and invalid UTF-8 handling](#responsiveness-and-trust).
Autocomplete, breakpoint debugging and isolated worker execution are not available.

Use isolated user-data folders when testing scripts or native/frozen builds.
Exercise typing, multiline paste, undo/redo, saved-file Run/Reload, external-edit
conflicts and Example Browser Save/Discard/Cancel. Automated event injection does
not verify physical keyboard, IME or clipboard behavior. See
[Contributing](CONTRIBUTING.md#manual-checks) and [the tool guide](tools/README.md).

## Presentation workflow

Resolved instant ranged damage has visual projectiles, trails, bursts and
floating text; scripts should still
observe simulation facts/cooldowns, never infer an impact from an animation.
F7/F8 freeze/step simulation and tick-based presentation together. Runtime
pause/resume/stop (F6/F9) remains separate from simulation pause.

F4 opens/focuses the Programming Window; click the game window to restore manual
input, or click the programming window to focus coding again. Gameplay keys are
consumed during coding focus, and held movement is suppressed in coding,
inventory and comfort settings. Ctrl+S saves the buffer in editor focus and the
character outside coding focus. Backtick selects Console; F12 selects Events.
The programming window resizes independently; rows scroll automatically with the
cursor and can be scrolled manually. Full tracebacks remain in the console, with
an always-readable filename/line/exception/message summary in the debug sidebar.
Long summaries use an ellipsis. Cmd/Ctrl+D or the sidebar details button opens
the complete captured state, command queue and traceback; PageUp/PageDown or
wheel reads the snapshot. Closing it returns to the retained editor. This view
does not pause the world or Python unless they were explicitly paused.

F3 changes persisted audio/comfort/window size and fullscreen. Window size changes
are explicit; character sections and the embedded editor preserve current geometry. C in inventory shows the same
objective final-stat deltas as `player.compare()`. J/K selects a ring slot for
comparison; F1/F2 still equips into ring_1/ring_2. No item score or power forecast
is introduced. V toggles ground-item labels; Tab / Shift+Tab or Z changes the visible keyboard target.
Backspace clears it; -/= adjusts facing ground aim and also clears the target.
The labelled ground cross reflects the selected equipped ground skill and its range.

The structured event stream includes `skill_cast`
(successful skill ID, origin, resulting position, known aim/direction, known hit
positions and triggered power IDs) and `boss_ability` (visible boss's
summon or ground-warning start). They are observation facts, emitted after normal
validation and consumed through the same `events.after(last_id)` cursor. Hidden
bosses do not publish ability facts. Actual power damage remains identified by
`legendary_power_id` on damage events. Event history remains bounded/evictable;
use snapshots for current state. No animation/audio control API is exposed.

## Crafting and endgame lessons

Writes queue legitimate commands rather than mutating the current observation.
They apply at a later command-processing boundary; eligible town-management
commands can also apply while simulation is paused, without advancing a tick.
Craft in town within the Blacksmith’s interaction range using **carried** equipment:
unequip first. `salvage()` is explicit destruction;
the manual Forge confirms before execution, while scripts express their own policy.
Material maps, affix choices, power views and challenge/training facts are immutable.
There is no engine item score or best-reroll recommendation. API 1.0 remains compatible.

The complete controller is `14_salvage.py` in Programming → Examples. It approaches
the Blacksmith, skips protected equipment, applies the bundled
`scriptfall.resources.loot_filter.should_keep` policy and queues at most one carried
item per callback. Review that policy for your gear before running; its maintained
source is `scripts/loot_filter.py`. The [example guide](scripts/examples/README.md#shared-helpers-and-compatibility)
explains the source/package relationship. Keep-policy decisions leave other items
available until an explicit pickup/drop/salvage action.

```python
# Inside your town policy, after selecting a carried item:
index = item.reroll_slot if item.reroll_slot is not None else 0
choices = player.reroll_options(item, index)
for candidate in choices:
    print(candidate.choice, candidate.affix.stat, candidate.affix.value,
          candidate.affix.tier, candidate.cost)
    if candidate.affix.stat == 'critical_chance' and all(
            player.materials()[material] >= quantity for material, quantity in candidate.cost):
        player.reroll(item, index, candidate.choice, sequence=candidate.sequence)
        break
```

Choice indices are **zero-based**. The first commit locks that affix index;
subsequent rerolls only change it. Magic costs 2 scrap initially; Rare/Legendary
also cost 1 dust. Each cost multiplies by `1 + item.reroll_count`. Common items
have no affix to reroll. Candidates preserve kind and obey ordinary item-type,
level/tier and duplicate-family rules; other affixes/power stay intact. Previewing
consumes no materials/RNG and remains identical after save/load at the same
persisted character/item/sequence/index. Passing candidate.sequence explicitly
rejects stale choices if another reroll has committed. Example `15_reroll.py`
expresses a specific stat preference once per item, not an automatic optimizer.

```python
print(player.legendary_powers())  # Frozen id/name/description/class_id views.
# Salvaging a Legendary extracts its existing power as well as normal materials.
# An already unlocked power is never duplicated.
# For a carried eligible Legendary with a different power:
player.apply_legendary_power(item, 'twin_flame')  # Costs one Legendary Essence.
```

Application validates unlocked ID/type/item level/Legendary rarity, replaces only
the power, and leaves ordinary affixes intact. Applying the same power rejects
without cost. Powers remain fixed definitions; no ranks/aspect inventory exists.
Off-class powers follow the existing rule: wearable eligible gear, inactive hooks
for a different class. Example `16_legendary_library.py` demonstrates Mage targeting.

```python
print(world.challenge_progress())  # All fifteen frozen completed/available facts.
print(world.available_challenges(), world.highest_completed_challenge())
if 1 in world.available_challenges():
    world.enter_challenge(1, theme='infernal_crypt')  # Approach town portal first.
```

Unlock requires level 20 plus successful normal Tier 7 return. Completing Challenge
N unlocks N+1, capped at 15. Failure retains XP/items and returns to town; neither
failure nor interrupted entry counts as completion. Challenge modifiers reuse
normal monster/elite/boss/loot systems. `world.current_challenge()` is zero outside
challenge mode; `world.challenge_modifiers()` returns factual current labels.
Manual N/[ ]/T/E and example `17_challenge_runner.py` share entry rules. Edit its
CHALLENGE/THEME choices yourself. Maximum monster/item levels are 66/67; all intended
affix tiers are reachable, with the character cap 40 and normal tiers 1–10.

```python
world.start_training()  # Approach the town dummy first; takes effect next tick.
# On later updates:
dummy = world.training_dummy()
if dummy and world.training_results().active:
    player.attack(dummy)  # Or use an ordinary unlocked skill.
result = world.training_results()
print(result.damage, result.hits, result.criticals, result.duration, result.dps)
```

The permanent town dummy does not attack/drop loot/grant XP/Gold. E near it
resets metrics and starts an unlimited measurement; ordinary attacks also start
measurement on the idle town target. `world.start_training()` preserves the
existing fixed ten-second test for repeatable lessons. Starting resets test vitals,
cooldowns/effects and combat RNG; the fixed ten-second window uses simulation
time, freezes with F7 and advances with F8. Results are transient across reload.
DPS is measured damage per simulation second, never a build grade.
`world.training_dummy()` returns the visible target even while it is idle;
check `world.training_results().active` before choosing a training combat policy.
Example `18_training.py` starts and reports one test. The
[offline balance tool](tools/README.md#combat-fixtures-and-definition-measurements)
uses explicit equipment fixtures and measures six build policies; single-target
measurements do not establish AoE effectiveness or survivability.

## Rogue and Martial Artist facts

`player.combo_points` / `max_combo_points` and `player.flow` / `max_flow`
expose current mechanic values; they are zero for other class mechanics.
`player.flow_remaining` gives expiry time. `player.traps()` returns immutable
own-trap position/radius/lifetime/arming views; `player.effects()` exposes active
status views including Counter's reaction window. No direct mutations are allowed.
`skill_ready()` includes Combo Point/Flow requirements. Existing cast/build commands
remain shared with manual controls. See [class mechanics](docs/gameplay/CLASS_MECHANICS.md) for the
public strategies, timing rules and stacking policies.

## Skill gems, the board and spellcasting

Each character uses a 5×5 gem board. A skill can be learned but stored, placed
without any shortcut, or placed and assigned to a manual shortcut. Only placed
skill gems supply casts and passives. A support links to compatible active gems
touching an edge. Several touching cells count once for that support/skill pair.
The ordinary class basic attack is available even if its gem is stored.

`player.gem_board()` returns an immutable observation. It exposes the placed
gem IDs, zero-based anchors and rotations, four optional shortcut bindings,
owned copies, current variants, ash and the native Auto-cast preference.
`rotation` accepts 0, 1, 2 or 3 quarter turns. Query `board.shape(id, rotation)`
for the footprint and `board.links(skill_id)` for effective support IDs.

```python
board = player.gem_board()
for placement in board.placements:
    print(placement.gem_id, placement.x, placement.y, placement.rotation)
if 'fireball' in board.placed_skills:
    print(board.links('fireball'))
```

Previewing a placement is read-only. `player.preview_gem(id, x, y, rotation)`
returns a proposed board or raises `ValueError` for an illegal placement.
`player.place_gem` queues that intent; the live game checks it again when it
executes. The current callback keeps its original observation; inspect the next
callback or a `gem_board_changed` event for the committed result. A newly
placed skill fills a free shortcut if one exists. Moving or rotating an already
placed gem preserves its binding, including an intentionally unbound gem.
Use `player.remove_gem(id)` to return a placed gem to storage and
`player.bind_gem(id, slot)` to assign a placed skill to manual shortcut 0–3.
Replacing a shortcut leaves the displaced skill on the board. Pass `None` to clear only that shortcut.
`player.reroll_gem(id)` spends three eligible copies and 1,000 ash on a new
shape. Extra copies retain their own shapes. `player.gem_shapes(id)` lists
the shapes you own, and `player.select_gem_shape(id, variant)` selects one
without moving the anchor. A larger shape must fit its current location.
Each gem ID can occupy one board position. Layout and shape changes, binding
and crafting require a living player in town.

The board supplies native Auto-cast when enabled. An active Python policy takes
control of combat; use `player.cast` for explicit targeting. Pausing the policy
allows the game to use native Auto-cast again when enabled. Use `player.set_gem_autocast(True)` to enable that preference for when the policy relinquishes combat.

`player.skills()` and `player.equipped_skills()` include all placed active and
passive skill gems, including skills without a binding. Use `skill.id` as their
identity. `player.skill_slots()` retains the four manual shortcuts, including
`None` for an empty binding. `player.skill_ready(id)` and `player.cast(id, ...)`
work for eligible placed actives regardless of their shortcut.

A class starter gem arrives with its first rank. A dropped class gem can be
placed at base power once its level requirement is met. Its paid mastery
(`player.skill_rank(id)`) can still be zero. Learning a class skill costs one
point in town. Ranks 2–5 cost one point each; ranks 6–10 cost
2/2/3/3/4 points. See the [roster](docs/gameplay/BUILDS.md) and the
[Mage Gem Board policy](scripts/examples/mage_gem_board.py) for an executable
example of fitting a compatible support and casting the resulting spell.

`skill.definition` and `skill.next_rank` are immutable, rank-resolved content.
Inspect `hits`, `area_of_effect`, `chain_jumps`, `combo_gain`, `burn_duration`,
`burn_multiplier`, `resource_gain`, `resource_restore`, `required_status` and
`status_bonus`. These are skill facts before equipment powers. `skill_ready()`
uses the same conditional passive cost calculation as authoritative casts.

Visible enemy views additionally expose `reach` and `attack_cooldown` (simulation
seconds). They describe the observation, not a predicted attack. Hidden enemies
are absent. Counter examples use these facts alongside distance and current
player effects; no rotation/target recommendation API has been introduced.

Burn and poison each have one independently refreshable stack. Reapplication
replaces potency and duration while preserving the one-second tick phase. Final
boundary ticks resolve, ticks cannot crit, and ticking consumes no random draws.
Slow refreshes instead of multiplying. All clocks use simulation time.

`world.training_results()` adds gross `resource_spent`, capped explicit
`resource_generated`, `burn_applications`, `burn_seconds`, `poison_seconds`,
`slow_seconds`, `retaliations` and `legendary_activations`. Generation includes
cast/mechanic restoration, excluding continuous regeneration. The existing
`resource_used` is net depletion per successful cast. Uptime measures time with
at least one affected dummy, rather than summing victims. Legendary activations
count resolved cast modifications once per distinct power per cast; proximity
armor is a continuous effect. `passive_triggers` counts explicit conditional
hooks; continuous stat modifiers retain `passive_casts` semantics.

Fifteen named class archetype strategies in `scripts/examples/` demonstrate area generation,
buff windows, isolation, control payoff, chaining, poison maintenance, trap
preparation, Flow sequencing and threat-timed Counter. They share navigation and
loot policies while making different combat decisions. They are representative
fixtures, not ranked recommendations.

## API reference source and regeneration

`src/scriptfall/scripting/reference.py` is the canonical catalog; method signatures
come from the live scripting API. Both Markdown references are generated outputs.
After changing the catalog/API, regenerate both from the repository root:

```sh
.venv/bin/python -m scriptfall.scripting.reference --write API_REFERENCE.md
.venv/bin/python -m scriptfall.scripting.reference --write src/scriptfall/resources/API_REFERENCE.md
.venv/bin/python tools/check_docs.py
```

The game uses the packaged reference and the same catalog in its browser. Do not
edit either generated Markdown copy manually. Existing scripting/build tests and
the documentation check reject divergence.


## Town economy facts

`player.gold` is a read-only integer per-character balance. New characters start
at zero. Nearby monster currency drops use the same pickup command as equipment,
including when inventory is full:

```python
for drop in world.gold_drops():
    if (world.distance(player.position, drop.position) <= player.pickup_range
            and world.is_visible(*drop.position)):
        player.pickup(drop)
        break
```

Gold uses the authoritative ground-loot collection. `world.items()` and
`world.nearest_item()` retain their equipment contract, so existing affix/rarity
loot filters do not evaluate or reject currency. `world.gold_drops()` returns
frozen ID, amount, position and ground-ID facts. Hidden or blocked drops cannot
be picked up, and duplicate pickup grants nothing. Gold uses no inventory slots.

`world.town_npcs()` exposes frozen identity, display name, role, position,
interaction range and services in town. `world.merchant_offers()` exposes fixed
base-item IDs and integer prices in town. Neither chooses purchases or sales.
Merchant buying remains a manual service action; Python also supports explicit batch sale and exposes its offers
as facts. Both manual and Python interaction/pickup/crafting use the
same domain commands, including all location and ownership checks.

Approach the Blacksmith before `player.salvage`, `player.reroll` or
`player.apply_legendary_power`. Examples 14–16 navigate using NPC facts.
Character Gold and merchant transaction sequences persist with exact equipment
ownership in current schema 17. Supported save migrations preserve those values. Gold gain/spend and buy/sell facts use bounded
structured events (`gold_gained`, `gold_spent`, `item_bought`, `item_sold`);
`gold_dropped` records newly observed currency. No economy events run per frame.

## Enhancement and consumable facts

`world.material_drops()` and ordinary `player.pickup()` acquire Scrap/Arcane Dust
without equipment filters. `player.consumables()`, `player.potion_count()` and
`player.use_consumable("health_potion")` expose facts and queue the shared healing
command. Use the matching `ConsumableView.ready` before requesting a potion;
quantity alone does not include cooldown or health eligibility. Commands still
revalidate when applied. `item.enhancement_level`, enhanced `item.base_stats` and
`player.enhancement_cost(item)` are factual. The pure quote is for the next step,
not the cumulative +0→+5 cost; its definition-derived pricing ceiling is currently
1 for Common and 40 for other rarities/Sets, without changing stored item level.
Enhancement scales original base flat/percentage modifiers only, leaving rolls,
Set membership/bonuses and Legendary identity unchanged; base_stats is not a
total-character or DPS projection. Upgrades use the nearby manual
Blacksmith service. See [rules](docs/gameplay/ECONOMY.md).

Keyboard defaults and modal navigation are generated in the
[controls reference](docs/controls/CONTROLS.md). Scripts continue to use domain
commands; the control redesign adds no keypress simulation API.

## Attribute allocation

`player.attribute_points` is the unspent level-derived budget, independent of
Skill Points. `player.attributes()` returns immutable per-attribute records:
`id`, `allocated`, `common` and `additional` per-point StatModifier tuples.
`player.preview_attribute("strength", 1)` returns a pure immutable preview with
`attribute`, `allocated`, `cost`, `remaining`, `common`, `additional`, `before`,
`after`, `changes` (stat ID/before/after tuples) and `limited` (capped/no-gain IDs).
Preview requests validate IDs, positive integer quantity and the observed budget;
invalid requests raise ValueError. Previews can be inspected outside town.
Final numbers use the same normal stat resolver as applied allocations; they
are not target-specific damage or equivalent DPS estimates.

`player.allocate_attribute("strength", 1)` and `player.reset_attributes()` queue
the same commands used by the manual Build panel. Invalid transport types or
nonpositive quantities raise immediately; known ID, available budget and living
town eligibility are checked again at execution. Excessive or unknown requests
produce `attributes_rejected` with `message`, without partial mutation. Success
produces `attributes_changed` with `action` only after the required save succeeds.
Allocation and reset clamp current absolute HP/resource without healing. Reset
is free and does not alter learned skills, ranks, slots, gear or currencies.

```python
from scriptfall import player, world

def update():
    if world.in_town() and player.attribute_points > 0:
        preview = player.preview_attribute("strength")
        print(preview.changes, preview.limited)
        player.allocate_attribute("strength")
```

Queued commands do not change the current callback's observation. The next
execution boundary observes confirmed allocations; held old views stay detached.
The budget is `max(level - 1, 0)` points before investments. Allocations are
character-local and combine with class growth/equipment through the same resolver.
See [build rules and class formulas](docs/gameplay/BUILDS.md).

## Saved build presets

`player.build_presets()` returns immutable `BuildPresetView` records with `id`,
`name`, `recipe`, `valid`, `reason` and `matches_current`. The immutable recipe
contains `id`, `name`, `character_id`, `class_id`, `attribute_allocations`, all
`skill_ranks`, four quick bindings in `skill_slots`, `gem_layout`,
`format_version`, optional `equipment` and
`equipment_captured`. Equipment is `None` for Build only, otherwise immutable
`(slot, canonical item ID, display name)` entries; omitted slots mean empty.
A captured gem layout stores placements, quick bindings, selected shapes for
placed gems and the Auto-cast preference. Applying it rechecks currently owned
shapes and physical copies. No recipe is automatically applied.

`player.save_build_preset(name, capture_equipment=False)`, `rename_build_preset(id, name)`,
`overwrite_build_preset(id, capture_equipment=False)`,
`apply_build_preset(id, mode="full")` and `delete_build_preset(id)`
queue the same commands used by the Build panel. Explicit script calls are
intentional confirmations. All mutations require living town eligibility at
execution; stable IDs address only the current character's records. At most
three recipes are allowed. Names contain 1–24 NFC-normalized Unicode characters,
are trimmed and unique ignoring case; controls are rejected. Saving, renaming,
overwriting or deleting a recipe leaves the active build unchanged.

`player.preview_build_preset(id, mode="full")` is pure. Full mode includes captured
equipment; `mode="build_only"` deliberately uses current gear. Full rejects the
whole operation if any exact target is missing, invalid or final storage cannot
fit. No fuzzy replacement, global character search or partial gear application.
Displaced items prefer inventory then stash; incoming items free their final
source positions before capacity planning, so full-bag swaps and cycles work. It returns
`id`, `name`, `valid`, `reason`, `attribute_changes`, `rank_changes`, `slot_changes`,
remaining `attribute_points`/`skill_points`, `before`/`after` Stats and
`stat_changes`, `equipment_captured`, `mode`, immutable `equipment_changes`,
`equipment_reasons` and `resulting_sets`. Each equipment change includes `slot`,
`item_id`, `display_name`, current/target detached ItemViews, `source`, `destination`
and a specific `reason`. Views display current enhancements/rolls/protection.
Preset-list `valid/reason` covers build legality; full preview covers equipment
availability. Differences use `(ID, before, after)` tuples; slot indices are
0–3. Unknown owned IDs raise ValueError. Inapplicable recipes return a specific
reason, no proposed stats and no remaining-budget claim; complete differences
remain inspectable. Legal preview does not authorize application outside town.

```python
from scriptfall import player, world

def update():
    if not world.in_town():
        return
    presets = player.build_presets()
    if not presets:
        player.save_build_preset("防禦")
```

```python
from scriptfall import player, world

def update():
    if not world.in_town():
        return
    for preset in player.build_presets():
        if preset.name == "防禦" and not preset.matches_current:
            preview = player.preview_build_preset(preset.id)
            if preview.valid:
                player.apply_build_preset(preset.id)
            else:
                print(preview.reason)
            break
```

Execution revalidates the whole recipe against current ownership, unlocks,
rank limits, free starter grants and full earned budgets, including unequipped
skills. Application is atomic and free under town respec policy; it needs no
spare points. HP/resource clamp without healing; cooldowns remain. Dependent
Legendary, Set and class transient effects reconcile only after successful save.
Full apply also validates exact current ownership, slot compatibility and final
inventory/stash capacity. Failure restores all three item locations and their
positions, alongside build and vitals. Paragon and protection stay current. Required saves succeed before `preset_changed` is emitted, with
`preset_id` and `action`; rejection/failure emits `preset_rejected` with `message`
and rolls back the full provisional change. Normal pending-save retry behavior
is preserved. Existing callback observation reuse means queued operations do
not change that callback's view; subsequent boundaries see confirmed changes.
Held views remain detached and immutable. There are no recommendation helpers.

Recipes are stored separately from the active build. Well-formed unknown or
invalid content remains inspectable and cannot be partially applied. Structural
corruption follows save rejection rules. See [Builds](docs/gameplay/BUILDS.md)
for manual controls and accounting.

## Paragon

Paragon belongs to each character and unlocks at normal level 40. Normal level,
Skill Point supply, skill costs, attribute budget, dungeon/Trial access and four
skill slots are unchanged. Paragon starts at level 0 with no points; reaching each
level from 1 through 20 earns one Paragon Point.
Available points are level minus validated investments: 20 total points versus
40 possible investments, so even a capped character chooses a profile.

Existing eligible monster-death XP uses one simulation pipeline. Below level 40,
only normal XP advances. An award crossing level 40 spends exactly what normal
progression needs and sends the remainder to Paragon once. Subsequent eligible
awards advance Paragon; no normal level-up rewards are granted. Dummies remain
ineligible. At Paragon 20 progress is zero, the UI shows MAX, and further eligible
XP is discarded with no hidden bank or future completion grant. Old discarded
XP is never reconstructed.

For transitions 0→1 through 19→20, provisional requirements are
10,000 / 12,000 / 14,000 / 16,000 / 18,000 / 20,000 / 22,000 / 24,000 /
26,000 / 28,000 / 30,000 / 32,000 / 34,000 / 36,000 / 38,000 / 40,000 /
42,000 / 44,000 / 46,000 / 48,000 XP, totaling 580,000. These are finite,
centralized thresholds, separate from the normal level curve.

| Node ID | Flat effect per point | Investment cap |
| --- | --- | --- |
| `max_health` | +10 maximum health | 10 |
| `armor` | +1 armor | 10 |
| `max_resource` | +2 maximum primary resource | 10 |
| `resource_regeneration` | +0.2 primary resource/second | 10 |

All classes use these existing stats, including Martial Artist Spirit regeneration
through the derived-stat tick resolver. Modifiers add once to existing sources;
ordinary percentage modifiers and stat caps apply. Preview final values can differ
from nominal flat gains or appear rounded. Zero investments preserve combat stats.

Press B and select the visible **Paragon** section of the character workspace.
[ / ] cycles Overview, Inventory, Skills, Attributes, Presets, Paragon and Talents. Up/Down selects a node; Enter previews then confirms one point;
Esc cancels; R previews free reset and Enter confirms. Allocation/reset require a
living level-40 character in town and revalidate current budget/node cap. Current
HP/resource only clamp downward; these actions do not heal, refill or reset
cooldowns. Reset clears only investments, preserving earned level/XP.

Python uses `player.paragon` (immutable level, xp, xp_required, allocations,
available_points, capped), `player.preview_paragon(node, quantity=1)`,
`player.allocate_paragon(node, quantity=1)` and `player.reset_paragon()`.
Preview returns current investment/budget, cost/remaining, nominal effect/node cap,
and authoritative before/after final Stats without RNG, events, spending or saving.
Commands share manual authority; observations reuse the existing callback snapshot.

Presets contain attributes, paid mastery, gem placements, four manual shortcuts,
the Auto-cast preference, and optional exact equipment identities. Applying a
layout uses current gem ownership and shapes; it cannot create stock, refund
ash or undo a reforge. Recipes without equipment data apply builds only.
Saving a preset excludes Paragon; applying preserves current Paragon progression
and investments. Preset/attribute/skill previews include active Paragon modifiers.

Failed ordinary XP saves remain pending; failed allocation/reset rolls back and
retry captures live state. Stale readers cannot overwrite a newer committed
character. Paragon does not reconstruct discarded XP from an earlier capped save.

## Summoner commands and observations

`player.minions()` returns immutable factual records with `id`, `type`, `owner_id`,
`source_skill`, `hp`, `max_hp`, `position`, `state`, `target_id` and `order`.
Positions require discovered tiles and current owner sight; target IDs must also
belong to the current `world.enemies()` observations. Owned health, identity and
orders remain readable even when a minion's position is hidden. Friendly minions
never appear in `world.enemies()`. They do not discover rooms or expose hidden
map targets through events. Maximum three total and two per type are fixed.

`player.cast("summon_guard")` and `player.cast("summon_spirit")` use normal equipped
active slots, rank costs, cooldowns and legal adjacent placement. Summon rejection
produces `skill_rejected` with `skill_id` and `message`; no cost or replacement.
Focus/regroup use the same command path as G/H gameplay controls:

```python
from scriptfall import player, world

def update():
    target = world.nearest_enemy()
    if target and player.minions():
        player.focus_minions(target)
    elif player.minions():
        player.regroup_minions()
```

Focus requires an explicit eligible visible enemy, revalidated at execution.
Regroup uses legal movement and suppresses attacks until focus resumes. Neither
order directly damages, heals, teleports or resets skill cooldowns. Accepted orders
can activate equipped effects: Concordant Host's four-piece Focus bonus gives
existing minions +20% attack speed for two seconds when both types are alive
(once per six seconds); Regrouping Stride gives existing minions +50% movement
speed for two seconds on Regroup (once per six seconds). The allocated Command
Window Talent can also open its three-second opportunity, once per six seconds.
Rejected orders activate none of these hooks and produce
`minion_order_rejected` with `message`. Summon/death/order
facts are `minion_summoned`, `minion_damaged`, `minion_died` and `minion_order`.
Minion damage retains its entity source; rewards belong to the owning character.

Inherited base stats update live from permanent owner HP/attack/armor, summon rank
and supported passives; temporary owner buffs and owner combat procs are not copied.
Minion-specific effects from Directed Ward, Legendary powers and Sets apply
separately under their own conditions. See
[exact formulas and lifecycle](docs/gameplay/CLASS_MECHANICS.md#summoner) and
[Set timing rules](docs/gameplay/SETS.md#dedicated-class-timing-and-lifecycle).
Build changes reconcile source skills only after saving succeeds. Minion runtime
is absent from saves and presets; load/map transitions require normal resummoning.

The maintained [Summoner examples](scripts/examples/README.md#summoner-examples)
show level-one guard focus/regroup and level-three mixed target/retreat decisions.
They inspect socketed skill IDs, readiness and immutable minion counts, back off on
failed placement, and replace deaths with ordinary paid casts. They never learn
skills or reallocate the player's build.

## Optional dungeon events

`world.dungeon_events()` returns only discovered events. Each immutable
`ObjectView` includes `effect` (event ID), `description`, and `choices`, a tuple
of `(choice_id, label)` pairs. Choices are `accept` and `leave` while a simple optional event
is `unused` or a dangerous encounter is `available`; resolved events have no
choices. `player.interact(event)` only
inspects an event. It never accepts its risk.

```python
from scriptfall import player, world

# Conservative automation explicitly declines optional risks.
def update():
    for event in world.dungeon_events():
        if event.state in ("unused", "available") and world.can_interact(event):
            player.choose_event(event, "leave")
            return
```

`player.choose_event(event_or_id, choice)` queues the same decision as clicking
the in-game choice panel. E explicitly opens nearby choices; arrows/Enter or the
labeled mouse controls choose, while Esc closes. The choice panel remains live. The simulation checks discovery, distance, geometry,
alive state, event state, and costs. Invalid or repeated decisions do not consume
resources. Accepted cursed caches become `active` until their guardians die;
other simple accepted or declined events become `used` immediately.
Elite Hunt and Trial Chamber become `active` on acceptance, `expired` on refusal,
`completed` on success, or `failed` on death/abandonment. Their `wave` field is
zero before activation and one/two during the chamber. Only discovered objects
appear in this API; encounter enemy IDs and hidden reward rolls are not view fields.
Elite Hunt requires both elites defeated. Trial Chamber requires two waves of
two enemies while staying in its room; leaving the room fails, even on a final-kill
tick. Success releases 10 Gold per tier and two/three existing elite loot rolls
on the ground. Equipment drops retain their usual chances. Optional encounters do not gate the exit. Normal dungeons use their mandatory
objective; Trials require their boss. Ignoring optional encounters remains valid.

Historical facts are `dungeon_event_started`, `dungeon_event_declined`, and
`dungeon_event_completed`. Their `target_id` is the object ID and their data
includes `event_id`. Started facts include `outcome` and the applicable
`health_cost`, `gold_cost`/`gold_reward`, or `guardian_count` and `guardian_ids`.
The count describes the spawned wave; IDs include only guardians visible when
the event starts, and may be empty. Historical events retain that visible subset.
Completion outcomes
are `rewarded`, `won`, `lost`, or `guardians_defeated`. Rejected commands appear
in the world log and emit no success fact.

Dangerous encounters also emit `dungeon_event_wave` (public `wave`) and
`dungeon_event_failed` (public `reason`). Run-local encounter state is discarded
on return/death/load; saves restore in town and retain acquired resources/items.

## Normal dungeon objectives

`world.objective()` returns immutable public objective facts, or `None` in town,
training and Abyss Trials. Boss Hunt requires the boss; Purge counts the initial
hostile roster including the boss; Seal Breaker requires all seals plus the boss.
`world.seals()` includes only discovered seals. Inspect `progress`, `required`,
`completed`, `boss_defeated` and `next_action` without hidden target information.

```python
objective = world.objective()
if objective:
    print(objective.name, objective.progress, objective.required, objective.next_action)
for seal in world.seals():
    if seal.state == 'unused' and world.can_interact(seal):
        player.interact(seal)
```

Example 08 approaches discovered mandatory seals using the existing public path
queries. `seal_activated` reports a discovered seal ID; `objective_completed`
reports only `objective_type`. The [objective guide](docs/gameplay/DUNGEON_OBJECTIVES.md)
defines selection, summons, rewards and discarded-run rules. Existing user scripts
are never automatically rewritten.


## Inventory organization and character stash

Each character owns 60 equipment stash slots, separate from the unchanged 30
carried inventory slots. Equipment uses the existing stable item IDs and exact
rolls; Set is existing membership metadata, not a new rarity. Gold, materials and
potions remain counters. Stash never contributes stats, powers or equipped Set
counts and cannot be sold, salvaged, enhanced, dropped or equipped as carried gear.
Manual equip requires withdrawal first. Full equipment presets may atomically
equip exact character-stash items without intermediate withdrawal or separate
saves. Displaced gear prefers carried inventory, then stash; impossible final
arrangements reject the entire operation. Protection remains independent.

Approach Character Stash in town and use ordinary E/pointer interaction.
Click a visible row or use Up/Down to inspect; Enter or the labeled button moves
one selected item. Tab/Shift+Tab cycles carried list, stash list, details and actions; Escape closes (while
searching, Enter/Escape first ends search). No destructive double-click action.
Capacity shows used/total for both locations and visible count for the active list.
Filters never free capacity. The same controls also organize the I inventory panel:

| Control (or labeled pointer button) | Presentation operation |
| --- | --- |
| O | Cycle slot order → name → rarity → item level |
| M | Toggle ascending/descending primary sort |
| P | Cycle all/Common/Magic/Rare/Legendary filter |
| H | Cycle all/equipment-slot filter; rings match either ring slot |
| / | Focus text search, case-insensitive substring of display name |
| X | Clear text, rarity and slot filters; preserve sort choice |
| Mouse wheel | Scroll active list; selection remains bound to item ID |

Ascending rarity follows Common, Magic, Rare, Legendary. Sorted ties use ascending
case-insensitive name then ascending stable ID, regardless of primary direction.
Default slot order and all presentation operations preserve authoritative ownership,
item values and existing script iteration order, with no gameplay events or saves.
Selected IDs survive sorting/scrolling/refresh when visible; hidden/removed items
clear selection, which stays empty after clearing filters until explicitly selected.
Character switching resets selection, scroll and presentation controls. Search owns
text/keyboard input, including movement, skills and Programming Window shortcuts,
only while the game window has focus; dirty-script policies remain unchanged.
While inventory search is active, its bottom row owns input and the Search button
becomes **Done** to finish by mouse. Drop, Protect and ring-action buttons are
hidden until search ends, so those actions cannot fire through the field.

```python
from scriptfall import player

print(len(player.stash()), player.stash_capacity)  # immutable factual observations
# After approaching the town stash, queue one chosen stable ID:
if player.inventory():
    player.deposit(player.inventory()[0].id)
# In a later callback, a chosen stored item can be withdrawn:
# player.withdraw(player.stash()[0].id)
```

Inspection of owned stash is allowed anywhere. Mutations revalidate current
character, living/town/proximity/geometry, source location and target capacity when
commands execute. Deposit rejects equipped IDs; withdrawal never auto-equips.
Stale/duplicate/foreign/full requests emit `stash_rejected` with a message and no
partial transfer. `item_deposited`/`item_withdrawn` mean required persistence has
succeeded. Failed persistence restores original slots and exact item objects;
unrelated pending saves remain eligible for retry, without replaying the transfer.

Stash slots reference the character's canonical item instances. Missing, foreign,
duplicate, invalid or over-capacity locations trigger explicit corruption refusal;
no items are silently truncated or discarded during load.

## Item protection and bulk sale/salvage

`ItemView.protected` means **Protected from sale/salvage**. It blocks both single
and bulk sale/salvage; it does not prevent dropping, enhancement, reroll, script
modification commands or every possible item-loss mechanism. Only the owning
living character in town may call `player.set_protected(item_id, True/False)`.
Stored items also require the existing chest proximity/geometry rules. The flag
persists on the canonical item through equip, unequip, deposit and withdrawal;
old items default unprotected. No rarity-based protection or stat changes occur.
Manual inventory/stash/service inspection uses L to protect and Shift+L to unprotect.

Merchant Sell and Blacksmith Salvage use Space or a row click to explicitly
select stable IDs. Up/Down inspects; wheel scrolls. O/M sort/direction, P/H
rarity/slot filters, / search and X clear reuse organization controls. Sorting
preserves selected IDs; scrolling preserves off-screen selections. Filtering
clears IDs absent from the complete filtered result; clearing filters never
selects items. Character/service changes clear selections and confirmation;
removals/transfers/item changes refresh selection and invalidate pending previews.
Counts show selected, eligible filtered and eligible carried items. No automatic
selection, ranking, unequip or withdrawal occurs. [ / ] changes service pages;
Tab/Shift+Tab changes focus within the current page. Visible buttons expose the
same operations and preview/confirm/cancel actions.

`player.preview_sell(item_ids)` and `player.preview_salvage(item_ids)` require
1–30 unique explicit string IDs in a list/tuple. They return immutable quotes:
action, exact IDs and character, transaction sequences, per-item immutable views
(names/rarity/Set/enhancement), Gold/material results, rejection reasons and
high-value warnings, aggregate totals, and `executable`. Missing, foreign,
equipped, stashed and protected items reject the complete batch. Living town
Merchant/Blacksmith proximity and geometry are required. Repeated previews do
not mutate, save, emit committed events or consume RNG. Existing authoritative
pricing, salvage yields and Legendary power extraction remain unchanged.

Manual Enter previews; a second Enter explicitly confirms the exact batch.
Service tabs, brackets and service shortcuts cannot discard a pending quote or
switch away from it. Escape cancels the preview first; Up/Down or wheel pages through every previewed ID and result.
Invalid previews show their reasons and cannot confirm; cancel and correct the
selection. Python confirms by passing that exact quote to `player.sell_batch`
or `player.salvage_batch`, without an OS dialog. Both paths share live authority:
character, access, location, protection, exact item facts, quote outputs and
transaction sequences are revalidated. Changed quotes reject the whole batch
with refresh/repreview feedback. New loot never joins a frozen ID list.

Execution validates everything, removes the requested carried canonical items,
applies aggregate rewards and persists once. Save failure restores original
instances, slots/order, balances, power library and sequences, preserving unrelated
pending autosave work. No success is acknowledged before persistence. Successful
replay rejects rather than awarding again. `item_batch_completed` or
`item_batch_rejected` carries a frozen `receipt` with `success`, `action`, `ids`,
`gold`, `materials`, `unlocked` power IDs and `message`; failure reports zero
committed rewards. Protection success/failure emits `item_protection_changed` /
`item_protection_rejected`. Default inventory iteration remains slot order.

## Knight controls and factual views

Shield Guard uses its equipped skill-slot key. Manual direction comes from held
movement, a selected target or last facing; Shift+skill explicitly uses the world
pointer. Once committed, movement never rotates guard coverage. Resolve appears
in the resource HUD; the sidebar and World details expose readiness, remaining
guard time and committed 120-degree coverage. Sanctuary has a fixed world boundary.

Python submits the same command: `player.cast('shield_guard', direction=(1, 0))`
or an explicitly visible target. Use `player.attack(enemy)` for ordinary melee,
`player.cast('judgment', target=enemy)` within range, and
`player.cast('sanctuary')` to establish a fixed owner-only position.
`player.resource`, `player.max_resource`, `player.resource_name`,
`player.available_skills()` and `player.skill_ready(...)` expose normal cost,
rank and cooldown facts.

`player.effects()` returns immutable detached status views. Shield Guard includes
`direction`, `cone_cosine`, `remaining` and `resolve_generated`; Sanctuary includes
`position`, `radius` and `remaining`. None of these reads changes resource or
reveals hidden intentions. The existing per-callback observation snapshot reuse
continues unchanged. `knight_guarded` events contain prevented damage and bounded
gain without an enemy identity. No direction recommendation or rotation API exists.

The two [Knight examples](scripts/examples/README.md#knight-examples) provide
a level-one starter and a level-five Resolve strategy. The example browser loads
a buffer only; execution still requires explicit Run/Reload. See
[exact formulas and lifecycle](docs/gameplay/CLASS_MECHANICS.md).

Assassin: `player.mark` returns an immutable owned timer or None, with
`preparation_remaining`, `ready_remaining`, `ready`, `bonus`, and fog-filtered
`target_id`. Use ordinary `player.cast('patient_mark', target=enemy)` in a normal
slot; choose the later eligible hit yourself. See
[Assassin rules](docs/gameplay/CLASS_MECHANICS.md).
The `mark_consumed` event's `bonus_damage` is the additional resolved
damage after critical/armor calculations and temporary target defenses, before
the existing overkill clamp. It describes the same hit that consumes the mark.

## Legendary observations

`player.equipment()` and carried/stashed item views expose immutable
`item.legendary_power` with stable `id`, `name`, exact `description` and `class_id`.
Class eligibility is explicit: off-class equipment retains identity and ordinary
stats but does not activate its power. Identical equipped power IDs activate once.
The [generated catalog](API_REFERENCE.md#legendary-power-catalog) includes the
Summoner/Knight/Barbarian/Assassin powers. Effective skill cost/damage
previews use the same preparation as casts. Temporary effects never enter presets
or saves; accepted commands use the shared manual/Python combat pipeline.


## Ground Loot Filter and Auto-Loot

The existing settings panel provides separate Show ground and Auto-Loot rules for
Common, Magic, Rare, Legendary, Set, Gold and materials. Show ground defaults to
all categories. Set metadata takes precedence over rarity; hiding Sets or
Legendary requires its own explicit toggle. There are no presets or scoring rules.
Hide changes presentation only: markers, labels and manual click/F-key selection.
Known ground drops remain in scripting queries, and `player.pickup(drop_or_id)`
can explicitly collect a filtered drop under normal sight/range/capacity rules.
Fog discovery and current line of sight remain separate from display filtering.

Auto-Loot defaults off. Its independent category policy initially allows Gold and
materials only. It examines at most 64 live candidates every 250 ms and uses the
normal 24-unit pickup radius, current sight and canonical pickup command. Full
inventory leaves equipment in the world; independently eligible currency/materials
continue. Status appears in the sidebar information without repeated pickup notifications.
Potions have no ground-drop representation and therefore no ground policy toggle.
Auto-Loot never equips, protects, stashes, sells or salvages items.

Rules persist in existing global game settings, shared between characters using
the same database, with no gameplay schema or API version change. Existing settings
load show-all and Auto-Loot off. Python exposes frozen `player.loot_filter`,
`player.auto_loot_policy`, `player.auto_loot_enabled` and `player.auto_loot_status`;
configuration changes use the manual settings panel. Ordinary pickup and Auto-Loot
share the existing deferred application-save lifecycle: failed saves retain live
ownership for retry, rather than rolling back or acknowledging durable storage.

Universal Evade uses an explicit world-space direction: `player.evade((1, -1))`
or a cardinal name such as `player.evade("east")`. It moves up to 40 units with
normal geometry/known-terrain authority and grants a 0.20-second direct-enemy-hit
window. Two transient charges recharge sequentially every four simulation seconds.
Inspect frozen `player.evade_state` for charges, next-charge seconds, active window
and effective constants. This exposes no future attacks or hidden enemies. DoT,
hazards and HP costs still apply. See [the combat contract](docs/gameplay/SKILL_SYSTEM.md).


Elite/boss mechanics expose factual visible `EntityView.effects` IDs `warden_warning`, `warden_active`,
`pursuer_warning`, `pursuer_active`, `boss_transition` and `boss_phase_2`.
`world.hazards()` includes `VOLATILE`, `ARCANE WARNING`, `ARCANE ACTIVE` and
`WARDEN CLEAVE`; only current visible position/radius/remaining/category facts are
exposed. `ARCANE ACTIVE` counts down active lifetime, not time until one future hit.
No hidden cooldowns, future RNG or dodge directions are supplied. See
[the encounter contracts](docs/gameplay/MONSTERS.md).

Equipment observations expose factual `base_id`, `base_name`, `base_stats` and
combined `modifiers`; enhancement affects the base stats shown. See the
[equipment-base catalog](docs/gameplay/EQUIPMENT_BASES.md) for current profiles
and loot selection. Use the existing inventory/stash/service APIs for every base.

Abyss Trial rules and completion XP policy are described in
[Dungeon Mutators](docs/gameplay/DUNGEON_MUTATORS.md).

## Class Talents

`player.talent_points` is the available Talent currency, separate from
`player.skill_points`, `player.attribute_points` and `player.paragon`.
`player.talents()` returns six immutable factual node views for the character's
class. Each exposes `id`, `node`, `allocated`, `state` and `reason`; `node` contains
the path ID/name, tier, cost, prerequisite, affected skill IDs, condition, exact
field/magnitude/cap and description. These are mechanics, not recommendations.

```python
for talent in player.talents():
    print(talent.id, talent.node.cost, talent.state, talent.reason)
# Deliberate caller choice; preview is pure, allocation is deferred.
quote = player.preview_talent(player.talents()[0].id)
print(quote.cost, quote.spent, quote.available, quote.effects, quote.after)
player.allocate_talent(player.talents()[0].id)
# Free living-town reset, using the manual Build panel's domain command.
player.reset_talents()
```

Grants are exactly levels 20/24/28/32/36/40. Tier costs are 1/1/2, one allocation
per node, with previous-tier dependencies. Preview has the proposed allocation,
weighted spent/available budget, active effect contracts and combined final Stats.
Conditional contracts are listed explicitly; current equipped skill observations
use the same authoritative preparation as actual casts. No target search, advice,
RNG draw or mutation occurs in previews. Pending commands revalidate on execution.

Talents never cause extra attacks or secondary damage calculations. Primary
committed casts establish at most one previous-action token, lasting three
simulation seconds; any intervening cast replaces it. Class Counter alone opens
its three-second follow-up; Evade does not. Accepted Focus/Regroup opens a
three-second command opportunity at most once per six seconds. Applicable paid
Talent discounts share the existing passive 50% percentage ceiling before equipment
Set reductions. Spirit Discipline's fixed reduction applies first, with a minimum
cost of 1 before that percentage stage. For example, rank-one Turning Sweep costs
16 Spirit: rank-five Spirit Discipline subtracts 5, then active rank-five Counter
Cadence (20%) plus Ready Sweep (10%) makes the cost `(16 - 5) × 0.70 = 7.7`.
The current/next-rank skill previews and `skill_ready()` use this same cost; Set
reductions follow it. With Talents allocated, all ordinary, sequencing and Set **refunds** share a 75%
ceiling of the actual paid action cost. Explicit class generators/restores remain
separate; hit generators require the existing positive primary outcome.

New presets capture Talents in both capture modes. Preview includes
`talent_changes`, `talent_points` and `talent_effects`; Full and Build-only apply
the Talent recipe. Old recipes with no field preserve current allocation; a
present empty recipe intentionally resets it. Paragon is excluded and preserved.
Failed saves restore build, Talents, equipment locations, stats/vitals and all
pre-existing effects/tokens. Removing duration Talents drops affected boosted
class windows only after success. Cast-earned poison/burn/slow snapshots retain
the normal ranked-skill contract; no temporary Talent token is persisted.

Character `skill_build_json` accepts an optional `talents`
object mapping stable node IDs to the single allocated value `1`; costs come from
the catalog. Zero allocation needs no Talent entries. Preset
`payload_json` accepts an optional tuple/list recipe under `talents`; newly saved
recipes always include it, including `[]`. Duplicates, wrong classes, non-integer
or repeated allocations, unmet dependencies and over-budget maps reject load.
Missing data defaults to zero character allocation without changing other fields.
The [class/build guides](docs/gameplay/BUILDS.md) describe the available paths;
use live node descriptions and the generated API catalog for exact contracts.

## Journey progress

`world.journey` is an immutable observation of earned chapter goals and next-step
guidance. It does not enter dungeons, grant rewards or change unlock rules.
Read `completed`, `current_chapter`, `next_action` and `chapters`; each chapter
reports completed goals and remaining normal tiers/Trials. See the
[journey guide](docs/gameplay/JOURNEY.md) for exact requirements.

```python
from scriptfall import world

def update():
    if world.in_town():
        print(world.journey.next_action)
```
