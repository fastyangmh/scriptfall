# Combined F1–F22 candidate and owner desktop acceptance

2026-10-06 (Asia/Tokyo). F1–F21 gameplay is frozen; F22 is bounded UI polish.
Application **0.4.0**, schema **16**, API **1.0** remain unchanged. Historical F7
attribution remains **E — unresolved**. No staging/commit/tag/push/publication,
release-version choice, notarization or F23. Previous F10 candidate is preserved.

## Candidate and evidence

The fresh candidate root is `build/validation/batch-f22/candidate/` (**C** below).
It includes all current F11–F22 production modules/resources; no F10 artifact is
reused. Exact source identity, read-only HEAD, sorted per-file hashes and isolated
checkout are in `C/candidate-inputs.json` and `C/source-snapshot/`. An uncommitted
candidate is identified by its manifest, not HEAD alone. Private saves/scripts,
settings, backups, logs, build receipts and environments are excluded as inputs.

Build command, environment, logs and exit status: `C/build-command.json`,
`C/build.log`, `C/build-status.json`. Command shape:

```sh
.venv/bin/python -m tools.build_release --platform macos --output-dir C/frozen
```

The actual command uses absolute paths, snapshot cwd and explicit PYTHONPATH.
Candidate archive: `C/Scriptfall-F22-integration.zip`; exact **SHA-256** is recorded
in `C/SHA256SUMS.txt` and `C/artifact-results.json`. Built app:
`C/frozen/Scriptfall.app`; extracted app: `C/extracted/frozen/Scriptfall.app`.
These receipts are authoritative for build/static PASS or FAIL; a checklist or
source test result alone cannot establish successful packaging. Signing is local
**ad-hoc**, with strict/deep verification of built and extracted apps; no Developer
ID release signature or notarization. This is a validation candidate.

Static inspection checks every collected source module and embedded PYZ code,
entrypoint, sprites/audio bytes, all nine classes, F11 powers/F12 Sets/F13 loot,
F14 Evade/F15 navigation/F16 encounters/F17 themes/F18 enemies/F19 skills/F20
bases/F21 controls/F22 UI, 51 actual maintained examples, generated API/controls,
licenses/notices, document links, version/arm64 and package hygiene. ZIP payloads,
symlinks and extracted bundle must match; static validation never means native PASS.

Final complete suite (after all production changes): **4,152 passed**, zero
failures/errors/skips, each collected case exactly once, four zero worker exits,
**52.51 seconds**. Command:

```sh
.venv/bin/python -m tools.run_tests --workers 4 --timings build/validation/batch-f21/full-corrected/full.xml --output build/validation/batch-f22/full-final
```

Focused initial **294 passed**; expanded focused **482 passed**; final service
message verification is retained separately. No assertions/skips/runtime budgets
or unrelated goldens were weakened. All **18 maintained validators passed** (47 headless flows, 51 examples, 23 save
layouts and catalog/build/economy/generated-reference checks). They ran in a fresh
isolated source copy, with command/exit/time receipts in
`build/validation/batch-f22/validators.json`. Outputs cannot overwrite F21 evidence.
Historical 63 combat and 36 navigation/map/drop comparisons are retained at F21;
F22 changes no game module, so those receipts remain applicable. Current full
suite covers relevant F16/F18 fixtures, F17 fingerprints, F19 catalogs/ranks,
F20 economy/catalogs and F21 settings/dispatch. Generated references/examples
are checked again against the final documentation before assembly.

UI inventory, concrete defects, fixes, focus policy and performance boundaries:
[the one F22 report](FEATURE_F22_REPORT.md). Native launch TOOL probe failed at
SDL display initialization: **The video driver did not add any displays**.
Raw evidence: `build/validation/batch-f22/native-probe.txt`. Native source,
frozen and extracted-frozen interaction remain **UNTESTED**. No USER_REPORTED
observations exist yet. Automation cannot certify legibility, reachability,
clipboard integration, independent-window usability or subjective comfort.

## Isolation and fixtures

Only explicit `--user-data` fixture roots are permitted for this checklist.
Do not pass `--legacy-root`, external `--database`/`--script`, or launch with the
normal user-data default. Explicit user data suppresses working-directory legacy
imports. Database/settings/backups/logs and UUID scripts stay under each root.
No original save/backup/settings/script is used for mutation.

`C/fixture-results.json` records nine actual new-character/default/reopen checks,
five declared initialized level-40 boundary fixtures, three objective seeds and
a synthetic consistent-copy schema-14→16 upgrade. These are not naturally played
progression. `C/fixtures-final-verified/` is read-only fixture material for acceptance;
**copy it** into separate `C/desktop-source/` and `C/desktop-extracted/` roots before
launch. Every acceptance retry gets a new directory. Never overwrite these bases
or an earlier retry; record which copy/character/seed/class was used. Use a fresh
empty root to check normal creation. Fixture preparation verifies script hashes,
logical reload, transient-state cleanup and original synthetic-copy preservation.

Source launch from the source snapshot (absolute paths recommended):

```sh
PYTHONPATH=C/source-snapshot/src .venv/bin/python -m scriptfall --user-data C/desktop-source/run-01
```

Extracted-frozen launch:

```sh
C/extracted/frozen/Scriptfall.app/Contents/MacOS/Scriptfall --user-data C/desktop-extracted/run-01
```

Replace **C** with the absolute candidate-root path. Use the repository's locked
absolute Python path for source. Copy a chosen initialized fixture to `run-01`
first, or leave that directory absent for fresh creation. Run normally on the
owner desktop without dummy video or a frame limit. Start both modes separately;
source behavior does not establish frozen behavior.

## One bounded owner checklist

Each cell starts **UNTESTED**. Record actual owner observations as
**USER_REPORTED** and keep automated/tool evidence separately labelled **TOOL**.
PASS requires interaction with the behavior in that mode. Silence, suite/static
success or a screenshot lacking the relevant behavior cannot imply PASS.
Representative sampling suffices; no nine-class × theme × objective cross product.

| Group / expected behavior | Source observed / status | Extracted-frozen observed / status | Retry / screenshot/error evidence |
| --- | --- | --- | --- |
| A Launch/create/Continue; smoke all nine classes; correct sprite/resource/starter slots; no startup errors | — / UNTESTED | — / UNTESTED | — |
| B HP/resource/four skills/cooldowns/Evade; Summoner count/orders, Knight Guard/Resolve, Barbarian benefit/drawback/recovery, Assassin preparing/ready/consumption; readable without overlaps | — / UNTESTED | — / UNTESTED | — |
| C Inventory/equipment/comparison; long F20 names, Set versus power, protection versus bulk selection; stash panes/capacity; merchant potion/currency; Forge salvage/reroll/power/Enhance preview and reject/cancel/commit; dummy access and out-of-range reason | — / UNTESTED | — / UNTESTED | — |
| D Skills first/last F19 entry with arrows/wheel/click; full selected name, ranks/points/learned versus equipped, four slots; Attributes and Paragon preview/cancel/reset; preset save/name/overwrite/delete/apply | — / UNTESTED | — / UNTESTED | — |
| E Controls grouping/context/long labels; rebind key and Mouse 2/3; named conflict; cancel/apply; reset-one/all; modified marker; fixed Enter/Esc; reload keeps bindings | — / UNTESTED | — / UNTESTED | — |
| F F4 independent window open/close/resize/refocus; type gameplay keys with zero leakage; multiline paste/copy/cut/undo; dirty/save/external conflict; saved-file Run/Reload, syntax/runtime error; example search/filter/preview/safe load; Save/Discard/Cancel | — / UNTESTED | — / UNTESTED | — |
| G Representative Boss Hunt/Purge/Seal Breaker, fog/seals/progress, event choice/cost and optional-state distinction; F16 elite/Grave Warden phase, F17 themes and F18 telegraphs; hidden information remains hidden | — / UNTESTED | — / UNTESTED | — |
| H Save/quit then fresh-process Continue; build/equipment/stash/loot/settings/script persist; transient minions/Mark/effects clean; supported copied-save upgrade; extracted runtime works outside checkout | — / UNTESTED | — / UNTESTED | — |

For each observation include expected versus observed, PASS/FAIL/UNTESTED, mode,
fixture, retry number and evidence path if available. Keyboard focus must be
visible; selected/disabled/protected states must be understandable beyond color.
Check supported 1×/2×/3× window sizes and fullscreen letterboxing on representative
panels, plus editor resizing. Tooltips/details near edges and dense encounter
readability are owner checks, not assumed from geometry assertions.

## Bounded fix loop and stopping point

### Owner session — 2026-10-06 (Asia/Tokyo)

Requested sequence: SOURCE A F22 regression, B controls/focus, C inventory/build/
services, D Programming Window, E gameplay, F dungeon presentation, G persistence;
then only the requested critical extracted-FROZEN representative flows. These
session group letters differ from the historical checklist above.

Preparation evidence **TOOL**: archive SHA-256 matches
`95c1eb7902f2e2cb113248014bfec6e6ebf5ccb903bf5a4a025155c2432da5b7`.
Copied verified `mage-level-40` into `C/desktop-source/run-01`, preserving the
fixture base and existing desktop copies. Character:
`021a2b68-f2b1-4a6e-9020-32ef3a29fbb9`; initial attempt, no retry, no dungeon
seed selected. No source changes, rebuild, suite rerun or Git/release operations.

| Session step | Mode | Owner evidence | Expected result | Observed result | Status | Retry |
| --- | --- | --- | --- | --- | --- | --- |
| A1 Skills arrows/wheel | SOURCE | USER_REPORTED pending | Selection follows navigation; first/last entries reachable; no gameplay input leakage | No owner observation yet | UNTESTED | None |
| A1 Skills long names | SOURCE | USER_REPORTED pending | Rows stay within bounds; selected full name remains readable | No owner observation yet | UNTESTED | None |
| A1 Skills click bounds | SOURCE | USER_REPORTED pending | Visible rows select the intended skill; right details/blank space do not change skill/slot selection | No owner observation yet | UNTESTED | None |
| A1 Skills selection after scrolling | SOURCE | USER_REPORTED pending | Highlight and full-name/details agree with the intended selected skill | No owner observation yet | UNTESTED | None |

All remaining SOURCE session steps and all FROZEN steps remain **UNTESTED**.
No confirmed owner defect or owner PASS exists. Acceptance is in progress;
readiness for the owner's release-version decision is not established.

For a concrete native defect: retain exact reproduction and initial evidence,
classify severity, implement the smallest UI fix, add a focused regression, run
affected validators, and run a complete suite only if previous full evidence is
inapplicable. Rebuild in a fresh directory from the final source. Serious defects
must remain FAIL until corrected and retried. Do not tune balance or begin broad
redesign. Screen readers, localization, color modes, font selection and gamepad
support are future scope. Stop at this F22 candidate and owner handoff.
