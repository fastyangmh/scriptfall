# Scriptfall technical and gameplay assessment

> Baseline record retained. Subsequent correctness changes and current validation
> are recorded in [MAINTENANCE.md](MAINTENANCE.md); the observations below describe
> the original source review and do not claim those repairs were already present.

Reviewed 2026-10-07 (Asia/Tokyo), repository `fastyangmh/scriptfall`, source
`7631d7b5628e8110b753ca187c6543d4eafcce32`. This review and documentation cleanup
leave production gameplay, application/API/schema versions and release tags unchanged.

## Current assessment

Scriptfall has a substantial programmable ARPG foundation: shared manual/Python
simulation, deterministic procedural runs, class-specific mechanics, durable
ownership, build customization, usable service loops and reproducible validation
tools. Its source content has grown considerably beyond the early five-class
release. Integration across content, presentation, acquisition and documentation
has not kept pace consistently. The most urgent concerns are a reproduced legal
Summoner action causing a presentation failure and a natural Legendary acquisition
path that remains disabled for four classes despite catalog support.

The game should be treated as a source candidate with open defects and provisional
balance. This review does not establish a validated playable native/frozen release
or a human verdict on fun, difficulty, ergonomics or long-term replayability.

| Current authoritative source fact | Value |
| --- | --- |
| Application / API / save schema | 0.4.0 / 1.0 / 16 |
| Classes | 9 |
| Active/passive roster | Warrior/Ranger/Mage 9/9; Rogue/Martial Artist 9/11; later four 5/4 |
| Unique skills / per-class catalog entries | 126 / 130 (shared Endurance counted per class) |
| Normal level / Skill Point budget / slots | 40 / 80 / 4 shared active-passive |
| Attributes / Talents / Paragon | 39 points / 54 nodes, 6 points per class / cap 20 |
| Normal tiers / sequential Trials / themes | 10 / 15 / 4 |
| Monster definitions / bosses | 18 total / 2 |
| Equipment bases / Sets / pieces / powers | 26 / 18 / 72 / 33 catalog powers |
| Carried / character stash / presets | 30 / 60 / 3, optional exact equipment and Talent capture |
| Public-runtime examples / asset manifest entries | 51 / 150 sprite-plus-sound entries |

Definitions in `game/`, current migration registry, actual manifest and canonical
examples were inspected. Counts describe content definitions, not proven build
viability, unique art or obtainable natural powers.

## Review method and record

All 648 baseline files were inventoried and restored through the authorized GitHub
connector. Every restored byte stream matched its remote Git blob SHA; no snapshot
file mismatch was found. A local snapshot index was used for diffs because direct
private Git cloning lacked credentials; the published commit uses the actual remote
baseline parent, not the local snapshot commit.

The review covered game/content definitions, combat/effects/resources, progression,
items/services/ownership, map generation/navigation/events/objectives/mutators,
scripting/observations, persistence/host lifecycle, presentation/input/editor,
packaging/CI, and every Markdown document's inventory/links/snippets. This was
subsystem inspection plus broad existing tests, not a line-by-line proof of every
code path. Subjective concerns are labelled opportunities/hypotheses. Earlier
F27 measurements are attributed to their report and were not freshly rerun.

| Review pass | Meaningful outcomes and evidence |
| --- | --- |
| Baseline and inventory | 648 SHA-matched files; no AGENTS.md in the repository tree |
| Canonical documentation | Original 79 Markdown files pass check_docs; semantic counts/status/anchors still drift |
| Class/skill/build inspection | Nine distinct class mechanics; four-slot/passive tradeoffs; catalog-to-VFX omission |
| Combat and presentation | Real free Summon Guard accepts, creates minion, then renderer KeyError; 13 missing IDs |
| Loot/economy/progression | Four-class Legendary conversion reproduced; finite caps, Set dilution and sink limits recorded |
| Host/persistence/navigation | Abrupt-loss normal-XP fixture loses 20 XP; write/query/history costs and cleanup bounds recorded |
| Player experience | Font overflow measured; targeting, dense warnings, live-panel/focus/IME/onboarding questions retained |
| Validation | Full collection and one labelled failed-case retry; catalogs/builds/layouts/examples checked |
| Documentation cleanup | Current claims corrected; obsolete primary checklist deleted/replaced; baseline records scoped |
| Consolidation | 88 individual records with observation, concern, sources, priority, confidence, status and next step |

The detailed [finding record](FINDINGS.md) and [JSON](https://github.com/fastyangmh/scriptfall/blob/work/repository-review-20261007/docs/reviews/2026-10-07/FINDINGS.json) retain all
individual observations. Category counts are Technical: 17, Gameplay and design: 35, UI, UX and player experience: 21, Documentation and evidence: 15.
Priorities are P0: 1, P1: 5, P2: 45, P3: 37.
Status counts are open: 63, retain: 8, opportunity: 6, corrected: 11. Status corrected
means a documentation correction in this change; production defects remain open.

## Recurring technical themes

1. **Catalog support is not end-to-end support.** Class skills can commit in the
   simulation while presentation lacks their ID. A test enumerating only the
   presentation map cannot detect omitted skills (SF-001, SF-002). The same
   problem appears when a power exists but drops cannot supply it (SF-017).
2. **Mean performance and retries miss tails.** Twelve initial deadline-related
   failures passed sequentially, without establishing why. Observation/cast cost,
   scheduling and persistence work need measured attribution (SF-003–SF-007).
3. **Durable ownership is stronger than durability of every reward.** Transaction
   checks/rollback and forward-save recovery are substantial strengths. Ordinary
   sub-level XP is outside the autosave fingerprint, and history/write volume is
   less bounded than dungeon entities (SF-004–SF-010).
4. **Source tests cannot certify the native host.** Font variability already
   produces a repeatable overflow. Physical input/focus/IME and the owner-local
   frozen artifact remain independently unverified (SF-016, SF-052, SF-088 and UI/UX records).

## Recurring gameplay and design themes

- **Build diversity must be attainable and worth its opportunity cost.** Distinct
  mechanics, Talents, Sets and free respec support experimentation. Four shared
  slots, near-full rank budgets, unequal roster breadth and blocked powers can
  narrow what players actually experience (SF-017–SF-022).
- **Displayed level is not a universal power scale.** Monster tiers unlock above
  character bands, fixed bases do not grow with item level, and affix growth ends
  at 40 while drops reach 67. Clear framing and marginal upgrade comparisons are
  needed (SF-025–SF-031).
- **Finite progression needs an intentional endpoint.** Automated XP can advance
  quickly; Paragon and Trials are bounded. Two bosses and reused art make mastery,
  alternative builds and obtainable collection more important than another cap
  increase (SF-023–SF-029 and SF-045–SF-050).
- **Collection and currency are different loops.** F26 broadens identity choice
  while reducing same-Set completion probability. Fixed Potion/shop pricing and
  capped enhancement may weaken late Gold decisions. No global tuning is justified
  by one seed or one greedy policy (item/economy records).
- **Counterplay requires faithful cues.** Immediate resolved shots, a short
  category-specific Evade window, dense warnings and live menus should communicate
  what the player can still avoid and which actions remain safe (combat/UX records).

## Highest-priority improvement sequence

| Order | Concrete scope | Acceptance evidence |
| --- | --- | --- |
| 1 | Complete active-skill presentation coverage; repair legal Summoner cast failure | Every current active ID has intentional feedback; committed casts render; source/frozen starter smoke |
| 2 | Decide and implement later-class natural Legendary acquisition | Natural class/type/level drops, first extraction, library and replacement round trip; preserved deterministic stream expectations |
| 3 | Attribute callback tails and fix font-aware tooltips | Retained initial traces, isolated latency profiles with unchanged budgets; actual-font widths/wrapping across every Set |
| 4 | Specify reward durability and measure save/load amplification | XP-without-loot abrupt-loss contract; capacity/history save/load p95/p99 with transactional rollback intact |
| 5 | Conduct bounded native and first-hour human checks | Separate source/frozen observations; early Ranger, passive-inclusive builds, town overhead, objective clarity and late rewards |
| 6 | Maintain semantic docs and automatic catalog coverage | Current counts/schema/anchors checked without rewriting historical evidence |

These are suggested follow-up scopes, not fixes performed or automatic release
approval. More classes, points or random drops should follow evidence about the
existing experience.

## Newly reproduced diagnostic evidence

### Missing skill feedback

`Simulation('summoner', 123, start='town')` followed by the ordinary
`CastSkill('summon_guard')` accepts the command and produces one owned minion.
`Presentation(audio=False).update(game.snapshot())` raises `KeyError('summon_guard')`.
No combat-stat/loot tuning or native input injection is required. The missing
mapping roster was compared against every `ClassDefinition.active_skills`:

| Class | Missing SKILL_EFFECTS IDs |
| --- | --- |
| assassin | `prepared_dart` |
| barbarian | `fury_surge` |
| knight | `resolve_wave` |
| summoner | `directed_ward`, `spirit_bolt`, `spirit_ward`, `summon_guard`, `summon_spirit` |
| warrior | `pressing_advance` |
| ranger | `spacing_shot` |
| mage | `thermal_exchange` |
| rogue | `venom_throw` |
| martial_artist | `turning_sweep` |

### Acquisition, XP and layout probes

The loot probe used unmodified boss equipment tables at seed 20261007 for 1,000
independent equipment results per class, not 1,000 completed dungeons. Warrior:
242 Magic / 551 Rare / 207 Legendary. Summoner: 234/766/0; Knight: 238/762/0;
Barbarian: 235/765/0; Assassin: 227/773/0. The explicit conversion branch proves
inaccessibility; the sample illustrates it, not a statistical zero-probability claim.

The XP probe deliberately initializes a fresh temporary Application, grants 20
normal XP, ticks once, and closes only its database to model abrupt host loss.
Live XP is 20, pending_save false, reopened XP zero. Normal Application.close
would save; this probe does not claim ordinary quit loses XP.

The Set probe uses the maintained Barbarian F12 four-piece fixture and actual
`ui_font(12)`. The fourth line is 485 pixels versus 468 allowed on the selected
DejaVu Sans fallback. Linux measurements do not prove the same overflow on macOS.
Raw local diagnostic output is `build/validation/review-20261007/probes.json`.

## Validation results and limits

Environment: Linux, CPython 3.12.14, locked pygame-ce 2.5.8/SQLAlchemy 2.1.1/
pytest 9.1.1. Owner candidate targets Apple Silicon CPython 3.13.2. No native
macOS candidate build, human playthrough, external distribution or tag mutation
was performed in this review.

| Check | Result |
| --- | --- |
| Locked environment sync | PASS |
| Baseline file identity | 648/648 remote blob hashes match |
| Full `tools.run_tests --workers 2` | FAIL: 4,893 executed once; 4,879 passed, 14 failed, 0 errors/skips; 260.57s |
| One sequential retry of exactly those 14 | 12 passed, 2 failed; 64.09s; original failures retained |
| Generated API, controls and example correspondence | PASS on original baseline; final docs checks recorded below |
| All original Markdown Python snippets | 367 snippets compile; this is syntax, not behavioral correctness |
| `tools.catalog_audit` | PASS: 50 affixes and 33 powers; initialized crafting/round trip |
| `tools.build_audit` | PASS: 15 fixtures, 130 per-class skill entries × ten ranks, exact paired build replay |
| `tools.save_layouts` | PASS: 23 representative current-schema layouts |
| `tools.validate_examples` | PASS: 51 matching-class public-runtime examples |
| New diagnostic probes | Confirm renderer error, conversion, XP crash window and tooltip overflow |
| Owner native/frozen/human acceptance | NOT PERFORMED; owner-local handoff remains separate evidence |

One full-suite failure requires `git archive v0.2.0` from real historical objects,
which this contents snapshot does not have. That is an environment/provenance
limitation; no tag was fabricated and no assertion skipped. The tooltip failure
is repeatable here. Twelve other original cases pass in the labelled retry; their
cause remains unresolved. There is no all-green full-suite claim.

| Initial failed case (all preserved individually) | Initial classification | Separate sequential retry |
| --- | --- | --- |
| `tests/test_builds.py::test_public_all_classes_three_seeds_complete_infernal_crypt[7-barbarian]` | runtime execution deadline/budget | PASS |
| `tests/test_builds.py::test_public_all_classes_three_seeds_complete_infernal_crypt[123-rogue]` | runtime execution deadline/budget | PASS |
| `tests/test_builds.py::test_public_find_equip_detect_build_and_clear_higher_tier[ranger-splitting_arrows-10_crit_ranger.py]` | runtime execution deadline/budget | PASS |
| `tests/test_class_mechanics.py::test_each_strategy_clears_normal_dungeon_from_valid_build[martial_flurry]` | runtime execution deadline/budget | PASS |
| `tests/test_class_mechanics.py::test_fresh_new_class_campaign_progresses_without_benchmark_equipment[123-martial_artist]` | runtime execution deadline/budget | PASS |
| `tests/test_endgame.py::test_public_all_classes_complete_challenge_both_themes[ranger-ashen_catacombs]` | campaign outcome failure; investigate full receipt | PASS |
| `tests/test_progression.py::test_three_run_progression_campaign[7-mage]` | runtime execution deadline/budget | PASS |
| `tests/test_builds.py::test_public_all_classes_three_seeds_complete_infernal_crypt[7-knight]` | runtime execution deadline/budget | PASS |
| `tests/test_builds.py::test_public_find_equip_detect_build_and_clear_higher_tier[warrior-whirlwind_echo-09_whirlwind_build.py]` | runtime execution deadline/budget | PASS |
| `tests/test_class_mechanics.py::test_new_classes_complete_abyss_trial_with_shared_rules[infernal_crypt-rogue]` | campaign outcome failure; investigate full receipt | PASS |
| `tests/test_economy.py::test_real_v02_saves_schema5_and_schema6_migrate_without_item_changes` | historical v0.2.0 Git tag unavailable in connector snapshot | FAIL |
| `tests/test_f12_sets.py::test_dedicated_tooltips_show_class_thresholds_and_fit_existing_detail_area[barbarian]` | Set tooltip width exceeds 468px | FAIL |
| `tests/test_progression.py::test_three_run_progression_campaign[123-warrior]` | runtime execution deadline/budget | PASS |
| `tests/test_progression.py::test_public_campaign_save_reload_and_continue[ranger]` | runtime execution deadline/budget | PASS |

Original XML/logs, collection completeness and retry diagnostics are local ignored
validation outputs, not rewritten historical receipts. Final docs/link/syntax/diff
checks are listed in the [documentation audit](DOCUMENTATION_AUDIT.md).

## Documentation disposition

Current README, roadmap, release notes, architecture, art/scripting/gameplay and
tool guides were corrected against the inspected source. Old feature/stabilization
reports now explicitly describe their historical baseline. The active obsolete
v0.1 primary playtest checklist was deleted and replaced by a current
[nine-class playtest guide](PLAYTEST.md). Dated release findings, human clipboard
results, legal notices and required provenance retain investigative value and
were preserved. The [per-file audit](DOCUMENTATION_AUDIT.md) records coverage and
limits; it does not certify unseen binary receipts or perfect prose semantics.

## Complete finding index

Each row maps to one full record in [FINDINGS.md](FINDINGS.md) and one JSON object.
Minor concerns, hypothesis boundaries and useful invariants are preserved.

| ID | Category | Area/system | Priority | Status |
| --- | --- | --- | --- | --- |
| SF-001 | Technical | Accepted skill presentation | P0 | open |
| SF-002 | Technical | Presentation coverage oracle | P1 | open |
| SF-003 | Technical | Callback execution reliability | P1 | open |
| SF-004 | Technical | Normal XP durability | P2 | open |
| SF-005 | Technical | Save write amplification | P2 | open |
| SF-006 | Technical | Save read query shape | P2 | open |
| SF-007 | Technical | Long-lived history cost | P2 | open |
| SF-008 | Technical | Transactional ownership safety | P3 | retain |
| SF-009 | Technical | Save upgrades/recovery | P3 | retain |
| SF-010 | Technical | Determinism and observation boundaries | P3 | retain |
| SF-011 | Technical | Trusted Python execution model | P2 | open |
| SF-012 | Technical | Editor memory ceiling | P3 | open |
| SF-013 | Technical | Navigation bounds and retries | P3 | retain |
| SF-014 | Technical | CI coverage | P2 | open |
| SF-015 | Technical | Manifest asset paths | P3 | open |
| SF-016 | Technical | Artifact verification boundary | P1 | open |
| SF-017 | Gameplay and design | Natural Legendary acquisition | P1 | open |
| SF-018 | Gameplay and design | Class content asymmetry | P2 | open |
| SF-019 | Gameplay and design | Class identity foundation | P3 | opportunity |
| SF-020 | Gameplay and design | Four-slot passive opportunity cost | P2 | open |
| SF-021 | Gameplay and design | Skill budget specialization | P3 | opportunity |
| SF-022 | Gameplay and design | High-rank reward shape | P3 | open |
| SF-023 | Gameplay and design | Natural leveling evidence | P2 | open |
| SF-024 | Gameplay and design | Early Ranger risk | P2 | open |
| SF-025 | Gameplay and design | Tier access jumps | P2 | open |
| SF-026 | Gameplay and design | Late XP acceleration | P2 | open |
| SF-027 | Gameplay and design | Talent choice structure | P3 | opportunity |
| SF-028 | Gameplay and design | Attribute allocation tradeoffs | P2 | open |
| SF-029 | Gameplay and design | Paragon finish line | P2 | open |
| SF-030 | Gameplay and design | Equipment-level power ceiling | P2 | open |
| SF-031 | Gameplay and design | Enhancement value | P2 | open |
| SF-032 | Gameplay and design | Set collection dilution | P2 | open |
| SF-033 | Gameplay and design | Set duplicate handling | P2 | open |
| SF-034 | Gameplay and design | Set versus Legendary constraints | P3 | opportunity |
| SF-035 | Gameplay and design | Class-neutral gear identity | P3 | open |
| SF-036 | Gameplay and design | Potion economy | P2 | open |
| SF-037 | Gameplay and design | Currency sinks | P2 | open |
| SF-038 | Gameplay and design | Town stock breadth | P3 | open |
| SF-039 | Gameplay and design | Failure and escape incentives | P2 | open |
| SF-040 | Gameplay and design | Training strengths and limits | P3 | retain |
| SF-041 | Gameplay and design | Ordinary hit timing | P2 | open |
| SF-042 | Gameplay and design | Evade defense categories | P2 | open |
| SF-043 | Gameplay and design | Elemental defense asymmetry | P3 | open |
| SF-044 | Gameplay and design | Damage-over-time refresh policy | P3 | open |
| SF-045 | Gameplay and design | Boss and theme breadth | P2 | open |
| SF-046 | Gameplay and design | Objective variety and payoff | P3 | open |
| SF-047 | Gameplay and design | Trial structure | P2 | open |
| SF-048 | Gameplay and design | Mutator reward identity | P3 | open |
| SF-049 | Gameplay and design | Optional event decisions | P3 | opportunity |
| SF-050 | Gameplay and design | Exploration topology constraints | P3 | open |
| SF-051 | Gameplay and design | Finite replay loop | P2 | open |
| SF-052 | UI, UX and player experience | Font-dependent Set tooltip overflow | P2 | open |
| SF-053 | UI, UX and player experience | Fixed logical layout readability | P2 | open |
| SF-054 | UI, UX and player experience | Shared Build panel complexity | P2 | open |
| SF-055 | UI, UX and player experience | Skill result previews | P3 | retain |
| SF-056 | UI, UX and player experience | Target selection feedback | P2 | open |
| SF-057 | UI, UX and player experience | Combat label congestion | P2 | open |
| SF-058 | UI, UX and player experience | Loot filter/pickup distinction | P3 | open |
| SF-059 | UI, UX and player experience | Inventory/stash workflow | P2 | open |
| SF-060 | UI, UX and player experience | Bulk actions and protection | P3 | opportunity |
| SF-061 | UI, UX and player experience | Preset equipment identity | P3 | open |
| SF-062 | UI, UX and player experience | Live panels versus combat | P2 | open |
| SF-063 | UI, UX and player experience | Keyboard remapping coverage | P3 | open |
| SF-064 | UI, UX and player experience | Controller support | P3 | open |
| SF-065 | UI, UX and player experience | Programming focus and dirty state | P3 | retain |
| SF-066 | UI, UX and player experience | Unicode/IME/font coverage | P2 | open |
| SF-067 | UI, UX and player experience | Programming onboarding | P2 | open |
| SF-068 | UI, UX and player experience | Example quality boundary | P3 | retain |
| SF-069 | UI, UX and player experience | Generic skill sound cues | P3 | open |
| SF-070 | UI, UX and player experience | Placeholder art differentiation | P3 | open |
| SF-071 | UI, UX and player experience | Accessibility controls | P3 | open |
| SF-072 | UI, UX and player experience | Run feedback and learning | P3 | open |
| SF-073 | Documentation and evidence | README catalog drift | P2 | corrected |
| SF-074 | Documentation and evidence | Preset documentation drift | P2 | corrected |
| SF-075 | Documentation and evidence | Release/roadmap stale current state | P2 | corrected |
| SF-076 | Documentation and evidence | Candidate status contradiction | P2 | corrected |
| SF-077 | Documentation and evidence | Architecture roster and owner module | P2 | corrected |
| SF-078 | Documentation and evidence | Current gameplay guide remnants | P2 | corrected |
| SF-079 | Documentation and evidence | Broken event section anchor | P3 | corrected |
| SF-080 | Documentation and evidence | Semantic checker gaps | P2 | open |
| SF-081 | Documentation and evidence | Historical evidence scope | P3 | corrected |
| SF-082 | Documentation and evidence | Obsolete human QA checklist | P3 | corrected |
| SF-083 | Documentation and evidence | Validation tool documentation | P3 | corrected |
| SF-084 | Documentation and evidence | Graphics guide scope | P3 | corrected |
| SF-085 | Documentation and evidence | Prior natural-campaign evidence | P2 | open |
| SF-086 | Documentation and evidence | Complete suite result accounting | P2 | open |
| SF-087 | Documentation and evidence | Licensing and distribution evidence | P2 | open |
| SF-088 | Technical | Native Set acceptance catalog drift | P1 | open |
