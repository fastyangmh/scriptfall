# MVP-6 implementation report

MVP-6 adds the programming loop to the existing ARPG without changing class,
monster, item, progression or dungeon content. MVP-7 is not started.

## 1. Tests and validation

Baseline: **235 passed** before code changes. First expanded full suite:
**287 passed**. Final full suite: **303 passed in 575.67 seconds**
(235 existing regressions + 68 MVP-6 tests).
Targeted tests cover all requested runtime failures, stdout, command batching,
event facts/immutability/retention/fog, editor save/external conflicts, API contracts,
actual pygame input routing, exact step, fresh/schema-3 settings and complete
starter-to-reloaded-bot dungeon play. Compilation and whitespace checks pass.

A real **Cocoa** display smoke test ran 165 frames. It exercised actual editor
save/run, API browser, stdout, NameError, SyntaxError, infinite-loop interruption,
recovery, event console, new SQLite save and paused stepping. Tick 136 advanced
exactly once to 137. Captures were inspected for readable panels and state/errors.
The [captured programming layout](docs/mvp6-programming.png) shows the editor,
events and paused dungeon. These are automated native-display checks, not a claim
of extensive human playtesting.

## 2. Files added

- Documentation: `SCRIPTING.md`, generated `API_REFERENCE.md`, `MVP6_REPORT.md`.
- Native-display capture: `docs/mvp6-programming.png`.
- Domain: `src/scriptfall/game/events.py`.
- Scripting: `src/scriptfall/scripting/reference.py`, `templates.py`.
- UI: `src/scriptfall/ui/editor.py`, `programming.py`.
- Tests: `tests/test_scripting.py`, `test_programming_ui.py`.
- Educational scripts: `scripts/examples/01_basic_combat.py`,
  `02_health_and_survival.py`, `03_class_skills.py`, `04_loot_pickup.py`,
  `05_auto_equip.py`, `06_dungeon_explorer.py`, `07_events.py`, `08_full_bot.py`,
  `warrior_build.py`, `ranger_build.py`, `mage_build.py`.

## 3. Files changed

- `README.md`, `ARCHITECTURE.md`, `ROADMAP.md`.
- `src/scriptfall/__init__.py`, `application.py`.
- `src/scriptfall/game/commands.py`, `models.py`, `simulation.py`,
  `dungeon/interactions.py`, `items/system.py`.
- `src/scriptfall/scripting/api.py`, `runtime.py`.
- `src/scriptfall/persistence/mappers.py`, `repositories.py`.
- `src/scriptfall/ui/app.py`.

Existing `scripts/player.py`, content tables, save schema and previous staged work
are preserved. No API rename or deprecation was necessary.

## 4. Runtime architecture

Trusted local Python runs on the simulation host thread at 10 Hz. Current source
is compiled into a fresh module; Stopped/Running/Paused/Error have explicit
Run/Reload/Pause/Resume/Stop operations. Running/Error watch disk revisions.
Compilation/top-level failures preserve the prior module. First-callback failures
can resume the last successfully executed strategy and globals. Successful reload
resets globals. This is not a rollback mechanism for arbitrary script I/O.

Scoped stdout capture prefixes console lines with `[Python]`. Normal tracebacks
show file, line and exception. Failed executions discard staged normal commands;
only success commits to the same queue used by keyboard/mouse. Shared transport
validation rejects malformed API payloads at submission and freezes coordinate
lists into numeric tuples; gameplay eligibility remains in simulation. Execution
timers are removed before the bounded commit, preventing partially committed
batches at the script deadline. Runtime error and
execution diagnostics remain transient host data.

## 5. Editor implementation

A small pygame file-backed editor supports multiline UTF-8 text, scrolling, cursor,
Shift selection, line numbers, indentation, editor-local clipboard and bounded undo.
Atomic sibling-file replacement prevents half-written reloads. Dirty buffers cannot
silently overwrite an external edit; explicit Ctrl+Shift+S handles the warned
conflict. Clean buffers refresh external edits on reopening. F11 templates modify
only the buffer; saving is explicit. Startup exclusively creates a minimal starter
only if the selected file is missing.

## 6. Event architecture

The simulation publishes actual transition/discovery facts into a **512-event**
count-bounded buffer. Frozen EventViews carry session-monotonic IDs, simulation
ticks, IDs and recursively frozen payloads; no mutable entities enter the API.
Enemy/boss discovery obeys current visibility, loot obeys known tiles, and unseen
incoming damage sources are redacted. Historical views do not track hidden changes.

Events cover discovery/death/damage/healing, drops/pickup/equipment, XP/levels/
unlocks, dungeon entry/completion, boss knowledge/death, doors/chests/shrines.
`since(tick)` is exclusive; `after(id)` avoids same-tick duplicates. Old facts are
evicted, events are not saved, and snapshots remain current-state authority.

## 7. API parity matrix

The complete inventory, including intentional host/query differences, is in
[SCRIPTING.md](SCRIPTING.md#api-parity-inventory-mvp-6-audit).

| Action | Manual | Python | Classification |
| --- | --- | --- | --- |
| Move / move_to / stop | yes | yes | Both |
| Attack / all skills / aim modes | yes | yes | Both |
| Interact / doors / chests / shrines | yes | yes | Both |
| Entry / unlocked tier choice / exit | yes | yes | Both |
| Pickup / drop / equip / either ring / unequip | yes | yes | Both |
| Observe vitals, progression, skills, gear, discovered world | yes | yes | Both |
| Automatic frontier exploration | n/a | yes | Python only, intentional |
| Exact distance/radius/path queries | estimate | yes | Python only factual query |
| Class choice, save/load/restart, UI/runtime/step controls | yes | host only | Manual only, intentional lifecycle boundary |
| Potions, crafting, trading, respec | no | no | Not currently supported |
| Teleport/state mutation/instant kills/live tier changes | no | no | Not supported gameplay operations |

Every supported manual gameplay action still uses the same frozen intentions and
simulation validation as its public Python counterpart.

## 8. Public additions

- `scriptfall.api_version = "1.0"`.
- `events.tick`, `recent(limit=50)`, `since(tick)`, `after(event_id)`.
- Immutable event fields and item convenience view.
- `world.distance(a, b)`, `nearest_chest()`, `nearest_shrine()`, `nearest_door()`.
- Host-only lifecycle/debug metadata, immutable pending queue inspection and
  snapshot tick/event history.

API metadata reflects live signatures/return types for the game browser and
Markdown generator. Existing observations, casts, inventory comparisons and
fog-safe navigation remain unchanged. Strategy and subjective scoring stay in
player code.

## 9. Responsiveness protection

Each load/update is bounded by **20,000 script-origin Python lines / 100 ms**.
Tracing follows imported Python helpers while excluding engine internals; POSIX
main-thread timers also interrupt ordinary sleeps. Original stdout/trace/signal
settings are restored. Existing embedding timers are not overwritten. Source is
limited to 256 KiB, output to 8,192 characters per execution, and commands to the
bounded queue capacity (128). Failed batches do not affect gameplay.

This is **trusted local Python, not a secure sandbox**. Native extensions that
block without returning to Python, memory exhaustion and background work are not
isolated; a future worker process would be required for broader freeze isolation.

## 10. Examples, tutorial and affix audit

Examples 01–08 teach combat, survival thresholds, skill targeting, loot filtering,
stat comparison/equipment, known-terrain navigation, event cursors and a full
three-run bot. Three class scripts demonstrate player-authored stat priorities.
SCRIPTING.md has six lessons and a realistic combined strategy using implemented
APIs; no potion or engine-defined best-build helper is invented.

The item-level-30 third tiers of `mighty`, `nimble`, `learned`, `reinforced`,
`of_endurance`, `of_discipline`, `of_celerity`, `of_guarding` are intentionally
future-only. Their 10/20 tiers remain reachable within item levels 1–27. No level
cap or loot progression was raised.

## 11. Exact controls

F4 editor; Ctrl+S script Save inside editor; F5 saved-file Run/Reload;
F6 automation Pause/Resume; F7 simulation Pause/Resume; F8 one paused tick;
F9 Stop/cancel; F10 API browser; F11 buffer templates; F12 console logs/events;
Backtick console toggle. Shift extends editor selections; Ctrl+A/C/X/V/Z edits
with an editor-local clipboard. Wheel scrolls code; PageUp/PageDown scrolls the
focused code/reference/console. Ctrl+Shift+S explicitly resolves external conflicts.
Existing combat/inventory/tier controls remain outside coding focus. Ctrl+S outside
coding panels saves the character. Escape outside coding panels quits/saves.

## 12. Deterministic automation

Explicit headless runs used `scripts/examples/08_full_bot.py`, seed **123**:

| Class | Result | Ticks | Final HP | Attack | Pickups / equips |
| --- | --- | ---: | ---: | ---: | --- |
| Warrior | COMPLETE | 7,897 | 170 | 40.5 | 17 / 8 |
| Ranger | COMPLETE | 6,931 | 144 | 38 | 17 / 7 |
| Mage | COMPLETE | 7,795 | 120 | 45 | 17 / 9 |

All finished level 5, XP 136, tier 1, with 14 doors, 4 chests, 4 shrines and one
boss summon. Full regressions also cover three-seed/all-class three-run campaigns,
deterministic replay and persistent continued progression. The programming
end-to-end scenario itself reloads a strategy mid-dungeon and verifies structured
loot/comparison/equipment/boss/completion facts through public APIs.

## 13. Known limitations

Bare `except`/`BaseException` handlers can swallow a budget guard; these controls
are not tamper-proof. No secure sandbox, worker process, native/background/memory isolation, debugger
breakpoints, autocomplete, syntax highlighting, OS clipboard, speed multipliers,
code-buffer autosave or persistent runtime/event replay. Imported dependencies use
normal Python caching; only the player module reloads. Events can be evicted before
a slow consumer reads them. Small teaching scripts are intentionally incomplete
policies. Placeholder art remains; sustained human ergonomics/balance playtesting
is still useful.

## 14. MVP-7

Not started. Possible follow-up work is editor ergonomics, stronger responsiveness
isolation, character selection and human playtesting/balance. No additional themes,
monster catalogs, crafting, skill trees, multiplayer or cloud services were added.
