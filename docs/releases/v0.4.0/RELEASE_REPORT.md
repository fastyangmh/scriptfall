# Scriptfall v0.4.0 stable preparation report

> Historical baseline record. Counts, outcomes and task-scope statements describe
> this report’s original run. Use [the current index](../../README.md) for present rules;
> prior results do not establish current native or gameplay acceptance.

**v0.4.0 remains a local candidate pending the owner's release operations.**
The pre-cleanup stable preparation below records historical completed validation.
Cleanup validation and refreshed artifact identity are reported separately here;
old hashes/results do not certify rebuilt cleanup artifacts. Risk acceptance,
review, commit, tag and publication remain the owner's decisions.

## Stabilization Batch A — 2026-10-02

This source stabilization work begins at clean HEAD
`9b342e9b0a6203c0dc5ccd8f80db2e1c12263515`. Version **0.4.0** and schema **11**
remain unchanged; no release status is inferred or promoted. The owner retains all
Git/release operations. No original saves or player scripts were modified.
Final Python-source identities, collection lists and ordinary receipts are in
ignored `build/validation/batch-a/`; these are source observations, not package
certification or a human playthrough.

| Issue | Current-snapshot reproduction and cause | Minimal correction |
| --- | --- | --- |
| A: lost autosave retry | Original entry-failure regression fails: run observation advances before a successful save, with no later ownership change to trigger retry | Separate observed/pending/persisted revisions; recapture current live state for retry after 60 simulation ticks; identical failure messages are suppressed and pending persistence is visible in the HUD |
| B: manual target substitution | Original two-enemy regression chooses closer A despite a pointer hit on B | World-coordinate hit testing for single-target slots and basic attacks; pointer hits beat nearest fallback, ties use distance then ID; authoritative range/sight/combat rules remain unchanged |
| C: overlapping eligible loot blocked | Original zero-capacity regression repeatedly selects equipment over overlapping Gold | Filter candidates through range/sight/capacity/balance eligibility; equally close currency/materials precede equipment, then ID; both click and F pickup use the rule |
| D: deaths missing from measurements | Original death regression observes zero player_died events | Emit one player_died/run_failed at the death transition before cleanup, preserving real preceding run context; report tools use lifetime type counts that survive event eviction |
| E: dirty buffers lost on exit | Original HEAD host replay fails all Quit/main-close/Return-to-Title cancellation cases; exit branches bypass the editor | Shared Save/Discard/Cancel modal; existing conflict-safe atomic editor save; block input across windows until resolved |

A–D were reproduced with four intentionally red regressions before implementation.
E was first confirmed by source inspection; its three red original-host replays
were run after implementation using the HEAD host module and unchanged
editor/window dependencies. They do not certify a complete archived checkout or
native human interaction.

Autosave coverage includes failed dungeon entry, level change, completion/failure
history, no new ownership, repeated failures, a newer normal change, clearing
pending state, idle ticks and visible retained live state. Transaction failures
roll back their purchase/payment/upgrade using existing authority. Tests prove a
cancelled purchase is not replayed, both with and without a simultaneous pending
normal level change. Retries capture the latest state, never a cached old snapshot.

Manual checks include closer A/pointer B, out-of-range B rejecting without damage
to A, Python/manual command equality, camera offsets and 1x/2x/3x letterboxing,
and the actual host loop's 2x conversion. There is no persistent selected-target
UI; a live visible pointer hit within 12 world units wins. Only a missing hit
allows nearest fallback. Invalid slot targets use existing rejection logs; basic
attacks retain chase behavior. Direction/position/Shift alternate skills and
panel/focus input barriers remain unchanged.

Loot checks cover full/near-full capacity, overlapping Gold/Scrap/Arcane Dust,
stale duplicate commands, range and balance overflow. Currency/materials never
consume equipment capacity. Distant visible eligible clicked loot still requests
movement rather than collection. Domain validation remains final authority.

Death tests cover duplicate damage recording, direct-death recovery, consecutive
runs and event eviction. An end-to-end maintained campaign-report test applies
lethal damage, records death/run failure, evicts the detailed event, returns to
town and still reports exactly one death. Fresh simulations start at zero;
completion/reward code is untouched. Source/cause is included only when known,
and hidden attacker IDs stay hidden. Historical report death fields derived from
missing events cannot establish zero deaths; original values are preserved,
without fabricated corrections.

Dirty-script coverage includes multiline typing and pasted multiline text through
the existing editor, Save/Discard/Cancel, write failure/external conflict, normal
exit and host-loop Cancel/save-failure retention with input blocking. Programming
window hiding still retains its buffer. Character switching occurs after guarded
Return to Title; it cannot replace a dirty buffer silently. Forced/exceptional
termination and the developer's bounded `--frames` exit remain outside normal
interactive exit guarantees.

The added 34 collected cases are in `tests/test_stabilization.py` and
`tests/test_controls.py`. No existing golden assertion, test or skip was changed.
Focused validation: initial A–D reproduction **4 failed** as intended; original
host E replay **3 failed** as intended; first focused implementation run **145
passed in 29.98s**; intermediate paste fixture **67 passed / 1 failed** due solely
to a nonexistent clipboard-module import, corrected to the existing
`pygame.scrap.get_text`; subsequent focused tests **225 passed in 14.03s**,
**173 passed in 31.70s**, and latest **77 passed in 0.77s**. These overlapping
runs are not summed. API/local-link/snippet checks, controls generation checks and
all **42 matching-class public-runtime examples** pass.

The single full suite collected **1,547**: **1,540 passed / seven failed / zero
skipped / zero errors**, **1,795.18s** pytest duration (**1,795.38s** runner wall
time). There was **one full-suite attempt, no full-suite retry**. Six failures
were a Batch A death-text-log placement regression: combat dead-actor rejection,
dungeon-entry dead-actor rejection and four item-command dead-actor rejections
expected their existing rejection to remain the latest feedback. The generic death
helper's extra text log hid it. After the suite, the log was restricted to known
damage; structured death/run-failure events remain unchanged. Original assertions
were retained. Focused combat/items/entry/controls/Batch A verification then passed
**171/171 in 3.15s**, including all six failed cases. This post-suite correction is
identified separately in `source-manifest-final.json`; the complete full suite
was not repeated and **a clean full-suite result on final source is not claimed**.

The seventh failure was
`tests/test_progression.py::test_three_run_progression_campaign[7-ranger]`:
`ExecutionLimit: execution budget exceeded (20000 lines / 0.1s)`. The original
run remained incomplete at **45,000 ticks**, **level 6 / XP 2**,
**134.14545454545456 HP**, tiers **1/2**. The combined budget error does not
establish whether its time or line predicate fired. Original terminal/JUnit
output and the exact full-run Python manifest are preserved. The original
assertion output does not retain pointer position, last command sequence or the
full callback stack; those missing details are not fabricated.

One bounded isolated replay of that exact test on the corrected source passes
**1/1 in 83.60s**, completing at simulation tick **21,199**. Its sidecar retains source and
script hashes, class/seed/run facts, HP/level/XP/resource, last eight commands,
pending commands and callback context. No runtime error occurred in the replay.
The original failure remains a real unresolved execution-limit observation;
the passing replay establishes neither root cause nor a performance repair.
No further retries were made.

Baseline collection was **1,513**; final collection is **1,547**, independent of
the supplied assessment's 1,509 passed/four failed and the older release's
1,512-case totals. Environment: CPython 3.13.2,
pygame-ce 2.5.8 / SDL 2.32.10, SQLAlchemy 2.1.1, macOS 26.6.2 arm64.

Bounded interim-source public full-bot probes at seed 123 completed three fresh
runs for warrior (**23,035 ticks**), mage (**20,497**) and rogue (**18,139**),
with no script errors or retries. This process loaded source before the final
failure-log/HUD/death-log refinements, so these receipts are not exact final-source
certification. They are additional bounded observations, not a reproduction or
repair of the three unspecified historical automation failures.

Native source entry was attempted through `.venv/bin/python -m scriptfall` with
the supported `--user-data` isolation flag and temporary data. The native driver
failed with **The video driver did not add any displays**. An independently
labelled SDL-dummy entry smoke passed, three frames with a fresh isolated
character. Native interaction is **not verified**; no GUI interaction tool is
available. Packaged builds were **not validated** in this batch. No source-only
result certifies a preexisting package.

The user-provided assessment summary remains separate: **1,509 passed / four
failed**, three normal execution-limit scenarios, one incomplete
loot/crafting/challenge/reload scenario, and an independent passing retry with
unconfirmed cause. Exact test IDs, classes/builds/seeds, original exception text,
source manifest and receipt paths for that assessment were not supplied. Earlier
Phase-3 Mage/RC1 Ranger/stable Mage deadlines and Warrior persistence continuation
remain documented below; their original failures and bounded retries are not
reclassified. A copy of the available summary/context is preserved in the ignored
batch evidence area.

Only small diagnostics were added: execution-limit callback, tick, budgets,
elapsed time and traceback coordinates; failed campaign source digest, world/run
state, recent observed actions and up to eight pending commands. Complete player
script contents are not captured by these diagnostics. No timeout increase,
budget disablement, hidden skip, pathfinding/runtime rewrite or coefficient change
was made. Repeated snapshot construction remains a suspected cost, not a confirmed
cause; none of the historical ordinary-workload failures is declared repaired.

Next-batch inputs should include the original four assessment receipts and exact
source/environment/test IDs, class/build/seed and original/retry context; use a
bounded profile of the failing callbacks to separate snapshot cost from other
work. Native two-window Save/Discard/Cancel, clipboard/IME, focus and targeting
acceptance with isolated data, then separately identified packaged-build checks,
remain useful acceptance work. No Batch B, feature expansion or stable promotion
has been started. Damage/HP/XP/loot/economy coefficients, skill/class content,
schema/migrations, public command APIs/examples, synchronous persistence and
pathfinding contracts intentionally remain unchanged.

## Repository cleanup — 2026-10-01

Starting HEAD and peeled `v0.4.0-rc1` are
`567684047232535d82bc07c0be4f2e97d1ec638e`; annotated tag object is
`d9b6f1a2fbda4d2a7fd418c44e74b8ce84757b2e`. Actual starting stable work consists
of 14 staged files, including this report, and no unstaged changes. Cleanup leaves
the index unchanged. The earlier preparation's unstaged description below belongs
to that earlier session. `build/` and `dist/` were absent at cleanup start; their
historical receipts/artifacts cannot be claimed locally verified in this session.

Recovery is local at `/private/tmp/scriptfall-v040-recovery-fzvs1sm5/`.
`recovery.tar.gz` contains 583 scoped files (5,394,721 original bytes), including
ignored receipts; every member was verified against `baseline.json` SHA-256.
Original diffs, tag identity, index entries, tool capability map and deletion ledger
are external. No unrelated saves, user scripts or installed environments are copied.

137 obsolete files are physically deleted, including all 18 `docs/generated/rc1/`
receipts and all 110 loose `v020-*` outputs. Five v0.4 phase/RC reports and four
redundant historical design/balance/cleanup reports are superseded by authoritative
rules, architecture and this report; exact originals remain recoverable externally.
Six original compliance records move byte-for-byte to `docs/compliance/v0.1.0/`,
the v0.2 dependency audit to `docs/compliance/v0.2.0/`, dated human clipboard
findings to v0.1 release records, and the reversible input helper to tools.
`docs/lgpl-provenance/` and packaged notices remain unchanged. These historical
probes retain their original source/version scope; they do not validate new binaries.

All maintained tools were inspected for imports, callers, CLI, subprocess and
output paths. Source/frozen controllers exercise distinct deployment paths and
remain. Visual, elite and Forge defaults now use `build/validation/`; initialized
progression/encounter defaults lose milestone-specific directories. Existing
explicit output arguments remain supported. The documentation checker detects
obsolete tool path literals and physical loose receipts; one new regression test
checks both forbidden destinations and permitted compliance/canonical documents.
API and controls generators remain maintained documentation producers; controls
copy labels now describe v0.4. The source archive uses actual working files.

The schema-5 frozen upgrade tool initially failed because its synthetic fixture
was a newer database with a dropped column, not a genuine historical schema. It
now uses the actual v0.1.0 writer from the existing peeled tag, preserving the
original database and assertions. Its bounded retry passed. Schema-6 provenance
now records the peeled v0.2.0 commit; both receipts explicitly identify declared
fixtures rather than owned saves. Six unused host imports were removed from the
repaired tool; their historical writer imports remain inside its isolated subprocess.

No gameplay code, migration, API, assets, dependencies, lock or examples are
removed or changed. Dynamic registries, callbacks, schema_v2, embedded fallback,
optional/headless behavior, both Set modules and all 42 teaching examples remain.
No private runtime helper was proven dead. Tests retain all previous collection
IDs and add one documentation-output regression. Gameplay/source hashes are
compared to both the actual stable snapshot and RC1, excluding release version.

Phase evidence consolidated before removal includes the genuine Phase-3 Mage
seed-12345 tier-2 deadline (0.1 seconds), passing unchanged isolated retries and
Phase-4 24,361-tick/4,061-callback repeats, without a root-cause or repair claim.
Phase-1/2 sandboxed display launch failures passed desktop retries; the historical
frozen focus-timing failure remains unexplained. Phase-3 scene-budget/stage harness
bugs are separate from its genuine scripting deadline. RC1 abbreviated Ranger
stalls came from a missing declared dummy-proximity fixture; restored setup passed.
Initial stable Mage deadline and Warrior persistence incompletion, memory growth,
provisional balance/funding and deferred human testing remain described below.

Cleanup final validation **passes**: 1,513 pytest tests in 1,890.40 seconds
(1,512 original IDs plus the output regression), 43 distinct maintained flows
(25 campaigns, three mobility, ten natural economy, five Set economy), 42
matching-class examples, 50 affixes/23 powers, 23 save layouts and migrations.
All 15 deterministic fixtures and 84 class-skill entries across five ranks match
both actual starting stable source and RC1 exactly, excluding timing telemetry.
Both API/controls copies, 37 Markdown local-link/anchor checks, 136 syntax
snippets and five safely executed guide callbacks pass. No budgets, assertions
or expected gameplay results were relaxed. The interrupted first suite (94
passes), earlier complete suite (1,513 in 1,870.20 seconds), initial snippet
harness import error and corrected retry are retained under ignored validation.

Source, frozen app and extracted ZIP each pass five-class native acceptance,
the shared editor workflow, controls, town/Set economy, save/reload and actual
fresh-process Continue. Initialized level-40/Trial-history fixtures are not
natural-progression or Trial-clear claims. This host has one display. Initial
sandbox SDL launch and desktop Zhuyin typing failures are retained separately.
The owner approved temporary ABC use: source/frozen measured Zhuyin→ABC→Zhuyin;
extracted acceptance measured ABC→ABC→ABC. This does not certify Zhuyin composing
input or multi-monitor behavior. Frozen and extracted upgrades of actual-source
schema-5/6/9 fixtures and five character plus one legacy script pass with originals
preserved, integrity/foreign keys checked. No current owned save was available;
earlier owned-save results below remain historical, not a fresh real-save gate.

Final macOS ZIP and corresponding-source kit pass integrity, current notices and
strict deep ad-hoc signing; the app is not notarized. Extracted distribution
matches all 1,013 paths, bytes, links and modes. Six LGPL source hashes and the
complete pinned pygame tree were verified during local reconstruction. The final
source ZIP has 447 exact working-tree members, including cleanup additions and
this completed report. `dist/SHA256SUMS.txt` and the per-file source manifest are
the final identities; historical hashes below must not be reused. The genuine
build-time snapshot remains unchanged: later differences are this unbundled
report, tools/README and three unbundled compatibility tools; bundled inputs match.
The initial cleanup app is preserved separately. No prior artifacts existed locally.

Physical post-run inspection confirms the obsolete outputs/reports remain absent,
compliance relocations retain their provenance, and the original index/staged diff,
legacy user script, schema 11, API 1.0, lock, assets and licenses are preserved.
Detailed inventories, restoration instructions and final metrics remain external.
The candidate is ready for owner review and manual staging/commit/tag, subject to
owner acceptance of unresolved deadlines/persistence, memory/balance uncertainty,
deferred human testing and the input/display/owned-save limits above. No release
operations were performed and no residual risk is accepted on the owner's behalf.

## Historical pre-cleanup preparation: frozen baseline and candidate identity

The local `v0.4.0-rc1` tag and starting/current HEAD resolve to
`567684047232535d82bc07c0be4f2e97d1ec638e`. The starting working tree was clean:
no staged, unstaged or relevant untracked files, and no committed changes since
RC1. This is the final user-created RC1 snapshot, not the earlier
`af36a3c31048033a261942fabe50b4224885b1c0` base by itself. A remote tag is not
required. Git state and evidence identities are retained under ignored
`build/validation/stable/`.

Every RC1 build-source hash matches the starting checkout except
`docs/development/v0.4/RC1_REPORT.md`, whose completion after the RC build is
explicitly recorded in that report. Original RC1 artifact checksums were verified
and retained separately before preparing stable artifacts.

The stable candidate is RC1 HEAD plus the actual unstaged changes listed below.
There is no future stable commit SHA. The new build's `source-snapshot.json`
records every build-time source hash and working-tree state; its SHA-256 is
`4d44492b2770f44044d0270e1dfb725f3ad7396aa511ba43ea2f5e87b240ad81`.
The new executable SHA-256 is
`8af867ce0bb3009f7d94a5e9eb5386b4d6a188e91ca64e44162c81c2f721ca3a`.
Only this unbundled report is completed after that build. The delivered source
archive includes the completed report and a separate final per-file manifest.

Application and editable package metadata are **0.4.0**. Save schema remains
**11** and scripting API remains **1.0**. Apple bundle versions and
`ScriptfallVersion` are **0.4.0**. No additional version mechanism was introduced.

## Actual changes since RC1

| Classification | Changed material |
| --- | --- |
| Release metadata | `src/scriptfall/version.py` and its existing assertion in `tests/test_release.py` change RC1 to 0.4.0 |
| Documentation | README, architecture, roadmap, current class/skill/Set/monster/progression labels, LGPL distribution/relinking instructions and v0.4 release notes reflect the stable candidate |
| Documentation | This requested `RELEASE_REPORT.md` is new |
| Packaging implementation / defect fixes | None; the RC1 pre-signing example-cache exclusion remains unchanged |
| Unrelated or unexplained work | None in the starting tree or candidate diff |

There are 13 modified tracked files and this one new report, all unstaged.
Historical RC/phase reports retain their original versions and findings.
Gameplay, content, classes, ranks, four-slot loadouts, difficulty, density, Trial
limits, economy, enhancement, Potions, API semantics, save migrations, assets,
examples and runtime budgets are unchanged. No cleanup or new development phase.

`uv.lock` remains byte-identical to RC1, SHA-256
`ba5b38d896bf350d01b66f96726d8cbf84273b94240d5418281c6f5931d20a2e`.
Installed dependencies also match: Python 3.13.2, pygame-ce 2.5.8, SQLAlchemy
2.1.1, platformdirs 4.12.0, typing_extensions 4.16.0, PyInstaller 6.22.3,
pyinstaller-hooks-contrib 2026.7, setuptools 84.0.0, packaging 26.3 and pytest
9.1.1; SQLite is 3.47.1. Editable installation was refreshed locally without
changing the lock or dependencies.

## Evidence reused and rerun

Reuse is based on matching source/configuration, not the earlier summary alone.
The original RC1 and Phase 4 reports (now in the external recovery archive),
and previously recorded underlying manifests,
receipts, failures and comparisons were reviewed. Counts are per family;
overlapping pytest, headless, native, fixture and replay cases are not added.

| Evidence | Disposition and applicability |
| --- | --- |
| Level-40 progression, tier/Trial/population/reward boundaries | Reused; gameplay and rules unchanged |
| 22 density cases and two legal Stormforged Trial-15 clears | Reused with unchanged initialized level-40 builds/seed/policies |
| 15 initialized high-tier campaigns, five service/save flows and five lower profiles | Reused; not a natural 1→40 or funding claim |
| Developed owned Ranger progression and production-policy fresh samples | Reused in their historical context; the original owned schema-9 save is no longer present in the current developer save folder |
| Encounters, fog-safe queries, rollback and rich historical migrations | Reused plus final maintained tests; no contract change |
| Source Cocoa acceptance for five classes | Reused; relevant host/editor/gameplay code unchanged |
| Performance and 20-iteration transaction/lifecycle soak | Reused; unchanged gameplay, runtime, renderer and dependencies |
| Complete pytest | Final 1,512/1,512, zero failures/skips/errors, 1,565.63s; initial two failures and bounded probes retained |
| Maintained headless/deterministic/examples/API/controls/docs | All pass after the full suite; exact frozen RC1 gameplay results |
| Final frozen macOS acceptance | Rerun on the fresh stable executable; five classes, shared editor once, town/Set services, saves and scripts pass |
| Extracted ZIP / clean installation / actual schema-9 upgrade | Exact distribution bytes/symlinks/modes, five-class creation/title/Continue, rich actual-v0.3-source schema 9→11 and diagnostics: pass |

## Save compatibility and script preservation

Frozen acceptance passes copied current schema-11 data through title, play and
fresh-process continuation. All original named fields except last-played timestamp
are compared, database integrity and foreign keys pass, and both current custom
scripts retain their bytes. The developer save now contains two characters at
schema 11 and differs from RC1's historical four-character schema-9 save; it is
not relabeled as a v0.3 upgrade. Its observed original SHA-256 for the copy check
is `111e91befc742c2579fc65afa6a233ce6763e789fa6a75bc3b72b8eb42fd3e7c`.
The copied-source runner inherited an obsolete stable-v0.3 label; the retained
receipt explicitly corrects it to current schema-11 compatibility.

An isolated rich schema-9 fixture was created with the actual archived stable
v0.3.0 source, commit `2f54ec51cbc7d90b967b0469735d4c7c8f782b64`.
It includes level 20, four rank-5 slots, exact Rare/Set rolls and +5 enhancement,
Gold/materials, five Potions, Legendary library, normal/Trial history, settings
and one CRLF/Unicode script. It is a declared compatibility fixture, not an owned
historical save or natural progression sample. Its copied upgrade with the extracted stable ZIP passes **schema 9→11**.
All original named fields except last-played timestamp, item IDs/rolls,
enhancement/Set membership, ranks/four-slot loadouts, Gold/materials/Potions,
library, both history rows, settings and CRLF/Unicode script bytes are preserved.
Integrity/foreign keys pass; the original fixture database/script bytes remain
unchanged.

The actual archived v0.2 stable schema-6 fixture upgrades to 11 in the new frozen
app, preserving its owned tables and script. Five independent character scripts
plus one legacy CRLF/Unicode script remain byte-identical in the frozen script
preservation check. Earlier supported schema paths, rich field preservation and
complete failed-economy-transaction rollback remain covered by the unchanged
final tests and applicable Phase 4 evidence. Original user data is only read or
copied. No active-dungeon resume or backward conversion was added.

## Frozen app and editor acceptance

The fresh package is `dist/Scriptfall-macOS-0.4.0/Scriptfall.app`.
All five classes pass maintained smoke-depth content/build assertions, both
Catacombs and Infernal encounters, visible SLAM/CHANT/HASTE, native Trial-15
selection/two dense rooms, save/quit and fresh-process town continuation.
Declared fixtures grant level 40 and completed history through Trial 14;
room positioning and HP-zero cleanup are setup/transition fixtures, not legal
clear claims. The inherited encounter label says level 20; actual input and
asserted `progression_fixture.level` are 40.

The shared Programming Window is exercised comprehensively once on Warrior:
open/focus, native typing, external Unicode clipboard/copy/cut/paste/undo/redo,
Save/Reload and Run, intentional syntax-error recovery, focus isolation,
close/reopen, retained unsaved text/geometry, pause/resume/step and Cmd+Tab
round trip. The other four classes retain content/encounter/density assertions
with the same declared training-dummy proximity fixture used by RC1. No duplicate
per-class editor campaign is credited.

Native town/Set acceptance passes Merchant sale, enhancement, Potion purchase,
2/3/4-piece thresholds/removal, focus and restart persistence. Funds and Set
pieces in that tool are declared fixtures. Screenshots show level-40 MAX and
Trial 15; dense elite/item labels still overlap.

Host: Apple M4 Pro, macOS 26.6.2 arm64, Python 3.13.2. Input source measured
`com.apple.keylayout.ABC`, unchanged. Stable native receipts report **two connected
displays**, Cocoa game window 960×540 at scale 2/logical 480×270, editor 800×500,
audio off. The inherited receipt text says “single display available”; its actual
`monitor_count=2` takes precedence. Multi-display movement/geometry and IME
coverage are not claimed. Source RC1/Phase 4 evidence used one display and is
reused only for unchanged behavior, not as stable display-condition evidence.
These are automated/AI observations, not dedicated human playtesting.

## Deadline impact, recovery and retained failures

Initial complete RC1 pytest collected 1,512: **1,511 passed / one failed**, zero
skips/errors, **1,552.12s**. Ranger seed 123, maintained full-bot three-run fresh
progression, `max_ticks=45,000`, default **0.1s / 20,000 lines**, hit a genuine
scripting deadline. Progress stopped incomplete at 45,000 ticks, alive at level
14 with tiers 1/2/3. The initial cause remains unconfirmed.

The two bounded RC1/actual Phase-4-HEAD probes pass with exact matching events:
**19,531 ticks**, level 15, tiers 1/2/3, **3,256 callbacks**. Maximum wall/CPU
callback times are **42.85/42.20ms** and **41.26/41.25ms**. The intervening RC
suite was interrupted after 295 passes/306.81s for the packaging-cache fix; it
is not a complete pass. Final RC1 passes **1,512/1,512 in 1,564.95s**, no
failures/skips/errors. Historical Phase 3 Mage deadline, Phase 1 focus and launch
observations remain in their reports. None was declared repaired by passing retries.

Existing runtime tests cover bounded runaway/sleep interruption, command-batch
rollback, timer/trace restoration and surviving game ticks. A focused stable
preparation Ranger fault-injection probe fills the save/recovery evidence gap:
under unchanged default budgets, a deliberately blocking sleep after queuing
public movement times out in **0.1058s**. Error text is visible, the failed
callback commands are discarded, owned state is unchanged at failure, manual
movement remains responsive, save/reopen matches exact persistent state, database
integrity passes and script bytes survive failure/save. Replacing the deliberately
bad script and explicit Reload then Run restores automation. This validates the
failure path; it does not reproduce an ordinary workload or identify the original
Ranger failure's cause. Current normal workloads are checked by the final suite
and maintained flows, with applicable RC1/Phase 4 bounded probes reused.

Stable preparation failures/retries retained under `build/validation/stable/`:

- Initial editable refresh could not access the default uv cache; one refresh
  using a writable temporary cache passed with unchanged dependencies.
- Initial builder could not clean the default PyInstaller cache outside writable
  roots; a fresh build using a temporary cache passed. No package behavior changed.
- Initial sandboxed frozen creation returned nonzero with empty stderr. Desktop
  acceptance then launched successfully; exact launch cause remains unconfirmed.
- First desktop Warrior run reached dense Trial-selection stage 1 but produced
  no final acceptance receipt before its frame limit. A single bounded diagnostic
  retry passes every unchanged assertion. The stall is retained and its exact
  cause is unconfirmed; it is not a scripting deadline or evidence of a repair.
  No product assertion or runtime budget was weakened.
- An intermediate v0.3 fixture enrichment reused a local generated database and
  failed its save assertion. A new isolated fixture passes; the intermediate
  setup failure’s exact cause was not established.
  This is fixture setup, not an ordinary supported-save failure; originals were
  never involved. Only the final asserted schema-9 fixture is credited.

Initial complete stable pytest collected the identical **1,512 IDs**: **1,510
passed / two failed**, zero skips/errors, **1,526.76s**. Mage seed 7 fresh
three-run progression reached level 14 / XP 604, tiers 1/2/3 and 45,000 ticks,
alive at 189 HP, but hit a confirmed 0.1-second scripting deadline. Warrior’s
public persistence flow passed its first dungeon, exact save/reopen/derived-stat
checks and entry into seed-123 second dungeon, then failed to complete within
30,000 ticks. Its traceback exposes no runtime error; this second failure is
**not classified as a confirmed deadline**. A retained copy has level 7 / XP
258, two entered/one completed runs; copied integrity and all original-field
migration checks pass. It provides no evidence of saved-state loss.

One bounded isolated pytest replay of each exact case passes **2/2 in 131.59s**,
with **6,593 callbacks**, no runtime errors and maximum wall/CPU callback times
**42.01/41.73ms**, default budgets unchanged. The persistence replay completes
both dungeons and exact fresh save/load. These passes establish neither root
cause nor a repair; both original failures remain in `pytest-initial/`.
The single complete final-suite retry passes **1,512/1,512 in 1,565.63s**,
zero failures/skips/errors. All collected IDs match RC1 exactly. No open-ended retry loop,
removed assertion, widened deadline or fixed expectation replacement.

- The post-report source-finalization helper initially lacked the repository
  import path and did not run. Exact member verification then correctly detected
  the draft report still in the source ZIP. Supplying the repository import path
  refreshes source/checksums using the existing tool phase; all final member and
  checksum checks pass. Binary ZIP and LGPL archive bytes are unchanged.

No stable frozen deadline failure was observed in completed acceptance. Syntax
recovery is intentional, separate from deadline, launch and harness observations.

## Memory, performance and balance limitations

Phase 4's unchanged 20-iteration earned-reward buy/enhance/sell/save/reload soak
passes 20/20: 15 clears/five explicit forced-death branches, **1,808.55 simulation
seconds**. Transient brains/hazards/VFX/corpses clear; event/log/VFX/corpse bounds
remain 512/100/128/32. Current RSS is measured separately from OS peak:
**75,153,408→78,364,672 bytes**, final-five span **278,528 bytes**.
Durable history also grows. Allocation/history/allocator contributions were not
isolated; this measured current-memory growth does not prove a leak, and bounded
peak RSS does not prove no leak. Long-session memory remains unmeasured and Medium.
No new long soak is warranted solely by a version/doc change.

Applicable sequential source/frozen 300-frame dense probes retain frame p95
**21.02–21.09 / 20.81–21.16ms**, frame p99 **22.15–22.51 / 21.93–25.37ms**,
maxima **28.44 / 28.94ms**, zero deadline errors. They describe their original
one-display/configuration/load conditions. Stable native acceptance is smoke
evidence, not a replacement performance benchmark.

Balance, natural level-1→40 pacing and enhancement/Potion funding remain
provisional. Fresh production-policy samples reach level 15; the developed
historical Ranger reaches 40 through tiers 7/8/10. Initialized high-end fixtures
and accelerated Set/service cases cannot establish ordinary acquisition/funding
or human balance. Dedicated complete-v0.4 human playtesting remains deferred.

## Package hygiene, source delivery and signing

Whole-distribution auditing verifies canonical docs/API/controls, assets, all 42
maintained example scripts, templates, notices and required build/source material.
No developer saves/databases/backups, private user scripts, logs, validation
outputs, development caches or example `__pycache__` directories are delivered.
The RC1 builder fix remains in place; intentional frozen runtime bytecode remains.

Native dependency paths and hashes match RC1 exactly: **152 traversed .so/.dylib
paths**, including bundle aliases. This is a filesystem comparison, not a new
unique-library count. The established 28 native-library notice mapping and
CPython static provenance match Phase 4/RC1; installed inventory is unchanged.

The unchanged corresponding-source kit is reused: pygame-ce 2.5.8, FluidSynth
2.5.7, mpg123 1.33.7, libsndfile 1.2.2 and pinned GCEM. Five upstream archive hashes
and the complete pygame tag commit
`c8200a9eaa530f884a0a4c3384cefc48006e58be` retain RC1 provenance. Recipes,
verbatim notices and documented replacement/rebuild evidence remain applicable;
only the delivery version/README/relinking instructions change. No licensing
model change or legal-clearance claim.

Deep strict signature verification passes. Signing is **ad-hoc**, **not Apple
notarized**. Scope is macOS Apple Silicon only. Local artifacts do not establish
public source availability or authorize publication.

## Final gates and decision

Final pytest passes **1,512/1,512 in 1,565.63s**, zero failures/skips/errors,
with all RC1 collection IDs preserved. Initial stable **1,510 passed/two failed
in 1,526.76s** and **2/2 focused passes in 131.59s** are retained separately.
Maintained gates all pass with exact frozen RC1 comparisons. Only wall-clock
telemetry is excluded; simulation durations, ticks, rewards, events, fixture
results and ranks are compared exactly. No expectation was rewritten.

| Final maintained gate | Unique result |
| --- | --- |
| Headless campaigns | 25/25; internal replays retained separately |
| Mobility parity | 3/3 |
| Natural economy/service | 10/10 across five classes |
| Accelerated Set flows | 5/5; test Set weight 100, not acquisition-probability evidence |
| Deterministic builds | 15/15 fixtures, exact RC1 results |
| Skill/rank definitions | 84 skills × five ranks, exact RC1 audit |
| Maintained examples | 42/42 matching-class public-runtime examples, exact RC1 results |
| Historical migrations | Maintained schema-5/6 economy driver to 11 passes, plus full-suite earlier-path/rollback coverage |
| Documentation/API/controls | 46 Markdown files, two generated API references, 136 snippets, 42 syntax/API checks, controls and required notices pass |

Driver durations are recorded separately from deterministic simulation time:

| Maintained driver | Wall seconds |
| --- | --- |
| build-audit | 5.38 |
| examples | 15.61 |
| mobility | 0.22 |
| natural-economy | 98.89 |
| set-flows | 97.25 |
| campaigns | 800.59 |
| economy-migrations | 0.67 |
| docs | 0.13 |
| controls | 0.12 |

The headless families comprise **43 unique maintained flows**. Replays and
assertions shared with pytest/native checks are not additional unique cases.
Extracted-ZIP acceptance passes **19 bounded launches**, including clean
creation/title/fresh-process Continue for all five classes and copied rich stable
schema-9 upgrade/title/Continue/diagnostics. Exact whole-distribution file hashes,
symlink targets and modes match the tested app before and after launch; deep
strict signature verification passes. Foreign directories are used with checkout
environment removed. Diagnostics verify 0.4.0/schema 11/API 1.0. No extracted-ZIP
launch failure/retry was required. These archive/container observations are not
added to the 43 headless or five unique class cases.

Final artifacts:

- `dist/Scriptfall-macOS-0.4.0/Scriptfall.app`
- `dist/Scriptfall-macOS-0.4.0.zip`
- `dist/Scriptfall-0.4.0-source.zip`
- `dist/Scriptfall-LGPL-Source-0.4.0.tar.gz`
- `dist/Scriptfall-0.4.0-source-files.sha256`
- `dist/SHA256SUMS.txt`

The tested macOS ZIP SHA-256 is
`ba0b6d1ea845d42181fdfea0d518719d863eca9c750995dda1409db83c2bc073`.
The corresponding-source archive SHA-256 is
`2a1b83ee30a2f9b92fbfdac7647e6d2089bf062df59c852da1aeb6b0c39003c4`.
The source ZIP includes this completed report; its final hash is recorded in the
external `SHA256SUMS.txt` to avoid a self-referential archive checksum. The
existing archive tool’s source/checksum phase refreshes only source delivery
after report completion; the tested binary ZIP and completed LGPL archive remain
byte-identical. Final verification compares all **456 source ZIP members** to
current candidate files and the external per-file manifest, checks every recorded
corresponding-source archive hash and verifies all three final artifact checksums.
Build-time source and delivered source differ only in this unbundled report’s
post-build completion. No future stable commit SHA is invented. All pre-cleanup technical gates were reported complete; cleanup gates are separate.

| Severity | Current disposition |
| --- | --- |
| Blocker / High | None known after all completed final gates |
| Medium | Historical/RC1 and initial stable Mage deadlines remain unexplained; initial stable persistence-continuation incompletion is also unresolved. Isolated replays pass; Reload/Run recovery is validated for the runtime deadline path |
| Medium | Balance, natural pacing and long-term enhancement/Potion funding remain provisional |
| Medium | Measured small short-soak current-RSS growth is not isolated; long-session memory remains unmeasured |
| Low | Dense label overlap/readability and limited input/display/native harness coverage; retained launch/Trial-selection uncertainty |

**Pre-cleanup preparation was reported technically ready, with the above
unresolved Medium/Low risks; this does not certify cleanup artifacts.** The genuine deadline failures and initial stable
persistence incompletion are not declared repaired; passing retries establish
neither root cause. No evidence of a repeatable unrecoverable host failure or
saved-state loss was found. An RC2 is not recommended merely as process for
this version/documentation-only promotion. The owner’s decision to accept
documented residual risks is separate from technical readiness. No staging, commit, tag, push, publication or follow-on
cleanup/feature development is performed.
