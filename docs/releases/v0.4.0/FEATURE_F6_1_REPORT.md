# F6.1 — Inventory organization and character stash

> Historical baseline record. Counts, outcomes and task-scope statements describe
> this report’s original run. Use [the current index](../../README.md) for present rules;
> prior results do not establish current native or gameplay acceptance.

Feature implementation on HEAD `7b3524ee1ffc61e80b8a147a4bb2c0d4d01ccdac`.
Initial actual tracked/staged/unstaged and nonignored untracked working tree was
clean; recorded under ignored `build/validation/batch-f6-1/baseline.json`. No Git
mutation, release operation, application/API version change, original player-data
write or integration-candidate overwrite. Application remains 0.4.0, API 1.0;
verified preceding schema 14, six playable classes, 44 examples, 43 maintained
headless flows and 23 save layouts. The pre-F6.1 integration ZIP remains separate
and cannot certify this feature. Native display remains unavailable; no repeat probe.

## Ownership, transfers and persistence

Each character has 60 stable stash slots; carried inventory remains 30. Only the
existing equipment ItemInstance model is eligible: currency/material/potion counters
retain their existing representation. One canonical item ID has exactly one owned
location among inventory/equipment/stash. Composite character/item foreign keys,
detached save validation and command-time source/target checks enforce ownership;
no item copy, cross-character access, implicit unequip or equipment switching.
All fields, rolls, crafting provenance, enhancement, fixed Legendary power and Set
membership survive transfer. Stored items contribute no stats, powers or Set counts
and cannot enter carried-item sale/salvage/enhance/equip/drop paths.

DepositItem/WithdrawItem carry the issuing character ID and revalidate current
character, living town access, chest proximity and clear geometry at execution.
Source location and destination capacity are checked every time, including after
opening the panel. Invalid/stale/duplicate requests emit stash_rejected with no
partial mutation; success events follow synchronous persistence. Existing command
queue, application capture, ownership fingerprints and SQLite transaction contract
are reused. Failed transactions restore exact original item objects and both slot
collections, preserving currencies, stats and unrelated pending-save work. Later
retry captures restored live state, never a provisional transfer payload.

Schema 15 adds only stash_slots referencing existing item_instances. Historical
migrations are unchanged. Old saves get empty stash and retain existing named fields,
IDs, rolls, inventory gaps/equipment, progression, skills, allocations, presets,
Paragon, currencies, history/settings and script bytes. Corrupt foreign/missing or
duplicate locations, invalid positions and excess capacity are refused using the
existing corruption policy; no silent truncation/discard. Repository replacement
saves retain canonical stashed instances and affixes instead of orphaning them.

## Manual presentation and Python

The town chest reuses the existing chest asset and ordinary town-interaction host.
Click/E opens the stash modal. Tab chooses inventory/stash; pointer or Up/Down
selects a stable ID; Enter/labeled button transfers exactly one item. Equipment is
inspected without automatic changes. Capacity shows both used/total counts and the
active list's visible count. Escape closes; during search Enter/Escape ends focus
first. All input remains modal and transformed to logical window coordinates.

Inventory and stash share cached deterministic organization: O cycles slot/name/
rarity/item-level order; M toggles primary direction; P/H cycle rarity/equipment-slot
filters; / focuses case-insensitive display-name search; X clears filters. Actual
rarity order is Common/Magic/Rare/Legendary; Set is membership, not a new rarity.
Sorted ties use ascending name then stable ID, independent of primary direction.
Slot order is the default, and sorting/filtering never modifies ownership, values,
events, saves or public iteration. Full capacity remains full when items are hidden.
Selection remains by ID while visible, clears when hidden/removed, and remains empty
when filters are cleared until explicitly selected. Character switching resets
selection/scroll/controls. Search owns main-window keyboard input before gameplay
and Programming Window routing, preserving existing window/dirty-script policies.

API 1.0 adds immutable player.stash(), player.stash_capacity and command-based
player.deposit(item_id)/player.withdraw(item_id). Inspection is allowed anywhere;
mutations share manual authority. Cached stash views join normal snapshots and
observation-batch reuse. Existing carried/equipment APIs remain compatible. One
concise 19_stash example inspects facts and optionally transfers one explicitly
chosen ID once; it has no bulk selection policy and never changes player.py.

## Validation and bounded retries

82 focused stash cases cover representative Common/Magic/Rare/Legendary, enhanced
and Set equipment; all-field identity/provenance, access/capacity boundaries,
wrong/stale/duplicate IDs, manual/Python parity, immutable cached observations,
view-only sorting/filtering, pointer/keyboard/scroll selection, focus and character
switching, stat/Set exclusion, carried-service rejection, corruption/orphans,
transaction failure and unrelated autosave-pending preservation. Independent SQLite
readers and a separate process exercise inventory → stash → save → fresh process →
withdraw → equip; exact canonical instance equality is asserted throughout.
Schemas 5–14 additionally compare every original named column before/after migration.

Initial legacy focus: 178 passed/58 failed (3.55s); a broad edit incorrectly added
stash to two Paragon constructor calls, plus intentional new-table/NPC assertions.
After fixing those, 219 passed/17 failed (6.06s) exposed missing canonical API DETAILS
entries. Corrected legacy focus passed 236 (5.85s). Initial stash focus passed 68/
failed 1 (2.54s), because its cache fixture omitted the established observed_read
wrapper. Combined focus then passed 304/failed 1 (7.99s), catching an ItemView.slot
field-name mistake in metadata rendering. Corrected 69-case stash focus passed
(2.29s), controls/stash passed 119 (2.70s), expanded stash passed 82 (3.12s).

First complete maintained run: 2,427 passed/10 failed, zero errors/skips, 27.40s,
all 2,437 collected cases reported exactly once. Failures identified unfinished
README/report links and historical test fixtures that still retained the new stash
table or omitted its expected empty migration result. Fixtures now remove absent
schema-15 tables explicitly, and comparisons assert empty stash without weakening
existing field checks. Raw full and focused logs are retained under the ignored
batch directory; the first legacy output is retained in the tool transcript and its
counts/causes in initial-failures.json. Corrected schema/documentation focus passed
257 cases (3.77s). Final complete `.venv/bin/python -m tools.run_tests --output
build/validation/batch-f6-1/full-final` passed **2,437 tests**, zero failures/errors/
skips, all eight worker exits zero, every case exactly once (27.51s). Two complete
attempts total; one bounded complete-suite retry. Isolated HEAD collection confirms
2,354 baseline cases: 82 new stash cases and one new example syntax case, none removed.
No runtime budgets, skips or assertions were relaxed.

Final maintained commands use `.venv/bin/python -m tools.<module>`:

| Check | Exact result |
| --- | --- |
| campaigns --workers 4 | 25 flows, including unchanged deterministic replays |
| mobility_parity | 3 manual/Python parity flows |
| natural_economy_campaigns | 10 fresh three-run flows |
| set_economy_scenarios | 5 integrated flows plus exact Warrior replay |
| validate_examples | 45 examples, 600 ticks each, no script errors |
| save_layouts | 23 layouts, fresh reload and original isolated script bytes preserved |
| strategy_measurements, isolated HEAD and current | 15 combat fixtures exactly equal, including gear/rolls/skills/damage/hits/DPS |
| check_docs | 54 Markdown files, both generated API references, 45 example API checks, 170 snippets |
| controls_docs --check; git diff --check | passed |

All 43 maintained headless flows succeeded without retry. All final modules exited
zero; no flow/example/layout/combat retry. Timing-sensitive runs were separated
from the complete-suite worker load. Prior receipts were copied before tools wrote
their usual destinations, and final raw logs/JSON/comparison receipts are under
ignored build/validation/batch-f6-1. Added schema 15, empty stash/default Snapshot
fields and four API catalog entries are intentional metadata differences; combat
expected outcomes were not regenerated. Final boundary hashes confirm unchanged
HEAD/index, scripts/player.py and previous integration ZIP. SDL-dummy logical render
stash-logical.png supports layout inspection without claiming native acceptance.

## Native/frozen checks and limits

Native graphical/frozen F6.1 acceptance remains pending. Use the real entry point
on a display-capable host with a freshly created isolated directory:
`.venv/bin/python -m scriptfall --user-data <fresh temporary directory>`.
Verified UserPaths.resolve owns isolated database/settings/scripts/backups; never
point this check at original player data. The previous integration ZIP is pre-F6.1.

1. Open town chest, inspect both lists and transfer one carried/stored item.
2. Sort/filter/scroll with pointer and keyboard; hidden selections must clear.
3. Check full capacity, equipped/remote rejection and clear feedback.
4. Type/search with game/window focus; verify no movement/casts/global shortcuts
   and unchanged Programming Window dirty-script behavior.
5. Save/quit, fresh-process Continue, withdraw/equip and switch characters; repeat
   affected checks in a separately prepared frozen candidate without replacing the
   earlier archive.

Automated SDL-dummy checks cover logical layout/input, not native text readability,
window-manager/IME behavior or frozen packaging. Long item/power/Set descriptions
remain bounded by the existing compact renderer; human readability needs the
pending desktop check. Default sorting stays slot order; no best-item ranking,
automatic loot/unequip/equip, bulk actions, cross-character storage, upgrades or
costs. Whether default sorting or denser native inspection should change is deferred
UX feedback, not a blocker or authorization for another batch. Stop after F6.1.
