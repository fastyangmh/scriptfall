# v0.2 Phase 5 — human playtest preparation and balance validation

**Automated preparation complete. Human playtesting pending. Phase 5 is not complete. v0.2 RC has not started.** Development version `0.2.0.dev0`, API 1.0, save schema 6. Feature scope is frozen. The user confirmed no human feedback is available. No human session is invented and no v0.2 RC is started.

## 1–3. Testers, classes and builds

Actual human testers: **0**. Experience levels: unavailable. Human-tested classes/builds: **none**. All five classes and three archetypes per class are covered by the existing fifteen deterministic fixtures, separately attributed as automation. [Tester checklist](PLAYTEST_CHECKLIST.md), [human intake and coverage](HUMAN_PLAYTEST_REPORT.md), [fixture balance report](BALANCE_REPORT.md).

## 4–7. Feedback, severity, changes and deferred requests

No human feedback or human-reported issue exists yet at any severity. This is not a claim that no Blocker exists. Only the three empty movement Rank 2 cooldown steps have been corrected; all fifteen fresh dummy records match the Phase 4 baseline exactly. The smallest confirmed usability correction is documentation: F6 opens Skills/Build with game focus and pauses/resumes automation with editor focus. Gameplay otherwise remains unchanged.

Issue severity: three formerly **Medium** engineering findings (empty Rank 2 Dash, Teleport and Shadowstep) **resolved before human playtest**; one **Low** documentation defect (conflicting F6 instructions) corrected; no human issues reported at Blocker, High, Medium or Low. Balance outlier investigations remain open findings, not accepted defects.

Every future accepted combat adjustment requires a problem statement, controlled before measurement, smallest reasonable adjustment, after measurement and focused regression coverage. The reporting tool never optimizes coefficients or assigns subjective scores/tier rankings.

Retained requests, not implemented:

- **v0.3:** equipment sets, gold, upgrade materials and equipment enhancement.
- **v0.4:** higher character/item/monster caps, more monster types/density, higher difficulty and higher dungeon/endgame caps.

No new classes, skills/passives for variety, themes, economy or cap expansion is introduced. No feedback has been rejected; there is none to adjudicate.

## 8–13. Slots, ranks, passives, identity, strategies and editor

Four-slot fixture mixes include 4/0, 3/1 and 2/2 active/passive. Existing regressions exercise all five ratios including ordinary attack at 0/4; player evaluation of the restriction is pending. The slot count stays four.

Rank 1–5 and selected 3/5 milestones have existing regression coverage. Fixture-equipped ranks are 3/5; subjective progression significance, low-level starvation and upgrade choices need human sessions. The full definition audit covers 84 class-skill entries across five ranks and now records distinct cooldowns for all adjacent ranks of the three corrected mobility skills; exact rank evidence (generated evidence removed; see reproduction commands). All three known pre-playtest Medium rank gaps are resolved; see the correction evidence below. Character fixtures are level 20 with item-level-37 gear, not level-37 characters.

No passive appears in all three fixtures of its class. Fixture selection is not a human pick rate. Zero activation counters for continuous effects do not mean uselessness. Absent catalog passives and selection frequencies are recorded in the balance report; controlled removal comparisons are still required before tuning.

Class identity needs human judgment, especially Rogue versus Ranger and Martial Artist versus Warrior. Mechanic counters verify Combo, Flow, Counter, traps, burns and retaliation in declared contexts; finite deterministic runs do not prove every build or exploit safe.

The fifteen public strategies use different setup, status, generator/spender, positioning and threat conditions, while sharing navigation/loot. Human strategy diversity and API/event sufficiency remain pending. No strategy helper, new API or fog-unsafe state is added.

Native automation exercises two windows, focus isolation, clipboard, editing while gameplay continues, Save/Reload, error repair, close/reopen and retained runtime. Sustained physical-keyboard comfort, true multi-monitor use and subjective editor usefulness remain pending. No editor redesign is made.

## Resolved before human playtest — empty movement Rank 2 steps

The three known pre-playtest Medium findings are resolved. Before the change, final resolution through the Legendary preparation and class-mechanic preparation paths produced identical Rank 1/2 definitions: Dash cooldown 4s, cost 10, range/distance 70; Teleport 5s, cost 15, range/distance 80; Shadowstep 5s, cost 10, range/distance 70. The generic damage/duration factors multiply zero-valued fields, movement distance/range are unscaled, and default cost/cooldown factors are 1 at both ranks. No movement power or passive adds a Rank 2 difference.

Only the three skill-specific cooldown tables change from `(1, 1, .95, .9, .85)` to `(1, .975, .95, .9, .85)`. Existing stat modifiers continue to apply as `ranked cooldown × (1 − CDR) / attack speed`.

| Skill | Rank 1 | Rank 2 before → after | Rank 3 | Rank 4 | Rank 5 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Dash | 4s | 4s → **3.9s** | 3.8s | 3.6s | 3.4s |
| Teleport | 5s | 5s → **4.875s** | 4.75s | 4.5s | 4.25s |
| Shadowstep | 5s | 5s → **4.875s** | 4.75s | 4.5s | 4.25s |

Ranks 3–5 retain their complete prior behavior; these three skills had no additional Rank 3/5 mechanic milestones. Costs, geometry, range, travel distance, class mechanics, Legendary behavior and all other skills are unchanged. Every adjacent rank now has a factual cooldown improvement.

Build-panel current facts and next-rank preview, equipped/public API SkillView and simulation use the same ranked definition. The existing HUD displays actual remaining cooldown (rounded to tenths); no separate skill-hover tooltip exists in this build. No new UI or API surface is introduced. Current rank data (generated evidence removed; see reproduction commands) and the report generator reflect the correction.

[15 new focused regressions](../../../tests/test_mobility_ranks.py) cover all three skills: paid Rank 2, panel/API/preview agreement, final cooldown after CDR/attack-speed modifiers, exact resource charging, cooldown/resource rejection atomicity, deterministic replay, manual/Python command parity, unchanged Rank 3–5 values and wall rejection at ranks 2/3/5. The relevant rank/build-panel/movement/scripting/class tests pass: **649 passed** (log (generated evidence removed; see reproduction commands)).

The new movement-specific headless checks pass **3/3**, each repeated exactly and compared with manual controls: Ranger Dash, Mage Teleport, Rogue Shadowstep, Rank 2, 1,200 ticks per execution, repeated successful casts on real terrain with bounded resources (facts (generated evidence removed; see reproduction commands)). The prior 25/25 campaign result remains retained evidence; those 25 scenarios were not rerun in this correction session.

Source Cocoa and rebuilt packaged Cocoa both pass **3/3 affected classes** with isolated saves. The focused controller opens the build panel through native F6, renders Rank 2/next-rank facts, casts through native slot-key input with native pointer aiming, casts through public Python after cooldown expiry, checks movement/resources, then confirms persisted rank/slot reload. Packaged runs remove checkout environment variables and use foreign temporary working directories.

| Class | Source Cocoa | Packaged Cocoa |
| --- | --- | --- |
| Ranger | facts (generated evidence removed; see reproduction commands) | facts (generated evidence removed; see reproduction commands) |
| Mage | facts (generated evidence removed; see reproduction commands) | facts (generated evidence removed; see reproduction commands) |
| Rogue | facts (generated evidence removed; see reproduction commands) | facts (generated evidence removed; see reproduction commands) |

Native reruns used desktop access because the sandbox could not access a display. An initial broader editor harness stopped at select-all before gameplay (attempt log (generated evidence removed; see reproduction commands)); the focused movement smoke subsequently passed without weakening gameplay assertions. Earlier five-class editor acceptance remains historical coverage, not a new rerun.

A rebuild was chosen because the frozen app must contain the corrected Python skill definitions; the older app cannot serve as the corrected tester candidate. Development version remains **`0.2.0.dev0`**, API 1.0, schema 6, macOS arm64. Current app: `dist/Scriptfall-macOS-phase5-rank-fix/Scriptfall.app`. Tester archive: `dist/Scriptfall-macOS-phase5-rank-fix/Scriptfall-0.2.0.dev0-phase5-rank-fix-macOS.zip` (SHA-256 `2b1713578a6d1e28bf480097de53c4ac7d9365263d5960e10fcfe7833a808701`). `codesign --verify --deep --strict` passes. Build log (generated evidence removed; see reproduction commands). This is a human Phase 5 candidate, not RC1. Human testing has not yet occurred.

Correction validation commands:

```sh
.venv/bin/python -m pytest -q tests/test_mobility_ranks.py tests/test_skill_builds.py tests/test_phase2.py tests/test_phase4.py tests/test_builds.py tests/test_scripting.py
.venv/bin/python -m tools.phase5_rank_validation
.venv/bin/python -m tools.phase5_rank_headless
.venv/bin/python -m tools.run_phase5_rank_cocoa
PYINSTALLER_CONFIG_DIR=/private/tmp/scriptfall-phase5-rank-pyinstaller .venv/bin/python tools/build_release.py --platform macos --output-dir dist/Scriptfall-macOS-phase5-rank-fix
.venv/bin/python -m tools.run_phase5_rank_cocoa --executable dist/Scriptfall-macOS-phase5-rank-fix/Scriptfall.app/Contents/MacOS/Scriptfall
```

Current complete pytest: **1,206 passed**, no failures or skips, all test files covered exactly once in isolated groups: **275 + 134 + 172 + 625**. Wall time **683.37s**. Exact commands and coverage manifest (generated evidence removed; see reproduction commands). All prior 1,191 tests pass; the correction adds 15 focused regressions. Historical validation in the next section describes the pre-correction candidate.

## 14–17. Validation evidence (prior preparation)

Consolidated validation record (generated evidence removed; see reproduction commands).

Full pytest: **1,191 passed**, no failures or skips. All existing test files are covered exactly once: **275 + 134 + 172 + 610**, two groups at a time with isolated temporary directories. Wall time: **683.96 seconds**. Exact commands and coverage manifest (generated evidence removed; see reproduction commands).

Headless: **25/25 passed**, all clear with zero deaths and no script errors: fifteen normal fixtures, five fresh three-run campaigns and five selected Trial 1 builds. Every non-wall-time result matches Phase 4 exactly (excluding the old optional replay flag). Fresh campaign evidence (generated evidence removed; see reproduction commands). The fifteen dummy fixtures separately pass observed/unobserved exact replay and Phase 4 equality.

Source Cocoa: **all five classes passed** with isolated temporary saves. The unchanged Phase 4 controller covers current skills/build panel, detached editor, native manual/public Python combat and persisted ranks/slots. Evidence:

| Class | Source Cocoa | Packaged Cocoa |
| --- | --- | --- |
| Warrior | facts (generated evidence removed; see reproduction commands) | facts (generated evidence removed; see reproduction commands) |
| Ranger | facts (generated evidence removed; see reproduction commands) | facts (generated evidence removed; see reproduction commands) |
| Mage | facts (generated evidence removed; see reproduction commands) | facts (generated evidence removed; see reproduction commands) |
| Rogue | facts (generated evidence removed; see reproduction commands) | facts (generated evidence removed; see reproduction commands) |
| Martial Artist | facts (generated evidence removed; see reproduction commands) | facts (generated evidence removed; see reproduction commands) |

Packaged: final candidate rebuilt at `dist/Scriptfall-macOS-phase5/Scriptfall.app`; **all five classes passed** from foreign temporary working directories with checkout environment removed. `codesign --verify --deep --strict` passed. The final documentation refresh is included. One combined final run completed Warrior/Ranger then failed at native application activation before Mage gameplay. Isolated Mage/Rogue/Martial Artist follow-ups passed; follow-up log (generated evidence removed; see reproduction commands). No gameplay assertion was relaxed. These automated results are not human Finder/keyboard acceptance, notarization or Windows/Linux acceptance.

Commands:

```sh
.venv/bin/python -m tools.phase5_balance --campaigns
.venv/bin/python tools/run_phase3_acceptance.py \
  --controller tools/native_phase4_controller.py --phase phase5
PYINSTALLER_CONFIG_DIR=/private/tmp/scriptfall-phase5-pyinstaller \
  .venv/bin/python tools/build_release.py --platform macos \
  --output-dir dist/Scriptfall-macOS-phase5
.venv/bin/python tools/run_phase3_acceptance.py \
  --controller tools/native_phase4_controller.py --phase phase5 --label packaged \
  --executable dist/Scriptfall-macOS-phase5/Scriptfall.app/Contents/MacOS/Scriptfall
```

## Performance and difficulty boundaries

Offline observation records dummy resource min/max, empty resource ticks, event emission/retention, peak statuses/traps and local wall time without changing simulation state. Every sampled resource value is bounded and every observed replay equals the unobserved replay. These ten-second measurements do not establish sustained headless/UI/VFX performance or infinite-loop freedom. No optimization is made without a demonstrated regression.

Early fresh three-run, equipped high-normal and representative Trial 1 automated coverage is retained. Human mid-progression builds, danger readability, normal difficulty, density/downtime/group/elite frequency and gear relevance remain untested. Normal progression remains the priority; no Trial 10 tuning occurs.

## 18–19. Remaining work and RC recommendation

Phase 5 completion checklist:

- [ ] Human sessions conducted; all five classes receive feedback.
- [ ] Multiple human archetypes tested, with recorded build/gear/tier facts.
- [ ] Four-slot, points/ranks and passive value feedback collected.
- [ ] Detached editor and factual API/event feedback collected.
- [ ] Reported Blockers resolved and major combat/resource exploits investigated.
- [ ] Outliers investigated in matched human contexts; accepted fixes have before/after/regression evidence.
- [x] Current full pytest passes (1,206 tests).
- [x] Prior 25/25 headless campaigns retained; current focused movement scenarios pass 3/3 with replay/manual parity.
- [x] Prior five-class source Cocoa retained; current affected-class Rank 2 source Cocoa passes 3/3.
- [x] Corrected packaged candidate rebuilt and passes affected-class Rank 2 Cocoa 3/3 and signature verification; earlier five-class packaged evidence retained.

**Recommendation: continue human playtesting; do not declare Phase 5 complete or recommend a v0.2 RC yet.** Use the prepared checklist and record findings in the human report. Once feedback arrives, prioritize Blocker/High evidence and conservative corrections. RC work requires a separate decision and does not begin automatically.
