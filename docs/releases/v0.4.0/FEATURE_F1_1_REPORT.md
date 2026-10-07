# F1.1: Saved Build Presets

> Historical baseline record. Counts, outcomes and task-scope statements describe
> this report’s original run. Use [the current index](../../README.md) for present rules;
> prior results do not establish current native or gameplay acceptance.

Implemented 2026-10-02 (Asia/Taipei). Starting HEAD:
`3306c5a0be459bf202fbbe41f3e208e2fe4db1d4`; staged, unstaged and untracked
baseline was empty. Isolated HEAD collection confirmed **1,840 tests**.
Actual application **0.4.0**, API **1.0**, starting schema **12**. Application/API
versions are unchanged; schema advances to **13**. No original saves, backups or
scripts were modified; no Git or release operations were performed.

## Model and workflows

At most **three** immutable recipes belong to each character. Each has a UUID,
NFC-normalized/trimmed 1–24-character Unicode name, owner/class, allocations,
**all learned ranks including unequipped investments**, four ordered slots and
payload version 1. Names are unique per character after normalization/casefold;
control/format characters are rejected and names are never paths. There is no
persisted authoritative available-point counter and no automatic application.

B → Tab → Tab opens Presets. Up/Down selects; N names/saves, F2 renames. Enter
opens application differences and a second Enter confirms; Esc cancels. O and
Delete open overwrite/delete confirmations; a second Enter confirms. Up/Down
scrolls every pending difference. Labels compare the actual configuration and
say **matches current**, never indefinitely “active.” All mutations require a
living character in town; read-only inspection/preview works elsewhere. Saving,
renaming, overwriting or deleting a recipe does not change the active build.
Unicode typing owns panel/game shortcuts, using existing SDL/Programming Window
text-input routing; installed broad-coverage fonts render Unicode labels.

Public API additions: `player.build_presets()`, `save_build_preset(name)`,
`rename_build_preset(id, name)`, `overwrite_build_preset(id)`,
`preview_build_preset(id)`, `apply_build_preset(id)`, `delete_build_preset(id)`.
Explicit script commands serve as confirmations. Frozen views expose recipe,
validity/reason and actual match status. Preview returns complete allocation,
rank and slot differences, remaining budgets, current/proposed Stats and changed
final values. Invalid recipes retain their differences and specific reason but
have no proposed stats. Unknown owned IDs raise ValueError.

## Accounting, lifecycle and persistence

`game/presets.py` centralizes validation, pure resolution and command authority.
SkillBook's existing investment calculation was extracted for reuse: free starter
rank-one grants are excluded from cost; currently all other learning/rank
increments cost one point, with two points earned per level including level one.
Attribute earned points remain `max(level - 1, 0)`. Both budgets are recalculated
against current level/content; the full earned budget permits reallocation with
zero spare points. Missing starters, unknown/other-class skills, locked learning
or upgrades, excessive ranks/budgets, unlearned slots and duplicates are rejected.
Default locked free starter rank-one slots remain legal; moving locked skills
cannot bypass unlock requirements. Casting keeps its existing level checks.

Preview uses current equipment, persistent modifiers and unchanged temporary
stat effects. It calls the same skill resolver and normal `calculate_stats` as
application, without RNG, events, saves, point mutation or pending-revision changes.
There are no scores or predicted DPS conversions. Snapshot inputs and immutable
recipes reuse the existing callback observation boundary; old views stay detached.

Application revalidates the current owned recipe and constructs one complete
build, resolves final stats once, then persists through the existing Application
transaction callback before emitting `preset_changed`. It never issues a reset/
learn/upgrade loop. Failure restores exact recipes, allocations, ranks, slots,
modifiers, derived stats and vitals, emitting `preset_rejected`. Existing unrelated
pending-save retry and economy rollback semantics remain intact; rejected changes
are not replayed by autosave. HP/resource keep current absolute amounts and clamp
once to final maxima. Cooldown timers, buffs, temporary effects and class-mechanic
state remain; hooks are neither duplicated nor refreshed. Existing manual skill
changes/respec reset mechanics and certain mechanic effects; preset application
does not repeat that reset or introduce a cooldown reset. Existing deliberate
town/load restoration is unchanged.

Recipes contain no level/XP, items/equipment, Gold/materials/Potions, HP/resource,
cooldowns, effects, history, Python code or runtime state. Schema 13 adds the
owned `build_presets` table with a foreign key, UUID, positions 0–2 and versioned
payload. Historical migrations are unchanged. Older supported saves initialize
an empty table and retain active builds. Structurally corrupt data is rejected;
well-formed unknown content, unsupported recipe versions or invalid allocations/
ranks remain stored with specific inapplicable reasons. No content is silently
lowered/dropped. Explicit rename/delete/overwrite can manage these recipes.
Older executables supporting only schema 12 cannot open schema 13; arbitrary
future database-schema compatibility is not promised.

## Five-class evidence

All scenarios are declared initialized level-20 fixtures with fixed level-37
gear, per-class ranked loadouts and existing training configurations. A retains
the ranked fixture, adds ten primary allocation points and an unequipped passive
at rank two. B uses starter ranks with one equipped class passive and ten Strength
points. Each class passes **A → B → A** exact build/stat restoration, then both
final profiles complete 600-tick training and replay exactly. HP/resource are
preserved/clamped separately, not restored from a historical snapshot.

| Class | A skill points left / damage / resource spent | B skill points left / damage / resource spent |
| --- | --- | --- |
| Warrior | 24 / 8,080.6321 / 47.6 | 39 / 2,090.9244 / 0 |
| Ranger | 25 / 4,851.5056 / 81.6 | 39 / 2,098.7132 / 0 |
| Mage | 25 / 17,788.3867 / 137.15 | 39 / 8,478.6750 / 100 |
| Rogue | 26 / 9,195.5082 / 285.2 | 39 / 2,241.6781 / 100 |
| Martial Artist | 26 / 3,928.6821 / 119.7 | 39 / 1,472.2283 / 0 |

Both profiles retain nine attribute points. These measure intentionally different
skill investments and the existing strategies' fallback behavior; they are not
rankings or natural-progression balance evidence. Recipes/slots/ranks/final stats
and resource measurements are retained under ignored
`build/validation/batch-f1-1/scenarios.json`.

## Validation and bounded retries

- Final complete suite: **1,936 passed**, **0 failures/errors/skips**; every
  collected case executed exactly once. Command: `.venv/bin/python -m
  tools.run_tests --output build/validation/batch-f1-1/full`. New coverage is
  **95 preset tests plus one host Unicode/focus-routing test**.
- **20** no-preset combat dictionaries exactly match isolated HEAD. **20**
  save-without-apply fixtures match equivalent HEAD setup controls. **10** F1
  allocated save-only fixtures also match exactly. **10** preset scenarios
  pass exact replay and five-class A→B→A restoration.
- `tools.build_audit`: **15 fixtures**, deterministic replay, **84 skills × five
  ranks**. `tools.validate_examples`: **42 matching-class examples passed**.
- Maintained headless flows: `tools.campaigns` **25**, `tools.mobility_parity`
  **3**, `tools.natural_economy_campaigns` **10**, `tools.set_economy_scenarios`
  **5**; all **43 passed**. `tools.save_layouts`: **23 layouts passed**.
- Schema-12 migration and multiple-character isolation pass for all five classes.
  Five independent reader processes apply/reload presets across **15 characters**.
  Well-formed unknown-content reload/resave and corrupt-payload rejection pass.
- Five additional isolated SQL-trigger probes fail **during** preset-row insertion:
  exact pre-operation persisted rows, full active builds and unclamped vitals
  survive rollback; subsequent save/reload retains the original intended build.
- `tools.check_docs`: both generated API catalogs, **42 example checks**,
  **151 Python snippets**, local Markdown links and license resources pass.
  Controls regeneration checks and `git diff --check` pass.
- Initial focused parity check: **251 passed/1 failed** from random standalone
  fixture identities; fixed by deriving identity from existing deterministic
  character namespace. Initial preset tests: **75 passed/3 failed**, all fixture
  mistakes (actual unlock levels and status-effect constructor). Corrected focused
  integration: **564 passed/1 failed** from a stale expected schema-table set;
  the new table is now asserted explicitly. Later focused selections:
  **179 passed**, then **191 passed**. No tests were removed or skipped.
- Initial save-only harness comparison rejected reordered **identical equipment
  metadata**: the shared measurement helper rebuilds gear metadata when a setup
  callback is supplied. Both sides now use equivalent setup callbacks; every
  numeric/gameplay field and complete equipment facts match exactly. No combat
  golden values were changed, and runtime budgets remain unchanged.

Receipts/logs/images use existing ignored `build/validation/` locations. No
original save/script inputs were used. Metadata added to snapshots/records is
intentional and distinct from the verified unchanged no-apply gameplay results.

## Native/frozen status and remaining work

Native probe again failed with **The video driver did not add any displays**.
Offscreen panel/name/difference tests and inspected Chinese/Latin rendering pass;
these are not desktop/IME or frozen certification. F1 and earlier stabilization
acceptance remain pending. No package or released artifact was built/overwritten.

On a usable desktop, use the existing supported `--user-data` directory or
`SCRIPTFALL_USER_DATA` with a new isolated initialized fixture (the exact setup
is in [F1's checklist](FEATURE_F1_REPORT.md#nativefrozen-status-and-exact-pending-checklist)).
Launch `.venv/bin/python -m scriptfall --user-data "$f1_data" --play`, then:

1. Create/navigate/name three recipes, including Unicode; rename and inspect
   duplicate/limit rejection without changing the build.
2. Change allocations/ranks/slots, preview every difference, cancel then confirm;
   test overwrite/delete confirmations and current-gear/stat/loadout refresh.
3. Enter a dungeon: inspect previews and verify mutation rejection/input isolation.
4. Check F4 Programming Window focus/typing/API commands and dirty-script exit guard.
5. Save/quit; launch `.venv/bin/python -m scriptfall --user-data "$f1_data"` in a
   fresh process and Continue. Repeat each class and later a compatible frozen
   candidate with separate isolated data/consistent copies, without replacing
   released artifacts or initiating release preparation.

No known failing domain/API/persistence checks remain. Native/frozen interaction,
IME and host font coverage remain unverified; names count normalized Unicode
code points rather than grapheme clusters. No import/export, gear/script switching
or cross-character sharing is included. Recommended next batch: **skill
progression and limited Legendary expansion**, with separate bounded design.
That batch has not started. Work stops at F1.1; no release or risk acceptance is
claimed.
