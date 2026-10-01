# Detached Programming Window design findings

The v0.2 investigation validated pygame-ce 2.5.8 / SDL 2.32.10 / CPython 3.13.2
on Cocoa. Full phase measurements remain in Git history; stable validation is in
[the v0.2 release report](../releases/v0.2.0/RELEASE_REPORT.md).

A single main-thread application owns the simulation, runtime and two software
surfaces. The public `pygame.Window` API provides the secondary surface. The
existing title/recovery/game host keeps `pygame.display`; its narrow
`Window.from_display_module()` bridge provides primary-window identity and focus,
avoiding a release-host rewrite. Rendering never duplicates or ticks simulation.
The 480×270 game canvas and inverse pointer transform remain unchanged.

SDL window identity is resolved before gameplay/modal handlers. Input for coding
or unfocused/foreign windows is consumed; held movement also requires game focus.
Text input starts only for the focused Editor tab and resets on focus transitions.
Hide/reopen preserves unsaved text, undo history, scroll and maximized geometry;
only minimized windows are restored. Application Quit and secondary Close differ.
Native secondary-window initialization failure retains the same editor/buffer in
an embedded fallback, with an explicit log explanation.

Fullscreen gameplay retains the OS policy; programming remains windowed and may
take focus. Saved placement must fit current usable display bounds and title-bar
margins, including negative monitor origins. Missing/disconnected/off-screen
placement falls back visibly. Geometry is persisted at tab/open/close/shutdown,
not on every drag event. Unavailable display-bound APIs use OS default placement.
Only one physical display was available: geometry cases were automated, and
physical two-monitor movement was not claimed. These limits remain distinct from
passing native focus, resizing, fullscreen and save-preference checks.

The implementation reused settings JSON at schema 6 without a migration. Current
schema and interfaces are documented in [architecture](../../ARCHITECTURE.md).
