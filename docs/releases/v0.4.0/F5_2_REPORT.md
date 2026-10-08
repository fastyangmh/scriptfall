# F5.2 — Optional dangerous rooms

> Historical baseline record. Counts, outcomes and task-scope statements describe
> this report’s original run. Use [the current index](../../README.md) for present rules;
> prior results do not establish current native or gameplay acceptance.

F5.2 adds exactly Elite Hunt and Trial Chamber through the F5.1 event authority.
The [event guide](../../gameplay/DUNGEON_EVENTS.md) defines placement, compositions,
requirements, rewards, immutable API facts and run lifecycle.

Baseline: clean index/worktree at `53629a044bf02519ddb89841323bc4509f837080`;
application 0.4.0, schema 14, scripting API 1.0; 2,291 collected tests and 18 F5.1
event tests. No version, schema, runtime deadline, player saves or original Python
scripts changed. Git/release mutations remain manual.

A separate seeded 40% roll adds at most one encounter to a suitable ordinary room,
with equal selection of the two types. Seeds 0–99 at tier 1 produced 17 hunts,
20 chambers and 63 dungeons without a dangerous room. Geometry, mandatory enemies and F5.1
placements are preserved. Discovery hides optional markers until normal fog reveals
them. Acceptance is explicit through the mouse panel or `player.choose_event`.
Hunt requires two complementary elites; chamber requires two waves of two enemies
while staying inside the room. Both remain independent of boss/exit completion.

Completion grants one bundle: 10 Gold per tier and two/three existing elite loot
rolls. Ordinary member XP/drops still use the existing deduplicated combat pipeline,
including friendly-minion owner attribution. Completion state is terminal before
reward generation. Private membership and run-local waves are never serialized;
Continue starts in town with acquired inventory/resources. Hidden rolls and
undiscovered room data are not public views.

## Automated measurements

`python -m tools.f5_2_measurements` completed twelve initialized level-20, tier-3,
bare starter/rank-one public-runtime fixtures (both encounters across all six
classes, alternating themes), with no deaths or script errors. Completion took
57–247 ticks; damage received was 2.527–24.384. Summoner minions dealt 22.228/56.237
damage in its Hunt/Chamber fixtures. These isolated fixtures clear ordinary enemies;
they are not natural progression or human acceptance.

Each cell below is mean equipment drops from 100 completion bundles: warrior,
loot namespace zero, seeds 0–99, sequential run IDs and existing marker cells as
declared reward fixtures. Ordinary
member drops/XP/materials are excluded. Every bundle also grants the listed Gold.

| Tier / Trial | Hunt | Chamber | Gold | Item levels |
| --- | --- | --- | --- | --- |
| 1 | 1.75 | 2.69 | 10 | 2–4 |
| 3 | 1.85 | 2.76 | 30 | 15–17 |
| 7 | 1.79 | 2.70 | 70 | 35–37 |
| 10 | 1.85 | 2.64 | 100 | 50–52 |
| 7 / Trial 15 | 1.87 | 2.71 | 70 | 65–67 |

Equipment count is bounded by two/three. Hunt samples with no equipment occurred
3/1/2/0/0 times respectively; all still paid Gold. Legendary outcomes remained
ordinary table outcomes (5–17 per 100 bundles); none are guaranteed. These 1,000
samples are provisional automated facts, not human-validated economy balance.
Receipts are under ignored `build/validation/batch-f5-2/`.

## Validation

Focused F5.2/F5.1 checks: 49 passed (31 new cases plus 18 existing cases).
Coverage includes determinism, unchanged legacy layout, fog-safe immutable views,
refusal, explicit activation, partial/final/simultaneous kills, bounded waves,
duplicates, failures, six-class combat attribution, Summoner, isolated persistence,
manual/Python parity and normal exit/run cleanup.

Initial focused results were 17 passed / 1 failed, then 42 passed / 7 failed,
then 48 passed / 1 failed; corrections subsequently passed all 49.
Initial failures retained: the old combined event-count assertion needed separate
legacy and dangerous bounds; new fixture assumptions incorrectly expected guaranteed
equipment, omitted normal discovery needed for summon placement, and excluded the
restored town training dummy. These fixtures were corrected to the existing rules.
One remaining save-fixture drop-count assumption was corrected before the focused
checks passed. The first complete suite executed all 2,322 cases once, with three
documentation failures because this report's linked target had not yet been created.
The maintained headless tools passed all 43 flows: `tools.campaigns` (25),
`tools.mobility_parity` (3), `tools.natural_economy_campaigns` (10), and
`tools.set_economy_scenarios` (5). `tools.validate_examples` passed 44 matching-class
examples; `tools.save_layouts` passed 23 current-schema layouts. `tools.build_audit`
passed 15 fixtures and 91 skills at ten ranks; `tools.strategy_measurements` passed
its deterministic fixtures. `tools.check_docs` and `tools.controls_docs --check`
passed (both generated API references, 44 example API checks, 162 Python snippets).

A read-only archive of baseline HEAD source ran the same unactivated, seed-2,
level-3, tier-1 public strategy against all six classes. Final and baseline results
matched exactly, including every gameplay event digest, ticks, completion, deaths,
XP, level and Gold. Optional discovery adds only an appended marker/view; acceptance
intentionally adds members, their ordinary loot/XP and completion bundles. The first
comparison harness failed while deep-copying immutable mapping-proxy facts; one
bounded retry with recursive factual serialization passed. This was a probe issue,
not a gameplay or runtime-budget failure.

Final complete suite: `python -m tools.run_tests --output
build/validation/batch-f5-2/final-full` passed **2,322 tests**, zero failures/errors/
skips, all eight workers successful, and every collected case executed exactly
once (27.67 seconds). This is the one bounded full-suite retry after completing
this report and the final UI/persistence-test adjustments. Gameplay code is final.
The initial receipt remains in `full/`; the passing receipt is in `final-full/`.
No budgets or assertions were weakened to accommodate runtime timing.

## Native/frozen acceptance and limits

One native display probe failed with `pygame.error: The video driver did not add
any displays`. It was not retried. Native graphical and frozen acceptance remain
pending. On a display-capable host use `.venv/bin/python -m scriptfall --user-data
<fresh temporary directory>` (the existing verified isolation option), and verify:

- Reveal the optional marker through fog; inspect and Leave without spawning.
- Activate both encounter types manually; confirm enemy/modifier readability.
- Clear the hunt and both chamber waves; confirm one ground reward bundle.
- Leave the chamber and die/return; confirm failure, cleanup and no completion reward.
- Repeat acceptance with Python and a Summoner; verify no accidental minion activation.
- Save/quit/Continue; verify town restoration, retained acquired rewards, no run replay.
- Repeat the same acceptance against a manually prepared frozen build; check Programming Window focus/input isolation.

Replayability remains bounded: one optional room at most, fixed theme compositions,
no sealed arena or timer, no saved mid-run encounters, and provisional reward balance.
Recommended F5.3 scope: human acceptance and measured tuning of existing optional
encounters, with additional composition variants only if evidence supports them.
F5.3 has not started. No staging, commits, tags, pushes, publication or version
changes were performed.
