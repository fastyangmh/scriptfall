# F13 — Loot Filter and Optional Auto-Loot

> Historical baseline record. Counts, outcomes and task-scope statements describe
> this report’s original run. Use [the current index](../../README.md) for present rules;
> prior results do not establish current native or gameplay acceptance.

Implemented against the actual current baseline: nine classes, schema 16, API 1.0,
nine Sets and 33 Legendary powers. The worktree was clean at entry. No Git/release
operations, version changes, original user-data writes or candidate builds occurred.
Historical F7 attribution remains E — unresolved.

## Rules, controls and ownership

The existing settings panel now scrolls through independent Show ground and
Auto-Loot booleans for Common, Magic, Rare, Legendary, Set, Gold and materials.
There are no presets, scoring, level/slot rules or DSL. Show ground defaults to all;
Auto-Loot defaults off with Gold/materials eligible when deliberately enabled.
Set membership takes precedence over rarity. Set/Legendary hiding requires its
own visible toggle. Potions are stack consumables with no ground-drop representation,
so there is no potion ground toggle or new potion drop generation.

Filtering affects existing ground markers/labels and manual click/F selection.
There are no existing ground-loot minimap indicators or separate ground-loot list.
It preserves canonical ground IDs, item identities, RNG, rolls and world queries.
Known filtered drops remain available to explicit `player.pickup(drop_or_id)`;
normal sight/range/capacity authority still applies. Filter observations add no
fog-hidden drops. Discovery and current sight remain separate facts.

Auto-Loot requires known terrain, current sight, a living player and the normal
24-unit pickup radius. It routes through the same canonical pickup command.
A rotating scheduling index contains only live IDs; at most 64 candidates are
examined every 250 ms, without snapshots per candidate or full-world frame scans.
Successful manual/automatic pickup removes the index entry. Run exit/death clears
it alongside ground ownership. No consumed-ID history or persistent scan state exists.
Large worlds can take multiple cadences to reach a nearby candidate; this is a
bounded global scheduling index, not a new spatial or ownership subsystem.

Full inventory leaves equipment unchanged, with a factual HUD status and no
repeated rejection notifications. Gold/material overflow also leaves drops intact.
Independent eligible categories continue. Canonical removal grants each reward
once; manual-first and automatic-first contention are covered.

Normal carried item identity, protection and class eligibility are preserved.
All nine Sets and 33 Legendary power IDs are covered, including enhancement and
off-class carried ownership. No automatic equip/protect/stash/sell/salvage occurs;
carried/stash organization and explicit bulk actions remain independent.

## Persistence and Python

Existing global game settings store rules and enabled state, shared by characters
using that database. Missing settings default safely. No schema/API/application
version changed. Save/load and restart restore configuration. Python exposes frozen
`player.loot_filter`, `player.auto_loot_policy`, `player.auto_loot_enabled` and
`player.auto_loot_status`; changes use manual settings rather than new script setters.

Inspection confirmed ordinary pickup has no per-pickup persistence callback or
rollback transaction. Auto-Loot preserves that deferred application-save lifecycle:
failed persistence retains exactly-once live ownership and pending-save retry;
HUD pickup status is not a durable-save acknowledgement. A disposable database
failure/retry/reopen test verifies one reward. Crash-before-save durability remains
an existing limitation; F13 does not claim atomic durable pickup rollback.

## Controlled evidence

Each A–E arm uses the same seed and four canonical drops: Gold, scrap, Rare and
Common equipment. Generated identities and RNG states match exactly. Rejection
counts below mean capacity-blocked equipment in that single scan, not pickup events.

| Arm | Generated | Displayed | Picked | Capacity blocked | Remaining | Carried | Gold/scrap gain |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A defaults | 4 | 4 | 0 | 0 | 4 | 0 | 0/0 |
| B hide common | 4 | 3 | 0 | 0 | 4 | 0 | 0/0 |
| C currency/material | 4 | 4 | 2 | 0 | 2 | 0 | 7/3 |
| D equipment capacity | 4 | 4 | 4 | 0 | 0 | 2 | 7/3 |
| E inventory full | 4 | 4 | 2 | 2 | 2 | 30 | 7/3 |

Every arm has zero duplicate rewards. The full arm starts with 30 carried items.
Measured scan-only costs (in-memory fixtures; not disk-save/render/human UX claims):
currency/material 0.0920 ms; equipment with space 0.2088 ms; full inventory 0.0575 ms.
Over 100 scans of 1,000 drops, available-capacity mean 0.1451 ms
and full-inventory mean 0.1720 ms. The former collects 530
(500 currency/material plus 30 equipment); the latter collects all 500
currency/material drops, leaving 500 equipment. Zero duplicate rewards.

The initial dictionary-iterator scheduler exposed unfair full-inventory retries
(only 112/500 currency/material drops collected after 100 scans); the live-ID
rotation fixes that without widening budgets. Final measurements are retained in
`build/validation/batch-f13/measurements.json`.

## Validation and retained retries

Final complete command:
`.venv/bin/python -m tools.run_tests --workers 4 --output build/validation/batch-f13/full-suite-final-polished`

**3,199 passed**, zero failures/errors/skips; every collected case executed once.
An earlier final run also passed 3,199 before fixture generation was tightened to
use catalog-valid Set/Legendary items and trailing whitespace was removed.
**67 F13 tests**; final controls/F13 focused check **117 passed**. Earlier unchanged
item/controls check: 102 passed; scripting/documentation/persistence: 144 passed;
F13/protection/stash/session regression check: 176 passed at the earlier test count.

All eleven maintained validators pass: campaigns (25), mobility parity (3), natural
economy (10), Set/economy (9): **47 headless flows**; **51 examples**; **23 save
layouts**; **15 combat fixtures**; **112 skills × ten ranks**; **50 affixes / 33
powers**; generated API references, example correspondence and generated controls.
Exact comparison to preceding F12 receipts passes **15 legacy combat**, **12 F11**
and **36 F12** dictionaries. No goldens or budgets changed. Full receipts and
maintained-validator logs are under `build/validation/batch-f13/`.

Retained initial failures: first complete run **3,153 passed / 1 failed** because
controls Markdown had been appended before updating its canonical generator;
regeneration and final retry pass. New public-runtime test initially used an
incorrect constructor: **66 passed / 1 failed**; corrected to a temporary script
and the existing bind/path lifecycle, then **117 focused passed**. No assertions
were weakened, skips added or execution budgets widened.

## Native/frozen acceptance

**Pending.** No unchanged display blocker was reprobed; no prior integration
candidate was rebuilt or overwritten. The older candidate cannot certify F13.
With disposable data on a usable desktop: toggle Common and separate Set/Legendary
rules; verify labels/markers and click/F selection; enable independent currency
and equipment Auto-Loot; fill inventory and verify unchanged remaining equipment,
HUD status and no sound spam; reopen settings after restart. Repeat with a separately
prepared F13 candidate when manually authorized. Automated evidence does not prove
human readability or native/frozen UX. Work stops at F13.
