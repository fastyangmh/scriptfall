# RC2 stabilization report — 2026-09-28

> Historical record: facts and results describe v0.1 release preparation, not the current development build. Generated acceptance outputs have been removed; reproduction tools and compliance evidence remain.

**The internal RC2 gate is satisfied.** Version advanced to **0.1.0-rc2** only
after the corrected-font full suite and RC1 candidate acceptance passed. Public
distribution remains blocked. API **1.0** and save schema **5** are
unchanged. No v0.2 gameplay content or separate editor window was implemented.

## Human feedback and severity

The first human playtest requested additional classes (Rogue, Martial Artist),
active/passive skills, deeper build diversity, clearer fonts, normal editor
character input, and a separate editor window. The prior preparation report's
statement that no human feedback had arrived is superseded by this report.

- **High usability defect:** normal typing failed after the normal title flow,
  preventing players from writing Python. Fixed and reproduced before changes.
- **Medium readability defect:** small/thin code punctuation and ambiguous UI
  glyphs. Font roles and dense-panel sizes were corrected and inspected natively.
- **Post-v0.1 feature/UX proposals:** additional classes, skills, build depth and
  detached editor. These are not missing existing systems or RC2 implementations.

## Native reproduction and root cause

Before changing code, `tools/native_editor_reproduce.py` drove the real Cocoa
application through title → Continue → F4 with isolated data. Native NSEvents
passed through Cocoa/SDL; the harness did not manufacture pygame TEXTINPUT.
The exact short requested snippet was attempted, together with lowercase,
uppercase, numbers, spaces, Python punctuation, parentheses/brackets/quotes,
colon/underscore/equals, Return, Backspace, Delete and left/right arrows.
Normal keys emitted KEYDOWN/KEYUP but no TEXTINPUT, while editing keys changed
the existing buffer. See `docs/rc2-native-reproduction.json` (removed reproducible output).

The editor already used TEXTINPUT for characters and KEYDOWN for editing. The
title host's `finally` called `pygame.key.stop_text_input()`, and the game editor
never restarted it. Direct training launches could therefore mask the defect.
An isolated native SDL probe also showed text events absent when stopped and
present when started. The original title/Continue/F4 path now produces text
and inserts characters: `docs/rc2-native-continue-fixed.json` (removed reproducible output).

## Exact editor fix and file safety

`ProgrammingUI.sync_text_input()` explicitly starts/stops SDL text entry as
editor focus changes, suspends it for pause/settings/forge, and reasserts it after
editor window resizing. Repeated unchanged frames do not restart composition.
The MVP-8 logical focus architecture and held-key gameplay suppression remain.
TEXTINPUT inserts committed text; KEYDOWN handles editing/navigation/shortcuts.
There is no key-to-character map or KEYDOWN character insertion to duplicate text.

Command and Ctrl shortcuts select/copy/cut/paste/undo/save in the existing editor;
hints advertise Ctrl/Cmd on macOS-compatible paths.
Ctrl+Alt is allowed for committed text rather than treated as a Ctrl shortcut.
The backtick console toggle no longer intercepts a key while the editor owns
focus. Gameplay letters/hotkeys are consumed while editing and resume after
focus release. Conflict-safe sibling-temporary/atomic-replace saving was kept.
No upgrade operation resets legacy or character-specific custom scripts.

## Font audit and final strategy

The old game/menu font was pygame's small FreeSansBold default. The code font
was generic `monospace`, resolving to Courier at 11 pixels on this host. The
before/after glyph audit covers `0/O`, `1/l/I`, quotes, colon/semicolon,
comma/period, parentheses/brackets/braces, underscore, minus, equals, numerals
and upper/lowercase. See `docs/rc2-font-audit.png` (removed reproducible output) and its JSON metrics.

- Game/HUD/inventory: installed Arial, 12 logical pixels; dense item detail rows
  use 10. Menus/recovery use 14. Visible ink is constrained to existing row sizes.
- Editor/console/API/tracebacks: installed Menlo, 12 logical pixels, fixed advance,
  slashed zero and distinct I/l/1. Editor click/selection/cursor/scroll and console/
  API/traceback spacing follow the font line height.
- Windows candidates: Arial/Consolas; Linux alternatives: DejaVu/Liberation.
  These paths were not claimed as native Windows/Linux acceptance.
- Monospace selection checks actual glyph advances and reports a missing system
  monospace font instead of silently substituting pygame's proportional default.

The first Arial sizing attempt visibly overlapped dense inventory/stat rows.
The native audit caught it; smaller UI/detail roles corrected it before the final
candidate. Corrected inventory/comparison, equipped powers, stats, settings,
HUD, editor and console were inspected in a native mage campaign run that also
completed its dungeon/boss. Evidence: `docs/rc2-native-presentation.json` (removed reproducible output),
`docs/rc2-inventory-font.png` (removed reproducible output), `docs/rc2-stats-font.png` (removed reproducible output), `docs/rc2-settings-font.png` (removed reproducible output).
The editor/API/error surfaces share the tested code-font role.

Default 2× window and fullscreen acceptance passed. Requested 3× window was
resized by macOS to 1920×820 on this display, yielding effective integer 2×;
this is larger-window evidence, not a claim of true 3× rendering. Integer
nearest-neighbor scaling/letterboxing is retained. CJK comments are preserved
and do not crash on committed Unicode events; full IME composition and CJK
glyph fallback were not certified. SDL TEXTEDITING preedit text is not drawn by
the current editor. No detached/second OS window was added.

## Runtime, native and font notices

No system font file is copied or redistributed. A custom pygame PyInstaller
hook excludes the unused FreeSansBold resource. The actual bundle contains no
TTF/TTC/OTF fonts, so no new bundled-font license is introduced.

The candidate includes the installed CPython 3.13.2 license, pygame-ce 2.5.8
LGPL/copyright notices, exact installed runtime-package/bootloader notices and
license texts for all mapped pygame native families. The review covers 28
actual dylib names. Complete FreeType, HarfBuzz, Brotli, SDL/image/mixer/ttf,
FLAC, FluidSynth, libjpeg-turbo/IJG, mpg123, Ogg/Vorbis, Opus/opusfile, PNG, TIFF,
WavPack, WebP/sharpyuv, libxmp and zlib-ng texts accompany the bundle. IJG and
FreeType acknowledgment text is included. Development-only build-helper notices
are excluded rather than presented as redistributed runtime components.

The standalone CPython runtime also statically embeds dependencies invisible to
a dylib-only inventory. The matching 20250317 aarch64 full archive's PYTHON.json
identified bzip2, libffi, mpdecimal, Expat, liblzma, SQLite, OpenSSL 3, Tcl/Tk and
UUID; their texts are bundled. Archive and installed libpython machine-code
sections match; whole-file hashes differ and are not claimed equal. Compiled
CPython-core notices including mimalloc, HACL, SipHash and dtoa were recovered
from the exact CPython source/documentation. System-only/unused archive licenses
were excluded. See `docs/rc2-python-native-notices.json`.

The builder cleans stale notice output, copies these checked-in texts, locates
the runtime license at `lib/python3.13/LICENSE.txt`, and packages them. The
actual artifact audit verifies source/bundle notice byte equality, font absence,
native mapping, hashes and deep/strict signing: `docs/rc2-notice-review.json`.
Provenance and precise review limits are in the bundled licenses README.
`THIRD_PARTY_LICENSES.md`, `CREDITS.md` and release notes were updated.

This closes identified text-collection gaps for mapped components. It does not
assert that all distribution obligations have been legally cleared. Public
release still needs project license selection and LGPL corresponding-source/
relinking delivery review. No unsupported legal clearance or written source
offer is made. Windows needs its own actual-component notice review.

## Automated regression coverage

Nine new parametrized cases cover committed lowercase/uppercase/digits/Python
punctuation/Unicode, selection replacement, Ctrl/Command shortcuts and undo,
SDL text lifecycle/focus/suspension, gameplay suppression, backtick preservation,
Command save, fixed advances/distinct glyphs and editor/UI row fit. Existing
coverage exercises multiline insertion, Return/autoindent/Tab, Backspace/Delete,
selection, arrows/Home/End/PageUp/PageDown, real host Save/Run, conflict-safe
atomic writes, character isolation and external-edit protection.

- Initial full pass after typing/code-font changes: **625 passed in 951.99s**.
- Final editor/presentation/release/item focused run: **139 passed in 1.92s**.
- Authoritative full run after dense UI corrections: **626 passed in 936.40s**,
  no failures or skips;
  `docs/rc2-release-gate-pytest.txt` (removed reproducible output) is the final evidence.

## Native and packaged acceptance

`tools/native_editor_acceptance.py` dispatches native Cocoa key/committed-character
events to SDL, opens F4, replaces text using Command+A, types all requested
Python characters and the exact full acceptance snippet, tests Shift/Caps native
modifier flags and Tab indentation, exercises arrows/Backspace/Delete, saves,
Run/Reloads, observes active executions and actual gameplay pursuit, introduces
and reports a SyntaxError, repairs it through normal character input, and reloads.
It edits only an isolated explicit test-controller script. The production runtime
and command processing are not replaced. Text routing within the typing helper
uses the normal ProgrammingUI handler; focused/real-host tests additionally
exercise the main event router and held-key focus suppression.

Source Cocoa acceptance passed (`docs/rc2-native-editor.json` (removed reproducible output)). The actual versioned
**0.1.0-rc2 Scriptfall.app** passed (`docs/rc2-packaged-editor.json` (removed reproducible output)), with screenshots. Native
modifier flags are acceptance-harness evidence, not physical keyboard/keyboard
layout testing. Ctrl paths also passed lower-level tests. Full CJK IME composition
remains untested; committed Unicode input succeeded without a crash.

Clean-install frozen title/create/campaign/Continue acceptance passed from a
foreign directory without checkout environment, completing a dungeon and
preserving owned items and persistent rows (`docs/rc2-packaged-clean-install.json` (removed reproducible output)).
Populated frozen upgrade preserved settings/equipment/materials/library/history,
legacy DB bytes and CRLF custom script bytes (`docs/rc2-upgrade.json` (removed reproducible output)). Three
character-specific Unicode/CRLF scripts plus legacy player.py survived separate
frozen title/play launches byte for byte (`docs/rc2-script-preservation.json` (removed reproducible output)).
All frozen checks above were repeated on the versioned RC2 artifact. Fullscreen
and requested-larger-window typing also passed in that frozen RC2 build. The
actual bundle, metadata and deep/strict signing were checked after the version
bump. No personal save/script was used or overwritten.

## Deferred v0.2 requests

ROADMAP.md records Rogue, Martial Artist/additional classes, active and passive
skill expansion, greater build breadth/depth through class/item/power/synergy
interactions, and detached editor UX. Equipment, affixes, Legendary powers and
build scripts already exist. Separate-window work affects pygame window lifecycle,
renderer ownership, focus/fullscreen, macOS/Windows behavior, packaging and
editor/game coordination and is deliberately outside RC2. No implementation
architecture or gameplay system expansion was started.

## Project licensing, blockers and gate

The application license remains unselected. Public distribution is blocked by
that decision and LGPL source/relinking delivery review. Internal validation is
not public-distribution approval. Native Windows remains unverified. Other
existing limitations include ad-hoc macOS signing, trusted local Python and
unsaved editor buffers; no new Blocker/High runtime regression is known after
the fixes and native checks.

All 12 internal gate checks passed before the version bump; see
`docs/rc2-gate.json` (removed reproducible output). The version/README/release-version assertion were then
advanced to RC2. Post-version editor/presentation/release/item checks passed **139 tests in
4.13s** (`docs/rc2-post-version-pytest.txt` (removed reproducible output)), and packaged editor, clean-install,
upgrade, script-preservation and notice/signing checks passed again on RC2.
Artifact: `dist/Scriptfall-macOS-0.1.0-rc2/Scriptfall.app`.
No tag, commit, stable release or public distribution was made. API/schema changes are unnecessary and remain at 1.0/5.
