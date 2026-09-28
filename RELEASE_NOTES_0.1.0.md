# Scriptfall 0.1.0 release candidate

Play an offline action RPG manually, or write Python that controls your character
through the same movement, combat and item rules. Edit and run your strategy in
the game, inspect errors and browse the API without restarting.

- Warrior, Ranger and Mage, each with four skills and progression to level 20.
- Two procedural dungeon themes, seven tiers, bosses and finite Abyss Trials 1–10.
- Generated loot, nine equipment slots, Legendary powers and factual build comparisons.
- Town salvage, materials, deterministic affix rerolls and Legendary extraction/application.
- Multiple named characters, separate Python strategies, persistent builds and settings.
- Title/pause menus, controls, optional Python introduction and local diagnostics.
- Standalone native build tooling; player data remains outside installed applications.

The visuals and synthesized audio are placeholders. Balance and ergonomics need
human feedback. Saves resume in town rather than the middle of a dungeon. A forced
OS kill may lose changes since the latest autosave. Unsaved editor buffers require
Ctrl+S. Local Python is trusted code with responsiveness limits, not a security
sandbox. Script errors are shown in the editor; host failures have local logs.

No accounts, internet connection, telemetry, cloud saves or automatic updater.
Updates are manual: replace the application and retain its user-data directory.
Unsigned/ad-hoc macOS builds may require approval in macOS Privacy & Security.
Windows packaging configuration exists, but native Windows execution remains
unverified. That is a platform acceptance follow-up; a Windows release needs its
own native validation. Project license decision remains required before public
distribution, together with completion of bundled third-party notice review.

## Release stabilization candidate

- Fixed normal editor typing after leaving the title screen by restoring SDL
  text input when the editor owns focus.
- Added macOS Command editor shortcuts and preserved Python punctuation/input
  ownership; gameplay controls remain suppressed while editing.
- Improved UI and programming font roles and code/console line spacing using
  installed system fonts. No system font files are bundled.
- Added runtime and native component notice texts; public distribution still
  requires project licensing and LGPL source/relinking review.
- Recorded additional classes, skills, build diversity and a separate editor
  window as v0.2 proposals without implementing them.
