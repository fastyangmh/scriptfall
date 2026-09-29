# v0.2 Phase 3 — Detached Programming Window

> Historical detached-window implementation and acceptance record; v0.2.0 is complete. Counts and validation results below describe that stage; see [current builds](../../gameplay/BUILDS.md) and [stable validation](../../releases/v0.2.0/RELEASE_REPORT.md) for the present baseline.

Development version: **0.2.0.dev0**. Save schema: **6**. Public scripting API: **1.0**.
**Phase 3 completion criteria are satisfied. Phase 4 has not started.**

Scope is programming UX only. No gameplay content, economy features, equipment
sets, enhancement, cap increases, classes, monsters or dungeon themes were added.

## 1. Window architecture chosen

One application process owns one authoritative simulation, one scripting runtime,
one game window and one lazy programming window. Both windows use the existing
application/domain state. The programming controller receives the current runtime
and simulation from the game loop; it never ticks or duplicates either.

The main 480×270 canvas, viewport, camera, HUD and inverse pointer transform remain
unchanged. At default 2× scale, the game stays 960×540 when programming opens.
Editor, Console, API and Events tabs occupy the separate native window.

## 2. pygame/SDL approach

Validated stack: **pygame-ce 2.5.8 / SDL 2.32.10 / Python 3.13.2**, native Cocoa.
The public `pygame.Window` API creates a resizable secondary SDL window, with its
own `get_surface()` and `flip()` software-rendering path on the existing main thread.
No renderer thread, second Python process, sockets, browser, Electron or Tkinter
is introduced. pygame-ce documents native multi-window surfaces and window-specific
close events in its [Window reference](https://pyga.me/docs/ref/window.html).

The existing title/recovery/game display host retains `pygame.display`. A narrowly
scoped `Window.from_display_module()` bridge supplies primary-window identity,
position and focus. This deprecated bridge is contained in `refresh_main()`;
secondary rendering uses the public surface API. This avoids rewriting the release
host while preserving its existing resource/fullscreen/settings behavior.

If native secondary-window initialization fails, a visible game-log explanation
accompanies the existing embedded editor. The same editor object and buffer survive
fallback. The fallback keeps the previous expanded canvas behavior; the default
supported graphical UX is detached.

## 3. Event routing

`ui/programming_window.py` routes SDL events before gameplay, pause-menu, settings,
forge and build handlers. Native events carry a `Window`; identity is compared by
SDL window ID. Keys, committed/composing text, pointer buttons/motion and wheel
input addressed to programming never reach gameplay. Input addressed to other or
unfocused windows is consumed. Untagged synthetic input belongs to the game window,
with the same focus guard; tests explicitly tag programming events.

Secondary move/resize events invalidate its presentation; the surface is reacquired
for rendering. Main-window resize and display changes retain the existing transform.
Close and application Quit events are distinguished explicitly.

## 4. Focus model

WINDOWFOCUSGAINED/LOST maintain the current focused window ID. All programming tabs
consume programming input, including keys they do not otherwise use. Held-key
movement additionally requires main-window focus, so WASD/arrows cannot leak into
simulation while coding or while the application is inactive.

F4 opens programming when hidden and focuses it when already open. Only minimized
windows are restored; focus/hide/reopen preserve maximized geometry. Clicking/focusing
the game restores gameplay controls. Escape in programming hides it; Escape in the
game retains the normal explicit pause menu. Opening or focusing programming does
not automatically pause simulation or Python.

## 5. Text-input lifecycle

The existing `ProgrammingUI.sync_text_input()` starts SDL text input only when the
Editor tab has programming-window focus. Changing tabs, losing focus, hiding or
shutting down programming stops it. Focus transitions reset synchronization so SDL
starts input for the currently focused window. Embedded fallback retains modal
suspension. Native acceptance types ordinary text and punctuation through Cocoa
NSEvents, with no synthetic TEXTINPUT injection.

## 6. Clipboard result

**Passed in source and frozen apps for all five classes.** Command+A/C/X/V/Z and
Command+Shift+Z use the existing editor handlers and SDL system clipboard support.
External `/usr/bin/pbcopy` and `/usr/bin/pbpaste` verify multiline Unicode paste,
line-ending normalization, copy, cut, undo and redo through normal event routing.
Ctrl variants remain covered by existing clipboard/shortcut tests. Clipboard is
shared with external applications; it is not an editor-local replacement.

## 7. Editor state model

The existing `CodeEditor` owns text, disk revision, dirty state, cursor, anchor,
scrolling and bounded history. Hiding retains that exact object, its SDL window and
all controller state. Reopening does not replace the editor or scripting runtime.
Undo remains bounded at 100 edits; redo now supports Command/Ctrl+Shift+Z and
Command/Ctrl+Y. New edits invalidate redo history.

Save retains conflict detection and atomic sibling-file replacement. F5 reads the
saved file, preserving the existing dirty-buffer warning. Clean buffers refresh
external revisions on reopening; dirty buffers remain intact. Native acceptance
repairs a SyntaxError with edit → Save → Run while gameplay continues rendering.
Templates/examples and the API catalog reuse existing models. Console output
retains runtime limits (8192 characters per execution), bounded game logs and
bounded structured events. Full traceback and a debug error summary remain visible.

## 8. Close and quit semantics

- Programming close button or programming Escape: hide UI; retain unsaved editor
  state and Running/Paused/Error/Stopped runtime state; game continues.
- Main-window close or application Quit: stop the shared runtime, remember layout,
  save through the existing application lifecycle, destroy programming and quit SDL.
- F7/F8 remain explicit simulation pause/exact-step controls. F6/F9 in programming
  remain shared script pause/resume/stop controls.

Application shutdown does not silently write unsaved code. Save code explicitly
before quitting. Native tests close real NSWindows and verify process exit and
committed schema-6 settings; no orphan process/window remains.

## 9. Fullscreen behavior

The main game retains its fullscreen mode; programming stays independently windowed.
It may take focus from fullscreen gameplay. Normal OS window/desktop behavior is
used, without a custom fullscreen monitor policy.

The real-host Cocoa fullscreen audit (generated evidence removed; see reproduction commands) passed:
1352×848 game surface, 960×640 programming window, independent focus switches,
continued simulation ticks, hide/reopen and clean main-window shutdown. Fullscreen
was additionally audited directly against the installed pygame/SDL APIs.

## 10. Multi-monitor behavior

OS movement permits placing programming on another monitor. SDL usable display
rectangles include monitor origins, including negative coordinates. Saved placement
is used only when the client area and title-bar margin fit a current display;
otherwise placement falls back visibly. Side-by-side placement is preferred when
space is available; otherwise programming uses a visible default.

Only one physical display was available. Negative-origin and disconnected/off-screen
monitor cases pass automated geometry tests, but physical two-monitor movement is
not claimed. A desktop smaller than both windows together necessarily requires
player window movement/resizing or a second display to see both simultaneously.
No main-window rendering area is removed or covered by an embedded coding panel.

## 11. Persistence and preferences

Existing settings JSON rows store open state, programming width/height, position
and selected tab. Existing editor/console visibility preferences are reused as
programming-open preferences. Size/type/tab validation lives with other immutable
Preferences validation. Geometry is captured on tab/open/close/shutdown rather than
writing SQLite on every drag event. Unavailable native display-bound APIs use OS
default placement instead of trusting saved coordinates.

Schema remains **6**; no migration was added. Current saves, five-class builds,
manual/Python command parity and deterministic campaigns remain covered by the full
regression suite. Headless domain/runtime imports and deterministic runners still
initialize no pygame window, display or audio.

## 12. Performance measurements

Native performance facts (generated evidence removed; see reproduction commands) compare 300 frames per
mode, excluding 30 warmup frames, in the same original training room with Python
stopped. These measurements exclude keyboard/clipboard acceptance-harness overhead.

| Measurement | Programming closed | Idle Editor open |
| --- | ---: | ---: |
| Mean game frame interval | 16.927 ms | 16.985 ms |
| Frame interval p95 | 17.114 ms | 17.271 ms |
| Mean game rendering | 0.329 ms | 0.323 ms |
| Mean programming work per game frame | 0.001 ms | 0.212 ms |
| Mean actual programming repaint | — | 0.853 ms |
| Programming repaint p95 | — | 0.906 ms |

Secondary presentation refreshes at approximately 15 Hz for live tick/log data,
with immediate invalidation after input/resize. The main loop retains its 60 Hz
cap. The measured idle editor caused no significant frame-time degradation.
These are local Apple Silicon measurements, not a guarantee under arbitrary
large scripts, maximal tracebacks or other hardware.

## 13. Packaged-app result

**Passed for Warrior, Ranger, Mage, Rogue and Martial Artist.** Built and verified
an isolated ad-hoc-signed PyInstaller macOS candidate:

`dist/Scriptfall-macOS-phase3/Scriptfall.app`

Build command (temporary cache avoids modifying the user's global PyInstaller cache):

```sh
PYINSTALLER_CONFIG_DIR=/private/tmp/scriptfall-phase3-pyinstaller \
  .venv/bin/python tools/build_release.py --platform macos \
  --output-dir dist/Scriptfall-macOS-phase3
codesign --verify --deep --strict dist/Scriptfall-macOS-phase3/Scriptfall.app
```

The installed editable distribution's stale 0.1.0 metadata was refreshed to the
existing 0.2.0.dev0 version before building. No project version bump was made.
Bundled README/SCRIPTING resources contain the new controls.

Each frozen acceptance runs from a temporary foreign working directory with
checkout PYTHONPATH/VIRTUAL_ENV removed. Normal character creation precedes an
actual Continue-screen selection using native Quartz Return addressed to the
process. The trusted temporary strategy then drives the real host event router;
production contains no test hooks. Two native windows, focus, text, clipboard,
Save/Reload, syntax repair, runtime retention, real system Command+Tab, subsequent
typing, independent movement/resize, persistence and main-window quit all pass.

## 14. Exact test count

Untouched baseline: **914 passed**, no failures or skips, **657.32 seconds**.
Baseline commands/file coverage (generated evidence removed; see reproduction commands).

Full suite: **931 passed**, no failures or skips, **663.04 seconds**.
Four independent pytest processes cover every test file once, with separate
basetemps/caches: **260 + 129 + 164 + 378 = 931**.
Full commands/file coverage (generated evidence removed; see reproduction commands).

Seventeen new cases cover native window creation, close/reopen retention, minimized/maximized geometry, runtime
retention, focus/input isolation, held-key suppression, text lifecycle, tabs,
resize/viewport integrity, fallback, quit, settings, validation and off-screen
placement. Existing host tests now use window-tagged editor events and the new F4
focus policy. Clipboard/headless/deterministic coverage remains intact.
An additional 145-test focused pass (generated evidence removed; see reproduction commands) validates the
final controls/help, editor, clipboard, release and presentation behavior.

## 15. Native Cocoa result

**Passed for all five classes**, including actual Continue selection, F4 native
window creation, typing, external clipboard, Save/Run, game movement/manual dummy
combat, refocus/input isolation, hide/reopen with unsaved state, runtime retention,
syntax-error recovery, runtime pause/resume, exact simulation step, native resize/
move, system Command+Tab, typing after reactivation and real main-window close.

| Class | Source facts | Frozen facts |
| --- | --- | --- |
| Warrior | Source (generated evidence removed; see reproduction commands) | Frozen (generated evidence removed; see reproduction commands) |
| Ranger | Source (generated evidence removed; see reproduction commands) | Frozen (generated evidence removed; see reproduction commands) |
| Mage | Source (generated evidence removed; see reproduction commands) | Frozen (generated evidence removed; see reproduction commands) |
| Rogue | Source (generated evidence removed; see reproduction commands) | Frozen (generated evidence removed; see reproduction commands) |
| Martial Artist | Source (generated evidence removed; see reproduction commands) | Frozen (generated evidence removed; see reproduction commands) |

Representative unchanged game viewport (generated evidence removed; see reproduction commands),
Editor (generated evidence removed; see reproduction commands) and
Events (generated evidence removed; see reproduction commands) captures are included.
Each class has corresponding source/frozen captures.

Reproduction:

```sh
.venv/bin/python tools/programming_acceptance.py
.venv/bin/python tools/programming_acceptance.py --label packaged \
  --executable dist/Scriptfall-macOS-phase3/Scriptfall.app/Contents/MacOS/Scriptfall
.venv/bin/python tools/native_performance.py
.venv/bin/python tools/native_fullscreen.py
```

Native acceptance required desktop access; sandbox-only Cocoa cannot enumerate
this host's displays. The harness uses existing Quartz event-posting permission,
Cocoa NSEvents and isolated temporary saves/scripts. It does not prompt for new
OS permissions or touch real player saves/scripts.

## 16. Known limitations

- Native acceptance is automated, rather than a sustained physical-keyboard human
  playtest. IME composition remains unverified.
- One physical monitor was available; real movement between displays needs human
  acceptance on a multi-monitor setup.
- Native Windows/Linux behavior is not claimed. Ctrl-based editing and safe OS
  placement fallback are covered in unit tests.
- The primary display identity bridge is deprecated; a future release-host cleanup
  should migrate title/recovery/game to the public Window API together.
- Small desktops cannot physically fit both default windows without overlapping;
  OS placement and player resizing address that limitation.
- Unsaved editor state survives programming hide/reopen within a session, not
  application quit/Return to Title. Save explicitly before leaving the session.
- The candidate is a development, ad-hoc-signed app; notarization/distribution
  signing is outside this phase. Existing release limitations remain applicable.

## 17. Recommendation for Phase 4

Start with human playtesting of the detached editing/observation workflow, focus
switching, monitor placement and four-slot build readability. Remaining v0.2
content work should emphasize more skills/passives, Legendary synergies, deeper
builds and balance through the existing authoritative command paths and fixtures.
Keep economy, equipment sets/enhancement, cap increases, additional classes/themes
and large monster expansion outside that recommendation. **Phase 4 has not begun.**
