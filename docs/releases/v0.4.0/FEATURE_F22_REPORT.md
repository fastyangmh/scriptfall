# F22 UI polish and desktop acceptance preparation

> Historical baseline record. Counts, outcomes and task-scope statements describe
> this report’s original run. Use [the current index](../../README.md) for present rules;
> prior results do not establish current native or gameplay acceptance.

2026-10-06 (Asia/Tokyo). F1–F21 gameplay is frozen. Application 0.4.0,
schema 16 and API 1.0 remain unchanged. F7 attribution remains **E — unresolved**.
No Git/release operations, original user-data writes, content additions or F23.

## Surface inventory and audit

Source inspection covers `ui/app.py`, `world.py`, `input.py`, `items.py`,
`stash.py`, `item_safety.py`, `services.py`, `forge.py`, `enhance.py`, `builds.py`,
`settings.py`, `controls.py`, `release.py`, `programming.py`, `programming_window.py`,
`editor.py`, `example_browser.py`, `exit_guard.py` and `dungeon_events.py`.
This is a code/geometry/interaction-contract audit, **not human usability acceptance**.
Keys below are defaults; named action hints use F21's active bindings. Fixed local
navigation is authoritative in the generated [controls reference](../../controls/CONTROLS.md).

Focus contracts: **G** = game-owned; **P** = panel consumes input before gameplay;
**T** = text consumes key/text events; **M** = pending decision owns input first.
Persistence: **D** = established gameplay/session save lifecycle; **S** = existing
settings transaction; **F** = explicit script-file save; **–** = no write.
Empty/rejection descriptions are observable states/contracts, not a claim that
all rendered text is comfortable. Mouse parity is limited to intended operations;
Build progression sub-tabs and Settings are intentionally keyboard-driven.

| Surface | Entry → back | Task / selection | Scroll / keyboard / mouse | Focus / confirmation | Empty / feedback | Persistence |
| --- | --- | --- | --- | --- | --- | --- |
| Title / character | Launch → Quit/Back | Continue/create; menu row, character identity | arrows, Enter; visible menu pages; click | P; creation/selection flow | no characters → creation; recovery/logs for load errors | D |
| HUD / HP / resource | Play → pause | inspect bars, numbers and four slots | no scroll; current action hints; pointer aim | G; no confirmation | empty/passive slots don't cast; cooldown/resource labels | – |
| Class mechanics / Evade | Play → pause | minions/commands, Guard/Resolve, Fury/Berserk, Mark/Energy, charges | G/H, C; optional remapped mouse; no list | G; domain rejection | state/timers and action logs; no new mechanics | D; transient effects not saved |
| Dungeon / minimap / objectives | portal E → portal/quit | Boss Hunt/Purge/Seal Breaker progress; discovered objects | map/fog, no UI scrolling; pointer and interaction | G; normal domain eligibility | hidden objects stay hidden; objective/status text | D |
| Events / optional encounters | approach/interact → leave | explicit offered choice; status/waves | visible buttons; mouse choice, Python API | G; cost/choice shown before action | completed/failed/expired; reward on ground | D |
| Elite / boss / theme / enemy telegraphs | encounter → leave/fight | visible affix/phase/hazard rendering | no list; movement/aim input | G; no modal | preparation/active windows; human legibility pending | – |
| Inventory / equipment | I → I/Esc | carried ID versus equipped slot; inspect/equip/drop | arrows/wheel, U/D, F1/F2, click rows/slots | P; protection explicit; ordinary equip/drop existing behavior | empty inspection prompt; item/domain logs | D |
| Comparison / stats / item details | C/V in pack → C/V/Esc | factual deltas; base/affix/+level/Set/power distinctions | J/K ring choice; selected item details | P; no item score | no ordinary delta message; ineligible comparison reason | – |
| Sort / filters / search | O/M/P/H or / → Enter/Esc | sort/filter current pane, stable IDs | keyboard controls; organization strip; typed search | T while searching | hidden selections cleared per existing contract | – |
| Stash | E at stash → Esc | carried versus stored stable IDs, transfer | Tab panes, arrows/wheel, Enter, click | P; transfers domain-validated | empty pane; capacity/proximity rejection | D |
| Merchant / potions | E nearby → Esc | offer identity or carried bulk IDs | category/row keys, mouse; sale list wheel | P/M; purchase quote, bulk sale preview | Gold/capacity/protection/stale quote reasons | established service transaction |
| Blacksmith salvage / bulk | E then Forge → Esc | protected state versus selected IDs | Space/click, arrows/wheel; preview pages | P/M; frozen IDs/quote; Enter commit, Esc cancel | empty/filter state; exact cost/yield and stale rejection | established service transaction |
| Forge reroll / power | R/P/Tab → Esc | stable selected item ID, affix/candidate/power | arrows, A, left/right; rows/buttons | P/M; preview then confirm; selection clears quote | no item/eligible power/Set restriction; explicit error | established service transaction |
| Enhance | H at Blacksmith → V/Esc | stable owned ID including equipped gear; base +0…+5 | arrows, previous/next buttons, Enter/footer click | P/M; next-step cost preview then confirm | max level/no gear/requirements; missing selection message | established service transaction |
| Skills | B → B/Esc | immutable class catalog, selected skill and four slots | arrows/wheel/click; 1–4 slot, Enter learn, E/U equip, R respec | P; no new confirmation for frequent changes | points/rank/learned/type/slots/reasons; seven-row viewport | D |
| Attributes | B, Tab → Esc/Tab | four stats/available points, current→preview | arrows/Enter/R; keyboard-owned | P/M; Enter preview/confirm, Esc cancel first | town/alive/point rejection; reset explicit | established build transaction |
| Presets / naming | B, Tab twice → Esc/Tab | owner/class preset IDs; pending command pins ID | arrows, N/F2/O/Delete; detail scroll, text name | P/T/M; overwrite/delete preview; Enter commit | no presets guidance; invalid name/build/owner reason | established build transaction |
| Paragon | B, Tab three times → Esc/Tab | four nodes/available points/current→preview | arrows/Enter/R; keyboard-owned | P/M; reset/allocate preview then confirm | level-40/town/alive/point reason; cap text | established build transaction |
| Settings / Loot Filter / Auto-Loot | F3/title/pause → F3/Esc | preference row; visibility separate from pickup | arrows/Enter; selected viewport; keyboard-owned | P; harmless settings immediate | booleans/percent/scale; persistence host contract | S; F13 pickup remains deferred lifecycle |
| Controls | title/pause/settings → Esc | stable registry action, grouping/context/modified marker | arrows/wheel; Enter capture, Delete/R reset | P/M; capture → preview → Enter; Esc cancels | fixed row message; named conflict/recovery | S |
| Programming / editor / console / API | F4 → F4/window close | independent resizable window; editor cursor/selection, runtime state | typing, multiline paste, copy/cut, undo/redo; mouse cursor, wheel; F5–F12 | T/M; dirty Save/Discard/Cancel; external conflict requires explicit overwrite | dirty marker, save error, syntax/runtime coordinates; saved-file Run semantics | F; window preferences S |
| Example Browser | Programming Examples → Esc/back | allowlisted stable example ID; prerequisites/category/class/search | arrows/pages/wheel/click; Enter preview/load | T/M; dirty guard; no implicit save or execution | empty search; prerequisites; context/path pinned load | buffer only; F on explicit save |
| Pause / dirty exit / confirmations | Esc/exit request → Esc/Cancel | menu option or frozen pending action | arrows/Enter/click; visible selection | M; cancel first unwinds pending decision | save failure retains buffer/action; retry | explicit game save or F |

## Demonstrated defects and exact fixes

1. Skills consumed wheel events without navigating. The F19 catalog could only be
   traversed with arrows. Wheel now clamps the selected catalog entry at both ends;
   the existing seven-row viewport follows selection. It submits no gameplay command.
2. Skill rows rendered full long names/rank/type into the right details column.
   Names now use measured ellipsis within 220 logical pixels, preserving rank/type;
   the selected full catalog name appears in the two reserved left detail lines.
   A pointer click in the right detail column also used to select a loadout slot;
   slot/list hit tests now require the left column, and blank rows do not select.
3. Enhance and Forge reroll/power inspection used row indices as item authority.
   Removing/reordering owned items could substitute a different visible selection.
   Selection now follows stable item ID, resolves its current row, and clears the
   pending quote when the ID disappears. It requires explicit arrow/click reselection
   and reports that the selected item is unavailable. Character changes invalidate
   pending quotes. Domain commands, quote sequences and transactions are unchanged.

Local Build slot shortcuts are fixed, so numeric key spacing is not an F21 remap
defect. No remapping capability was added. Skill catalogs are immutable within a
character; their row order is an appropriate local inspection cursor. Bulk,
inventory, stash and example operations retain existing stable-ID contracts.
Preset pending operations pin IDs; previews remain distinct from committed state.

## Interaction policy and limits

Keep F21 routing: main-window modal/search ownership precedes Programming/global
shortcuts; Programming text owns typing; game held keys clear on focus changes;
one input is consumed once. Existing modal primitives use visible selection,
arrows/Enter, pointer buttons and Esc cancel/back. Pending service/build previews
must cancel before closing; reset/delete/overwrite/bulk operations retain safety
previews. Save is the first dirty-buffer option, never Discard. Fixed recovery
controls stay reachable; harmless frequent operations do not gain confirmations.

No new modal framework, persistence layer, debounce, HUD framework, scaling
framework or gameplay content. Skill points, four slots, native Python trust and
F13 pickup lifecycle are unchanged. Service success remains governed by existing
transactions; ordinary gameplay feedback does not promise synchronous durability.

Current logical game canvas is 480×270 with integer scaling/letterboxing;
Settings offers 1×–3× and fullscreen. Existing transform tests cover supported
sizes and pointer inversion; editor geometry has independent safe bounds. UI fonts
were not globally reduced. Contrast, focus markers, protected text, rank/type,
readiness/cooldown and cost messages were inspected in code. Native rendering of
long item/Controls labels, dense telegraphs and nine class states still requires
owner observation. No screen reader, localization, controller or font system.

The native launch probe failed before a window: **SDL video driver did not add any
displays**. Raw log: `build/validation/batch-f22/native-probe.txt`. This is a TOOL
observation, not a product usability failure or a USER_REPORTED result. Owner
source/extracted-frozen acceptance remains UNTESTED; no PASS is inferred.

## Validation and candidate

Final results and the fresh candidate are recorded in the existing combined
[acceptance handoff](STABILIZATION_ACCEPTANCE.md). Raw evidence is under
`build/validation/batch-f22/`; initial runs are retained. Historical combat and
navigation receipts remain exact F21 evidence: no game/combat/map module changed.
F16/F18 fixtures, F17 fingerprints, F19 catalogs/ranks and F20/F21 contracts are
also exercised in the final complete suite; they are not new native evidence.

Final complete suite: **4,152 passed**, zero failures/errors/skips, **52.51s**,
every collected case exactly once. Focused initial **294 passed**, expanded
**482 passed**; all raw logs are retained. This adds 23 targeted regression cases
to F21's 4,129. No initial test failure occurred in F22.

Five-repetition local timing (not native latency): stable-ID lookup over 64 owned
rows, beyond the normal 30 carried slots, median **1.91 µs Enhance / 1.61 µs
Forge**; seven visible measured skill labels **9.03 µs/list**. No new snapshot
construction, catalog reconstruction or controls-dispatch work. Existing class
catalogs remain immutable and only visible rows are measured. Receipt:
`build/validation/batch-f22/ui-performance.json`. Rendering and human responsiveness
still require the owner. Source/native launch limitation is retained above.

All **18 maintained validators passed**, including 47 headless flows, 51 runtime
examples and 23 save layouts. Final docs checks: 73 Markdown files, two generated
API references, 51 syntax/API example checks and 184 Python snippets; generated
controls/example sync pass. Fixture preparation retained an initial missing-tools
import and a corrected-import attempt whose old F10 rank-ten allocation assumption
was incompatible with expanded active catalogs. A rank-three attempt exposed its
unbounded active tuple trying to equip a fifth slot. The final helper explicitly
samples four actives at legal rank three in another fresh directory. All initial
logs/partial roots are retained; no production budget or slot count changed.

Final service-message focused check: **207 passed**. Fixture final retry verifies
nine real creation/reloads, five initialized legal four-slot/rank-three builds,
three objective seeds and one synthetic copied schema-14→16 upgrade. Initial
fixture-preparation failures are tooling assumptions, not native acceptance.
