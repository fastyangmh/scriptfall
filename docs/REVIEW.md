# Scriptfall review and remediation

Review date: **2026-10-12 (Asia/Taipei)**. Reviewed baseline:
[`a3788442549079438be9ca7d09d13ad9b12a453b`](https://github.com/fastyangmh/scriptfall/commit/a3788442549079438be9ca7d09d13ad9b12a453b).
Application **0.4.0**, scripting API **1.0**, save schema **16**.

The review covers the offline ARPG, all current interface owners, nine classes,
finite endgame, monsters, visual/audio feedback, persistence, the trusted local
Python runtime, tests, tooling and maintained documentation. The remote baseline
and independent local checkout had the same complete Git tree. Earlier repairs
were retained and checked through their existing regressions.

**All four confirmed findings below are corrected.** Three are observable
behavior or integrity defects; one is a current-documentation inconsistency.
Every behavior correction has an exact-baseline reproduction and passing controls.
The changes reuse existing ownership boundaries. No speculative class rebalance,
new content system or broad architectural rewrite was needed to resolve them.

## Findings and before/after behavior

P2 means a demonstrated gameplay, input or persistence contract violation. P3
means a bounded maintained-documentation inconsistency. Exposure and impact, rather
than the number of changed lines, determine severity.

| ID | Severity | Before | Corrected behavior | Status |
| --- | --- | --- | --- | --- |
| U5-01 | P2 | I on Overview or B on another Build section closes Character and resumes the world/Python | The shortcut selects its exact Inventory/Skills destination while remaining paused; a fresh press in that destination closes it | Fixed; regression verified |
| T5-01 | P2 | A failed repository refresh acknowledges newer state that never reaches its caller; a subsequent stale save can erase the newer preset and run history | Load acknowledgments change only after successful transaction completion; the stale save remains rejected | Fixed; regression verified |
| G5-01 | P2 | An engaged Ash Tyrant acquires a fresh ground-blast aim at an escaped player outside its 112-unit detection range | Fresh aims require current detection and clear sight; already committed warnings retain their original deadlines | Fixed; regression verified |
| D5-01 | P3 | Gameplay guides describe several independent actor atlases as older sprite aliases | Guides describe the actual independent actors and retain the distinction between actor atlases and intentional skill-icon aliases | Fixed; assets and documentation checked |

### U5-01: direct shortcuts select visible sections

The Character workspace has seven sections, backed by ItemPanel and BuildPanel.
The host previously toggled the underlying controller's `open` flag. Consequently,
Overview was treated as Inventory, and Attributes, Presets, Paragon and Talents
were treated as Skills. Pressing the documented destination shortcut from these
sections unexpectedly closed the workspace and resumed live gameplay.

The host now compares the requested destination with `CharacterWorkspace.page()`
before clearing the old panel flags, then selects it through the existing
`CharacterWorkspace.select()` boundary. Switching keeps exactly one owner and
preserves the management pause. Closing still requires a fresh shortcut press
while already viewing that shortcut's destination. Remapped keys resolve through
the existing action map.

Search, preset naming, pending build/service confirmations, Settings, Pause,
World details and Programming retain their earlier input-routing priority. The
change does not bypass an unfinished decision. Physical key release/repeat
bookkeeping still prevents a held press from immediately closing the new section.

The 24 new actual-host cases cover every other section to Inventory and Skills,
default and remapped keys, duplicate/repeated presses, world ticks, Python callback
counts and fresh-press closing without accumulated simulation time. Assertions
also run after the host returns, so its recovery path cannot hide a failed
expectation. See `tests/test_review5_experience.py`, the [controls reference](controls/CONTROLS.md),
[project guide](../README.md), [architecture](../ARCHITECTURE.md) and
[interaction guidance](../ART_DIRECTION.md).

### T5-01: acknowledge a loaded state only after successful completion

Two Application sessions load the same character. The writer uses ordinary
`SaveBuildPreset`, `EnterDungeon` and `ReturnToTown` commands to persist a named
build and an abandoned run. An independent Database connection confirms the
preset, one entered run and one run-history record.

The stale repository then reads that newer state, but its read transaction fails
at commit. Previously, `load()` had already updated its loaded timestamp, known
character identities, committed runs and validated-history checkpoint inside the
transaction. It raised `PersistenceError` without returning the new SaveState,
while retaining those premature acknowledgments. The stale Application's ordinary
save consequently passed the stale-reader check.

On the baseline, a third independent reader confirmed actual committed loss:
`Newer saved build` disappeared, entered runs fell from one to zero, and the run
history became empty. This is a repository refresh-and-retry path. Normal
`Application.open()` discards a repository after a failing load; the finding does
not imply that an ordinary startup failure alone causes that loss.

All four acknowledgments now occur after the read transaction exits successfully.
Failure preserves the prior checkpoints, so the subsequent stale save is rejected
and the newer committed progress remains intact. Successful refresh and retry
still return and acknowledge a state that the caller can legitimately save.
No migration or save-format change is required.

Seven new cases use independent committed reads and cover explicit/implicit
character selection, failed refresh with and without a concurrent write,
successful refresh, successful retry and failed first-load cache retention. The
fault listener is removed before the attempted save, proving that rejection comes
from stale-reader validation rather than the injected failure. See
`tests/test_review5_integrity.py` and [persistence architecture](../ARCHITECTURE.md).

### G5-01: separate fresh acquisition from committed Boss warnings

Ash Tyrant's detection range is 112 units; its existing engaged pursuit can
continue until the 240-unit return boundary. After engagement, the ground-blast
branch checked clear terrain but omitted the detection-distance condition.
Ordinary Teleport or Evade could therefore carry the player outside perception
while the Boss still began a new aim at the player's current hidden position.
This contradicted the documented counterplay and acquisition rule.

The fresh acquisition condition now requires `distance <= detection_range` as
well as clear sight. The existing target for this ground ability remains the
player: a nearby owned minion cannot authorize an aim at its distant owner.
Already committed BLAST circles still count down on simulation time, remain
fixed at their acquired positions, and resolve on their original deadlines.
Existing pursuit, reposition, damage, scaling and random draws are preserved.

Seventeen cases cover ordinary Teleport/Evade escape and walking re-entry,
inclusive 112-unit boundaries, walls, a real closed-door/open-door interaction,
existing warning deadlines, the nearby-minion case and an unengaged distant
control. Boss source fixtures use normal Tier 1, Tier 10 and Trial 15 scaling;
they are declared encounter fixtures, not earned Trial-15 completions. See
`tests/test_review5_gameplay.py` and [monster counterplay](gameplay/MONSTERS.md).

### D5-01: current artwork descriptions match actual assets

The monster guide still said Skirmisher, Brute, Hexer and Keeper aliased earlier
monster sheets. The class guide similarly described Summoner as using Mage art
and Assassin as using Rogue art. The maintained manifest and asset generator
actually contain independent atlases with their own silhouettes: bow/scarf,
broad ribs/fists, forked staff, tower shield, bone headdress and mask/scarf.

The two gameplay guides now describe those actual assets. Shared animation timing
and intentional skill-icon aliases remain documented. This avoids directing
future artwork changes toward the wrong source sheet and reconciles the gameplay
guides with [art direction](../ART_DIRECTION.md). It is a documentation correction;
the established artwork is preserved.

All 27 character/monster/Boss atlas files have distinct content hashes. Their four
idle directions were rendered together and inspected. Existing asset regressions
exercise every declared animation state and direction. A prose-only correction
does not need a new test that merely repeats its wording.

## Review coverage and disposition

| Area | Evidence and outcome |
| --- | --- |
| Title and lifecycle interfaces | Title, Continue, character create/select/delete, recovery, Pause, save/exit decisions and invalidated sessions; existing host and ownership coverage retained |
| Character workspace | All seven sections, overview gear/stats/four skills, detail scrolling, focus, search, naming and confirmations; U5-01 corrected |
| Items and town services | Inventory, stash, protection, sorting/filtering, merchant/potions, bulk sale/salvage, reroll, Legendary application and enhancement; ordinary authority and confirmation boundaries checked |
| Settings and Controls | Default/remapped bindings, conflict capture, reset/apply, field intent, focus and physical press ownership; prior preference and mouse-scene fixes retained |
| Programming interfaces | Embedded/detached Editor, Console, API, Events, Examples, toolbar, runtime controls, example loading, dirty dialogs and focus/clipboard handling inspected and tested |
| Live gameplay information | Main HUD, world labels, targets, loot inspection, minimap, sidebar details, World details and live dungeon-event choices; render/hit-testing and pause distinctions retained |
| Gameplay and builds | Nine classes, four shared active/passive slots, ranked skills, resources, attributes, talents, presets, Sets, Legendary powers, manual/Python command parity and reward ownership |
| Endgame and replayability | Normal Tiers 1–10, sequential Trials 1–15, Paragon caps/overflow, scaling/density, objectives, optional encounters, progression and save roundtrips; finite scope remains explicit |
| Monsters and Bosses | Ordinary/tactical/support roles, elites, perception/LOS/doors, pursuit, commitment, death/reaction cleanup and summons; G5-01 corrected |
| Appearance, hit feedback and audio | Independent actor atlases, directions, bounded tick-based animations/VFX, actual damage facts, warning/loot readability, scene cleanup, comfort settings, cue selection, channel limits and optional audio failures |
| Persistence and architecture | Detached saves/observations, validated ownership, migrations, independent connections, stale/deleted-session guards, rollback/retry and shared preferences; T5-01 corrected at the existing repository boundary |
| Tests and maintenance | Exact-baseline failures and controls, unchanged production budgets, deterministic/real-command fixtures, generated references, packaged examples, current links, asset identities and intentional duplicates |

The review did not establish another current defect requiring a redesign in these
areas. A reviewed category does not automatically generate a change. Placeholder
art/audio, a finite endgame and proposed additional classes are documented product
scope; they are not represented as newly discovered defects or completed
production polish.

## Regression accounting

| New test file | Cases | Exact baseline | Corrected result |
| --- | ---: | --- | --- |
| `tests/test_review5_experience.py` | 24 | 10 fail, 14 pass | 24 pass |
| `tests/test_review5_integrity.py` | 7 | 3 fail, 4 pass | 7 pass |
| `tests/test_review5_gameplay.py` | 17 | 9 fail, 8 pass | 17 pass |
| **Total** | **48** | **22 fail, 26 pass** | **48 pass** |

The complete collection increases from **6,602 to 6,650 cases**. The new tests
exercise observed behavior and meaningful controls. Existing assertions, runtime
budgets and coverage remain in place; no failing case is removed or excluded.
The documentation-only asset correction is checked by existing resource and
current-documentation validation.

Focused groups include 733 distinct UI cases, 409 persistence/runtime cases,
1,484 existing gameplay cases, and 207 audiovisual/resource cases. These groups
and the new cases overlap the complete suite; they must not be added together as
independent total coverage. The UI and persistence corrections also received
independent cross-review of routing/transaction ownership and their regressions.

The maintained full-suite runner checks that every collected case executes
exactly once, with no skipped cases, and rejects acceptance if any maintained
source bytes change during execution. The report and all maintained edits are
frozen before that gate, with the complete staged tree checked against the tested
bytes. The delivery commit records the final result and tested source content
identity; execution-specific receipts stay outside maintained guides.

## Natural progression acceptance

The final candidate is exercised with `tools.natural_progression`, one worker,
the maintained class-specific seeds and general policy, `--max-ticks 120000` and
`--require-endgame`. Each campaign begins at level 1 and obtains XP, gear and
currency through ordinary commands and rewards. It must reach level 40, complete
four further runs and return to town, with successful save/reload reconciliation.

All nine campaigns passed: **123 completed dungeon runs**, **497,259 simulation
ticks**, nine level-40 characters and nine successful save/reload roundtrips.
There were no execution errors, bounded stops or rejected commands. Every class
completed normal Tiers 1–10 and two Trial-1 runs, unlocking Trial 2. All 123 run
outcomes were completed, with no deaths or abandoned runs in this matrix.

| Class | Maintained seed | Completed runs | Simulation ticks |
| --- | ---: | ---: | ---: |
| Warrior | 27005 | 14 | 52,783 |
| Ranger | 27006 | 13 | 52,957 |
| Mage | 27007 | 13 | 65,035 |
| Rogue | 27008 | 13 | 52,657 |
| Martial Artist | 27009 | 14 | 57,775 |
| Summoner | 27004 | 15 | 62,395 |
| Knight | 27003 | 14 | 55,057 |
| Barbarian | 27002 | 14 | 48,433 |
| Assassin | 27001 | 13 | 50,167 |
| **Total** | | **123** | **497,259** |

The run took 538.29 seconds with one worker. The production Python digest and
campaign-tool digest still matched the invocation manifest after completion.
Seeds, runtime budgets, reward rules and public-command policies were unchanged.
This is natural progression through the first Trial and its replay; it does not
claim earned Trial-15 completion or exhaustive balance across all builds/seeds.

## Presentation, resources and documentation

The primary render fixtures contain 15 GameScreen images, 18 Character workspace
images and 55 component-panel images plus an atlas. Component inspection exercised
all nine classes and 130 complete skill details. Representative Boss/objective
HUD, small-window GameScreen, Overview, Skills and the management atlas were
visually inspected, alongside the 27-actor/four-direction atlas. These are
headless render fixtures, not observations from a native macOS gaming session.

All 16 WAV clips decode as mono 16-bit PCM at 22,050 Hz. Sample inspection found
no clipped samples; the greatest absolute sample was 7,477 on the signed 16-bit
scale. Event/clip selection, optional missing/corrupt audio, device failure,
ambience isolation and the bounded effect pool also passed existing regressions.
These checks establish data and playback contracts, not perceived mix quality.

No byte-identical files were found within `docs/` or within `tools/`. Intentional
duplicates elsewhere retain their consumers: generated repository/packaged API and Controls
references, packaged player examples, the compatible player strategy entry point,
empty package initializers and semantically named placeholder icons/tiles. Removing
these without updating their contracts would reduce compatibility or resource
reliability. The stale artwork claims are corrected in their current guides;
this report replaces the superseded review instead of creating another maintained
historical report. Earlier versions remain in Git history.

Final gates include local Markdown links and snippets, both generated API and
Controls references, all canonical/packaged examples, and macOS release-input
validation. `build_release.py --platform macos --validate-only` checks maintained
inputs for version 0.4.0; it does not build or validate a native executable.

## Evidence, delivery and limits

Retained execution evidence belongs under ignored `build/validation/review5-*`:
per-area exact-baseline/corrected receipts, the natural campaign, integrated
regressions, render fixtures, PCM inspection, documentation/resource checks and
the final serial-suite summary. Receipt directories are not part of packaged
player guides. The final commit contains the meaningful corrections, their tests
and consistent maintained documentation.

After validation, delivery updates `main` from the reviewed parent with a normal
fast-forward and verifies the remote commit/tree and that commit's source CI.
An intervening remote change must be inspected and integrated before updating
the branch; older tested content must not overwrite it.

Headless SDL, injected host events and simulated commands establish the tested
layout, input and gameplay contracts. Native macOS keyboard/IME, multi-monitor
behavior, actual speaker/headphone quality and long-session human enjoyment were
not exercised here. The current original sprites and synthesized ambience remain
within the documented placeholder art scope. Natural campaigns and scaled Boss
fixtures do not prove exhaustive build balance, every random seed or complete
human Trial-15 playthroughs. Native/human procedures remain in the
[tool guide](../tools/README.md).
