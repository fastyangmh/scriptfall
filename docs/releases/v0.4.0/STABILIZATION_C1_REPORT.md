# Scriptfall Stabilization Batch C1

> Historical baseline record. Counts, outcomes and task-scope statements describe
> this report’s original run. Use [the current index](../../README.md) for present rules;
> prior results do not establish current native or gameplay acceptance.

Combat Feedback and Effective-Value Presentation is implemented. This batch
changes observed facts and presentation, with small pure extractions from the
existing command paths. No gameplay balancing, new systems, release operation
or automatic C2 work is included. Native/frozen acceptance remains pending.

## Source identity and inherited evidence

Started 2026-10-02 (Asia/Taipei) at HEAD
`f57e2b7ef8336f7fd2ab04b76dadfeabea56a8c6`, with an empty index/working-tree
status. Actual source version **0.4.0**, persistence schema **11**, scripting
API **1.0**; all remain unchanged. B1/B2 reports and implementation were read.
Ignored `build/validation/batch-c1/start-identity.json` records HEAD, actual
status and SHA-256 hashes of source/tests/tools, pyproject and lockfile. Final
identity records the changed working tree rather than attributing it to HEAD.
No staging, commits, tags, pushes, publication, resets, stashes or cleanup were
performed. Original saves, backups and user scripts were untouched. Tests use
isolated temporary databases and maintained generated build fixtures.

B2's 1,579-test complete-suite receipt and unchanged-history/lifecycle evidence
were reused; no full starting baseline was rerun. The 1,000-history-row median
save improvement from 27.2 to 11.5 ms is save-fixture evidence only. Neither an
overall gameplay speedup nor historical deadline root-cause resolution follows.

## Historical findings and bounded changes

| Finding | Starting behavior already working | Remaining gap / C1 change |
| --- | --- | --- |
| Potion HUD | Definitions, stacks, cooldowns, authoritative rejection, town binding/count | Dungeon binding/count plus readiness, countdown and concise unavailable reason; rejected use enters existing notices |
| Poison/lightning stats | Final stat catalog and damage pipeline; item modifier labels | Both bonuses added to Inventory statistics with percentage formatting |
| Effective skills | Ranked definitions, immutable cached views, existing countdowns | Shared preparation adds current effective facts; Build and skill bar distinguish them from base and remaining values |
| Death recovery | Batch A deduplicated death/failure events capture context before teardown; B2 discards enemy ownership | Existing failure event now produces a bounded non-blocking explanation in town |

These gaps were verified from source and command/render tests; no duplicate
Potion or death measurement implementation was introduced.

## Authoritative facts and purity

`use_rejection` preserves the existing command's ordered checks: unknown ID,
dead, not owned, cooldown, full health. Both command and snapshot use it. Town,
dungeon and training use are still allowed; no new pause restriction was added.
Ready describes the observation and does not guarantee a later command succeeds.
The last Potion can leave both an empty stack and an active cooldown: HUD shows
both, rather than treating cooldown completion as sufficient. Purchase, rejected
use, successful use, expiration, death, isolated save/load and separate characters
are covered. Binding text uses `KEYMAP`; an override is tested.

`prepare_skill` extracts the exact existing ordered preparation:
Legendary → class mechanics/equipped passives → Sets. The cast calls the same
resolver. `skill_cooldown` extracts the unchanged attack-speed/CDR expression.
Neither helper spends resources, advances clocks, consumes RNG, emits events or
saves. Tests compare RNG, events, logs, vitals, cooldowns, mechanic counters,
commands and application revision/retry state across observations. Existing
rank-definition/view caches remain bounded by catalog and current context;
identical observations reuse SkillView objects. Snapshot construction prepares
one catalog and shares its equipped views rather than rebuilding per HUD label.
B1 callback observation reuse is unchanged.

SkillView retains `definition`, `resource_cost`, `cooldown` and
`remaining_cooldown`, adding `effective_definition`, `effective_resource_cost`,
`effective_cooldown` and `preview_reason`. Base values follow existing rank rules;
effective values describe pre-target preparation for the current build and
Combo/Flow/priming context. Missing spender requirements give None plus a reason.
Passives have no cast preview and still share four slots. A prepared value does
not establish learned/equipped/alive/resource/target eligibility. Remaining is
an already-started countdown, never recomputed from newer stats. Next-rank Build
facts are explicitly base values. Public scripting views and the generated API
browser/reference expose the same additions without an API-version change.

Target-dependent damage, critical outcomes, proc hits and post-hit refunds are
not predicted. Build damage facts are labeled Base; current cost/new-cast cooldown
and remaining are separately labeled. Active priming preparation is supported
by the existing resolver; no future priming or unknown target is assumed.

## Statistics and layout

The panel now covers every existing Stats field in four readable groups, using
the snapshot's final gameplay stats. Poison/lightning are fractional bonuses
formatted as percentages, including zero. Damage bonuses scale damage by
`1 + bonus`; critical damage is a multiplier (150% means 1.5x); resistance and
armor remain ratings. No poison/lightning resistance or DPS field was invented.
The existing class primary-stat meanings in gameplay documentation remain
unchanged; no attribute allocation was introduced.

Headless render checks use the supported scales **1, 2 and 3**, the actual fonts
and integer display transform. Initial screenshots exposed clipped Potion status
and overlap between lower statistics and equipped powers; corrected renders
and width/ink-bound checks are retained under `build/validation/batch-c1/`.
Dungeon tier/Trial and level share one row to make space for Potion facts.
Town/service behavior, Inventory/Build input, detached Programming Window and
Save/Discard/Cancel behavior are preserved. These renders do not certify native
input, human readability or every existing screen's UX.

## Death feedback ownership

Presentation consumes each authoritative `run_failed` event once by existing
event ID tracking, before ordinary old-event visual filtering. It stores one
immutable text tuple and its display tick: run number, dungeon theme/tier or
Trial, reliable damage type when provided (otherwise unknown), and the existing
return/XP/item outcome. It does not guess a killer or retain discarded entities,
run objects or additional history. A known damage type is not a killer identity.
Existing measurement/death deduplication and B2 roster cleanup are unchanged.

The notification expires after 600 simulation ticks (10 simulated seconds),
clears on entry to another dungeon or a new presentation/session, and requires
no acknowledgement. Pausing preserves the existing clock behavior. There is no
dismiss input, competing modal, click-through path, pause policy, save-format
change or script-runtime change. Repeated accelerated failures, normal successful
return, initial town, new simulation, unknown/known damage and expiration are
tested. Retention is one summary plus the existing bounded notices/events.

## Validation receipts

All raw receipts are ignored under `build/validation/batch-c1/`.

- Initial existing focused checks: **236 passed in 2.52s** (combat, builds,
  economy transactions, observation lifecycle).
- New-test development: **14 passed / 3 failed**, then **16 passed / 1 failed**,
  then **16 passed / 1 failed**. Fixture mistakes were respectively a wallet
  setter and unsupported target selectors, a guessed wallet method, and skipping
  Application's normal entry observation before teardown. Corrected to `gain`,
  legal skill targeting and `app.tick`; **17 passed** afterward. No assertions
  were weakened and no gameplay error was hidden.
- Broader focused regression: **177 passed in 2.45s**, including C1,
  presentation, session saves, B1 observations, stabilization and both
  Programming Window/UI suites.
- A new ink-bound assertion exposed the remaining one-pixel status clipping:
  **16 passed / 3 failed** (one failure per scale). Moved the rendered row up
  one pixel. Final C1 checks: **19 passed in .39s**. Earlier receipts remain.
- Initial complete suite: **1,595 passed / 3 failed in 105.32s**. Existing
  mobility tests require the ranked `cooldown …s` label; shortening it to CD
  broke those presentation assertions. Restored the full word while retaining
  Base semantics, with no test changes. Corrected mobility/C1 focus:
  **34 passed in .39s**. `first-full.log/xml` retain this complete attempt.
- Complete post-correction suite: **1,598 passed in 104.92s**, zero failures,
  errors or skips. Collection and JUnit IDs match exactly once
  (`validation-receipt.json`). This is the full maintained pytest collection,
  including long campaigns; no fast/full exclusion split exists. Total complete
  attempts: two, with the initial presentation failures recorded separately.
- `.venv/bin/python -m tools.check_docs` passes: 40 Markdown files, both
  generated API references, 42 syntax/API example checks, 136 snippets and license
  resources. `.venv/bin/python -m tools.controls_docs --check` and
  `git diff --check` pass.

`compare_gameplay.py` exports the clean starting HEAD's source/tools/examples to
an isolated temporary directory and compares exact measurement dictionaries with
the current source: **20 fixtures match exactly**, all 15 maintained builds plus
five four-piece Set builds. These exercise unchanged successful combat/resource
outcomes, not natural progression or wall-clock performance. It runs each source
once with no repeat-until-green loop. `.venv/bin/python -m tools.validate_examples`
passes **42 matching-class public-runtime examples**, 600 ticks each.

Maintained validation commands used after the relevant changes:

```text
.venv/bin/python -m pytest -q tests/test_combat_feedback.py
.venv/bin/python -m pytest -q tests/test_mobility_ranks.py tests/test_combat_feedback.py
.venv/bin/python -m pytest -q --junitxml=build/validation/batch-c1/full.xml
.venv/bin/python -m pytest --collect-only -q
.venv/bin/python -m tools.validate_examples
.venv/bin/python -m tools.check_docs
.venv/bin/python -m tools.controls_docs --check
git diff --check
```

The broader focused command listed `tests/test_combat_feedback.py`,
`tests/test_presentation.py`, `tests/test_session_save.py`,
`tests/test_observation_lifecycle.py`, `tests/test_stabilization.py`,
`tests/test_programming_ui.py` and `tests/test_programming_window.py` after
`.venv/bin/python -m pytest -q`. Exact deterministic comparison invocation was
`.venv/bin/python build/validation/batch-c1/compare_gameplay.py`; its archived
source and current-source dictionaries/logs are separate receipts.

Five-class C1 cast tests use legal ranked build fixtures with four-piece Sets,
Legendary powers and passives, measuring actual resource-spent facts and stored
cooldowns. They also change attack speed during an existing countdown, exercise
inactive/active Combo and Flow, passive exclusion, unequip/respec and restoration.
Queries preserve pending save state and repeated unchanged views reuse objects.

The complete suite retains Batch A/B1/B2 autosave retry, commit rollback,
snapshot isolation/reuse, discarded roster cleanup, unchanged history writes,
targeting/pickup, dirty-script protection and deterministic/campaign assertions.
No skips, timeout increases, removed tests or weakened assertions were introduced.

## Native/frozen status and acceptance

One source launch from the verified repository root used the supported
`.venv/bin/python -m scriptfall --user-data <temporary directory> --no-audio
--frames 1`. It exited before interaction with **The video driver did not add any
displays** and macOS service-connection errors (`native.log`). No repeat launch or
real user-data path was used. Native interaction remains pending. No frozen
candidate could receive native acceptance here; no released app was overwritten
or new frozen artifact certified.

When a display is available, accept source and a separately built frozen
validation candidate with isolated data:

1. Purchase/use the Potion in a dungeon; verify binding, count, rejected use,
   cooldown expiration and full-health/empty states at scales 1–3.
2. Inspect poison/lightning final percentages and base/effective/remaining skill
   facts; equip/unequip, change passives/Sets, respec and reload.
3. Fail an ordinary dungeon and a Trial; verify one non-blocking explanation,
   unknown source remaining unknown and no false result after normal return.
4. Exercise town/dungeon transitions, Save/quit/fresh-process Continue and a small
   B2 transition/history-save smoke on the same candidate.
5. Focus/edit the detached Programming Window and verify dirty-script
   Save/Discard/Cancel; confirm the notification creates no modal/input conflict.

## Remaining UX and bounded C2 input

Existing narrow sidebar help text can still truncate long control hints; this
batch does not redesign the sidebar or certify every interface. Native text
readability, focus, source/frozen transitions and fresh-process interaction
remain acceptance work. The feedback identifies available damage type rather
than inventing a killer; richer reliable source attribution would require its
own bounded evidence/data decision.

Design questions remain for C2/C3: attack speed shortening all new skill cooldowns,
context-dependent spender previews, crit-damage multiplier terminology and
conditional refunds/procs. Their rules were preserved exactly, not balanced.
Historical Ranger/Mage deadline causes remain unresolved; no deadline change or
root-cause claim is made. Recommended C2 input is the corrected C1 renders and
native checklist plus recorded class/build/context examples where terminology
still confuses players. Scope any follow-up to those demonstrated issues before
considering combat/progression redesign. C1 stops here.
