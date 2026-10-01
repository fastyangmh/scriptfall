# Historical macOS editor input investigations

These are v0.1 findings, not fresh acceptance claims. Full RC2/RC3 milestone
reports and generated outputs remain in Git history; stable results are recorded
under `docs/releases/v0.1.0/`. Native reproduction tools remain in `tools/`.

## Title → Continue → F4 typing failure

The title host stopped SDL text input in its `finally` block, but the game editor
did not restart it. Real Cocoa input produced KEYDOWN/KEYUP without TEXTINPUT.
Direct training launches could hide the defect. `ProgrammingUI.sync_text_input`
now owns the text-input lifecycle across focus, suspension and resizing. Characters
come from committed TEXTINPUT; editing/navigation/shortcuts come from KEYDOWN.
Reasserting input every unchanged frame would disrupt composition.

Game keys must be consumed while coding; Ctrl+Alt committed text must remain
available, and the console backtick must not intercept editor text. CJK comments
are preserved, but those investigations did not certify IME composition or CJK
glyph fallback. Native physical-keyboard human acceptance is separate from posted
Cocoa event automation.

## External clipboard failure

The original editor's private clipboard string supported internal copy/paste
but could not read an external editor. The shared boundary now uses pygame-ce
`pygame.scrap.put_text/get_text` with the existing display lifecycle. It preserves
selection and text on clipboard errors, does not delete text on failed cut, and
normalizes CRLF/CR on insertion through the normal undo path. Empty clipboard and
copy/cut without selection are no-ops; editing does not save until explicit Save.

Zhuyin initially emitted non-Latin shortcut key codes. Selecting English allowed
the native harness to exercise ordinary routing; no key-to-character mapping was
added to production. TextEdit automation was rejected by macOS at that stage, so
it was not represented as a human test. The later
[human clipboard retest](rc3-human-retest.md) records actual packaged-app findings.
The reversible input-source setup remains in `macos-acceptance-latin-input.py`.

## Font/readability findings

Generic 11-pixel Courier and the old small FreeSansBold UI made punctuation and
`0/O`, `1/l/I` difficult to distinguish. Installed Menlo at 12 logical pixels is
the code role; installed Arial is the UI role, with smaller dense rows. An initial
Arial size overlapped inventory rows and was corrected after native inspection.
Monospace selection checks glyph advances rather than silently using proportional
fallback. No system font is redistributed; the unused pygame FreeSansBold resource
is excluded by the packaging hook. `font_audit.py` reproduces glyph/advance facts.
