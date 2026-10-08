# Individual repository review findings

> Baseline record retained. Subsequent correctness changes and current validation
> are recorded in [MAINTENANCE.md](MAINTENANCE.md); the observations below describe
> the original source review and do not claim those repairs were already present.

Baseline `7631d7b5628e8110b753ca187c6543d4eafcce32`; 2026-10-07. All 88 findings are retained, including minor opportunities and positive invariants.

Priorities: P0 = legal-action host failure; P1 = unavailable core loop or acceptance/reliability blocker; P2 = material weakness or investigation; P3 = minor opportunity or invariant to retain. Confidence and status are separate: a design hypothesis is not a proven defect, and only documentation items marked corrected were changed.

[Assessment and validation](REPORT.md) · [Structured record](https://github.com/fastyangmh/scriptfall/blob/work/repository-review-20261007/docs/reviews/2026-10-07/FINDINGS.json) · [Documentation audit](DOCUMENTATION_AUDIT.md)

## Technical

### SF-001: Accepted skill presentation

**P0 · reproduced · open**

**Observation:** A real free Summon Guard command succeeds in town and creates one minion; Presentation.update then raises KeyError: summon_guard. Thirteen active IDs lack SKILL_EFFECTS entries.

**Issue or opportunity:** Normal rendered play can fail after a legal action; source-only combat campaigns miss this boundary.

**Evidence:** [src/scriptfall/ui/presentation.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/ui/presentation.py) (`Presentation._skill`); [src/scriptfall/ui/app.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/ui/app.py) (`main`); [src/scriptfall/game/simulation.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/simulation.py) (`_cast`).

**Suggested next step:** Supply deliberate feedback for the complete current active roster, then test committed casts through snapshot/presentation/world drawing; verify source and frozen Summoner onboarding.

### SF-002: Presentation coverage oracle

**P1 · code-observed · open**

**Observation:** test_all_skill_feedback_from_facts_not_collision parametrizes tuple(SKILL_EFFECTS), rather than the authoritative class active catalogs.

**Issue or opportunity:** An omitted mapping also omits its test, so an apparently complete presentation test cannot catch catalog expansion.

**Evidence:** [tests/test_presentation.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/tests/test_presentation.py) (`test_all_skill_feedback_from_facts_not_collision`); [src/scriptfall/game/classes.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/classes.py) (`ClassDefinition.active_skills`).

**Suggested next step:** Derive required skill IDs from classes; distinguish deliberate no-effect policies from missing mappings and require every active to resolve.

### SF-003: Callback execution reliability

**P1 · measured; cause unresolved · open**

**Observation:** The two-worker full run failed 12 campaign checks with callback ExecutionLimit/deadline symptoms. The same 12 passed in one labelled sequential retry, using unchanged 0.1s/20,000-line budgets.

**Issue or opportunity:** Automation reliability depends on tail latency; retry success does not distinguish scheduling, observation preparation, policy work or a production defect.

**Evidence:** [src/scriptfall/scripting/runtime.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/scripting/runtime.py) (`execution_budget`); [src/scriptfall/game/simulation.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/simulation.py) (`snapshot`); [tools/observation_profile.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/tools/observation_profile.py); [tests/test_progression.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/tests/test_progression.py).

**Suggested next step:** Preserve initial callback/tick/trace diagnostics; profile sequential tails and script versus engine cost under representative load. Do not increase budgets or declare the issue fixed.

### SF-004: Normal XP durability

**P2 · reproduced in declared abrupt-loss fixture · open**

**Observation:** Granting 20 normal XP to a fresh character, then Application.tick, leaves pending_save false. Closing only the database to simulate abrupt host loss and reopening restores XP 0.

**Issue or opportunity:** The autosave fingerprint tracks level and ownership, not ordinary sub-level XP. Normal quit saves it, but a host crash before another tracked change can lose recent XP.

**Evidence:** [src/scriptfall/application.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/application.py) (`_ownership/tick/capture`); [src/scriptfall/game/simulation.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/simulation.py) (`grant_xp`).

**Suggested next step:** Define the intended crash-loss window; include normal XP in dirty tracking with a bounded save cadence, and test a reward without loot/level-up.

### SF-005: Save write amplification

**P2 · code-observed; impact needs profiling · open**

**Observation:** SaveRepository.save deletes/recreates owned items, affixes, slots, presets, materials and library rows. Run rows are already compared incrementally.

**Issue or opportunity:** Frequent pickups/Paragon rewards can rewrite unrelated ownership and preference data on the simulation thread. Bounded inventory helps but does not establish frame-time safety.

**Evidence:** [src/scriptfall/persistence/repositories.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/persistence/repositories.py) (`save/_save_runs`); [src/scriptfall/application.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/application.py) (`tick`); [tools/session_save_profile.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/tools/session_save_profile.py).

**Suggested next step:** Measure saves with full 30/60/equipped ownership and long history; consider incremental writes after preserving transaction/rollback semantics.

### SF-006: Save read query shape

**P2 · code-observed · open**

**Observation:** SaveRepository.load issues a separate ordered affix query for each owned item.

**Issue or opportunity:** Loading full inventory/stash scales in queries with item count; a small default fixture can hide this startup cost.

**Evidence:** [src/scriptfall/persistence/repositories.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/persistence/repositories.py) (`load`).

**Suggested next step:** Profile cold/Continue load at capacity and batch affix reads if the measured cost warrants it.

### SF-007: Long-lived history cost

**P2 · code-observed · open**

**Observation:** Application keeps run history in a list and captures its full tuple; _save_runs loads and compares the complete saved run population on saves.

**Issue or opportunity:** History grows beyond the bounded current dungeon/event roster. Existing 0/100/1,000-row probes do not establish arbitrarily long-session behavior.

**Evidence:** [src/scriptfall/application.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/application.py) (`runs/capture`); [src/scriptfall/persistence/repositories.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/persistence/repositories.py) (`_save_runs`); [tools/session_save_profile.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/tools/session_save_profile.py).

**Suggested next step:** Measure multi-session saves/load with larger histories and choose explicit retention/pagination without losing unlock prerequisites.

### SF-008: Transactional ownership safety

**P3 · code-observed and existing checks passed · retain**

**Observation:** Services validate funds, capacity, sequence, ownership and town proximity; domains roll back state when required persistence fails. Presets plan equipment transfers before mutation.

**Issue or opportunity:** This is a strong foundation that future economy and preset changes must preserve, including vitals and transient tokens.

**Evidence:** [src/scriptfall/game/economy.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/economy.py) (`Economy.execute`); [src/scriptfall/game/item_safety.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/item_safety.py); [src/scriptfall/game/preset_equipment.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/preset_equipment.py); [tests/test_session_save.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/tests/test_session_save.py).

**Suggested next step:** Retain atomic failure coverage and independent-reader checks when optimizing writes or expanding services.

### SF-009: Save upgrades/recovery

**P3 · code-observed and layout audit passed · retain**

**Observation:** Current schema is 16. Database preflight uses read-only integrity/ownership checks and a SQLite backup before forward migration; corrupt/unsupported data enters recovery.

**Issue or opportunity:** Current-layout checks support safety, but an actual historical-writer path requires its real Git tag and objects.

**Evidence:** [src/scriptfall/persistence/database.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/persistence/database.py) (`preflight`); [src/scriptfall/persistence/migrations.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/persistence/migrations.py); [tools/save_layouts.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/tools/save_layouts.py).

**Suggested next step:** Preserve historical migrations and real-writer fixture provenance; repeat native upgrade acceptance on isolated copies.

### SF-010: Determinism and observation boundaries

**P3 · code-observed and build audit passed · retain**

**Observation:** Manual and Python actions share a command queue and simulation clock; snapshots/events are detached; separate streams own geometry, loot, currency and optional content. Fifteen build fixtures replayed exactly.

**Issue or opportunity:** Rendering changes and future content must not mutate gameplay or consume its RNG. Passing these fixtures is not a whole-game replay proof.

**Evidence:** [src/scriptfall/game/commands.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/commands.py); [src/scriptfall/game/events.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/events.py); [src/scriptfall/game/simulation.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/simulation.py); [tools/build_audit.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/tools/build_audit.py).

**Suggested next step:** Keep exact replay fixtures across boundaries and expand them for newly added catalog/presentation combinations.

### SF-011: Trusted Python execution model

**P2 · code-observed · open**

**Observation:** The scripting runtime runs ordinary local Python and explicitly states that it is not a security sandbox. POSIX wall timers depend on main-thread signal availability; line tracing remains elsewhere.

**Issue or opportunity:** Budget limits do not isolate arbitrary filesystem/network/native-extension work. Blocking-call behavior differs on unsupported platforms or with an existing interval timer.

**Evidence:** [src/scriptfall/scripting/runtime.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/scripting/runtime.py) (`execution_budget/reload`); [SCRIPTING.md](../../../SCRIPTING.md).

**Suggested next step:** Keep trusted-code language visible when loading examples or shared scripts; investigate process isolation only if untrusted execution or broader platform support becomes a product goal.

### SF-012: Editor memory ceiling

**P3 · code-observed; peak not measured · open**

**Observation:** The editor permits a 262,144-character buffer and keeps up to 100 full-text undo states. Runtime file checks use 262,144 bytes.

**Issue or opportunity:** Large Unicode buffers can exceed the runtime byte cap before the editor character cap; full snapshots can make undo memory substantial.

**Evidence:** [src/scriptfall/ui/editor.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/ui/editor.py) (`insert/save`); [src/scriptfall/scripting/runtime.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/scripting/runtime.py) (`reload`).

**Suggested next step:** Align byte/character limit messaging and measure peak undo memory; consider bounded byte storage or edit deltas if large scripts are intended.

### SF-013: Navigation bounds and retries

**P3 · code-observed · retain**

**Observation:** Navigator caches one route per entity, uses weak map/world identities, clears across runs, and retries identical failures after 0.25 simulation seconds. Exploration caches are bounded.

**Issue or opportunity:** These safeguards address stale routes and retained worlds; failed-search responsiveness and wall-clock tails still need actual play observation.

**Evidence:** [src/scriptfall/game/dungeon/navigation.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/dungeon/navigation.py) (`Navigator.advance/exploration_goal`); [tests/test_f15_navigation.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/tests/test_f15_navigation.py).

**Suggested next step:** Keep cleanup/invalidation cases and measure dense melee/minion navigation without changing fog or deterministic ordering.

### SF-014: CI coverage

**P2 · code-observed · open**

**Observation:** The only workflow is manually dispatched macOS candidate packaging and runs release/persistence tests, docs and controls checks.

**Issue or opportunity:** Ordinary pushes/PRs have no automatic full regression or catalog-to-presentation gate; current critical omissions can survive source work.

**Evidence:** [.github/workflows/release.yml](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/.github/workflows/release.yml).

**Suggested next step:** Add a separately scoped source CI gate for docs/resources, catalog coverage and suitable tests; preserve macOS candidate acceptance as a distinct step.

### SF-015: Manifest asset paths

**P3 · code-observed · open**

**Observation:** The release validator confines resolved asset paths to the asset directory; runtime Assets.path checks existence but does not itself resolve/contain the path.

**Issue or opportunity:** Bundled trusted manifests are validated, while manually altered source manifests receive a weaker runtime boundary. This is not an observed exploit.

**Evidence:** [src/scriptfall/ui/assets.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/ui/assets.py) (`Assets.path`); [tools/build_release.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/tools/build_release.py).

**Suggested next step:** If custom/imported manifests become supported, share path-containment validation at the runtime boundary.

### SF-016: Artifact verification boundary

**P1 · unverified external evidence · open**

**Observation:** The acceptance handoff names an owner-local macOS candidate, signing and result receipts. Those artifacts are absent from this connector checkout.

**Issue or opportunity:** Static source checks cannot establish native launch, correct current packaging, physical keyboard/focus, signing or owner acceptance.

**Evidence:** [docs/releases/v0.4.0/STABILIZATION_ACCEPTANCE.md](../../releases/v0.4.0/STABILIZATION_ACCEPTANCE.md); [tools/build_release.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/tools/build_release.py); [src/scriptfall/ui/programming_window.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/ui/programming_window.py).

**Suggested next step:** Inspect the exact candidate and its source identity on the owner desktop, then run the separate source/frozen matrix; retain unperformed observations as UNTESTED.

### SF-088: Native Set acceptance catalog drift

**P1 · code-observed; native execution unavailable · open**

**Observation:** The shared native/frozen controller asserts len(EQUIPMENT_SETS) == 9 on every update; the current authoritative catalog has 18. Headless scenarios enumerate the catalog instead.

**Issue or opportunity:** Current native acceptance cannot advance past this assertion on Cocoa even before gameplay checks; historical passes cannot certify the F26 catalog.

**Evidence:** [tools/native_set_economy_controller.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/tools/native_set_economy_controller.py) (`update`); [tools/set_economy_cocoa.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/tools/set_economy_cocoa.py); [tools/set_economy_packaged.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/tools/set_economy_packaged.py); [tools/set_economy_scenarios.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/tools/set_economy_scenarios.py) (`main`); [src/scriptfall/game/items/sets.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/items/sets.py).

**Suggested next step:** Replace the stale count with an authoritative current-catalog contract and verify the exact source/frozen candidates; retain historical receipts and native focus validation.

## Gameplay and design

### SF-017: Natural Legendary acquisition

**P1 · reproduced and code-observed · open**

**Observation:** All four later classes have two dedicated catalog powers, but roll_loot converts every Legendary roll for them to Rare. In 1,000 seeded boss-equipment results per class, each had zero Legendary; Warrior had 207.

**Issue or opportunity:** Fresh Summoner/Knight/Barbarian/Assassin characters cannot acquire their first Legendary, extract its power or enter the defined power-crafting loop through normal drops.

**Evidence:** [src/scriptfall/game/items/loot.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/items/loot.py) (`roll_loot`); [src/scriptfall/game/items/powers.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/items/powers.py) (`LEGENDARY_POWERS`); [src/scriptfall/game/crafting.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/crafting.py); [docs/releases/v0.4.0/FEATURE_F27_REPORT.md](../../releases/v0.4.0/FEATURE_F27_REPORT.md).

**Suggested next step:** Make an explicit acquisition decision and test natural class/type/level eligibility, library extraction and replacement. Do not infer availability from initialized catalog fixtures.

### SF-018: Class content asymmetry

**P2 · catalog-observed · open**

**Observation:** Established classes have nine actives; later cores five. Passive counts are nine/eleven versus four. Starter grants also differ four/six/two.

**Issue or opportunity:** Different roster breadth means different rotation and four-slot opportunity space; nine classes are not nine equally developed play experiences.

**Evidence:** [src/scriptfall/game/classes.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/classes.py); [src/scriptfall/game/skills.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/skills.py); [docs/gameplay/SKILL_SYSTEM.md](../../gameplay/SKILL_SYSTEM.md).

**Suggested next step:** Compare viable rotations and meaningful choices per class rather than equalizing raw counts; expand only where a specific role or build lacks options.

### SF-019: Class identity foundation

**P3 · code-observed · opportunity**

**Observation:** Combo/poison, Flow/counter, finite summons/orders, frontal Guard/Sanctuary, Fury/Berserk and prepared Mark have distinct state and trigger rules.

**Issue or opportunity:** Class-neutral equipment and generic basic attacks can obscure that identity before mechanics/skills are taught.

**Evidence:** [src/scriptfall/game/combat/mechanics.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/combat/mechanics.py); [src/scriptfall/game/minions.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/minions.py); [src/scriptfall/game/combat/assassin.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/combat/assassin.py); [src/scriptfall/game/combat/barbarian.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/combat/barbarian.py).

**Suggested next step:** Retain mechanic distinctions and give each class a short visible first-fight teaching sequence; validate that players can explain its resource and payoff.

### SF-020: Four-slot passive opportunity cost

**P2 · rule-observed; balance hypothesis · open**

**Observation:** Actives and passives share exactly four slots, while ordinary attack remains available separately.

**Issue or opportunity:** A passive competes with an entire active capability; catalog breadth does not prove passive-inclusive builds are attractive. Late focused four-active recipes leave little slot variety.

**Evidence:** [src/scriptfall/game/combat/actions.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/combat/actions.py) (`SkillBook`); [docs/gameplay/PROGRESSION.md](../../gameplay/PROGRESSION.md); [docs/releases/v0.4.0/FEATURE_F27_REPORT.md](../../releases/v0.4.0/FEATURE_F27_REPORT.md).

**Suggested next step:** Measure comparable 4-active, 3+1 and 2+2 builds for clear time, survival, resource and input effort before changing slot rules.

### SF-021: Skill budget specialization

**P3 · formula-observed · opportunity**

**Observation:** At level 40, 80 points can fund four rank-10 skills (typically 72–76 points depending on starter grants), while full catalogs cost 169/338/374. Unequipped investments still cost points.

**Issue or opportunity:** This enforces specialization but can make experiments require town respec and leave alternative skills under-ranked.

**Evidence:** [src/scriptfall/game/skills.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/skills.py) (`RANK_POINT_COSTS`); [src/scriptfall/game/combat/actions.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/combat/actions.py); [docs/gameplay/PROGRESSION.md](../../gameplay/PROGRESSION.md).

**Suggested next step:** Keep clear accounting and free town respec; compare experimentation friction with three saved recipes rather than increasing point supply without evidence.

### SF-022: High-rank reward shape

**P3 · rule-observed · open**

**Observation:** Ranks 6–10 add continuous damage/duration/economy changes, while rank-five hit, target-count and area milestones stop growing.

**Issue or opportunity:** Later upgrades often improve efficiency rather than alter behavior; players may perceive rank gates as repetitive numeric steps.

**Evidence:** [src/scriptfall/game/skills.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/skills.py) (`SkillDefinition.at_rank`); [docs/gameplay/SKILL_SYSTEM.md](../../gameplay/SKILL_SYSTEM.md).

**Suggested next step:** Test whether displayed before/after values communicate value; add mechanical milestones only where a particular build needs a new decision.

### SF-023: Natural leveling evidence

**P2 · prior report; not rerun here · open**

**Observation:** F27 records nine classes reaching 40 under both general and mechanic policies with predetermined seeds and legal town services. Extra Warrior mechanic seeds reached 40 in 526–640 simulation seconds.

**Issue or opportunity:** Automation can reach the cap quickly; those timings are not human first-session pacing or proof of optimal policies.

**Evidence:** [tools/f27_measurements.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/tools/f27_measurements.py); [docs/releases/v0.4.0/FEATURE_F27_REPORT.md](../../releases/v0.4.0/FEATURE_F27_REPORT.md).

**Suggested next step:** Measure manual first-hour pacing and progression landmarks, separating learning, traversal and service time from automated simulation time.

### SF-024: Early Ranger risk

**P2 · prior report; hypothesis retained · open**

**Observation:** F27 extra Ranger seed 27101 reports two early tier-2 deaths under its mechanic policy and zero with the same-seed conservative comparison.

**Issue or opportunity:** The policy does not kite/evade like a person and can use mobility toward danger; this flags a spacing/build interaction rather than a universal damage problem.

**Evidence:** [tools/f27_measurements.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/tools/f27_measurements.py) (`Policy`); [docs/releases/v0.4.0/FEATURE_F27_REPORT.md](../../releases/v0.4.0/FEATURE_F27_REPORT.md).

**Suggested next step:** Play the same early seeds manually and inspect targeting/spacing/readiness; preserve the failures before any tuning decision.

### SF-025: Tier access jumps

**P2 · formula-observed · open**

**Observation:** Tier 2 unlocks at character level 4 with monsters 9–11; tier 7 unlocks at 20 with monsters 34–36; tier 10 at 35 with monsters 49–51.

**Issue or opportunity:** Unlock level is permission, not readiness. Large displayed level gaps may imply impossible content or encourage an abrupt difficulty jump.

**Evidence:** [src/scriptfall/game/difficulty.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/difficulty.py) (`DUNGEON_TIERS`); [docs/gameplay/PROGRESSION.md](../../gameplay/PROGRESSION.md).

**Suggested next step:** Explain the distinct scales at entry and record first-unlock survival with natural gear; avoid forcing the highest unlocked tier.

### SF-026: Late XP acceleration

**P2 · formula-observed and prior report · open**

**Observation:** XP scales with monster level, tier and elite ×3, while level XP thresholds grow linearly. Upper tiers keep 80% extra elite chance.

**Issue or opportunity:** Later progression may accelerate sharply and compress time to use new rank/Talent choices; report outcomes cannot determine the desired pacing.

**Evidence:** [src/scriptfall/game/difficulty.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/difficulty.py) (`xp_reward`); [src/scriptfall/game/progression.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/progression.py) (`XP_TABLE`); [docs/releases/v0.4.0/FEATURE_F27_REPORT.md](../../releases/v0.4.0/FEATURE_F27_REPORT.md).

**Suggested next step:** Plot time and encounters between actual unlock/rank gates under manual and automation policies, then choose intended pacing explicitly.

### SF-027: Talent choice structure

**P3 · rule-observed · opportunity**

**Observation:** Each class has two ordered three-node paths. Six earned points at 20/24/28/32/36/40 face 1/1/2 path costs.

**Issue or opportunity:** A capped character can complete one path and buy the first two nodes of the other; the selection is meaningful but shallow and heavily prerequisite-driven.

**Evidence:** [src/scriptfall/game/talents.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/talents.py) (`GRANT_LEVELS/NODES/validate_allocations`).

**Suggested next step:** Compare both capstones and mixed routes for situational value; avoid calling these 54 nodes a broad branching tree.

### SF-028: Attribute allocation tradeoffs

**P2 · rule-observed; optimality unproven · open**

**Observation:** Thirty-nine allocated points add common attribute values plus class-specific health/armor/crit/resource effects; primary values also feed Attack Power.

**Issue or opportunity:** Primary stat benefits can be easy to choose by habit, while alternative class-specific utility is less obvious. No single prior allocation policy establishes dominance.

**Evidence:** [src/scriptfall/game/attributes.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/attributes.py); [src/scriptfall/game/stats.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/stats.py) (`calculate_stats`); [docs/gameplay/BUILDS.md](../../gameplay/BUILDS.md).

**Suggested next step:** Compare multiple legal profiles in identical natural/initialized encounters and show exact before/after changes, including capped outcomes.

### SF-029: Paragon finish line

**P2 · rule-observed · open**

**Observation:** Paragon caps at 20 and offers health, armor, max resource and regeneration only; 20 points face 40 possible investments.

**Issue or opportunity:** It supplies finite profile choice without a new active mechanic or post-cap reward loop. Long-term replay motivation becomes gear/build experimentation.

**Evidence:** [src/scriptfall/game/paragon.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/paragon.py) (`PARAGON_CAP/NODES`); [src/scriptfall/game/simulation.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/simulation.py) (`grant_xp`).

**Suggested next step:** Define the intended endpoint and post-cap reasons to replay before proposing infinite scaling or more points.

### SF-030: Equipment-level power ceiling

**P2 · rule-observed · open**

**Observation:** Bases do not scale with item level; advanced affixes reach their final tier at 40. Trial gear can reach level 67.

**Issue or opportunity:** Higher displayed levels often increase sale value/eligibility history rather than yield stronger affix tiers or base power. Players can mistake level for upgrade strength.

**Evidence:** [src/scriptfall/game/items/definitions.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/items/definitions.py); [src/scriptfall/game/items/affixes.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/items/affixes.py); [src/scriptfall/game/challenges.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/challenges.py); [docs/gameplay/EQUIPMENT_BASES.md](../../gameplay/EQUIPMENT_BASES.md).

**Suggested next step:** Communicate which fields improve; decide whether late Trials should primarily reward mastery or a new power ecosystem before adding tiers.

### SF-031: Enhancement value

**P2 · rule-observed · open**

**Observation:** +5 enhancement raises only original base modifiers by 50%; affixes and power/Set effects remain unchanged. Pricing stops at definition ceilings.

**Issue or opportunity:** Many high-level items derive much of their value from affixes, so the same priced upgrade can give very different practical value.

**Evidence:** [src/scriptfall/game/enhancement.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/enhancement.py) (`enhanced_base_stats/enhancement_cost`); [docs/gameplay/ECONOMY.md](../../gameplay/ECONOMY.md).

**Suggested next step:** Measure marginal damage/survival per step for natural builds and retain explicit preview/costs; do not use item level as a benefit proxy.

### SF-032: Set collection dilution

**P2 · exact prior analysis; rule-observed · open**

**Observation:** F26 doubles class identities to eight equally eligible pieces while category selection remains 4% of non-Legendary results. F27 gives 11.590 expected Set draws for either full identity, versus 8.333 previously.

**Issue or opportunity:** Two builds add variety but slow completing either Set; a chosen particular Set has still greater expected acquisition, with no guarantee.

**Evidence:** [src/scriptfall/game/items/loot.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/items/loot.py) (`classify_set_drop`); [src/scriptfall/game/items/sets.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/items/sets.py); [docs/releases/v0.4.0/FEATURE_F27_REPORT.md](../../releases/v0.4.0/FEATURE_F27_REPORT.md).

**Suggested next step:** Measure distribution tails and desired collection time separately from lucky early sets. Consider targeting only if the intended experience supports it.

### SF-033: Set duplicate handling

**P2 · rule-observed · open**

**Observation:** Set selection does not check missing pieces; no pity, targeting or Set crafting exists.

**Issue or opportunity:** Long duplicate streaks can delay a key fourth-piece interaction and occupy scarce storage, even if average acquisition looks acceptable.

**Evidence:** [src/scriptfall/game/items/loot.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/items/loot.py) (`classify_set_drop`); [docs/gameplay/SETS.md](../../gameplay/SETS.md).

**Suggested next step:** Track duplicate streaks and time-to-chosen-build in player samples; compare bounded exchange/targeting proposals without assuming a drop-rate increase.

### SF-034: Set versus Legendary constraints

**P3 · rule-observed · opportunity**

**Observation:** Set pieces are Rare, occupy four armor slots per identity, cannot carry powers, and count 2/3/4 bonuses within one identity. Other slots can carry Legendaries.

**Issue or opportunity:** The separation creates a tradeoff, but partial Set counting and replacing a power armor piece need readable comparison.

**Evidence:** [src/scriptfall/game/items/sets.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/items/sets.py); [src/scriptfall/game/crafting.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/crafting.py); [src/scriptfall/game/equipment.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/equipment.py) (`compare_item`).

**Suggested next step:** Show threshold gains/losses and explain armor-versus-accessory power placement; test actual mixed gear rather than only complete initialized Sets.

### SF-035: Class-neutral gear identity

**P3 · rule-observed · open**

**Observation:** All 26 bases are class-neutral and all current base required levels are 1; slot compatibility, not class weapon archetype, governs equipment.

**Issue or opportunity:** A spellcaster can gain generic Attack Power from melee bases; weapon appearance and class fantasy may diverge from functional choice.

**Evidence:** [src/scriptfall/game/items/definitions.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/items/definitions.py); [src/scriptfall/game/equipment.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/equipment.py) (`resolve_slot/equip`).

**Suggested next step:** Make this intentional flexibility explicit; only add class/weapon restrictions if tested identity gains outweigh reduced experimentation.

### SF-036: Potion economy

**P2 · rule-observed · open**

**Observation:** Fresh characters have zero Potions; only the Merchant supplies them at 15 Gold, max stack five, 30s cooldown and 30% maximum-HP healing (24% with Thin Vials).

**Issue or opportunity:** Initial access and cooldown drive survival more than late price. High-tier income makes price relatively small; purchase/service interruptions remain the main friction.

**Evidence:** [src/scriptfall/game/consumables.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/consumables.py); [src/scriptfall/game/economy.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/economy.py) (`OFFERS`); [docs/releases/v0.4.0/FEATURE_F27_REPORT.md](../../releases/v0.4.0/FEATURE_F27_REPORT.md).

**Suggested next step:** Measure actual early stockouts, potion timing and town refill time; separate availability, cooldown and affordability before retuning.

### SF-037: Currency sinks

**P2 · rule-observed and prior report · open**

**Observation:** Gold comes from kills and level-based sales; fixed Merchant stock, Potions and enhancement consume it. Rerolls/power replacement use materials, not Gold.

**Issue or opportunity:** F27 records large capped balances under selected policies, suggesting Gold may lose decision value after gearing; this is policy-dependent evidence.

**Evidence:** [src/scriptfall/game/economy.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/economy.py); [src/scriptfall/game/crafting.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/crafting.py); [docs/releases/v0.4.0/FEATURE_F27_REPORT.md](../../releases/v0.4.0/FEATURE_F27_REPORT.md).

**Suggested next step:** Track earned/spent balances and service benefits across natural builds; define desired long-term currency role before adding arbitrary sinks.

### SF-038: Town stock breadth

**P3 · rule-observed · open**

**Observation:** The Merchant stocks only level-1 Iron Helmet, Copper Ring, Oak Staff and Health Potion.

**Issue or opportunity:** The town shop fills a few starter holes but offers little later gear decision-making or class-specific convenience.

**Evidence:** [src/scriptfall/game/economy.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/economy.py) (`OFFERS`).

**Suggested next step:** Test whether players understand its starter/consumable purpose; expand stock only for a concrete need rather than duplicating dungeon rewards.

### SF-039: Failure and escape incentives

**P2 · rule-observed · open**

**Observation:** Death returns the character to town at full vitals, retains XP/owned items and discards the failed run/ground loot. Loading also resumes in town.

**Issue or opportunity:** Low lasting penalties support learning but can favor farming partial runs or quitting for recovery over completing objectives. This incentive is not a proven exploit.

**Evidence:** [src/scriptfall/game/simulation.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/simulation.py) (`recover_from_death`); [src/scriptfall/persistence/mappers.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/persistence/mappers.py) (`restore`); [docs/gameplay/PROGRESSION.md](../../gameplay/PROGRESSION.md).

**Suggested next step:** Compare reward/time for completed versus deliberately aborted runs; choose intended recovery incentives while preserving existing owned state.

### SF-040: Training strengths and limits

**P3 · rule-observed · retain**

**Observation:** The permanent dummy measures indefinitely without rewards; a bounded ten-second API test resets test state for repeatable facts.

**Issue or opportunity:** Stationary single-target DPS excludes hazard navigation, incoming pressure, multi-target value and sustained post-reset resource constraints.

**Evidence:** [src/scriptfall/game/training.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/training.py); [src/scriptfall/game/simulation.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/simulation.py) (`_record_damage`); [docs/gameplay/BUILDS.md](../../gameplay/BUILDS.md).

**Suggested next step:** Keep DPS factual, add clearly declared scenario comparisons, and avoid presenting dummy output as a universal build grade.

### SF-041: Ordinary hit timing

**P2 · rule-observed · open**

**Observation:** Basic attacks and many ranged hits resolve immediately when sight/range permits; projectiles are presentation of resolved hits.

**Issue or opportunity:** A visible arrow/bolt can suggest it can still be dodged after damage has already occurred. Skillful reaction centers on warned special attacks and preemptive spacing.

**Evidence:** [src/scriptfall/game/combat/damage.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/combat/damage.py); [src/scriptfall/game/monsters/ai.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/monsters/ai.py); [src/scriptfall/ui/presentation.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/ui/presentation.py).

**Suggested next step:** Teach instant-hit versus warning categories; assess whether committed attack/projectile systems are worth their separate complexity.

### SF-042: Evade defense categories

**P2 · rule-observed · open**

**Observation:** Evade has two charges, 4s recharge, 40-unit displacement and a 0.20s direct-hit window. Ground hazards and DoT are not universally negated.

**Issue or opportunity:** An undifferentiated dodge cue may imply protection against all damage; low-duration timing and corridor geometry can frustrate expectations.

**Evidence:** [src/scriptfall/game/evade.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/evade.py); [src/scriptfall/game/simulation.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/simulation.py); [docs/gameplay/SKILL_SYSTEM.md](../../gameplay/SKILL_SYSTEM.md).

**Suggested next step:** Teach qualifying direct hits versus movement-only avoidance and test reaction windows on a native display at normal speed.

### SF-043: Elemental defense asymmetry

**P3 · formula-observed · open**

**Observation:** Stats include fire/cold resistance; physical damage uses armor. Poison/lightning do not have equivalent resistance fields in calculate_damage.

**Issue or opportunity:** Damage types offer different defensive gearing options and balance sensitivity; elemental naming alone can imply symmetry that does not exist.

**Evidence:** [src/scriptfall/game/stats.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/stats.py) (`Stats`); [src/scriptfall/game/combat/damage.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/combat/damage.py) (`calculate_damage`).

**Suggested next step:** Document this intentional asymmetry and compare incoming/outgoing damage types before adding new resistance stats.

### SF-044: Damage-over-time refresh policy

**P3 · rule-observed · open**

**Observation:** Burn/poison have one refreshable effect each; reapplication replaces potency/duration while retaining tick phase.

**Issue or opportunity:** Frequent refreshes can overwrite stronger snapshots and discourage stacking expectations; mixed poison/fire builds need clear rules.

**Evidence:** [src/scriptfall/game/combat/effects.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/combat/effects.py); [src/scriptfall/game/combat/actions.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/combat/actions.py); [SCRIPTING.md](../../../SCRIPTING.md).

**Suggested next step:** Explain refresh/replace behavior in relevant skills and test whether strongest-effect preservation would serve a demonstrated build problem.

### SF-045: Boss and theme breadth

**P2 · catalog-observed · open**

**Observation:** Four themes reuse two tile/ambience families and two bosses, Grave Warden and Ash Tyrant. New geometry adds branch/open-room variation.

**Issue or opportunity:** More layouts do not provide four unique aesthetic or boss experiences; upper tier/Trial replay can feel like the same encounters with larger numbers.

**Evidence:** [src/scriptfall/game/dungeon/themes.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/dungeon/themes.py); [src/scriptfall/game/monsters/definitions.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/monsters/definitions.py); [docs/gameplay/DUNGEON_THEMES.md](../../gameplay/DUNGEON_THEMES.md).

**Suggested next step:** Assess which encounter patterns become repetitive, then prioritize a distinct behavior/visual identity over more names or stat scaling.

### SF-046: Objective variety and payoff

**P3 · rule-observed · open**

**Observation:** Normal objectives select Boss Hunt/Purge/Seal Breaker at 60/25/15. Purge counts initial hostiles; Seal Breaker adds activation/exploration and still requires the boss.

**Issue or opportunity:** Objectives vary navigation/completion work without objective-specific rewards; extra work may feel arbitrary when players prefer fast boss runs.

**Evidence:** [src/scriptfall/game/dungeon/objectives.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/dungeon/objectives.py); [docs/gameplay/DUNGEON_OBJECTIVES.md](../../gameplay/DUNGEON_OBJECTIVES.md).

**Suggested next step:** Measure completion time/enjoyment by objective and make required work/readable progress explicit; change rewards only from that comparison.

### SF-047: Trial structure

**P2 · rule-observed · open**

**Observation:** Trials are sequential 1–15, require completed normal tier 7 and reuse tier-7 geometry/scaling with bounded elites/density. Completing tiers 8–10 does not replace the tier-7 prerequisite.

**Issue or opportunity:** Access can be surprising after advancing to higher tiers; finite stat pressure offers limited structural novelty.

**Evidence:** [src/scriptfall/game/challenges.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/challenges.py) (`available_challenges/modify_layout`); [docs/gameplay/PROGRESSION.md](../../gameplay/PROGRESSION.md).

**Suggested next step:** Show the exact missing prerequisite at entry and define what each late Trial should test beyond damage/survival.

### SF-048: Mutator reward identity

**P3 · rule-observed · open**

**Observation:** Zero to three Trial Mutators add challenge points and a 5%-per-point completion XP bonus; they do not directly improve gear/drop quality.

**Issue or opportunity:** After Paragon cap, the explicit completion XP premium supplies little persistent value despite additional constraints.

**Evidence:** [src/scriptfall/game/dungeon/mutators.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/dungeon/mutators.py) (`select/reward_bonus`); [src/scriptfall/game/paragon.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/paragon.py).

**Suggested next step:** Decide whether mutators serve mastery alone or persistent rewards; display the real reward without implying loot bonuses.

### SF-049: Optional event decisions

**P3 · rule-observed · opportunity**

**Observation:** Blood Altar spends HP for a buff/loot, Cursed Cache adds guardians, and Wager uses a deterministic 50% outcome with positive expected Gold return; dangerous rooms are optional.

**Issue or opportunity:** Town recovery, known seeds and completion-independent rewards can shift risk/reward toward repeated low-cost farming. No profitable production abuse was measured here.

**Evidence:** [src/scriptfall/game/dungeon/events.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/dungeon/events.py) (`choose_event/event_rng/reward`); [docs/gameplay/DUNGEON_EVENTS.md](../../gameplay/DUNGEON_EVENTS.md).

**Suggested next step:** Measure route cost, repeat-run outcomes and failure risk; preserve explicit choice and seeded reproducibility.

### SF-050: Exploration topology constraints

**P3 · rule-observed · open**

**Observation:** All themes keep one-tile corridors, four-neighbor navigation and two-tile room spacing. Planned extra links can merge when carved.

**Issue or opportunity:** Open-room profiles do not guarantee meaningful alternate routes; corridor chokepoints affect melee, range and minion value.

**Evidence:** [src/scriptfall/game/dungeon/generation.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/dungeon/generation.py); [src/scriptfall/game/dungeon/themes.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/dungeon/themes.py); [docs/gameplay/DUNGEON_THEMES.md](../../gameplay/DUNGEON_THEMES.md).

**Suggested next step:** Compare actual route/room connectivity and player decisions, not only planned connection counts.

### SF-051: Finite replay loop

**P2 · system inference · open**

**Observation:** The game offers class/build experiments, procedural maps, gear and finite challenges, with normal level 40/Paragon 20/Trial 15 endpoints.

**Issue or opportunity:** No inspected system supplies an unlimited progression reason after these caps; replayability relies on the quality of combat, different policies and attainable alternative builds.

**Evidence:** [src/scriptfall/game/progression.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/progression.py); [src/scriptfall/game/paragon.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/paragon.py); [src/scriptfall/game/challenges.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/challenges.py); [ROADMAP.md](../../../ROADMAP.md).

**Suggested next step:** Define the desired total session length and endgame goal; prioritize combat/acquisition/UX before adding another progression layer.

## UI, UX and player experience

### SF-052: Font-dependent Set tooltip overflow

**P2 · reproduced twice · open**

**Observation:** Tempered Fury fourth-piece tooltip measures 485 logical pixels with the available DejaVu fallback, exceeding the tested 468-pixel detail width. Both full run and sequential retry fail.

**Issue or opportunity:** Text fits one font assumption but clips on another allowed fallback. This is an observed source-layout issue, not a native macOS verdict.

**Evidence:** [src/scriptfall/ui/items.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/ui/items.py) (`set_tooltip_lines`); [src/scriptfall/ui/fonts.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/ui/fonts.py) (`ui_font`); [tests/test_f12_sets.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/tests/test_f12_sets.py) (`test_dedicated_tooltips_show_class_thresholds_and_fit_existing_detail_area`).

**Suggested next step:** Wrap/elide using the actual chosen font and available region; test every Set/longest description with representative system fallbacks.

### SF-053: Fixed logical layout readability

**P2 · code-observed; native untested · open**

**Observation:** The base gameplay surface is 480×270 with a 360×210 world viewport; many menus use dense 12-pixel rows and integer 1–3× scaling.

**Issue or opportunity:** Scaling enlarges the entire canvas rather than adapting information density; long names and small targets remain constrained.

**Evidence:** [src/scriptfall/ui/app.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/ui/app.py); [src/scriptfall/ui/display.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/ui/display.py); [src/scriptfall/ui/builds.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/ui/builds.py).

**Suggested next step:** Test actual small/large/fullscreen displays and font variants; prefer wrapping/scrollable details before accumulating more fixed rows.

### SF-054: Shared Build panel complexity

**P2 · code-observed · open**

**Observation:** Tab cycles Skills, Attributes, Presets, Paragon and Talents; each mode has its own selection/preview/reset controls.

**Issue or opportunity:** Five build systems in one cyclic panel increase discoverability and mode-memory burden, especially for first-time players.

**Evidence:** [src/scriptfall/ui/builds.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/ui/builds.py); [docs/gameplay/BUILDS.md](../../gameplay/BUILDS.md); [README.md](../../../README.md).

**Suggested next step:** Observe whether a new player can find each system and understand its separate point supply; consider explicit tab labels or a guided first unlock.

### SF-055: Skill result previews

**P3 · code-observed · retain**

**Observation:** The Build UI separates Base/Now/Remaining and next-rank facts, including capped values. Conditional hit/refund/target facts are not predicted DPS.

**Issue or opportunity:** This protects factual clarity but complex skills still require players to connect a prepared cost with their actual combat payoff.

**Evidence:** [src/scriptfall/ui/builds.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/ui/builds.py) (`BuildPanel.facts`); [src/scriptfall/game/combat/actions.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/combat/actions.py) (`catalog_views`); [docs/gameplay/SKILL_SYSTEM.md](../../gameplay/SKILL_SYSTEM.md).

**Suggested next step:** Retain factual fields and add concise trigger/result examples where descriptions remain difficult to apply.

### SF-056: Target selection feedback

**P2 · code-observed · open**

**Observation:** Manual single-target actions choose an enemy under the pointer within 12 units, otherwise nearest visible enemy. There is no persistent selected-target UI.

**Issue or opportunity:** An off-target click can silently target a different hostile; deliberate Assassin Mark and focused minion play amplify the need to see the chosen target.

**Evidence:** [src/scriptfall/ui/input.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/ui/input.py) (`manual_target/pointer_target`).

**Suggested next step:** Show an explicit target cue and test keyboard fallback versus pointer intent in overlapping/dense enemies.

### SF-057: Combat label congestion

**P2 · code-observed; subjective impact untested · open**

**Observation:** Hazard labels, Elite names, class HUD, damage numbers, power notices and ground labels occupy the small world viewport; damage text is bounded and stacked only in limited cases.

**Issue or opportunity:** Concurrent warnings can overlap or compete, particularly in dense rooms; bounded memory does not establish warning readability.

**Evidence:** [src/scriptfall/ui/world.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/ui/world.py) (`draw_world`); [src/scriptfall/ui/presentation.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/ui/presentation.py) (`update`); [src/scriptfall/ui/items.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/ui/items.py) (`loot_labels`).

**Suggested next step:** Native-test stacked Elite hazards, minions and loot; prioritize actionable warning channels and preserve noncolor cues.

### SF-058: Loot filter/pickup distinction

**P3 · rule-observed · open**

**Observation:** Show ground and Auto-Loot have independent category rules; Set metadata takes precedence over rarity, and hidden drops remain authoritative.

**Issue or opportunity:** Players can misunderstand whether a hidden Rare Set is filtered by Rare or Set, or whether hiding prevents explicit scripted pickup.

**Evidence:** [src/scriptfall/game/loot_policy.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/loot_policy.py) (`LootPolicy.allows`); [src/scriptfall/ui/settings.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/ui/settings.py); [docs/gameplay/ECONOMY.md](../../gameplay/ECONOMY.md).

**Suggested next step:** Explain category precedence and presentation versus pickup in the settings; observe whether players can configure it without losing desired drops.

### SF-059: Inventory/stash workflow

**P2 · code-observed · open**

**Observation:** Inventory holds 30, stash 60 per character; transfers require town chest proximity, one selection and explicit transfer. No shared account stash exists.

**Issue or opportunity:** Two identities per class and alternate equipment presets can pressure storage, while returning to chest adds service time.

**Evidence:** [src/scriptfall/game/inventory.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/inventory.py); [src/scriptfall/ui/stash.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/ui/stash.py); [src/scriptfall/game/preset_equipment.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/preset_equipment.py).

**Suggested next step:** Measure natural retained gear and town overhead before expanding capacity/shared ownership; keep sort/filter IDs stable.

### SF-060: Bulk actions and protection

**P3 · code-observed · opportunity**

**Observation:** Sale/salvage use explicit multi-selection and paged exact previews; protected items and enhanced/Set/Legendary warnings reduce destructive mistakes.

**Issue or opportunity:** Extra confirmation steps improve safety but can make frequent junk disposal costly, especially when filter changes clear hidden selection.

**Evidence:** [src/scriptfall/game/item_safety.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/item_safety.py); [src/scriptfall/ui/item_safety.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/ui/item_safety.py); [src/scriptfall/ui/services.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/ui/services.py).

**Suggested next step:** Preserve atomic exact-quote confirmation; measure clicks/time per town visit and simplify non-destructive selection only.

### SF-061: Preset equipment identity

**P3 · rule-observed · open**

**Observation:** Full presets store exact owned item IDs, not copied item snapshots; missing gear blocks full application while Build-only preserves current gear.

**Issue or opportunity:** A sold/replaced item can invalidate a recipe even when a similar item exists; the safe rule needs an actionable reason.

**Evidence:** [src/scriptfall/game/presets.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/presets.py); [src/scriptfall/game/preset_equipment.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/preset_equipment.py); [src/scriptfall/ui/builds.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/ui/builds.py).

**Suggested next step:** Show each missing slot/item and clearly offer Build-only or overwrite, without substituting gear silently.

### SF-062: Live panels versus combat

**P2 · code-observed · open**

**Observation:** Gameplay movement is suppressed while several panels capture input, but the host accumulator continues unless the pause/menu conditions stop simulation. Event choices explicitly do not pause combat.

**Issue or opportunity:** Reading long tooltips or adjusting a build view near hostiles can leave the player stationary while automation/combat continues; panel-open is not a universal pause.

**Evidence:** [src/scriptfall/ui/app.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/ui/app.py) (`main accumulator/input conditions`); [src/scriptfall/ui/dungeon_events.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/ui/dungeon_events.py); [docs/gameplay/DUNGEON_EVENTS.md](../../gameplay/DUNGEON_EVENTS.md).

**Suggested next step:** State which panels pause; observe menu openings in danger and choose a consistent policy without breaking automation/manual parity.

### SF-063: Keyboard remapping coverage

**P3 · code-observed · open**

**Observation:** Gameplay bindings are persisted and conflicts validated, but recovery/menu/programming controls remain fixed and many panel hints use contextual keys.

**Issue or opportunity:** Partial remapping can still leave a desired accessibility/ergonomic layout incomplete.

**Evidence:** [src/scriptfall/ui/bindings.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/ui/bindings.py); [src/scriptfall/ui/controls.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/ui/controls.py); [docs/controls/CONTROLS.md](../../controls/CONTROLS.md).

**Suggested next step:** Test an alternate layout across all panels/focus states and explain fixed bindings before expanding the registry.

### SF-064: Controller support

**P3 · code-observed scope · open**

**Observation:** Input paths are keyboard and mouse; the inspected bindings/app loop do not implement a maintained gamepad control scheme.

**Issue or opportunity:** Handheld/controller-first play requires a separate interaction/focus design, not merely button aliases.

**Evidence:** [src/scriptfall/ui/bindings.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/ui/bindings.py); [src/scriptfall/ui/app.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/ui/app.py); [src/scriptfall/ui/input.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/ui/input.py).

**Suggested next step:** If handheld play is a goal, prototype full menu, targeting and programming handoff before claiming device support.

### SF-065: Programming focus and dirty state

**P3 · code-observed and example checks passed · retain**

**Observation:** Separate programming/game focus, dirty Save/Discard/Cancel guards, external-editor conflict checks and atomic script replacement protect user work.

**Issue or opportunity:** Native clipboard, key-window, multi-monitor and text composition still require owner interaction; source fake-event checks are insufficient.

**Evidence:** [src/scriptfall/ui/programming_window.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/ui/programming_window.py); [src/scriptfall/ui/editor.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/ui/editor.py); [src/scriptfall/ui/exit_guard.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/ui/exit_guard.py).

**Suggested next step:** Retain these guards and run focused physical-keyboard/focus/clipboard acceptance on the exact source/frozen candidates.

### SF-066: Unicode/IME/font coverage

**P2 · code-observed; native untested · open**

**Observation:** Committed TEXTINPUT is supported; preset labels seek a broad Unicode font with fallback. Ordinary UI/code font selection does not guarantee every glyph or IME composition UI.

**Issue or opportunity:** Unicode save acceptance does not ensure visible CJK names/comments or usable candidate/preedit behavior.

**Evidence:** [src/scriptfall/ui/editor.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/ui/editor.py) (`handle`); [src/scriptfall/ui/fonts.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/ui/fonts.py) (`preset_name_font`); [src/scriptfall/ui/programming_window.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/ui/programming_window.py).

**Suggested next step:** Test actual Traditional Chinese input, glyphs, naming and clipboard on the owner keyboard/input source; record committed text and composition separately.

### SF-067: Programming onboarding

**P2 · code-observed · open**

**Observation:** Learn to Play explains update/nearest_enemy/attack and Save/Run; Example Browser offers 51 maintained scripts with requirements and explicit Load.

**Issue or opportunity:** The first automation example does not by itself teach dungeon objectives, gear, resources or errors. Existing authored bots may lack Seal Breaker awareness.

**Evidence:** [src/scriptfall/ui/release.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/ui/release.py) (`LEARN`); [src/scriptfall/ui/example_browser.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/ui/example_browser.py); [scripts/examples/README.md](../../../scripts/examples/README.md); [scripts/player.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/scripts/player.py).

**Suggested next step:** Observe the first ten minutes: edit/run, recover an error, finish a varied objective and understand class-specific slots without reading the full reference.

### SF-068: Example quality boundary

**P3 · measured · retain**

**Observation:** All 51 matching-class public-runtime examples passed validation and package correspondence checks.

**Issue or opportunity:** Example success is a bounded declared-fixture result, not an optimal build, human experience or full natural/endgame guarantee.

**Evidence:** [tools/validate_examples.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/tools/validate_examples.py); [src/scriptfall/scripting/examples.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/scripting/examples.py); [scripts/examples/README.md](../../../scripts/examples/README.md).

**Suggested next step:** Keep requirements/fixture status beside examples and add them when new class/objective mechanics need a lesson.

### SF-069: Generic skill sound cues

**P3 · code-observed · open**

**Observation:** Audio.event gives special arrow/melee routing to a short legacy ID list; many later skills fall back to the generic cast sound.

**Issue or opportunity:** Mechanically distinct techniques can sound alike, weakening resource/defensive/impact feedback without breaking simulation.

**Evidence:** [src/scriptfall/ui/audio.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/ui/audio.py) (`Audio.event`).

**Suggested next step:** Assign intentional sound categories from skill tags/current catalog and test simultaneous warning audibility.

### SF-070: Placeholder art differentiation

**P3 · catalog/code-observed · open**

**Observation:** Later classes have atlas entries; tactical monsters and four themes reuse existing placeholder art/ambience families.

**Issue or opportunity:** Runtime entries and color cues do not guarantee immediately recognizable roles, threat levels or theme identity.

**Evidence:** [src/scriptfall/assets/manifest.json](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/assets/manifest.json); [src/scriptfall/game/dungeon/themes.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/dungeon/themes.py); [ART_DIRECTION.md](../../../ART_DIRECTION.md).

**Suggested next step:** Prioritize silhouettes/motion for gameplay roles and warning contrast before adding asset quantity.

### SF-071: Accessibility controls

**P3 · code-observed · open**

**Observation:** Settings include shake, damage numbers, reduced flashes, smoothing, volume and integer scale. UI/hazard code supplies some text/shape cues alongside color.

**Issue or opportunity:** There is no reviewed universal colorblind/contrast/text-sizing/audio-cue mode; current comfort options are useful but incomplete.

**Evidence:** [src/scriptfall/ui/settings.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/ui/settings.py); [src/scriptfall/ui/world.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/ui/world.py); [src/scriptfall/ui/presentation.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/ui/presentation.py).

**Suggested next step:** Test contrast and noncolor identification on native displays, including reduced flashes and muted audio; avoid adding generic options without identified barriers.

### SF-072: Run feedback and learning

**P3 · code-observed · open**

**Observation:** Death has a brief run/context notification and preserves unknown causes as unknown; training exposes detailed counters, but ordinary run feedback is smaller.

**Issue or opportunity:** Players may struggle to diagnose build failure or compare runs without a concise combat/objective summary.

**Evidence:** [src/scriptfall/game/simulation.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/simulation.py) (`_record_player_death`); [src/scriptfall/ui/presentation.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/ui/presentation.py) (`failure`); [src/scriptfall/game/training.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/training.py).

**Suggested next step:** Consider a bounded factual end-of-run summary: time, objective, damage categories, potion use and death context; avoid fabricated advice or hidden-state disclosure.

## Documentation and evidence

### SF-073: README catalog drift

**P2 · verified; corrected · corrected**

**Observation:** README described eight/four active rosters, old passive counts and nine Sets despite nine/five active rosters and 18 Sets in authoritative catalogs.

**Issue or opportunity:** The entry guide understated implemented content and contradicted other current guides.

**Evidence:** [README.md](../../../README.md); [src/scriptfall/game/classes.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/classes.py); [src/scriptfall/game/items/sets.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/items/sets.py).

**Suggested next step:** Correct roster/Set statements and keep a catalog-derived semantic check for future updates.

### SF-074: Preset documentation drift

**P2 · verified; corrected · corrected**

**Observation:** README stated applying a recipe never switches items; F24 supports full captured equipment transfer and F25 Talent recipes.

**Issue or opportunity:** Readers could misunderstand destructive ownership movement and Build-only/full distinction.

**Evidence:** [README.md](../../../README.md); [src/scriptfall/game/presets.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/presets.py); [src/scriptfall/game/preset_equipment.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/preset_equipment.py).

**Suggested next step:** Describe optional exact gear and Talent capture and retain current Paragon/script behavior.

### SF-075: Release/roadmap stale current state

**P2 · verified; corrected · corrected**

**Observation:** Current release notes/roadmap still advertised schema 11, five classes, rank 5 and no remapping; source is schema 16, nine classes, rank 10 with remapping.

**Issue or opportunity:** The main release/status links contradicted current implementation and omitted later system scope.

**Evidence:** [ROADMAP.md](../../../ROADMAP.md); [docs/releases/v0.4.0/RELEASE_NOTES.md](../../releases/v0.4.0/RELEASE_NOTES.md); [src/scriptfall/persistence/migrations.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/persistence/migrations.py); [src/scriptfall/ui/bindings.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/ui/bindings.py).

**Suggested next step:** Rewrite current notes and roadmap from actual catalogs and distinguish candidate preparation from acceptance/publication.

### SF-076: Candidate status contradiction

**P2 · verified; corrected · corrected**

**Observation:** README said no new candidate had been built, while the October 7 owner handoff identifies a local prepared integration candidate.

**Issue or opportunity:** Stale current prose misrepresented recorded preparation; the absent receipts still prevent independent verification here.

**Evidence:** [README.md](../../../README.md); [docs/releases/v0.4.0/STABILIZATION_ACCEPTANCE.md](../../releases/v0.4.0/STABILIZATION_ACCEPTANCE.md).

**Suggested next step:** State the handoff evidence origin and owner-acceptance status without certifying the unseen archive.

### SF-077: Architecture roster and owner module

**P2 · verified; corrected · corrected**

**Observation:** Architecture retained a Five classes heading, old counts/ranks, and implied SkillBook lived in skills.py; SkillBook lives in combat/actions.py.

**Issue or opportunity:** Developers could inspect the wrong boundary or assume historical counts are current.

**Evidence:** [ARCHITECTURE.md](../../../ARCHITECTURE.md); [src/scriptfall/game/combat/actions.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/combat/actions.py); [src/scriptfall/game/classes.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/classes.py).

**Suggested next step:** Correct ownership/counts while retaining historical migration design.

### SF-078: Current gameplay guide remnants

**P2 · verified; corrected · corrected**

**Observation:** Builds/Mechanics/Skills/Scripting contained old current class/Set counts, schema-15 current persistence and a schema-13 Trial section alongside newer appendices.

**Issue or opportunity:** Appending feature text without updating introductions creates conflicting current claims.

**Evidence:** [SCRIPTING.md](../../../SCRIPTING.md); [docs/gameplay/BUILDS.md](../../gameplay/BUILDS.md); [docs/gameplay/CLASS_MECHANICS.md](../../gameplay/CLASS_MECHANICS.md); [docs/gameplay/SKILL_SYSTEM.md](../../gameplay/SKILL_SYSTEM.md); [docs/gameplay/SETS.md](../../gameplay/SETS.md); [docs/gameplay/PROGRESSION.md](../../gameplay/PROGRESSION.md).

**Suggested next step:** Update entry paragraphs, label foundational rosters/migrations, and add the real natural Legendary acquisition limitation.

### SF-079: Broken event section anchor

**P3 · verified; corrected · corrected**

**Observation:** The Events guide linked optional-dungeon-events-f51, but the Scripting heading is Optional dungeon events (F5.1 / F5.2), whose slug ends f51--f52.

**Issue or opportunity:** The file existed, so the repository checker passed while section navigation failed.

**Evidence:** [docs/gameplay/DUNGEON_EVENTS.md](../../gameplay/DUNGEON_EVENTS.md); [SCRIPTING.md](../../../SCRIPTING.md); [tools/check_docs.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/tools/check_docs.py) (`check_links`).

**Suggested next step:** Fix the anchor and add anchor resolution to maintained link checks if adopted.

### SF-080: Semantic checker gaps

**P2 · measured · open**

**Observation:** check_docs passed all 79 original Markdown files despite stale counts, schema/current-state statements and the broken anchor; it checks existence, generated catalogs and selected syntax/API names.

**Issue or opportunity:** Structural success is weaker than content correctness and can give false confidence during broad feature growth.

**Evidence:** [tools/check_docs.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/tools/check_docs.py); [tools/controls_docs.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/tools/controls_docs.py); [src/scriptfall/scripting/reference.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/scripting/reference.py).

**Suggested next step:** Add targeted catalog/version/anchor checks for current guides; keep historical records exempt from current-count assertions.

### SF-081: Historical evidence scope

**P3 · inventory-observed; clarified · corrected**

**Observation:** Versioned feature/stabilization reports contain useful failures, measurements and baseline authorization statements. Those statements are historical, not standing instructions for this authorized review.

**Issue or opportunity:** Deleting every old report would destroy requested meaningful findings; leaving unlabelled baselines competes with current specifications.

**Evidence:** [docs/releases/README.md](../../releases/README.md); [docs/README.md](../../README.md); [CONTRIBUTING.md](../../../CONTRIBUTING.md).

**Suggested next step:** Retain dated evidence, add explicit scope notices and route readers to current guides. This is not an exemption for obsolete active task checklists.

### SF-082: Obsolete human QA checklist

**P3 · verified; replaced · corrected**

**Observation:** The removed v0.1 PLAYTEST_CHECKLIST called itself the primary guide, referenced a removed MVP10 report, three classes and obsolete Windows/Trial scope.

**Issue or opportunity:** It was an outdated active workflow, unlike dated results with continuing historical value.

**Evidence:** [docs/reviews/2026-10-07/PLAYTEST.md](PLAYTEST.md); [docs/releases/README.md](../../releases/README.md).

**Suggested next step:** Use the current nine-class guide with source/frozen separation, modern systems and individual observation fields. Preserve dated clipboard results.

### SF-083: Validation tool documentation

**P3 · verified; corrected · corrected**

**Observation:** The tool guide omitted a current natural F27 entry and used an all-five-classes frozen reminder while current catalogs have nine. Historical writers require tags absent from a contents snapshot.

**Issue or opportunity:** Readers could miss natural-policy evidence or mistake a provenance-environment failure for a game regression.

**Evidence:** [tools/README.md](../../../tools/README.md); [tools/f27_measurements.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/tools/f27_measurements.py); [tools/economy_migrations.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/tools/economy_migrations.py).

**Suggested next step:** Document current entries/coverage, fetch real history/tags in a normal checkout, and never manufacture historical tags or suppress assertions.

### SF-084: Graphics guide scope

**P3 · verified; corrected · corrected**

**Observation:** Art direction retained five-class asset naming and a twelve-normal-monster count; the manifest has nine class entries and the definition catalog has 16 non-bosses.

**Issue or opportunity:** The art workflow guide understated the replaceable current roster and asset reuse.

**Evidence:** [ART_DIRECTION.md](../../../ART_DIRECTION.md); [src/scriptfall/assets/manifest.json](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/assets/manifest.json); [src/scriptfall/game/monsters/definitions.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/game/monsters/definitions.py).

**Suggested next step:** Refresh roster/storage descriptions and retain placeholder/shared-art disclosure.

### SF-085: Prior natural-campaign evidence

**P2 · prior report; not independently rerun · open**

**Observation:** F27 contains natural run tables, fixed-seed variation, Set coupon calculations and funding ledgers; underlying expensive receipts live outside tracked source.

**Issue or opportunity:** Those results can inform hypotheses but cannot be represented as newly observed here or as owner-reported balance.

**Evidence:** [docs/releases/v0.4.0/FEATURE_F27_REPORT.md](../../releases/v0.4.0/FEATURE_F27_REPORT.md); [tools/f27_measurements.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/tools/f27_measurements.py).

**Suggested next step:** Keep prior evidence attributed, retain exact output paths as code rather than broken links, and rerun only when source identity or investigation requires it.

### SF-086: Complete suite result accounting

**P2 · measured · open**

**Observation:** The full runner verifies 4,893 collected cases each ran once, with 14 failures and no errors/skips. The single 14-case sequential retry passes 12/fails two.

**Issue or opportunity:** A passing retry subset must not become an all-green full-suite claim; missing historical Git input is an environmental limitation, and font overflow remains observed.

**Evidence:** [tools/run_tests.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/tools/run_tests.py); [tests/test_test_runner.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/tests/test_test_runner.py); [tests/test_economy.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/tests/test_economy.py); [tests/test_f12_sets.py](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/tests/test_f12_sets.py).

**Suggested next step:** Keep every original failed case in the report, label the retry independently and investigate rather than silently reclassifying outcomes.

### SF-087: Licensing and distribution evidence

**P2 · source records inspected; artifact unverified · open**

**Observation:** MIT source and dependency notices/provenance/rebuild recipes are retained; delivery requires matching app/source/LGPL kit. Candidate runtime targets CPython 3.13.2 Apple Silicon; this review uses Linux CPython 3.12.14.

**Issue or opportunity:** File/link checks do not establish the unseen candidate notice inventory, exact binary correspondence, legal clearance or public hosting.

**Evidence:** [THIRD_PARTY_LICENSES.md](../../../THIRD_PARTY_LICENSES.md); [LGPL_DISTRIBUTION.md](../../../LGPL_DISTRIBUTION.md); [RELINKING.md](../../../RELINKING.md); [src/scriptfall/resources/licenses/README.md](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/resources/licenses/README.md).

**Suggested next step:** Preserve these records and verify the actual artifact/runtime/source kit when distributing; avoid changing historical component versions from this Linux environment.

