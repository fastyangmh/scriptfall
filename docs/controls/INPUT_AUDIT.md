# Phase 4 input audit (before changes)

Source: `ui/app.py`, `input.py`, `builds.py`, `services.py`, `forge.py`,
`enhance.py`, `settings.py`, `programming.py`, `programming_window.py`,
`editor.py`, `items.py`, `release.py`. Phase 1–3 reports reviewed.

| Context | Previous physical input | Action |
| --- | --- | --- |
| Game | WASD or arrows | Held movement |
| Game | Left click | Move; attack enemy; pick up nearby loot; approach distant NPC; interact with object |
| Game | Space | Basic attack nearest enemy |
| Game | 1–4; Shift + slot | Cast equipped active; pointer targeting/alternate targeting; passive ignored |
| Game | H | Use Health Potion through UseConsumable |
| Game | F | Interact nearest object / selected dungeon entrance |
| Game | E | Pick up nearest equipment, Gold or material |
| Game | Tab | Toggle loot labels |
| Game | I | Toggle inventory |
| Game | F6 | Toggle Build / Skills |
| Game | F3 | Comfort/audio settings |
| Game | Escape | Pause (also when inventory open: leaves it open behind pause) |
| Game | Ctrl+S | Save character (help erroneously also claimed Cmd+S) |
| Game | L | Toggle log |
| Game | R | Restart from saved character / restart training room |
| Town | G | Request Blacksmith through authoritative Interact |
| Town | Y | Request Training Dummy reset through Interact |
| Town | T; N; [ / ] | Cycle theme; toggle Trials; choose tier/challenge |
| Inventory | Up/Down; row/slot click | Select carried/worn equipment |
| Inventory | Enter; U; D | Equip; unequip; drop selected |
| Inventory | F1/F2 | Equip selected ring into ring 1/2 |
| Inventory | J/K | Choose comparison ring slot |
| Inventory | B; C | Toggle stats; toggle comparison |
| Build | Up/Down; Left/Right; 1–4; row/slot click | Select skill; choose slot |
| Build | Enter; E; U; R; Escape/F6 | Learn/upgrade; equip; clear slot; respec; close |
| Merchant | B/S; E/C; Up/Down; row click | Buy/sell; equipment/potions; select |
| Merchant | Enter twice; confirm/back click; Escape/G | Preview then confirm; close |
| Blacksmith | V/H; service header click | Forge / Enhance |
| Forge | S/R/P or Tab; tab click | Salvage / Reroll / Powers |
| Forge | Up/Down; A; Left/Right; row/choice click | Select item; affix slot; choice |
| Forge | Enter twice; confirm/back click; G/Escape; Y | Preview/confirm; close; dummy reset |
| Enhance | Up/Down; item click; Enter twice | Select; preview/confirm |
| Settings | Up/Down; Left/Right/Enter; Escape/F3 | Select; change; close |
| Title/pause/help | Up/Down; Enter; option click; Escape | Select; accept; back |
| New character | Text input; Backspace | Name editing |
| Programming | F4; close/Escape | Open/focus; hide (does not pause game) |
| Programming | F5; F6; F9 | Run/reload saved script; pause/resume Python; stop Python |
| Programming | F7; F8 | Pause/resume simulation; one tick |
| Programming | F10; F12; backtick; tab click | API; events; console; select page |
| Programming | F11 | Cycle templates in editor buffer |
| Programming | Cmd/Ctrl+S; Cmd/Ctrl+Shift+S | Save; explicitly overwrite external file conflict |
| Editor | Cmd/Ctrl+A/C/X/V/Z; Shift+Z; Ctrl+Y | Select all; copy; cut; paste; undo; redo |
| Editor | Arrows; Shift+arrows; Home/End; PgUp/PgDn | Cursor/selection/navigation |
| Editor | Text; Enter; Tab; Backspace/Delete; click; wheel | Insert; newline/indent; indent; delete; cursor/selection; scroll |
| API | Tab/Left/Right; Up/Down/PgUp/PgDn | Category; scroll |
| Console | PgUp/PgDn; wheel | Scroll |

Developer-only launch flags include `--training`, `--play`, `--frames`, `--seed`,
`--database`, `--editor`, `--inventory`, and automation/controller scripts. There
is no hidden cheat/spawn/debug keyboard binding. L is a player-facing optional
log; R is a player-facing restart; simulation step/template tools belong only
in Programming help. Controllers use trusted Python, not player key simulation.
Fullscreen is a settings choice, without a dedicated keyboard toggle.

## Conflict and usability table

| Input/context | Problem | Decision |
| --- | --- | --- |
| F6 game/editor | Build versus Python pause; hand far from combat | B Build; F6 consistently Python pause |
| B inventory/merchant | Stats versus buy | Move inventory stats to V; Merchant Left/Right selects Buy/Sell |
| F / E | Interaction and loot less consistent with nearby combat actions | E interact; F collect; Q potion |
| H game/Blacksmith | Potion versus enhancement | Q potion; H Enhance remains local to service |
| F/G/Y/click | Several town entry shortcuts | One E action for all NPCs; keep context click |
| Escape inventory | Opens pause without closing inventory | Close confirmation, then panel, then pause |
| I with service/build open | Modals swallow panel toggle, overlap possible | I/B switch major panels explicitly |
| Inventory input fallthrough | Gameplay skills/potion/interact can fire behind inventory | Inventory consumes unrelated gameplay input |
| Save help macOS | Cmd+S advertised but game handles only Ctrl+S | Support both; suppress movement with command modifiers |
| Key repeat | Global repeat enables repeated potion, skills, Enter confirms | Game actions are edges; editor/navigation repeat retained |
| Focus loss | Polling global held keys can survive window transitions | Event-owned movement state cleared at transitions |
| Prompt/HUD | Town footer overwrites nearest interaction prompt | Reserve separate rows; derive keys from action map |
| Enhance footer click | Any footer click became confirmation, including the Back area | Service host owns a distinct clickable cancel/back region |
| Merchant | Mode only inferred from list/tabs; generic confirm | Explicit BUY/SELL header and transaction-specific confirm |
| Dummy | Reset key separate; rewards/immortality not shown nearby | E reset, concise immortal/no-rewards hint and existing DPS |
| Help | Too many rows exceed 270px canvas; Back off-screen | Concise grouped controls that fit canvas |

macOS F4 can be intercepted by system keyboard settings (users may need Fn).
No gameplay action depends on Cmd. Standard editor shortcuts remain isolated by
window identity/focus and unchanged. Mouse context actions are retained because
they are useful direct manipulation, rather than redundant keyboard bindings.
