# Scriptfall review and remediation

Review date: **2026-10-12**. Reviewed baseline:
[`a37cdf694f0b6fbccd376f124fd05e4c8853acd6`](https://github.com/fastyangmh/scriptfall/commit/a37cdf694f0b6fbccd376f124fd05e4c8853acd6).

This review covers the current offline ARPG and trusted local Python controller.
It combines source inspection, executable defect reproductions, regression tests,
deterministic gameplay fixtures and rendered UI inspection. Findings below are
specific defects with a verifiable correction; severity describes player impact,
not an assertion that every reviewed area needs a redesign.

**All 11 confirmed findings are corrected and regression-verified; none remains
open in this review.** The acceptance gates below apply to the final source and
its associated main-branch CI run. Native and subjective verification limits are
listed separately at the end.

## Findings and correction status

P1 means durable progress can become incorrect. P2 means an observable gameplay,
interaction, scripting or save-validation contract is incorrect. P3 means a bounded error-reporting
or acceptance-tool coverage defect.

| ID | Severity | Finding | Status |
| --- | --- | --- | --- |
| RUN-01 | P1 | Completing a run and entering another in one command batch assigns the clear to the wrong persistent run | Fixed; regression verified |
| UX-01 | P2 | Voluntary living retreat is presented as death | Fixed; regression verified |
| UX-02 | P2 | Ground loot labels can cover combat and hazard warnings | Fixed; regression verified |
| UX-03 | P2 | Outgoing skill effects, actor reactions and sounds can replay after a same-tick scene transition | Fixed; regression verified |
| GAME-01 | P2 | Patient Mark reports bonus damage before temporary enemy mitigation | Fixed; regression verified |
| GAME-02 | P2 | Directional line-of-sight ties allow one-way attacks around blocked corners | Fixed; regression verified |
| TECH-01 | P2 | A failed nested script command batch can partially merge into its parent | Fixed; regression verified |
| TECH-02 | P2 | Cooldown reads reject a learned skill after it is unequipped | Fixed; regression verified |
| TECH-03 | P3 | Training writes on a read-only World API raise an incidental TypeError | Fixed; regression verified |
| TECH-04 | P2 | Empty saves can pass audit and import with invalid global preferences | Fixed; regression verified |
| QA-01 | P3 | The elite gallery crops four current modifiers and still claims a six-modifier catalog | Fixed; regression verified |

### RUN-01: preserve the completed run before executing the next entry

At the baseline, queueing `world.exit_dungeon()` and then
`world.enter_dungeon(seed=99, tier=2)` while at an active tier-one exit completes
both transitions in one simulation tick. Application observation sees run two
before it sees the incremented completion count: run one remains incomplete and
run two is marked complete. Saving and reloading reconstructs completed normal
tiers as `{2}`, although the actual clear was tier one. The same boundary affects
Trial progression and the ordinary `Interact` exit command.

The correction exposes the successful dungeon-to-town transition before a
subsequent entry executes. Remaining accepted intentions retain their FIFO
order and queue capacity accounting. Voluntary retreat keeps its existing rule
of discarding pending encounter intentions. Rejected exits do not delay other
commands. Regression coverage is in
`tests/test_audit_run_history.py`, including durable
save/reload and a failed-save retry.

### UX-01: distinguish retreat from death

The domain already emits `run_failed` with `reason='returned_to_town'` for a
living retreat and does not emit `player_died`. Presentation previously treated
every `run_failed` as `YOU DIED`, adding an unknown damage cause. This gives the
wrong result in the HUD, embedded world view and World details.

Presentation identifies voluntary abandonment using the explicit reason,
retains the actual preceding run and explains that no clear was earned. Only a
death displays a death label and damage cause. The correction and rendered
label checks are covered by `tests/test_audit_experience.py`
and the existing `tests/test_return_to_town.py`.

### UX-02: prioritize readable combat warnings above loot

A rendered fixture places a rare sword label over the complete `BLAST` warning:
the warning occupies `(417, 219, 56, 22)` and the loot label
`(329, 219, 295, 22)`. Each layout was individually within the viewport, but the
two systems did not share exclusion regions. Drawing the loot label last hides
the danger cue.

World labels reserve their occupied rectangles before loot placement.
Rendering and click hitboxes use the same resulting layout. Dense loot uses
overflow where a label fits; keyboard inspection remains available even when
warnings leave a lane no label space. See
`tests/test_audit_experience.py` and the visual priorities in
[art direction](../ART_DIRECTION.md).

### UX-03: discard outgoing presentation events at the scene boundary

An ordinary queued Whirlwind followed by ReturnToTown in one tick leaves the
living town player in an attack pose and renders the outgoing dungeon's skill
effect at its old coordinates. Scene cleanup runs, but the subsequent event
pass replays same-tick events from the preceding scene. Tick age cannot separate
the commands' event order, and old combat sounds have the same issue.

Monotonic transition-event IDs exclude outgoing spatial effects, actor reactions
and sounds while retaining new-scene events and character-level notices.
An actual death outcome has one death cue; a voluntary return does not
sound like death. Regression coverage includes retreat, normal completion,
entry followed by a new cast, and a renderer that skips an intermediate town
frame in `tests/test_audit_experience.py`.

### GAME-01: report the resolved Patient Mark bonus

Patient Mark previously consumed the ready mark and emitted its bonus before
Warden/Keeper defenses adjusted the damage event. An executable defended-target
fixture reported a bonus of `63.84375`, while the difference between marked and
ordinary resolved hits was `27.13359375`.

Mark augmentation and its event follow temporary target mitigation while
remaining before HP application and on-hit effects. The multiplier stays +75%;
the reported amount is the resolved additional damage before the existing
overkill clamp. Tests cover both eligible consumer skills, defense combinations,
ordinary hits and critical/RNG parity. See
`tests/test_audit_gameplay.py` and
[class mechanics](gameplay/CLASS_MECHANICS.md).

### GAME-02: make blocked geometry reciprocal

With a wall at cell `(1, 2)`, player cell `(1, 1)` and a cultist at `(3, 2)`, the
baseline Bresenham tie handling reports blocked player-to-enemy sight but clear
enemy-to-player sight. An ordinary MonsterAI update damages the player even
though the public enemy observation is empty. This is an obstruction asymmetry,
not a documented monster detection advantage.

The correction uses reciprocal obstruction checks, preserving the existing
rule that diagonal steps cannot cut blocked corners. Closed-door changes select
the applicable cached result. Tests verify both directions,
real monster attacks and unobstructed controls without adding gameplay RNG draws.
Previously one-way clear rays now block both ways. Consequently, affected combat
trajectories can differ from older revisions; deterministic replay is compared
within the same content revision, not across this intentional geometry correction.
See `tests/test_audit_gameplay.py` and
[monster behavior](gameplay/MONSTERS.md).

### TECH-01: commit nested intentions atomically

For capacity three, an outer callback stages two moves and a nested callback
stages two more. When the nested overflow is caught, the first nested move was
already appended to the parent and later executes. A failed callback therefore
leaks an accepted intention despite the documented batch rollback contract.

The complete child-to-parent merge is validated before changing the parent, then
merged atomically. Successful nested FIFO ordering, outer rollback,
pending-queue capacity checks and command payload validation are preserved. Regression tests
exercise real nested runtimes as well as the queue boundary in
`tests/test_audit_integrity.py`.

### TECH-02: read preserved cooldowns for learned skills

`player.cooldown(skill_id)` searched only equipped views. Unequipping a learned
skill therefore changed a valid remaining-cooldown read into an unknown or
unlearned error even though the SkillBook preserved its timer.

The read now resolves from the learned catalog. Unknown and unlearned IDs still
raise the documented error; unequipped skills remain unavailable for casting.
All nine classes have regression coverage; both generated references are updated
from their shared source.
See `tests/test_audit_integrity.py`,
[programming guide](../SCRIPTING.md) and [API reference](../API_REFERENCE.md).

### TECH-03: give read-only training the standard API error

`WorldAPI(snapshot).start_training()` called a missing command sink directly and
raised `TypeError`; the other World writes explicitly raise `RuntimeError` with
`no command sink`. The same guard now covers training, retaining the
authoritative service/range validation when a sink exists. The complete World
write boundary is covered in `tests/test_audit_integrity.py`.

### TECH-04: validate settings even after the last character is removed

An empty database with syntactically valid JSON but invalid preferences, such as
`master_volume=2`, passes the baseline `check_all()` and is published by the import
path. Reading its preferences afterwards rejects the same data. Character loads
validate settings, but an empty save previously skipped that validation.

Full audits now validate global preferences independently when no character is
loaded. Import rejects invalid audio, automation or UI dimensions before publishing
the destination, preserving source bytes and removing temporary import files.
Default and customized valid empty saves still round-trip. These cases are in
`tests/test_audit_integrity.py`; the storage boundary is described in
[architecture](../ARCHITECTURE.md).

### QA-01: make the elite gallery cover the current catalog

`tools/elite_gallery.py` described six modifiers and positioned each additional
modifier on another row of a fixed viewport. The current catalog contains ten;
the four final modifiers landed below the 210-pixel world view. The resulting
image could not substantiate the tool's claim to show all elite cues.

The corrected gallery derives its count and card layout from the current catalog
and renders each modifier in its own labelled bounds. All ten names and cues fit
inside the output, without advancing combat. The regression checks actual colored
cue pixels in every card, rendered labels and bounds; the complete image was also
inspected. This checks cue coverage rather than enemy balance or native visual
acceptance.

## Review coverage and evidence

| Review area | Contracts examined and evidence | Result |
| --- | --- | --- |
| UI/UX and readable combat | Nine-class HUD, target/status/objective display, world/loot labels, scaled pointer coordinates, overflow inspection; 15 game-screen fixtures and targeted pygame tests | UX-01 and UX-02 corrected; existing fixed HUD bounds and detached rendering checks pass |
| Controls and play experience | Living R, remapping, held input release, editor focus, modal ownership, pause/step, town services, inventory/build workspace, save/retry and run transitions | RUN-01 corrected; the existing return-to-town and lifecycle suites remain applicable |
| Character appearance and monster cues | Class sprite/animation metadata, role/elite names, warning shapes, all current elite modifier illustrations and resource asset validation | QA-01 correction verifies complete gallery coverage; no replacement-art claim |
| Sound and hit feedback | Authoritative damage events, bounded VFX, paused/reduced-flash behavior, mixer/device failure, missing clips, channel budget, scene transitions and cast/impact cue dispatch | UX-03 corrected; audio resilience and combat-feedback regressions pass |
| Gameplay and builds | Nine class resources, Mark/defense ordering, skill rank budgets, attributes/talents, Sets/Legendary eligibility, minion limits/orders, costs and cooldowns | GAME-01 and TECH-02 corrected; class/defense/Set and catalog tests pass |
| Monster design and counterplay | Detection versus geometry, ordinary attacks, boss phases, warned attacks, support effects, bounded spawns, navigation and exactly-once death/reward handling | GAME-02 corrected; real-AI obstruction regressions and shared world/navigation suites pass |
| Objectives, rewards and end game | Boss Hunt/Purge/Seal Breaker membership, optional encounters, tier/Trial gates, mutators, Trials 11–15 density/scaling, Paragon caps and restored unlocks | RUN-01 corrected; Trial/mutator/density tests pass, including six public-strategy Trial runs for Warrior/Ranger/Mage in Catacombs/Infernal |
| Economy and ownership | Loot generation, carried/equipped/stashed identities, crafting/batch transactions, sequences, protection and rollback | No additional defect reproduced in the inspected contracts; maintained economy/ownership regression coverage remains in the full suite |
| Code and architecture | Shared command authority, domain/UI/ORM separation, bounded queues/events/caches, seeded RNG, immutable observations, lifecycle adapters and explicit state transitions | RUN-01 and TECH-01 corrected; no new engine subclass, schema migration or bypass of shared authority |
| Persistence and scripts | SQLite preflight, all-character audit, preference validation, staged import, failed saves, runtime reload/budgets, nested callbacks and public read/write contracts | TECH-01 through TECH-04 corrected; invalid empty imports preserve source bytes and publish no destination |
| Unit tests and acceptance tools | Before/after defect reproductions, real runtime/API integration, complete-suite case accounting, reference generation, gallery and package-resource checks | Each finding has a maintained regression; generated evidence remains outside tracked source |
| Documentation | Current API names/semantics, mechanics/monster rules, control generators, architecture, packaged links, examples, schema claims and validation limitations | Current guides and generated references are synchronized with the correction set |

Focused suites overlap and their case counts must not be added as unique coverage.
The six named public-strategy Trial cases above do not establish a complete
nine-class balance comparison or a fresh-character journey to the final Trial.
Initialized endgame fixtures verify their declared state and rules.

The following source tests contain **104 new regression cases**:

| File | Cases | Main evidence |
| --- | --- | --- |
| `tests/test_audit_run_history.py` | 15 | Normal/Trial completion, both exit commands, save failure/retry/reload, FIFO/capacity and retreat cancellation |
| `tests/test_audit_gameplay.py` | 34 | Mark bonus facts with defense combinations and critical/RNG controls; reciprocal walls/doors/corners and a real cultist attack |
| `tests/test_audit_integrity.py` | 36 | Nested callback atomicity, all nine classes' learned cooldowns, all World write sinks and empty-save import validation |
| `tests/test_audit_experience.py` | 19 | Retreat/death presentation, event-order scene cleanup, audio dispatch, warning/loot rectangles, scaled clicks, dense stacks and elite gallery coverage |

### Acceptance gates

Corrections are regression-verified before the final source is frozen. Delivery
requires all of these checks on that source:

```sh
.venv/bin/python -m tools.run_tests --workers 1 --output build/validation/audit-final
.venv/bin/python tools/check_docs.py
.venv/bin/python -m tools.controls_docs --check
.venv/bin/python -m tools.sync_examples --check
git diff --cached --check
```

The complete runner rejects missing/duplicated cases, failures, errors, skips and
source changes during execution. Its receipt contains the exact collected count,
environment, per-file source hashes and result. The associated
[Source validation workflow](https://github.com/fastyangmh/scriptfall/actions/workflows/ci.yml)
checks the pushed commit again. Use the commit's own run and artifact when
reproducing this review; a green run for a different revision is not evidence for
the correction set.

Generated screenshots and receipts are under ignored `build/validation/`, including
the before/after loot-warning images and the game-screen fixtures beneath
`audit-experience/`. This maintained report records the findings, corrections,
contracts and verification procedure; generated receipts retain execution-specific
details. Source/test paths are code-formatted because distributions ship the guides
without the test checkout.

## Validation limits

Headless rendering and event tests can check layout, cue selection, input routing,
audio behavior and unchanged simulation state. They cannot certify physical
speaker/headphone quality, macOS IME and multi-monitor behavior or subjective
long-session enjoyment. Those require the native acceptance procedures in the
[tool guide](../tools/README.md). Existing original placeholder artwork and audio
are evaluated for correctness and readability against
[art direction](../ART_DIRECTION.md); this review does not claim production art
replacement or new playable content absent from the current roadmap.
