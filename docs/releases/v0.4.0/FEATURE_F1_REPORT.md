# F1: Attribute Allocation and Class-Specific Effects

> Historical baseline record. Counts, outcomes and task-scope statements describe
> this report’s original run. Use [the current index](../../README.md) for present rules;
> prior results do not establish current native or gameplay acceptance.

Implemented 2026-10-02 (Asia/Taipei). Starting HEAD:
`3abd6926fe54e87d7868eb09cd7f1a9d74c31c78`; actual staged, unstaged and
untracked working-tree baseline was empty. The isolated HEAD collection was
**1,773 tests**, rather than the previously reported 1,763. Application v0.4.0
and scripting API 1.0 remain unchanged. Schema advances **11 → 12**.
No Git/release operation, original player-data change or release-artifact write
was performed. F1 is the complete scope of this implementation.

Strength, Dexterity and Intelligence retain the existing vocabulary. Each
allocated point contributes +1 selected attribute through the existing pipeline;
primary conversion remains +0.5 base attack power before applicable percentages.
Additional flat allocation-only coefficients are:

| Class | Strength | Dexterity | Intelligence |
| --- | --- | --- | --- |
| Warrior | +2 max HP; +0.25 armor | +0.002 crit chance | +1 max Rage |
| Ranger | +2 max HP | +0.002 crit chance | +0.1 Energy regen/sec |
| Mage | +2 max HP | +0.25 armor | +1 max Mana; +0.1 Mana regen/sec |
| Rogue | +2 max HP | +0.005 crit multiplier | +0.1 Energy regen/sec |
| Martial Artist | +2 max HP; +0.25 armor | +0.002 attacks/sec | +1 max Spirit |

These coefficients multiply allocated points and pass through normal percentages
and caps. They do not reinterpret equipment or automatic growth. All offered
attributes have supported benefits; caps/no gain remain visible in previews.
The finite budget is `earned = max(level - 1, 0)`,
`available = earned - sum(allocations)`. Accounting uses validated progression,
without hard-coding the current level-40 maximum or storing redundant counters.

B opens Build; Tab toggles Attributes. Up/Down inspects, Enter previews one point,
Enter confirms and Esc cancels. R previews free reset, Enter confirms and Esc
cancels. Confirmed values and pending changes have separate labels. Both mutation
commands require a living character in town. Reset changes only allocations.
HP/resource retain absolute amounts and clamp to new maxima; cycles do not heal
or generate resources. Deliberate town/load restoration stays unchanged.

`player.attribute_points`, `attributes()`, `preview_attribute(id, quantity=1)`,
`allocate_attribute(id, quantity=1)` and `reset_attributes()` provide Python
parity. The pure preview returns common/additional modifiers, cost, remaining
budget, before/after Stats, affected values and capped/no-gain fields. It consumes
no RNG, emits no event and performs no write. Display rounding is identified.
Manual and Python commands share `Simulation._command` → `Attributes.execute`;
preview and application both use `calculate_stats`. Execution rechecks live ID,
integer quantity, budget and town/living eligibility. The current simulation's
queue owns the character/session; replacement simulations do not inherit it.

Class profiles and budgets are centralized in `game/attributes.py`.
`CharacterStats` has a separate allocation modifier layer. Snapshots include
immutable allocations and ordered preview inputs, retaining existing callback
observation reuse. An old held view stays detached; confirmed mutations appear
at the existing execution boundary without per-label rebuilding.

Schema 12 adds `characters.attribute_allocations_json` with `{}` as the legacy
zero-allocation default. Historical migrations are unchanged. Validation rejects
unknown/missing IDs, duplicate JSON IDs, non-integer/negative counts and
overspending. Supported old saves derive the unspent budget from their saved
level, without repeated grants or XP reconstruction. Skills, items, currencies,
history, preferences and script bytes remain intact. Allocation/reset uses the
existing application transaction save callback before emitting success; failures
restore allocations, stats and exact vitals. Unrelated pending valid saves can
still retry; rolled-back allocations are not replayed.

Twenty deterministic fixture dictionaries (15 builds and five four-piece Sets)
match isolated starting HEAD **exactly** at zero allocation. The new snapshot
fields are an intentional observation-structure change, separate from unchanged
gameplay results.

## Measurements

All rows use initialized level 20, identical per-class level-37 gear/seeds,
learned ranks/loadouts and scenario configuration. Ten points are allocated,
nine remain. Each profile ran twice with exact replay. Damage is the observed
600-tick training total, not a predicted bonus percentage or build score.

| Build/class | Ten-point profile A: final deltas / damage | Ten-point profile B: final deltas / damage | Zero-allocation damage |
| --- | --- | --- | --- |
| Warrior Burst | Strength: +10 STR, +5 AP, +20 max HP, +2.5 armor / 8,080.6321 | Dexterity: +10 DEX, +0.02 crit chance / 7,721.8788 | 7,565.9421 |
| Ranger Crit | Dexterity: +10 DEX, +5 AP, +0.02 crit chance / 4,851.5056 | Strength: +10 STR, +20 max HP / 4,469.7933 | 4,469.7933 |
| Mage Fire | Intelligence: +10 INT, +5 AP, +10 max Mana, +1 regen/sec / 17,788.3867 | Strength: +10 STR, +20 max HP / 17,068.2091 | 17,068.2091 |
| Rogue Crit | Dexterity: +10 DEX, +5 AP, +0.05 crit multiplier / 9,195.5082 | Strength: +10 STR, +20 max HP / 8,461.9002 | 8,461.9002 |
| Martial Flurry | Dexterity: +10 DEX, +5 AP, +0.022642 attacks/sec after gear percentages / 3,928.6821 | Strength: +10 STR, +20 max HP, +2.5 armor / 3,614.3875 | 3,614.3875 |

Observed resource spending A/B respectively: Warrior 47.6/47.6, Ranger
81.6/81.6, Mage 137.15/137.15, Rogue 285.2/285.2, Martial Artist 119.7/119.7.
Durability is reported as final-stat capacity, not inferred survivability against
an invented target. These fixtures do not prove natural progression balance or
require equal DPS. No monster/Boss compensation was made.

## Validation and bounded retries

Receipts and presentation images are under ignored `build/validation/batch-f1/`;
maintained tools also retain their ordinary ignored `build/validation/` receipts.

- Initial focused allocation tests: **49 passed**. Existing skill/persistence
  selection: **170 passed**.
- First complete run: **1,822 executed, 10 failed, 0 errors/skips**. One README
  schema value was stale; nine historical fixture setup failures used current
  ORM columns against older schemas or retained the new column after downgrade.
  Fixtures now construct old schemas from frozen migrations and project only
  the newly introduced field while preserving exact old rows/counts. Focused
  historical checks: **187 passed**.
- Expanded allocation tests initially had **61 passed, 5 failed** because the
  expected timestamp was captured before `close()` saved a later timestamp.
  Expected state now comes from the completed save; exact migration comparisons
  remain intact. Final focused F1 coverage: **67 passed**.
- Final complete runs: **1,840 passed, 0 failures/errors/skips**, twice; the final
  run followed stronger exact historical-row assertions. Command:
  `.venv/bin/python -m tools.run_tests --output build/validation/batch-f1/final-verified`.
  Receipt verifies every collected case ran exactly once. No tests were removed,
  skipped or runtime budgets weakened.
- `tools.attribute_measurements`: **20 exact HEAD gameplay comparisons** and
  **10 allocated scenarios**, each with exact replay. Initial comparison rejected
  in-memory tuples versus deserialized JSON lists; both sides now use the same
  JSON representation. One corrected run passed.
- `tools.build_audit`: **15 fixtures**, exact replay, **84 skills × five ranks**.
- `tools.validate_examples`: **42 matching-class public-runtime examples passed**.
- Maintained headless flows: `tools.campaigns` **25**, `tools.mobility_parity`
  **3**, `tools.natural_economy_campaigns` **10**, `tools.set_economy_scenarios`
  **5**; all **43 passed** with maintained replay/parity checks.
- `tools.save_layouts`: **23 representative layouts passed**.
- Initial `tools.build_migration_smoke` invocation omitted required arguments
  (exit 2, no saves touched). Corrected `--source`/`--output` run: **3 isolated
  schema-5 saves migrated and preserved**, original three classes. These are
  constructed fixtures, not supplied real player saves.
- Five classes' allocated final stats were checked by **10 independent reader
  processes**, including Python reset persistence and a second-process reload.
- `tools.check_docs`: both generated API references, **42 example checks**,
  **142 Python snippets**, license resources and local Markdown links passed.
  `tools.controls_docs --check` and `git diff --check` passed.

## Native/frozen status and exact pending checklist

Native SDL probe failed with **The video driver did not add any displays**.
Offscreen previews for three classes were rendered and inspected; all five
classes have offscreen panel/event tests. This is not native or frozen acceptance.
Earlier stabilization acceptance remains pending independently of F1. No package
was built or certified, and no released artifact was overwritten.

When a real desktop is available, create an isolated initialized fixture with
these supported paths and commands (repeat with each existing class):

```sh
f1_data=$(mktemp -d /tmp/scriptfall-f1-native.XXXXXX)
SCRIPTFALL_USER_DATA="$f1_data" .venv/bin/python - <<'PY'
from scriptfall.paths import UserPaths
from scriptfall.application import Application
from scriptfall.game.progression import XP_TABLE
app = Application.open(UserPaths.resolve().database, new=True, class_id='warrior')
app.simulation.grant_xp(sum(XP_TABLE[:19]), 'declared initialized F1 UI fixture')
assert app.close()
PY
.venv/bin/python -m scriptfall --user-data "$f1_data" --play
```

1. B → Tab: inspect all attributes; check current allocation, cost, class effects,
   before/after stats and confirmed values. Preview/cancel, then preview/confirm.
2. R: cancel reset first, then confirm. Check restored budget and unchanged
   skill ranks/slots, gear/currencies and clamped HP/resource.
3. Enter a dungeon: inspect Attributes and verify both mutation paths reject;
   ensure panel keys do not leak into movement/casting.
4. F4 Programming Window: inspect new API records, queue an allocation/reset in
   town and verify next-boundary observation refresh and focus/input behavior.
5. Save/quit. Launch `.venv/bin/python -m scriptfall --user-data "$f1_data"` in a
   fresh process and choose Continue; check allocations, budget and final stats.
6. Repeat against the existing frozen executable using separate isolated data
   and consistent SQLite backup copies. Do not build or replace release artifacts.

No known failing domain/API/persistence checks remain. Coefficients are
provisional, manual allocation is deliberately one point at a time (Python
supports bulk), and native/frozen focus, visual interaction and Continue checks
remain unverified. Next recommended feature is **F2: saved build presets**, with
separate scope/design review and an explicit policy for attribute allocations.
F2 has not started. No release declaration or residual-risk acceptance is made.
