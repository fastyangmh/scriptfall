# Scriptfall review and remediation

Review date: **2026-10-12**. Reviewed baseline:
[`9fb729268c612605d6e4cdaf1b9704bf82ebaea8`](https://github.com/fastyangmh/scriptfall/commit/9fb729268c612605d6e4cdaf1b9704bf82ebaea8).

This review examines the current offline ARPG, its trusted local Python
controller, player experience, assets, persistence, tests and maintained guides.
Evidence includes exact-baseline reproductions, actual UI hosts and independent
database connections, real simulation commands, deterministic combat fixtures,
earned progression, source inspection and rendered UI inspection. Findings from
previous reviews remain covered by their tests and are not counted again.

**All four confirmed findings are corrected and regression-verified.** Final
delivery requires the complete acceptance gates and the pushed commit's own CI
result described below. Native and subjective verification limits are stated
separately; they are not represented as completed tests.

## Findings and correction status

P1 denotes loss of valid character progress. P2 denotes an observable gameplay,
input, observation or persistence contract violation. P3 denotes a bounded
maintenance inconsistency. Severity is based on demonstrated impact.

| ID | Severity | Finding | Status |
| --- | --- | --- | --- |
| T4-01 | P2 | An unrelated character save silently overwrites another session's shared preferences | Fixed; regression verified |
| U4-01 | P2 | Mouse 2/3 gameplay bindings submit commands from outside the game scene | Fixed; regression verified |
| G4-01 | P2 | Committed Grave Warden phase and cleave countdowns pause outside detection | Fixed; regression verified |
| G4-02 | P2 | A visible enemy on undiscovered terrain can prevent exploration from progressing | Fixed; regression verified |

### T4-01: persist the fields the user actually changed

Two characters can load the same database while its master volume is 0.7. After
character A explicitly saves 0.25, character B's ordinary XP autosave writes its
stale 0.7 snapshot back into the shared Settings row. A third database connection
confirms the loss before a later tick or shutdown can mask it. The same stale
whole-preference write occurs through several character lifecycle and transaction
paths. Title and game Settings also lose explicit intent when the selected value
is already equal to that window's loaded value.

`Application` now tracks pending preference fields and passes a validated write
selection to `SaveRepository`. Ordinary character saves preserve unrelated shared
settings. An explicit setting saves its selected field; applying Controls saves
the control map. Selecting the same local value still counts as explicit intent.
Settings and Controls expose only the current successful event's fields;
navigation, key capture, conflicts, cancellation and release do not repeat an old
write. The title, game and explicit launch options use the same boundary.

New-character creation initializes missing preference rows without replacing
existing values. A failed database commit keeps the intended fields available for
retry; successful persistence clears them. Existing repository callers that omit
the selection retain their documented complete-preference write behavior. Direct
Application preference replacement remains supported through comparison with the
last successful local state. No database migration or save-format change is
required.

Independent-connection regressions cover new, restarted and reopened sessions;
XP, transactions, explicit saves and close; different-field merging; same-value
intent; creation races; actual commit rollback and retry; title/game event
propagation; and invalid field rejection before mutation. Existing failure
injection wrappers accept and forward the new optional keyword while preserving
their original assertions.

This is durable shared storage. Another running session retains the settings it
already loaded until reopened; the change does not introduce live window
synchronization. See `tests/test_review4_integrity.py`,
`tests/test_review4_experience.py`, [architecture](../ARCHITECTURE.md),
[controls](controls/CONTROLS.md) and the [project guide](../README.md).

### U4-01: apply scene ownership to every mouse gameplay action

The actual host previously checked scene coordinates for mouse Attack, Evade,
Focus and Regroup, but omitted other valid mouse-bound gameplay actions. Binding
Mouse 2 or Mouse 3 to Interact, Pickup or Potion therefore allows a sidebar click
to open a shop, collect an item or consume a potion. Both GameScreen and embedded
Programming layouts reproduce the defect.

The existing world-coordinate guard now covers every non-skill mouse gameplay
action. Skills retain their existing explicit pointer-aim validation. Twelve
actual-host cases exercise three actions, two buttons and both layouts, including
sidebar, lower HUD/editor and letterbox positions. A press begun outside the
scene cannot become a gameplay press merely by dragging inward; release and a
fresh press inside the scene execute exactly one ordinary command.

The authoritative interaction, pickup and potion rules remain unchanged. Both
Controls references were regenerated from `tools/controls_docs.py`. See
`tests/test_review4_experience.py`, [controls](controls/CONTROLS.md) and
[art and interaction guidance](../ART_DIRECTION.md).

### G4-01: keep committed Boss warnings on their original deadline

Grave Warden can begin its half-health transition before ordinary AI has changed
its Brain from `idle`. The transition and first cleave preparation retain that
state. Leaving the 112-unit detection range then reaches the generic idle return
before `boss_phase()` advances its committed timer. The visual transition can
expire while the private countdown remains at 1.2 seconds; re-entry incorrectly
postpones a previously announced cleave.

The generic idle gate now allows an already committed phase transition or cleave
to reach the existing phase handler. That handler still owns the timer, current
circle/line-of-sight hit validation, death cleanup and eligibility for a new
warning. Once the commitment completes outside perception, ordinary idle behavior
resumes. No new pursuit, summon, detection range, damage coefficient or RNG draw
was introduced.

Regressions use actual ticks and public Teleport/Evade commands at normal Tier 1,
Tier 10 and Trial 15 scaling. They cover escape, original-deadline re-entry,
source death and one reward, real Counter retaliation, open/closed doors,
owned-minion damage with distant-owner feedback redaction, and an uncommitted
distant Boss remaining idle. These are scaled encounter fixtures, not earned
Trial-15 completions. See `tests/test_review4_gameplay.py` and
[monster counterplay](gameplay/MONSTERS.md).

### G4-02: keep player observation consistent with discovered terrain

The first nine-class natural campaign exposed a reproducible Warrior stop at
level 17, tick 35,323, in its fifth dungeon. Campaign seed 27005 generated that
Tier 4 run with seed 27009. At `(825.8, 344)`, the controller repeatedly observes
a Crypt Keeper near `(928.3, 360)` through physical visibility, while the
Keeper's tile is outside discovered map geometry. `path_to()` consequently
returns an empty route, and the controller submits Explore, which is interrupted
by the same enemy. The Keeper alternates between pursuit and return at a line-of-
sight boundary. Sampling after a tick can show no visible enemy even though every
controller callback encounters it.

A separate run added observation-only tracing. It reproduced the original stop,
run outcomes, callback count, final serialized state and save roundtrip without
changing the strategy, seed, execution budget or progress watchdog. This identifies
an observation/exploration interaction; waypoint movement does not overshoot.

`Simulation._can_observe(position)` now combines discovered terrain with current
physical visibility. Enemy observations, first-discovery events, Explore,
identity-bearing combat/reward feedback and displayed logs use this boundary.
Owned minion health and identity remain available while unknown positions and
targets are omitted. Warning views evaluate the warning's position, so danger on
known visible floor remains visible even when its caster is hidden.

The predicate is read-only: it does not discover terrain, advance the simulation
or consume RNG. Physical AI, incoming damage, Guard, Counter, retaliation, status
ownership, warning countdowns
and reward/RNG authority retain their existing rules. Frozen historical events
keep facts that were observable when they were published. The normal perception
radius, discovery shape/cache, navigation, campaign policy and stop conditions
are unchanged.

Nineteen regressions cover actual navigation in the generated seed-27009 layout;
read-only observations; first enemy/Boss discovery and retained history; doors;
AI perception on unknown floor; all four hazard families; Boss phase/blast/summon
feedback; real Counter damage and identical rewards/RNG; Evade/death sources;
owned minion health; actual Frozen on-hit ownership and redacted effect views;
and training without terrain. The bounded layout fixture advances with ordinary
movement and then still stops when the enemy becomes observable. It reconstructs
the earlier visited route with 497 known cells instead of the full failure's 496;
the relevant boundary, frontier and actor coordinates are retained. The separate
full campaign trace establishes the exact original reproduction. Known terrain,
current visibility and a reachable route remain distinct facts. See
`tests/test_review4_navigation.py`, [scripting observations](../SCRIPTING.md),
[architecture](../ARCHITECTURE.md) and the generated [API reference](../API_REFERENCE.md).

## Review coverage

| Review area | Evidence and disposition |
| --- | --- |
| UI/UX and controls | Actual title/game hosts, modal ownership, Settings/Controls intent, remapped mouse input, fitted coordinates, physical press ownership and keyboard/pointer alternatives; T4-01 and U4-01 corrected |
| Gameplay and play experience | Ordinary command authority, manual/Python parity, skill readiness, four shared active/passive slots, build changes, class resources, equipment and earned progression; G4-01 and G4-02 addressed |
| Endgame content | Normal Tier 1–10, finite Trial 1–15 access/scaling/density contracts, Paragon cap/overflow, rewards and optional objectives; earned campaign scope is stated separately below |
| Monster design | Detection, line of sight, doors, pursuit, tactical/support/elite roles, Boss commitment, summon ownership and death cleanup; committed phase deadlines corrected |
| Character appearance | Nine-class identity/facing, actor outlines and selection, current sprite/animation contracts, GameScreen and Character workspace fixtures; no additional identity/layout defect reproduced |
| Hit feedback and presentation | Tick-based VFX, damage feedback, warnings, source visibility, scene cleanup, immutable snapshots and nondrawing RNG; current presentation boundaries checked |
| Audio | Event-to-cue selection, playback limits, optional clip/device failures, ambience channel isolation, scene transitions and actual PCM integrity; no additional audio defect established |
| Persistence and lifecycle | Independent-connection writes, restoration, restart, close, rollback/retry, item ownership, deletion/concurrency guards and historical migration coverage; T4-01 corrected without changing schema 16 |
| Code and architecture | Shared simulation, damage/reward, transaction and observation boundaries; focused changes reuse those owners, preserve trusted-local scripting and API 1.0, and avoid speculative redesign |
| Unit tests and tooling | Exact-baseline failure/control accounting, actual-host and public-command regressions, complete serial collection, unchanged-source identity, retained natural-campaign failure and same-seed correction |
| Documentation and maintenance | Current behavior in architecture, monster, scripting and controls guides; generated API/Controls copies, packaged examples, links, code snippets and intentional duplicate sources |

A reviewed area does not automatically require a redesign. Current original
placeholder art and synthesized audio have been examined against their documented
scope; this review does not label them finished production artwork or certify
subjective enjoyment. Existing finite progression limits remain explicit in
[progression](gameplay/PROGRESSION.md) and the [roadmap](../ROADMAP.md).

## Regression accounting

| Test file | New cases | Exact baseline evidence | Corrected result |
| --- | ---: | --- | --- |
| `tests/test_review4_integrity.py` | 22 | 16 existing-API behavior cases fail; six cases exercise the new selection interface | 22 pass |
| `tests/test_review4_experience.py` | 27 | 18 behavior cases fail; nine additional failures indicate the new intent interface is absent | 27 pass |
| `tests/test_review4_gameplay.py` | 14 | Seven countdown cases fail; seven controls pass | 14 pass |
| `tests/test_review4_navigation.py` | 19 | 16 behavior cases fail; three controls pass | 19 pass |

Initial focused persistence, UI/audio and gameplay groups passed **405**, **565**
and **805** cases respectively. Those groups overlap the new tests and complete
suite; their counts are not additional unique coverage. Twenty-one existing test
wrapper signatures in sixteen files were adapted to accept the optional preference
selection and, when delegating, forward it unchanged. Their original assertions
remain in place; these changes are not counted as new test cases.

The navigation/observation correction passed a further **375-case** focused group,
including its 19 new cases, the 14 new Warden cases, existing dungeon,
observation-lifecycle, monster, Boss, Evade and Summoner coverage. This also
overlaps the complete suite. The final collection contains **6,602 cases**,
including **82 new regressions** over the baseline's 6,520 cases. No execution
budget was relaxed and no failing case was excluded to obtain these results.

The first complete serial integration run retained **6,573 passes and 29 failures**,
with zero errors/skips, every collected case executed once and unchanged source.
Twenty-seven failures came from one test-only save-monitor wrapper that had not
yet accepted the new keyword. Two reward fixtures moved the player to a distant
monster and forced physical visibility without discovering that floor. The
wrapper now forwards the keyword, and the two fixtures use ordinary `discover()`
and assert real known/visible terrain before combat; all original reward,
Paragon, objective and exactly-once assertions remain. A separate economy rollback
fixture now also checks that its intended failing save function actually ran,
avoiding a passing assertion caused by an unrelated signature error. The targeted
**30-case** integration recheck passed. The complete serial acceptance gate below
is then repeated against the final unchanged files. These integration corrections
change test setup and interception only; the production code used for the
successful natural campaigns and 51 examples is unchanged.

## Earned progression through endgame

The maintained `tools.natural_progression` driver starts each campaign with a
fresh level-1 character and uses ordinary public commands, naturally earned items,
XP and currency under production script budgets. The selected general policy uses
the original fixed seed for each class. All nine campaigns are run serially with
`--max-ticks 120000 --require-endgame`. There is no initialization of character
levels, gear, completions, history or rewards to skip progression.

The corrected matrix passed for **all nine classes**, completing **123 of 123
entered dungeons** over **497,259 simulation ticks**. Every class completed normal
Tiers 1–10 and completed Trial 1 twice. All nine save/reload roundtrips passed;
there were no runtime errors, command rejections, watchdog stops or failed run
outcomes. Maintained source content stayed unchanged throughout this matrix.

| Class | Seed | Simulation ticks | Completed / entered runs | Final level |
| --- | ---: | ---: | ---: | ---: |
| `warrior` | 27005 | 52,783 | 14 / 14 | 40 |
| `ranger` | 27006 | 52,957 | 13 / 13 | 40 |
| `mage` | 27007 | 65,035 | 13 / 13 | 40 |
| `rogue` | 27008 | 52,657 | 13 / 13 | 40 |
| `martial_artist` | 27009 | 57,775 | 14 / 14 | 40 |
| `summoner` | 27004 | 62,395 | 15 / 15 | 40 |
| `knight` | 27003 | 55,057 | 14 / 14 | 40 |
| `barbarian` | 27002 | 48,433 | 14 / 14 | 40 |
| `assassin` | 27001 | 50,167 | 13 / 13 | 40 |

The initial Warrior failure remains part of the evidence. With G4-02 corrected,
the same Warrior seed, policy and limits completed all 14 runs in 52,783 ticks,
including the previously blocked seed-27009 dungeon. No easier seed, relaxed
budget, different strategy or initialized progression replaced the failed run.

The gate includes reaching level 40 and completing four further runs before
returning to town. Receipts retain actual run histories, resource samples, item
identities, command rejections and progression ledgers. Save/reload checks cover
currency, materials, equipment, skill points, attributes and talents. Accelerated
execution seconds are not human playtime. A fixed policy and one seed per class
provide cross-class functional evidence, not an exhaustive comparative balance
study or complete human Trial-15 playthroughs.

## Presentation, resources and documentation checks

Render generators produced **15 GameScreen images**, **18 Character workspace
images**, and **55 management-panel images plus one atlas**, including **130**
skill-detail inspections. Representative Boss/objective HUD, resized GameScreen,
Warrior Overview and panel atlas were visually inspected. The generators also
check snapshot/RNG immutability and relevant layout bounds. Image counts do not
imply that every image received a separate visual review.

The manifest contains **130 sprite entries and 16 sounds**. All 16 WAV files
fully decode as 22,050 Hz, 16-bit, mono PCM. None is empty, all-silent, invalid or
truncated. The 12 effects span approximately 0.035–0.300 seconds; the four ambience
loops are two seconds each. No original PCM sample reaches a signed 16-bit full-
scale rail; the highest original-file peak is about -12.83 dBFS. This does not
measure clipping after simultaneous mixing, physical speakers or subjective
sound quality. Event/cue and device-failure behavior is covered by audio tests.

All **51 matching-class public-runtime examples passed** without script errors.
The canonical and packaged examples correspond byte for byte. The maintained
documentation check passed local-link validation across **32 Markdown files**,
both generated API references, **51** example syntax/API checks, **368** Python
snippets, current schema/example claims and required license resources. Both
Controls references also pass their generator's synchronization check.

The macOS `--validate-only` packaging check passed with **146 resources** and the
existing version 0.4.0. It validates the release inputs and command; it is not an
executed macOS build or native application test. The final report is included in
the complete-suite source identity and the final documentation checks.

## Redundant code and documentation

The source/documentation/configuration scan found 57 groups of exactly equal text
files, all with an identified packaging, synchronization or compatibility purpose:

| Intentional duplicate | Groups | Maintained reason |
| --- | ---: | --- |
| Canonical and packaged example strategies | 51 | The external strategies and built-in browser expose the same examples; the full-bot group also preserves the legacy `scripts/player.py` entry |
| Example catalog | 1 | Both environments enumerate the same examples |
| Strategy and loot-filter helpers | 2 | Copyable strategies and packaged resources use the same policies |
| API and Controls references | 2 | Canonical generated references and their packaged copies |
| Empty package markers | 1 | Three independent packages retain their regular-package markers |

The required copies match byte for byte and have maintained generators or
synchronizers. Identical placeholder sprites also retain distinct manifest keys
so individual assets can later be replaced. Their purpose is documented in
[Contributing](../CONTRIBUTING.md).

After excluding intentional resource mirrors, an exact-block scan of 129
production Python modules found no repeated block of 30 consecutive nonblank,
noncomment lines with indentation removed. These checks do not
prove the absence of shorter patterns or semantically similar implementations.
No removable duplicate production module or unnecessary whole guide was
established. This report replaces the prior maintained review in place; obsolete
local review attachments are not restored.

## Final acceptance gates

Finish source and documentation changes before the complete serial gate:

```sh
PYTHONPATH=src SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy \
  .venv/bin/python -m tools.run_tests --workers 1 \
  --output build/validation/audit4-full-final-2
PYTHONPATH=src .venv/bin/python tools/check_docs.py
PYTHONPATH=src .venv/bin/python -m tools.controls_docs --check
PYTHONPATH=src .venv/bin/python -m tools.sync_examples --check
PYTHONPATH=src .venv/bin/python tools/build_release.py --platform macos --validate-only
git diff --cached --check
```

The full-suite runner checks that every collected case executes exactly once,
with no failures, errors or skips, and compares maintained source content before
and after execution. Its receipt includes the environment, file hashes, per-case
accounting and outcome. The correction set is delivered only after this gate and
the pushed commit's own main-branch
[Source validation workflow](https://github.com/fastyangmh/scriptfall/actions/workflows/ci.yml)
succeed. A passing workflow for the reviewed baseline is not acceptance of the
new commit. Source validation and `--validate-only` do not build, launch, notarize
or publish a native macOS release.

Generated evidence belongs under ignored `build/validation/audit4-*`: the per-area
before/after receipts, retained original and corrected natural campaigns, render
fixtures, resource scans, documentation/example checks and final full-suite
summary. This report retains the current findings, decisions and evidence scope;
the receipts retain execution-specific details and tested content identity.

## Validation limits

Headless SDL rendering, injected host events and simulated commands establish
the tested layout, input, feedback and gameplay contracts. They do not establish
native macOS keyboard/IME, multi-monitor, actual speaker/headphone quality or
long-session human enjoyment. The original placeholder art and synthesized sounds
remain within [art direction](../ART_DIRECTION.md). Native and human procedures
are documented in the [tool guide](../tools/README.md); this review does not mark
those unexecuted procedures as passed or treat future product scope as a repaired
software defect.
