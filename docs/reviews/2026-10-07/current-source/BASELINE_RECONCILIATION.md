# Reconciliation with the earlier review

The original **88 findings** describe commit `7631d7b5628e8110b753ca187c6543d4eafcce32`. This assessment describes `e5791ee78af0ac3529e35f058201548f84d30f3b` after two repair commits. Original records, statuses and receipts remain unchanged. Each earlier finding is reconciled individually below; this table is a current interpretation, not a rewrite of historical evidence.

See the [original findings](../FINDINGS.md), [maintenance](../MAINTENANCE.md), [follow-up](../FOLLOWUP.md), [current findings](FINDINGS.md) and [current assessment](REPORT.md).

| Earlier ID | Area | Current interpretation | Current detail |
| --- | --- | --- | --- |
| SF-001 | Accepted skill presentation | Repaired: complete feedback mapping; freshly rendered Summon Guard succeeds. | [CR-003](FINDINGS.md#cr-003-skill-feedback-coverage-repair) |
| SF-002 | Presentation coverage oracle | Repaired: authoritative catalog coverage now tested. | [CR-003](FINDINGS.md#cr-003-skill-feedback-coverage-repair) |
| SF-003 | Callback execution reliability | Fresh single-worker suite passes; historical callback-tail evidence remains attributed, not reproduced. | [CR-012](FINDINGS.md#cr-012-callback-and-host-latency-evidence), [CR-114](FINDINGS.md#cr-114-full-source-test-suite-result), [CR-115](FINDINGS.md#cr-115-default-parallel-runner-and-latency-sensitive-tests) |
| SF-004 | Normal XP durability | Repaired: fresh sub-level XP survives abrupt database-only close. | [CR-007](FINDINGS.md#cr-007-normal-xp-crash-durability-repair) |
| SF-005 | Save write amplification | Repaired row rewrite amplification; synchronous-save latency remains a separate question. | [CR-006](FINDINGS.md#cr-006-persistence-amplification-repairs) |
| SF-006 | Save read query shape | Repaired: joined affix load replaces per-item queries. | [CR-006](FINDINGS.md#cr-006-persistence-amplification-repairs) |
| SF-007 | Long-lived history cost | Improved SQL path; full capture/load/validation history growth remains. | [CR-005](FINDINGS.md#cr-005-remaining-full-history-costs) |
| SF-008 | Transactional ownership safety | Underlying observation remains relevant; see current qualification and next step. | [CR-009](FINDINGS.md#cr-009-transactional-ownership-safety) |
| SF-009 | Save upgrades/recovery | Underlying observation remains relevant; see current qualification and next step. | [CR-010](FINDINGS.md#cr-010-save-migration-and-recovery) |
| SF-010 | Determinism and observation boundaries | Underlying observation remains relevant; see current qualification and next step. | [CR-002](FINDINGS.md#cr-002-detached-observations-and-reproducibility) |
| SF-011 | Trusted Python execution model | Underlying observation remains relevant; see current qualification and next step. | [CR-011](FINDINGS.md#cr-011-trusted-python-execution-boundary) |
| SF-012 | Editor memory ceiling | Repaired: shared UTF-8 ceiling and bounded delta undo. | [CR-014](FINDINGS.md#cr-014-editor-size-and-undo-repairs) |
| SF-013 | Navigation bounds and retries | Underlying observation remains relevant; see current qualification and next step. | [CR-016](FINDINGS.md#cr-016-movement-and-navigation-bounds) |
| SF-014 | CI coverage | Repaired workflow coverage/history; remote run not inspected. | [CR-116](FINDINGS.md#cr-116-current-source-ci-scope) |
| SF-015 | Manifest asset paths | Repaired runtime containment checks. | [CR-018](FINDINGS.md#cr-018-runtime-asset-containment-repair) |
| SF-016 | Artifact verification boundary | Current unverified native/artifact boundary remains. | [CR-117](FINDINGS.md#cr-117-frozen-macos-release-acceptance) |
| SF-017 | Natural Legendary acquisition | Repaired: all nine classes receive natural eligible Legendaries in fresh equipment samples. | [CR-038](FINDINGS.md#cr-038-later-class-legendary-acquisition-repair) |
| SF-018 | Class content asymmetry | Underlying observation remains relevant; see current qualification and next step. | [CR-021](FINDINGS.md#cr-021-unequal-class-content-depth) |
| SF-019 | Class identity foundation | Underlying observation remains relevant; see current qualification and next step. | [CR-022](FINDINGS.md#cr-022-class-mechanics-as-the-core-attraction) |
| SF-020 | Four-slot passive opportunity cost | Underlying observation remains relevant; see current qualification and next step. | [CR-023](FINDINGS.md#cr-023-four-shared-active-and-passive-slots) |
| SF-021 | Skill budget specialization | Underlying observation remains relevant; see current qualification and next step. | [CR-024](FINDINGS.md#cr-024-skill-point-specialization-and-experiment-friction) |
| SF-022 | High-rank reward shape | Underlying observation remains relevant; see current qualification and next step. | [CR-025](FINDINGS.md#cr-025-rank-pacing-and-later-numeric-rewards) |
| SF-023 | Natural leveling evidence | Retained historical evidence; not a fresh measurement or current acceptance. | [CR-030](FINDINGS.md#cr-030-xp-acceleration-across-progression), [CR-119](FINDINGS.md#cr-119-balance-evidence-versus-deterministic-fixtures) |
| SF-024 | Early Ranger risk | Underlying observation remains relevant; see current qualification and next step. | [CR-031](FINDINGS.md#cr-031-early-ranger-spacing-sensitivity) |
| SF-025 | Tier access jumps | Underlying observation remains relevant; see current qualification and next step. | [CR-029](FINDINGS.md#cr-029-tier-permission-versus-combat-readiness) |
| SF-026 | Late XP acceleration | Underlying observation remains relevant; see current qualification and next step. | [CR-030](FINDINGS.md#cr-030-xp-acceleration-across-progression) |
| SF-027 | Talent choice structure | Underlying observation remains relevant; see current qualification and next step. | [CR-027](FINDINGS.md#cr-027-talent-breadth-and-weighted-choices), [CR-028](FINDINGS.md#cr-028-discount-heavy-talent-identity) |
| SF-028 | Attribute allocation tradeoffs | Underlying observation remains relevant; see current qualification and next step. | [CR-026](FINDINGS.md#cr-026-attribute-tradeoff-readability) |
| SF-029 | Paragon finish line | Underlying observation remains relevant; see current qualification and next step. | [CR-032](FINDINGS.md#cr-032-finite-paragon-profile) |
| SF-030 | Equipment-level power ceiling | Underlying observation remains relevant; see current qualification and next step. | [CR-040](FINDINGS.md#cr-040-item-level-and-attainable-power-ceiling) |
| SF-031 | Enhancement value | Underlying observation remains relevant; see current qualification and next step. | [CR-043](FINDINGS.md#cr-043-enhancement-marginal-value) |
| SF-032 | Set collection dilution | Underlying observation remains relevant; see current qualification and next step. | [CR-044](FINDINGS.md#cr-044-set-category-dilution) |
| SF-033 | Set duplicate handling | Underlying observation remains relevant; see current qualification and next step. | [CR-045](FINDINGS.md#cr-045-set-duplicate-tails) |
| SF-034 | Set versus Legendary constraints | Underlying observation remains relevant; see current qualification and next step. | [CR-046](FINDINGS.md#cr-046-set-and-legendary-opportunity-cost) |
| SF-035 | Class-neutral gear identity | Underlying observation remains relevant; see current qualification and next step. | [CR-041](FINDINGS.md#cr-041-class-neutral-weapon-identity), [CR-042](FINDINGS.md#cr-042-base-variant-choice-and-dominance) |
| SF-036 | Potion economy | Underlying observation remains relevant; see current qualification and next step. | [CR-050](FINDINGS.md#cr-050-potion-onboarding-and-survival) |
| SF-037 | Currency sinks | Underlying observation remains relevant; see current qualification and next step. | [CR-051](FINDINGS.md#cr-051-late-gold-utility) |
| SF-038 | Town stock breadth | Underlying observation remains relevant; see current qualification and next step. | [CR-052](FINDINGS.md#cr-052-merchant-equipment-breadth) |
| SF-039 | Failure and escape incentives | Underlying observation remains relevant; see current qualification and next step. | [CR-054](FINDINGS.md#cr-054-death-and-reload-incentives) |
| SF-040 | Training strengths and limits | Underlying observation remains relevant; see current qualification and next step. | [CR-072](FINDINGS.md#cr-072-training-transfer-to-live-combat) |
| SF-041 | Ordinary hit timing | Underlying observation remains relevant; see current qualification and next step. | [CR-056](FINDINGS.md#cr-056-ordinary-attacks-resolve-immediately) |
| SF-042 | Evade defense categories | Underlying observation remains relevant; see current qualification and next step. | [CR-057](FINDINGS.md#cr-057-evade-categories-and-geometry) |
| SF-043 | Elemental defense asymmetry | Underlying observation remains relevant; see current qualification and next step. | [CR-058](FINDINGS.md#cr-058-elemental-defensive-asymmetry) |
| SF-044 | Damage-over-time refresh policy | Underlying observation remains relevant; see current qualification and next step. | [CR-059](FINDINGS.md#cr-059-poison-and-burn-refresh-rules) |
| SF-045 | Boss and theme breadth | Underlying observation remains relevant; see current qualification and next step. | [CR-065](FINDINGS.md#cr-065-boss-and-theme-breadth), [CR-066](FINDINGS.md#cr-066-monster-role-foundation), [CR-067](FINDINGS.md#cr-067-boss-warning-and-phase-quality) |
| SF-046 | Objective variety and payoff | Underlying observation remains relevant; see current qualification and next step. | [CR-068](FINDINGS.md#cr-068-normal-objective-effort-and-payoff) |
| SF-047 | Trial structure | Underlying observation remains relevant; see current qualification and next step. | [CR-033](FINDINGS.md#cr-033-trial-access-prerequisite), [CR-034](FINDINGS.md#cr-034-trial-structural-novelty) |
| SF-048 | Mutator reward identity | Underlying observation remains relevant; see current qualification and next step. | [CR-035](FINDINGS.md#cr-035-mutator-rewards-after-caps), [CR-036](FINDINGS.md#cr-036-class-relative-mutator-severity) |
| SF-049 | Optional event decisions | Underlying observation remains relevant; see current qualification and next step. | [CR-069](FINDINGS.md#cr-069-optional-event-risk-and-reward), [CR-070](FINDINGS.md#cr-070-trial-chamber-completion-boundaries) |
| SF-050 | Exploration topology constraints | Underlying observation remains relevant; see current qualification and next step. | [CR-071](FINDINGS.md#cr-071-corridor-topology-and-class-value) |
| SF-051 | Finite replay loop | Underlying observation remains relevant; see current qualification and next step. | [CR-037](FINDINGS.md#cr-037-progression-endpoints-and-replay-purpose) |
| SF-052 | Font-dependent Set tooltip overflow | Original Set width repair retained; new Build/town/layout defects are separate current findings. | [CR-075](FINDINGS.md#cr-075-build-detail-horizontal-overflow), [CR-076](FINDINGS.md#cr-076-town-service-label-collisions), [CR-077](FINDINGS.md#cr-077-competing-world-and-hud-regions) |
| SF-053 | Fixed logical layout readability | Underlying observation remains relevant; see current qualification and next step. | [CR-083](FINDINGS.md#cr-083-fixed-logical-size-and-text-accessibility) |
| SF-054 | Shared Build panel complexity | Underlying observation remains relevant; see current qualification and next step. | [CR-074](FINDINGS.md#cr-074-build-detail-vertical-collisions), [CR-084](FINDINGS.md#cr-084-build-page-discoverability) |
| SF-055 | Skill result previews | Underlying observation remains relevant; see current qualification and next step. | [CR-085](FINDINGS.md#cr-085-player-facing-identifiers-and-jargon) |
| SF-056 | Target selection feedback | Target cue added; pointer fallback and ring intent questions remain. | [CR-080](FINDINGS.md#cr-080-target-ring-and-actual-targeting-intent), [CR-081](FINDINGS.md#cr-081-pointer-miss-and-automatic-pursuit) |
| SF-057 | Combat label congestion | Underlying observation remains relevant; see current qualification and next step. | [CR-077](FINDINGS.md#cr-077-competing-world-and-hud-regions), [CR-089](FINDINGS.md#cr-089-crowded-ground-loot-label-priority) |
| SF-058 | Loot filter/pickup distinction | Underlying observation remains relevant; see current qualification and next step. | [CR-090](FINDINGS.md#cr-090-display-filter-and-auto-loot-rules) |
| SF-059 | Inventory/stash workflow | Underlying observation remains relevant; see current qualification and next step. | [CR-091](FINDINGS.md#cr-091-inventory-limits-and-character-replay) |
| SF-060 | Bulk actions and protection | Underlying observation remains relevant; see current qualification and next step. | [CR-093](FINDINGS.md#cr-093-item-protection-scope) |
| SF-061 | Preset equipment identity | Underlying observation remains relevant; see current qualification and next step. | [CR-092](FINDINGS.md#cr-092-preset-usability-and-exact-item-ownership) |
| SF-062 | Live panels versus combat | Inspection panels now pause simulation and Python; event choices remain live. | [CR-106](FINDINGS.md#cr-106-live-event-choice-interaction) |
| SF-063 | Keyboard remapping coverage | Underlying observation remains relevant; see current qualification and next step. | [CR-079](FINDINGS.md#cr-079-summoner-help-ignores-remapped-keys), [CR-097](FINDINGS.md#cr-097-input-and-broader-accessibility) |
| SF-064 | Controller support | Underlying observation remains relevant; see current qualification and next step. | [CR-097](FINDINGS.md#cr-097-input-and-broader-accessibility) |
| SF-065 | Programming focus and dirty state | Underlying observation remains relevant; see current qualification and next step. | [CR-015](FINDINGS.md#cr-015-editor-external-work-preservation) |
| SF-066 | Unicode/IME/font coverage | Current unverified native/artifact boundary remains. | [CR-096](FINDINGS.md#cr-096-ime-composition-feedback) |
| SF-067 | Programming onboarding | Underlying observation remains relevant; see current qualification and next step. | [CR-095](FINDINGS.md#cr-095-onboarding-from-combat-to-complete-run) |
| SF-068 | Example quality boundary | Underlying observation remains relevant; see current qualification and next step. | [CR-020](FINDINGS.md#cr-020-legacy-full-bot-and-seal-breaker), [CR-119](FINDINGS.md#cr-119-balance-evidence-versus-deterministic-fixtures) |
| SF-069 | Generic skill sound cues | Underlying observation remains relevant; see current qualification and next step. | [CR-101](FINDINGS.md#cr-101-sound-vocabulary-and-important-event-priority) |
| SF-070 | Placeholder art differentiation | Underlying observation remains relevant; see current qualification and next step. | [CR-099](FINDINGS.md#cr-099-class-and-monster-visual-identity), [CR-100](FINDINGS.md#cr-100-animation-categories-lag-the-skill-roster) |
| SF-071 | Accessibility controls | Underlying observation remains relevant; see current qualification and next step. | [CR-098](FINDINGS.md#cr-098-comfort-settings-and-non-color-cues) |
| SF-072 | Run feedback and learning | Underlying observation remains relevant; see current qualification and next step. | [CR-104](FINDINGS.md#cr-104-post-run-feedback-and-learning) |
| SF-073 | README catalog drift | Current roster/count prose repaired by maintenance; remaining minor source comments recorded separately. | [CR-109](FINDINGS.md#cr-109-current-versus-historical-assessment-navigation), [CR-111](FINDINGS.md#cr-111-minor-stale-source-documentation) |
| SF-074 | Preset documentation drift | Current preset documentation repaired; cumulative-guide readability still an opportunity. | [CR-112](FINDINGS.md#cr-112-long-cumulative-reference-guides) |
| SF-075 | Release/roadmap stale current state | Current status prose repaired; historical reports retained. | [CR-109](FINDINGS.md#cr-109-current-versus-historical-assessment-navigation), [CR-112](FINDINGS.md#cr-112-long-cumulative-reference-guides) |
| SF-076 | Candidate status contradiction | Candidate preparation wording reconciled; new frozen acceptance not performed. | [CR-117](FINDINGS.md#cr-117-frozen-macos-release-acceptance) |
| SF-077 | Architecture roster and owner module | Current roster/module prose repaired; evolving architecture maintainability remains separate. | [CR-109](FINDINGS.md#cr-109-current-versus-historical-assessment-navigation), [CR-112](FINDINGS.md#cr-112-long-cumulative-reference-guides) |
| SF-078 | Current gameplay guide remnants | Current guide counts repaired; task-based navigation still an opportunity. | [CR-112](FINDINGS.md#cr-112-long-cumulative-reference-guides) |
| SF-079 | Broken event section anchor | Broken event anchor repaired; fresh documentation checker passes. | [CR-113](FINDINGS.md#cr-113-documentation-checks-are-strong-but-limited) |
| SF-080 | Semantic checker gaps | Underlying observation remains relevant; see current qualification and next step. | [CR-113](FINDINGS.md#cr-113-documentation-checks-are-strong-but-limited), [CR-120](FINDINGS.md#cr-120-representative-audit-matrices-omit-later-systems) |
| SF-081 | Historical evidence scope | Retained historical evidence; not a fresh measurement or current acceptance. | [CR-109](FINDINGS.md#cr-109-current-versus-historical-assessment-navigation) |
| SF-082 | Obsolete human QA checklist | Obsolete active checklist retired; baseline-marked newer checklist needs a current expectation overlay. | [CR-110](FINDINGS.md#cr-110-playtest-guide-retains-old-live-settings-expectation) |
| SF-083 | Validation tool documentation | Tool guide improved; representative matrices/default scheduling still have scope limits. | [CR-115](FINDINGS.md#cr-115-default-parallel-runner-and-latency-sensitive-tests), [CR-120](FINDINGS.md#cr-120-representative-audit-matrices-omit-later-systems) |
| SF-084 | Graphics guide scope | Art guide roster repaired; shared actual silhouettes/icons remain an opportunity. | [CR-099](FINDINGS.md#cr-099-class-and-monster-visual-identity) |
| SF-085 | Prior natural-campaign evidence | Retained historical evidence; not a fresh measurement or current acceptance. | [CR-031](FINDINGS.md#cr-031-early-ranger-spacing-sensitivity), [CR-119](FINDINGS.md#cr-119-balance-evidence-versus-deterministic-fixtures) |
| SF-086 | Complete suite result accounting | Fresh current baseline is 4,996 passed exactly once; original failed receipt remains historical. | [CR-114](FINDINGS.md#cr-114-full-source-test-suite-result) |
| SF-087 | Licensing and distribution evidence | Current unverified native/artifact boundary remains. | [CR-118](FINDINGS.md#cr-118-release-provenance-and-platform-scope), [CR-117](FINDINGS.md#cr-117-frozen-macos-release-acceptance) |
| SF-088 | Native Set acceptance catalog drift | Catalog assertion repaired against authoritative 18 Sets; source change is not native/frozen acceptance. | [CR-117](FINDINGS.md#cr-117-frozen-macos-release-acceptance) |
