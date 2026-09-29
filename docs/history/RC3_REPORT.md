# RC3 stabilization report

> Historical record: facts and results describe v0.1 release preparation, not the current development build. Generated acceptance outputs have been removed; reproduction tools and compliance evidence remain.

Application version is **0.1.0-rc3**, scripting API **1.0**, schema **5**.
No stable tag, v0.2 work, dependencies, or gameplay content added.

## Human issue and reproduction

Second human test reported High: external code cannot be pasted into the editor.
Before editor changes, native Cocoa Command+A/V with text written by the separate
macOS `pbcopy` process left an empty editor buffer. Native internal copy/paste
roundtrip succeeded. Evidence: `docs/rc3-native-clipboard-reproduction.json` (removed reproducible output).
This reproduction used training rather than the title/Continue route.

TextEdit launched and a document was created, but System Events rejected Copy
keystrokes: `osascript is not allowed to send keystrokes (1002)`. At that automation stage,
TextEdit and a second external text application were **not verified**. The native
harness records external processes accurately and does not claim human app tests.
The machine's Zhuyin input source initially emitted non-Latin key codes; selecting
the available English source allowed native shortcuts to exercise normal routing.
No platform-specific character mapping was added.

## Root cause and implementation

Before: `CodeEditor.clipboard` was a private string; C/X assigned it and V inserted
it. Neither copy nor paste touched the operating system clipboard.
After: existing pygame-ce 2.5.8 / SDL 2.32.10 `pygame.scrap.put_text` and `get_text`
are the sole clipboard boundary. No editor fallback is retained, so stale local
contents cannot override empty or valid OS data. Clipboard errors become explicit
editor log messages, retain selection and document, and prevent failed cut from
deleting text. Empty clipboard and copy/cut without selection are no-ops.

The modern text APIs require the application's existing SDL display lifecycle;
no legacy `scrap.init` or per-operation initialization/cleanup is required.
Reference: https://pyga.me/docs/ref/scrap.html .
Both Cmd and Ctrl shortcut paths remain shared. All paste uses the existing
`insert` operation and undo history. Existing editor only offers undo, not redo;
this change preserves that behavior.

Unicode strings pass directly to SDL. Clipboard CRLF and CR become LF before
insertion; order, blank lines, indentation and punctuation remain intact. Opening
or editing a buffer does not write scripts until explicit Save. Clipboard Unicode
acceptance is separate from unverified IME composition and glyph coverage.

## Automated validation

Added `tests/test_clipboard.py`: 26 cases covering Cmd/Ctrl, Unicode, multiline,
line endings, single/multiline selection replacement, cursor, undo, disk bytes,
copy/cut, clipboard errors, empty clipboard and focus/error routing. Updated the
existing copy test to mock the OS write boundary. Unit tests require no desktop
clipboard. Focused font/editor/clipboard: **52 passed in 0.69s**.
Previous implementation baseline: **656 collected, 656 passed, 0 failed, 0 skipped in
938.08s (0:15:38)**; raw transcript `docs/rc3-pytest.txt` (removed reproducible output). This includes the
latest font fallback and all clipboard tests.

## Native and packaged validation

`tools/native_clipboard_acceptance.py` sends native Cocoa NSEvents and invokes
external `pbcopy`/`pbpaste`; it never injects editor text or TEXTINPUT. Source and
LaunchServices-launched frozen app passed ordinary native typing and external paste/copy/cut, multiline
Python, Unicode, CRLF/CR/LF, undo, gameplay position isolation, Save/F5 execution,
syntax error and editor repair/reload. Evidence:
`docs/rc3-source-clipboard.json` (removed reproducible output), `docs/rc3-packaged-clipboard.json` (removed reproducible output).
Source title → Continue → F4 → native ordinary typing → system clipboard →
Save/Run/error repair also passed: `docs/rc3-continue-clipboard.json` (removed reproducible output).
Final RC3 frozen title → Continue → F4 acceptance also passed; see finalization below.

Rebuilt artifact: `dist/Scriptfall-macOS-0.1.0-rc3/Scriptfall.app`.
Builder used clean PyInstaller output from current source. Packaged font and
editor source files match current source byte-for-byte. This includes the latest
Arial/UI and Menlo/code fallback and earlier RC2 SDL TEXTINPUT fix. Font tests
cover absent preferred families, catalog fallback, unreadable fonts and rejection
of proportional code fonts. No system font files were bundled.

Clean-install acceptance passed: `docs/rc3-packaged-clean-install.json` (removed reproducible output) records
fresh title/new character, normal campaign completion, 16 owned items, relaunch
and unchanged persistent rows (126.01s). `docs/rc3-clean-clipboard.json` (removed reproducible output) adds
starter-template verification, fresh-character native ordinary typing, external
clipboard editing, Save/Run/error repair and saved-script bytes on a fresh
Continue process. Packaged Continue uses the documented `--play` shortcut,
not title-screen clicks.
Upgrade acceptance passed (`docs/rc3-upgrade.json` (removed reproducible output)): schema-5 logical snapshot,
settings, legacy database and custom CRLF script preserved.
Three character scripts plus legacy `player.py` remained byte-for-byte unchanged
across frozen title, Continue, and explicitly opened editor launches (`docs/rc3-script-preservation.json` (removed reproducible output)).

## Release decision and remaining work

**Human RC3 clipboard re-test passed**, reported on 2026-09-28 in the actual
packaged macOS application. TextEdit and a second external editor paste,
multiline Python, indentation/punctuation, editing pasted code, Save / Run /
Reload, external copy/cut, undo after cut/paste, and Unicode all passed.
The second editor's name was not supplied. See `docs/history/rc3-human-retest.md`.
Final RC3 rebuild and regression evidence is recorded below. No gameplay or
clipboard architecture changes were made during finalization.

Stable public-release Blockers remain project-license selection and LGPL
corresponding-source/relinking delivery review. Native Windows execution, full
CJK IME and native 3× scaling remain unverified. No stable release work performed.

## Gate ledger

| Requirement | Result |
| --- | --- |
| External → Scriptfall | Pass: automation and human TextEdit/second editor |
| Scriptfall → external | Pass: automation and human external application |
| Cut | Pass, OS contents and undo checked |
| Multiline Python | Pass |
| Unicode clipboard | Pass |
| CRLF/LF | Pass; standalone CR also checked |
| Undo after paste | Pass |
| Gameplay focus isolation | Pass, native position and unit command routing |
| Packaged clipboard | Pass in training and fresh character via LaunchServices |
| Latest font fallback packaged | Pass, byte comparison and focused font tests |
| Previous complete pytest | Pass: 656/656, 938.08s; final RC3 baseline below |
| Clean install | Pass |
| Existing scripts survive upgrade/open editor | Pass |
| No known Blocker/High editor regressions | None observed; human re-test passed |

## Reproducible commands

From the checkout, using the locked environment:

```sh
.venv/bin/python -m pytest tests/test_clipboard.py tests/test_font_fallback.py tests/test_programming_ui.py -q
.venv/bin/python -m pytest -ra > docs/rc3-final-pytest.txt 2>&1
PYINSTALLER_CONFIG_DIR=/private/tmp/scriptfall-rc3-pyinstaller .venv/bin/python tools/build_release.py --platform macos
.venv/bin/python tools/native_clipboard_clean_install.py --bundle dist/Scriptfall-macOS-0.1.0-rc3/Scriptfall.app --output docs/rc3-final-clean-clipboard.json
.venv/bin/python tools/packaged_smoke.py --executable dist/Scriptfall-macOS-0.1.0-rc3/Scriptfall.app/Contents/MacOS/Scriptfall --output docs/rc3-final-packaged-clean-install.json
.venv/bin/python tools/release_upgrade.py --executable dist/Scriptfall-macOS-0.1.0-rc3/Scriptfall.app/Contents/MacOS/Scriptfall --output docs/rc3-final-upgrade.json
.venv/bin/python tools/script_preservation_smoke.py --executable dist/Scriptfall-macOS-0.1.0-rc3/Scriptfall.app/Contents/MacOS/Scriptfall --output docs/rc3-final-script-preservation.json
.venv/bin/python tools/review_notice_artifact.py --bundle dist/Scriptfall-macOS-0.1.0-rc3/Scriptfall.app --output docs/rc3-final-notice-review.json
git diff --check
```

The standalone controller is copied to an isolated script path, then launched
with `--training --auto --script <copy> --frames 65 --no-audio` and environment
`SCRIPTFALL_NATIVE_HELPER=<absolute tools/native_editor_acceptance.py>`.
Use `SCRIPTFALL_CLIPBOARD_REPRODUCE=1` only on the unfixed editor; its source
reproduction report is retained. Native automation assumes a Latin shortcut
input source and requires GUI access. No human physical-keyboard/IME claim is made.

## Final RC3 baseline (2026-09-28)

Authoritative application version **0.1.0-rc3**; scripting API **1.0**; save schema
**5**. Human packaged clipboard re-test **passed** for every requested scenario
(see `docs/history/rc3-human-retest.md`). No gameplay, clipboard architecture, dependency,
stable v0.1.0 or v0.2 changes were made during finalization.

- Version/package regressions: **24 passed in 0.64s**, `docs/rc3-version-package-pytest.txt` (removed reproducible output).
- Final complete pytest: **656 collected, 656 passed, 0 failed, 0 skipped in
  945.00s (0:15:45)**, `docs/rc3-final-pytest.txt` (removed reproducible output).
- Frozen Cocoa clipboard: passed native ordinary typing, external paste/copy/cut,
  multiline Python, Unicode and line endings, undo, focus isolation, Save/Run and
  syntax repair: `docs/rc3-final-packaged-clipboard.json` (removed reproducible output).
- LaunchServices fresh title/new character/starter → clipboard editing → saved
  script → fresh-process Continue: passed, `docs/rc3-final-clean-clipboard.json` (removed reproducible output).
- Native frozen title → Continue → F4 → clipboard/editor: passed without `--play`,
  `docs/rc3-final-title-continue-clipboard.json` (removed reproducible output).
- Packaged native editor: passed punctuation, Shift/Caps flags, tabs, editing keys,
  committed Unicode, gameplay focus isolation and Save/Reload/error repair:
  `docs/rc3-final-packaged-editor.json` (removed reproducible output) and screenshot.
- Clean install/campaign/relaunch/Continue: passed in **120.79s**, 17 owned items,
  unchanged persistent rows, `docs/rc3-final-packaged-clean-install.json` (removed reproducible output).
- Populated schema-5 upgrade: logical state/settings, legacy database and custom
  CRLF script byte preservation passed, `docs/rc3-final-upgrade.json` (removed reproducible output).
- Three existing character scripts and one legacy script remained byte-for-byte
  unchanged across frozen title, Continue and editor launches; SHA-256 evidence:
  `docs/rc3-final-script-preservation.json` (removed reproducible output). All acceptance data was isolated from
  real player saves and scripts.
- Runtime and build metadata both report **0.1.0-rc3**. Packaged version/editor/font
  source and bundled release documents match the checkout. Evidence:
  `docs/rc3-final-artifact-inclusion.json` (removed reproducible output), artifact `build-metadata.json`.
- Final notice inventory: `docs/rc3-final-notice-review.json`; this does not clear
  project licensing or LGPL corresponding-source/relinking review.

Artifact: `dist/Scriptfall-macOS-0.1.0-rc3/Scriptfall.app` (native macOS arm64,
ad-hoc signed, not notarized). No Windows executable was built or run; native
Windows execution remains a follow-up. Full CJK IME and native 3× scaling remain
documented follow-ups. Project license and LGPL delivery review block **public
stable distribution**, not the internal RC3 candidate.

Build used `PYINSTALLER_CONFIG_DIR=/private/tmp/scriptfall-rc3-pyinstaller` because
the default cache was outside the writable sandbox. Initial sandboxed Cocoa
launch aborted; subsequent macOS crash-window restoration prompted before the
title screen. Process sampling identified the modal. A temporary
`ApplePersistenceIgnoreState` preference enabled acceptance, then was removed.
Normal LaunchServices clean launch passed afterward with the temporary preference
absent: `docs/rc3-final-normal-launch.json` (removed reproducible output). No application workaround was added.

**Release decision: internal v0.1.0-rc3 is ready to commit/tag.** All requested
RC3 gates passed. No commit or tag was created during finalization. Public stable
v0.1.0 remains blocked by project license and LGPL source/relinking review.
