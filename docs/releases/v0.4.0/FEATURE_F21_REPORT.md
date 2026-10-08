# F21 Controls and Keybinding UX

> Historical baseline record. Counts, outcomes and task-scope statements describe
> this report’s original run. Use [the current index](../../README.md) for present rules;
> prior results do not establish current native or gameplay acceptance.

## Production inventory (completed before production edits)

Source: `ui/bindings.py`, `app.py`, `programming.py`, `programming_window.py`,
`editor.py`, `example_browser.py`, `release.py`, `settings.py`, `items.py`,
`stash.py`, `item_safety.py`, `builds.py`, `services.py`, `forge.py`, `enhance.py`.
The generated controls reference records every named action and local binding.

- Movement: W/A/S/D and arrows, held game-window-owned presses.
- Combat: Space basic attack; 1–4 equipped slots, Shift aims; C Evade toward pointer;
  Q Potion; G/H Summoner Focus/Regroup. No other class-specific manual command.
- World: E interaction (including services/stash/dummy), F pickup; N Trials,
  T theme, brackets tier. Tab loot labels, L log, R restart after death.
- Panels: I Inventory, B Build, F3 Settings, Esc close/pause.
- Programming: F4 open/focus; F5 run, F6 Python pause, F7 simulation pause,
  F8 step, F9 stop, F10 API, F11 template, F12 events, backtick console.
  Cmd/Ctrl+S saves game or script by focus; Shift explicitly overwrites script conflicts.
- Mouse: left click contextual move/attack/pickup/interact; UI row/button selection;
  editor cursor/Shift selection; wheel scroll. Pointer coordinates use DisplayTransform.
  No prior remappable mouse handling; no controller handling.
- Modal/menu: arrows/Enter/Esc; service Enter previews then confirms; Esc cancels
  before closing. Inventory U/D equip/drop, F1/F2 ring slots, J/K comparisons,
  V stats, C comparison. Build arrows/1–4, Enter learn, E/U equip, R respec,
  Tab Skills/Attributes/Presets/Paragon; N/F2/O/Delete preset operations.
- Organization: O/M sort/direction, P/H filters, / search, X clear; stash Tab switches,
  Enter transfers. L/Shift+L protection; Space bulk selection. Blacksmith V/H service
  (Shift+H from salvage), forge S/R/P/Tab/A and arrows/Enter.
- Text: TEXTINPUT inserts Unicode; Backspace edits names/search; Enter/Esc exits
  search/name input. Editor Cmd/Ctrl+A/C/X/V/Z/Y and Shift+Z, navigation/selection,
  newline/indent/delete; example browser owns search, arrows/pages/Enter/Esc.
- Development: launch flags and acceptance controllers only; no debug cheat keys.
- Settings: global Preferences fields persisted individually in SQLite Setting rows;
  no control preference existed. Keymap test/internal overrides rejected duplicate keys.

Duplicates are contextual: arrows movement/navigation, C Evade/compare/consumables,
E interact/equip/category, H Regroup/filter/service, N Trials/preset, R restart/respec/
reroll, Tab labels/panel tabs, Space attack/bulk selection, L log/protection.
Named defaults have no same-context duplicates. Shift+H is an intentional service
selector distinction. Raw checks remain for fixed editor/navigation, protection,
bulk selection, search termination and example scrolling; they are UI-owned.
Detached Programming routing preceded main-window modals and could open Programming
or dispatch function shortcuts through a panel; modal precedence needs correction.
Search/name routing already consumed keyboard/text before gameplay; existing tests
cover editor isolation, dirty confirmations and held-key focus clearing.

## Layout decision

Keep the supported defaults above. C Evade remains reachable with the left thumb
while WASD and pointer targeting stay familiar; ergonomics require owner testing.
No change to Evade/domain/Python semantics. Arrow movement alternatives remain
explicit supported defaults. Menu arrows, Enter and Esc remain fixed recovery keys.

## Implementation and compatibility

`ACTION_REGISTRY` describes the established stable IDs, display names, contexts,
defaults, remappability, keyboard/mouse permissions and categories. `Keymap` compiles
cached reverse lookups once when settings change. Gameplay, local UI/menu,
Programming, modal and text-entry handling share the existing SDL event loop.
Programming shortcuts intentionally work from gameplay and Programming focus;
modal main-window ownership precedes that routing. Fixed local navigation/editor
conventions remain documented and UI-owned. No extra event loop or framework.

Controls is available from title, pause and the existing Settings panel. All
registry entries are inspectable, including fixed controls. Arrow/wheel selection
scrolls the list; category, context and modified state are visible. Enter captures
an unmodified keyboard input or supported Mouse 2/3, previews it, then confirms.
Esc cancels. Conflicts name the other action and reject the proposal. Delete
previews reset-one; R previews reset-all; Enter commits, Esc cancels. Reset-one
rejects if another customization occupies its default; reset-all always restores
registry defaults. Enter/Esc, menu arrows, F3 and Programming shortcuts remain
fixed. Mouse 1 remains contextual pointer/UI selection; wheel remains scrolling.
Movement/panel shortcuts require keyboard inputs. Modifiers remain reserved for
native editing and Shift skill aiming; modified rebind proposals are rejected.

`Preferences.control_bindings` stores immutable stable-ID/binding pairs serialized
through existing global SQLite Setting rows. Existing safe settings transactions
write Preferences together, preserving unrelated preference fields and other rows.
Missing/new actions use defaults; unknown/removed IDs and overrides for fixed
controls are ignored. Invalid/conflicting stored overrides warn and fall back as
one group to registry defaults without discarding audio/graphics/loot preferences.
There were no historical persisted action IDs, so no rename aliases are needed.
Display-name changes do not affect IDs. Defaults and customized settings reload
in a fresh process. Original saves/settings/scripts/backups were not accessed for
mutation; validation uses temporary databases and isolated working directories.

Main-window panels prevent Programming window-opening/runtime shortcuts from
propagating. Search and preset-name fields consume text before global routing.
Detached and embedded editor typing remain isolated; clipboard, multiline paste,
selection, undo, example search and dirty-buffer decisions retain their existing
contracts. Movement clears across focus/modal changes and requires fresh presses.
Both keyboard and mouse action edges reject duplicate presses until release.
Pointer targeting and exactly four skill-slot semantics remain unchanged.
Summoner commands still submit the existing domain commands; unavailable classes
retain domain-owned harmless rejection. No gameplay mechanics or scripting API
changed; application/API/schema 16 versions are unchanged.

Both controls references are generated from registry defaults, independent of
active customization; in-game binding labels reflect current settings. README
and SCRIPTING describe remapping, persistence and focus ownership. No second
handwritten remappable-action table was added.

## Performance

Five repetitions of 280,000 mixed gameplay/inventory/menu/editor events against
read-only archived HEAD: median **0.554 µs/event before, 0.203 µs/event after**,
absolute delta **−0.351 µs/event**. Dispatch excludes settings application and SDL
polling/rendering; it does not certify native latency or ergonomics. Maps are
compiled on settings changes, never per gameplay object/frame/key press.
Receipt: `build/validation/batch-f21/dispatch.json`.

## Native/frozen owner checklist

**Native/frozen acceptance remains pending.** The unchanged display blocker was
not reprobed, and no prior integration candidate was rebuilt. Automated events
cannot establish comfortable reachability, native clipboard integration or good UX.

On the owner desktop, check:

- WASD and documented arrow alternatives with pointer targeting; Space and exactly
  four slots; passive/empty slots do not cast. Hold movement while using C Evade.
- Q Potion versus E interaction; F loot and contextual left click; G/H Summoner
  Focus/Regroup, and harmless behavior on another class.
- I/B major panels; stash, merchant, Forge/Enhance, Paragon and example browser.
  Confirm/cancel previews once; verify no skill or Programming shortcut leaks.
- Title/pause/Settings Controls: scroll every row, long labels, modified labels;
  keyboard rebind, Mouse 2/3 rebind, conflict rejection, cancel/apply, confirmed
  reset-one/reset-all, save/relaunch and fixed recovery controls.
- Programming: type WASD, 1–4, C/Q/E/G/H; multiline paste, copy, select, undo;
  example/inventory/service search and preset rename; dirty Save/Discard/Cancel.
  Regain game focus and verify a fresh press resumes gameplay with no stale movement.
- Native mouse targeting coordinates, menu click ownership and font readability.

F7 historical attribution remains **E — unresolved**. Work stops after F21;
no staging, commit/tag, push/publish, version bump or release operation was performed.

## Validation and retained retries

Receipts are under `build/validation/batch-f21/`:

- Initial existing controls/Programming focus: **68 passed**.
- Expanded focus: **262 passed / 1 failed** because the Controls navigation row
  entered the preference-only `OPTIONS` contract. Production now keeps navigation
  rows separate; the unchanged F13 assertion passes. Corrected retry: **263 passed**.
- Additional F21 tests: **97 passed / 2 failed**, caused by an unused incorrect
  test import of `game.command_queue`. Removing that import yielded **268 passed**
  across F21/controls/Programming/F13/persistence, including **99 F21 cases**.
- Initial complete suite: **4,118 passed / 11 failed**, zero errors/skips,
  all **4,129** collected cases executed once, **66.21s**. Importing pygame during
  default Preferences construction printed its banner into fresh-process JSON/hex
  receipts. Default settings now avoid that import; custom-binding validation
  suppresses the library support banner. Original Paragon/stash/Summoner assertions
  remain unchanged. Corrected focused run: **502 passed in 18.11s**. The new custom
  settings fresh-process test now validates the entire stdout as JSON.
- Archived settings fixture harness initially parsed database migration logging as
  JSON. The disposable harness now disables its database log callback; archived
  HEAD fields match current fields exactly and controls use defaults. Both logs
  are retained. No production assertions changed for this harness correction.
- All **18 maintained validators passed**: **47 headless flows**, **51 examples**,
  **23 save layouts**, generated API/docs/controls/example sync, catalog/build/rank
  audits, strategy/build/economy/enhancement/item-value and F11/F12 receipts.
  Controls/docs and 23 save layouts were checked again after the headless correction.
- **63 historical combat dictionaries** and **36 navigation/map/drop layouts** match
  read-only archived HEAD exactly (`regression-summary.json`). No combat goldens
  were changed. Archived/current/default/partial/invalid/unknown/conflicting controls,
  reset and fresh-process settings have dedicated checks; F13 and existing
  Programming focus coverage are retained.

No assertion weakening, new skips, runtime-budget widening or integration rebuild.

Final full command (after final production changes):

```text
.venv/bin/python -m tools.run_tests --workers 4 --timings build/validation/batch-f21/full-final/full.xml --output build/validation/batch-f21/full-corrected
```

**4,129 passed**, zero failures/errors/skips, four zero worker exits, every
collected case executed once, **69.38s**. This is **99 more** than the starting
4,030 tests. No production changes follow this run. Final docs check passes
72 Markdown files, both generated API references, 51 example syntax/API checks,
184 Python snippets and required license resources; generated controls and
`git diff --check` pass. Full initial/corrected XML, logs and summaries are retained.
