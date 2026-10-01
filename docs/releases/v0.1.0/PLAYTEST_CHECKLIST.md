# Human release playtest

> Historical record: facts and results describe v0.1 release preparation, not the current development build. Generated acceptance outputs have been removed; reproduction tools and compliance evidence remain.

Record OS, architecture, version and diagnostics. These checks need a human;
automated Cocoa smoke tests do not establish subjective usability or audio quality.

Automated pytest checks cover persistence, migration, isolation, recovery and
script protection. Scripted native Cocoa smoke covers title creation, editor,
pause, gameplay, normal quit and Continue; frozen native checks cover packaged
resources and saved gameplay. Evidence is linked from MVP10_REPORT.md. None of
the unchecked human tasks below is marked passed by those automated results.

- [ ] Launch the packaged application from Finder / Explorer with empty user data.
- [ ] Read the title and Python introduction; find Controls and Settings.
- [ ] Create a named Warrior, Ranger and Mage; confirm descriptions and selection.
- [ ] Move manually, attack and cast skills; interact with the portal and a door.
- [ ] Open Programming, save a change, Run, and see the character attack.
- [ ] Introduce syntax/runtime errors; correct them while gameplay remains usable.
- [ ] Browse the API through the pause menu; distinguish game pause and script pause.
- [ ] Complete a dungeon, collect loot, equip/compare gear, return to town.
- [ ] Try Forge salvage; confirm before destruction. Preview/commit a reroll.
- [ ] Observe a boss ability and death recovery; verify carried items are retained.
- [ ] Select an unlocked tier/theme; try an unlocked Abyss Trial and town dummy.
- [ ] Change volumes/comfort/window scale/fullscreen and verify persistence.
- [ ] Save, return to title, switch characters; verify separate builds and scripts.
- [ ] Quit normally, relaunch and Continue; verify character, items and code.
- [ ] Upgrade over a populated prior save and custom script; verify originals remain.
- [ ] On an isolated copy, corrupt a save and confirm recovery text/log access.
- [ ] Listen for sound quality; inspect small-window text and accessibility comfort.

Do not alter the only copy of a real save during recovery testing. Record failures
and reproduction steps locally; Scriptfall does not upload diagnostics.

## Feedback intake

Use this checklist as the primary human QA guide. Submit one factual report per
issue. A report is unconfirmed until reproduced where practical; do not treat a
subjective preference as a confirmed defect. Keep reports local and do not include
player Python code automatically.

```text
Report ID:
Category:
Environment (OS/version, architecture, source or packaged build):
Scriptfall version (from Diagnostics):
Reproduction steps:
Expected behavior:
Observed behavior:
Reproducibility (occurrences / attempts):
Severity (Blocker / High / Medium / Low):
Evidence (local log or screenshot path; preserve host crash logs):
Reproduction status and result:
Disposition (pending / accepted fix / deferred, with reason):
```

Categories: first launch, character creation, manual controls, Python onboarding,
editor, script errors, combat readability, loot/inventory, Forge, dungeon
navigation, boss encounters, death/recovery, save/reload, character switching,
Abyss Trials, settings, quit/relaunch.

Severity:

- **Blocker:** data loss, launch/packaging failure, corrupt save, unavoidable host
  crash, or overwritten player script.
- **High:** major progression flow, code execution, dungeon completion or basic
  UI interaction cannot continue.
- **Medium:** onboarding confusion, poor feedback, inconvenient interaction or a
  balance issue with measured impact.
- **Low:** cosmetic, wording or small layout issue.

Prioritize Blocker and High reports. Release freeze permits only demonstrated
release defects and serious onboarding, UX, balance or readability blockers.
Prefer small corrections; do not expand gameplay or change historical migrations.

For onboarding, record whether the first ten minutes make manual ARPG play,
Python automation, F4/editor, the starter script, F5/run, error recovery and entry
to the first dungeon clear.

For balance, additionally record class/build, level, equipment, dungeon/theme,
tier/trial, clear/fail, ticks/time, damage dealt/taken and deaths. Human Trial 10
results must remain separate from automated fixture results. One anecdote does
not justify global tuning.

For performance, record platform, resolution/scale, audio state, FPS/frame time,
renderer time if available, memory behavior and dungeon/theme before any change.

## Native Windows acceptance (pending)

Windows configuration is not native validation. On a native Windows host, build
`Scriptfall-Windows-0.1.0-rc3` with `tools/build_release.py --platform windows`,
then record actual results for executable launch, clean first launch, character
creation, UI font readability, movement, Python editor typing/punctuation,
Save/Reload, syntax error and repair, dungeon entry, combat, loot/equip,
save, quit, relaunch, Continue, settings and character switching. Confirm the
user-data path is `%LOCALAPPDATA%\Scriptfall\`. Leave status unverified until
these checks pass.
Run without a checkout, Python installation, uv or development environment
variables. Inventory that Windows artifact's redistributed components/notices.

## Second human playtest intake (pending)

No second report has been supplied for the stable gate. Record each new finding
with severity (Blocker, High, Medium or Low), reproduction steps, version/OS,
expected/actual behavior and evidence. Prioritize editor usability, first-run
understanding, readability, save/script preservation, controls and Python onboarding.
Keep class/skill/build and detached-editor requests in the v0.2 backlog unless
the report demonstrates a release-blocking failure of the current flow.

## RC typing/readability native acceptance

The automated native controller uses Cocoa NSEvents and SDL rather than injected
TEXTINPUT. Run only against isolated data and a disposable controller copy:

```bash
cp tools/native_editor_acceptance.py /private/tmp/scriptfall-editor-acceptance.py
.venv/bin/python -m scriptfall --training --auto \
  --script /private/tmp/scriptfall-editor-acceptance.py \
  --user-data /private/tmp/scriptfall-editor-acceptance-data --frames 70 --no-audio
```

For frozen acceptance, replace the Python launch with the actual candidate's
`Scriptfall.app/Contents/MacOS/Scriptfall`. Copy the controller again before each
run: Save intentionally replaces that disposable controller with typed Python.
Its sibling JSON/PNG record Cocoa driver, frozen status, native text/editing,
Shift/Caps modifier flags, Tab, Save/Run, syntax error/repair and gameplay response.
Use `--scale 3` and `--fullscreen` for additional display checks and record actual
window/effective integer scale if the OS clamps the requested size.

Human keyboard follow-up: enter the exact snippet in the historical RC2 report’s referenced
acceptance controller, including quotes, brackets, braces, underscore and colon.
Verify held WASD does not move while focused; click gameplay/close F4 and check
movement resumes. Check Command on macOS and Ctrl on Windows, Shift/Caps and
local keyboard layout. Try a committed `# 自動戰鬥` comment, save/reload, and
separately record whether CJK composition/preedit/candidate UI and glyph rendering
actually work. Committed Unicode acceptance does not establish full IME support.

Audit HUD, menus, inventory/details/comparison/stats/powers, console, API and error
text. Inspect `0/O`, `1/l/I` and Python punctuation at small sizes; rows must not
overlap. `tools/font_audit.py` writes before/after glyph evidence. Do not certify
Windows/native IME/true 3× scaling based on the macOS event harness alone.
