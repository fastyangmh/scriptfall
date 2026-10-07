# F6.2 — Item protection and safe bulk sale/salvage

> Historical baseline record. Counts, outcomes and task-scope statements describe
> this report’s original run. Use [the current index](../../README.md) for present rules;
> prior results do not establish current native or gameplay acceptance.

Implemented on HEAD `a328874a433cdf4e3a621aec425cc7da2dd91f13` with a clean
actual initial working tree, recorded in ignored
`build/validation/batch-f6-2/baseline.json`. No Git/release mutations, application
version changes, user-save/script writes or previous integration ZIP replacement.
Application remains 0.4.0 and public API 1.0.

Protection is persistent canonical metadata labeled **Protected from
sale/salvage**. It blocks single/bulk sale and salvage only; equip/unequip,
stash transfers, enhancement/reroll and dropping retain their prior behavior.
Explicit state management requires the owning living character in town; stored
items require existing chest access. Schema 16 adds a false-default Boolean on
item_instances; historical migrations remain unchanged. Views remain immutable.

Manual carried-service lists reuse ItemPanel/Organization with explicit
Space/click stable-ID selection. Sorting preserves matching IDs, scrolling
preserves off-screen IDs, filtering clears hidden IDs. Character/service changes
clear selection/confirmation. Removal/item changes refresh selection and pending
quotes. Counts distinguish selected, eligible shown and eligible carried items.
L/Shift+L set protection explicitly. Enter previews and confirms; Escape cancels.
Preview pages expose exact IDs/names, per-item results/rejections and
Legendary/Set/enhancement warnings. Invalid members cannot be silently omitted.

Python set_protected, preview_sell/preview_salvage and sell_batch/salvage_batch
share live command authority. Batches accept 1–30 unique explicit carried IDs.
Pure previews reuse authoritative price/yield helpers without save/RNG/events.
Execution checks service access, owner/location/protection, exact item facts and
existing transaction sequences. New loot never joins intent. One outer save
removes all requested canonical items and grants aggregate rewards/extracted
powers, or restores original instances, slots, balances, power library and
sequences. Unrelated pending autosave work survives failure. Frozen completion /
rejection receipts report committed results; replay cannot grant rewards twice.
Generated root/packaged API references and current inventory/economy/scripting
architecture documentation describe the same contract.

## Validation

Isolated HEAD collection confirms **2,437** baseline tests; final collection has
**2,497**, exactly 60 new F6.2 cases, with no cases removed. Application 0.4.0,
API 1.0, 30 carried/60 stashed capacities and prior single-item formulas were
verified against source. Schema advances 15 → 16; Snapshot service availability,
item metadata and five API operations are intentional compatibility additions.
Examples/layout counts remain 45/23; no example was added. No combat golden
expectations, runtime budgets, skips or meaningful assertions were relaxed.

The 60 new cases exercise ordinary/Legendary/Set/enhanced items, pure immutable
quotes, exact aggregate formulas/extraction, explicit transport bounds, mixed
invalid/protected/equipped/stashed/foreign requests, stale owner/location/value/
protection/access/sequences, new loot exclusion, replay, real queue/API parity,
explicit protection without disrupting U-to-unequip, sorting/filtering/scrolling/
scaled pointer identity, search focus, service/character resets, original instance
and balance/sequence rollback, unrelated pending autosave preservation, forced
repository and mid-SQL failures, schema-15 defaults, fresh-process protected
stash withdrawal/reload and character isolation. Existing historical schema-5–14
named-field migration comparisons and v0.2.0 economy migration checks also pass.

Development attempts (raw logs retained, each retry bounded to identified fixes):

- Initial legacy focus: 224 passed / 2 failed (4.61s); expected schema/added-column
  assertions were updated to check new deterministic metadata.
- Initial F6.2 focus: 36 passed / 15 failed (0.77s); new fixtures incorrectly used
  a non-town Simulation, iterated EventBuffer directly and omitted the Set
  generator's set-ID argument. Corrected combined focus: 274 passed / 3 failed
  (4.33s); two pending-save fixtures assumed set_preferences did not immediately
  save, and the old Merchant test assumed implicit single-row selection.
- Manual/control focus: 212 passed / 3 failed (4.27s), exposing missing safety
  command registration in CommandQueue. Corrected focus: 215 passed (3.90s).
- Expanded SQL focus: 55 passed / 2 failed (0.66s); the failure hook targeted
  INSERT rather than the actual UPDATE of characters. Corrected 57-case focus
  passed (0.73s); final expanded/migration/docs/control focus passed 207 (2.08s).
- First maintained full run: 2,492 passed / 2 failed, zero errors/skips, all
  2,494 cases once (24.19s). Two historical named-field comparisons omitted the
  new false-default column. They now assert it before comparing every old field.
  Review also preserved U-to-unequip, added explicit protection/shortcut and
  service-reset checks, and tightened malformed quote validation.
- Final `.venv/bin/python -m tools.run_tests --output
  build/validation/batch-f6-2/full-final`: **2,497 passed**, zero failures/errors/
  skips, eight zero worker exits, every collected case exactly once (24.84s).
  Two complete runs total; one bounded complete-suite retry after final code changes.

Remaining maintained commands use `.venv/bin/python -m tools.<module>` and ran
sequentially after the suite:

| Command | Exact result |
| --- | --- |
| campaigns --workers 4 | 25 flows and unchanged deterministic replays |
| mobility_parity | 3 manual/Python parity flows |
| natural_economy_campaigns | 10 fresh three-run flows |
| set_economy_scenarios | 5 integrated flows and exact Warrior replay |
| validate_examples | 45 examples, 600 ticks each, no script errors |
| save_layouts | 23 layouts, fresh reload and isolated script preservation |
| strategy_measurements, isolated HEAD/current | All 15 combat fixtures exactly equal |
| check_docs | 55 Markdown files, both generated API references, 45 example checks, 176 snippets |
| controls_docs --check; git diff --check | Passed |

All 43 headless flows passed; no flow/example/layout/combat/docs retry. Existing
receipts were copied before usual tool destinations were written. Raw logs,
merged JUnit/collection receipts, exact combat comparison, boundary hashes and
SDL-dummy selection/preview renders are under ignored build/validation/batch-f6-2.
Boundary checks confirm unchanged HEAD/index, tracked staging and original save/
script files. No user data or previous integration archive was modified.

## Native/frozen status and limitations

Native/frozen interaction remains pending under the existing display limitation;
no repeat display probe or release preparation was performed. Automated logical
render/input checks do not establish native text/IME/window-manager acceptance.
On a display host launch `.venv/bin/python -m scriptfall --user-data <fresh temporary directory>`.

1. Protect/unprotect carried, equipped and chest-accessed stored items; transfer,
   quit/reload and verify the flag follows the exact ID.
2. Merchant Sell / Blacksmith Salvage: explicitly select, sort, filter and scroll;
   inspect all preview pages and Legendary/Set/enhancement warnings, cancel/confirm.
3. Move away/change protection or value before execution; verify full rejection,
   refresh feedback and no partial rewards. Reload committed balances/items.
4. Search with text-field and Programming Window focus; check shortcut isolation,
   then repeat affected interactions on a separately prepared frozen candidate.

No automatic selection/destruction, bulk crafting or transfers, new currencies,
pricing changes or account storage. Native readability of compact long names and
preview text awaits the checklist. Stop after F6.2.
