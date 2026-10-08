# Remaining-issue repairs

2026-10-07. This follow-up starts from maintenance commit
`ebc5cae3936f15c897555f75a792ec0ba0f15be3` on
`work/repository-review-20261007`. The [original assessment](REPORT.md),
[88 individual baseline findings](FINDINGS.md) and
[first maintenance record](MAINTENANCE.md) retain their dated evidence.
This record distinguishes repaired defects from design concerns and unavailable
native verification. Source changes do not certify unseen release artifacts.

## Individual repair records

| ID | Area / observation | Repair and supporting files | Status / verification |
| --- | --- | --- | --- |
| FU-001 | Saving an unchanged character deletes/reinserts owned items, affixes, slots and auxiliary rows | `persistence/repositories.py` compares primary keys and values, retains unchanged rows and releases uniqueness before replacements inside one transaction | Repaired; SQL regression prohibits owned-row writes for unchanged state; existing rollback, ownership, slot, stash and preset tests retained |
| FU-002 | Loading affixes performs one query per owned item | One joined affix query groups rows by item, retaining contiguous-position and save validation | Repaired; 12-item load requires exactly one affix SELECT |
| FU-003 | Every ordinary save queries complete run history | A timestamp-checked committed checkpoint skips unchanged history; changed IDs are fetched in batches of at most 900; fresh repositories compare database state | Repaired SQL amplification; failed commit must not advance checkpoint; history swap/removal/update tests retained |
| FU-004 | Editor character limit disagrees with runtime byte limit for CJK source | `scripting/limits.py` supplies the shared 256 KiB UTF-8 source limit; editor insertion, replacement and save validate before mutation/write | Repaired; ASCII/CJK boundary and atomic rejection checks; externally oversized files remain repairable |
| FU-005 | 100 full-buffer undo snapshots retain unnecessary memory | `ui/editor.py` stores reversible text deltas; combined undo/redo is bounded to 100 edits and 1 MiB of retained Python string storage | Repaired; near-limit typing retains under 20 KB; large replacements, redo and selection restoration tested. This is retained string storage, not total process RSS |
| FU-006 | Runtime asset paths lack the release validator's directory containment rule | `ui/assets.py` resolves paths and rejects traversal and escaping symlinks | Repaired; both escape forms fail before decode |
| FU-007 | Inspection panels block movement but allow combat and automation to continue | `ui/app.py` freezes Inventory, Build, Forge, Settings and Pause; elapsed time is discarded and single-step is suppressed while overlays are open | Repaired; individual panel policy checks; Programming keeps its existing live/pause/step behavior |
| FU-008 | Stopping ticks alone would delay equipment/build/service operations until panel close | `Simulation.flush_management` applies permitted management commands through existing validators without advancing time; `Application.flush_management` observes and persists changes | Repaired; equip/read-back test checks unchanged tick, health, cooldown and resource; combat/world/potion/pickup/drop intentions remain tick-bound |
| FU-009 | A selected enemy has no persistent general target cue | `Presentation.select_target`, player command routing and accepted targeted cast events maintain a TARGET ring on a living visible enemy | Repaired; cue clears on disappearance, death/map reset; selection never mutates simulation or promises a successful cast |
| FU-010 | Already-resolved ranged hits animate as travelling projectiles; Fireball explosion is delayed | `ui/presentation.py` draws immediate trace/impact and starts Fireball explosion on the cast tick | Repaired; four ranged effect types show impact on their first frame. Ground hazards keep authoritative pre-damage warnings |
| FU-011 | Full-suite node IDs exceed this host's OS argument-list limit | `tools/run_tests.py` passes UTF-8 JSON shard files to workers instead of node IDs in OS argv | Repaired; exact selection of space/Unicode IDs tested; unchanged JUnit case completeness verification rejects missing, duplicated or extra results |
| FU-012 | Current guides do not describe the changed pause/size/save behavior | Update README, architecture, scripting and authoritative controls generator; regenerate repository/package controls copies | Repaired; link/anchor/snippet and generated-copy checks required. Dated baseline findings remain historical records |

Management operations remain subject to ordinary town/alive/ownership/resource
requirements; pausing does not grant otherwise unavailable operations. Combat,
world transitions, ground-item operations and potions wait for a simulation tick.
No world clock, damage, regeneration, cooldown or movement advances during the
management pass. Failed transaction domains preserve their existing rollback rules.

## Measured persistence improvement

Same Linux host, Python 3.12.14, pygame-ce 2.5.8, SQLAlchemy 2.1.1; SQLite delete
journal, synchronous=2 and foreign keys enabled. Fixtures contain 24 Rare items;
run histories contain 0/100/1,000 initialized records. Timing uses five samples
per fixture, separately from SQL/cProfile instrumentation. Both four-cycle
persisted lifecycle probes completed two exits and two failures with fresh reload.

| History records | Before median save, ms | After median save, ms |
| --- | ---: | ---: |
| 0 | 13.5031 | 4.0574 |
| 100 | 15.8286 | 5.1858 |
| 1,000 | 28.9420 | 6.5100 |

[Retained compact probe evidence](https://github.com/fastyangmh/scriptfall/blob/work/repository-review-20261007/docs/reviews/2026-10-07/FOLLOWUP_EVIDENCE.json) records all five timing
samples' aggregate statistics, SQL execution/affected-row counts, environment and
lifecycle outcomes. Raw local probe databases/profiles are ignored build outputs,
not required package inputs. The RSS helper's `ps` calls emitted host lookup
errors; its unavailable current-RSS measurements are not performance evidence.
Five samples do not establish production p99 latency, native frame responsiveness,
natural progression or maximum-capacity performance.

## Remaining concerns, individually preserved

| ID | Concern / authoritative source | Present assessment and next step |
| --- | --- | --- |
| FU-013 | Full run history grows indefinitely (`Application.runs`, `SaveState.runs`, repository load/validate) | SQL amplification is reduced, but capture/validation and initial load still retain full history. A paginated history/read model needs migration and Trial-unlock/provenance tests; no history was deleted to hide the cost |
| FU-014 | Native CJK/Zhuyin, font coverage, clipboard/focus/window routing | This host is Linux. Source/dummy-SDL tests cannot verify Cocoa IME or actual macOS fonts. Run source and frozen native acceptance independently and retain concrete observations |
| FU-015 | Frozen resources and distribution/relink provenance | Source asset containment is strengthened; no macOS build or new frozen artifact was produced here. Existing release records apply only to their stated candidates. Run packaged smoke and relink-kit verification on the actual deliverable |
| FU-016 | Unequal class skill rosters and shared four slots (`game/classes.py`, `combat/actions.py`) | Catalog audit confirms 9 active/9 passive for the first three, 9/11 for Rogue/Martial Artist, and 5/4 for the later four. This establishes choice-space asymmetry, not combat inferiority. Compare legal passive-inclusive builds, single/dense encounters and survival before changing point budgets or coefficients |
| FU-017 | Set completion variance (`game/items/sets.py`, `loot.py`) | Each class has two Sets with four pieces each; eight eligible class pieces are not an eight-piece Set requirement. Completion/duplicate-tail concerns need natural drop measurements. No unsupported pity/recipe probability or reroll economy was introduced |
| FU-018 | Late gold utility (`game/economy.py`, crafting/enhancement) | Buy, sell and enhancement sinks exist. Their existence does not prove healthy late-game utility. Measure earned gold, purchases and enhancement consumption across uncapped/capped progression before adding sinks |
| FU-019 | Endgame variety (`game/dungeon/themes.py`, monster definitions) | Four themes share two boss identities; procedural rooms, encounters, objectives and Trials add variation. Additional bosses need distinct telegraphed mechanics, assets and playtests; catalogue expansion alone would not establish replayability |
| FU-020 | Human readability and experience after UI changes | Automated target pixels and pause state are checked; target-ring legibility, visual density and comfort need visible playtest observations, including low-health and boss encounters |

These are explicitly open assessments, not assertions that all gameplay problems
are solved. The code/data discrepancies above were repaired without inventing
balance outcomes or rewriting historical evidence. Existing package/reference
mirrors, release provenance and regression cases remain necessary; no baseline
test was removed or skipped to achieve a passing result.

## Validation and failed-attempt ledger

| Attempt | Individual failure / result | Resolution |
| --- | --- | --- |
| Initial focused command | `tests/test_native_controllers.py` does not exist; pytest ran no cases (exit 4) | Corrected the requested file list; not recorded as a unit-test pass |
| Focused candidate | `test_typing_history_stores_deltas_and_restores_selection`, `test_large_replacements_bound_combined_undo_redo_storage`: test called nonexistent public `undo()` | Tests now exercise actual Ctrl+Z / Ctrl+Shift+Z input routing |
| Focused candidate | `test_resolved_hit_effect_is_at_impact_on_first_frame[arrow]`, `[fireball]`, `[cold]`, `[enemy_fire]`: probe sampled x=84 outside pygame's radius-four raster | Corrected probe to the rendered boundary x=83; the implementation's immediate-impact contract is preserved |
| Focused candidate summary | 185 passed, six failed, 11.81 seconds | Repaired test-oracle/API mistakes; each failed case remains recorded above |
| Corrected focused validation | 205 passed, 12.92 seconds (persistence/session, presentation, editor and new repairs) | No skips or weakened gameplay/runtime budgets |
| Initial full-suite launch | `OSError: [Errno 7] Argument list too long`; 4,995 collected cases, none executed | Repaired shard transport; no completeness claim for this attempt |
| Runner transport regression candidate | `test_worker_selects_exact_unicode_cases_from_file`: pytest escaped the Unicode parameter ID, so literal selection failed; six runner checks passed | The isolated regression explicitly enables literal Unicode IDs; all seven runner checks pass afterward |
| Interrupted complete candidate | Stopped after the Unicode regression failure was identified; no complete receipt | No completeness/pass claim; rerun after correcting the test fixture |
| Documentation preparation check | New follow-up and evidence links were checked before their target files existed | Files completed; corrected checker passes all 86 Markdown files, 367 snippets and 51 examples |
| Catalog diagnostics | A package-root `MONSTERS` import and then nonexistent `ClassDefinition.passive_skills` failed before producing evidence | Authoritative class `passives` and theme catalogs now supply retained evidence; neither diagnostic is a unit-test result |
| Release documentation regression | `test_release_documentation_preserves_links_and_current_notes`, `test_release_documentation_rejects_missing_link_targets`: the new local JSON evidence link had no target in the Markdown-only release documentation copy | Use the repository evidence URL, matching the existing findings-JSON policy; release documents remain self-consistent without bundling validation data |
| First completed follow-up suite | 4,996 cases executed once: 4,994 passed, two failed, zero errors/skips; 320.50s pytest execution | Both release-documentation failures are listed above; corrected 14-case documentation check passes |
| Final complete suite | **4,996 passed; zero failures/errors/skips; every collected case executed once** | 316.22s pytest execution; 319.38s runner wall time; single worker |

The complete runner verifies every collected case executes exactly once, with
zero missing/extra/duplicate results. Numeric callback budgets, command capacities,
SQLite integrity/rollback rules and historical migration tests remain enabled.

Final validation also confirms all 4,976 maintenance-baseline cases remain, with
20 added cases. All 400 Python files under src/tests/tools/scripts compile; 86
Markdown files, 367 Python snippets, both generated API references, authoritative
controls and 51 canonical/package examples pass correspondence checks. AST checks
found no unused top-level imports in the changed core modules and no exact
same-file duplicate bodies among 1,093 top-level test functions; this narrow check
does not establish that every similarly named cross-system test is redundant.
All nine classes pass a three-frame source-host launch with dummy SDL, isolated
user data and audio disabled. Dummy SDL is explicitly not native acceptance.

The automatic source-validation workflow runs the complete suite after push and
retains JUnit/collection receipts. Its published run status must be inspected
separately; no pending remote result is represented as a pass here.
