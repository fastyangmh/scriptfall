# F2: Skill rank progression and targeted Legendary powers

> Historical baseline record. Counts, outcomes and task-scope statements describe
> this report’s original run. Use [the current index](../../README.md) for present rules;
> prior results do not establish current native or gameplay acceptance.

Implemented 2026-10-02 (Asia/Taipei). HEAD was
`709d8c7f5879dadd5bc2cfacaaf62ba24ebc16f8`; actual staged, unstaged and
untracked baseline was empty. Read F1/F1.1 reports and inspected the current
catalog, SkillBook, combat preparation/refunds, power generation/hooks, presets,
JSON persistence validation, UI, API and maintained validation tools. Actual app
**0.4.0**, API **1.0**, schema **13** remain unchanged. No Git/release operation,
original user save/backup/script change or released-artifact write occurred.

## Design and authority

Reuse `SkillDefinition.at_rank`, SkillBook investment/commands, existing pure
cast preparation, preset resolution and typed Legendary MULTI_BUFF hooks.
There is no parallel progression or proc system. Stage A passed **526 focused
cases**, all **84 class skill entries × ten ranks**, exact historical rank
receipts and **15 fixed combat dictionaries** before Stage B content was added.

Learned cap is **10**, with the proposed gates/costs retained:

| Rank | Character gate | Incremental points | Paid skill cumulative / starter investment |
| --- | --- | --- | --- |
| 6 | 21 | 2 | 7 / 6 |
| 7 | 25 | 2 | 9 / 8 |
| 8 | 30 | 3 | 12 / 11 |
| 9 | 35 | 3 | 15 / 14 |
| 10 | 40 | 4 | 19 / 18 |

Skill-specific unlock levels also apply. Ranks 1–5 keep their prices and exact
resolved definitions, protected by a SHA-256 receipt captured from starting HEAD.
Earned points remain two per level including level one. Gates permit purchases;
they do not imply enough points. Reset restores the free starter build and all
actual invested points. Learning, upgrading, active-save validation and recipe
application share centralized rank eligibility and cumulative costs.

| Level | Earned, each class | Eligible rank ceiling | Four starters: cost / left | Four paid skills: cost / left |
| --- | --- | --- | --- | --- |
| 1 | 2 | 1 | 0 / 2 | 4 / insufficient |
| 10 | 20 | 5 | 16 / 4 | 20 / 0 |
| 20 | 40 | 5 | 16 / 24 | 20 / 20 |
| 21 | 42 | 6 | 24 / 18 | 28 / 14 |
| 25 | 50 | 7 | 32 / 18 | 36 / 14 |
| 30 | 60 | 8 | 44 / 16 | 48 / 12 |
| 35 | 70 | 9 | 56 / 14 | 60 / 10 |
| 40 | 80 | 10 | 72 / 8 | 76 / 4 |

These are representative eligible skills; locked rank-one default starters remain
legal. All unselected free grants stay at rank one. Additional learned investments
reduce the remainder, even when unequipped. Full catalog rank-ten investment would
cost 300/300/300/336/336 points, so 80 points no longer saturate the catalog.

Five-class initialized level-40 evidence uses the existing four-slot fixtures:

| Class / fixture | Free grants | A slot ranks | A cost / left | B slot ranks | B slot cost | B unequipped cost | B left |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Warrior / burst | 4 | 3/5/3/3 | 14 / 66 | 10/10/10/10 | 76 | 2 | 2 |
| Ranger / mobility | 4 | 3/5/3/3 | 13 / 67 | 10/10/10/10 | 75 | 2 | 3 |
| Mage / lightning | 4 | 3/5/3/3 | 13 / 67 | 10/10/10/10 | 75 | 2 | 3 |
| Rogue / poison | 6 | 3/5/3/3 | 13 / 67 | 10/10/10/10 | 75 | 2 | 3 |
| Martial Artist / flurry | 6 | 3/5/3/3 | 12 / 68 | 10/10/10/10 | 74 | 2 | 4 |

B preserves every free grant and adds an unequipped rank-two passive. Attribute
allocations are zero on both sides. These fixtures are not natural 1→40 evidence.

## Effects, compatibility and previews

For each new rank after five, original-base damage/periodic multipliers add 0.10,
duration/resource-restoration multipliers add 0.05, and cost/cooldown multipliers
subtract 0.02. At ten these are 2.0/1.75/0.75/0.75. Hit generators retain their
existing 0.05-per-rank progression, reaching 1.45. Passive coefficients increase
by half an original rank per purchase, reaching 7.5 original ranks at ten.
Discrete rank-three/five hit, chain, area and Combo milestones stop at five;
no additional milestone or targeting engine was needed. Mobility improves through
cooldown/efficiency; supportive skills improve duration/restoration/cooldown;
passives improve their existing stats/hooks. Each offered rank has an eligible
benefit, although caps/full resources can suppress it in a particular build.

High-rank Thousand Hands caps aggregate refunds at 75% of paid cost, preventing
paid multihits from becoming net resource generators. Historical rank-one–five
refund behavior is untouched. Existing stat caps, one-hit Counter consumption,
trap limits, refresh rules and victim counts remain; no global Boss/stat rebalance.

Views/UI expose maximum/current rank, next gate/cost, shared remaining budget,
upgrade rejection reason and next current-context cast cost/cooldown. Equipped
passives expose next final Stats and capped fields; conditional hooks retain
base facts and documented trigger conditions. Base, effective new-cast values
and an existing countdown stay distinct. Preview resolution spends nothing,
consumes no RNG and emits/saves nothing; internal definition/view caches remain
existing implementation details. Manual/Python commands share live authority.

Old ranks/builds/recipes retain costs and meaning. New recipes preserve all
unequipped investments and ordered slots, reject gates/budgets without downgrading,
and remain inspectable when inapplicable. Existing atomic persistence/rollback
and vitals clamping remain: no healing, cooldown restoration, currency/gear/script
switching or extra preset scope. Schema-13 JSON integers already support the
range, so no migration or historical migration edit is warranted. Independent
reader processes verify high-rank saves for all five classes. Older rank-five
executables cannot understand new high-rank data despite the unchanged schema.

## Exact new catalog

Only two powers were added. Existing power IDs, owned rolls, item eligibility,
extraction/application/library and Set compatibility mechanisms are retained.

- **`binding_cover` / Binding Cover / Ranger**: Binding Arrow lacked a specific
  group-control reward. A direct cast selecting at least two visible victims
  grants **25 armor for two seconds**, through existing MULTI_BUFF. Relevant
  projectile/status/area tags; ranks can increase control opportunities while
  magnitude stays fixed. Group targets, then spend protection or retreat.
- **`pulse_reserves` / Pulse Reserves / Mage**: Arcane Pulse lacked a power rewarding
  close-range generation risk. A direct cast selecting at least two visible victims
  grants **5 Mana regeneration/second for three seconds**. Generator/arcane/area
  tags; ranks alter opportunity/efficiency, not the fixed power magnitude. Enter
  range, then choose spending versus retreat during regeneration.

Both work at rank one. Duplicate equipped IDs contribute once; recasts refresh
one named effect, distinct modifiers add normally, and unequip uses existing
cleanup. No damage request, recursive cast or proc origin is introduced.
One-target/unrelated casts do not trigger. Existing fog-filtered selection is the
observation boundary. Future random power selection intentionally changes when
these eligible entries are present; identical new-version inputs remain
reproducible, without altered rarity probabilities or rerolling owned items.

## Controlled measurements

`tools.f2_measurements`: 16 ten-second fixtures with exact replays, fixed
level-37 gear/rolls, seed and public strategy, initialized level 40 on both sides.
A uses old ranks; B invests to ten. No scores or human balance claim.

| Fixture | Damage A → B | Resource spent A → B | Damage taken A → B |
| --- | --- | --- | --- |
| Warrior burst | 10,654.0818 → 20,195.1668 | 47.6 → 84 | 0 → 0 |
| Ranger mobility | 6,801.8256 → 11,763.7535 | 48.4 → 33 | 0 → 0 |
| Mage lightning | 24,447.0837 → 34,319.6554 | 225.944 → 193.7 | 0 → 0 |
| Rogue poison | 7,876.9481 → 9,838.8499 | 170.8 → 160 | 0 → 0 |
| Martial flurry | 5,500.1549 → 11,127.5138 | 119.7 → 121.5 | 0 → 0 |
| Warrior defensive | 3,046.0919 → 6,700.0932 | 27.2 → 36 | 26.8687 → 25.6739 |
| Martial counter | 3,370.8759 → 6,906.6252 | 27.2 → 24 | 28.8578 → 26.4216 |

All survived the same 600 ticks. High-rank Rogue generated seven/spent four Combo
and applied eight poisons; Martial flurry gained three Flow and resolved 36
multihits; lightning resolved 54 multihits. Reactive Warrior retaliated ten times;
Martial counter triggered four Counters. These isolate investments, not encounters
at all difficulties or resource-loop endurance over a full campaign.

C changes one redundant power identity while retaining existing powers on other
items and identical rolls. Binding Cover adds three activations (total 2→5) with
unchanged damage/resource spend in a harmless training group. Pulse Reserves has
zero additional activations in the existing lightning strategy: it never meets
the trigger, and damage/resource use match B. This is reported as zero gain.

Eight additional authoritative cast fixtures cover both powers at ranks 1/10
against one/two victims. Binding Cover raises armor 4→29 only with two victims,
lasting two seconds; resource costs are 12/9. Pulse Reserves raises regeneration
10→15 only with two victims for three seconds; its existing immediate generator
gains remain 12/17.4 once per cast. No-target-proc damage or extra ranks are granted.
Full measurements/logs remain in ignored `build/validation/batch-f2/`.

## Validation, retries and pending acceptance

Final complete command: `.venv/bin/python -m tools.run_tests --output
build/validation/batch-f2/final-validation`: **2,074 passed**, **zero failures,
errors or skips**, every collected case executed exactly once (isolated workers;
no fast subset represented as complete). Coverage includes 134 focused F2 cases,
historical rank receipt, boundaries, refunds, caps/purity, recipes/rollback,
five-class independent-process persistence, both new power triggers/non-triggers,
refresh/recursion and extraction/application/equip/library saves.

Maintained commands, all with `.venv/bin/python -m`:
`tools.campaigns` **25**, `tools.mobility_parity` **3**,
`tools.natural_economy_campaigns` **10**, `tools.set_economy_scenarios` **5**:
all **43** headless flows passed. `tools.validate_examples`: **42** examples.
`tools.save_layouts`: **23**. `tools.build_audit`: **15** fixtures replay exactly
and **84 × ten** ranked entries. All 15 fixed old combat dictionaries match HEAD.
`tools.check_docs`: both API catalogs, **42** example checks and **151** snippets;
`tools.controls_docs --check` and `git diff --check` pass.

Bounded initial failures: Stage A integration **414 pass/1 stale rank-six recipe
expectation**; new boundary tests **106 pass/5 malformed attribute fixtures**;
corrected combined Stage A **526 passed**. First full run **2,049 cases/19
failures**: 18 old maximum-rank message expectations and one exact SkillView
expectation; updated for the new gate/view contract. Power-save tests initially
missed forge proximity (**122 pass/2 failures**); corrected fixture position.
A purity fixture initially compared rank-one→two cooldowns, which correctly do
not improve (**124 pass/1 failure**); moved comparison to five→six. Four direct
Pulse tests supplied unsupported single targeting (**129 pass/4 failures**);
corrected to the existing around-player command. Measurement setup initially
used the wrong Equipment.equip signature; then replaced all powers, confounding
C. Corrected to change one redundant fixed item while retaining old active powers.
No runtime budgets, assertions or failing cases were removed/skipped; no loot
expected fixtures were silently regenerated. Intermediate complete runs passed
2,073, then 2,074 cases; later full checks cover final UI spacing and resolved passive-hook coefficient labels.

Display capability was checked once and failed during initialization:
**The video driver did not add any displays**. Native/frozen acceptance remains
**pending**; offscreen UI tests do not certify native interaction. Existing safe
isolation is the supported `--user-data` argument / `SCRIPTFALL_USER_DATA`.
On a working display, launch `.venv/bin/python -m scriptfall --user-data
<fresh-isolated-directory>`; inspect five→six and nine→ten gates/previews, live
learning/upgrading/reset, high-rank preset apply, both power feedback paths,
save/relaunch and F4 Programming Window typing/input isolation. Repeat on a
compatible frozen candidate separately; do not overwrite released artifacts.

No known failing automated check remains. Natural 1→40 pacing, human balance and
native/frozen interaction remain unverified. Conditional effects can cap or fail
to trigger; no optimal-rotation helpers, extra slots, currencies, classes, skills,
sets, item bases or difficulty layer were introduced. Recommended future feature
scope: a separately bounded preset export/import design retaining ownership,
unlock/budget validation and excluding gear/scripts. No next batch has started;
work stops at F2 without release or risk acceptance.
