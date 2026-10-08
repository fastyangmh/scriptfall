# Current source individual findings

2026-10-07, Asia/Tokyo. Source baseline `e5791ee78af0ac3529e35f058201548f84d30f3b`.

This log contains **120 individual records**. Each preserves its observation,
concern, evidence and suggested next step, including minor findings, verified
repairs and strengths worth retaining. It is the detailed companion to the
[final assessment](REPORT.md), [review process](REVIEW_LOG.md) and
[earlier-finding reconciliation](BASELINE_RECONCILIATION.md). Machine-readable
records are in `FINDINGS.json`; measured receipts and probe outcomes are summarized
in `EVIDENCE.json` in this folder.

P1 means high-priority user-visible impairment; P2 means a material defect,
systemic concern or unresolved verification; P3 means a smaller issue, improvement
or strength to retain. No current P0 was reproduced. A priority on an opportunity
is a proposed review order, not proof of broken balance. Status and confidence
explicitly distinguish source observation, fresh reproduction, historical evidence
and design hypotheses. “Open” design findings require evaluation; they are not all
mandatory code changes. “Retain” and “verified repair” record positive findings.

Source paths name the baseline files and relevant symbols. Ignored build paths
refer to local diagnostic artifacts, not shipped inputs. No source file was changed
by this review. Historical findings remain unchanged in the parent review folder.


## Technical

20 records.


### CR-001 Shared authoritative simulation

**Area:** Shared authoritative simulation. **Priority:** P3. **Status:** retain. **Confidence:** source and full suite.

**Observed:** Manual input and Python submit commands to one simulation; combat uses the same targeting, range, resource, cooldown and ownership validators.

**Issue or improvement:** This is the central strength of the programmable ARPG: automation does not need a separate combat ruleset. Future convenience APIs must preserve the boundary.

**Evidence:** `src/scriptfall/game/commands.py::CommandQueue`; `src/scriptfall/game/simulation.py::_command`; `src/scriptfall/ui/input.py`; `src/scriptfall/scripting/api.py`.

**Suggested next step:** Retain manual/script parity fixtures when adding actions or content.


### CR-002 Detached observations and reproducibility

**Area:** Detached observations and reproducibility. **Priority:** P3. **Status:** retain. **Confidence:** source and fresh build audit.

**Observed:** Public reads return detached snapshots; geometry, equipment, Gold, objectives, events and mutators use deliberate seeded streams. The fresh build audit passed 15 fixtures and 130 class entries at ten ranks.

**Issue or improvement:** Replayability and debugging benefit from reproducibility. These fixtures cover declared inputs, rather than every possible game state.

**Evidence:** `src/scriptfall/game/simulation.py::snapshot`; `src/scriptfall/game/models.py::Snapshot`; `src/scriptfall/game/dungeon/generation.py`; `tools/build_audit.py`.

**Suggested next step:** Expand exact replay coverage at cross-system boundaries, especially acquisition, presets, minions and presentation.


### CR-003 Skill feedback coverage repair

**Area:** Skill feedback coverage repair. **Priority:** P3. **Status:** verified repair. **Confidence:** fresh probe and full suite.

**Observed:** All 65 unique active skill IDs now have SKILL_EFFECTS mappings. All nine starter scenes rendered; a real Summon Guard cast created a minion and rendered successfully.

**Issue or improvement:** The former legal-cast crash and missing-ID test oracle are repaired in source; this should remain a catalog integration gate.

**Evidence:** `src/scriptfall/ui/presentation.py::SKILL_EFFECTS`; `tests/test_combat_feedback.py`; `docs/reviews/2026-10-07/MAINTENANCE.md`.

**Suggested next step:** Retain authoritative catalog enumeration and test actual casts through rendering in the packaged candidate.


### CR-004 Unbounded loot death deduplication

**Area:** Unbounded loot death deduplication. **Priority:** P2. **Status:** open. **Confidence:** fresh reproduction and source.

**Observed:** ItemSystem._looted_monsters adds every looted monster ID and has no prune/reset call anywhere in src. A fixture processed 1,000 distinct monsters, cleared all ground drops, and still retained 1,000 IDs.

**Issue or improvement:** Long automated sessions accumulate one entry per kill even though Simulation prunes its other death/reward sets. This is unbounded retention, not a measured out-of-memory failure.

**Evidence:** `src/scriptfall/game/items/system.py::__init__/monster_died`; `src/scriptfall/game/simulation.py::prune_enemy_bookkeeping`.

**Suggested next step:** Prune against the owned roster or reset at a proven run boundary; preserve once-only rewards and corpse/late-hook safety in a long-session regression.


### CR-005 Remaining full history costs

**Area:** Remaining full history costs. **Priority:** P2. **Status:** open. **Confidence:** source.

**Observed:** Application retains every run; capture builds the full tuple, save validation walks it, and load reads the full history. Trial and normal unlocks are reconstructed from run records.

**Issue or improvement:** The repaired incremental SQL path removes repeated database history reads, but memory, initial loading and Python validation still grow with lifetime runs.

**Evidence:** `src/scriptfall/application.py::runs/capture`; `src/scriptfall/persistence/mappers.py::validate/restore`; `src/scriptfall/persistence/repositories.py::load/_save_runs`.

**Suggested next step:** Measure 10,000-plus-run histories and design paginated history with independently durable unlock facts; do not delete records without a migration contract.


### CR-006 Persistence amplification repairs

**Area:** Persistence amplification repairs. **Priority:** P3. **Status:** verified repair. **Confidence:** source and full suite.

**Observed:** Saves retain unchanged ownership/affix/service rows, load batches affixes in one joined query, and a timestamp-checked history checkpoint limits changed-run queries.

**Issue or improvement:** These materially improve the previous rewrite/N+1 behavior. Saves still perform synchronous validation, table comparisons and SQLite commits on the simulation thread.

**Evidence:** `src/scriptfall/persistence/repositories.py::_sync_rows/_save_items/_save_runs/load`; `tests/test_followup_repairs.py`.

**Suggested next step:** Retain atomic rollback and stale-reader checks; profile full 30 carried plus 60 stashed items and native p95/p99 save latency before further optimization.


### CR-007 Normal XP crash durability repair

**Area:** Normal XP crash durability repair. **Priority:** P3. **Status:** verified repair. **Confidence:** fresh abrupt-loss reproduction.

**Observed:** Granting 20 sub-level XP and ticking a temporary Application now leaves pending_save false and reopens with all 20 XP after database-only close.

**Issue or improvement:** The previous loss is repaired at the successful tick save boundary. Rewards awarded after the last successful boundary remain subject to the declared crash window.

**Evidence:** `src/scriptfall/application.py::_observed_progression/_finish_commands`; `tests/test_session_save.py`; `docs/reviews/2026-10-07/MAINTENANCE.md`.

**Suggested next step:** Keep reward-without-loot, independent-reader and failed-commit retry cases; document the tick-boundary contract.


### CR-008 Retry cadence during paused overlays

**Area:** Retry cadence during paused overlays. **Priority:** P3. **Status:** open. **Confidence:** source inference.

**Observed:** Failed saves set _retry_at to simulation.ticks + 60. Inventory/Build/Settings/Pause stop tick advancement, although flush_management continues checking pending work.

**Issue or improvement:** If an already pending ordinary save fails before or during a long overlay inspection, automatic retry waits until simulation advances again. The HUD says retrying even during this wait.

**Evidence:** `src/scriptfall/application.py::save/_finish_commands`; `src/scriptfall/ui/app.py::overlay_paused/accumulator`.

**Suggested next step:** Exercise a failed save followed by prolonged panel use. Clarify the status or use a bounded host-time retry cadence that never advances gameplay.


### CR-009 Transactional ownership safety

**Area:** Transactional ownership safety. **Priority:** P3. **Status:** retain. **Confidence:** source and full suite.

**Observed:** Economy, crafting, stash transfers, presets and bulk disposal validate first, persist once, and roll back owned state on failure. Saved readers cannot overwrite newer character state.

**Issue or improvement:** Item identity and rollback are strong foundations for future economy work. Optimizing writes must retain funds, capacity, vitals and uniqueness contracts.

**Evidence:** `src/scriptfall/game/economy.py::execute`; `src/scriptfall/game/crafting.py::execute`; `src/scriptfall/game/item_safety.py`; `src/scriptfall/game/preset_equipment.py`; `src/scriptfall/persistence/repositories.py::save`.

**Suggested next step:** Keep independent-reader verification and injected commit failures for any new service operation.


### CR-010 Save migration and recovery

**Area:** Save migration and recovery. **Priority:** P3. **Status:** retain. **Confidence:** source fresh layout audit and full suite.

**Observed:** Schema 16 preflight checks SQLite integrity/references, backs up before upgrades, validates reconstructed content and routes bad saves to recovery. The fresh audit passed 23 current layouts.

**Issue or improvement:** Current-schema checks and real historical-writer tests provide useful coverage; a native upgrade/recovery experience still needs separate acceptance.

**Evidence:** `src/scriptfall/persistence/database.py::preflight`; `src/scriptfall/persistence/migrations.py`; `src/scriptfall/persistence/mappers.py::validate`; `tools/save_layouts.py`; `tests/test_persistence.py`.

**Suggested next step:** Preserve historical migrations and test upgrade/recovery using copies of the actual release inputs.


### CR-011 Trusted Python execution boundary

**Area:** Trusted Python execution boundary. **Priority:** P2. **Status:** open. **Confidence:** source.

**Observed:** Scripts execute ordinary local Python in the host process. The default 0.1-second/20,000-line budget uses tracing and a POSIX main-thread timer when available.

**Issue or improvement:** This is an explicitly trusted-code model. It does not isolate filesystem/native work, and timer protection differs if there is an existing interval timer or a different host thread.

**Evidence:** `src/scriptfall/scripting/runtime.py::execution_budget/reload`; `SCRIPTING.md`.

**Suggested next step:** Keep trust and budget explanations visible for shared scripts; evaluate process isolation if untrusted imports become a supported product requirement.


### CR-012 Callback and host latency evidence

**Area:** Callback and host latency evidence. **Priority:** P2. **Status:** open. **Confidence:** historical failures current fresh suite pass.

**Observed:** The fresh single-worker macOS suite passes with unchanged budgets. Maintenance separates observation preparation from timed user work and defers automatic GC; earlier failed deadline receipts remain recorded.

**Issue or improvement:** A passing suite does not establish native frame tails under dense combat, saving, editing and scripting. last_execution_ms includes preparation as well as callback work.

**Evidence:** `src/scriptfall/scripting/runtime.py::_execute`; `src/scriptfall/ui/app.py::accumulator`; `tools/observation_profile.py`; `docs/reviews/2026-10-07/MAINTENANCE.md`.

**Suggested next step:** Capture separate host preparation/callback/commit/frame p95/p99 under representative load; retain original failure evidence.


### CR-013 Script command batching

**Area:** Script command batching. **Priority:** P3. **Status:** retain. **Confidence:** source and full suite.

**Observed:** Script commands stage in a ContextVar batch and commit only after successful execution; queue/batch capacity is 128. Errors and execution limits discard submitted intentions.

**Issue or improvement:** This prevents partial gameplay commands from broken callbacks. Reads within the batch are a single immutable pre-command state, which new script authors must understand.

**Evidence:** `src/scriptfall/game/commands.py::command_batch/CommandQueue`; `src/scriptfall/scripting/observations.py`; `src/scriptfall/scripting/runtime.py::_execute`.

**Suggested next step:** Retain batch atomicity and teach that submitting equipment or purchases does not update facts within that same callback.


### CR-014 Editor size and undo repairs

**Area:** Editor size and undo repairs. **Priority:** P3. **Status:** verified repair. **Confidence:** source and full suite.

**Observed:** Editor and runtime share a 256 KiB UTF-8 limit. Undo/redo now stores deltas with combined limits of 100 edits and 1 MiB of retained strings.

**Issue or improvement:** The earlier Unicode size mismatch and full-buffer snapshot growth are repaired. These limits describe retained edit text, rather than total process memory.

**Evidence:** `src/scriptfall/scripting/limits.py`; `src/scriptfall/ui/editor.py::_validate_size/_edit/_trim_history`; `tests/test_followup_repairs.py`.

**Suggested next step:** Keep CJK boundary, large replacement and external oversize-file recovery checks.


### CR-015 Editor external work preservation

**Area:** Editor external work preservation. **Priority:** P3. **Status:** retain. **Confidence:** source and full suite.

**Observed:** Code files use atomic replacement, dirty-buffer guards and an external-change conflict. Hiding the Programming Window keeps the unsaved buffer.

**Issue or improvement:** The implementation protects a valuable part of the player experience: authored code. Native composition/clipboard and actual focus routing have a different acceptance boundary.

**Evidence:** `src/scriptfall/ui/editor.py::save/refresh`; `src/scriptfall/ui/exit_guard.py`; `src/scriptfall/ui/programming_window.py::close`.

**Suggested next step:** Retain guards and validate physical keyboard/IME, external edits and quit recovery on source and frozen hosts.


### CR-016 Movement and navigation bounds

**Area:** Movement and navigation bounds. **Priority:** P3. **Status:** retain. **Confidence:** source and full suite.

**Observed:** Navigation caches per actor, uses weak world/map identities, retries identical failures after 0.25 simulation seconds and bounds exploration caches.

**Issue or improvement:** These control stale-world retention and repeated searches. Corridor/minion congestion and worst-case search responsiveness still need visible play and profiling.

**Evidence:** `src/scriptfall/game/dungeon/navigation.py::Navigator/exploration_goal`; `src/scriptfall/game/dungeon/pathfinding.py`; `src/scriptfall/game/minions.py::update`.

**Suggested next step:** Keep invalidation tests and profile dense rooms with three summons and simultaneous pursuers.


### CR-017 Central integration modules

**Area:** Central integration modules. **Priority:** P3. **Status:** opportunity. **Confidence:** source inventory.

**Observed:** Simulation and scripting API are each about 1,000 lines; the 723-line UI host coordinates focus, events, overlays, lifecycle and rendering. Smaller mechanics/service modules already exist.

**Issue or improvement:** The integration surface is large enough for ordering regressions and unrelated feature edits to meet in the same files. File length alone is not a defect.

**Evidence:** `src/scriptfall/game/simulation.py`; `src/scriptfall/scripting/api.py`; `src/scriptfall/ui/app.py`.

**Suggested next step:** Extract narrow lifecycle/input/render coordinators only when their contracts are clear; retain existing behavior and avoid a broad rewrite.


### CR-018 Runtime asset containment repair

**Area:** Runtime asset containment repair. **Priority:** P3. **Status:** verified repair. **Confidence:** source and full suite.

**Observed:** Assets.path now resolves paths and rejects traversal or symlinks escaping the asset root, matching build validation.

**Issue or improvement:** The earlier runtime/build discrepancy is closed for source. Future custom manifests also need schema/content validation before decoding.

**Evidence:** `src/scriptfall/ui/assets.py::path`; `tools/build_release.py::validate_assets`; `tests/test_followup_repairs.py`.

**Suggested next step:** Retain path tests and validate all asset content identities during packaging.


### CR-019 Render and telemetry bounds

**Area:** Render and telemetry bounds. **Priority:** P3. **Status:** retain. **Confidence:** source.

**Observed:** Logs, detailed events, corpses, notices and VFX use bounded buffers; monotonic event IDs and lifetime death counts support consumers after detail eviction.

**Issue or improvement:** This avoids several obvious long-session caches growing indefinitely. The independent loot-death set and complete persistent history remain exceptions.

**Evidence:** `src/scriptfall/game/events.py::EventBuffer`; `src/scriptfall/game/simulation.py::__init__`; `src/scriptfall/ui/presentation.py::Presentation`.

**Suggested next step:** Inventory every retained collection during a long-session soak instead of assuming bounded events imply bounded session memory.


### CR-020 Legacy full bot and Seal Breaker

**Area:** Legacy full bot and Seal Breaker. **Priority:** P2. **Status:** open. **Confidence:** fresh runner failure and terminal-state reproduction.

**Observed:** Legacy scripts/player.py failed its seed-5 Warrior 18,000-tick runner check. A separate diagnostic reproduced zero completed runs with exploration complete, no live enemies, boss defeated and all three seals unused; runtime_error was empty.

**Issue or improvement:** The preserved legacy entry point is not a general completion policy for the current objective roster. Its all-three-classes docstring also predates the nine-class catalog.

**Evidence:** `scripts/player.py::dungeon_activity/update`; `scripts/examples/08_full_bot.py::dungeon_activity`; `src/scriptfall/game/dungeon/objectives.py`; `build/validation/current-review/legacy-diagnostic.json`.

**Suggested next step:** Keep preservation of existing user scripts separate from shipped example support; update the shipped legacy policy or clearly scope its objective/loadout requirements.


## Gameplay and game design

53 records.


### CR-021 Unequal class content depth

**Area:** Unequal class content depth. **Priority:** P2. **Status:** open. **Confidence:** fresh catalog enumeration.

**Observed:** Warrior/Ranger/Mage have 9 actives and 9 passives; Rogue/Martial Artist 9 and 11; Summoner/Knight/Barbarian/Assassin 5 and 4. Starter grants are respectively 4, 6 and 2.

**Issue or improvement:** There are nine playable classes, but their available build choice spaces differ substantially. Raw counts do not prove power imbalance.

**Evidence:** `src/scriptfall/game/classes.py::CLASSES`; `src/scriptfall/game/skills.py::CLASS_ACTIVES/CLASS_PASSIVES`.

**Suggested next step:** Compare viable distinct rotations and defensive/resource options per class, then expand specific missing roles rather than equalize counts mechanically.


### CR-022 Class mechanics as the core attraction

**Area:** Class mechanics as the core attraction. **Priority:** P3. **Status:** opportunity. **Confidence:** source.

**Observed:** Rogue Combo/poison, Martial Flow/counter, Summoner owned minions/orders, Knight committed Guard/Sanctuary, Barbarian Fury/Berserk and Assassin prepared Mark use different conditions and payoffs.

**Issue or improvement:** These provide stronger replay reasons than catalog size alone. Several distinctions are difficult to discover from a generic nearest-enemy attack starter.

**Evidence:** `src/scriptfall/game/combat/mechanics.py`; `src/scriptfall/game/minions.py`; `src/scriptfall/game/combat/assassin.py`; `src/scriptfall/game/combat/barbarian.py`.

**Suggested next step:** Create one short visible first-fight teaching sequence per class and ask new players to explain the resource and payoff afterward.


### CR-023 Four shared active and passive slots

**Area:** Four shared active and passive slots. **Priority:** P2. **Status:** open. **Confidence:** source balance hypothesis.

**Observed:** Exactly four slots hold both active and passive skills; ordinary attack remains available outside the slots.

**Issue or improvement:** Each passive competes against a complete active capability. Wide passive catalogs do not establish that passive-inclusive builds are worth the opportunity cost.

**Evidence:** `src/scriptfall/game/combat/actions.py::SkillBook`; `src/scriptfall/game/skills.py::SkillCategory`.

**Suggested next step:** Compare legal 4-active, 3+1 and 2+2 builds on clear time, survival, sustain and input effort before changing slot rules.


### CR-024 Skill point specialization and experiment friction

**Area:** Skill point specialization and experiment friction. **Priority:** P3. **Status:** opportunity. **Confidence:** source formula.

**Observed:** Level 40 supplies 80 Skill Points. A rank-10 skill costs 19 total points, less its free starter grant where applicable; unequipped learned skills still consume the budget.

**Issue or improvement:** Four near-max skills use most of the budget, promoting focused builds but making alternative experiments depend on town respec or recipes.

**Evidence:** `src/scriptfall/game/progression.py::SKILL_POINTS_PER_LEVEL`; `src/scriptfall/game/skills.py::RANK_POINT_COSTS`; `src/scriptfall/game/combat/actions.py::investment_cost`.

**Suggested next step:** Keep transparent accounting and free respec; measure recipe/respec time when swapping between two viable builds.


### CR-025 Rank pacing and later numeric rewards

**Area:** Rank pacing and later numeric rewards. **Priority:** P3. **Status:** open. **Confidence:** source.

**Observed:** Ranks 1-5 retain low gates and one-point costs; ranks 6-10 require levels 21/25/30/35/40 and increasingly expensive points. Discrete hit/area/chain milestones stop at rank 5.

**Issue or improvement:** Later investments mainly improve damage, duration and efficiency. Their value may be harder to feel while XP accelerates through the same level band.

**Evidence:** `src/scriptfall/game/skills.py::RANK_LEVELS/RANK_POINT_COSTS/SkillDefinition.at_rank`.

**Suggested next step:** Test whether upgrade previews and actual fights communicate marginal value; add behavioral milestones only to builds that need them.


### CR-026 Attribute tradeoff readability

**Area:** Attribute tradeoff readability. **Priority:** P3. **Status:** open. **Confidence:** source balance hypothesis.

**Observed:** Normal levels earn 39 attribute points; primary stat contributes half its value to Attack Power and allocations also add class-specific health, armor, crit or resource benefits.

**Issue or improvement:** Primary-stat habit can obscure useful utility allocations. No inspected formula or one automated allocation policy proves an optimal universal choice.

**Evidence:** `src/scriptfall/game/attributes.py::PROFILES/preview_allocation`; `src/scriptfall/game/stats.py::calculate_stats`.

**Suggested next step:** Present class-specific outcomes clearly and compare survivability/resource alternatives at identical gear and skill investments.


### CR-027 Talent breadth and weighted choices

**Area:** Talent breadth and weighted choices. **Priority:** P3. **Status:** open. **Confidence:** source.

**Observed:** Each class has two ordered three-node paths, with costs 1/1/2. Six points arrive at levels 20/24/28/32/36/40.

**Issue or improvement:** A capped character can finish one path and take the first two nodes of the other. This creates a real capstone choice, but a shallow tree with heavy prerequisite structure.

**Evidence:** `src/scriptfall/game/talents.py::GRANT_LEVELS/_ROWS/validate_allocations`.

**Suggested next step:** Measure whether both capstones lead to distinct viable play; improve weak choices before adding more nodes.


### CR-028 Discount-heavy Talent identity

**Area:** Discount-heavy Talent identity. **Priority:** P3. **Status:** opportunity. **Confidence:** source catalog.

**Observed:** Many Talent nodes change resource discounts, durations or short next-cast sequence windows on existing skills rather than introduce new actions.

**Issue or improvement:** Talents reinforce class rotations, but their impact can be subtle and easy to mistake for another generic stat layer.

**Evidence:** `src/scriptfall/game/talents.py::_ROWS/prepare/committed`.

**Suggested next step:** Give capstone triggers deliberate feedback and explain the changed decision in plain player language.


### CR-029 Tier permission versus combat readiness

**Area:** Tier permission versus combat readiness. **Priority:** P2. **Status:** open. **Confidence:** source.

**Observed:** Tier 2 unlocks at character level 4 with enemies level 9-11; Tier 7 at 20 with enemies 34-36; Tier 10 at 35 with enemies 49-51.

**Issue or improvement:** Unlocking a tier grants access rather than establishing readiness. The displayed gaps can mislead players about threat or encourage premature escalation.

**Evidence:** `src/scriptfall/game/difficulty.py::DUNGEON_TIERS`; `src/scriptfall/ui/app.py::tier selection`.

**Suggested next step:** Show access and approximate threat separately; measure the first unlocked run across classes and conservative/aggressive policies.


### CR-030 XP acceleration across progression

**Area:** XP acceleration across progression. **Priority:** P2. **Status:** open. **Confidence:** source formula and historical hypothesis.

**Observed:** XP requirements grow linearly from 100 by 40 per level. Rewards multiply monster level, tier and elite status; upper tiers retain 80% extra-elite chance.

**Issue or improvement:** The later loop can compress the time players spend using new ranks and Talents. Historical F27 timings are automated simulation time, not first-hour human pacing.

**Evidence:** `src/scriptfall/game/progression.py::XP_TABLE`; `src/scriptfall/game/difficulty.py::xp_reward/DUNGEON_TIERS`; `docs/releases/v0.4.0/FEATURE_F27_REPORT.md`.

**Suggested next step:** Measure time at each level band and number of meaningful build decisions for manual and automated sessions separately.


### CR-031 Early Ranger spacing sensitivity

**Area:** Early Ranger spacing sensitivity. **Priority:** P2. **Status:** open. **Confidence:** attributed historical observation not freshly rerun.

**Observed:** F27 records two early Tier-2 deaths for Ranger seed 27101 under its mechanic policy and none under a conservative same-seed comparison.

**Issue or improvement:** This flags policy/spacing/mobility interaction rather than proving Ranger is universally too weak. A bot that approaches danger does not model human kiting.

**Evidence:** `tools/f27_measurements.py::Policy`; `docs/releases/v0.4.0/FEATURE_F27_REPORT.md`.

**Suggested next step:** Playtest early Ranger at multiple seeds and record spacing, resource starvation, movement intent and avoidable damage before coefficient changes.


### CR-032 Finite Paragon profile

**Area:** Finite Paragon profile. **Priority:** P3. **Status:** open. **Confidence:** source.

**Observed:** Paragon unlocks at level 40 and caps at 20. Twenty points compete against forty possible investments in HP, armor, max resource and regeneration.

**Issue or improvement:** The finite choice supports resource/durability tuning, but adds no new active mechanic and eventually ceases to reward XP.

**Evidence:** `src/scriptfall/game/paragon.py::PARAGON_CAP/NODES/XP_TABLE`.

**Suggested next step:** State the finish line clearly and assess whether collections/mastery/alternate builds provide sufficient motivation after cap.


### CR-033 Trial access prerequisite

**Area:** Trial access prerequisite. **Priority:** P3. **Status:** open. **Confidence:** source.

**Observed:** Trials require level 20 and a completed normal Tier 7, then unlock sequentially through 15. Completing higher normal tiers does not substitute for Tier 7.

**Issue or improvement:** Players who jump to Tier 8 or above can face a surprising lower-tier completion chore to unlock Trials.

**Evidence:** `src/scriptfall/game/challenges.py::available_challenges`; `src/scriptfall/persistence/mappers.py::restore`.

**Suggested next step:** Surface the exact prerequisite and test whether the requirement should accept higher completed tiers without breaking saved unlocks.


### CR-034 Trial structural novelty

**Area:** Trial structural novelty. **Priority:** P2. **Status:** open. **Confidence:** source design hypothesis.

**Observed:** Trials reuse Tier-7 geometry and scaling, add enemy levels, elites, fewer shrines and bounded density after Trial 10; normal objective variation is disabled.

**Issue or improvement:** The fifteen-step ladder adds difficulty but less structural novelty than its count suggests. Later repeats rely heavily on the same bosses and room logic.

**Evidence:** `src/scriptfall/game/challenges.py::modify_layout`; `src/scriptfall/game/dungeon/objectives.py::initialize`; `src/scriptfall/game/dungeon/density.py`.

**Suggested next step:** Compare repeated-Trial motivation and add distinct encounter goals/mechanics where numerical pressure becomes repetitive.


### CR-035 Mutator rewards after caps

**Area:** Mutator rewards after caps. **Priority:** P2. **Status:** open. **Confidence:** source.

**Observed:** Trials roll zero to three of six mutators. The explicit reward is completion combat XP plus 5% per challenge point; it does not directly improve loot quality.

**Issue or improvement:** After level and Paragon caps the advertised XP premium has no progression value, while its resource, healing and defense constraints remain.

**Evidence:** `src/scriptfall/game/dungeon/mutators.py::select/reward_percent/reward_bonus`; `src/scriptfall/game/dungeon/interactions.py::exit`; `src/scriptfall/game/paragon.py`.

**Suggested next step:** Define what makes capped mutator runs desirable: mastery records, targeted rewards or an explicit optional challenge endpoint.


### CR-036 Class-relative mutator severity

**Area:** Class-relative mutator severity. **Priority:** P3. **Status:** open. **Confidence:** source balance hypothesis.

**Observed:** Drought reduces passive regeneration but leaves hit generation unchanged; Ironclad adds armor against physical damage; Thin Vials affects potion-dependent survival.

**Issue or improvement:** The same challenge-point cost can impose very different constraints on physical, elemental and hit-generation classes.

**Evidence:** `src/scriptfall/game/dungeon/mutators.py::MUTATORS/apply_enemy`; `src/scriptfall/game/simulation.py::sync_effect_stats`; `src/scriptfall/game/combat/damage.py`.

**Suggested next step:** Compare paired mutator runs by class/build before treating challenge points as a uniform difficulty scale.


### CR-037 Progression endpoints and replay purpose

**Area:** Progression endpoints and replay purpose. **Priority:** P2. **Status:** open. **Confidence:** source design hypothesis.

**Observed:** Normal level ends at 40, Paragon at 20, normal tiers at 10 and sequential Trials at 15. Other replay incentives are gear, procedures, classes and strategy refinement.

**Issue or improvement:** The endpoint is coherent for a finite game, but long-term motivation depends on those experiences being meaningfully different and obtainable.

**Evidence:** `src/scriptfall/game/progression.py`; `src/scriptfall/game/paragon.py`; `src/scriptfall/game/challenges.py`; `ROADMAP.md`.

**Suggested next step:** Choose and communicate a finite mastery/collection goal; measure replay interest before increasing numerical caps.


### CR-038 Later-class Legendary acquisition repair

**Area:** Later-class Legendary acquisition repair. **Priority:** P3. **Status:** verified repair. **Confidence:** fresh loot sample source and full suite.

**Observed:** All nine classes now receive eligible natural Legendaries. A fresh level-40 boss-table sample of 2,000 equipment results per class produced 387-412 Legendaries per class, including all four later classes.

**Issue or improvement:** The former Rare conversion is repaired. This fixture proves eligibility/output, not the time a new player needs to obtain a useful power.

**Evidence:** `src/scriptfall/game/items/loot.py::roll_loot`; `src/scriptfall/game/items/powers.py::eligible`; `tests/test_loot_chase.py`.

**Suggested next step:** Keep acquisition-to-extraction/library/crafting tests and measure first useful Legendary in a natural campaign.


### CR-039 Natural power breadth differs by class

**Area:** Natural power breadth differs by class. **Priority:** P3. **Status:** open. **Confidence:** source catalog.

**Observed:** The power catalog has 33 definitions; the later four classes each have two dedicated powers while the older classes have broader catalogs.

**Issue or improvement:** An equal Legendary rarity rate does not give equal build variety or duplicate chase. Older-class players may wait longer for a specific power while newer classes have fewer identities.

**Evidence:** `src/scriptfall/game/items/powers.py::LEGENDARY_POWERS`; `src/scriptfall/game/items/loot.py::roll_loot`.

**Suggested next step:** Measure useful first drops, duplicates and distinctly supported builds per class rather than normalize catalog totals.


### CR-040 Item level and attainable power ceiling

**Area:** Item level and attainable power ceiling. **Priority:** P2. **Status:** open. **Confidence:** source.

**Observed:** All 26 bases have fixed modifiers and required level 1. Affix tiers top out at item levels 20 or 40; Trial drops can reach 67.

**Issue or improvement:** Higher displayed item level above the relevant affix ceiling often raises sale value without improving base/affix power. The number can overpromise an upgrade.

**Evidence:** `src/scriptfall/game/items/definitions.py::BASE_ITEMS`; `src/scriptfall/game/items/affixes.py::affix`; `src/scriptfall/game/challenges.py::MAX_ITEM_LEVEL`.

**Suggested next step:** Explain item level as eligibility and use actual tier/stat comparisons; assess whether late rewards need another meaningful differentiator.


### CR-041 Class-neutral weapon identity

**Area:** Class-neutral weapon identity. **Priority:** P3. **Status:** open. **Confidence:** source.

**Observed:** Equipment rules enforce slot/type compatibility rather than class weapon restrictions; Attack Power feeds physical attacks, spells and summons.

**Issue or improvement:** A caster can benefit from a generic melee weapon without its weapon category changing the spell. Appearance and class fantasy can diverge from optimal stats.

**Evidence:** `src/scriptfall/game/items/definitions.py`; `src/scriptfall/game/equipment.py::equip`; `src/scriptfall/game/combat/damage.py::calculate_damage`; `src/scriptfall/game/minions.py::stats`.

**Suggested next step:** Decide whether flexible gear is intentional; communicate its function or add class-expression opportunities without arbitrary lockouts.


### CR-042 Base variant choice and dominance

**Area:** Base variant choice and dominance. **Priority:** P3. **Status:** opportunity. **Confidence:** source balance hypothesis.

**Observed:** Six paired base variants trade established stats for attack speed, HP, armor or regeneration; ordinary Battle Axe/Long Bow also offer more base Attack Power than Sword/Short Bow.

**Issue or improvement:** The variants add sidegrades, while some ordinary bases look numerically preferable when class/type eligibility does not matter. Actual power eligibility and affix pools complicate dominance.

**Evidence:** `src/scriptfall/game/items/definitions.py::BASE_ITEMS`; `src/scriptfall/game/items/loot.py::BASE_VARIANTS`; `src/scriptfall/game/items/affixes.py`.

**Suggested next step:** Compare attainable final stats and powers for each same-slot base, including low- and high-level utility needs.


### CR-043 Enhancement marginal value

**Area:** Enhancement marginal value. **Priority:** P3. **Status:** open. **Confidence:** source.

**Observed:** Guaranteed +5 scales only original base modifiers by 50%; it leaves affixes, powers and Set hooks unchanged. Costs vary by rarity, step and clamped eligibility level.

**Issue or improvement:** Affix-heavy high-level items can receive modest gains despite an expensive-looking upgrade. Different bases yield different practical benefit at the same cost band.

**Evidence:** `src/scriptfall/game/enhancement.py::enhanced_base_stats/enhancement_cost`; `src/scriptfall/ui/enhance.py`.

**Suggested next step:** Show final-stat change per cost and measure enhancement decisions across health, damage and speed bases.


### CR-044 Set category dilution

**Area:** Set category dilution. **Priority:** P2. **Status:** open. **Confidence:** source formula and fresh sample.

**Observed:** Each class has two four-piece Sets. Set selection uses 4% of non-Legendary equipment results and chooses among eight class pieces. The fresh boss fixture produced 53-70 Set items per 2,000 equipment results.

**Issue or improvement:** Adding a second identity increases variety while delaying completion of a chosen identity. More frequent boss Legendaries also reserve outcomes from Set conversion.

**Evidence:** `src/scriptfall/game/items/loot.py::classify_set_drop/LOOT_PROFILES`; `src/scriptfall/game/items/sets.py::EQUIPMENT_SETS`.

**Suggested next step:** Measure median and 90th/99th-percentile runs to two/four pieces for a chosen Set; distinguish equipment rolls from completed runs.


### CR-045 Set duplicate tails

**Area:** Set duplicate tails. **Priority:** P2. **Status:** open. **Confidence:** source.

**Observed:** Set draws ignore already owned/missing pieces; there is no targeted recipe or pity counter. Four pieces of a particular Set compete with four pieces of the alternative.

**Issue or improvement:** Duplicate streaks can delay the fourth-piece mechanic and consume storage even when the average acquisition rate looks reasonable.

**Evidence:** `src/scriptfall/game/items/loot.py::classify_set_drop`; `src/scriptfall/game/items/sets.py`; `src/scriptfall/game/crafting.py`.

**Suggested next step:** Collect duplicate-tail evidence and consider a bounded targeting/exchange mechanism if the tail harms build access.


### CR-046 Set and Legendary opportunity cost

**Area:** Set and Legendary opportunity cost. **Priority:** P3. **Status:** open. **Confidence:** source.

**Observed:** Sets use Rare pieces in helmet/chest/gloves/boots, with cumulative 2/3/4 thresholds within one identity; Set pieces cannot carry Legendary powers.

**Issue or improvement:** Sets and powered armor compete for those slots. Numerical stat comparison alone cannot communicate losing a hook, completing a threshold or breaking an identity.

**Evidence:** `src/scriptfall/game/items/sets.py`; `src/scriptfall/game/crafting.py::ApplyLegendaryPower`; `src/scriptfall/game/equipment.py::compare_item`.

**Suggested next step:** Add a factual before/after list of active Set thresholds and power activations beside stat deltas.


### CR-047 Second Set routing and payoff

**Area:** Second Set routing and payoff. **Priority:** P3. **Status:** opportunity. **Confidence:** source catalog.

**Observed:** Second Sets use class-specific primer/follow-up opportunities; several rewards extend a window, range or radius rather than merely raise damage.

**Issue or improvement:** This is a useful route to different play. It also introduces short sequence requirements that players must notice and intentionally consume.

**Evidence:** `src/scriptfall/game/items/sets.py::SECOND_SET_ROUTES`; `src/scriptfall/game/combat/sets.py::committed/prepare`.

**Suggested next step:** Expose earned/consumed Set opportunities distinctly and test each route with legal four-slot builds and attainable gear.


### CR-048 Reroll commitment and scaling costs

**Area:** Reroll commitment and scaling costs. **Priority:** P3. **Status:** open. **Confidence:** source.

**Observed:** Rerolling locks one affix slot per item and offers up to three deterministic replacements of the same prefix/suffix kind; costs scale with 1 + reroll_count.

**Issue or improvement:** This creates item commitment and a material sink, but poor early slot selection can constrain a valuable item and repeated costs can obscure marginal benefit.

**Evidence:** `src/scriptfall/game/crafting.py::reroll_options/reroll_cost/execute`; `src/scriptfall/ui/forge.py`.

**Suggested next step:** Explain the permanent slot choice before the first reroll and show the next cost/retained affixes in the confirmation.


### CR-049 Legendary extraction and replacement choices

**Area:** Legendary extraction and replacement choices. **Priority:** P3. **Status:** opportunity. **Confidence:** source.

**Observed:** Salvage destroys a Legendary while unlocking its power and yielding essence. Replacement needs an eligible Legendary and one essence; identical equipped powers do not stack.

**Issue or improvement:** The library makes discoveries reusable, but the first useful drop forces a wear-versus-destroy decision and duplicate behavior needs explicit feedback.

**Evidence:** `src/scriptfall/game/crafting.py::SALVAGE_YIELDS/POWER_COST/execute`; `src/scriptfall/game/combat/legendary.py::sync`.

**Suggested next step:** Teach extraction with a preview of lost gear, new library fact and replacement eligibility; show inactive duplicates consistently.


### CR-050 Potion onboarding and survival

**Area:** Potion onboarding and survival. **Priority:** P2. **Status:** open. **Confidence:** source.

**Observed:** Fresh characters have zero potions. The Merchant sells only Health Potion at 15 Gold, stack five, 30-second cooldown and 30% max-HP healing, reduced to 24% under Thin Vials.

**Issue or improvement:** Initial survival depends on discovering and funding the town purchase; later price is small relative to scaled income. Availability and cooldown may dominate class learning.

**Evidence:** `src/scriptfall/game/consumables.py::CONSUMABLES`; `src/scriptfall/game/economy.py::OFFERS`; `src/scriptfall/persistence/mappers.py::SaveState`.

**Suggested next step:** Observe the first potion purchase and first low-health decision; decide whether a starter gift or explicit lesson better fits the intended challenge.


### CR-051 Late Gold utility

**Area:** Late Gold utility. **Priority:** P2. **Status:** open. **Confidence:** source and attributed historical hypothesis.

**Observed:** Kills and sales scale Gold with enemy/item level. Equipment offers and potions have fixed prices, enhancement caps at +5, and rerolls/power replacement spend materials.

**Issue or improvement:** Gold can lose decision value after basic gearing. Historical F27 large balances support this question but do not prove it across all play styles.

**Evidence:** `src/scriptfall/game/items/system.py::monster_died`; `src/scriptfall/game/economy.py::sell_price/OFFERS`; `src/scriptfall/game/enhancement.py`; `docs/releases/v0.4.0/FEATURE_F27_REPORT.md`.

**Suggested next step:** Measure income, retained balances and purchase/enhancement consumption across natural uncapped/capped sessions before adding sinks.


### CR-052 Merchant equipment breadth

**Area:** Merchant equipment breadth. **Priority:** P3. **Status:** open. **Confidence:** source.

**Observed:** The shop stocks only level-1 Iron Helmet, Copper Ring and Oak Staff plus Health Potion.

**Issue or improvement:** It fills a few starter gaps but gives little later gearing choice or comparable starter convenience for each class.

**Evidence:** `src/scriptfall/game/economy.py::OFFERS`.

**Suggested next step:** Decide whether this is a tutorial shop or a continuing service; tune stock only against a measured missing player need.


### CR-053 Sale versus salvage valuation

**Area:** Sale versus salvage valuation. **Priority:** P3. **Status:** opportunity. **Confidence:** source.

**Observed:** Sale price multiplies rarity by item level; salvage yield depends on rarity alone. Enhancement and Set membership do not increase ordinary sale/salvage formulas.

**Issue or improvement:** High-level junk is relatively better for Gold while low-level duplicates can still provide useful fixed materials. Invested gear can return little of its enhancement cost.

**Evidence:** `src/scriptfall/game/economy.py::sell_price`; `src/scriptfall/game/crafting.py::SALVAGE_YIELDS`; `src/scriptfall/game/item_safety.py::preview_batch`.

**Suggested next step:** Keep exact quotes visible and test whether players understand the two currencies and sunk investment.


### CR-054 Death and reload incentives

**Area:** Death and reload incentives. **Priority:** P2. **Status:** open. **Confidence:** source design hypothesis.

**Observed:** Death returns to town with full vitals while retaining XP and owned items and discarding ground loot. Continue/restart also restore in town with full HP/resource.

**Issue or improvement:** This supports forgiving experimentation, but partial-run farming or relaunching for recovery can compete with completion. No profitable abuse is asserted from this inspection.

**Evidence:** `src/scriptfall/game/simulation.py::recover_from_death`; `src/scriptfall/persistence/mappers.py::restore`; `src/scriptfall/application.py::restart`.

**Suggested next step:** Compare completion versus partial-run rewards and record recovery behavior in natural play; preserve the intended forgiving identity.


### CR-055 Attack speed affects all skill cooldowns

**Area:** Attack speed affects all skill cooldowns. **Priority:** P2. **Status:** open. **Confidence:** source balance hypothesis.

**Observed:** New skill cooldown equals base cooldown times (1 - CDR) divided by Attack Speed. CDR caps at 75%; Attack Speed has no global upper cap.

**Issue or improvement:** Attack Speed improves more than ordinary attacks, including spells and defensive action frequency. This can give speed affixes unusually broad value; duration limits prevent some permanent defenses.

**Evidence:** `src/scriptfall/game/combat/actions.py::skill_cooldown/prepare_skill`; `src/scriptfall/game/stats.py::calculate_stats`.

**Suggested next step:** Measure marginal speed versus damage/resource/defense value and clarify its all-skill meaning in UI labels.


### CR-056 Ordinary attacks resolve immediately

**Area:** Ordinary attacks resolve immediately. **Priority:** P3. **Status:** open. **Confidence:** source design tradeoff.

**Observed:** Many player/enemy ordinary ranged hits resolve when range/sight permit, while presentation now shows immediate traces and impacts. Warned specials resolve after their preparation.

**Issue or improvement:** Reactive defense belongs primarily to special warnings; ordinary arrows are avoided through preemptive spacing or an already active Evade window.

**Evidence:** `src/scriptfall/game/combat/actions.py::cast_skill`; `src/scriptfall/game/simulation.py::_enemy_attack`; `src/scriptfall/ui/presentation.py::draw_effects`.

**Suggested next step:** Teach the distinction and test whether players can predict which cues still permit a reaction.


### CR-057 Evade categories and geometry

**Area:** Evade categories and geometry. **Priority:** P2. **Status:** open. **Confidence:** source.

**Observed:** Evade has two charges, four-second recharge, 40-unit movement and a 0.20-second direct-hit window. It validates known terrain; DoT and ground damage are not universally negated.

**Issue or improvement:** An apparent dodge action can disappoint players who expect all-damage immunity or try to move into undiscovered space/corridors.

**Evidence:** `src/scriptfall/game/evade.py`; `src/scriptfall/game/simulation.py::_evade/enemy_damage`.

**Suggested next step:** Use category-specific feedback and playtest timing/blocked movement without widening immunity by assumption.


### CR-058 Elemental defensive asymmetry

**Area:** Elemental defensive asymmetry. **Priority:** P3. **Status:** open. **Confidence:** source.

**Observed:** Armor mitigates physical damage; fire/cold have resistance ratings; poison/lightning have no equivalent resistance fields in calculate_damage.

**Issue or improvement:** Damage types have different defensive gearing options and sensitivity. Elemental names can imply a symmetry the rules do not implement.

**Evidence:** `src/scriptfall/game/combat/damage.py::calculate_damage`; `src/scriptfall/game/stats.py::Stats`.

**Suggested next step:** Communicate available mitigation and compare damage-type builds/enemies before adding new stats.


### CR-059 Poison and burn refresh rules

**Area:** Poison and burn refresh rules. **Priority:** P3. **Status:** open. **Confidence:** source.

**Observed:** Each target has one refreshable poison and one burn effect; reapplication replaces potency/duration while retaining the existing tick phase.

**Issue or improvement:** The system favors refresh uptime rather than stacking. A weaker reapplication can overwrite a stronger potency, which matters to mixed sequences and player expectations.

**Evidence:** `src/scriptfall/game/combat/mechanics.py::poison/burn`; `src/scriptfall/game/combat/effects.py::advance_effects`.

**Suggested next step:** Teach the refresh contract and compare stronger-versus-weaker reapplication in status-build guidance.


### CR-060 Basic attack rank outside slots

**Area:** Basic attack rank outside slots. **Priority:** P3. **Status:** open. **Confidence:** source.

**Observed:** Ordinary attack remains available when its starter skill is unslotted, but cast_skill uses the base rank-one definition in that case; its upgraded rank applies when slotted.

**Issue or improvement:** This preserves the slot tradeoff, but players may invest in a basic skill then unequip it without realizing the fallback attack loses the ranked definition.

**Evidence:** `src/scriptfall/game/combat/actions.py::cast_skill`; `src/scriptfall/game/simulation.py::tick`; `docs/gameplay/SKILL_SYSTEM.md`.

**Suggested next step:** Show the effective fallback attack rank/cost separately from the learned catalog rank.


### CR-061 Knight defensive commitment

**Area:** Knight defensive commitment. **Priority:** P3. **Status:** opportunity. **Confidence:** source.

**Observed:** Guard commits a frontal physical cone and slows movement; Sanctuary requires positional presence. Reduction, generated Resolve and duration are capped.

**Issue or improvement:** This provides tactical defense, but it is category/geometry dependent and a shield item is optional despite the name.

**Evidence:** `src/scriptfall/game/simulation.py::enemy_damage`; `src/scriptfall/game/combat/effects.py::knight_position_modifiers`; `src/scriptfall/game/skills.py::shield_guard/sanctuary`.

**Suggested next step:** Teach a side/back attack and ground hazard alongside frontal success; keep geometry and generated-Resolve cues visible.


### CR-062 Barbarian Fury starting state

**Area:** Barbarian Fury starting state. **Priority:** P3. **Status:** open. **Confidence:** source.

**Observed:** Barbarian has zero base passive Fury regeneration and generates on qualifying melee hits, but new/load/town restoration starts/refills resource to capacity.

**Issue or improvement:** The first fight can behave as a spender burst while later fights depend on generation. Early play may not teach the advertised generator loop.

**Evidence:** `src/scriptfall/game/combat/barbarian.py`; `src/scriptfall/game/simulation.py::__init__/recover_from_death`; `src/scriptfall/persistence/mappers.py::restore`.

**Suggested next step:** Test first versus sustained fights and explicitly explain starting Fury and the positive-hit generation cap.


### CR-063 Assassin deliberate mark consumption

**Area:** Assassin deliberate mark consumption. **Priority:** P3. **Status:** opportunity. **Confidence:** source.

**Observed:** Patient Mark prepares for one second then has a finite ready window; only a positive primary Assassin Cut/Precision Strike on the same target consumes it. Prepared Dart requires the preparing phase.

**Issue or improvement:** The mechanic offers timing identity but nearest-target fallback, automatic repeat attacks and short windows can cause accidental or missed consumption.

**Evidence:** `src/scriptfall/game/combat/assassin.py::consume_mark`; `src/scriptfall/game/combat/actions.py::cast_skill`; `src/scriptfall/ui/input.py::manual_target`.

**Suggested next step:** Teach prepare versus ready states and allow deliberate target control to remain readable under multiple enemies.


### CR-064 Summoner caps and control cost

**Area:** Summoner caps and control cost. **Priority:** P3. **Status:** open. **Confidence:** source balance hypothesis.

**Observed:** Summons cap at three total and two per type, inherit permanent owner stats with specific passive hooks, do not explore independently and disappear on map/build invalidation.

**Issue or improvement:** Bringing both summon types and a ward uses most of four slots. Resummoning and narrow corridors may impose extra management compared with other classes.

**Evidence:** `src/scriptfall/game/minions.py::TOTAL_CAP/TYPE_CAP/stats/reconcile/update`; `src/scriptfall/game/combat/actions.py::SkillBook`.

**Suggested next step:** Measure legal mixed-summon builds in narrow/open rooms and quantify resummon time, failed placements and resource demand.


### CR-065 Boss and theme breadth

**Area:** Boss and theme breadth. **Priority:** P2. **Status:** open. **Confidence:** source.

**Observed:** Four themes share two bosses and two tile/ambience families. Winding Ossuary and Ember Halls change topology but reuse Grave Warden/Ash Tyrant identities.

**Issue or improvement:** Four theme entries do not provide four distinct boss or visual experiences; long progression revisits the same two encounters.

**Evidence:** `src/scriptfall/game/dungeon/themes.py::DUNGEON_THEMES`; `src/scriptfall/game/monsters/definitions.py::MONSTERS`.

**Suggested next step:** Prioritize distinct telegraphed boss decisions or meaningful encounter arrangements over more theme names.


### CR-066 Monster role foundation

**Area:** Monster role foundation. **Priority:** P3. **Status:** opportunity. **Confidence:** source and suite.

**Observed:** The eighteen monster definitions include sixteen non-bosses: ordinary melee/ranged roles, warned mauler/brute slams, support Keeper/Cantor, skirmishers and Hexer zones. Elite modifiers compose finite threats.

**Issue or improvement:** This supports priority targeting and counterplay, but shared art and overlapping labels can hide the actual role differentiation.

**Evidence:** `src/scriptfall/game/monsters/definitions.py`; `src/scriptfall/game/monsters/archetypes.py`; `src/scriptfall/game/monsters/ai.py`.

**Suggested next step:** Playtest whether players identify support, reposition and ground-control roles before reading labels.


### CR-067 Boss warning and phase quality

**Area:** Boss warning and phase quality. **Priority:** P3. **Status:** opportunity. **Confidence:** source.

**Observed:** Grave Warden transitions at half HP, has a 1.2-second preparation and periodic cleave; Ash Tyrant has warned ground pressure/reposition. Special hazards expose bounded snapshot facts.

**Issue or improvement:** These create deliberate counterplay. Ordinary damage and crowded visuals can still make phase/reaction windows hard to read.

**Evidence:** `src/scriptfall/game/monsters/ai.py::boss_phase/hazards`; `tests/test_boss_counterplay.py`; `tools/boss_measurements.py`.

**Suggested next step:** Compare visible .3/.6-second reactions, melee/range and low-health scenes in native play, preserving factual warning timing.


### CR-068 Normal objective effort and payoff

**Area:** Normal objective effort and payoff. **Priority:** P2. **Status:** open. **Confidence:** source.

**Observed:** Normal runs choose Boss Hunt/Purge/Seal Breaker at 60/25/15. Purge requires initial hostiles; Seal Breaker requires activation and the boss. No separate objective-specific completion reward is implemented.

**Issue or improvement:** Objectives vary completion/traversal cost without an explicit matching payoff. A player optimizing fast loot may prefer Boss Hunt and find other objectives an arbitrary delay.

**Evidence:** `src/scriptfall/game/dungeon/objectives.py::initialize/refresh`; `src/scriptfall/game/dungeon/interactions.py::exit`.

**Suggested next step:** Measure completion time and reward per objective, including discovery time and leftover enemies, before adding bonuses.


### CR-069 Optional event risk and reward

**Area:** Optional event risk and reward. **Priority:** P3. **Status:** open. **Confidence:** source design hypothesis.

**Observed:** Blood Altar pays 25% HP for attack/loot; Cursed Cache and dangerous rooms add enemies; Wager pays a stake for a deterministic 50% chance of triple payout, yielding positive expected net Gold.

**Issue or improvement:** Forgiving recovery and known seeds can shift event value toward farming; positive expected Wager return makes affordability more important than long-run monetary risk.

**Evidence:** `src/scriptfall/game/dungeon/events.py::choose_event/event_rng/reward`; `src/scriptfall/game/simulation.py::recover_from_death`.

**Suggested next step:** Compare event engagement and reward rates across natural runs; assess predictable-seed behavior without asserting an unmeasured exploit.


### CR-070 Trial Chamber completion boundaries

**Area:** Trial Chamber completion boundaries. **Priority:** P3. **Status:** open. **Confidence:** source.

**Observed:** Trial Chamber requires remaining in its room through two waves; leaving fails and removes remaining guardians while preserving ordinary rewards already earned.

**Issue or improvement:** Automatic pursuit/mobility can cross an invisible room boundary and lose the completion reward. The physical rule is more precise than the generic stay-in-room text.

**Evidence:** `src/scriptfall/game/dungeon/events.py::update_events/fail_event`; `src/scriptfall/game/dungeon/generation.py::Room.contains`; `src/scriptfall/ui/dungeon_events.py`.

**Suggested next step:** Show the active room boundary and distinguish completion reward from already-earned drops.


### CR-071 Corridor topology and class value

**Area:** Corridor topology and class value. **Priority:** P3. **Status:** open. **Confidence:** source design hypothesis.

**Observed:** The generator uses one-cell L corridors and four-neighbor navigation. Themes vary room size/connections; carved extra connections can share corridors.

**Issue or improvement:** Bottlenecks affect melee area attacks, ranged sight and minion movement. Open-room theme profiles do not guarantee meaningful alternate routes.

**Evidence:** `src/scriptfall/game/dungeon/generation.py::DungeonGenerator.generate`; `src/scriptfall/game/dungeon/pathfinding.py::NEIGHBORS`; `src/scriptfall/game/dungeon/themes.py`.

**Suggested next step:** Analyze actual reachable routes/chokepoints across seeds and compare class experience in matched layouts.


### CR-072 Training transfer to live combat

**Area:** Training transfer to live combat. **Priority:** P3. **Status:** open. **Confidence:** source.

**Observed:** Town has an immortal no-reward dummy and a bounded ten-second API measurement that resets combat state; instrumentation includes resource/mechanic facts.

**Issue or improvement:** Stationary single-target DPS excludes incoming pressure, hazard movement, multi-target utility and sustained play after a fresh resource reset.

**Evidence:** `src/scriptfall/game/training.py`; `src/scriptfall/game/simulation.py::start_training/_record_damage`.

**Suggested next step:** Add optional pressure/AoE/sustain exercises or clearly explain what dummy numbers can and cannot compare.


### CR-073 World narrative and campaign arc

**Area:** World narrative and campaign arc. **Priority:** P3. **Status:** opportunity. **Confidence:** source content inspection.

**Observed:** The loop is functional town services, procedural themed runs, build progression and finite Trials. The inspected content catalogs define no story quest chain, narrative choices or character relationship progression.

**Issue or improvement:** For players motivated by authored goals rather than code/build mastery, the world supplies limited context or emotional stakes. This may be an intentional scope choice.

**Evidence:** `src/scriptfall/game/town.py::NPCS`; `src/scriptfall/game/dungeon/themes.py`; `src/scriptfall/game/dungeon/objectives.py`; `src/scriptfall/ui/release.py::LEARN`.

**Suggested next step:** Define the intended audience and, if needed, add lightweight milestones/lore that reinforce existing mechanics without a large quest-system expansion.


## UI UX and player experience

35 records.


### CR-074 Build detail vertical collisions

**Area:** Build detail vertical collisions. **Priority:** P1. **Status:** open. **Confidence:** fresh rendered reproduction and source.

**Observed:** The Mac-font Barbarian Build screenshot shows Berserk facts reaching y126 and Tags starting y128. Next-rank facts use nine-pixel row spacing with roughly eleven-pixel text ink.

**Issue or improvement:** Damage/resource facts and the Berserk drawback become difficult to read. Catalog presence and string assertions do not establish readable rendering.

**Evidence:** `src/scriptfall/ui/builds.py::BuildPanel.draw`; `build/validation/current-review/barbarian-build.png`.

**Suggested next step:** Lay out measured text blocks vertically with adequate row height; paginate or scroll excess detail. Add representative long-mechanic rendered geometry checks.


### CR-075 Build detail horizontal overflow

**Area:** Build detail horizontal overflow. **Priority:** P3. **Status:** open. **Confidence:** fresh font measurement.

**Observed:** Rank-ten Ice Lance renders Base damage 1.8x / 1 hits / +60% frost_slow at 239 pixels, exceeding the right detail column available width of 232 pixels.

**Issue or improvement:** The final characters are clipped on this actual Mac font. Fixed character-count wrapping does not reliably bound rendered width.

**Evidence:** `src/scriptfall/ui/builds.py::facts/draw`; `src/scriptfall/ui/fonts.py`; `build/validation/current-review/probes.json::build_text_overflow`.

**Suggested next step:** Wrap against font pixel width and the actual column rectangle; cover longest values, ranks and supported font fallbacks.


### CR-076 Town service label collisions

**Area:** Town service label collisions. **Priority:** P2. **Status:** open. **Confidence:** fresh rendered reproduction.

**Observed:** Character Stash and General Merchant labels overlap in all-class town screenshots; their NPC centers are only four cells apart and labels use a fixed offset.

**Issue or improvement:** Important services are hard to distinguish during the first session. The HUD F loot / I pack / B build help also clips at the right edge.

**Evidence:** `src/scriptfall/game/town.py::NPCS`; `src/scriptfall/ui/world.py::draw_world`; `build/validation/current-review/summoner-town.png`.

**Suggested next step:** Position service labels in measured non-overlapping boxes; shorten or wrap right-hand help and check the complete starter scene.


### CR-077 Competing world and HUD regions

**Area:** Competing world and HUD regions. **Priority:** P2. **Status:** open. **Confidence:** source layout inspection.

**Observed:** Class facts and mutators both start near y8/y20; boss bars occupy the top region. Effects y164 onward, objectives, Auto-Loot y184, interaction y195 and log y130-202 share the lower world area.

**Issue or improvement:** Individually bounded overlays can still obscure each other and threats when composed. Optional log and live event choices make the overlap worse.

**Evidence:** `src/scriptfall/ui/app.py::draw`; `src/scriptfall/ui/world.py::draw_world`; `src/scriptfall/ui/items.py::draw_ground_loot`; `src/scriptfall/ui/dungeon_events.py`.

**Suggested next step:** Define reserved regions and priority rules; render worst-case combinations of boss, objective, mutators, buffs, loot and event choices.


### CR-078 Locked exit guidance ignores unfinished objectives

**Area:** Locked exit guidance ignores unfinished objectives. **Priority:** P2. **Status:** open. **Confidence:** fresh reproduction and source.

**Observed:** A nearby locked exit says Boss defeat unlocks exit even when the boss is already defeated and all three seals remain unfinished.

**Issue or improvement:** The prompt gives an impossible next action and can make a successful fight look broken. Purge objectives can have the same mismatch.

**Evidence:** `src/scriptfall/ui/input.py::interaction_prompt`; `src/scriptfall/game/dungeon/objectives.py`; `build/validation/current-review/probes.json::unfinished_objective_exit_hint`.

**Suggested next step:** Derive the prompt from the current objective and missing conditions; distinguish boss, seals, purge and available exit.


### CR-079 Summoner help ignores remapped keys

**Area:** Summoner help ignores remapped keys. **Priority:** P3. **Status:** open. **Confidence:** fresh remapping reproduction and source.

**Observed:** Focus-minions successfully remaps to J, but the world renderer still displays G: focus pointer / H: regroup.

**Issue or improvement:** The visible instructions contradict supported preferences. A mostly generated control system still has a hardcoded class-specific exception.

**Evidence:** `src/scriptfall/ui/world.py::draw_world`; `src/scriptfall/ui/bindings.py`; `build/validation/current-review/probes.json::summoner_remapping`.

**Suggested next step:** Use KEYMAP.hint for class mechanic help and enumerate control hints during remap validation.


### CR-080 Target ring and actual targeting intent

**Area:** Target ring and actual targeting intent. **Priority:** P3. **Status:** open. **Confidence:** source.

**Observed:** Presentation retains a living visible selected-target ring; each later manual action independently calls manual_target with the current pointer or nearest-enemy fallback.

**Issue or improvement:** The ring can suggest a persistent target lock even though later casts may choose another enemy. The input comment still claims there is no persistent selected-target UI.

**Evidence:** `src/scriptfall/ui/presentation.py::select_target`; `src/scriptfall/ui/input.py::manual_target/skill_command`; `src/scriptfall/ui/world.py`.

**Suggested next step:** Clarify that the ring shows last action intent, or implement deliberate locking with explicit change/clear rules.


### CR-081 Pointer miss and automatic pursuit

**Area:** Pointer miss and automatic pursuit. **Priority:** P2. **Status:** open. **Confidence:** source design hypothesis.

**Observed:** A pointer hit explicitly picks an enemy; missing a hit falls back to the nearest enemy. Ordinary Attack can pursue a selected target through the navigation system.

**Issue or improvement:** Aiming near an enemy or into empty space can initiate a different action or movement than expected. This matters around hazards and chamber boundaries.

**Evidence:** `src/scriptfall/ui/input.py::manual_target/skill_command`; `src/scriptfall/game/simulation.py::_attack`; `src/scriptfall/game/dungeon/navigation.py`.

**Suggested next step:** Test first-time targeting behavior; expose fallback/pursuit intent or provide a manual option to require explicit pointer targeting.


### CR-082 Small resizable game window crops content

**Area:** Small resizable game window crops content. **Priority:** P3. **Status:** open. **Confidence:** fresh transform reproduction and source.

**Observed:** DisplayTransform clamps integer scale to at least one. A 480x270 canvas in a 320x200 window produces rect (-80,-35,480,270); the game window lacks the programming window minimum-size guard.

**Issue or improvement:** Resizing below logical size crops gameplay and controls while pointer input maps to the remaining clipped region.

**Evidence:** `src/scriptfall/ui/display.py::DisplayTransform`; `src/scriptfall/ui/app.py::main`; `src/scriptfall/ui/programming_window.py::minimum_size`.

**Suggested next step:** Set an appropriate minimum game-window size, or deliberately support a smaller responsive/downscaled layout.


### CR-083 Fixed logical size and text accessibility

**Area:** Fixed logical size and text accessibility. **Priority:** P3. **Status:** opportunity. **Confidence:** source.

**Observed:** The game uses a 480x270 canvas with a 360x210 world and integer display scaling. Menus mostly use small fixed rows, character-count truncation and shared font sizes.

**Issue or improvement:** Integer scaling preserves pixels but does not provide independent text enlargement or more room for dense build/service information.

**Evidence:** `src/scriptfall/ui/app.py`; `src/scriptfall/ui/display.py`; `src/scriptfall/ui/fonts.py`; `src/scriptfall/ui/services.py`.

**Suggested next step:** Validate comfortable reading at target displays and offer larger text or a dedicated expanded inspection view.


### CR-084 Build page discoverability

**Area:** Build page discoverability. **Priority:** P3. **Status:** opportunity. **Confidence:** source.

**Observed:** Five Build pages cycle with Tab: Skills, Attributes, Presets, Paragon and Talents. The initial view only advertises Tab: Attributes.

**Issue or improvement:** Players cannot immediately see the complete set of available progression systems or jump directly to one.

**Evidence:** `src/scriptfall/ui/builds.py::handle/draw/draw_attributes/draw_presets/draw_paragon/draw_talents`.

**Suggested next step:** Add a visible page strip or page index with direct selection, retaining keyboard navigation.


### CR-085 Player-facing identifiers and jargon

**Area:** Player-facing identifiers and jargon. **Priority:** P3. **Status:** open. **Confidence:** source.

**Observed:** Skill tags, effect IDs, slot IDs and hook descriptions expose forms such as frost_slow and passive: rather than consistently formatted player descriptions.

**Issue or improvement:** Programmability benefits from exact IDs, but ordinary inspection needs clear meaning and links between IDs and readable mechanics.

**Evidence:** `src/scriptfall/ui/builds.py::facts/draw`; `src/scriptfall/ui/app.py::draw`; `src/scriptfall/ui/items.py`.

**Suggested next step:** Pair friendly labels with optional exact IDs; describe timing, effect and conditions in player terms.


### CR-086 Truncated skill names and shared icons

**Area:** Truncated skill names and shared icons. **Priority:** P3. **Status:** open. **Confidence:** source and fresh asset inventory.

**Observed:** The skill HUD removes trailing characters until a name fits, without an ellipsis. Large groups of distinct skill icons have identical file contents.

**Issue or improvement:** A small bar provides weak differentiation between skills with related names, particularly while learning a class.

**Evidence:** `src/scriptfall/ui/app.py::draw`; `src/scriptfall/ui/assets.py`; `build/validation/current-review/probes.json::sprite_inventory`.

**Suggested next step:** Use clear shortening/ellipsis and hover or expanded names; prioritize unique silhouettes for core class actions while retaining stable asset keys.


### CR-087 Comparison units differ from item descriptions

**Area:** Comparison units differ from item descriptions. **Priority:** P3. **Status:** open. **Confidence:** source.

**Observed:** Item modifiers convert critical chance, damage bonuses and cooldown reduction to percent strings; comparison renders raw final-stat deltas using +.3g.

**Issue or improvement:** A +0.1 comparison beside +10% item text is mathematically consistent but harder to interpret. Percentage points and relative increases need distinct wording.

**Evidence:** `src/scriptfall/ui/items.py::modifier_label/ItemPanel.draw`; `src/scriptfall/game/equipment.py::compare_item`.

**Suggested next step:** Centralize player-facing stat formatting and consistently label percentage-point deltas, rates and absolute values.


### CR-088 Hook and Set breakpoint comparison

**Area:** Hook and Set breakpoint comparison. **Priority:** P3. **Status:** opportunity. **Confidence:** source.

**Observed:** Comparison deliberately shows factual ordinary final-stat deltas and says powers are not scored or forecast; item details expose Set thresholds.

**Issue or improvement:** Replacing a piece can change a triggered power or Set breakpoint without an explicit before/after explanation in the comparison page.

**Evidence:** `src/scriptfall/ui/items.py::comparison_data/set_tooltip_lines/ItemPanel.draw`; `src/scriptfall/game/equipment.py::compare_item`.

**Suggested next step:** Add factual gained/lost hooks and Set threshold changes without inventing a universal power score.


### CR-089 Crowded ground loot label priority

**Area:** Crowded ground loot label priority. **Priority:** P3. **Status:** open. **Confidence:** source.

**Observed:** Loot labels use three lanes sorted by world Y and item ID, and skip any label below y198. Rarity does not affect label priority.

**Issue or improvement:** In dense piles, a later Legendary or Set label can be omitted behind ordinary loot; the marker remains but discovery is harder.

**Evidence:** `src/scriptfall/ui/items.py::loot_labels/draw_ground_loot`.

**Suggested next step:** Prioritize important items or expose an inspectable nearby-loot list; retain bounded rendering and deterministic selection.


### CR-090 Display filter and Auto-Loot rules

**Area:** Display filter and Auto-Loot rules. **Priority:** P3. **Status:** opportunity. **Confidence:** source.

**Observed:** Ground display filtering and pickup rules are separate systems; Set decisions have explicit precedence, and scripts can still observe hidden items.

**Issue or improvement:** Players may expect hiding a rarity to prevent pickup or Auto-Loot rules to govern visibility, especially when Set items also have underlying rarity.

**Evidence:** `src/scriptfall/game/loot_policy.py`; `src/scriptfall/game/simulation.py::auto_loot_scan`; `src/scriptfall/ui/settings.py`; `src/scriptfall/ui/items.py`.

**Suggested next step:** Explain display and pickup effects beside their controls and preview combined treatment of a sample Set/Legendary item.


### CR-091 Inventory limits and character replay

**Area:** Inventory limits and character replay. **Priority:** P3. **Status:** opportunity. **Confidence:** source.

**Observed:** Carried capacity is 30 and stash capacity is 60; stash ownership is per character. There is no account-wide item transfer in the inspected service/API systems.

**Issue or improvement:** Nine-class replay encourages fresh progression, but collection-driven players cannot use an alternate character to share acquired equipment.

**Evidence:** `src/scriptfall/game/inventory.py`; `src/scriptfall/game/items/system.py::transfer`; `src/scriptfall/persistence/repositories.py`; `src/scriptfall/persistence/models.py::Character`.

**Suggested next step:** Decide whether fresh-character isolation is intentional; evaluate collection and storage pressure before introducing any shared-ownership migration.


### CR-092 Preset usability and exact item ownership

**Area:** Preset usability and exact item ownership. **Priority:** P3. **Status:** opportunity. **Confidence:** source.

**Observed:** Three build presets store recipes and exact equipment identities. Missing or disposed items can make a recipe unavailable; applying previews and ownership checks are deliberate.

**Issue or improvement:** Presets support safe reuse but do not automatically substitute equivalent gear. Three entries can constrain experimentation across two Sets and non-Set builds.

**Evidence:** `src/scriptfall/game/presets.py`; `src/scriptfall/game/preset_equipment.py`; `src/scriptfall/ui/builds.py::draw_presets`.

**Suggested next step:** Keep exact-item safety and show precise unavailable reasons; assess whether separate skill-only recipes or additional slots help exploration.


### CR-093 Item protection scope

**Area:** Item protection scope. **Priority:** P3. **Status:** opportunity. **Confidence:** source.

**Observed:** Protected flags and bulk confirmations guard disposal through selling/salvaging; protection is not a universal prohibition on dropping or modifying an item.

**Issue or improvement:** The LOCK label can suggest broader protection than the domain promises. A protected favorite can still be changed through deliberate service operations.

**Evidence:** `src/scriptfall/game/item_safety.py`; `src/scriptfall/game/economy.py`; `src/scriptfall/game/crafting.py`; `src/scriptfall/ui/items.py`.

**Suggested next step:** Describe the protected actions accurately; consider confirmation for destructive modification rather than silently widening every validator.


### CR-094 Immediate skill respec confirmation inconsistency

**Area:** Immediate skill respec confirmation inconsistency. **Priority:** P3. **Status:** opportunity. **Confidence:** source.

**Observed:** The Skills R action immediately submits RespecSkills; Attributes, Talents, Paragon and preset applications use pending previews/confirmation paths.

**Issue or improvement:** Free respec makes recovery possible, but an accidental key can dismantle the current loadout without an immediate undo or matching preview.

**Evidence:** `src/scriptfall/ui/builds.py::handle/handle_attributes/handle_talents/handle_paragon`.

**Suggested next step:** Use a consistent preview/confirm or a clear reversible undo action for build-wide changes.


### CR-095 Onboarding from combat to complete run

**Area:** Onboarding from combat to complete run. **Priority:** P2. **Status:** opportunity. **Confidence:** source design hypothesis.

**Observed:** Learn to Play is a static text page, the generated starter attacks nearby enemies, and the curated examples browser provides increasingly capable programs.

**Issue or improvement:** The first scripted attack does not itself teach exploration, seals, exits, class resources and safe automated recovery. Reading/API fluency can become a gate before the core loop feels rewarding.

**Evidence:** `src/scriptfall/ui/release.py::LEARN`; `src/scriptfall/scripting/templates.py`; `src/scriptfall/ui/programming.py`; `scripts/examples/08_full_bot.py`.

**Suggested next step:** Test first-session completion unaided; guide one manual and one scripted full run, with explicit objective and class-mechanic steps.


### CR-096 IME composition feedback

**Area:** IME composition feedback. **Priority:** P3. **Status:** open. **Confidence:** source limitation and untested native behavior.

**Observed:** Editor handles committed TEXTINPUT and routes TEXTEDITING events, but does not maintain/draw preedit composition. Font fallback roles exist; native composition was not exercised.

**Issue or improvement:** CJK input can be committed without visible in-progress composition in the editor. Actual Cocoa focus, candidate-window placement and glyph coverage need native testing.

**Evidence:** `src/scriptfall/ui/editor.py::handle/draw`; `src/scriptfall/ui/programming_window.py::INPUT_EVENTS`; `src/scriptfall/ui/fonts.py`.

**Suggested next step:** Implement preedit rendering where needed and perform native Traditional Chinese/Japanese input and focus tests on the target Mac.


### CR-097 Input and broader accessibility

**Area:** Input and broader accessibility. **Priority:** P3. **Status:** opportunity. **Confidence:** source.

**Observed:** Input is keyboard/mouse with supported gameplay remapping and conflict recovery. There is no controller path in the inspected input layer; menus use context-specific keymaps.

**Issue or improvement:** Alternative input and one-handed access depend on the existing remapping surface. Further accessibility choices should be driven by the intended audience.

**Evidence:** `src/scriptfall/ui/input.py`; `src/scriptfall/ui/bindings.py`; `src/scriptfall/ui/settings.py`; `docs/controls/CONTROLS.md`.

**Suggested next step:** Exercise end-to-end remapped navigation and document supported devices; prioritize missing access modes through user testing.


### CR-098 Comfort settings and non-color cues

**Area:** Comfort settings and non-color cues. **Priority:** P3. **Status:** opportunity. **Confidence:** source.

**Observed:** Reduced flash, shake/audio controls, health text and contrast choices are present. Several world/loot distinctions still lean on small colored markers and compact text.

**Issue or improvement:** Comfort controls are a useful foundation, but dense fights and loot piles can be difficult for players with color-vision or low-vision needs.

**Evidence:** `src/scriptfall/persistence/mappers.py::Preferences`; `src/scriptfall/ui/settings.py`; `src/scriptfall/ui/world.py`; `src/scriptfall/ui/items.py`.

**Suggested next step:** Validate grayscale/color-vision simulations and use shape/pattern/label distinctions for critical warnings and item categories.


### CR-099 Class and monster visual identity

**Area:** Class and monster visual identity. **Priority:** P3. **Status:** opportunity. **Confidence:** fresh asset inventory and rendered scenes.

**Observed:** The manifest has 134 sprite entries but 59 unique file contents. Warrior/Knight/Barbarian, Mage/Summoner and Rogue/Assassin share respective atlases; multiple enemy roles share art.

**Issue or improvement:** Stable per-content keys are good, but shared art weakens class fantasy and enemy recognition before reading a label.

**Evidence:** `src/scriptfall/assets/manifest.json`; `src/scriptfall/ui/assets.py`; `build/validation/current-review/probes.json::sprite_inventory`.

**Suggested next step:** Prioritize class silhouettes and dangerous enemy-role silhouettes; preserve distinct keys so future art replacement remains localized.


### CR-100 Animation categories lag the skill roster

**Area:** Animation categories lag the skill roster. **Priority:** P3. **Status:** open. **Confidence:** source.

**Observed:** Actor reactions explicitly classify a short list of original skill IDs as cast or movement; other current skills fall back to attack even when their effect is a summon or ward.

**Issue or improvement:** Feedback mappings now cover every active, but animation intent is less expressive for later class mechanics.

**Evidence:** `src/scriptfall/ui/presentation.py::Presentation._skill`; `src/scriptfall/game/skills.py`.

**Suggested next step:** Derive animation categories from declared skill presentation metadata and verify distinctive summon, guard, mark and recovery cues.


### CR-101 Sound vocabulary and important-event priority

**Area:** Sound vocabulary and important-event priority. **Priority:** P3. **Status:** opportunity. **Confidence:** source.

**Observed:** Audio maps a few legacy skills to arrow/melee and most other casts to a generic cue. Sixteen mixer channels are used; play skips an event when find_channel returns none.

**Issue or improvement:** Dense damage/casts can obscure or omit useful cues, and class actions have limited auditory identity. No listening session or saturation failure was measured.

**Evidence:** `src/scriptfall/ui/audio.py::event/play`; `src/scriptfall/ui/presentation.py::update`.

**Suggested next step:** Listen to dense real combat, give important warnings priority, and expand class cues according to their gameplay meaning.


### CR-102 Boss BLAST label can describe another enemy hazard

**Area:** Boss BLAST label can describe another enemy hazard. **Priority:** P3. **Status:** open. **Confidence:** source.

**Observed:** The boss HUD selects BLAST whenever state.hazards is nonempty, without checking whether the visible boss produced the hazard.

**Issue or improvement:** A Hexer/other hazard during a boss encounter can imply that the boss is blasting. The label should reflect authoritative boss state.

**Evidence:** `src/scriptfall/ui/world.py::draw_world`; `src/scriptfall/game/models.py::HazardView`; `src/scriptfall/game/simulation.py::snapshot`.

**Suggested next step:** Use the boss own attack phase or include hazard source attribution in detached observations.


### CR-103 Status effect visibility priority

**Area:** Status effect visibility priority. **Priority:** P3. **Status:** open. **Confidence:** source.

**Observed:** The HUD displays only the first four player effects with shortened internal IDs and remaining duration.

**Issue or improvement:** Later important temporary states, Set primers or drawbacks can be invisible while four ordinary effects occupy the available rows.

**Evidence:** `src/scriptfall/ui/app.py::draw`; `src/scriptfall/game/combat/effects.py`; `src/scriptfall/game/items/sets.py`.

**Suggested next step:** Prioritize actionable danger/readiness effects and offer a complete effect inspection without overlapping objective text.


### CR-104 Post-run feedback and learning

**Area:** Post-run feedback and learning. **Priority:** P3. **Status:** opportunity. **Confidence:** source.

**Observed:** Run history, bounded logs/notices and failure feedback exist, but ordinary play lacks a rich outcome summary explaining build performance and next progression goals.

**Issue or improvement:** Players learning combat or automation have limited contextual help connecting a death/completion to resource waste, missed objective work or avoidable damage.

**Evidence:** `src/scriptfall/ui/presentation.py::failure/notices`; `src/scriptfall/ui/app.py::draw`; `src/scriptfall/application.py::runs`; `src/scriptfall/game/training.py`.

**Suggested next step:** Present factual completion/death summaries and next unlock requirements; retain honest unknown-cause handling rather than inventing attribution.


### CR-105 Map inspection and objective navigation

**Area:** Map inspection and objective navigation. **Priority:** P3. **Status:** opportunity. **Confidence:** source.

**Observed:** The minimap is a compact fixed region with fog and small object markers; there is no expanded map view in the inspected UI.

**Issue or improvement:** Finding unfinished seals, purge enemies or an exit on a nearly explored layout can require interpreting very small symbols and returning to script observations.

**Evidence:** `src/scriptfall/ui/world.py::draw_world`; `src/scriptfall/game/dungeon/world.py`; `src/scriptfall/game/dungeon/objectives.py`.

**Suggested next step:** Offer an expanded known-map/objective view and clear legend without revealing unexplored facts.


### CR-106 Live event choice interaction

**Area:** Live event choice interaction. **Priority:** P3. **Status:** open. **Confidence:** source design hypothesis.

**Observed:** Dungeon event choices are a large mouse-click panel over the live world; ordinary Inventory/Build/Settings/Pause now stop both simulation and Python.

**Issue or improvement:** Reading an event choice consumes live combat time, and the interaction differs from the surrounding paused management pattern.

**Evidence:** `src/scriptfall/ui/dungeon_events.py`; `src/scriptfall/ui/app.py::overlay_paused`; `src/scriptfall/game/dungeon/events.py`.

**Suggested next step:** Make the live interaction explicit and test choice readability under pressure; offer keyboard choice navigation or safe inspection where consistent with event design.


### CR-107 Nine-class character selection

**Area:** Nine-class character selection. **Priority:** P3. **Status:** opportunity. **Confidence:** source.

**Observed:** New Character cycles nine classes through one Change Class action, shows one description at a time, and ignores Create Character when the name is blank.

**Issue or improvement:** Comparing class options takes repeated navigation; a blank-name rejection gives little guidance.

**Evidence:** `src/scriptfall/ui/release.py::title/CLASS_INFO`.

**Suggested next step:** Show a browsable roster with comparable summaries and an explicit name-required message.


### CR-108 Corrupt character isolates all title access

**Area:** Corrupt character isolates all title access. **Priority:** P3. **Status:** opportunity. **Confidence:** source.

**Observed:** Title calls repository.check_all before listing or loading any character. A failure in one stored character enters the global recovery path.

**Issue or improvement:** A single invalid character can prevent selecting another healthy character. Strict validation is appropriate, but recovery granularity could be improved.

**Evidence:** `src/scriptfall/ui/release.py::title`; `src/scriptfall/persistence/repositories.py::check_all`; `src/scriptfall/ui/app.py::recovery`.

**Suggested next step:** Assess per-character quarantine/recovery while preserving preflight backups and avoiding silent partial repairs.


## Documentation validation and release

12 records.


### CR-109 Current versus historical assessment navigation

**Area:** Current versus historical assessment navigation. **Priority:** P3. **Status:** addressed by review. **Confidence:** source documentation inspection.

**Observed:** The documentation index primarily links the original review at commit 7631d7b, with separate maintenance/follow-up records. That review includes now-repaired blockers.

**Issue or improvement:** Readers need one clear current-state entry while historical findings and failed evidence remain intact.

**Evidence:** `docs/README.md`; `docs/reviews/2026-10-07/REPORT.md`; `docs/reviews/2026-10-07/MAINTENANCE.md`; `docs/reviews/2026-10-07/FOLLOWUP.md`.

**Suggested next step:** The documentation index now links the current-source assessment first while retaining all historical reports; keep future assessments baseline-qualified.


### CR-110 Playtest guide retains old live-settings expectation

**Area:** Playtest guide retains old live-settings expectation. **Priority:** P3. **Status:** open. **Confidence:** source.

**Observed:** The baseline-marked playtest table still includes combat continuing behind settings, while current source intentionally pauses Settings and Python.

**Issue or improvement:** The historical statement is valid for its baseline but unsuitable as an unqualified current acceptance expectation.

**Evidence:** `docs/reviews/2026-10-07/PLAYTEST.md::Focus and live menus`; `src/scriptfall/ui/app.py::overlay_paused`.

**Suggested next step:** Provide a current acceptance checklist expecting paused management and live event choices; preserve the old baseline text.


### CR-111 Minor stale source documentation

**Area:** Minor stale source documentation. **Priority:** P3. **Status:** open. **Confidence:** source and fresh catalog enumeration.

**Observed:** Affixes docstring says Forty-eight although the audit counts 50; scripts/player.py says all three classes despite nine current classes; manual_target comment says no persistent selected-target UI despite the rendered ring.

**Issue or improvement:** Small stale comments compound uncertainty when extending content or choosing a runnable example.

**Evidence:** `src/scriptfall/game/items/affixes.py:1`; `scripts/player.py:1`; `src/scriptfall/ui/input.py::manual_target`.

**Suggested next step:** Update current comments and use authoritative counts where practical; keep historical feature reports baseline-qualified.


### CR-112 Long cumulative reference guides

**Area:** Long cumulative reference guides. **Priority:** P3. **Status:** opportunity. **Confidence:** source documentation inspection.

**Observed:** Current guides preserve foundational sections and later F19/F24/F25/F26 additions; generated API/control copies and example synchronization are maintained.

**Issue or improvement:** Append-only reference growth can make a newcomer reconcile multiple eras before learning the current nine-class model.

**Evidence:** `SCRIPTING.md`; `API_REFERENCE.md`; `docs/gameplay/BUILDS.md`; `docs/gameplay/CLASS_MECHANICS.md`; `docs/README.md`.

**Suggested next step:** Create concise current task-based entry points and links into exact reference sections, without deleting historical release/provenance records.


### CR-113 Documentation checks are strong but limited

**Area:** Documentation checks are strong but limited. **Priority:** P3. **Status:** retain. **Confidence:** fresh checker pass and source.

**Observed:** Before new review files, check_docs passed 86 Markdown files, both API copies, 51 example correspondences, 367 Python snippets and notices; controls and examples correspondence checks passed.

**Issue or improvement:** Syntax/link correspondence does not establish correct current semantics, rendered readability or complete examples, as the exit hint and legacy bot show.

**Evidence:** `tools/check_docs.py::main`; `tools/controls_docs.py`; `tools/sync_examples.py`; `tests/test_documentation.py`.

**Suggested next step:** Retain automated checks and add focused semantic checks around current catalog examples and player-visible instructions.


### CR-114 Full source test suite result

**Area:** Full source test suite result. **Priority:** P3. **Status:** retain. **Confidence:** fresh complete full-suite receipt.

**Observed:** One-worker execution ran all 4,996 collected tests exactly once in 137.36 seconds, with zero failures, errors or skips on this macOS arm64 environment. There was no retry or timeout relaxation.

**Issue or improvement:** This is a clean current-source baseline; previous failed review receipts describe another commit/environment and must not be relabeled as current failures.

**Evidence:** `build/validation/current-review/full-tests/summary.json`; `tools/run_tests.py`; `docs/reviews/2026-10-07/current-source/EVIDENCE.json`.

**Suggested next step:** Keep the receipt and full collection together; do not treat a passing source suite as a native frozen-app or fun certification.


### CR-115 Default parallel runner and latency-sensitive tests

**Area:** Default parallel runner and latency-sensitive tests. **Priority:** P3. **Status:** open. **Confidence:** source and historical evidence.

**Observed:** The runner defaults to up to eight workers while CI explicitly uses one. Script callback budgets share wall-clock CPU contention; the original review recorded campaign-tail failures in a more loaded environment.

**Issue or improvement:** The default local command can produce scheduling-sensitive results. This session single-worker pass does not prove the default parallel mode has the same behavior.

**Evidence:** `tools/run_tests.py::main`; `.github/workflows/ci.yml`; `src/scriptfall/scripting/runtime.py`; `docs/reviews/2026-10-07/REPORT.md`.

**Suggested next step:** Document worker/environment choices and measure default-mode scheduling separately; preserve safety budgets rather than relaxing them to hide contention.


### CR-116 Current-source CI scope

**Area:** Current-source CI scope. **Priority:** P3. **Status:** retain. **Confidence:** source workflow inspection.

**Observed:** Source CI fetches full Git history and uses a complete one-worker suite plus documentation/catalog correspondence checks. Historical-writer fixtures need old source objects.

**Issue or improvement:** This repairs earlier CI reproducibility concerns. No remote workflow run or branch-protection state was inspected during this review.

**Evidence:** `.github/workflows/ci.yml`; `tests/test_economy.py`; `tools/run_tests.py`.

**Suggested next step:** Retain history availability and complete accounting; validate an actual remote run when preparing a release.


### CR-117 Frozen macOS release acceptance

**Area:** Frozen macOS release acceptance. **Priority:** P2. **Status:** unverified. **Confidence:** source and release record inspection.

**Observed:** The project has macOS Apple Silicon packaging, signatures/dependency smoke tooling, an owner candidate handoff and retained provenance. This session ran source tests/render probes, not a new frozen build or native acceptance pass.

**Issue or improvement:** Current render/catalog fixes have not been demonstrated through a newly built distribution, native focus/IME, save recovery, signing/install and an actual multi-class play session.

**Evidence:** `.github/workflows/release.yml`; `tools/build_release.py`; `docs/releases/v0.4.0/STABILIZATION_ACCEPTANCE.md`; `docs/releases/v0.4.0/RELEASE_REPORT.md`.

**Suggested next step:** Build a candidate at the exact source commit and perform the current acceptance matrix before making a distribution claim.


### CR-118 Release provenance and platform scope

**Area:** Release provenance and platform scope. **Priority:** P3. **Status:** retain. **Confidence:** source and retained record inspection.

**Observed:** MIT source licensing, third-party notices, native dependency/source recipes and historical release evidence are retained. Delivery is focused on macOS Apple Silicon.

**Issue or improvement:** These are useful traceability assets, but this source review does not re-audit every bundled binary or establish other-platform support or distribution compliance.

**Evidence:** `LICENSE`; `THIRD_PARTY_LICENSES.md`; `docs/lgpl-provenance/`; `docs/compliance/`; `tools/README.md`.

**Suggested next step:** Keep artifact-specific hashes/provenance and state supported platform/distribution scope explicitly for each candidate.


### CR-119 Balance evidence versus deterministic fixtures

**Area:** Balance evidence versus deterministic fixtures. **Priority:** P2. **Status:** opportunity. **Confidence:** fresh suite audits and source design inspection.

**Observed:** Catalog/build audits and campaign fixtures exercise legality and completion; this review sampled boss equipment and rendered scenes, but performed no human fun, learning, retention or balance study.

**Issue or improvement:** A large passing suite cannot answer whether all classes, objectives and build paths are equally enjoyable or whether natural Set completion fits intended session length.

**Evidence:** `tools/build_audit.py`; `tools/catalog_audit.py`; `tests/test_builds.py`; `docs/reviews/2026-10-07/current-source/EVIDENCE.json`.

**Suggested next step:** Run an acquisition-aware matched-seed study and an observed first-session playtest; report time, deaths, resource cadence, complete-run rate and objective reward efficiency.


### CR-120 Representative audit matrices omit later systems

**Area:** Representative audit matrices omit later systems. **Priority:** P3. **Status:** open. **Confidence:** fresh audit and source.

**Observed:** save_layouts passed 23 representative layouts across the original five classes; build_audit passed 15 initialized builds from those five. Its separate rank audit covers all 130 class skill/passive entries.

**Issue or improvement:** The summary audit commands alone do not demonstrate later-four-class persistence or current Talents, Sets and exact equipment presets together. The full suite has additional coverage, so this is an audit-matrix limitation rather than a proven missing regression.

**Evidence:** `tools/save_layouts.py::classes/layouts`; `tools/build_fixtures.py::BUILDS`; `tools/build_audit.py::main`; `tests/test_followup_repairs.py`.

**Suggested next step:** Update the declared representative matrices or explicitly label their original-five scope; add acquisition-to-save/reload cross-system scenarios where the full-suite coverage is insufficient.
