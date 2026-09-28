# MVP-10 release audit

The MVP-0–9 architecture separates simulation, scripting, presentation and SQLite
well enough to prepare a release without adding gameplay systems. This assessment
was written before implementation. The findings below describe that baseline,
not outstanding defects in the completed release host. Final results and current
release classification are recorded in MVP10_REPORT.md.

Pre-implementation findings:

- Default database (`saves/scriptfall.db`) and script (`scripts/player.py`) paths
  depend on the working directory and a writable checkout. The script is global.
- Launch opens/creates a Warrior immediately. There is no title, character selector,
  character naming, pause menu or first-run introduction.
- Save-load errors terminate through argparse. SQLite migrations are transactional,
  but existing real databases are not backed up before upgrades.
- Normal quit closes SQLite and pygame, but startup failures and host exceptions
  lack durable rotating logs and a graphical recovery path.
- Project metadata says 0.1.0, with no authoritative runtime version. Scripting API
  version 1.0 is already separate and should remain so.
- Sprites/audio use package-relative paths and setuptools package data. Templates
  and API browser are Python data, but educational scripts and Markdown docs are
  checkout files and must be explicitly included in release resources.
- pygame-ce and SQLAlchemy are runtime dependencies; pytest is development-only.
  There is no frozen application build configuration or dependency license bundle.
- Persistence already validates static IDs, rolls and ownership when loading the
  active character. Startup needs whole-database structural checks and selection
  must validate each character without accidentally writing damaged state.
- Presentation effects/events/audio and editor undo have existing bounds. Longer
  application/save/load campaigns are needed to check resource stability.
- Current smoke tools use isolated saves and Cocoa, but are automated accelerated
  checks. They do not establish human playtesting or Windows verification.
- Trial 10 generation has coverage; high-end actual combat measurements remain
  outstanding. No application LICENSE is present; none will be chosen implicitly.

Release approach: platformdirs for writable data; exclusive character script
creation; copy-then-validate legacy imports; one retained pre-upgrade SQLite
backup; title/pause UI surrounding the existing host; local rotating diagnostics;
PyInstaller onedir windowed native builds. No network or updater in runtime.
