# Scriptfall v0.3 Phase 4 — Controls and town UX

Development version **0.3.0.dev0**, scripting API **1.0**, save schema **9**.
**Phase 4 is complete.** All 1,382 unique pytest cases pass across the complete
collection and the isolated deadline retry described below. Headless, fixture,
source Cocoa and frozen Cocoa acceptance pass. Phase 5 has not started.

## 1. Previous control map

The complete factual keyboard/mouse inventory and pre-change conflict table are
in [INPUT_AUDIT.md](../../controls/INPUT_AUDIT.md), created before changing mappings.
Phase 1–3 reports, input translation, every gameplay/modal panel and both editor
controllers were reviewed. Previous principal keys: WASD/arrows movement, Space
attack, 1–4 skills, H potion, F interaction, E pickup, I inventory, F6 Build,
G Blacksmith, Y dummy, B inventory stats. Programming already used F4 and F5–F12.
Town selection, crafting, settings, menus, clipboard and editor navigation are
all itemized in the audit. No developer cheat/spawn keys exist; developer launch
flags and trusted acceptance controllers are separate from player controls.

## 2. Problems found

F6 changed between Build and Python pause depending on focus. H changed between
potion and enhancement. F/G/Y duplicated NPC interaction. B meant inventory stats
or Merchant Buy. Inventory could pass unrelated combat inputs through its panel,
and Esc paused behind inventory rather than closing it. Held polling could resume
stale keys after focus returned. Global key repeat could retrigger commands and
transaction confirmation. Game Cmd+S was advertised but only Ctrl+S worked.
The town footer covered the actual nearby prompt; Merchant mode was inferred
from tabs; pending confirmations could survive closing/reopening a service.
The old help text pushed Back outside the small canvas.

## 3. New default control map

[CONTROLS.md](../../controls/CONTROLS.md) is generated from `ui/bindings.py` and is
the authoritative full reference. Title/pause Controls uses the same bindings.

| Action | Default |
| --- | --- |
| Movement | WASD / arrows, held |
| Basic attack | Space / enemy click |
| Equipped active slots | 1 / 2 / 3 / 4 |
| Health Potion | Q |
| All object/NPC interaction | E / object click |
| Collect equipment/Gold/materials | F / nearby loot click |
| Inventory | I |
| Build / Skills | B |
| Programming Window | F4 |
| Close / cancel / pause | Esc |
| Comfort/audio settings | F3 |
| Loot labels | Tab |

Shift+slot retains existing pointer/alternate targeting. Passive and empty slots
produce no cast command. Town brackets/theme/Trials, restart/log and all ordinary
editing/navigation remain available. Merchant Left/Right chooses Buy/Sell; V
now toggles inventory stats. G and Y no longer provide separate service entry.
F6 consistently controls Python instead of opening Build.

## 4. Action-mapping architecture

`ui/bindings.py` owns named global actions, explicit modal/editor contexts,
labels, mouse intentions and the shared save shortcut. `Keymap` translates SDL
keys to names; UI/input translation submits the existing domain commands.
`GameKeys` owns game-window presses and held movement. Modal contexts are explicit
and mutually exclusive; local panel/editor key lookups use the same named map.
No combat/economy/persistence code depends on these physical bindings.
`input.py` preserves movement/click/pickup/interaction helpers and the potion
command path; `skill_slot` now explicitly returns no command for a passive/empty
slot even when called directly.

## 5. Remapping support

Player remapping is **not exposed in v0.3**. The existing Preferences model stores
comfort/audio/window/editor fields in a global SQLite key/value JSON settings
table. That storage can support future bindings without changing character schema.
However, it has no capture/remap UI or reserved-context conflict policy. Those
window/capture/context changes were deferred in favor of the bounded default
redesign and small reusable layer explicitly allowed by this phase. Fixed coherent
defaults and validated internal `Keymap(overrides)` support are implemented;
player remapping/persistence is documented as future work. No Controls settings
editor or misleading nonfunctional capture UI was added.

## 6. Binding/conflict rules

Internal overrides accept only known actions and nonempty key sequences. Unknown
keys, unknown actions, empty bindings, duplicate aliases and keys shared by two
global actions are rejected. Each local context is separately checked for
conflicts. Mutually exclusive contexts intentionally reuse familiar letters.
Cmd/Ctrl/Alt-modified keys cannot become gameplay actions; Shift remains available
for aim. Creating a fresh `Keymap()` restores defaults without global mutation.
These checks are reuse infrastructure, not a promise of a persisted player-facing
remapping product or migration.

## 7. Contextual prompts

Nearby prompts derive the interaction label from the current map. They require
a living player, proximity and known map geometry, including closed-door handling;
locked exits show their existing boss requirement. Final authorization still
belongs to the unchanged domain. The nearest object used for hints matches the
existing nearest-object command selection. Prompts have a separate town row so
Gold/potion/DPS text does not overwrite them. HUD, loadout, modal instructions and
Programming hints derive key labels from the shared map. Title and pause offer a
short grouped Controls page with a visible Back option; first-run hints point to
Programming, Inventory, Build and Controls.

## 8. Esc/back and panel behavior

Esc cancels the pending Merchant/Forge/Enhance preview first; the next Esc closes
the service. Without a preview it closes directly. Inventory, Build and Settings
close before gameplay can open Pause. Pause Esc resumes; help Esc returns to its
parent. I/B switch directly between major panels and close any NPC service;
opening a service closes Inventory/Build. Closed/reopened services cannot retain
a confirmation. Cmd/Ctrl+S saves the character from gameplay panels, while editor
save remains script-only. Inventory consumes unrelated gameplay keys.

## 9. Programming focus / input repeat

F4 retains detached open/focus behavior. Routing still checks actual SDL window
identity and focus before input can reach the game or editor. Only game-owned
KEYDOWN/KEYUP state drives held movement. Focus changes clear manual state and
suppress keys still held until release, including backends lacking a repeat flag.
Repeated game KEYDOWNs cannot recast, consume, interact, toggle panels or confirm a
transaction; modal arrows and editor editing keep navigation repeat. Programming
host function keys are edge guarded as well. Focus clears manual movement without
canceling an existing Python navigation intention. Simulation/Python keep running
while Programming is open, subject to their existing explicit pause controls.

The embedded fallback has the same isolation and Esc-to-hide behavior; opening it
closes gameplay panels so they cannot consume editor input. Tests cover SDL text
input lifecycle, wrong-window input, no phantom movement, repeat without a repeat
flag and fresh release/press recovery. Keys are observed in event order across
both windows, so a fresh press arriving after focus gain in the same SDL batch
is accepted immediately instead of being mistaken for a previously held key. Standard Cmd/Ctrl clipboard, undo/redo,
Save and external-file overwrite behavior remain intact. No keypress scripting
API was introduced.

## 10. Blacksmith UX

The existing Forge tabs now show Salvage, Reroll and Legendary, with the selected
tab distinct. The header identifies Blacksmith/Forge and current Gold; H switches
to Enhance, V returns. Existing item selection, deterministic costs/effects,
owned materials, enhancement cap and resource feedback remain unchanged.
Enhance now has distinct confirm and cancel/back click regions; clicking Back
cannot accidentally confirm an enhancement. Enter
previews then confirms; Esc cancels before closing. Confirmations are cleared on
service switches/reopening. No enhancement formula or crafting behavior changed.

## 11. Merchant UX

Header explicitly states BUY Gear / BUY Potions / SELL Gear and Gold. Mode and
category tabs highlight their active state. Left/Right chooses Buy/Sell, preserving
B as global Build. Selected rows show item and price; confirmation states the
transaction verb and Gold amount. Potion stock feedback distinguishes Ready,
Stack full and Need Gold. Domain rejections still report their authoritative
messages. Mode/category/item changes discard previews; closing discards all
pending transactions. Stock, pricing, quantity and persistence are unchanged.

## 12. Training Dummy UX

The existing permanent town dummy remains directly available. Its nearby hint
states immortality and no XP/loot/Gold. The shared E interaction says reset DPS;
attack starts the existing measurement, whose concise town results remain visible.
No extra training system, debug overlay, rewards or persisted metrics were added.

## 13. Equipment Set UX

Existing detail pages already show Set name, worn piece count and ACTIVE/LOCKED
thresholds; those were retained. The contribution label now distinguishes an
actually worn non-counting item from a carried item rather than calling both
carried. Inventory stats instructions use V and all modal hints reflect the map.
The conditional Set facts/comparison page remain separate. No Set data, bonuses,
loot, equipment effects or crafting eligibility changed.

## 14. Persistence impact

Save schema stays **9**, API stays **1.0**, version stays **0.3.0.dev0**. There are
no schema, character, economy, equipment, scripts or Preferences model changes.
Old settings simply use the fixed defaults through the shared map. There are no
persisted bindings to migrate. Native/frozen reload checks retain Gold, potion
quantity and four equipped skills; all existing migration/persistence tests remain
in the complete suite. Deterministic domain/build fixtures are unchanged.

## 15. Exact pytest result

The final complete two-worker collection ran **1,382 tests** in **979.64 seconds**:
**1,381 passed, one failed, zero skipped/errors**. The single failure was the
existing Warrior Whirlwind higher-tier script scenario: its unchanged **0.1-second
wall-clock execution deadline** expired while package/native validation overlapped
the early suite. With no competing work, the exact same case passes on its serial
retry: **1 passed in 37.64 seconds**, without code or expectation changes. Thus
**all 1,382 unique cases pass**; this is a complete collection plus an isolated
retry, not a claim that the final concurrent invocation had zero failures.
Evidence: `build/validation/phase4-pytest-final.json`, `phase4-final-suite/`,
`phase4-pytest-retry.txt` and `phase4-pytest-resolved.json`.

The collection includes all 1,339 existing cases plus **43 new control cases**.
Existing economy sell-key and focus expectations were updated to the new
bindings/fresh-press contract, retaining their behavior coverage. The focused
UI/economy/build/Set checks passed **445 tests**; final input/editor checks passed
**82 tests**, including the added same-batch focus regression.

The unchanged isolated baseline's initial four-worker run recorded 1,332 passed
and seven failures: six existing wall-clock script deadline failures during CPU
contention, plus the archived checkout initially lacking Git metadata for a tag
migration fixture. The Git read-only link was restored; the serial retry passes **7/7** in
**415.96 seconds**, so all **1,339 unique baseline cases pass**. Evidence:
`phase4-baseline.json`, `phase4-baseline-retry.txt`,
`phase4-baseline-resolved.json`. A full 1,381-case run passed before the final
same-batch focus regression was added (`phase4-before-focus-fix.json`). The final
1,382-case result and retry are recorded above. The original
redundant sequential run was stopped after the isolated baseline completed.
No scripting deadline, test expectation for gameplay, balance or domain code was
relaxed to make validation pass.

## 16. Headless and deterministic results

All **15 existing build fixture results** and the **84-skill rank audit** exactly
match the prior Phase 3 audit; each fixture's deterministic replay also passes.
Evidence: `build/validation/phase4-fixture-comparison.json`, `audit.json`,
`phase4-build-audit.log` and the retained `phase4-content-baseline/`.
Economy and Phase 2 enhancement/potion flows pass with exact replay. All five class Set flows pass, including exact Warrior replay. All **28 headless
scenarios pass**: 25 campaigns and three rank-2 manual/Python movement scenarios.
All campaign facts (excluding wall time) and movement results exactly match the
retained prior outputs. Evidence: `phase4-headless-comparison.json`,
`phase4-campaigns.log`, `campaigns.json`, `phase4-rank-headless.log`,
`rank-headless.json`, `phase4-set-flows.log`, `phase3-scenarios.json`. Early Set
validation also hit the unchanged wall-clock deadline while other suites ran;
the reduced-contention rerun passes all five classes without changing the deadline.

## 17. Native Cocoa result

**PASS**, source windowed and fullscreen, **210 controller frames each**. Tests
use real native NSEvents and the OS clipboard, actual Cocoa app/window focus and
the normal host/router/domain commands. They cover WASD, Space/dummy, all four
active keys, Q, E for Merchant/Blacksmith/dummy, I/B switching, previews/Esc,
F4, typing/pasting Unicode, native undo/redo, held keys in both focus directions,
new game movement, no editor modifications from game input, and the requested
game→Merchant→Programming→game flow. Save reload retains one potion, 1,000 Gold
and the declared four-active-slot fixture. Schema 9 is checked from the real
`schema_version` table. Evidence: `phase4-cocoa/`, `phase4-cocoa-fullscreen/`.
These are automated native tests, not a physical-keyboard or external human session.

## 18. Packaged macOS result

The isolated arm64 development candidate builds and passes strict deep ad-hoc
signature verification at `dist/Scriptfall-macOS-phase4-candidate/Scriptfall.app`.
The same **210-frame frozen native windowed acceptance passes** from a foreign
working directory with development PYTHONPATH/VIRTUAL_ENV removed. Bundled code
reports frozen=True and uses the identical new controls/focus checks and schema-9
reload facts. Frozen fullscreen acceptance also passes with the identical 210-frame controller. Evidence:
`phase4-package-build.log`, `phase4-packaged/`, `phase4-packaged-fullscreen/`.
Controls docs are included in package resources. The stable release was not
replaced; no publication or notarization was performed.

## 19. Known limitations

Defaults are fixed for v0.3; no player remapping UI/persistence or controller
support. macOS function-key preferences can require Fn. Native acceptance does
not substitute for a physical-keyboard human comfort playtest, IME composition
or multi-monitor testing. Existing compact Set detail/comparison constraints,
placeholder NPC art, stock and balance remain unchanged. Earlier phase native
controllers retain their historical mappings; `tools.phase4_cocoa` is the current
source/frozen controls acceptance entry point. Headless scenarios and build
fixtures remain supported unchanged. GUI validation needs
macOS WindowServer/clipboard access; the sandbox-only launch could not see a
Cocoa display, so native checks ran with the authorized host access. PyInstaller's
cache was redirected inside `build/` instead of touching the system cache.

## 20. Recommendation for Phase 5

Review the new keyboard layout in a short human comfort/discoverability session,
then choose the next phase from the existing roadmap. A small global remapping
page is a future option if player feedback warrants it. Preserve the completed
shared command architecture and deterministic gameplay. **Do not automatically
begin Phase 5**; no Phase 5 work or gameplay/content expansion was performed.
