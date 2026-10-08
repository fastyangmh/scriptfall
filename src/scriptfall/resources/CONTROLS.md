# Scriptfall controls

The in-game title and pause menus include **Controls**. Keyboard shortcuts
belong to the focused window. Gameplay uses held movement and one action per
press; editing and menu arrow navigation may repeat.

This reference is generated from `ui/bindings.py` with `python -m tools.controls_docs`.
Controls in title/pause menus and Settings supports user remapping.
Up/Down or wheel selects; Enter captures an input then confirms it; Esc cancels.
Delete previews reset-one; R previews reset-all; Enter confirms resets.
Conflicts are rejected without changing other actions. Modified rows show *.
Enter, Esc, menu navigation and Programming shortcuts remain fixed and recoverable.
Unmodified keyboard keys are supported. Combat/world edge actions also accept
Mouse 2/3. Mouse 1 stays contextual pointer/UI selection; wheel stays scrolling.
Modifier combinations are not remappable: Shift skill aiming and native editing remain intact.
Gameplay is suppressed by editor/search/name focus and modal panels; simulation
continues in Programming unless explicitly paused. Inventory, Build, Forge,
Settings and Pause freeze combat and automation; management operations still
validate and save without advancing time. Closing a panel resumes without catch-up.
Single-step requests are ignored while these overlays are open.
Bindings use stable action IDs in global Preferences, shared across characters.
Missing/new IDs receive defaults; unknown/removed IDs are ignored. Invalid or
conflicting stored overrides warn and fall back together to defaults while preserving
other settings. Display-label changes need no migration; there are no legacy aliases.

## Movement

| Action | Binding | Context | Remappable |
| --- | --- | --- | --- |
| Move Up | W / UP | gameplay | Yes |
| Move Left | A / LEFT | gameplay | Yes |
| Move Down | S / DOWN | gameplay | Yes |
| Move Right | D / RIGHT | gameplay | Yes |

## Combat / World

| Action | Binding | Context | Remappable |
| --- | --- | --- | --- |
| Basic Attack | SPACE | gameplay | Yes |
| Evade | C | gameplay | Yes |
| Skill Slot 1 | 1 | gameplay | Yes |
| Skill Slot 2 | 2 | gameplay | Yes |
| Skill Slot 3 | 3 | gameplay | Yes |
| Skill Slot 4 | 4 | gameplay | Yes |
| Use Health Potion | Q | gameplay | Yes |
| Interact | E | gameplay | Yes |
| Pickup | F | gameplay | Yes |

## Summoner

| Action | Binding | Context | Remappable |
| --- | --- | --- | --- |
| Focus Minions | G | gameplay | Yes |
| Regroup Minions | H | gameplay | Yes |

## Panels / World

| Action | Binding | Context | Remappable |
| --- | --- | --- | --- |
| Inventory | I | gameplay | Yes |
| Build Panel | B | gameplay | Yes |
| Settings | F3 | menu | Fixed |
| Back | Esc | menu | Fixed |
| Loot Labels | TAB | gameplay | Yes |
| Toggle Log | L | gameplay | Yes |
| Restart | R | gameplay | Yes |
| Theme | T | gameplay | Yes |
| Trials | N | gameplay | Yes |
| Previous Tier | [ | gameplay | Yes |
| Next Tier | ] | gameplay | Yes |

## Programming

| Action | Binding | Context | Remappable |
| --- | --- | --- | --- |
| Programming Window | F4 | programming | Fixed |
| Run Script | F5 | programming | Fixed |
| Pause Script | F6 | programming | Fixed |
| Pause Simulation | F7 | programming | Fixed |
| Step Simulation | F8 | programming | Fixed |
| Stop Script | F9 | programming | Fixed |
| Api Reference | F10 | programming | Fixed |
| Template | F11 | programming | Fixed |
| Events | F12 | programming | Fixed |
| Console | ` | programming | Fixed |

Active skills use their slot key. Passive and empty slots never cast.
G focuses Summoner minions on the enemy under the pointer; H regroups without attacking.
Orders never teleport, heal or reset cooldowns; editor focus consumes typing.
C Evades toward the world pointer: up to 40 units, two charges, fixed sequential 4s recharge.
The 0.20s window avoids direct enemy hits, not DoT, hazards or HP costs. No auto direction.
Fully blocked/zero directions consume nothing. UI and editor focus consume the key.
Shift + a slot aims at the pointer where the skill supports it.
Q submits the authoritative Health Potion command: 30% HP, 30-second cooldown,
maximum stack five. It does not edit HP in the UI.

E uses the nearest object, including every NPC, the portal, doors and chests.
Approach until the contextual prompt appears. Its label comes from the current
binding. F collects nearby equipment, Gold and materials. Left click moves,
attacks a target, collects nearby loot or approaches/interacts with an NPC.

The town Training Dummy is immortal and grants no XP, loot or Gold. Attack it
to measure DPS; E nearby resets the existing metrics. Results remain on the town HUD.

I and B switch directly between Inventory and Build, closing any town service.
The same key toggles its panel. Esc cancels a pending service preview first,
then closes the panel; from gameplay it opens Pause, where Esc resumes.
Esc in Programming hides that window without pausing simulation.

Cmd/Ctrl+S saves the character with game focus, or the script with editor focus.
Cmd/Ctrl+Shift+S explicitly overwrites an external script edit conflict.
F5 runs the saved file; F6 consistently pauses/resumes Python, and B opens Build.
Opening Programming clears held movement; returning requires a fresh game press.
Editor typing never moves/casts/consumes/interacts. Game typing never edits code.
On macOS, system function-key settings may require Fn for F4.

## Panel shortcuts

Every panel displays its local actions. Merchant Left/Right explicitly selects
BUY/SELL; Enter previews the selected price, then a second press confirms.
Esc cancels the preview before closing. Gold and mode are always visible.
Blacksmith V/H selects Forge/Enhance. Salvage, Reroll and Powers have distinct
tabs with selected item, cost, effect and confirmation. Equipment Set details
show names, worn contribution, piece counts and ACTIVE/LOCKED thresholds.

Character Stash uses ordinary town interaction. Tab switches carried/stored lists,
Up/Down or pointer selects one stable item ID, and Enter/the button transfers it.
O cycles slot/name/rarity/level sort; M changes direction; P/H filter rarity/slot.
/ focuses text search; X clears filters. Search consumes gameplay and global keys;
Enter/Esc ends search, and Esc then closes. Scroll does not change item identity.

Inventory, stash and carried services: L protects; Shift+L unprotects from sale/salvage.
Inventory U retains unequip. Merchant Sell / Blacksmith Salvage: Space or row click
selects explicit IDs; Enter previews then confirms; Esc cancels. Up/Down or wheel
pages the exact preview. Sort/scroll preserve selections; filters clear hidden IDs.
Left returns to Merchant Buy; Tab/R opens reroll and Shift+H opens Enhance from
bulk Salvage (H filters slots). / search consumes typing before window shortcuts.

Build Skills: PageUp/PageDown or wheel over details scrolls all current/next-rank
facts. Up/Down or wheel over the list selects a skill. Long details wrap to fit.
Build Tab cycles Skills → Attributes → Presets → Paragon → Talents. Presets use N to name/save,
F2 rename, Enter preview/confirm, O overwrite confirmation and Delete deletion
confirmation. Esc cancels name entry or a pending operation before closing.
Up/Down scrolls full pending differences. All mutations require living town.
Paragon unlocks at normal level 40: Up/Down inspect nodes, Enter previews then
confirms one point, R previews free reset, and Esc cancels. Presets preserve
current Paragon progression and allocations.
Talents: Up/Down or click a node; Enter previews then confirms; R previews a free town reset.
Wheel scrolls effect details; Esc cancels. Tier 1/2/3 cost 1/1/2 Talent Points.
Talents unlock at level 20; grants at 20,24,28,32,36,40, maximum six. New presets capture
Talents; old presets without Talent data preserve the current allocation.

### Inventory

| Action | Binding |
| --- | --- |
| Previous | UP |
| Next | DOWN |
| Equip | Enter |
| Unequip | U |
| Drop | D |
| Ring 1 | F1 |
| Ring 2 | F2 |
| Compare Ring 1 | J |
| Compare Ring 2 | K |
| Stats | V |
| Compare | C |

### Organization

| Action | Binding |
| --- | --- |
| Sort | O |
| Direction | M |
| Rarity | P |
| Slot | H |
| Search | / |
| Clear | X |

### Stash

| Action | Binding |
| --- | --- |
| Previous | UP |
| Next | DOWN |
| Switch | TAB |
| Transfer | Enter |

### Build

| Action | Binding |
| --- | --- |
| Previous | UP |
| Next | DOWN |
| Previous Slot | LEFT |
| Next Slot | RIGHT |
| Select Slot 1 | 1 |
| Select Slot 2 | 2 |
| Select Slot 3 | 3 |
| Select Slot 4 | 4 |
| Preset Capture | F3 |
| Preset Mode | F4 |
| Preset Save | N |
| Preset Rename | F2 |
| Preset Overwrite | O |
| Preset Delete | DELETE |
| Attributes | TAB |
| Learn Upgrade | Enter |
| Equip | E |
| Unequip | U |
| Respec | R |
| Detail Up | PAGE UP |
| Detail Down | PAGE DOWN |

### Merchant

| Action | Binding |
| --- | --- |
| Buy | LEFT |
| Sell | RIGHT |
| Equipment | E |
| Consumables | C |
| Previous | UP |
| Next | DOWN |
| Confirm | Enter |

### Blacksmith

| Action | Binding |
| --- | --- |
| Forge | V |
| Enhance | H |

### Forge

| Action | Binding |
| --- | --- |
| Salvage | S |
| Reroll | R |
| Powers | P |
| Next Service | TAB |
| Previous | UP |
| Next | DOWN |
| Previous Choice | LEFT |
| Next Choice | RIGHT |
| Affix | A |
| Confirm | Enter |

### Enhance

| Action | Binding |
| --- | --- |
| Previous | UP |
| Next | DOWN |
| Confirm | Enter |

### Settings

| Action | Binding |
| --- | --- |
| Previous | UP |
| Next | DOWN |
| Decrease | LEFT |
| Increase | RIGHT / Enter |

### Menu

| Action | Binding |
| --- | --- |
| Previous | UP |
| Next | DOWN |
| Confirm | Enter |
| Back | ESCAPE |

## Editor conventions

Cmd/Ctrl+A/C/X/V selects all/copies/cuts/pastes. Cmd/Ctrl+Z undoes;
Cmd/Ctrl+Shift+Z or Ctrl+Y redoes. Arrows, Home/End and Page Up/Down navigate;
Shift extends selection. Enter inserts an indented newline, Tab indents,
Backspace/Delete removes text, click places the cursor and wheel scrolls.
API uses Tab/Left/Right for categories and Up/Down/Page Up/Page Down to scroll.
Console uses Page Up/Page Down to scroll. Native clipboard behavior is preserved.

Developer-only launch flags and acceptance controllers are documented separately;
there are no cheat/spawn keys or keyboard simulation APIs. Controller support
is not available. Remapping belongs to user settings, never the gameplay Python API.

## Ground loot settings

The existing settings panel scrolls with Up/Down; Left/Right toggles the selected rule.
Show ground rules default to all categories: Common, Magic, Rare, Legendary, Set,
Gold and materials. Set membership takes precedence over rarity. Hide affects
markers, labels and click/F selection only; explicit script pickup by ID remains valid.
Auto-Loot defaults off, with an independent Gold/materials-only policy. Enabled
Auto-Loot uses current sight and the normal 24-unit radius, never equip/sell/salvage.
The HUD displays enabled/full-inventory status. Full equipment stays on the ground.
Rules use existing global settings shared by characters in the same database.
