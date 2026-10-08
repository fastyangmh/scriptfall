# F3: Bounded Paragon progression

> Historical baseline record. Counts, outcomes and task-scope statements describe
> this report’s original run. Use [the current index](../../README.md) for present rules;
> prior results do not establish current native or gameplay acceptance.

Implemented 2026-10-02 (Asia/Taipei). Starting and final HEAD:
`882d734f96f52fd58655ca54fc299c48b175952f`. Actual starting staged, unstaged and
untracked baseline was empty. App **0.4.0** and API **1.0** remain unchanged;
schema advances **13 → 14**. Archived HEAD independently collected **2,074**
tests; the reported F2 counts and current skill cap/gates/costs were confirmed.
No staging, commit, tag, push, publication, application-version change, original
save/backup/personal-script modification or released-artifact overwrite occurred.
All data experiments used temporary databases; receipts are under ignored
`build/validation/batch-f3/` (maintained tools also use their existing ignored paths).

## Integration and finite rules

Inspected F2 report, actual normal XP/grant/death deduplication, class growth,
derived stats, attribute/build/preset authority, schema/migrations, immutable
observations, revision/retry/rollback, UI and API. Reuse `Simulation.grant_xp`,
`CharacterStats`, command queue, transactional application persistence and existing
Build panel. No parallel reward listener, timing system or talent-tree framework.

Character-local Paragon unlocks at normal **level 40**, ranges **0–20**, and earns
one point per level. Four nodes each cap at ten; total budget is twenty versus
forty possible investments. Skills still earn two points per normal level with
F2 rank prices/gates, attributes still earn level-minus-one with class bonuses,
and normal level/dungeon/Trial/enhancement caps and four slots are unchanged.

Eligible monster-death awards retain their original formula/multipliers and
exactly-once guards. Below 40, normal progression consumes the award. An award
crossing 40 consumes precisely the XP needed for normal levels and routes its
remainder once to Paragon. At 40, new eligible XP goes to Paragon with no further
normal levels or rewards. Dummies remain ineligible. At Paragon 20 progress is
zero and the UI shows MAX: further XP is discarded, never banked. One bounded
Paragon level-up event aggregates an award crossing multiple levels; no per-frame
progression events. Arithmetic is integer, nonnegative and bounded to twenty
Paragon transitions even for an enormous award.

Requirements for 0→1 through 19→20 are **10,000 + 2,000 × current Paragon level**:
10k/12k/14k/16k/18k/20k/22k/24k/26k/28k/30k/32k/34k/36k/38k/40k/42k/44k/46k/48k,
total **580,000 XP**. Provisional scale was checked against five legal tier-10
Infernal Crypt fixtures (each **14,859 XP**) and one legal Trial-15 Warrior
fixture (**22,004 XP**): approximately **39.03** or **26.36** complete runs to cap
at those yields. First level estimates are 0.67/0.45 runs. One seed/theme, fixed
initialized gear/builds and declared Trial history limit these samples; this is
not a naturally played campaign or human-validated grind.

| Node | Flat contribution per point | Maximum nominal investment effect |
| --- | --- | --- |
| `max_health` | +10 health | +100 health |
| `armor` | +1 armor | +10 armor |
| `max_resource` | +2 primary resource | +20 primary resource |
| `resource_regeneration` | +0.2 primary resource/second | +2/second |

Central node IDs/effects, budget and thresholds live in `game/paragon.py`.
Existing percentage modifiers and stat bounds still apply; these four fields
have no additional hard upper stat cap. Investment cap ten and budget twenty
bound growth. All five classes benefit, including Martial Artist whose base
regeneration is zero but whose tick reads derived Spirit regeneration. A
separate contribution tuple enters the common resolver once; growth, gear,
passive and preset recalculation preserve it. Zero contributions preserve stats.

## Commands, previews, UI and preset boundary

Build Tab now cycles Skills → Attributes → Presets → Paragon. Normal/Paragon
levels, XP/threshold or locked/MAX state, available budget, investments and nominal
effects are shown. Up/Down inspects; Enter previews then confirms one point;
Esc cancels; R previews free reset and Enter confirms. Reset preview includes
final before/after values. Current capped/no-gain and rounded gains are labeled.
The existing controls/focus/window mechanisms are retained.

Python: immutable `player.paragon`, pure `player.preview_paragon(node, quantity=1)`,
queued `player.allocate_paragon(node, quantity=1)` and `player.reset_paragon()`.
Previews use the authoritative stat resolver and existing callback snapshot reuse;
no spending, XP changes, RNG, gameplay events, saves or pending-revision changes.
Commands revalidate a living normal-cap character in town, node ID, positive integer
quantity, node cap and available points against their owning current simulation.
Rejected commands do not partially mutate. Allocation/reset persistence failure
restores allocations, final stats and exact vitals; rejected actions never enter
retry state. Success clamps current HP/resource downward only and preserves
cooldowns/effects; repeated reset/allocation cannot heal or generate resource.

Presets retain their existing payload: attributes, ALL learned ranks and ordered
four slots. Save excludes Paragon; apply preserves current level/XP/investments.
Preset, attribute and passive-skill final-stat previews include active Paragon.
Preset atomicity and vitals/cooldown/effect policies remain intact.

## Persistence

Forward migration 14 adds one character-local JSON column containing only level,
XP progress and stable node investments. Historical migrations remain unchanged.
Old saves initialize **0/0/zero investments**, preserve normal level/XP and existing
budgets/gear/rolls/currencies/history/presets/scripts, and receive no retroactive
points or interpretation of discarded normal XP. Load validates exact structural
keys, integers, thresholds, unlock and investment budget through existing corruption
handling; arbitrary invalid state is not silently reset.

Application ownership observation includes frozen Paragon state, so valid XP
remains pending after autosave failure and successful retry acknowledges the current
revision. Transactions roll back investments without replay. Repository readers
acknowledge committed timestamps after successful saves and reject stale saves or
stale live applications overwriting newer committed characters. A conflicting
writer must reopen current data; no automatic merge is invented. Five-class tests
verify character isolation, allocation saves and independent Python-reader reloads.

## Controlled five-class evidence

`tools.f3_measurements`: 15 legal initialized level-40/Paragon-20 profiles,
fixed level-37 gear/rolls, skill ranks/slots, public strategy, seed 123, tier 10,
Infernal Crypt. Zero invests nothing; durability invests 10 health + 10 armor;
resource invests 10 capacity + 10 regeneration. All sides explicitly start with
full fixture vitals; production allocation itself never refills them. These
fixtures do not prove naturally earned Paragon or human pacing.

Final stat tuples are **(health, armor, primary capacity, regen/second)**:

| Class | Zero | Durability | Resource |
| --- | --- | --- | --- |
| warrior | (773, 197, 278, 5) | (873, 207, 278, 5) | (773, 197, 298, 7) |
| ranger | (602, 152, 298, 8) | (702, 162, 298, 8) | (602, 152, 318, 10) |
| mage | (497, 140, 458, 10) | (597, 150, 458, 10) | (497, 140, 478, 12) |
| rogue | (644, 153, 288, 9) | (744, 163, 288, 9) | (644, 153, 308, 11) |
| martial_artist | (700, 176.5, 317, 0) | (800, 186.5, 317, 0) | (700, 176.5, 337, 2) |

| Class | Damage received zero → durability → resource | Observed resource decreases zero → durability → resource | Completion seconds (all profiles) |
| --- | --- | --- | --- |
| warrior | 98.9041 → 98.1561 → 98.9041 | 136.0000 → 136.0000 → 136.0000 | 135.8167 |
| ranger | 35.4645 → 35.4027 → 35.4645 | 164.0267 → 164.0267 → 163.8933 | 106.4167 |
| mage | 58.2289 → 58.0239 → 58.2289 | 214.5833 → 214.5833 → 215.1500 | 138.2167 |
| rogue | 44.3691 → 44.1210 → 44.3691 | 408.5000 → 408.5000 → 408.0167 | 111.0167 |
| martial_artist | 88.2895 → 87.5630 → 88.2895 | 153.0000 → 153.0000 → 153.0000 | 111.2167 |

All fifteen completed and survived; Potion use **zero** on all sides. Durability
modestly reduces received physical damage; resource changes leave completion and
outgoing damage unchanged in these fixtures. Observed resource decreases are
sampled net decreases, not exact cast spending (regeneration timing affects them).
No DPS improvement claim. Across these profiles p95 callbacks were **0.656–0.943 ms**
and p95 simulation updates **0.088–0.100 ms**; sequential local samples, not native
performance certification. **15 fixed zero-allocation combat dictionaries match
archived HEAD exactly**; both receipts retain full results, no golden rewrites.
Expected differences are new metadata/schema and explicitly changed post-cap XP.

## Validation and bounded retries

Final complete command:
`.venv/bin/python -m tools.run_tests --output build/validation/batch-f3/final-validation`:
**2,169 passed, zero failures/errors/skips**, eight isolated workers, every collected
case executed once. Includes **95 F3 cases**; focused checks are the fast feature
path and never represented as full. Final relevant code/UI/model changes precede
this complete run. Existing assertions and runtime/tick budgets were not weakened.

Maintained commands use `.venv/bin/python -m`:
`tools.campaigns` **25**, `tools.mobility_parity` **3**,
`tools.natural_economy_campaigns` **10**, `tools.set_economy_scenarios` **5**:
all **43** flows pass, with replay checks counted inside their maintained sets.
`tools.validate_examples` **42**, `tools.save_layouts` **23**,
`tools.build_audit` **15 replayed fixtures / 84 skills × ten ranks** pass.
`tools.catalog_audit`, `tools.check_docs`, `tools.controls_docs --check` and
`git diff --check` pass. Documentation checks cover both generated API catalogs,
42 example checks and 155 Python snippets (example checks are not another 42 flows).
Measurements add fifteen profile fixtures and one Trial sample, not maintained flows.

Initial failures and retries remain in receipts:
- First focused invocation used a nonexistent preset-test filename (zero tests,
  exit 4); corrected command passed **196** existing cases.
- New feature first run **83 pass/1 failure**: test instantiated raw PlayerAPI
  without the host's existing `observed_read` wrapper; corrected fixture.
- Expanded run **86 pass/3 failures**: bool instead of named elite and wrong
  DamageEvent positional order in fixtures; stale-live-writer case exposed missing
  repository baseline wiring. Corrected fixtures and added baseline ownership.
- Next run **81 pass/8 failures**: new-character creation wrote through a different
  repository, leaving the application baseline stale. Corrected creation to use
  its owning repository; combined feature/persistence run **123 passed**.
- Initial complete run **2,018 pass/145 failures** covered that save-wiring defect
  and historical migration fixtures. Next complete run **2,157 pass/6 failures**:
  four historical fixtures kept `paragon_json` while declaring old schema; two exact
  row comparisons needed to validate and remove the new zero-valued column before
  comparing every original field. Historical fixture shapes corrected, original
  field assertions retained. Migration retry **183 pass/1 missing-json-import
  failure**; added import. Complete retry **2,163 passed**; six additional invalid-XP,
  budget/vitals/reset-presentation cases brought final complete count to **2,169**.
- Measurement first comparison compared Python tuples to decoded JSON lists;
  normalized representation and confirmed **15/15** exact dictionaries. Measurements
  then completed. No production combat output was changed to satisfy comparison.

## Pending native acceptance and limits

Display capability checked once: **The video driver did not add any displays**.
Native/frozen acceptance is **pending**; offscreen presentation tests certify only
that tested path. Existing isolation was verified in `paths.py` and main parser:
`--user-data` / `SCRIPTFALL_USER_DATA`, with legacy scanning disabled for isolation.
On a working display launch `.venv/bin/python -m scriptfall --user-data
<fresh-isolated-directory>` and check post-cap progress/MAX, preview/confirm/cancel,
reset, presets preserving Paragon, save/quit/Continue and F4 Programming Window
focus/input isolation. Repeat separately on a compatible frozen candidate; released
artifacts were not overwritten and no desktop certification or release-risk
acceptance is claimed.

No known automated failure remains. XP curve and coefficients are provisional;
natural level-40→Paragon-20 pacing and human balance remain unverified. Defensive/
resource benefits can be unnecessary with strong gear or full resources, and
Paragon alone does not establish replayability. Recommended next separate feature:
a bounded preset export/import design that retains ownership/unlock/budget validation
and explicitly decides Paragon payload scope, excluding gear/scripts. It has not
started. Work stops at F3.
