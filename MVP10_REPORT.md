# Scriptfall release candidate preparation

Version: **0.1.0-rc1**. Scripting API: **1.0**. Save schema: **5**.

The release host, player-data boundary and native build tooling are implemented.
No gameplay system, content expansion, balance change, telemetry or updater was
added. The application is suitable for internal RC testing; public distribution
and the full human acceptance requirement still have the limitations below.

## Release architecture and first launch

`version.py` defines the authoritative version; setuptools reads it dynamically.
PyInstaller normalizes distribution metadata to 0.1.0rc1 while UI/logs use the
application spelling. Version, API version, save schema, data path, active character,
platform, renderer and audio status are available through Diagnostics / `--diagnostics`.

Default launch shows a title. Empty installations prominently offer New Character
and create no character until the player submits a name and class. Warrior, Ranger
and Mage have factual descriptions. Characters lists name/class/level and supports
keyboard/mouse selection, including duplicate labels and scrolling. Deletion and
save reset are deliberately absent.

Learn to Play presents the small nearest-enemy/attack example, explains update(),
and has Skip Tutorial. A new-character hint points to Programming. F4 opens the
starter, Ctrl+S saves, and F5 shows Running plus “Your script is running.” Controls
and API reference are accessible from menus. Existing Forge salvage confirmation
is retained. Escape opens a menu that freezes simulation and Python; F6 remains
script-only pause. Settings opened from pause keep the game paused. Return to Title
saves before stopping Python, then selection reconstructs fresh domain/editor/visual
objects. Normal quit stops scripts, commits safe state, closes SQLite and quits SDL.

## Character and player data

XP/level, inventory, equipment, materials, Legendary library, crafting sequence,
dungeon history and Trials belong to a character UUID. Settings are installation-wide.
Switching characters loads a detached validated SaveState into a fresh town runtime.
Script ownership is `scripts/<character UUID>/player.py`; UUID validation prevents
arbitrary path components. Existing code is never replaced by a starter.

Frozen applications use platformdirs without a version directory:

| Platform | Default directory |
| --- | --- |
| macOS | `~/Library/Application Support/Scriptfall/` |
| Windows | `%LOCALAPPDATA%\Scriptfall\` |

SQLite, scripts and rotating local logs live there. Settings remain in SQLite.
Repository launches retain `saves/` data; explicit developer `--database`/`--script`
paths are supported. `--user-data` and `SCRIPTFALL_USER_DATA` provide isolated roots.
Bundled assets/docs/examples are read-only package resources, independent of cwd.

## Upgrade, backup and recovery

Legacy database import uses SQLite.backup from a read-only source into a staged
file. All characters are validated before exclusive publication; an existing
destination is never overwritten. Import failures leave the source and destination
policy intact. Detection uses a legacy launch directory; `--legacy-root` explicitly
selects another installation. Explicit isolated data roots do not import unrelated
checkout saves. No destructive move or repeated import occurs.

The active legacy script is copied byte-for-byte through staged exclusive
publication and the source is retained. A small marker records the first import;
later characters receive independent starters. User script code is excluded from
release bundles. An explicit `--script` remains an intentional shared/external path.

Before an existing schema upgrade, one coherent `.db.bak` is retained. A later
upgrade replaces this single backup; current-schema launches do not create more.
SQLite backup preserves logical content, not necessarily file-header bytes.
Migration history 1–5 is unchanged. MVP-10 needs no new schema.

Startup checks SQLite structure, schema version, foreign keys, every character,
static item/affix references and ownership. Unsupported/corrupt saves open recovery,
never silently reset. Recovery offers Open Logs, Return to Title and Quit; the
unavailable-save title allows help/diagnostics and explicit retry without creating
replacement data. No automatic repair or overwrite is attempted.

Host failures record timestamp/version/platform/runtime/exception and traceback
frames in local rotating logs (1 MiB, two backups). Source lines are omitted and
large reports are bounded. Script exceptions stay in scripting UI. Invalid UTF-8
can be displayed for editing without an implicit rewrite; runtime reports a script
error. No code, save or report is uploaded.

Autosave boundaries are unchanged: ownership/crafting, level and dungeon state
transitions, settings and explicit saves. Normal quits save; forced OS kills cannot
guarantee the last changes. Active encounters resume in town. Unsaved editor buffers
still require Ctrl+S.

## Packaging and validation

PyInstaller 6.22.3 creates onedir windowed applications from the locked environment.
Builds validate required content sprites and manifest paths before bundling. Audio
is optional; missing optional sounds disable audio. Runtime dependencies are
pygame-ce, SQLAlchemy and platformdirs; pytest and packaging tools remain extras.
Builds include API/tutorial documentation, educational examples, installed license
notices, a native-library inventory, lock hash and build metadata. No user player.py,
save, tests or external checkout resources are required by the bundle.

macOS arm64 `.app` built successfully on macOS 26.6.2 / Python 3.13.2 and its ad-hoc
signature passed `codesign --verify --deep --strict`. No Developer ID or notarization
is claimed. Gatekeeper approval may be needed. The build follows host architecture;
Intel/universal builds and older macOS versions are not verified.

An isolated copied `.app` launched through LaunchServices from `/private/tmp`, with
no checkout environment, into an empty user-data root. Logs reached Title ready in
about 0.15 seconds after logging initialization; this excludes bootloader time.
Early command-line native startup took about 0.57 seconds including three frames.
These are observations on this host, not a performance guarantee or cold-start
benchmark. No repeated bulk asset/audio loading was observed.

The isolated frozen executable completed a real-time new Mage campaign in 116.83
seconds, ending level 5 with one completed dungeon and 20 owned items. The controller
used public actions and posted the normal host Quit event; SQLite integrity and
script preservation passed. Checkout environment variables were removed. Evidence:
`docs/mvp10-packaged-game.json`. This confirms packaged gameplay/audio/resources
and graceful persistence; it does not replace human QA.

The full packaged campaign found and fixed a real freeze-specific defect: relative
compiled filenames caused the script line-budget guard to count engine code.
Engine-module classification now works in source and frozen hosts; the regression
also proves ordinary user helper loops still consume the budget.

Windows command/configuration validation passes. A manual GitHub Actions workflow
is provided for native macOS/Windows builds; it has not been triggered. No Windows
host was available: **Windows packaging is configured; no Windows artifact or
native execution is claimed.**

## Acceptance evidence

The pre-edit audit ran the full baseline suite, all-class campaigns, both themes,
crafting/save/migration scenarios and native Cocoa smoke. Baseline was 592 passes
and one Ranger timeout under concurrent workloads; that case passed in isolation.
The first expanded complete run passed **612 tests in 903.75 seconds**. The interrupted session’s final log was recovered at
`/private/tmp/scriptfall-mvp10-final-pytest.txt`: **617 passed in 981.28 seconds**.
The fresh continuation run collected exactly **617 tests** and passed all of them
in **941.92 seconds (15:41)**, with no failures, skips or hidden flaky reruns.
Evidence: `docs/mvp10-final-tests.json`.

Native title acceptance creates a named Mage from an empty root, opens the editor,
saves/runs the public controller, enters a dungeon, kills enemies, picks up/equips
items, returns to town and quits. A fresh process uses Continue with the same
character/gear/script and completes another dungeon. Both passes use ordinary host
events/public commands, with 15 fixed simulation ticks per drawn frame. Pause is
checked against unchanged tick counts. Captures were inspected. This is automated
native testing, not human manual QA. Evidence: `docs/mvp10-clean-install.json`,
`docs/mvp10-continue.json`, title/creation/programming/pause captures.

Upgrade tests preserve a populated character, exact items, materials, power library,
settings and custom CRLF script bytes while retaining original files. Character
switch tests cover Warrior → Mage → Warrior with separate builds, resources,
library, history/Trial unlocks and scripts. Historical migration matrix covers
schemas 2 (MVP-4), 3 (MVP-5/6), 4 (MVP-7/8) and 5 (MVP-9), alongside existing
populated historical migration/rollback cases. Fixtures are generated sanitized
records rather than private binary saves. Corrupt SQLite/future schema/base/affix/
ownership and failed-migration tests preserve saves.

All-class seed-123 public campaigns remain complete at Warrior 7,885 / Ranger 7,111 /
Mage 7,549 ticks. Six Cocoa class/theme campaigns and the native Forge scenario pass.
Graphical shutdown now consumes no extra final-frame simulation ticks, explaining
the 15-tick reduction in native harness totals; domain/headless campaigns are
unchanged. Muted/unavailable-audio and fresh-settings launches pass.

## Trial 10 and soak

Trial 10 was measured with declared level-20, nine generated level-37 item fixtures,
normal Tier 7 and Trials 1–9 completion history, seed 133. All six class/theme runs
clear, with zero deaths; observed loot is within levels 53–57. No tuning was changed.

| Class / theme | Ticks | Damage dealt | Damage received |
| --- | ---: | ---: | ---: |
| Warrior / Ashen | 7,417 | 6,280.0541 | 99.3804 |
| Ranger / Ashen | 6,229 | 6,667.4493 | 53.4458 |
| Mage / Ashen | 6,655 | 6,698.9403 | 33.4106 |
| Warrior / Infernal | 7,273 | 6,387.2991 | 176.8802 |
| Ranger / Infernal | 6,217 | 6,624.0186 | 87.6912 |
| Mage / Infernal | 6,679 | 6,542.4499 | 62.6478 |

| Class / theme | Deaths | Observed item levels | Rare / Legendary drops |
| --- | ---: | --- | --- |
| Warrior / Ashen | 0 | 53–57 | 4 / 4 |
| Ranger / Ashen | 0 | 54–57 | 7 / 2 |
| Mage / Ashen | 0 | 53–57 | 2 / 5 |
| Warrior / Infernal | 0 | 53–57 | 9 / 1 |
| Ranger / Infernal | 0 | 53–57 | 8 / 1 |
| Mage / Infernal | 0 | 54–57 | 7 / 1 |

`docs/mvp10-trial10.json` contains complete outcomes/loot. Generation/scaling coverage
includes every Trial and both themes; these measurements establish technical
completability of declared fixtures, not guaranteed victory or final human balance.

The dedicated soak passed 50 Tier-7 runs alternating themes, with salvage/reroll
actions and ten reconstruction/save-load boundaries. It simulated 5,593.63 seconds
(93.23 minutes) in 568.68 seconds. Every cycle passed SQLite integrity/ownership and
nonnegative material checks; no duplicate IDs or uncaught failures occurred.

Boundary event counts stay ≤512, text logs ≤100, effects ≤128 and corpses ≤32;
actors return to one in town. Nine owned equipped items and three material rows
remain stable; history grows intentionally from two to 51 runs. Database grows
122,880 → 135,168 bytes; host log stays 422 bytes. OS peak RSS grows
73,957,376 → 84,819,968 bytes, including caches and retained history. Peak RSS is
not current live memory, and this does not prove absence of every possible leak.
No major resource accumulation was observed. The soak updates presentation but
does not sustain audio playback or repeatedly draw every atlas. Evidence:
`docs/mvp10-soak.json`.

## Limitations, blockers and recommendation

- A human has not completed the requested native manual playtest. The checklist
  remains outstanding, including subjective sound/readability and manual combat.
- Native Windows build/run remains unverified, though configuration/workflow exists.
- There is no application license; none was chosen. Ownership must decide before
  public redistribution. Native wheel/font license notices also need distribution
  review against the recorded library inventory; no legal compliance claim is made.
- Ad-hoc macOS signing, placeholder art/audio, trusted Python isolation limits,
  town-only encounter restoration and manual updates remain intentional limits.
- Imported Python helper modules retain their normal process-wide cache; restarting
  the application resets helper globals. This is not process isolation.

### Blocking before public v0.1.0

- Project license decision remains required before public distribution.
- Complete third-party license texts/notice review for the bundled font and native
  dependencies. Automatic installed-metadata collection has no pygame-ce text.

No known data-loss defect, reproducible host crash or macOS packaging failure
remains in the validated scope.

### RC follow-up / not necessarily blocking

Windows packaging configuration exists, but native Windows execution remains
unverified. A Windows release needs native validation. Sustained human playtesting,
subjective balance/accessibility/audio review, production assets, Developer ID /
notarization and broader macOS architecture/version support remain follow-ups.
These do not prevent labeling the repository an internal technical RC.

Recommendation: **technically ready to label v0.1.0-rc1 for internal testing**.
This continuation’s final required automated/native checks have passed.
Hold public distribution for the licensing items. Human acceptance is still outstanding; no post-v0.1 work was started.

## Reproduction and output

```sh
uv sync --locked --extra dev --extra build
.venv/bin/python tools/build_release.py --platform macos
uv run --locked --extra dev --extra build python tools/build_release.py --platform windows
.venv/bin/python tools/build_release.py --platform windows --validate-only
.venv/bin/python -m pytest -q --durations=10
.venv/bin/python tools/release_smoke.py --phase create --data /tmp/scriptfall-acceptance --output /tmp/clean.json
.venv/bin/python tools/release_smoke.py --phase continue --data /tmp/scriptfall-acceptance --output /tmp/continue.json
.venv/bin/python tools/packaged_smoke.py --executable dist/Scriptfall-macOS-0.1.0-rc1/Scriptfall.app/Contents/MacOS/Scriptfall --output /tmp/frozen.json
.venv/bin/python tools/release_soak.py --runs 50 --output /tmp/soak.json
.venv/bin/python tools/balance_report.py --campaigns --challenge 10 --output /tmp/trial10.json
.venv/bin/python tools/forge_smoke.py --output /tmp/forge
.venv/bin/python tools/visual_smoke.py --output /tmp/native
```

Actual macOS artifact: `dist/Scriptfall-macOS-0.1.0-rc1/Scriptfall.app` (generated,
ignored by git), with build metadata/lock alongside it. Windows configured output:
`dist/Scriptfall-Windows-0.1.0-rc1/Scriptfall/Scriptfall.exe` (not built here).
Prior staged work, legacy scripts and source saves were retained; no commit, tag or
staging changes were made. Final file inventory and test results follow below.

## Continuation validation (2026-09-28)

The interruption occurred during reporting, not an unfinished implementation.
The prior final test process actually completed successfully. This continuation
preserved source/runtime behavior and expanded only the packaged acceptance tool
and release documentation. Dedicated release/scripting validation passed **89
tests in 8.17 seconds**; historical migration/corruption selection passed **13
tests in 0.41 seconds**. Both include real SQLite records and byte-preservation
assertions, not UI-only mocks. The frozen regression proves a relative-filename
engine loop is excluded and the identical ordinary helper loop is charged.
Source runaway/top-level/deadline/output/command regressions also pass.

An initial expanded packaged reload check failed a raw-row equality assertion.
Canonical row ordering and per-table diagnostics isolated an additional legitimate
second dungeon entry: the harness called its bot before checking its completion
condition on reload. The controller now checks the persisted completion count
first and posts normal Quit without submitting another dungeon entry. This was
an acceptance-harness defect; no persistence or gameplay implementation changed.
Both failed attempts are disclosed here rather than represented as clean passes.
The corrected final result follows below.

The original 50-run soak was measured on 2026-09-28, with its result artifact
written around 12:48 host time. The later frozen classification change affects
script execution. Rather than repeat all 50 runs, a five-run follow-up exercised
the corrected guard, both themes, crafting, runtime stop/recreation and one
save/reload boundary: **504.7833 seconds simulated in 57.7831 seconds**, events
≤512, logs ≤100, DB 122,880 → 131,072 bytes, OS peak RSS 74,170,368 → 74,940,416
bytes. All integrity/ownership checks passed. Evidence:
`docs/mvp10-soak-budget-followup.json`. The 50-run figures above remain the original
measurement, not a newly repeated result.

The migration matrix explicitly covers schema 2 / MVP-4, schema 3 / MVP-5–6,
schema 4 / MVP-7–8 and schema 5 / MVP-9. Older schemas retain logically identical
pre-upgrade backups; schema 5 does not create an unnecessary backup. Existing
transactional migration failure tests verify DDL/version rollback. Future schemas,
broken references and corrupt bytes remain preserved. Recovery UI is exercised
for corrupt bytes; other causes use the same PersistenceError recovery route.

The populated upgrade fixture supplies custom CRLF Python, a Legendary item,
materials, library and settings and compares the complete logical save snapshot.
Equipment and populated normal/Trial history preservation are independently
covered by switching and historical persistence tests; the single upgrade fixture
does not pretend to exercise every possible historical content combination.

Native clean-install/Continue artifacts share Mage **Nova**, UUID
`82ebc467-53d5-4922-8b32-2d76ee049909`: creation ended with one completed dungeon;
the fresh-process Continue ended level 10, two completed dungeons, nine equipped
items and 30 carried items, with the script preserved. Title events are exercised
by that native source-host harness. The frozen harness independently checks empty
and populated title startup and reloads the active character via `--play` (the
developer Continue shortcut); it does not claim to press Continue in the frozen
window. Together these exercise the release selection/load and frozen persistence
boundaries, with actual human Finder/Continue QA still on the checklist.

## MVP-10 file inventory

This inventory compares the working tree to the already staged MVP-9 baseline;
it does not attribute the older staged milestone additions to this continuation.

### Added release files

- `.github/workflows/release.yml`
- `CREDITS.md`
- `MVP10_REPORT.md`
- `PLAYTEST_CHECKLIST.md`
- `RELEASE_AUDIT.md`
- `RELEASE_NOTES_0.1.0.md`
- `THIRD_PARTY_LICENSES.md`
- `docs/mvp10-audit-balance.json`
- `docs/mvp10-character.png`
- `docs/mvp10-clean-install.json`
- `docs/mvp10-continue.json`
- `docs/mvp10-final-artifact.json`
- `docs/mvp10-final-tests.json`
- `docs/mvp10-forge-results.json`
- `docs/mvp10-native-results.json`
- `docs/mvp10-packaged-game.json`
- `docs/mvp10-packaged-relaunch.json`
- `docs/mvp10-packaged-upgrade.json`
- `docs/mvp10-pause.png`
- `docs/mvp10-programming.png`
- `docs/mvp10-soak-budget-followup.json`
- `docs/mvp10-soak.json`
- `docs/mvp10-title.png`
- `docs/mvp10-trial10.json`
- `docs/mvp10-windows-config.json`
- `src/scriptfall/diagnostics.py`
- `src/scriptfall/paths.py`
- `src/scriptfall/ui/release.py`
- `src/scriptfall/version.py`
- `tests/test_release.py`
- `tools/build_release.py`
- `tools/packaged_smoke.py`
- `tools/release_entry.py`
- `tools/release_smoke.py`
- `tools/release_soak.py`
- `tools/release_upgrade.py`

### Changed release files

- `ARCHITECTURE.md`
- `README.md`
- `ROADMAP.md`
- `SCRIPTING.md`
- `pyproject.toml`
- `src/scriptfall/__init__.py`
- `src/scriptfall/application.py`
- `src/scriptfall/persistence/database.py`
- `src/scriptfall/persistence/mappers.py`
- `src/scriptfall/persistence/repositories.py`
- `src/scriptfall/scripting/runtime.py`
- `src/scriptfall/ui/app.py`
- `src/scriptfall/ui/assets.py`
- `src/scriptfall/ui/audio.py`
- `src/scriptfall/ui/editor.py`
- `src/scriptfall/ui/programming.py`
- `src/scriptfall/ui/settings.py`
- `tools/balance_report.py`
- `uv.lock`


The continuation specifically finalizes ARCHITECTURE, ROADMAP, SCRIPTING, PLAYTEST_CHECKLIST,
RELEASE_AUDIT, RELEASE_NOTES, THIRD_PARTY_LICENSES and this report, expands
`tools/packaged_smoke.py`, and adds follow-up evidence. README/CREDITS
already contained valid release work and were inspected and retained.


Final artifact resource validation records all 85 sprite/sound manifest entries,
matching bundled documentation, absence of player saves/scripts, installed notice
inventory, lock hash and executable SHA-256 in `docs/mvp10-final-artifact.json`.
The rebuilt arm64 application again passed `codesign --verify --deep --strict`.
Its isolated copy is `/private/tmp/scriptfall-mvp10-completion/Scriptfall.app`;
LaunchServices launched it from `/private/tmp` into
`/private/tmp/scriptfall-mvp10-completion-launch`, with Title ready and zero saved
characters at 15:20:22 host time on 2026-09-28. This is native automated acceptance.


Final frozen acceptance passed in **118.6272 seconds** against the rebuilt isolated
application: empty title → new Mage → character-owned script → real-time dungeon
completion → normal Quit → populated title → fresh-process active-character reload
→ normal Quit. Mage remained level 5 with one completed dungeon and **18 owned
items**. Exact item/affix/ownership/history/material/library/settings rows and Python
source were unchanged across reload. The different loot count from the earlier
20-item campaign is a separate new-character run with its own UUID loot namespace;
no original result was replaced. Evidence: `docs/mvp10-packaged-relaunch.json`.
The isolated application’s entire file-content tree still matched the built
artifact after acceptance, confirming no writes inside the bundle. Runtime files
were confined to the explicitly isolated user-data root used by the harness.

This harness loads via `--play`; the native source-host clean-install harness
presses title Continue in a fresh process and continues actual combat. The final
frozen run verifies exact preserved state on reload and deliberately quits before
starting a second dungeon. Sustained human packaged menu/gameplay QA is outstanding.


The final frozen existing-user upgrade acceptance supplies every requested field
in one populated schema-5 installation: level-20 Mage, nine equipped Legendary
items, one carried Rare item, scrap 31 / arcane dust 7 / Legendary essence 3,
Twin Flame and Frozen Heart library entries, completed normal Tier 7 and Trial 1
history, volume 0.3 and reduced-flash settings, and custom CRLF Python. Starting
the isolated packaged app with `--legacy-root` imports that save, loads the Mage,
copies its Python to the character folder and quits normally. The entire logical
persisted snapshot survives, and both legacy database and Python remain identical
bytes. Evidence: `docs/mvp10-packaged-upgrade.json`.

The first attempt compared the reconstructed saved state to the unsorted generated
fixture and failed on canonical collection ordering. Comparing to the actual
persisted source baseline passed; no game implementation changed. The durable
acceptance tool is `tools/release_upgrade.py`:

```sh
.venv/bin/python tools/release_upgrade.py --executable /private/tmp/scriptfall-mvp10-completion/Scriptfall.app/Contents/MacOS/Scriptfall --output docs/mvp10-packaged-upgrade.json
```


## Final completion decision

Version remains **0.1.0-rc1**, API **1.0**, schema **5**. All **617 collected tests
passed in 941.92 seconds. Dedicated frozen/source protection, populated packaged
upgrade, character isolation, migration/rollback, corrupt-save recovery, resource
validation, real native frozen gameplay and fresh-process reload are passed within
the scope described above. Prior native title creation/Continue and full Trial/soak
evidence is retained. No gameplay implementation changes were needed during this
continuation; acceptance-harness failures and their corrections are disclosed.

MVP-10 technical RC work is complete. Public distribution remains blocked by the
project license decision and completion/review of third-party notices. Windows
native execution and sustained human QA remain explicit RC follow-ups, without a
fabricated pass. No public release, tag, commit, workflow run or post-v0.1 work was
performed. The existing staged and unstaged repository work remains available for
owner review.
