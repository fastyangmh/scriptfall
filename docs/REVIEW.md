# Scriptfall comprehensive review — 2026-10-13

## Scope and acceptance standard

This review starts from `main` commit
`df8e0a35031bdc995259900e72e891d86e941aac` and covers the candidate that adds this
report. The baseline's 664 tracked files were retrieved at that exact revision
and verified against their Git blob hashes; the complete tree matched
`8cdb891eaa4cf86e0ac3f176a2a5b4d7e9700589`. Historical migration inputs use the
actual existing `v0.1.0` and `v0.2.0` objects, with their original hashes verified.

The review combines source inspection, independent review of the proposed
repairs, regressions that fail against the original implementation, ordinary
public-runtime gameplay, persistence checks, and rendered UI inspection. A
finding requires a reproducible failure with a concrete player or maintenance
impact. Different tastes in art, more content, arbitrary numerical buffs, and
rewriting already-correct descriptions are not treated as defects.

The retained product contracts are nine classes, four shared active/passive
skill slots, arrow-key manual movement, shared manual/Python command authority,
fixed simulation ticks and seeded RNG, existing player scripts and saves, and
macOS Apple Silicon as the application build target. Level 40, normal dungeon
tier 10, Trial 15 and Paragon 20 are the current finite progression limits.

## Confirmed findings

All four findings are P2: they break a supported gameplay or interaction path,
without establishing save corruption or a universal inability to start/play.

| ID | Player impact | Root cause | Repair | Status |
| --- | --- | --- | --- | --- |
| SF-01 | A legal Martial Artist build pays too much Spirit and can receive no benefit from an invested cost Talent. | Talent preparation counts Spirit Discipline's flat reduction as part of the percentage-discount budget. | Share the percentage-efficiency calculation and keep the flat reduction before the common 50% percentage stage. | Fixed |
| SF-02 | A Warden/Pursuer elite can activate protection/speed after its visible warning has expired when the player escapes and returns. | Idle AI stops its affix timer while status effects continue to advance. | Advance already-committed warning deadlines through idle, retaining the existing acquisition/recovery policy. | Fixed |
| SF-03 | A nearer chest behind a wall prevents E, the HUD action, or an event panel from selecting a slightly farther usable object. | Nearest-object selection happens before geometry validation, with separate HUD and input implementations. | Use one shared range/geometry-aware target selection boundary. | Fixed |
| SF-04 | A Python move order to a floor coordinate that cannot fit the player's collision footprint never completes and reports no failure. | Navigation validates the destination tile but not the exact destination footprint. | Reject the unreachable exact position through the existing failed-route path. | Fixed |

### SF-01 — Preserve the value of cost Talents

The affected code is `src/scriptfall/game/talents.py:prepare()`. A valid level-40
four-slot example uses Turning Sweep, Spirit Discipline, Counter Cadence and
Counter, with the Ready Sweep Talent while Counter's readiness window is active. At rank 1
for Turning Sweep and rank 5 for the two passives, the old implementation charges
8.8 Spirit both with and without the 10% Talent.

The established order is a fixed Spirit reduction with a minimum of 1, then
ordinary/conditional/Talent percentage discounts with a shared 50% ceiling, then
the existing equipment Set stage. The correct paid cost is therefore
`(16 - 5) * (1 - 0.20 - 0.10) = 7.7`. The fixed reduction does not consume the
percentage budget. With the same passives, the corrected rank-5 and rank-10
costs are 6.02 and 4.9; the no-Talent control remains 8.8 at rank 1.

`skill_resource_efficiency()` in `game/skills.py` now supplies the common
percentage calculation to skills, combat mechanics and Talents. This removes a
duplicate formula and fixes the underlying calculation used by current/next-rank
previews, `skill_ready()` and actual commands. It does not raise the percentage
cap. Tests cover legal four-slot builds, real Flow/Counter sequences, rank
1/5/10, Returning Hand 2/4-piece bonuses, exact resource thresholds, atomic
insufficient-resource rejection, the cap, and conditional-effect expiry.

The eight new regressions produce **7 failures / 1 pass on the original source**
and **8 passes after repair**. The related skill/Talent/combat/Set/Legendary suite
passed **945 cases**. The current skill guide and Programming guide describe the
same ordering; the Programming guide also provides the numerical example.

### SF-02 — Keep elite warnings and resolution on one clock

The affected code is `src/scriptfall/game/monsters/ai.py`. After three engaged
seconds, Warden/Pursuer displays a one-second warning. A player who moves out of
detection range can let the enemy return home to idle during that warning. The
warning status still expires with simulation time, but the old early return
stops the corresponding brain timer. Re-entry later completes that stale timer
and produces an ability activation without its matching current warning.

The repair permits only an already-acquired warning to finish while the source
is idle. Warden's two-second protection and Pursuer's three-second speed effect
then expire through the existing effect clock. Idle enemies do not acquire new
warnings; initial acquisition and recovery retain their engaged-AI timing.
The repair adds no RNG draws and changes no damage values, Arcane Zone placement
rules, or ordinary engaged-AI behavior.

Six regressions cover both modifiers escaping to idle, re-entry halfway through
a warning, and never-engaged enemies. They produce **4 failures / 2 passes** when
loading the baseline `monsters/ai.py` against the candidate's remaining source,
and **6 passes with the repaired AI**. The related monster/elite
suite passed **154 cases**. The monster guide now states the actual committed
warning behavior. Independent review checked tick order, single advancement per
tick, full active duration, death cleanup and the no-new-acquisition boundary.

### SF-03 — Make nearby interaction select a usable candidate

On a 16-unit grid, a legally standing player at `(52, 52)` can be 16.97 units
from a discovered chest behind a corner and 20.40 units from an unobstructed
chest. Both distances are below the 26-unit interaction range. Previously the
HUD showed no action and E submitted the blocked chest, although an explicit
command for the other chest succeeded.

`src/scriptfall/ui/input.py:nearby_object()` now considers in-range candidates
in distance order and returns the first whose interaction geometry is clear.
`interact_nearest()` uses that same result, aligning the HUD, keyboard and event
panel. Every resulting command still passes domain validation.

Tests exercise the actual host E and HUD click paths, a live event, all four
town NPCs, a closed target door, blocked/far/dead/spent candidates, and a locked
exit that must retain objective feedback. Explicit far/blocked pointer targets
still receive their authoritative rejection message. Reads do not advance
simulation or RNG. Fifteen regressions produce **8 failures / 7 passes on the
original implementation** and **15 passes after repair**; the related interaction suite
passed **155 cases**. The controls generator and both generated copies were
updated together. The obsolete separate selection logic and unused import were
removed.

### SF-04 — Reject floor coordinates that cannot hold the actor

This is reproducible in the ordinary town map without substituting terrain.
From the legal position `(20, 40)`, `player.move_to(17, 40)` points at a walkable
tile but overlaps its neighboring wall with the three-unit collision footprint.
The old navigator returns success on every tick, the actor stays at `(20, 40)`,
and the destination remains pending without a navigation message. Boundary
controls `(19, 40)` and `(24, 40)` are valid and complete normally.

The repair validates the exact destination with the same footprint rule used by
movement. Invalid targets use the existing unreachable-route feedback and clear
the pending destination; they are not silently relocated. Known-tile routing,
explicit door interaction, valid exact boundary coordinates and the tile-center
output of `world.path_to()` retain their established meanings.

The four-line production correction is confined to
`src/scriptfall/game/dungeon/navigation.py`. Fifteen regressions produce
**8 failures / 7 passes on the original implementation** and **15 passes after
repair**. They cover walls/corners/map edges, exact legal contact and non-center
positions, closed-door footprint changes, replacing existing waypoints,
immediate recovery to a legal point in the same tile, bounded failure retries,
unknown terrain and the mapless fallback. The related navigation, dungeon,
Summoner, manual-control and world-action suite passed **292 cases**.
The Programming guide now distinguishes exact endpoint validity from a path to
the destination tile's center.

## Coverage and conclusions

| Area | Evidence and conclusion |
| --- | --- |
| Character identity and mechanics | Reviewed all nine class definitions and their resource/mechanic paths: Combo, Flow/Counter, minion orders, Resolve, Berserk and Mark. SF-01 fixes an actual build interaction. |
| Active/passive skills and build diversity | Reviewed ranked skills, shared slots, conditional costs, cooldowns, readiness, Talents, Legendary and Set interactions. UI detail scrolling covers 130 class-skill entries, including shared skills; that is not a claim of 130 unique definitions. |
| Monsters, bosses and combat readability | Reviewed role/elite definitions, AI, warning timers, target/line-of-sight rules, telegraphs, death cleanup and objective inclusion. SF-02 closes the confirmed warning-clock defect. |
| Dungeons and endgame | Reviewed objective state, normal/Trial entry and completion, reward source levels, unlock boundaries, XP/Paragon accounting and separated random streams. Finite content caps are intentional scope, not automatically defects. |
| Input logic and navigation | Reviewed focus/modal ownership, remapping, held movement, manual attacks, mouse hit testing, nearby interaction, navigation and command validation. SF-03 and SF-04 correct supported actions that could stall. |
| All interface families | Reviewed title/create/continue/recovery, Character's seven sections, Inventory/Build, Merchant/potions/sell, Forge services, Stash, loot/events, Settings/Pause, world details and Programming/editor window routing. Render fixtures supplement source and host-event tests. |
| Art, animation, audio and hit feedback | Inspected existing pixel-art presentation and rendered panels; reviewed asset lookup, animation selection, effect/telegraph priority and event-to-audio paths. Missing/corrupt optional sound and mixer failure are covered by existing resilience tests. Subjective final quality remains a human assessment. |
| Persistence and recovery | Reviewed load/restore/restart/close, per-domain transaction callbacks, independent-connection visibility, commit rollback, stale/deleted sessions, monotonic timestamps, item ownership and preference-field merging. Existing old-source migration tests use the actual historical revisions. |
| Scripting and architecture | Reviewed bounded callback execution, reload/healthy-module recovery, atomic command batches, nested capacity checks, immutable observations and cache lifetimes. Game-domain code does not import pygame or SQLAlchemy. Local Python remains explicitly trusted code, as documented. |
| Tests, performance and redundancy | Added behavioral regressions instead of implementation-only checks; retained runtime budgets, RNG, source identity and exact collection accounting. Removed duplicate interaction selection and percentage-efficiency calculation. Deliberate packaged references/examples, compatibility entry points and asset keys remain because they have live consumers. |
| Documentation and packaging inputs | Updated behavioral guides and generated controls with the code. Existing API/reference/example/documentation and release-input validators remain the acceptance boundaries. No native release, version bump or new release tag is part of this review. |

## Validation record

The four repairs add **44 behavioral regression cases**, taking collection from
**6,688 to 6,732 cases**. Across the per-finding baseline reproductions, **27 new
cases fail and 17 pass as boundary/control cases**; all 44 pass after repair.
All four confirmed findings are closed, with no deferred implementation item.

The full suite passed **6,732 tests, zero failures, zero errors and zero skips**
with one worker. The runner confirmed every collected case executed exactly
once and all maintained file contents stayed unchanged throughout the run.
The receipt records 384.75 seconds including collection and accounting; pytest
reports 380.65 seconds for execution.

Four `DeprecationWarning` instances come from the existing native economy
controller's `Window.from_display_module()` compatibility bridge, as already
documented in `tools/README.md` for locked pygame-ce 2.5.8. This review does not
suppress those warnings or replace the main-window identity/focus bridge without
the coherent native host migration and validation it requires.

| Additional gate | Observed result |
| --- | --- |
| Documentation checks | Passed: links in 32 Markdown files, both generated API references, 51 example syntax/API checks, 368 Python snippets, current schema claims and required license resources. |
| Generated controls | Canonical generator and both shipped copies agree. |
| Example packaging | All 51 canonical/package example pairs agree. |
| Historical migration | The v0.2 schema-6 and derived schema-5 item-preserving regression passed using the verified historical source; migration regressions also execute in the full suite. |
| macOS release inputs | `build_release.py --platform macos --validate-only` passed; this validates inputs, not a native application build. |
| Patch whitespace | `git diff --check` passed. |

The local full-suite receipt preserves the exact source identity used during
execution. This report's results were completed from that receipt afterward;
the game, tests, tools and behavioral guides were not changed afterward. The
repository's Source validation workflow reruns the checks on the committed tree
and uploads its own full-suite receipt.

### Natural progression and executable examples

The final **nine-class general-policy campaign passed** using the tool's existing
seeds, one worker, the unchanged 600,000-tick per-campaign bound and
`--require-endgame`. Each class reached level 40, cleared normal tiers 1–10 and
Trial 1, unlocked Trial 2, and passed the save/reload roundtrip. Across all nine
there were **123 entries, 123 clears, zero deaths, zero script errors and zero
bounded-stop results**. Production and tool hashes matched at the beginning and
end. This is 497,259 simulation ticks across the nine separate campaigns, with
522.30 seconds of aggregate wall time on this host; it is not a human pacing
measurement.

| Class | Existing seed | Entries / clears | Final Paragon |
| --- | ---: | ---: | ---: |
| Assassin | 27001 | 13 / 13 | 3 |
| Barbarian | 27002 | 14 / 14 | 3 |
| Knight | 27003 | 14 / 14 | 3 |
| Summoner | 27004 | 15 / 15 | 3 |
| Warrior | 27005 | 14 / 14 | 3 |
| Ranger | 27006 | 13 / 13 | 3 |
| Mage | 27007 | 13 / 13 | 3 |
| Rogue | 27008 | 13 / 13 | 3 |
| Martial Artist | 27009 | 14 / 14 | 4 |

All **51 examples passed** through the public script runtime on their declared
matching-class fixtures. Each runs for 600 ticks; the economy examples also
assert a completed salvage, reroll, stash deposit and stash withdrawal, including
item/material changes and absence of transaction rejections. This establishes
executable examples and those transactions, not full-campaign completion for
every example.

### Controlled endgame and callback performance

All **22 existing density scenarios passed**, with zero deaths, script errors
or potion use. These comprise ten normal-tier-10 cases across five builds and
two themes, two Warrior tier-8 cases, and five builds each at Trial 11 and Trial
15. The builds are `warrior_whirlwind`, `ranger_aoe`, `mage_frost`, `rogue_trap`
and `martial_spirit`; the themes are Ashen Catacombs and Infernal Crypt, using
the tool's existing seed 7/123 assignments.

These are explicitly initialized level-40 fixtures. High-Trial gear is legally
generated at source level 57 and enhanced to +5, with declared skill ranks and
fixed equipment during combat. No damage values, script deadlines, seeds or
tick bounds were changed. This verifies the specified high-Trial interactions
and completion paths; it does not establish natural acquisition of that gear
or equal difficulty across all classes/builds.

The maximum observed script callback was **28.38 ms** against the existing
**100 ms** deadline. The largest per-scenario callback p99 was **2.65 ms**.
These measurements describe this single-worker headless host and the declared
fixtures; they do not establish native frame rate, input latency or a general
worst-case execution bound.

### Rendered interfaces

Rendered acceptance covers **15 gameplay HUD images**, **18 Character workspace
images**, **55 underlying panel images** and the **10-modifier elite gallery**.
The full workspace includes the seven Character sections; class panels inspect
all 130 class-skill entries and their complete scrollable details. Tested fitted
sizes include 640×360, 1920×1080 and 1100×800 in addition to the 1280×720 logical
workspace. Rendering asserts unchanged snapshots/RNG; HUD checks also assert
that fixed text does not overlap other fixed text or the world viewport.
The primary reviewer inspected representative full HUD, Character, panel and
elite-gallery images. This is rendered-layout evidence, not native interaction.

Detailed machine receipts, failure reproductions and screenshots are retained
under ignored `build/validation/review-2026-10-13/`. They are generated evidence,
not duplicate maintained guides. Relevant reproduction commands are:

```sh
.venv/bin/python -m tools.run_tests --workers 1 --output build/validation/review-2026-10-13/full-suite
.venv/bin/python tools/check_docs.py
.venv/bin/python -m tools.controls_docs --check
.venv/bin/python -m tools.sync_examples --check
.venv/bin/python -m tools.validate_examples --output build/validation/review-2026-10-13/examples.json
.venv/bin/python -m tools.natural_progression --arms general --workers 1 --require-endgame --output build/validation/review-2026-10-13/natural-final
.venv/bin/python -m tools.density_scenarios --output build/validation/review-2026-10-13/endgame-density.json
.venv/bin/python -m tools.game_screen_acceptance --output build/validation/review-2026-10-13/game-screen
.venv/bin/python -m tools.character_workspace_acceptance --output build/validation/review-2026-10-13/character
.venv/bin/python -m tools.ui_panel_acceptance --output build/validation/review-2026-10-13/panels-final
.venv/bin/python tools/build_release.py --platform macos --validate-only
git diff --check
```

The first natural-campaign attempt was intentionally interrupted when SF-04 was
independently confirmed, before changing navigation code. Its completed results
and interruption note are retained; it is not a passed final-candidate receipt.
The final campaign and full suite must use the repaired production source. Full
test acceptance requires every collected case exactly once, no skips, and
unchanged maintained file contents throughout the run.

## Verification boundaries

This environment is Linux with the locked Python development dependencies and
dummy SDL rendering. It can verify domain outcomes, command routing, persistence,
source packaging inputs and rasterized layout. It cannot establish physical
macOS keyboard layouts, CJK/IME composition, native clipboard/focus, Cocoa/Retina,
continuous resize/fullscreen/Mission Control, multi-monitor placement, a frozen
application on Apple Silicon, audible device output, human comfort or long-term
balance across every build.

Natural campaigns establish the paths and class policies actually exercised;
initialized high-Trial fixtures establish only their declared setups. Neither
proves that a new character naturally cleared all fifteen Trials. Placeholder
art/audio and finite endgame size remain accurately described in the current
roadmap. No unmeasured improvement in subjective fun, sound quality or visual
polish is claimed, and these unperformed assessments are not mislabeled as
fixed defects.
