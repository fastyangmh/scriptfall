# Scriptfall controls

Generated from `ui/bindings.py` and this interaction design by `python -m tools.controls_docs`.
Both repository and packaged copies must match. In-game hints use the **active** keymap;
the tables below show defaults. Title, Pause and Settings all expose Controls.

## Shared input rules

Event ownership is: focused window → topmost confirmation/rebind capture → text input →
current panel/focus region → gameplay. A consumed event cannot also act on the world.
Tab advances focus, Shift+Tab reverses it, and [ / ] changes pages. Arrows select within
the focused region, Enter executes its main action and Esc cancels the innermost operation.
A fresh press is required after focus/panel/capture transitions; held keys never replay.
Arrow navigation and text editing may repeat. Combat, transactions, toggles and confirmations
are one action per physical press, including backends without a repeat flag.
A preview and its confirmation always require separate input events.

All Character sections, World details/Map/Journey, town management services, Settings and Pause freeze simulation and Python.
Permitted management commands still validate, apply and save without advancing time.
Closing resumes without catch-up; single-step cannot bypass a management overlay.
Programming has independent script Run/Pause/Stop and simulation Pause/Step controls.
Dungeon event choices remain live. Readouts, previews and rendering never advance time or RNG.

## Return to town

**R** (or the remapped return/restart binding) returns a living player from anywhere
in a dungeon or Abyss Trial to town. It requires active gameplay input; panels,
confirmations, text fields and the focused editor retain their keys.
The same action still restarts a dead player and does nothing for a living player
already in town or training. Existing saved `restart` bindings remain valid.

Voluntary return keeps earned XP, owned items and currencies and restores HP/resource.
It discards uncollected ground loot and temporary encounters, ending the run without
a clear, next Trial unlock or completion XP bonus, even when its objective is complete.
Use E/click at the active exit to record a completion. Scripts can submit the same
return action with `world.return_to_town()`; the current simulation/runtime is retained.
Manual return pauses running Python so it cannot immediately re-enter a dungeon;
F6 resumes the retained script state. The API leaves automation under script control.

## Complete gameplay action table

| Action ID | Player name | Default input | Context | Trigger | Remappable | Feedback | Existing action decision |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `move_up` | Move Up | UP | gameplay | Held | Fixed | Player walks in held direction; diagonal speed normalized, opposites cancel. | Adjusted: fixed arrows; remove WASD and remapping to prevent alternate walking. |
| `move_left` | Move Left | LEFT | gameplay | Held | Fixed | Player walks in held direction; diagonal speed normalized, opposites cancel. | Adjusted: fixed arrows; remove WASD and remapping to prevent alternate walking. |
| `move_down` | Move Down | DOWN | gameplay | Held | Fixed | Player walks in held direction; diagonal speed normalized, opposites cancel. | Adjusted: fixed arrows; remove WASD and remapping to prevent alternate walking. |
| `move_right` | Move Right | RIGHT | gameplay | Held | Fixed | Player walks in held direction; diagonal speed normalized, opposites cancel. | Adjusted: fixed arrows; remove WASD and remapping to prevent alternate walking. |
| `basic_attack` | Basic Attack | SPACE | gameplay | Single press | Yes | Selected target receives an in-range attack; failure explains range/visibility. | Adjusted: keyboard target/facing resolves without pointer dependency. |
| `evade` | Evade | C | gameplay | Single press | Yes | Movement/facing direction; charge and cooldown update or blocked reason. | Adjusted: keyboard target/facing resolves without pointer dependency. |
| `skill_slot_1` | Skill Slot 1 | 1 | gameplay | Single press | Yes | Slot casts or reports empty/passive/cooldown/resource/target restriction. | Adjusted: keyboard target/facing resolves without pointer dependency. |
| `skill_slot_2` | Skill Slot 2 | 2 | gameplay | Single press | Yes | Slot casts or reports empty/passive/cooldown/resource/target restriction. | Adjusted: keyboard target/facing resolves without pointer dependency. |
| `skill_slot_3` | Skill Slot 3 | 3 | gameplay | Single press | Yes | Slot casts or reports empty/passive/cooldown/resource/target restriction. | Adjusted: keyboard target/facing resolves without pointer dependency. |
| `skill_slot_4` | Skill Slot 4 | 4 | gameplay | Single press | Yes | Slot casts or reports empty/passive/cooldown/resource/target restriction. | Adjusted: keyboard target/facing resolves without pointer dependency. |
| `focus_minions` | Focus Minions | G | gameplay | Single press | Yes | Selected legal target becomes minion focus; unsupported-class reason. | Adjusted: keyboard target/facing resolves without pointer dependency. |
| `regroup_minions` | Regroup Minions | H | gameplay | Single press | Yes | Minions return toward player; unsupported-class reason. | Retained: existing purpose and authoritative command validation. |
| `use_health_potion` | Use Health Potion | Q | gameplay | Single press | Yes | HP, potion count and cooldown update or unavailable reason. | Retained: existing purpose and authoritative command validation. |
| `interact` | Interact | E | gameplay | Single press | Yes | Closest in-range object with clear geometry opens/activates; HUD and event choices use the same target. Locked exits retain objective feedback. | Retained: existing purpose and authoritative command validation. |
| `pickup` | Pickup | F | gameplay | Single press | Yes | Nearby visible eligible loot is collected; capacity/range feedback. | Retained: existing purpose and authoritative command validation. |
| `inventory` | Inventory | I | gameplay | Single press | Yes | Open Inventory from any other Character section; press again in Inventory to close. Section changes remain paused. | Adjusted: direct sections in one character workspace, avoiding stacked management windows. |
| `build_panel` | Skills | B | gameplay | Single press | Yes | Open the skill gem board from any other Character section; press again in Skills to close. Section changes remain paused. | Adjusted: direct sections in one character workspace, avoiding stacked management windows. |
| `world_info` | World Info | M | gameplay | Single press | Yes | Either saved binding toggles complete world/target/effect/objective facts, map and journey; freezes world and Python while open. | Added: full read-only details preserve information abbreviated in the combat HUD. |
| `programming_window` | Programming Window | F4 | programming | Single press | Fixed | Named panel or runtime state updates; focused owner handles the event. | Retained: existing purpose and authoritative command validation. |
| `settings` | Settings | F3 | menu | Single press | Fixed | Named panel or runtime state updates; focused owner handles the event. | Retained: existing purpose and authoritative command validation. |
| `back` | Back | Esc | menu | Single press | Fixed | Cancel innermost edit/confirmation, then return; gameplay opens Pause. | Retained: existing purpose and authoritative command validation. |
| `loot_labels` | Loot Labels | V | gameplay | Single press | Yes | Ground names show/hide; Auto-Loot setting remains independent. | Adjusted: V frees Tab for target/focus navigation. |
| `target_next` | Target Next | TAB | gameplay | Single press | Yes | Visible legal target marker and name change; empty set clears selection. | Added: complete combat without moving the pointer. |
| `target_previous` | Target Previous | Z / Shift+Tab | gameplay | Single press | Yes | Visible legal target marker and name change. | Added: complete combat without moving the pointer. |
| `clear_target` | Clear Target | BACKSPACE | gameplay | Single press | Yes | Clear enemy selection; ground/direction skills return to facing aim. | Added: complete combat without moving the pointer. |
| `aim_nearer` | Aim Nearer | - | gameplay | Single press | Yes | Clear selected enemy and move facing ground aim nearer; marker respects skill range. | Added: complete combat without moving the pointer. |
| `aim_farther` | Aim Farther | = | gameplay | Single press | Yes | Clear selected enemy and move facing ground aim farther; marker respects skill range. | Added: complete combat without moving the pointer. |
| `toggle_log` | Toggle Log | L | gameplay | Single press | Yes | Named panel or runtime state updates; focused owner handles the event. | Retained: existing purpose and authoritative command validation. |
| `restart` | Return to Town / Restart | R | gameplay | Single press | Yes | Living dungeon player returns to town without a clear and pauses running Python; F6 resumes. Dead player restarts; living town/training unchanged. | Adjusted: living dungeon return; retain action ID and saved rebindings. |
| `theme` | Theme | T | gameplay | Single press | Yes | Selected dungeon theme label changes. | Retained: existing purpose and authoritative command validation. |
| `trials` | Trials | N | gameplay | Single press | Yes | Selected normal/Trial mode and unlock state change. | Retained: existing purpose and authoritative command validation. |
| `previous_tier` | Previous Tier | [ | gameplay | Single press | Yes | Selected dungeon tier decreases within unlocked bounds. | Retained: existing purpose and authoritative command validation. |
| `next_tier` | Next Tier | ] | gameplay | Single press | Yes | Selected dungeon tier increases within unlocked bounds. | Retained: existing purpose and authoritative command validation. |
| `run_script` | Run Script | F5 | programming | Single press | Fixed | Named panel or runtime state updates; focused owner handles the event. | Retained: existing purpose and authoritative command validation. |
| `pause_script` | Pause Script | F6 | programming | Single press | Fixed | Named panel or runtime state updates; focused owner handles the event. | Retained: existing purpose and authoritative command validation. |
| `pause_simulation` | Pause Simulation | F7 | programming | Single press | Fixed | Named panel or runtime state updates; focused owner handles the event. | Retained: existing purpose and authoritative command validation. |
| `step_simulation` | Step Simulation | F8 | programming | Single press | Fixed | One tick while explicitly paused; ignored in management overlays. | Retained: existing purpose and authoritative command validation. |
| `stop_script` | Stop Script | F9 | programming | Single press | Fixed | Named panel or runtime state updates; focused owner handles the event. | Retained: existing purpose and authoritative command validation. |
| `api_reference` | Api Reference | F10 | programming | Single press | Fixed | Named panel or runtime state updates; focused owner handles the event. | Retained: existing purpose and authoritative command validation. |
| `template` | Template | F11 | programming | Single press | Fixed | Named panel or runtime state updates; focused owner handles the event. | Retained: existing purpose and authoritative command validation. |
| `events` | Events | F12 | programming | Single press | Fixed | Named panel or runtime state updates; focused owner handles the event. | Retained: existing purpose and authoritative command validation. |
| `console` | Console | ` | programming | Single press | Fixed | Named panel or runtime state updates; focused owner handles the event. | Retained: existing purpose and authoritative command validation. |

## Pointer, modified and local actions

| Action ID | Player name | Default input | Context | Trigger | Remappable | Feedback / decision |
| --- | --- | --- | --- | --- | --- | --- |
| `pointer_primary` | Select / nearby interaction | Mouse 1 | World | Single click | Fixed | Adjusted: select legal enemy or interact/pick up within range; never walk or pursue. Empty ground has no move command. |
| `pointer_aim` | Explicit world aim | Shift + skill | Gameplay | Single press | Fixed modifier | Retained: valid world pointer supplies aim; HUD/outside-window pointer cannot become a world coordinate. |
| `focus_previous` | Previous focus / target | Shift+Tab | Panel / gameplay | Single press | Fixed modifier | Adjusted: reverse focused region or current target cycle; editor Tab remains indentation. |
| `scroll` | Scroll list / full detail | Wheel over region; PageUp/PageDown in panels | Panels / gameplay sidebar information | Repeat | Fixed | Retained: scroll owning region; details do not silently change another list selection. Gameplay sidebar wheel remains live; M details pauses. |
| `save` | Save character / script | Cmd/Ctrl+S | Focused game / editor | Single press | Fixed | Retained: save appropriate owner; error keeps unsaved state. |
| `overwrite_external` | Overwrite external script change | Cmd/Ctrl+Shift+S | Editor conflict | Single press | Fixed | Retained: explicit overwrite; ordinary save preserves conflict protection. |
| `editor.reload` | Reload saved script | Cmd/Ctrl+R | Editor | Single press | Fixed | Save / Discard / Cancel protects unsaved changes; failed reads retain the buffer. |
| `editor.zoom` | Code text size | Cmd/Ctrl++ / - / 0 | Editor | Repeat | Fixed | Increase / decrease / reset 10–28 px code text; selection, cursor and pointer positions reflow. Preference persists. |
| `editor.block_indent` | Indent / unindent touched lines | Tab / Shift+Tab | Editor | Repeat editing | Fixed | Preserves content and selection; one undoable edit. A selection ending at column zero excludes that final line. |
| `editor.drag_select` | Select code text | Left-button drag in editor body; Shift+click extends | Editor | Pointer motion | Fixed | Drag clamps to visible text edges; release, focus loss, panel/modal/close/detach cancels. Selection alone does not edit/save or add undo. |
| `programming.debug_details` | Complete debug snapshot | Cmd/Ctrl+D; sidebar details button | Programming | Single press | Fixed | Read-only captured state/queue/traceback; PageUp/PageDown or wheel reads all; Esc/Close returns. World stays live unless explicitly paused. |
| `protect` / `unprotect` | Protect / unprotect item | L / Shift+L | Item lists | Single press | Fixed | Retained: visible protected state guards sale/salvage. |
| `bulk_select` | Select item for bulk service | Space / row click | Sell / Salvage | Single press | Fixed | Retained: exact stable item IDs; preview names and totals before confirmation. |
| `text_entry` | Search / name / code | Unicode text / IME | Focused text field | Text / editing repeat | Fixed | Retained: WASD characters remain ordinary editable text; no gameplay intent. |
| `programming.cycle_panel` | Next / previous Programming panel | Cmd/Ctrl+Tab / Cmd/Ctrl+Shift+Tab; click tab | Programming | Single press | Fixed | Added: Editor, Console, API, Events, Examples remain reachable without consuming editor Tab. |
| `programming.examples` | Browse/load example script | Cmd/Ctrl+O; Examples button | Programming | Single press | Fixed | Added shortcut/pointer parity; dirty replacement has Save / Discard / Cancel. |
| `programming.toolbar` | Save, Run, Pause Py, Stop Py, Pause game, Step, Template, Examples | Named toolbar buttons; corresponding fixed shortcuts | Programming | Single click/press | Fixed | Added complete pointer route using the same semantic operations; no simulated keys. |

### Gems

| Action ID | Player name | Default input | Context | Trigger | Remappable | Feedback / decision |
| --- | --- | --- | --- | --- | --- | --- |
| `gems.place` | Place | E | gems | Single press | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `gems.rotate` | Rotate | R | gems | Single press | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `gems.remove` | Remove | U | gems | Single press | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `gems.learn` | Learn | L | gems | Single press | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `gems.shape` | Shape | V | gems | Single press | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `gems.reroll` | Reroll | F2 | gems | Single press | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `gems.auto` | Auto | A | gems | Single press | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `gems.mastery` | Mastery | M | gems | Single press | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `gems.bind_1` | Bind 1 | 1 | gems | Single press | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `gems.bind_2` | Bind 2 | 2 | gems | Single press | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `gems.bind_3` | Bind 3 | 3 | gems | Single press | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `gems.bind_4` | Bind 4 | 4 | gems | Single press | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |

### Navigation

| Action ID | Player name | Default input | Context | Trigger | Remappable | Feedback / decision |
| --- | --- | --- | --- | --- | --- | --- |
| `navigation.focus_next` | Focus Next | TAB | navigation | Single press | Fixed | Adjusted: [ / ] changes page; Tab changes focus. |
| `navigation.previous_tab` | Previous Tab | [ | navigation | Single press | Fixed | Adjusted: [ / ] changes page; Tab changes focus. |
| `navigation.next_tab` | Next Tab | ] | navigation | Single press | Fixed | Adjusted: [ / ] changes page; Tab changes focus. |

### World_Info

| Action ID | Player name | Default input | Context | Trigger | Remappable | Feedback / decision |
| --- | --- | --- | --- | --- | --- | --- |
| `world_info.focus_next` | Focus Next | TAB | world_info | Single press | Fixed | Adjusted: [ / ] changes page; Tab changes focus. |
| `world_info.previous_tab` | Previous Tab | [ | world_info | Single press | Fixed | Adjusted: [ / ] changes page; Tab changes focus. |
| `world_info.next_tab` | Next Tab | ] | world_info | Single press | Fixed | Adjusted: [ / ] changes page; Tab changes focus. |
| `world_info.scroll_up` | Scroll Up | UP | world_info | Repeat navigation/editing | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `world_info.scroll_down` | Scroll Down | DOWN | world_info | Repeat navigation/editing | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `world_info.page_up` | Page Up | PAGE UP | world_info | Repeat navigation/editing | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `world_info.page_down` | Page Down | PAGE DOWN | world_info | Repeat navigation/editing | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `world_info.close` | Close | Esc | world_info | Single press | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |

### Organization

| Action ID | Player name | Default input | Context | Trigger | Remappable | Feedback / decision |
| --- | --- | --- | --- | --- | --- | --- |
| `organization.sort` | Sort | O | organization | Single press | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `organization.direction` | Direction | M | organization | Single press | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `organization.rarity` | Rarity | P | organization | Single press | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `organization.slot` | Slot | H | organization | Single press | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `organization.search` | Search | / | organization | Single press | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `organization.clear` | Clear | X | organization | Single press | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |

### Stash

| Action ID | Player name | Default input | Context | Trigger | Remappable | Feedback / decision |
| --- | --- | --- | --- | --- | --- | --- |
| `stash.previous` | Previous | UP | stash | Repeat navigation/editing | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `stash.next` | Next | DOWN | stash | Repeat navigation/editing | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `stash.switch` | Switch | TAB | stash | Single press | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `stash.transfer` | Transfer | Enter | stash | Single press | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |

### Menu

| Action ID | Player name | Default input | Context | Trigger | Remappable | Feedback / decision |
| --- | --- | --- | --- | --- | --- | --- |
| `menu.previous` | Previous | UP | menu | Repeat navigation/editing | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `menu.next` | Next | DOWN | menu | Repeat navigation/editing | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `menu.confirm` | Confirm | Enter | menu | Single press | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `menu.back` | Back | Esc | menu | Single press | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |

### Inventory

| Action ID | Player name | Default input | Context | Trigger | Remappable | Feedback / decision |
| --- | --- | --- | --- | --- | --- | --- |
| `inventory.previous` | Previous | UP | inventory | Repeat navigation/editing | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `inventory.next` | Next | DOWN | inventory | Repeat navigation/editing | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `inventory.equip` | Equip | Enter | inventory | Single press | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `inventory.unequip` | Unequip | U | inventory | Single press | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `inventory.drop` | Drop | D | inventory | Single press | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `inventory.ring_1` | Ring 1 | F1 | inventory | Single press | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `inventory.ring_2` | Ring 2 | F2 | inventory | Single press | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `inventory.compare_ring_1` | Compare Ring 1 | J | inventory | Single press | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `inventory.compare_ring_2` | Compare Ring 2 | K | inventory | Single press | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `inventory.stats` | Stats | V | inventory | Single press | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `inventory.compare` | Compare | C | inventory | Single press | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `inventory.focus_next` | Focus Next | TAB | inventory | Single press | Fixed | Adjusted: [ / ] changes page; Tab changes focus. |
| `inventory.equipment_left` | Equipment Left | LEFT | inventory | Single press | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `inventory.equipment_right` | Equipment Right | RIGHT | inventory | Single press | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `inventory.previous_tab` | Previous Tab | [ | inventory | Single press | Fixed | Adjusted: [ / ] changes page; Tab changes focus. |
| `inventory.next_tab` | Next Tab | ] | inventory | Single press | Fixed | Adjusted: [ / ] changes page; Tab changes focus. |

### Character Skills

| Action ID | Player name | Default input | Context | Trigger | Remappable | Feedback / decision |
| --- | --- | --- | --- | --- | --- | --- |
| `build.previous` | Previous | UP | build | Repeat navigation/editing | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `build.next` | Next | DOWN | build | Repeat navigation/editing | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `build.previous_slot` | Previous Slot | LEFT | build | Single press | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `build.next_slot` | Next Slot | RIGHT | build | Single press | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `build.select_slot_1` | Select Slot 1 | 1 | build | Single press | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `build.select_slot_2` | Select Slot 2 | 2 | build | Single press | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `build.select_slot_3` | Select Slot 3 | 3 | build | Single press | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `build.select_slot_4` | Select Slot 4 | 4 | build | Single press | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `build.preset_capture` | Preset Capture | F3 | build | Single press | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `build.preset_mode` | Preset Mode | F4 | build | Single press | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `build.preset_save` | Preset Save | N | build | Single press | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `build.preset_rename` | Preset Rename | F2 | build | Single press | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `build.preset_overwrite` | Preset Overwrite | O | build | Single press | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `build.preset_delete` | Preset Delete | DELETE | build | Single press | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `build.attributes` | Next character section | ] | build | Single press | Fixed | Adjusted: [ / ] changes page; Tab changes focus. |
| `build.previous_tab` | Previous Tab | [ | build | Single press | Fixed | Adjusted: [ / ] changes page; Tab changes focus. |
| `build.focus_next` | Focus Next | TAB | build | Single press | Fixed | Adjusted: [ / ] changes page; Tab changes focus. |
| `build.learn_upgrade` | Learn Upgrade | Enter | build | Single press | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `build.equip` | Equip | E | build | Single press | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `build.unequip` | Unequip | U | build | Single press | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `build.respec` | Respec | R | build | Single press | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `build.detail_up` | Detail Up | PAGE UP | build | Repeat navigation/editing | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `build.detail_down` | Detail Down | PAGE DOWN | build | Repeat navigation/editing | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |

### Merchant

| Action ID | Player name | Default input | Context | Trigger | Remappable | Feedback / decision |
| --- | --- | --- | --- | --- | --- | --- |
| `merchant.buy` | Buy | LEFT | merchant | Single press | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `merchant.sell` | Sell | RIGHT | merchant | Single press | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `merchant.equipment` | Equipment | E | merchant | Single press | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `merchant.consumables` | Consumables | C | merchant | Single press | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `merchant.previous` | Previous | UP | merchant | Repeat navigation/editing | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `merchant.next` | Next | DOWN | merchant | Repeat navigation/editing | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `merchant.confirm` | Confirm | Enter | merchant | Single press | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |

### Forge

| Action ID | Player name | Default input | Context | Trigger | Remappable | Feedback / decision |
| --- | --- | --- | --- | --- | --- | --- |
| `forge.salvage` | Salvage | S | forge | Single press | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `forge.reroll` | Reroll | R | forge | Single press | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `forge.powers` | Powers | P | forge | Single press | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `forge.next_service` | Next Service | ] | forge | Single press | Fixed | Adjusted: [ / ] changes page; Tab changes focus. |
| `forge.previous_service` | Previous Service | [ | forge | Single press | Fixed | Adjusted: [ / ] changes page; Tab changes focus. |
| `forge.focus_next` | Focus Next | TAB | forge | Single press | Fixed | Adjusted: [ / ] changes page; Tab changes focus. |
| `forge.previous` | Previous | UP | forge | Repeat navigation/editing | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `forge.next` | Next | DOWN | forge | Repeat navigation/editing | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `forge.previous_choice` | Previous Choice | LEFT | forge | Single press | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `forge.next_choice` | Next Choice | RIGHT | forge | Single press | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `forge.affix` | Affix | A | forge | Single press | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `forge.confirm` | Confirm | Enter | forge | Single press | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |

### Blacksmith

| Action ID | Player name | Default input | Context | Trigger | Remappable | Feedback / decision |
| --- | --- | --- | --- | --- | --- | --- |
| `blacksmith.forge` | Forge | V | blacksmith | Single press | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `blacksmith.enhance` | Enhance | H | blacksmith | Single press | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |

### Enhance

| Action ID | Player name | Default input | Context | Trigger | Remappable | Feedback / decision |
| --- | --- | --- | --- | --- | --- | --- |
| `enhance.previous` | Previous | UP | enhance | Repeat navigation/editing | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `enhance.next` | Next | DOWN | enhance | Repeat navigation/editing | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `enhance.confirm` | Confirm | Enter | enhance | Single press | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |

### Settings

| Action ID | Player name | Default input | Context | Trigger | Remappable | Feedback / decision |
| --- | --- | --- | --- | --- | --- | --- |
| `settings.previous` | Previous | UP | settings | Repeat navigation/editing | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `settings.next` | Next | DOWN | settings | Repeat navigation/editing | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `settings.decrease` | Decrease | LEFT | settings | Single press | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `settings.increase` | Increase | RIGHT / Enter | settings | Single press | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |

### Reference

| Action ID | Player name | Default input | Context | Trigger | Remappable | Feedback / decision |
| --- | --- | --- | --- | --- | --- | --- |
| `reference.previous_category` | Previous Category | [ / LEFT | reference | Single press | Fixed | Adjusted: [ / ] changes page; Tab changes focus. |
| `reference.next_category` | Next Category | ] / RIGHT | reference | Single press | Fixed | Adjusted: [ / ] changes page; Tab changes focus. |
| `reference.focus_next` | Focus Next | TAB | reference | Single press | Fixed | Adjusted: [ / ] changes page; Tab changes focus. |
| `reference.scroll_up` | Scroll Up | UP | reference | Repeat navigation/editing | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `reference.scroll_down` | Scroll Down | DOWN | reference | Repeat navigation/editing | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `reference.page_up` | Page Up | PAGE UP | reference | Repeat navigation/editing | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `reference.page_down` | Page Down | PAGE DOWN | reference | Repeat navigation/editing | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |

### Editor

| Action ID | Player name | Default input | Context | Trigger | Remappable | Feedback / decision |
| --- | --- | --- | --- | --- | --- | --- |
| `editor.select_all` | Select All | Cmd/Ctrl+A | editor | Single press | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `editor.copy` | Copy | Cmd/Ctrl+C | editor | Single press | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `editor.cut` | Cut | Cmd/Ctrl+X | editor | Single press | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `editor.paste` | Paste | Cmd/Ctrl+V | editor | Single press | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `editor.undo` | Undo | Cmd/Ctrl+Z | editor | Single press | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `editor.redo` | Redo | Cmd/Ctrl+Y | editor | Single press | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `editor.save` | Save | Cmd/Ctrl+S | editor | Single press | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `editor.left` | Left | LEFT | editor | Repeat navigation/editing | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `editor.right` | Right | RIGHT | editor | Repeat navigation/editing | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `editor.up` | Up | UP | editor | Repeat navigation/editing | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `editor.down` | Down | DOWN | editor | Repeat navigation/editing | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `editor.page_up` | Page Up | PAGE UP | editor | Repeat navigation/editing | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `editor.page_down` | Page Down | PAGE DOWN | editor | Repeat navigation/editing | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `editor.home` | Home | HOME | editor | Single press | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `editor.end` | End | END | editor | Single press | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `editor.newline` | Newline | Enter | editor | Single press | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `editor.indent` | Indent | TAB | editor | Single press | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `editor.backspace` | Backspace | BACKSPACE | editor | Repeat navigation/editing | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |
| `editor.delete` | Delete | DELETE | editor | Repeat navigation/editing | Fixed | Retained: focused selection, value or operation updates; unavailable action reports reason. |

## Interface flow table

| Screen / state | Initial focus | Available operations | Result | Confirm / cancel | Return location | Simulation / Python |
| --- | --- | --- | --- | --- | --- | --- |
| Title / character selection | First/retained menu option | Arrows or Tab select; Enter/click opens; wheel over list selects; Home/End and PageUp/PageDown navigate list when short text fits | Selection stays visible; Gold, UTC creation/played times and stable ID distinguish characters | Esc returns; Quit exits title | Title | No simulation/runtime |
| New character / name | Name text + first class action | Unicode typing; Backspace; Change Class; Create | Nonempty name creates chosen class; no gameplay shortcuts | Create commits; Esc/Back cancels | Title | No simulation/runtime |
| Learn / Controls reference / diagnostics / credits / recovery | First option; text begins at top | PageUp/PageDown or wheel reads wrapped full text; arrows choose action | Read all content; recovery retains original save | Enter/click action; Esc/Back returns | Owning menu | No simulation/runtime |
| Gameplay / HUD / minimap / objectives | Game window; no target initially | Fixed arrows; target cycle; combat; nearby object/loot; label/log toggles; wheel over sidebar information | Selected target and command target agree; readable sidebar/bottom HUD keeps fixed text outside scene; full status/objective text scrolls | Esc opens Pause; M opens complete paused details | Gameplay | Live, including sidebar scrolling; manual movement/actions suspend automation callbacks temporarily |
| Ground item inspection | Shift+Enter opens the first visible filtered item; label or +N click selects an item | Tab/Shift+Tab cycles items; PageUp/PageDown or detail wheel reads properties; Enter or pickup button submits selected stable ID | Full properties/comparison and authoritative range/capacity rejection; F retains nearest pickup | Esc closes inspection; removed/hidden selection clears | Gameplay | Live; other modal/editor owners retain their input |
| World details / Map / Journey | Details region on World details page | M opens; [ / ] chooses details/map/journey; PageUp/PageDown or wheel reads complete content; Tab/ShiftTab focuses Details/Close | Complete effects, selected target, objective, mutators, map and earned journey chapters; read-only inspection | Esc or Close returns; M toggles | Gameplay | Simulation and automation paused; no ticks/RNG/state mutation |
| Dungeon return to town | Gameplay owns input; player is alive in a dungeon | R or remapped return/restart action from anywhere | Retain earned XP/possessions; refill HP/resource; discard ground loot and temporary encounters | Single press ends run without clear/unlock/completion bonus, even with an active exit; E at active exit completes normally | Town gameplay | Ordinary command in current simulation; running Python pauses with script state retained, F6 resumes; panels/editor retain their input |
| Death | Death notice / restart action | Restart key shown in death notice | Restart through normal game lifecycle | Restart is only legal while dead | Town/gameplay | Death/domain rules |
| Pause | Resume | Arrows/Tab or pointer selects Resume/Programming/API Reference/Settings/Controls/Learn to Play/Save/Return to Title/Quit | Selected destination or save result | Esc resumes; dirty code uses separate save/discard/cancel | Gameplay / chosen panel | Simulation and automation paused |
| Character workspace | Inventory for I; Skills for B | Direct header selects Overview / Inventory / Skills / Attributes / Presets / Paragon / Talents; [ / ] cycles sections; Tab changes focused region | One shared workspace; persistent gear or stats/skills summary; no extra window | Search/name/confirmation must finish or cancel before switching; Esc cancels inner state then closes | Gameplay | Simulation and automation paused; physical window size preserved |
| Character Overview | Equipment region and first gear slot | I then [ or click Overview; Tab/ShiftTab traverses equipment, carried items, stats, skills, details, actions; arrows/click select; PageUp/PageDown or detail wheel reads full text | Nine gear slots, all final stat groups and four manual gem shortcuts visible side by side; full selected details on the same page | Enter equips/unequips or opens the relevant management section; Esc closes | Character section or gameplay | Simulation and automation paused; inspection never mutates game data |
| Inventory Items / equipment | Carried item list; selected stable ID | Tab/ShiftTab changes region; arrows select every gear slot/item; Enter equip/unequip; U alias; D drop; Search/Done starts/ends text capture | Details, comparison and disabled reasons update; search owns its bottom row and hides Drop/Protect/Ring actions | Esc cancels inner search/action then closes workspace | Gameplay | Simulation and automation paused |
| Inventory Stats / comparison | Selected region or stat page | V Stats alias; C compare; J/K ring comparisons; details scroll; [ / ] chooses another Character section | Core/Offense/Defense/Utility and complete item facts available | Esc returns/closes | Inventory / gameplay | Simulation and automation paused |
| Organization / search / protection | Current list and stable item ID | O sort; M direction; P rarity; H slot; / search; X clear; L protect; Shift+L unprotect | Filter/sort preserve valid identity; hidden or removed selections clear | Enter/Esc ends text input; another Esc closes panel | Owning list | Inherits owner pause state |
| Merchant Buy / potions / Sell | Offer/item list | [ / ] modes; Tab focus; arrows select; Enter/button preview; Space selects bulk IDs | Named items, exact Gold cost/proceeds and unavailable reasons | Second Enter/confirm commits; Esc cancels preview first | Merchant list / gameplay | Simulation and automation paused |
| Forge Salvage / Reroll / Powers / Enhance | Item list | [ / ] service; Tab focus; arrows select choices; buttons/key aliases preview | Exact target, resource cost and effect; protected items excluded | Separate confirm commits; Esc cancels then closes | Owning service / gameplay | Simulation and automation paused |
| Stash carried / stored | Carried pane and stable item ID | Tab cycles carried/stored, details and actions; arrows/click select; Enter/Transfer moves item; sort/filter/search | Transfer validates capacity; selection reconciles after removal | Esc ends search before closing | Gameplay | Simulation and automation paused |
| Training dummy | Nearby world object or selected target | Attack/cast; E/Interact resets existing measurements | Town training DPS and elapsed time stay fixed on the right of the interaction strip below the scene; full hits/damage/crit remain in sidebar information and M World details; no XP/loot/Gold | Move away; no modal confirmation | Gameplay | Live |
| Character Skills | Gem inventory and 5×5 socket board | [ / ] character section; Tab/Shift+Tab focus; arrows select; E place/move, R rotate, Enter socket; U remove; L learn/rank; V cycle owned shapes; 1–4 bind/clear; A toggle auto-cast; F2 reforge shape; M mastery details. Mouse uses the same board cells and buttons. | Inspect footprints, compatible edge links, effective costs/cooldowns, manual keys and ash. Layout edits require town. | Reforge requires confirmation. Esc cancels placement or confirmation first. | Character / gameplay | Simulation and automation paused |
| Character Attributes | Attribute list | Arrows select; allocation buttons/keyboard; reset preview | Point budget and projected result | Separate confirm; Esc cancels first | Character / gameplay | Simulation and automation paused |
| Character Presets / name entry | Saved preset list | N save; F2 rename; Enter apply preview; O overwrite; Delete delete; pointer equivalents | Full name/difference/cost details; Unicode text owns keys | Separate confirm; Esc cancels naming or preview | Presets / Character | Simulation and automation paused |
| Character Paragon / Talents | Node list | Arrows/click inspect; Enter allocation preview; R reset preview; details scroll | Unlock/points/effect and unavailable reason | Separate confirm; Esc cancels before closing | Character / gameplay | Simulation and automation paused |
| Settings | First/retained setting | Arrows/Tab select; Left/Right or minus/plus adjust; boolean row click toggles; Controls row opens | Effective value persists; Show ground and Auto-Loot clearly separate | Esc/Back closes; ordinary preference changes apply immediately | Owning title/Pause/gameplay | Simulation and automation paused |
| Controls list | Selected action | Arrows/wheel select; Tab focuses Rebind/Reset one/Reset all/Back; row click synchronizes selection | Current/default key, modified marker and Fixed labels | Enter or explicit button starts one operation; Esc returns | Settings or owning menu | Inherits management pause |
| Controls capture / confirmation | Capture or Apply | Unmodified key/Mouse 2/3 proposes; Tab switches Apply/Cancel; click equivalent | Conflict reason or named proposed change; defaults preview before reset | Separate Enter/Apply saves; Esc/Cancel discards | Same selected controls row | Inherits management pause |
| Dungeon entrance / tier / theme / Trial | Nearby portal prompt | [ / ] tier; T theme; N Trial; Interact enters | Selection, unlock requirement and objective visible | World action validates; no forced walking | Dungeon gameplay | Live |
| Dungeon event choice / progress / completion | Nearby event choice | E/Interact opens live choices; arrows/Tab choose; Enter accepts; buttons match; Interact exits when legal | Choice result or unfinished objective reason; completion reward/result | Esc cancels choice only; normal exit interaction returns | Dungeon or town gameplay | Live; visible event status |
| Programming Editor, native or embedded | Retained editor caret | Unicode/IME text; cursor/selection; clipboard; undo/redo; save; script controls | Dirty/runtime/error state; pointer never supplies keyboard gameplay aim | Esc hides; unsaved replacement/exit opens nested confirmation | Retained editor buffer / game | Live unless explicitly paused; scripts have separate Run/Pause/Stop |
| Programming API / Console / Events / Examples | Current tab/category/list | Ctrl/Cmd+Tab cycles panels; Shift reverses; Ctrl/Cmd+O opens Examples; API [ / ] categories; arrows/page/wheel scroll; click tabs/toolbars | Full reference/output/example and runtime result | Example replacement protects dirty buffer; Esc returns/hides | Retained Programming tab/editor | Live unless explicitly paused |
| Dirty code / external edit / exit confirmation | Save / safe choice | Tab/arrows select; Save, Discard or Cancel; explicit conflict overwrite | Named pending operation and save error; failed save keeps buffer/window | Separate confirm applies; Esc cancels only this dialog | Previous screen and exact buffer | Host exit dialog pauses; owner otherwise retains its pause state |

## Arrow movement and keyboard combat

Only ↑ / ↓ / ← / → create ordinary manual movement. W/A/S/D do not walk, and
Controls cannot rebind movement or give another gameplay action an arrow key.
Opposite directions cancel; diagonals normalize speed; releasing one direction retains
the other. Focus loss, minimization and panel changes clear held manual intent.
An unrelated focus cleanup preserves legal Python navigation.

Clicking empty ground never walks. Clicking distant loot/NPCs or manually attacking a
distant enemy never approaches it; move with arrows until the range requirement is met.
Python `player.move()`, `player.move_to()` and scripted pursuit/attack remain available.
Monster/minion navigation, skill dash/teleport, recall and scene transitions are retained.

Tab chooses the next visible legal enemy; Shift+Tab or Z chooses the previous one.
The selected marker/name represents the command target and clears when it becomes illegal.
Backspace clears selection explicitly. - / = also clears selection and switches ground aim
back to movement/facing; the marker and distance label show the affected skill and range.
Keyboard single-target attacks/skills use the selected legal target, then nearest visible target. Movement direction
then selected target, then last facing provides direction; ground skills use the target
or the facing aim point; - / = changes distance by 16 units within 16–112 and skill range. Shift requests world
pointer aiming where supported. Evade follows current movement, then last facing.
Pointer resting on HUD, outside the window or in Programming never disables keyboard combat.
Every Mouse 2/3 gameplay binding requires a click inside the world, including interaction,
pickup, potions and target/aim controls. Attack, Evade, Focus and Regroup retain keyboard
selected-target / nearest-target and movement / facing semantics; mouse-bound skills use explicit pointer aim.
Sidebar, lower HUD, editor and letterbox clicks never supply world actions. An outside press
must be released before a fresh press inside the world can act; moving a held button inward cannot trigger it.
All range, sight, collision, resource, cooldown and skill displacement rules remain authoritative.
Manual inputs temporarily suspend automation callbacks while arrows are held or a manual
command executes. The next eligible callback resumes without catch-up.

Space attacks once per press. 1–4 are manual shortcuts for socketed skill gems; empty/passive keys
never cast, and cooldown/resource/locked states remain inspectable. C Evade keeps its
two charges, up-to-40-unit displacement, sequential 4-second recharge and 0.20-second window.
Q uses a Health Potion (up to 30% maximum HP, or 24% with Thin Vials; 30-second cooldown, stack five).
G focuses Summoner minions
on the selected legal target; H regroups. These commands never bypass class or domain rules.

E interacts with the nearby named object or resets nearby training metrics; F collects
nearby eligible equipment, Gold and materials. The Training Dummy grants no rewards.
Once a town training measurement starts, `Dummy DPS ... / ...s` stays on the right of the
interaction strip below the scene. Other status or objective updates do not replace it.
Full hits, damage and critical-hit measurements remain in sidebar information and M World details.
I opens Inventory and B opens Skills (the gem board) directly in the Character workspace. From another
Character section, these shortcuts switch sections while world and Python remain paused.
Press the same shortcut again in its own section to close. Esc first cancels
inner state, then closes the workspace. Confirmations, naming and search must finish or cancel
before switching sections; typed or confirming keys cannot select a different section.

## Rebinding and upgrade repair

Controls shows fixed arrow movement, fixed recovery/Programming keys and customizable actions.
Select a row by arrows or click; choose Rebind/Enter, press a key or Mouse 2/3, then separately
Apply/Enter. Reset one/Delete and Reset all/R also preview their scope before confirmation.
Buttons, row selection, Apply, Cancel and Back support mouse and keyboard focus.
Enter, Esc, arrows and Mouse 1 remain reserved. Wheel is scrolling. Modified bindings are
unsupported, preserving Shift aim/focus and native text editing. Changed rows show `*`.

Stored stable action IDs migrate locally: old movement overrides become fixed arrows;
other actions claiming arrows, invalid inputs or conflicting keys revert only where necessary.
Other valid custom bindings and all unrelated preferences/characters survive. Defaults reserve
their keys unless valid overrides free them; registry order resolves colliding custom overrides.
Unknown IDs are ignored. The title/Controls notice and game log explain repaired entries.
Persisted normalized overrides load identically in a new process; reset uses the same defaults.

## Reading, settings and editor conventions

Settings are shared across game instances. Each adjustment saves only the setting you
operated; unrelated values changed by another instance are retained. Explicit On/Off,
a capped volume/size adjustment and confirmed control resets still save that intended
value when it matches this window. Selection, capture, cancellation and closing do not.
Existing windows keep their local display; reopening loads the combined saved settings.

Full long text wraps and scrolls: PageUp/PageDown or wheel in detail/information regions.
Title lists use Home/End for first/last and PageUp/PageDown for one visible page when
the explanation fits. Overflowing text owns these keys when its region has pointer focus;
a text page with only Back always uses them for reading.
Long deletion warnings initially give Page/Home/End to the text and keep Cancel selected;
arrows or Tab switch navigation to the options. Character menus choose installed glyph coverage,
or explicitly show missing characters as Unicode code points without changing saved names.
Wheel uses the current pointer and fitted coordinates immediately, including the first wheel of a new menu.
Wheel over text scrolls overflowing text; over a list it selects; outside those regions it does nothing.
During gameplay, hover over the right-side STATUS / OBJECTIVE region and use the wheel
to read complete status, effects, feedback and objective text. Sidebar scrolling keeps play live.
M opens World details / Map / Journey for complete effects, targets, objectives,
mutators, map facts and chapter goals. [ / ] switches its three pages;
Tab/Shift+Tab focuses Details or Close. Esc/Close returns. Inspection pauses world and Python
without changing gameplay data, consuming RNG or advancing time.
Either saved World details binding toggles the panel. Ctrl/Cmd/Alt combinations do not
activate this gameplay toggle; Escape and the labeled Close control remain available.
Use Tab/Shift+Tab for focus and [ / ] for pages; literal brackets remain editable in code.
Character sections are Overview → Inventory → Skills → Attributes → Presets → Paragon → Talents.
The seven header buttons select sections directly; [ / ] cycles this single section list.
Tab/Shift+Tab changes focus regions inside the current section. Every section offers
keyboard selection and pointer actions. Resets, preset deletion/overwrite and trades expose
their object/cost/consequence before confirmation. Search/name capture owns all typed keys.
Inventory Search changes to Done while typing; Done or Esc ends capture before item actions.
Pending Merchant/Forge quotes retain ownership: [ / ], tabs and service shortcuts cannot
discard them. Confirm the displayed quote, or cancel with Esc before changing pages.
Overview shows all nine equipment slots, every final stat group and the four manual gem shortcuts
side by side. Select any item, stat or skill to update the same-page scrolling details.
Inventory and growth sections retain a permanent stats/skills or equipment summary.
Stash Tab/Shift+Tab cycles carried/stored panes, details and actions. Inventory equipment focus reaches every slot;
Stash search must finish with Done, Enter or Esc before switching its carried/stored headers or actions.
Enter or U can unequip the selected slot. Sort/filter/transfer reconcile stable IDs.

## Window size, gameplay HUD and character layout

The default physical window is **1280×720**. Window-size choices 1/2/3 select
**640×360 / 1280×720 / 1920×1080**; existing stored values remain compatible.
The gameplay view uses nearest-neighbor fitted scaling, including fractional
enlargement, and centered aspect-ratio letterboxing. Pointer input inverts the same rectangle.
Main gameplay has a 1280×720 presentation with native 16/18-pixel antialiased HUD text.
The 360×210 pixel-art scene is enlarged into (16, 16, 936, 546); it carries necessary
object labels, damage, loot and target/aim markers. Fixed controls and state text stay outside it.
The right sidebar holds the minimap, target/boss or town options, scrolling status/objective
information and Inventory/Skills/Code/Settings/World details buttons. The strip below the
scene keeps interaction hints on the left and town training DPS/time on the right once
a measurement starts. Gold and Python state sit below the scene. HP/resource bars, four skill cards, Potion
and Evade occupy the bottom. All existing keyboard bindings remain available.
A skill card keeps essential refusal conditions visible; long summaries show an ellipsis
and the Skills key. Hover a card to read its full readiness reason, or open Skills for full details.
Character has a 1280×720 logical workspace. Its Overview displays gear, stats and skills
together. Skill gems uses the full workspace for its grid, inventory and inspector.
The other management panes use 480×270 at 2× starting at (16, 88)
with the persistent summary beside it. Smaller windows downsample the gem editor text for readability.
Changing sections or showing/hiding the embedded editor preserves physical window size.
Explicit window-size/fullscreen changes in Settings, or native resizing, change it.

Settings supports arrows/Tab and row clicks, minus/plus size/value buttons, booleans and Back.
**Show ground** changes visible markers/labels and manual selection. **Auto-Loot** independently
collects nearby visible eligible drops within the normal 24-unit range and never equips, sells
or salvages. Auto-Loot defaults off; its category policy defaults to Gold/materials only.
Full-inventory equipment remains on the ground; scripts retain explicit pickup-by-ID semantics.

Shift+Enter opens ground item inspection. Tab/Shift+Tab selects the next/previous visible
item admitted by Show ground; Enter picks up that exact ID and Esc closes inspection.
Ctrl/Cmd/Alt-modified inspection keys do not pick up, cycle, scroll or close; gameplay stays live.
Bottom-edge stacks use space above them; +N opens items beyond label capacity.
Inspection stays live, preserves F nearest pickup, and never bypasses range or capacity.

Cmd on macOS and Ctrl on other supported platforms apply to A/C/X/V, Z, S and editor shortcuts.
Fixed shortcuts preserve logical Latin layout keys. For native non-Latin input-method key symbols,
the command character or letter scancode resolves the shortcut; ordinary text and game bindings stay unchanged.
Cmd/Ctrl+Shift+Z or Ctrl+Y redo; Shift extends cursor selection. Enter inserts an indented
newline; Tab indents; Home/End, arrows and page keys navigate; native clipboard and IME remain.
Left-button drag in the editor body selects text, including reverse and multiline selections
at the current scroll and 10–28 px text size. It clamps at visible text edges; release,
focus loss, panel/modal/close/detach cancels dragging. Selection alone does not edit or add undo.
Cmd/Ctrl+D or the sidebar details button opens a read-only debug snapshot with complete
state, queue and traceback. Page keys/wheel read it; Esc/Close returns to the same editor.
F5 runs the saved file; F6 pauses/resumes scripts; F9 stops. F7/F8 pause/step simulation.
F4 opens/focuses Programming, F10 API, F11 template, F12 events and backtick console.
Within Programming, Cmd/Ctrl+Tab cycles Editor, Console, API, Events and Examples;
add Shift to reverse. Cmd/Ctrl+O opens Examples. Clickable tabs and Save/Run/Pause Py/
Stop Py/Pause game/Step/Template/Examples toolbar provide the same operations.
Detached Programming has a 480×320 minimum. Its embedded fallback uses a 640×520
legacy combined gameplay/editor canvas with complete controls, fitted inside the current
physical window. This fallback uses its own layout, separate from the main gameplay HUD.
It never automatically resizes the window; scaling/letterboxing preserves hit testing.
On macOS, function-key system settings may require Fn for F3–F12.
Hiding Programming retains buffer/undo/scroll. Unsaved exit, replacement and external conflicts
retain Save / Discard / Cancel protection; failed save keeps the editor available.

Native Cocoa event automation is separate from physical keyboard, IME and human gameplay
acceptance. Developer validation commands are in the tool guide; no cheat/spawn inputs or
physical input API are exposed to player scripts. Controller support is not provided.
