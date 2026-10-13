# Scriptfall review — 2026-10-13

## Result and evidence boundary

This follow-up starts from `main` commit
`ab941e19e8fdeea3d73e53b1c266a89bc57c8f33`. It identifies two additional P2
correctness defects: accepted mobility skills stop short under a slow, and an
equipped passive can show a stale next-rank stat preview after modifier sources
change. Both are repaired in shared game logic, with behavioral regressions and
matching player documentation. There are no deferred implementation items among
these two confirmed findings.

The prior review's four repairs are already part of the baseline; they are not
claimed as new work. Its campaign, performance and rendering measurements remain
[historical evidence at that revision](https://github.com/fastyangmh/scriptfall/blob/ab941e19e8fdeea3d73e53b1c266a89bc57c8f33/docs/REVIEW.md),
not measurements repeated in this pass. This document replaces the maintained
review rather than accumulating duplicate feature reports.

The evidence here is targeted source inspection and real execution of the full
existing test suite in GitHub Actions. A complete local checkout and native
macOS session were not available. Full-suite success is not certification of
subjective fun, native input/audio quality, every possible build, or all best
practices. Findings require a reproducible behavioral failure; cosmetic wording
changes and unsupported balance adjustments do not qualify.

Retained contracts include nine classes, four shared active/passive slots,
arrow-key manual movement, shared manual/Python command validation, immutable
observations, fixed simulation ticks, seeded random streams, existing saves and
player scripts. This change does not alter application/API/schema versions,
dependencies, workflows, content caps, damage coefficients or monster statistics.

## Confirmed findings and before/after results

| ID | Priority | Before | Repair and outcome |
| --- | --- | --- | --- |
| SF-05 | P2 | A valid immediate mobility cast consumes resources/cooldown but stops short when slowed. | Use the existing explicit-distance collision sweep, independent of ordinary walking speed. Eight affected skills retain their intended displacement and slow effects remain active. |
| SF-06 | P2 | Identical current derived stats hide changed modifier sources from the passive-preview cache; the next-rank value can be wrong. | Include immutable stat-resolver inputs in the key for equipped, upgradable passives. The new preview agrees with an actual rank upgrade without changing points or vitals during inspection. |

### SF-05 — Keep accepted mobility displacement independent of walking slows

`Simulation._prepare_skill_movement()` validates the requested destination, then
previously converted displacement to a synthetic walking duration using base
speed. `Simulation._move()` subsequently multiplied that duration by the active
slow. This applied a walking-speed multiplier to an already-accepted immediate
skill displacement.

In an actual town simulation, the player starts at `(184, 136)` and a visible
dummy is at `(216, 136)`. With a 50% slow, a position cast previously stopped at
`(200, 136)` instead of `(216, 136)`. An enemy-targeted approach previously stopped
at `(194, 136)` instead of `(204, 136)`, the established 12-unit standoff.

The position skills are Dash, Reposition, Teleport and Measured Step. The target
skills are Charge, Pressing Advance, Shadowstep and Dash Strike. The repair
passes the validated displacement to `_move(..., distance_limit=distance)` with
zero walking time, reusing the mechanism already used by universal Evade.

This is not a direct coordinate assignment, a cleanse, or a new movement engine.
Existing collision sweeps, range checks, closed-door checks, discovered-floor
requirements and target standoff remain. Ordinary walking remains slowed. Skill
costs, cooldowns and post-cast passive hooks are unchanged. No new random draws
or independent UI/Python movement rules are introduced.

`tests/test_review8_mobility.py` adds 17 cases: eight skills with and without a
slow, plus a normal-walking control. The position-cast cases check resource
spending, cooldown, unchanged RNG, event aim/position and retained slow. The
target-cast cases check approach position, cooldown and event identity. Existing
`tests/test_review3_gameplay.py` continues to cover Python/manual targeting and
blocked/undiscovered placement rejection. The new tests produce eight failures
and nine passes before the repair, and all 17 pass afterward.

### SF-06 — Invalidate passive previews when their input composition changes

`SkillBook._view()` caches detached skill views. Its shared context included
current derived stats, but the equipped-passive next-rank calculation also uses
base stats, primary stat and every modifier source. Equal output values do not
imply equal inputs to a hypothetical rank upgrade.

The regression fixture uses rank-one Iron Skin, zero base armor and its +3 armor
passive. A separate +3 flat armor source gives current armor 6 and next-rank armor
9. Replacing that source with +100% armor leaves current armor at 6, but upgrading
Iron Skin now produces armor 12. The old cache incorrectly retained the preview
of 9. This is an isolated legal stat-resolver fixture, not a claim that a specific
100% armor item is naturally obtainable.

The cache key now retains immutable base/primary values and intrinsic, level,
equipment, effect, allocation and Paragon modifier tuples for equipped passives
below maximum rank. It does not disable caching or invalidate all active views
on every frame. Each skill still owns one cached entry; previously returned
views remain detached.

`tests/test_review8_previews.py` exercises equal-current-stat changes through five
source setters: intrinsic, equipment, level, allocation and Paragon. Each checks
that the refreshed preview equals an actual upgrade, earlier views stay unchanged,
and inspection does not spend points or change health/resource. A sixth control
checks repeated immutable view reuse and bounded cache size. Before the repair,
the five source-change cases fail and the cache control passes; all six pass
afterward.

## Requested-area coverage

The matrix distinguishes inspected logic and automated regression coverage from
human/native acceptance. No row is a claim that every source line or content
combination received a new independent review.

| Area | Evidence in this pass | Conclusion / boundary |
| --- | --- | --- |
| UI/UX, all interface families | Inspected shared skill readiness and game-information output. Full-suite coverage includes Character workspace/host, panel navigation, controls, economy and Programming tests. | SF-06 corrects the authoritative data consumed by skill inspection rather than hiding the issue with UI wording. No fresh native tour of every screen or visual redesign is claimed. |
| Input and operating logic | Traced command dispatch, explicit position versus target selection, movement preparation and collision integration; reran existing manual/Python and geometry regressions. | SF-05 fixes a supported movement action. Arrow movement, focus ownership and command authority are unchanged. Native keyboard/IME/clipboard and multi-monitor behavior remain outside this run. |
| Gameplay and combat mechanics | Inspected shared cast preparation, resource spending, cooldowns, effects, damage recording, visibility and class-mechanic interaction boundaries. | Repairs are confined to displacement and preview correctness; they do not invent a separate manual or scripted combat path. |
| Classes, active/passive skills and build diversity | Inspected the nine-class catalog, ranked skills, passive modifiers, Combo/Flow, Mark, Guard/Berserk and summon-related paths. | SF-05 affects eight skills across six classes; SF-06 affects the general passive preview mechanism. No arbitrary class buffs, slot expansion or skill-count increases. |
| Monsters, bosses, strength and telegraphs | Reviewed attack/target eligibility and effect integration, with existing monster, elite, visibility and combat-feedback tests included in the full run. | Movement remains collision-constrained. No new natural-play difficulty or equal-strength claim across all builds. Existing numbers and warning rules remain unchanged. |
| Dungeons, endgame and progression | Inspected XP/Paragon and challenge-view integration; existing dungeon, objective, event and endgame tests execute. | Level 40, normal tier 10, Trial 15 and Paragon 20 remain intentional finite scope. The previous nine-class campaigns and high-Trial density scenarios were not rerun separately. |
| Art, appearance, animation, audio and hit feel | Reviewed event-based feedback/audio handling and retained the audio-resilience and combat-feedback regressions. | No new sprite/gallery inspection, speaker/headphone listening, subjective hit-feel or native frame-latency acceptance. Those cannot be inferred from headless tests. |
| Persistence and compatibility | Reviewed relevant equipment/stat/build ownership and transaction boundaries; the existing persistence and migration regressions execute in the full suite. | No schema or durable-data change; no save rewrite or compatibility shim added. This is not testing with the user's real save files. |
| Architecture and performance | Checked shared simulation authority, immutable snapshots and cache inputs; retained existing runtime and determinism tests. | Reuse the collision helper and stat resolver. Cache cardinality remains bounded. No new native FPS, memory-profile or campaign-throughput measurement. |
| Code/tests and redundancy | Compared the exact production diff and ran genuine failing-before regressions without weakening old assertions or changing CI/deadlines. | Two production files change. No additional demonstrated dead-code/duplicate-guide defect is asserted. Deliberate packaged references, examples and manifest keys are retained. |
| Documentation | Updated `docs/gameplay/SKILL_SYSTEM.md` for both actual behaviors; retained generated-reference, controls and example consistency gates. | The guide distinguishes walking from skill displacement and explains source-sensitive passive previews. This report records current evidence instead of duplicating the old audit. |

## Validation record

| Revision / workflow | Cases | Passed | Failed | Errors / skips |
| --- | ---: | ---: | ---: | ---: |
| Baseline `ab941e19`, existing receipt | 6,732 | 6,732 | 0 | 0 / 0 |
| Tests on old production `864dfb1a`, [run 38338914813](https://github.com/fastyangmh/scriptfall/actions/runs/38338914813) | 6,755 | 6,742 | 13 | 0 / 0 |
| Repaired source `e6c2a1d8`, [run 38339436366](https://github.com/fastyangmh/scriptfall/actions/runs/38339436366) | 6,755 | 6,755 | 0 | 0 / 0 |

The repaired source/test commit is
`e6c2a1d822c4f4b0ed3f100efc8f14bf9fd91352`. The before and after runs use the
same 23 added cases. Their artifact IDs are `11786077685` and `11786787462`.
Downloaded artifact SHA-256 values were verified as:

- Before: `cee5c75aaca9bda637d634655a24936cbb92f8d62adf4c4e25e7f2f39d80d60a`.
- After: `54696d3ec6676ea818509aad374981afac8a7e2b28c35f05e31b34ff416d4470`.

The after receipt records 518.92 seconds including collection/accounting and
source identity `4e5fa8e3fe91f864a5eb5796e1019db7ec00732b2b041890c4a91ca213df569f`.

The red run used the old production implementation plus the same 23 new cases.
Its 13 failures are exactly eight mobility endpoint assertions and five
next-rank preview assertions; there are no fixture/import errors. The other ten
new cases are passing controls. The unchanged original 6,732 cases also pass in
that run. The candidate fixes do not mark failures as expected, add skips, alter
seeds, increase deadlines or change the workflow.

Both complete receipts verify that every collected case executed exactly once
and maintained source contents were unchanged during execution. `full.xml` is
the aggregate result; worker XML must not be counted again. Runtime duration is
CI-host test execution evidence, not a player-facing performance benchmark.

The existing workflow also checks documentation, generated controls and packaged
examples using the locked environment. The source/test commit is followed only
by the current guide and this report; the final candidate workflow checks that
combined tree before the main branch update. Its SHA and result are available in
Source validation for the final commit.

Reproduce from a repository checkout using the existing environment and runner:

```sh
uv sync --locked --extra dev --extra build --python 3.12
uv run --no-sync python tools/check_docs.py
uv run --no-sync python -m tools.controls_docs --check
uv run --no-sync python -m tools.sync_examples --check
uv run --no-sync python tools/run_tests.py --workers 1 --output build/validation/review
```

The full-suite acceptance boundary is no failures, errors or skips, exact case
accounting, and stable maintained sources. No release/tag, native package build,
notarization or release publication is included.

## Changed-file responsibility

| File | Purpose |
| --- | --- |
| `src/scriptfall/game/simulation.py` | Repair the single shared mobility execution boundary. |
| `src/scriptfall/game/combat/actions.py` | Extend only the relevant passive-preview cache identity. |
| `tests/test_review8_mobility.py` | Seventeen mobility/ordinary-walking regression and control cases. |
| `tests/test_review8_previews.py` | Six source-composition/cache correctness cases. |
| `docs/gameplay/SKILL_SYSTEM.md` | Document the implemented movement and preview contracts. |
| `docs/REVIEW.md` | Current findings, evidence, before/after results and limitations. |

Both confirmed defects are closed by implementation and regression coverage, not
by changing descriptions to excuse old behavior. No new confirmed defect is
listed as an unresolved implementation item. Broader native and human acceptance
remains explicitly unverified rather than being reported as passed.
