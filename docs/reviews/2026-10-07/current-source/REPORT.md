# Current source repository and game assessment

2026-10-07, Asia/Tokyo. Source baseline `e5791ee78af0ac3529e35f058201548f84d30f3b`.

Scriptfall is a functioning programmable action RPG with a strong shared simulation,
substantial progression and item systems, and improving source reliability. Its
most distinctive experience is developing a combat/build strategy and expressing
that strategy in Python while retaining manual play. The engine has stronger
correctness evidence than the game has evidence of comfortable onboarding,
readable combat or satisfying long-term progression.

This review records **120 individual findings**, including small weaknesses,
verified repairs and strengths to preserve. All six requested fields are preserved
in the [detailed findings](FINDINGS.md) and `FINDINGS.json`. The complete categorized
index below links every record; no finding is removed to simplify this assessment.
The [review process](REVIEW_LOG.md), `EVIDENCE.json`, and
[88-row earlier-finding reconciliation](BASELINE_RECONCILIATION.md) make the evidence
and baseline changes explicit. The earlier review and both repair records remain
unchanged in the parent folder.

## Current game and technical state

The current catalog has nine classes, 130 class skill/passive entries with ten
ranks, 65 unique actives, four shared active/passive slots, level 40, attributes,
Talents, finite Paragon, three build presets, 26 equipment bases, 50 affixes,
33 Legendary powers and 18 four-piece Sets. The world has town services, procedural
runs through four themes, two boss identities, normal objective variation,
optional events and a 15-step Trial ladder with six possible mutators.

Manual and scripted actions use the same validators and mechanics. Public
observations are detached; seeded streams make failures and builds reproducible.
SQLite persistence has atomic ownership rollback, upgrade/recovery checks and
improved row synchronization. The editor now uses a shared UTF-8 source ceiling
and bounded delta history. Management panels pause gameplay and Python while
permitted equipment/build/service changes apply through the normal validators.
These are substantial foundations for both ordinary play and automation.

The clean fresh suite ran **4,996 tests exactly once**, with **zero failures,
errors or skips**, in **137.36 seconds** using one worker on macOS arm64 with
Python 3.13.2 and pygame-ce 2.5.8. Catalog, build, representative save-layout,
reference, controls and example checks passed. All nine town scenes rendered
with dummy SDL, and a real Summon Guard cast created and drew a minion. These
results supersede earlier source failures at the current baseline; the older
receipts remain valid historical records.

Fresh diagnostics also reproduced defects outside those passing checks:
Berserk details overwrite text, town labels overlap, locked exits give incorrect
objective guidance, Summoner hints ignore remaps, and a small game window crops
content. Loot death bookkeeping grows with unique kills. The preserved legacy
full bot explores a Seal Breaker dungeon and defeats its boss but stalls with
three unused seals and no remaining enemies. A passing suite therefore does not
establish correct behavior at every player-visible boundary.

This was subsystem source/content inspection, complete source-suite execution,
focused state experiments and offscreen rendering with actual Mac font selection.
It was **not a human gameplay study, physical native input/IME test or new frozen
release acceptance**. Balance and enjoyment statements below are explicitly
hypotheses unless supported by a reproduced mechanic. Scope and commands are in
the [review log](REVIEW_LOG.md); compact measured data is in `EVIDENCE.json`.

## Finding distribution

| Category | Individual records | Main implication |
| --- | ---: | --- |
| Technical | 20 | Strong authoritative/transactional core; retention and host latency remain concerns |
| Gameplay and game design | 53 | Distinct class mechanics; uneven choice breadth and unresolved pacing/reward questions |
| UI UX and player experience | 35 | Dense small layout and inconsistent guidance reduce comprehension |
| Documentation validation and release | 12 | Good current-source checks; historical, audit-matrix and native evidence need clear scope |

Priority distribution: **1 P1**, **30 P2**, **89 P3**. No current P0 was reproduced. Priorities order investigation; a design opportunity is not a confirmed balance defect.

Status distribution: **12 retain**, **6 verified repair**, **68 open**, **32 opportunity**, **1 addressed by review**, **1 unverified**. “Retain” records strengths, and “verified repair” records earlier defects that are repaired in current source.

## Technical assessment

The architecture supports the intended product well. There is one authoritative
combat/world boundary, immutable public observations, command batching, bounded
navigation, bounded telemetry and conservative item ownership transactions.
These contracts should survive optimization and feature expansion. [CR-001](FINDINGS.md#cr-001-shared-authoritative-simulation), [CR-002](FINDINGS.md#cr-002-detached-observations-and-reproducibility), [CR-009](FINDINGS.md#cr-009-transactional-ownership-safety), [CR-010](FINDINGS.md#cr-010-save-migration-and-recovery), [CR-013](FINDINGS.md#cr-013-script-command-batching), [CR-015](FINDINGS.md#cr-015-editor-external-work-preservation), [CR-016](FINDINGS.md#cr-016-movement-and-navigation-bounds), [CR-019](FINDINGS.md#cr-019-render-and-telemetry-bounds)

The main remaining longevity issues are specific. `ItemSystem._looted_monsters`
retains every processed death ID; a 1,000-monster fixture retained 1,000 entries
after clearing all ground drops. Run history still grows in memory and is walked
for capture/validation/loading, even though repeated full SQL queries and item
row rewrites were repaired. These need bounded lifecycle/read-model work rather
than deletion of durable progression evidence. Save retries tied to simulation
ticks also need inspection while panels freeze those ticks. [CR-004](FINDINGS.md#cr-004-unbounded-loot-death-deduplication), [CR-005](FINDINGS.md#cr-005-remaining-full-history-costs), [CR-006](FINDINGS.md#cr-006-persistence-amplification-repairs), [CR-008](FINDINGS.md#cr-008-retry-cadence-during-paused-overlays)

Python is an explicitly trusted local extension surface, not a sandbox for
untrusted downloaded programs. Guards improve responsiveness and mutation safety
but do not replace that trust contract. Numeric callback limits and shared-host
latency deserve independent profiling; this review's clean single-worker pass
does not reproduce historical campaign-tail failures or certify default parallel
execution. Large integration modules increase the chance that content additions
miss presentation, persistence or documentation boundaries. [CR-011](FINDINGS.md#cr-011-trusted-python-execution-boundary), [CR-012](FINDINGS.md#cr-012-callback-and-host-latency-evidence), [CR-017](FINDINGS.md#cr-017-central-integration-modules), [CR-115](FINDINGS.md#cr-115-default-parallel-runner-and-latency-sensitive-tests)

Earlier legal-cast presentation crashes, XP durability loss, save query/write
amplification, editor history costs and asset containment weaknesses are repaired.
Current evaluation should focus on the residual issues rather than presenting
those historical blockers as still open. [CR-003](FINDINGS.md#cr-003-skill-feedback-coverage-repair), [CR-006](FINDINGS.md#cr-006-persistence-amplification-repairs), [CR-007](FINDINGS.md#cr-007-normal-xp-crash-durability-repair), [CR-014](FINDINGS.md#cr-014-editor-size-and-undo-repairs), [CR-018](FINDINGS.md#cr-018-runtime-asset-containment-repair)

## Gameplay and design assessment

Class mechanics are the most promising content. Knight Resolve and directional
defense, Barbarian Fury/recovery, Assassin preparation/mark consumption, Summoner
orders, Rogue Combo and Martial Flow create distinct timing and resource choices.
The newer four classes, however, each have five actives/four passives/two starter
skills, compared with nine actives and nine or eleven passives in older classes.
They also have fewer Legendary powers. This establishes unequal choice space;
it does not prove weaker combat performance. Four slots shared by actives and
passives make passive value depend on the capability it displaces. [CR-021](FINDINGS.md#cr-021-unequal-class-content-depth), [CR-022](FINDINGS.md#cr-022-class-mechanics-as-the-core-attraction), [CR-023](FINDINGS.md#cr-023-four-shared-active-and-passive-slots), [CR-039](FINDINGS.md#cr-039-natural-power-breadth-differs-by-class), [CR-061](FINDINGS.md#cr-061-knight-defensive-commitment), [CR-062](FINDINGS.md#cr-062-barbarian-fury-starting-state), [CR-063](FINDINGS.md#cr-063-assassin-deliberate-mark-consumption), [CR-064](FINDINGS.md#cr-064-summoner-caps-and-control-cost)

Progression has useful specialization, free town experimentation and clear finite
caps. The weak point is how access, preparedness and reward communicate. Tier 2
unlocks at level 4 against level 9–11 enemies; Tier 7 at level 20 against 34–36.
Linear XP costs meet multiplying tier/monster/elite rewards, potentially shortening
the period when new ranks and Talents matter. Later ranks are mostly numeric,
while the finite Paragon layer is primarily durability/resources. Measure manual
and scripted time-at-level separately before adjusting coefficients. [CR-024](FINDINGS.md#cr-024-skill-point-specialization-and-experiment-friction), [CR-025](FINDINGS.md#cr-025-rank-pacing-and-later-numeric-rewards), [CR-026](FINDINGS.md#cr-026-attribute-tradeoff-readability), [CR-027](FINDINGS.md#cr-027-talent-breadth-and-weighted-choices), [CR-028](FINDINGS.md#cr-028-discount-heavy-talent-identity), [CR-029](FINDINGS.md#cr-029-tier-permission-versus-combat-readiness), [CR-030](FINDINGS.md#cr-030-xp-acceleration-across-progression), [CR-031](FINDINGS.md#cr-031-early-ranger-spacing-sensitivity), [CR-032](FINDINGS.md#cr-032-finite-paragon-profile), [CR-033](FINDINGS.md#cr-033-trial-access-prerequisite)

Items support many operations and meaningful conditional hooks, but displayed
item level can outlive the power it implies: fixed level-one bases and affix tiers
ending at 20/40 coexist with drops reaching 67. Enhancement raises only base
modifiers, so its value depends strongly on the base. A second Set identity widens
collection while diluting a chosen identity, and random duplicates have no
missing-piece guarantee. The fresh sample was **2,000 boss-table equipment
results per class**, not 2,000 completed runs; it establishes acquisition
eligibility and category output, not collection time. [CR-038](FINDINGS.md#cr-038-later-class-legendary-acquisition-repair), [CR-040](FINDINGS.md#cr-040-item-level-and-attainable-power-ceiling), [CR-042](FINDINGS.md#cr-042-base-variant-choice-and-dominance), [CR-043](FINDINGS.md#cr-043-enhancement-marginal-value), [CR-044](FINDINGS.md#cr-044-set-category-dilution), [CR-045](FINDINGS.md#cr-045-set-duplicate-tails), [CR-046](FINDINGS.md#cr-046-set-and-legendary-opportunity-cost), [CR-047](FINDINGS.md#cr-047-second-set-routing-and-payoff)

The economy has real sinks and safeguards, but early and late incentives need
observation. A new character starts without potions and must buy them; late shop
stock remains narrow; Gold's relative value falls as fixed equipment/enhancement
opportunities are exhausted. Death/reload preserves owned progression and returns
a healed character to town, making partial-run farming a plausible incentive.
These are play-pattern questions, not measured exploits. [CR-048](FINDINGS.md#cr-048-reroll-commitment-and-scaling-costs), [CR-049](FINDINGS.md#cr-049-legendary-extraction-and-replacement-choices), [CR-050](FINDINGS.md#cr-050-potion-onboarding-and-survival), [CR-051](FINDINGS.md#cr-051-late-gold-utility), [CR-052](FINDINGS.md#cr-052-merchant-equipment-breadth), [CR-053](FINDINGS.md#cr-053-sale-versus-salvage-valuation), [CR-054](FINDINGS.md#cr-054-death-and-reload-incentives)

Combat correctness is extensive, while some global rules may dominate build value.
Attack Speed shortens all skill cooldowns alongside Cooldown Reduction, potentially
making a generic offensive stat disproportionately valuable. Evade protects
certain direct-hit categories but not all hazard/DoT damage. Armor/resistance
coverage is asymmetric across elements; poison/burn refresh policies reward
particular application cadences. Basic attack falls back to starter rank one
outside the slots. Clear communication and acquisition-aware matched tests are
needed before balance changes. [CR-055](FINDINGS.md#cr-055-attack-speed-affects-all-skill-cooldowns), [CR-056](FINDINGS.md#cr-056-ordinary-attacks-resolve-immediately), [CR-057](FINDINGS.md#cr-057-evade-categories-and-geometry), [CR-058](FINDINGS.md#cr-058-elemental-defensive-asymmetry), [CR-059](FINDINGS.md#cr-059-poison-and-burn-refresh-rules), [CR-060](FINDINGS.md#cr-060-basic-attack-rank-outside-slots)

Encounter variety is wider than a basic dungeon crawler, but four themes still
share two bosses, and Trials mostly increase pressure on familiar structures.
Normal objectives add different traversal/combat obligations without an explicit
matching payoff. Mutator XP premiums stop rewarding progression after caps.
Chamber boundaries can punish automatic pursuit, while single-target dummy
numbers omit live pressure, area utility and sustain. The intended endpoint should
be explicit: finite mastery/collection or continued strategy experimentation. [CR-034](FINDINGS.md#cr-034-trial-structural-novelty), [CR-035](FINDINGS.md#cr-035-mutator-rewards-after-caps), [CR-036](FINDINGS.md#cr-036-class-relative-mutator-severity), [CR-037](FINDINGS.md#cr-037-progression-endpoints-and-replay-purpose), [CR-065](FINDINGS.md#cr-065-boss-and-theme-breadth), [CR-066](FINDINGS.md#cr-066-monster-role-foundation), [CR-067](FINDINGS.md#cr-067-boss-warning-and-phase-quality), [CR-068](FINDINGS.md#cr-068-normal-objective-effort-and-payoff), [CR-069](FINDINGS.md#cr-069-optional-event-risk-and-reward), [CR-070](FINDINGS.md#cr-070-trial-chamber-completion-boundaries), [CR-071](FINDINGS.md#cr-071-corridor-topology-and-class-value), [CR-072](FINDINGS.md#cr-072-training-transfer-to-live-combat), [CR-073](FINDINGS.md#cr-073-world-narrative-and-campaign-arc)

## Player experience assessment

The most urgent visible issue is the Build detail layout. Berserk's facts/tags
and nine-pixel next-rank rows overwrite each other, making important mechanical
information difficult to read. Ice Lance also exceeds the measured detail width.
Town service labels overlap. World/class/boss/objective/effect/log regions share
coordinates, so individual components being bounded does not establish a readable
composed screen. Fix measured layout and text-block flow before adding more text
to the same small canvas. [CR-074](FINDINGS.md#cr-074-build-detail-vertical-collisions), [CR-075](FINDINGS.md#cr-075-build-detail-horizontal-overflow), [CR-076](FINDINGS.md#cr-076-town-service-label-collisions), [CR-077](FINDINGS.md#cr-077-competing-world-and-hud-regions), [CR-082](FINDINGS.md#cr-082-small-resizable-game-window-crops-content), [CR-083](FINDINGS.md#cr-083-fixed-logical-size-and-text-accessibility)

Guidance needs to reflect current authoritative facts. A locked exit still says
boss defeat unlocks it after the boss is dead but seals are unfinished. Remapped
Summoner controls still display G/H. A persistent target ring represents last
intent while subsequent actions can fall back to another nearby enemy. Raw effect
IDs, truncated names, shared icons and unprioritized first-four effect rows make
these mechanics harder to learn under pressure. [CR-078](FINDINGS.md#cr-078-locked-exit-guidance-ignores-unfinished-objectives), [CR-079](FINDINGS.md#cr-079-summoner-help-ignores-remapped-keys), [CR-080](FINDINGS.md#cr-080-target-ring-and-actual-targeting-intent), [CR-081](FINDINGS.md#cr-081-pointer-miss-and-automatic-pursuit), [CR-085](FINDINGS.md#cr-085-player-facing-identifiers-and-jargon), [CR-086](FINDINGS.md#cr-086-truncated-skill-names-and-shared-icons), [CR-100](FINDINGS.md#cr-100-animation-categories-lag-the-skill-roster), [CR-102](FINDINGS.md#cr-102-boss-blast-label-can-describe-another-enemy-hazard), [CR-103](FINDINGS.md#cr-103-status-effect-visibility-priority)

Inventory and build workflows have strong ownership/confirmation foundations, but
comparison units, Set/power breakpoint explanations, preset unavailability and
protection scope need clearer player wording. A visible Build page strip, expanded
known-map inspection, rarity-prioritized crowded loot and factual run summaries
would reduce dependence on reading the API to understand the game. [CR-084](FINDINGS.md#cr-084-build-page-discoverability), [CR-087](FINDINGS.md#cr-087-comparison-units-differ-from-item-descriptions), [CR-088](FINDINGS.md#cr-088-hook-and-set-breakpoint-comparison), [CR-089](FINDINGS.md#cr-089-crowded-ground-loot-label-priority), [CR-090](FINDINGS.md#cr-090-display-filter-and-auto-loot-rules), [CR-091](FINDINGS.md#cr-091-inventory-limits-and-character-replay), [CR-092](FINDINGS.md#cr-092-preset-usability-and-exact-item-ownership), [CR-093](FINDINGS.md#cr-093-item-protection-scope), [CR-094](FINDINGS.md#cr-094-immediate-skill-respec-confirmation-inconsistency), [CR-104](FINDINGS.md#cr-104-post-run-feedback-and-learning), [CR-105](FINDINGS.md#cr-105-map-inspection-and-objective-navigation)

The Python editor/examples are a differentiator and an onboarding burden. Static
instructions and a first attack script do not guarantee that a newcomer can
finish a whole objective-driven run. The legacy bot's reproduced seal stall
illustrates why examples need current-world coverage. Shared class/enemy art and
generic sounds weaken immediate identity, while native preedit/focus, accessibility
and live event-choice comprehension remain unmeasured human experiences. [CR-020](FINDINGS.md#cr-020-legacy-full-bot-and-seal-breaker), [CR-095](FINDINGS.md#cr-095-onboarding-from-combat-to-complete-run), [CR-096](FINDINGS.md#cr-096-ime-composition-feedback), [CR-097](FINDINGS.md#cr-097-input-and-broader-accessibility), [CR-098](FINDINGS.md#cr-098-comfort-settings-and-non-color-cues), [CR-099](FINDINGS.md#cr-099-class-and-monster-visual-identity), [CR-101](FINDINGS.md#cr-101-sound-vocabulary-and-important-event-priority), [CR-106](FINDINGS.md#cr-106-live-event-choice-interaction), [CR-107](FINDINGS.md#cr-107-nine-class-character-selection), [CR-108](FINDINGS.md#cr-108-corrupt-character-isolates-all-title-access)

## Validation and release assessment

The full suite and checks establish a clean source baseline, not a new native
artifact. Documentation is maintained through link/snippet/reference checks, but
small stale comments and an older playtest row remain. Audit commands have
representative original-five-class matrices even though separate catalog/rank and
full-suite tests cover more current content. Historical records must keep their
original scope; current acceptance should test paused panels, every class and
all current Sets in a newly built candidate. [CR-109](FINDINGS.md#cr-109-current-versus-historical-assessment-navigation), [CR-110](FINDINGS.md#cr-110-playtest-guide-retains-old-live-settings-expectation), [CR-111](FINDINGS.md#cr-111-minor-stale-source-documentation), [CR-112](FINDINGS.md#cr-112-long-cumulative-reference-guides), [CR-113](FINDINGS.md#cr-113-documentation-checks-are-strong-but-limited), [CR-114](FINDINGS.md#cr-114-full-source-test-suite-result), [CR-116](FINDINGS.md#cr-116-current-source-ci-scope), [CR-117](FINDINGS.md#cr-117-frozen-macos-release-acceptance), [CR-118](FINDINGS.md#cr-118-release-provenance-and-platform-scope), [CR-120](FINDINGS.md#cr-120-representative-audit-matrices-omit-later-systems)

## Improvement order

1. **Repair reproduced player-facing defects.** Reflow Build text, separate town/HUD
   labels, derive objective hints from missing requirements, honor remapped class
   controls and align the preserved legacy example with current objectives.
2. **Bound session growth and measure host behavior.** Fix loot death deduplication
   lifecycle; profile large histories, maximum owned inventory and panel/save
   retries. Preserve once-only rewards, ownership rollback and durable unlocks.
3. **Measure the actual acquisition and progression loop.** Compare all nine
   classes with legal passive-inclusive builds, real drops and conservative versus
   mechanic-focused policies. Record first useful power, chosen-Set completion
   tails, time-at-level, potion affordability and objective reward efficiency.
4. **Test first-session comprehension visibly.** Observe manual and scripted full
   runs, class mechanics, targeting/pursuit, dense boss screens and accessibility.
   Then simplify guidance and inspection around the observed obstacles.
5. **Make later rewards and repeat runs purposeful.** Choose explicit finite
   mastery/collection goals; evaluate whether capped mutators, item levels and
   repeated Trials reward those goals before raising caps or adding catalog counts.
6. **Validate the actual deliverable.** Build at the exact intended commit and
   exercise native focus/IME, fonts, save recovery, installed resources and source
   versus frozen multi-class behavior. No such new acceptance is claimed here.

These steps favor clear or measured decisions over speculative coefficient changes.
Balance work should preserve the strong simulation/ownership contracts and the
recorded evidence that explains why each change is being considered. [CR-119](FINDINGS.md#cr-119-balance-evidence-versus-deterministic-fixtures)

## Complete finding index

Every entry links to its full observation, concern, evidence and proposed next
step. Verified repairs and minor observations are included alongside open issues.

### Technical

| ID | Area or system | Priority | Status |
| --- | --- | --- | --- |
| [CR-001](FINDINGS.md#cr-001-shared-authoritative-simulation) | Shared authoritative simulation | P3 | retain |
| [CR-002](FINDINGS.md#cr-002-detached-observations-and-reproducibility) | Detached observations and reproducibility | P3 | retain |
| [CR-003](FINDINGS.md#cr-003-skill-feedback-coverage-repair) | Skill feedback coverage repair | P3 | verified repair |
| [CR-004](FINDINGS.md#cr-004-unbounded-loot-death-deduplication) | Unbounded loot death deduplication | P2 | open |
| [CR-005](FINDINGS.md#cr-005-remaining-full-history-costs) | Remaining full history costs | P2 | open |
| [CR-006](FINDINGS.md#cr-006-persistence-amplification-repairs) | Persistence amplification repairs | P3 | verified repair |
| [CR-007](FINDINGS.md#cr-007-normal-xp-crash-durability-repair) | Normal XP crash durability repair | P3 | verified repair |
| [CR-008](FINDINGS.md#cr-008-retry-cadence-during-paused-overlays) | Retry cadence during paused overlays | P3 | open |
| [CR-009](FINDINGS.md#cr-009-transactional-ownership-safety) | Transactional ownership safety | P3 | retain |
| [CR-010](FINDINGS.md#cr-010-save-migration-and-recovery) | Save migration and recovery | P3 | retain |
| [CR-011](FINDINGS.md#cr-011-trusted-python-execution-boundary) | Trusted Python execution boundary | P2 | open |
| [CR-012](FINDINGS.md#cr-012-callback-and-host-latency-evidence) | Callback and host latency evidence | P2 | open |
| [CR-013](FINDINGS.md#cr-013-script-command-batching) | Script command batching | P3 | retain |
| [CR-014](FINDINGS.md#cr-014-editor-size-and-undo-repairs) | Editor size and undo repairs | P3 | verified repair |
| [CR-015](FINDINGS.md#cr-015-editor-external-work-preservation) | Editor external work preservation | P3 | retain |
| [CR-016](FINDINGS.md#cr-016-movement-and-navigation-bounds) | Movement and navigation bounds | P3 | retain |
| [CR-017](FINDINGS.md#cr-017-central-integration-modules) | Central integration modules | P3 | opportunity |
| [CR-018](FINDINGS.md#cr-018-runtime-asset-containment-repair) | Runtime asset containment repair | P3 | verified repair |
| [CR-019](FINDINGS.md#cr-019-render-and-telemetry-bounds) | Render and telemetry bounds | P3 | retain |
| [CR-020](FINDINGS.md#cr-020-legacy-full-bot-and-seal-breaker) | Legacy full bot and Seal Breaker | P2 | open |

### Gameplay and game design

| ID | Area or system | Priority | Status |
| --- | --- | --- | --- |
| [CR-021](FINDINGS.md#cr-021-unequal-class-content-depth) | Unequal class content depth | P2 | open |
| [CR-022](FINDINGS.md#cr-022-class-mechanics-as-the-core-attraction) | Class mechanics as the core attraction | P3 | opportunity |
| [CR-023](FINDINGS.md#cr-023-four-shared-active-and-passive-slots) | Four shared active and passive slots | P2 | open |
| [CR-024](FINDINGS.md#cr-024-skill-point-specialization-and-experiment-friction) | Skill point specialization and experiment friction | P3 | opportunity |
| [CR-025](FINDINGS.md#cr-025-rank-pacing-and-later-numeric-rewards) | Rank pacing and later numeric rewards | P3 | open |
| [CR-026](FINDINGS.md#cr-026-attribute-tradeoff-readability) | Attribute tradeoff readability | P3 | open |
| [CR-027](FINDINGS.md#cr-027-talent-breadth-and-weighted-choices) | Talent breadth and weighted choices | P3 | open |
| [CR-028](FINDINGS.md#cr-028-discount-heavy-talent-identity) | Discount-heavy Talent identity | P3 | opportunity |
| [CR-029](FINDINGS.md#cr-029-tier-permission-versus-combat-readiness) | Tier permission versus combat readiness | P2 | open |
| [CR-030](FINDINGS.md#cr-030-xp-acceleration-across-progression) | XP acceleration across progression | P2 | open |
| [CR-031](FINDINGS.md#cr-031-early-ranger-spacing-sensitivity) | Early Ranger spacing sensitivity | P2 | open |
| [CR-032](FINDINGS.md#cr-032-finite-paragon-profile) | Finite Paragon profile | P3 | open |
| [CR-033](FINDINGS.md#cr-033-trial-access-prerequisite) | Trial access prerequisite | P3 | open |
| [CR-034](FINDINGS.md#cr-034-trial-structural-novelty) | Trial structural novelty | P2 | open |
| [CR-035](FINDINGS.md#cr-035-mutator-rewards-after-caps) | Mutator rewards after caps | P2 | open |
| [CR-036](FINDINGS.md#cr-036-class-relative-mutator-severity) | Class-relative mutator severity | P3 | open |
| [CR-037](FINDINGS.md#cr-037-progression-endpoints-and-replay-purpose) | Progression endpoints and replay purpose | P2 | open |
| [CR-038](FINDINGS.md#cr-038-later-class-legendary-acquisition-repair) | Later-class Legendary acquisition repair | P3 | verified repair |
| [CR-039](FINDINGS.md#cr-039-natural-power-breadth-differs-by-class) | Natural power breadth differs by class | P3 | open |
| [CR-040](FINDINGS.md#cr-040-item-level-and-attainable-power-ceiling) | Item level and attainable power ceiling | P2 | open |
| [CR-041](FINDINGS.md#cr-041-class-neutral-weapon-identity) | Class-neutral weapon identity | P3 | open |
| [CR-042](FINDINGS.md#cr-042-base-variant-choice-and-dominance) | Base variant choice and dominance | P3 | opportunity |
| [CR-043](FINDINGS.md#cr-043-enhancement-marginal-value) | Enhancement marginal value | P3 | open |
| [CR-044](FINDINGS.md#cr-044-set-category-dilution) | Set category dilution | P2 | open |
| [CR-045](FINDINGS.md#cr-045-set-duplicate-tails) | Set duplicate tails | P2 | open |
| [CR-046](FINDINGS.md#cr-046-set-and-legendary-opportunity-cost) | Set and Legendary opportunity cost | P3 | open |
| [CR-047](FINDINGS.md#cr-047-second-set-routing-and-payoff) | Second Set routing and payoff | P3 | opportunity |
| [CR-048](FINDINGS.md#cr-048-reroll-commitment-and-scaling-costs) | Reroll commitment and scaling costs | P3 | open |
| [CR-049](FINDINGS.md#cr-049-legendary-extraction-and-replacement-choices) | Legendary extraction and replacement choices | P3 | opportunity |
| [CR-050](FINDINGS.md#cr-050-potion-onboarding-and-survival) | Potion onboarding and survival | P2 | open |
| [CR-051](FINDINGS.md#cr-051-late-gold-utility) | Late Gold utility | P2 | open |
| [CR-052](FINDINGS.md#cr-052-merchant-equipment-breadth) | Merchant equipment breadth | P3 | open |
| [CR-053](FINDINGS.md#cr-053-sale-versus-salvage-valuation) | Sale versus salvage valuation | P3 | opportunity |
| [CR-054](FINDINGS.md#cr-054-death-and-reload-incentives) | Death and reload incentives | P2 | open |
| [CR-055](FINDINGS.md#cr-055-attack-speed-affects-all-skill-cooldowns) | Attack speed affects all skill cooldowns | P2 | open |
| [CR-056](FINDINGS.md#cr-056-ordinary-attacks-resolve-immediately) | Ordinary attacks resolve immediately | P3 | open |
| [CR-057](FINDINGS.md#cr-057-evade-categories-and-geometry) | Evade categories and geometry | P2 | open |
| [CR-058](FINDINGS.md#cr-058-elemental-defensive-asymmetry) | Elemental defensive asymmetry | P3 | open |
| [CR-059](FINDINGS.md#cr-059-poison-and-burn-refresh-rules) | Poison and burn refresh rules | P3 | open |
| [CR-060](FINDINGS.md#cr-060-basic-attack-rank-outside-slots) | Basic attack rank outside slots | P3 | open |
| [CR-061](FINDINGS.md#cr-061-knight-defensive-commitment) | Knight defensive commitment | P3 | opportunity |
| [CR-062](FINDINGS.md#cr-062-barbarian-fury-starting-state) | Barbarian Fury starting state | P3 | open |
| [CR-063](FINDINGS.md#cr-063-assassin-deliberate-mark-consumption) | Assassin deliberate mark consumption | P3 | opportunity |
| [CR-064](FINDINGS.md#cr-064-summoner-caps-and-control-cost) | Summoner caps and control cost | P3 | open |
| [CR-065](FINDINGS.md#cr-065-boss-and-theme-breadth) | Boss and theme breadth | P2 | open |
| [CR-066](FINDINGS.md#cr-066-monster-role-foundation) | Monster role foundation | P3 | opportunity |
| [CR-067](FINDINGS.md#cr-067-boss-warning-and-phase-quality) | Boss warning and phase quality | P3 | opportunity |
| [CR-068](FINDINGS.md#cr-068-normal-objective-effort-and-payoff) | Normal objective effort and payoff | P2 | open |
| [CR-069](FINDINGS.md#cr-069-optional-event-risk-and-reward) | Optional event risk and reward | P3 | open |
| [CR-070](FINDINGS.md#cr-070-trial-chamber-completion-boundaries) | Trial Chamber completion boundaries | P3 | open |
| [CR-071](FINDINGS.md#cr-071-corridor-topology-and-class-value) | Corridor topology and class value | P3 | open |
| [CR-072](FINDINGS.md#cr-072-training-transfer-to-live-combat) | Training transfer to live combat | P3 | open |
| [CR-073](FINDINGS.md#cr-073-world-narrative-and-campaign-arc) | World narrative and campaign arc | P3 | opportunity |

### UI UX and player experience

| ID | Area or system | Priority | Status |
| --- | --- | --- | --- |
| [CR-074](FINDINGS.md#cr-074-build-detail-vertical-collisions) | Build detail vertical collisions | P1 | open |
| [CR-075](FINDINGS.md#cr-075-build-detail-horizontal-overflow) | Build detail horizontal overflow | P3 | open |
| [CR-076](FINDINGS.md#cr-076-town-service-label-collisions) | Town service label collisions | P2 | open |
| [CR-077](FINDINGS.md#cr-077-competing-world-and-hud-regions) | Competing world and HUD regions | P2 | open |
| [CR-078](FINDINGS.md#cr-078-locked-exit-guidance-ignores-unfinished-objectives) | Locked exit guidance ignores unfinished objectives | P2 | open |
| [CR-079](FINDINGS.md#cr-079-summoner-help-ignores-remapped-keys) | Summoner help ignores remapped keys | P3 | open |
| [CR-080](FINDINGS.md#cr-080-target-ring-and-actual-targeting-intent) | Target ring and actual targeting intent | P3 | open |
| [CR-081](FINDINGS.md#cr-081-pointer-miss-and-automatic-pursuit) | Pointer miss and automatic pursuit | P2 | open |
| [CR-082](FINDINGS.md#cr-082-small-resizable-game-window-crops-content) | Small resizable game window crops content | P3 | open |
| [CR-083](FINDINGS.md#cr-083-fixed-logical-size-and-text-accessibility) | Fixed logical size and text accessibility | P3 | opportunity |
| [CR-084](FINDINGS.md#cr-084-build-page-discoverability) | Build page discoverability | P3 | opportunity |
| [CR-085](FINDINGS.md#cr-085-player-facing-identifiers-and-jargon) | Player-facing identifiers and jargon | P3 | open |
| [CR-086](FINDINGS.md#cr-086-truncated-skill-names-and-shared-icons) | Truncated skill names and shared icons | P3 | open |
| [CR-087](FINDINGS.md#cr-087-comparison-units-differ-from-item-descriptions) | Comparison units differ from item descriptions | P3 | open |
| [CR-088](FINDINGS.md#cr-088-hook-and-set-breakpoint-comparison) | Hook and Set breakpoint comparison | P3 | opportunity |
| [CR-089](FINDINGS.md#cr-089-crowded-ground-loot-label-priority) | Crowded ground loot label priority | P3 | open |
| [CR-090](FINDINGS.md#cr-090-display-filter-and-auto-loot-rules) | Display filter and Auto-Loot rules | P3 | opportunity |
| [CR-091](FINDINGS.md#cr-091-inventory-limits-and-character-replay) | Inventory limits and character replay | P3 | opportunity |
| [CR-092](FINDINGS.md#cr-092-preset-usability-and-exact-item-ownership) | Preset usability and exact item ownership | P3 | opportunity |
| [CR-093](FINDINGS.md#cr-093-item-protection-scope) | Item protection scope | P3 | opportunity |
| [CR-094](FINDINGS.md#cr-094-immediate-skill-respec-confirmation-inconsistency) | Immediate skill respec confirmation inconsistency | P3 | opportunity |
| [CR-095](FINDINGS.md#cr-095-onboarding-from-combat-to-complete-run) | Onboarding from combat to complete run | P2 | opportunity |
| [CR-096](FINDINGS.md#cr-096-ime-composition-feedback) | IME composition feedback | P3 | open |
| [CR-097](FINDINGS.md#cr-097-input-and-broader-accessibility) | Input and broader accessibility | P3 | opportunity |
| [CR-098](FINDINGS.md#cr-098-comfort-settings-and-non-color-cues) | Comfort settings and non-color cues | P3 | opportunity |
| [CR-099](FINDINGS.md#cr-099-class-and-monster-visual-identity) | Class and monster visual identity | P3 | opportunity |
| [CR-100](FINDINGS.md#cr-100-animation-categories-lag-the-skill-roster) | Animation categories lag the skill roster | P3 | open |
| [CR-101](FINDINGS.md#cr-101-sound-vocabulary-and-important-event-priority) | Sound vocabulary and important-event priority | P3 | opportunity |
| [CR-102](FINDINGS.md#cr-102-boss-blast-label-can-describe-another-enemy-hazard) | Boss BLAST label can describe another enemy hazard | P3 | open |
| [CR-103](FINDINGS.md#cr-103-status-effect-visibility-priority) | Status effect visibility priority | P3 | open |
| [CR-104](FINDINGS.md#cr-104-post-run-feedback-and-learning) | Post-run feedback and learning | P3 | opportunity |
| [CR-105](FINDINGS.md#cr-105-map-inspection-and-objective-navigation) | Map inspection and objective navigation | P3 | opportunity |
| [CR-106](FINDINGS.md#cr-106-live-event-choice-interaction) | Live event choice interaction | P3 | open |
| [CR-107](FINDINGS.md#cr-107-nine-class-character-selection) | Nine-class character selection | P3 | opportunity |
| [CR-108](FINDINGS.md#cr-108-corrupt-character-isolates-all-title-access) | Corrupt character isolates all title access | P3 | opportunity |

### Documentation validation and release

| ID | Area or system | Priority | Status |
| --- | --- | --- | --- |
| [CR-109](FINDINGS.md#cr-109-current-versus-historical-assessment-navigation) | Current versus historical assessment navigation | P3 | addressed by review |
| [CR-110](FINDINGS.md#cr-110-playtest-guide-retains-old-live-settings-expectation) | Playtest guide retains old live-settings expectation | P3 | open |
| [CR-111](FINDINGS.md#cr-111-minor-stale-source-documentation) | Minor stale source documentation | P3 | open |
| [CR-112](FINDINGS.md#cr-112-long-cumulative-reference-guides) | Long cumulative reference guides | P3 | opportunity |
| [CR-113](FINDINGS.md#cr-113-documentation-checks-are-strong-but-limited) | Documentation checks are strong but limited | P3 | retain |
| [CR-114](FINDINGS.md#cr-114-full-source-test-suite-result) | Full source test suite result | P3 | retain |
| [CR-115](FINDINGS.md#cr-115-default-parallel-runner-and-latency-sensitive-tests) | Default parallel runner and latency-sensitive tests | P3 | open |
| [CR-116](FINDINGS.md#cr-116-current-source-ci-scope) | Current-source CI scope | P3 | retain |
| [CR-117](FINDINGS.md#cr-117-frozen-macos-release-acceptance) | Frozen macOS release acceptance | P2 | unverified |
| [CR-118](FINDINGS.md#cr-118-release-provenance-and-platform-scope) | Release provenance and platform scope | P3 | retain |
| [CR-119](FINDINGS.md#cr-119-balance-evidence-versus-deterministic-fixtures) | Balance evidence versus deterministic fixtures | P2 | opportunity |
| [CR-120](FINDINGS.md#cr-120-representative-audit-matrices-omit-later-systems) | Representative audit matrices omit later systems | P3 | open |
