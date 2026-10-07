# Scriptfall Stabilization Batch C3

> Historical baseline record. Counts, outcomes and task-scope statements describe
> this report’s original run. Use [the current index](../../README.md) for present rules;
> prior results do not establish current native or gameplay acceptance.

Late-game item value/cost alignment is complete in source/domain coverage.
Prospective enhancement pricing now stops at each base/rarity's last definition
threshold. Item power, generation, stored levels, sale and salvage remain unchanged.
Native/frozen interaction and human economy playtesting remain pending.

## Baseline and source identity

Started 2026-10-02 (Asia/Taipei), HEAD
`f57e2b7ef8336f7fd2ab04b76dadfeabea56a8c6`, with **21 staged paths and no unstaged
changes**. This includes C1/C2 work absent from HEAD. Ignored
`build/validation/batch-c3/start-identity.json` records actual working-file hashes,
status and index hash; `start-index.patch`/`start-working.patch` preserve the diffs.
The index is unchanged. Application **0.4.0**, persistence schema **11**, public
API **1.0** are verified from `version`, `persistence.migrations` and
`scriptfall.api_version`. No Git/release/version mutation occurred.

C1/C2 reports and current economy/progression/Set/scripting/UI rules were read.
C2's 1,610-test, 20-fixture, 42-example and maintained-run receipts were reused;
no complete starting release gate was repeated. Boss tuning remains closed for
this batch. Original saves/backups/scripts were never opened for mutation;
all databases were generated in temporary directories. Raw receipts stay in
the ignored C3 output tree, alongside retained C1/C2 evidence.

## Historical findings and category audit

All supplied mechanical hypotheses reproduce in current code: base modifiers
are independent of item level; ordinary tiers finish at 20, eight advanced
definitions at 40; reachable dungeon items extend to 67; old enhancement prices
continued increasing; enhancement changes only original base modifiers. Copper
Ring pairs match, but the conclusion also follows from all type-specific eligible
definitions, tier ranges/weights, family exclusions and Legendary candidates.

`tools.item_value_measurements` audits **80 base/rarity categories**, **240 paired
ordinary items** and **60 Set pairs** (all twenty pieces), seeds **7/42/123**.
It compares semantic modifiers/affixes/powers/membership separately from IDs and
metadata, preserving identical generator inputs. Eligible distributions at 40/67
match for every category; Common distributions already match at 1/67. This is
definition evidence plus selected samples, not a statistical claim from one ring.
Generation itself is untouched. Boundary tests cover every actual affix tier.

| Category / actual bases | Boundaries and attainable power | Enhancement / pricing ceiling | Sale / salvage | Reachable item levels |
| --- | --- | --- | --- | --- |
| Common / all twenty | Fixed base at 1; zero affixes | Base × (1 + .1N), cap +5 / 1 | 2 × stored level / 1 Scrap | Dungeon envelope 1–67; training 1–12; three Merchant bases 1 |
| Magic/Rare weapons / Iron Sword, Battle Axe, Short/Long Bow, Oak Staff, Apprentice Wand | Applicable ordinary tiers 1/10/20, advanced 10/20/30/40; 1–2 / 3–4 affixes | Base only / 40 | 4/8 × level / 2 Scrap; Rare adds 1 Dust | Dungeon 1–67; training 1–12 |
| Magic/Rare offhand/armor / Wooden Shield, Arcane Focus, three Helmets, three Chests, two Gloves, two Boots | Type-restricted tiers as above; fixed original bases, including Gloves' percentage | Base only / 40 | Same Magic/Rare rules | Dungeon 1–67; training 1–12 |
| Magic/Rare accessories / Copper Ring, Silver Amulet | Same thresholds, accessory restrictions; fixed +5 HP/resource bases | Base only / 40 | Same Magic/Rare rules | Dungeon 1–67; training 1–12 |
| Legendary / all bases | Four affixes; type/class-filtered powers start at 1 or 10; same tier limits | Base only; power unchanged / 40 | 16 × level / 2 Dust + 1 Essence; power extraction | Dungeon 1–67; training 1–12; replacements inherit level |
| Five Sets / twenty defined pieces | Rare affixes, fixed membership, class-conditioned 2/4-piece bonuses; no level-scaled Set powers | Base only; bonuses unchanged / 40 | Rare sale/salvage | Configured dungeon drops 1–67; no Merchant/default training Set drops |

All base generation requirements are 1. Equipment has no character-level or
base class restriction. Set bonuses require their class, and Legendary generation
can filter by class; these are distinct from an equip requirement. Normal sources
reach 1–51 (items 1–52); Trial source envelopes reach 36–66 (items 35–67).
Original elites/Bosses/chests use the upper source endpoint, Trials add 2N,
promoted monsters retain placement level, and items roll ±1 with minimum 1.
Tier bands have gaps. Loot profiles separately select rarity/count/drop/Set odds.
No new source or Set crafting recipe exists; Legendary application to Sets rejects.

Source level, stored item level, attainable distribution, exact selected rolls,
equip eligibility and enhancement level are separate. Higher stored level need
not improve power; it still affects sale value. Public comparison uses actual
character-stat calculations, including equipment/Set context, without scores.

## Measurements and selected policy

The audit classifies the extra plateau price growth as an **economic policy
inconsistency**, not a quote-versus-charge formula bug. The historical formula
was documented, but no inspected current rule supported a deliberate extra sink
for mechanically equivalent categories. Finite affix/base progression is an
implemented limit, not itself a defect. Generic late-game balance/pacing remains
a provisional product question. Larger power redesigns are deferred.

Before implementation the selected policy was communicated: preserve item power
and cap only the level-derived cost factor at the full category's last definition
threshold. The resolver considers base minimum, all applicable affix tiers and,
for Legendary gear, every type-eligible power threshold, including replacement
eligibility across classes. It does not score rolls or inspect owner/build.
Currently Common caps at 1; every other category caps at 40. The implementation
derives these separately, and a synthetic future-content test proves a later
weapon tier/power raises only applicable category ceilings. A level-40 ceiling
means the last five-level price-band increase is at 36.

| Rarity | Old total at L40 / L67 | New total at L40 / L67 | New L67 +1 / +2 / +3 / +4 / +5 step Gold |
| --- | --- | --- | --- |
| Common | 1,200 / 2,100 | 150 / 150 | 10 / 20 / 30 / 40 / 50 |
| Magic | 2,400 / 4,200 | 2,400 / 2,400 | 160 / 320 / 480 / 640 / 800 |
| Rare / Set | 3,600 / 6,300 | 3,600 / 3,600 | 240 / 480 / 720 / 960 / 1,200 |
| Legendary | 4,800 / 8,400 | 4,800 / 4,800 | 320 / 640 / 960 / 1,280 / 1,600 |

Scrap steps remain **2/4/6/8/10**, Dust **0/0/0/1/2**; cumulative **30/3**.
Gold is `10 × target step × rarity multiplier × five-level pricing band`.
This changes Common prices above level 5 as well as noncommon prices above 40;
it is a category rule, not a blanket percentage cut. Lower noncommon pricing
bands retain their exact values. No refund or retroactive charge occurs.

110 representative enhancement traces cover five real bases × four rarities ×
five levels (1/10/20/40/67), plus each Set's first piece at 40/67, seed 42.
Every trace retains original/enhanced bases, complete final item/character stats,
unchanged rolls/membership/power, all five step costs and cumulative totals.
Before/after power/checkpoint/sale/salvage/material dictionaries match exactly;
**40 traces** have changed prospective Gold totals (`measurement-comparison.json`).

| Base contribution | +0 | +1 | +3 | +5 | Actual +0→+5 character stat in single-item level-1 Warrior fixture |
| --- | --- | --- | --- | --- | --- |
| Iron Sword AP | 8 | 8.8 | 10.4 | 12 | AP 23→27 |
| Plate Chest armor | 12 | 13.2 | 15.6 | 18 | Armor 22→28 |
| Leather Gloves attack-speed percent | 3% | 3.3% | 3.9% | 4.5% | Attack speed 1.03→1.045 |
| Copper Ring max HP | 5 | 5.5 | 6.5 | 7.5 | Max HP 105→107.5 |
| Silver Amulet max resource | 5 | 5.5 | 6.5 | 7.5 | Max resource 65→67.5 |

These are legal equipment fixtures with starter skills and no invented DPS
projection. Rolled contributions stay unchanged; the 50% increase to a base
contribution is not a 50% total-stat/DPS increase. Gloves add 1.5 percentage points
to their contribution, approximately 1.46% to this particular total attack speed.
Conditional powers/Sets and stat caps retain their ordinary character semantics.
Combat/dummy probes are unnecessary for a price-only power-preserving change.

## Changes, saves and transaction/economy evidence

Production changes: `game/enhancement.py` adds the cached pure definition ceiling
and uses it in the existing cost resolver; `ui/enhance.py` labels next-step Gold
and unchanged affix/Set/power state. Domain spending and Python inspection already
consume this resolver, so no duplicate quote/formula/API field was introduced.
Public API catalog and both generated references clarify pure step semantics.
Current Economy/Progression/Scripting/tool documentation separates new rules
from retained historical prices. Added one measurement tool and 152 C3 contract
cases; extended an existing numeric guardrail to level 67. The maintained
progression service runner has exact new price/balance expectations.

Saved IDs/levels/base and affix rolls/rarity/+N/Set/power/ownership/builds/balances
are preserved. No migration, load reroll, enhancement buff or historical refund
exists. A generated level-67 +3 Rare save round-trips logically unchanged and gets
the same next-step quote as newly owned equivalent gear. Save rejection restores
its exact logical state. Preview tests retain RNG/events/commands/state and prove
no persistence invocation; action consumes precisely the quoted resources once.
Existing save-failure rollback, pending autosave retry, B2 history/lifecycle and
custom-script/migration contracts remain in the complete suite.

Existing and new checks exercise buy→sell, buy→enhance→sell, acquire→enhance→salvage,
reroll→enhance, Legendary replacement/extraction, all Sets, stale/repeated/invalid
requests, resource overflow and failed saves/retries. Merchant level-1 buy/sell
remains 30/2: buying/enhancing/selling loses 38 Gold and 2 Scrap for a +1 Common.
Enhancement never increases sale/salvage; every checked step has positive Gold
and Scrap costs. A Set +5 uses 3,600 Gold/30 Scrap/3 Dust and salvage returns
2 Scrap/1 Dust; no repeatable net loop is added. Legendary extraction consumes
the item and does not duplicate rewards; Set power application still rejects.

Natural sample: five classes, one seed-123 earned-reward enhancement/Potion flow
and one Merchant flow per class (**10 flows**, initialized legal level-20 gear,
tier 1). Collected Gold is **102–104**, Scrap **10**, Dust **3**; selected Common
weapon totals are 150 Gold, Rogue's level-3 Rare weapon 450. This is .68–.693
of a full Common cost or .231 of the Rogue Rare cost, with only one-third of
full Scrap funding; each flow completes its single enhancement and reload.
The 22 maintained density fixtures include **five Trial-15** fixed +5 gear
samples: income **6,580–6,910 Gold**, **46–47 Scrap/22 Dust**, equivalent to
1.828–1.919 Rare or 1.371–1.440 Legendary full Gold costs under C3. Previous
level-67 ratios were 1.044–1.097 / .783–.823. These initialized scripted runs
are bounded income/cost relationships, not natural funding or human pacing.

## Determinism and validation

All twenty fixed build/Set combat dictionaries match C2/C1 exactly, with no
golden regeneration (`compare_gameplay.py`, `gameplay-final.json`). Natural
five-class and integrated Set receipts match C2 exactly. All fifteen progression
campaign dictionaries match except host wall time; all 22 density gameplay
dictionaries match except wall time/update/callback timing. The five progression
service flows deliberately retain **1,350 more Gold** after enhancing a level-52
Rare: total 4,950→3,600, after sale 5,466→6,816, after Potion/reload 5,451→6,801.
This is an intended economy difference; it is not “all gameplay unchanged.”

Exact runner invocations and copied outputs are retained in `run_maintained.py`,
`run_maintained_retry.py`, and their `results.json` receipts. All run with fresh
temporary data/output roots and the original runtime budgets:

- `.venv/bin/python -m tools.item_value_measurements --output build/validation/batch-c3/before.json`
  and `after.json`: 80 categories / 240 ordinary pairs / 60 Set pairs / 110 traces.
- Initial focused item/economy/crafting/Set tests: **370 passed in 1.65s**.
  Final item/progression focused tests: **192 passed in 0.72s**.
- Maintained modules: `natural_economy_campaigns` (10 flows),
  `set_economy_scenarios` (five plus exact replay), `economy_scenarios`
  (three plus exact replay), `enhancement_scenarios` (three plus exact replay),
  `economy_soak` (five persisted runs), `progression_scenarios`
  (15 campaigns/five services), `density_scenarios --output build/validation/density.json`
  (22), `validate_examples` (**42**, 600 ticks each): final exit codes all zero.
- Initial progression runner completed 15 campaigns, then failed on the old
  5,050-Gold post-enhancement assertion. Corrected explicit expected balances
  for the selected pricing policy; retained failed receipt; one retry passes.
- Initial full `.venv/bin/python -m pytest -q`: **1,758 passed / 4 failed in
  104.51s**. Four historical uncapped-price assertions at levels 42/47/52/57
  were updated to exact 240 × step, retaining all other guards and the historical
  formula in a comment; the test now also covers 67 and exact 3,600 total.
- Final complete command, after all code/test/tool changes:
  `.venv/bin/python -m pytest -q --junitxml=build/validation/batch-c3/final-full.xml`:
  **1,763 passed in 102.86s**, zero failures/errors/skips. Two full attempts total;
  the first four failures and final passing receipt are retained separately.
  Collection/JUnit IDs match exactly once. Collection rises **1,610→1,763**:
  152 new C3 cases and one added existing-guardrail parameter. No removed/skipped
  coverage, widened deadlines or weakened transaction/combat assertions.
- An identity probe initially imported nonexistent `API_VERSION` from `api`;
  corrected to authoritative `scriptfall.api_version` (1.0). This was a probe
  import error, not an application/test failure.
- `.venv/bin/python -m tools.check_docs`,
  `.venv/bin/python -m tools.controls_docs --check` and `git diff --check` pass;
  generated references, snippets, examples and local links remain consistent.

The complete suite is `.venv/bin/python -m pytest -q`, including long campaigns;
there is no documented fast/full exclusion split. Reused C2 encounter/mobility/
Boss-specific receipts cover unchanged behavior; full current tests and maintained
economy/progression/density runs cover C3. Historical Ranger/Mage deadline causes
remain unresolved; successful fixed runs do not prove those causes repaired.

## Native/frozen status and combined acceptance

Verified `UserPaths.resolve` and existing `--user-data` isolation. One fresh
temporary-data source launch used the real `.venv/bin/python -m scriptfall
--user-data <temporary directory> --no-audio --frames 1`; it failed before
interaction with **The video driver did not add any displays**. No same-environment
retry, released-artifact overwrite or frozen certification occurred.

Combined source/separate-frozen-candidate acceptance remains:

1. With isolated data, inspect/compare low/high-level equipment; verify original
   versus enhanced bases, unchanged rolls/powers/Sets, next-step costs and cap.
2. Enhance successfully; exercise insufficient resources, invalid/stale items
   and +5 feedback; quit and Continue in a fresh process, preserving gear/balances.
3. Smoke C1 Potion readiness/effective-skill/death facts, C2 Boss warnings and
   B2 town/dungeon/save transitions; verify Programming Window focus and dirty
   script Save/Discard/Cancel. Repeat affected paths in a separate frozen candidate.

No new source defect remains confirmed by these checks. Native text/readability,
focus and packaging interactions remain unverified; sidebar truncation and
historical runtime deadline diagnosis remain inherited concerns. Whether finite
gear progression, faster high-level funding or strong builds bypassing Boss
specials meet intended human pacing is a product/playtesting question. New base
scaling, affix tiers, Set/Legendary buffs, enhancement caps/currencies and broader
itemization are deferred decisions, not C3 work.

A/B/C stabilization can move to **combined engineering acceptance**, subject to
the pending native/frozen checklist; it cannot yet claim release-ready UI,
packaged certification or human-validated balance. C3 stops here.
