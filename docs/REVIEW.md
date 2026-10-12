# Scriptfall review and remediation

Review date: **2026-10-12**. Reviewed baseline:
[`c3a9f59089d5aadb3dfa3e3c0d2179edfd6510d2`](https://github.com/fastyangmh/scriptfall/commit/c3a9f59089d5aadb3dfa3e3c0d2179edfd6510d2).

This is a fresh review of the offline ARPG and trusted local Python controller
following the previous correction set. It combines source inspection, executable
before/after defect reproductions, real command/host integration, deterministic
combat fixtures and rendered UI inspection. Severity describes observed impact;
it does not imply that every reviewed area needs redesign.

**All six confirmed findings are corrected and regression-verified; none remains
open in this review.** The acceptance gates below apply to the final source and
its associated main-branch CI run. Native and subjective verification limits are
listed separately at the end.

## Findings and correction status

P1 means durable progress or saving can become incorrect. P2 means an observable
gameplay, visual or scripting contract is incorrect. P3 means a bounded control
consistency issue with working recovery alternatives.

| ID | Severity | Finding | Status |
| --- | --- | --- | --- |
| T2-01 | P1 | Accepted dungeon seeds can make the resulting run impossible to save | Fixed; regression verified |
| G2-01 | P2 | Ordinary enemy attacks can use line of sight from before movement and hit through a wall | Fixed; regression verified |
| G2-02 | P2 | A committed Ash Tyrant BLAST freezes when the player leaves its leash | Fixed; regression verified |
| U2-01 | P2 | Accepted directional skills leave the actor and facing effects pointed the wrong way | Fixed; regression verified |
| T2-02 | P2 | Standard dataclasses with postponed annotations fail during script loading | Fixed; regression verified |
| U2-02 | P3 | A second saved World details binding opens the panel but cannot close it | Fixed; regression verified |

### T2-01: validate seeds before entering an unsavable run

The public `world.enter_dungeon(seed=2**63)` succeeds at the baseline. Application
then appends that seed to run history, but SQLite cannot store the integer:
autosave and close fail with `Python int too large to convert to SQLite INTEGER`.
The character remains in a live dungeon while the committed entered-run count
stays zero. `seed=True` also passes entry and later fails strict history validation.
A base seed at the largest supported value exposes the same overflow on the next
implicit entry.

`game/seeds.py` now owns the exact signed 64-bit range and rejects booleans and
non-integers. Application rejects unsupported overrides before opening a database;
CLI errors use ordinary argparse exit behavior before import, SDL or recovery.
Simulation construction, world entry and persistence validation share the same
contract. Invalid entry retains the current run, terrain, combat RNG and durable
history.

Explicit seeds are retained exactly. Implicit seeds preserve base-plus-entered-run
addition for ordinary values and wrap within the signed range at overflow, so a
character created at the maximum seed can continue playing. Both town Trial
previews use the same calculation. The boundary fixture previews the actual
Drought, Restless Ground and Relentless roll that entry receives at the minimum
seed, rather than the unwrapped calculation's Ironclad roll.

Regressions cover direct Python entry, ordinary object interaction, MIN/MAX and
zero, startup errors, changed saved overrides, restart/reload, repository rollback
and both actual host/embedded previews. See `tests/test_review2_integrity.py`,
`tests/test_review2_application.py`, [programming](../SCRIPTING.md),
[architecture](../ARCHITECTURE.md) and the generated [API reference](../API_REFERENCE.md).
No save-schema migration is required.

### G2-01: resolve ordinary attacks from current positions

A legal Cultist position at `(60.5, 62.7)`, a player at tile `(5, 1)` and a wall
at `(4, 4)` produce clear sight before movement. In an ordinary AI update the
Cultist retreats to approximately `(59.2257, 64.4933)`, where current sight is
blocked, but still deals two fire damage using the earlier `clear` flag. The
public observation no longer sees that enemy at the moment of the invalid hit.
The same defect affects other ranged roles and closed doors.

`Simulation._enemy_attack()` rechecks the living source and target, range,
cooldown and current source-to-target geometry before damage. A blocked attempt
consumes no attack RNG or recovery and cannot trigger Counter or elite on-hit
effects. All ordinary callers and minion targets share this authority.

The regression uses real collision, navigation and AI, including the actual
fixed-step update, four ranged roles, walls/doors, reopening a door, minions and
dead-combatant controls. See `tests/test_review2_gameplay.py` and
[monster behavior](gameplay/MONSTERS.md). This extends the earlier reciprocal
line-of-sight correction to the separate timing of an attack after movement.

### G2-02: keep a committed warning on simulation time

An initialized level-six Mage can use ordinary Teleport and two Evades to leave
an Ash Tyrant's 240-unit leash during a committed BLAST. After 133 simulation
ticks, the baseline still retains the warning with about 0.7833 seconds remaining.
No movement command was rejected. The warning countdown is below the idle/leash
early returns, so a player who leaves the engagement can freeze that committed
hazard indefinitely.

Existing BLAST aims now advance before those early returns and resolve exactly
once at expiry. Their center remains fixed; current radius/geometry still govern
damage. New acquisition retains its existing perception and recovery rules,
and the resolution update cannot acquire a replacement warning. Source death
and synchronous Counter/retaliation stop subsequent actions.

The public-command regression observes the pending warning at tick 59 and its
resolution at tick 60, then checks that waiting outside the leash does not cause
hidden reacquisition. It covers normal, Tier 10 and Trial 15 monster stats.
Existing Boss counterplay tests retain radius/door boundaries, five-second
recovery, death cancellation and exactly-once rewards. See
`tests/test_review2_gameplay.py`, `tests/test_boss_counterplay.py` and
[Boss mechanics](gameplay/MONSTERS.md#boss-mechanics-and-counterplay).

### U2-01: use the committed direction for actor and effect facing

A Ranger pointer-casting Multishot to the right produces the correct ordinary
command and `skill_cast` direction `(64, 0)`. Its event aim remains at the caster's
origin, however, so the baseline presentation's `aim - origin` calculation leaves
the actor facing down. A leftward Cleave likewise draws its slash arc on the
right despite resolving the leftward attack.

Presentation now uses an explicit event direction for actor facing and directional
effect geometry. Targeted and positioned casts retain their recorded aim fallback;
self-centered actions retain previous facing. The correction does not mutate
commands, snapshots, events, combat RNG or damage rules.

Rendered before/after screenshots were inspected for Multishot and Cleave. The
before images were produced from the exact reviewed baseline presentation blob,
not a reconstructed approximation. Regressions exercise pointer, keyboard and
public Python orders, all four cardinal directions, actor pixels, Cleave arc
pixels, target/self fallback, read-only rendering and event deduplication. See
`tests/test_review2_experience.py` and [art direction](../ART_DIRECTION.md).

### T2-02: supply standard module identity during script execution

A normal player script using `from __future__ import annotations` and a
`@dataclass` fails at the baseline before `update()` can run. Dataclass annotation
handling looks up the defining module, but the runtime executes an unregistered
`ModuleType`, causing an `AttributeError` during that lookup. The same missing
module context affects later forward-reference introspection.

Each runtime now owns a separate private module identity. Its controlled execution
scope registers the candidate module during load and the active module during
callbacks, then restores the prior `sys.modules` entry in `finally`. This supports
ordinary dataclasses, `ClassVar` and `get_type_hints` without permanently retaining
inactive player modules. Nested runtimes can resolve their own and their caller's
types independently.

Existing command/observation batches and execution limits remain in place.
Failed execution still discards its intentions; failed reload retains the healthy
strategy for explicit recovery. Tests verify successful later callbacks, nested
runtime isolation, reload recovery and registration cleanup on exceptions, line
limits and deadlines. See `tests/test_review2_integrity.py`,
[the runtime guide](../SCRIPTING.md#lifecycle-errors-and-reload) and
[architecture](../ARCHITECTURE.md#scripting-runtime-and-catalog).

### U2-02: resolve both World details aliases through the same keymap

With valid saved bindings `world_info=('x', 'y')`, either key opens World details,
but Y cannot close it. The actual host remains paused at tick six after pressing
Y again. The primary-key comparison also incorrectly accepts Ctrl/Cmd/Alt + X,
bypassing the normal action resolver's modified-key exclusion. Escape remains a
working recovery action, so this is a control consistency defect.

The panel now uses the shared named action matcher for its toggle. Both saved
aliases close it and resume gameplay; modified shortcuts follow the established
exclusion. Escape and the labeled Close control keep their behavior. Tests use
the actual event loop, verify no catch-up during pause, and cover all three
modifier families. See `tests/test_review2_experience.py` and the regenerated
[controls reference](controls/CONTROLS.md).

## Review coverage and evidence

| Review area | Contracts examined and evidence | Result |
| --- | --- | --- |
| UI/UX and play experience | Actual host routing, secondary bindings, modal focus, held-input release, live loot/event inspection, fitted pointer coordinates and warning/loot exclusions | U2-02 corrected; retained control and layout regressions remain applicable |
| Character appearance and hit feedback | Current actor/elite assets, committed direction, attack/cast reactions, bounded VFX, event deduplication and scene transitions | U2-01 corrected; before/after pixels and four rendered screenshots inspected |
| Audio and accessibility | Current cue dispatch, missing clips/device failure, channel limits, reduced-flash behavior, death versus retreat and scene cleanup | No additional defect reproduced in these contracts; existing audio/feedback regressions remain in the full suite |
| Gameplay, classes and builds | Class resources/rank budgets, Mark/Counter/refund hooks, minion inheritance/orders, cooldowns, Talents, Paragon and Set/Legendary effects | No additional build/economy defect reproduced; shared combat and build suites remain applicable |
| Monster design and counterplay | Actual ranged retreat, walls/doors, minion targets, committed warnings, leash/perception, reaction death and bounded rewards | G2-01 and G2-02 corrected with ordinary commands/AI and deterministic fixtures |
| End game and rewards | Tier/Trial access, high-tier source stats, mutators and preview parity, density, optional encounter reward ownership, completed-run unlocks and restored history | T2-01 and G2-02 cover seed/timer boundaries; existing Trials, mutators, density and progression suites remain applicable |
| Persistence and lifecycle | Valid/invalid character and run seeds, save rollback, restart/reload, imports, preferences, immutable observations and bounded queue behavior | T2-01 corrected; no schema change or alternate persistence path |
| Code and architecture | Shared authoritative attack/seed boundaries, domain/UI/ORM separation, module lifetime, nested callback isolation and rollback | T2-02 corrected; focused changes reuse established ownership boundaries |
| Unit tests and acceptance | Executable defects, normal public commands, real host integration, targeted before/after evidence and complete-suite case accounting | Each finding has maintained regressions; generated output remains outside source |
| Documentation | Mechanics, animation, controls, runtime support, seed bounds, generated API/controls copies, packaged guide links and verification claims | Current guides describe the corrected behavior; generated references come from their maintained sources |

The previous round's completed-run observation, retreat presentation, reciprocal
geometry, warning/loot layering, scene cleanup, Mark damage facts, nested command
atomicity, cooldown reads and save-import validation remain covered by their
maintained tests. They are not counted as new findings in this round.

The following files add **134 regression cases**. Focused suites overlap; their
reported totals must not be added as unique coverage.

| File | Cases | Main evidence |
| --- | --- | --- |
| `tests/test_review2_gameplay.py` | 20 | Post-movement walls/doors at real AI and fixed-step boundaries, minion/death guards, public mobility and timed BLAST at normal/Tier 10/Trial 15 stats |
| `tests/test_review2_experience.py` | 40 | Directional actor/VFX pixels, pointer/keyboard/Python parity, scene read-only behavior, both saved World details aliases and modified shortcuts |
| `tests/test_review2_integrity.py` | 49 | Seed ranges and persistence, default/object entry wrapping, dataclass/annotation compatibility, nested modules and exception/budget cleanup |
| `tests/test_review2_application.py` | 25 | Invalid startup/CLI boundaries, actual changed seed overrides, restart/reload and normal/embedded Trial preview parity |

Initialized high-tier and Trial fixtures verify the stated rules; they do not
establish a complete nine-class balance comparison or a fresh-character journey
from level one through the final Trial. Existing deterministic public-strategy
and progression tests retain their declared fixture and stopping conditions.

### Acceptance gates

Corrections are regression-verified before the final source is frozen. Delivery
requires all of these checks on that source:

```sh
.venv/bin/python -m tools.run_tests --workers 1 --output build/validation/audit2-final
.venv/bin/python tools/check_docs.py
.venv/bin/python -m tools.controls_docs --check
.venv/bin/python -m tools.sync_examples --check
git diff --cached --check
```

The complete runner rejects missing/duplicated cases, failures, errors, skips and
source changes during execution. Its receipt contains the exact collected count,
environment, per-file source hashes and result. The associated
[Source validation workflow](https://github.com/fastyangmh/scriptfall/actions/workflows/ci.yml)
checks the pushed commit again. Use the commit's own run and artifact; a green run
for a different revision is not evidence for this correction set.

Generated receipts and screenshots are under ignored `build/validation/`, including
`audit2-final/` and `audit2-experience/`. This maintained report records the findings,
corrections, contracts and verification procedure. Generated receipts retain
execution-specific details. Source/test paths are code-formatted because packaged
distributions ship the guides without a test checkout.

## Validation limits

Headless rendering and event tests can check layout, cue selection, input routing,
audio behavior and unchanged simulation state. They cannot certify physical
speaker/headphone quality, macOS IME and multi-monitor behavior or subjective
long-session enjoyment. Those require the native acceptance procedures in the
[tool guide](../tools/README.md). Current original placeholder artwork and audio
are evaluated for correctness and readability against
[art direction](../ART_DIRECTION.md); this review does not claim production-art
replacement or new playable content absent from the current roadmap.
