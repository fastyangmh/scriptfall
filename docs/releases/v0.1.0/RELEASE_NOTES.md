# Scriptfall 0.1.0 release notes

> Historical record: facts and results describe v0.1 release preparation, not the current development build. Generated acceptance outputs have been removed; reproduction tools and compliance evidence remain.

Stable version: **0.1.0**.
Project source: MIT License. LGPL third-party corresponding source is provided
separately in `Scriptfall-LGPL-Source-0.1.0.tar.gz`. Scripting API: **1.0**. Save schema: **5**.

## Platform

The intended v0.1.0 release is validated for **macOS on Apple Silicon**.
Windows is not supported in v0.1.0; future support requires native validation.

## Major features

- Programmable Python-controlled offline ARPG with shared manual/script action rules.
- Warrior, Ranger and Mage, four skills each, progression to level 20.
- In-game Python editor, API reference, errors, and external clipboard/editor workflow.
- Two procedural dungeon themes, seven normal tiers and finite Abyss Trials 1–10.
- Diablo-like generated loot and affixes, Legendary powers and build strategies.
- Crafting: salvage, materials, affix rerolls and Legendary extraction/application.
- Persistent named characters, independent Python scripts, builds and settings.
- Title/pause menus, controls, optional programming lessons and local diagnostics.

## Known limitations

- Python is trusted local code, not a hostile-code security sandbox.
- Visuals and synthesized audio are original placeholders.
- Active dungeons resume in town after restart; forced OS termination can lose
  changes since the latest autosave. Save editor buffers explicitly.
- Normal ASCII Python editing and Unicode clipboard text passed RC3 checks.
  Full CJK IME composition/candidate behavior remains unverified; preedit is not drawn.
- Default 2× and fullscreen passed prior macOS checks. Native 3× remains unverified
  because the test display clamps the requested window size.
- Windows is unsupported in v0.1.0.
- The macOS application is ad-hoc signed and not notarized. No valid signing
  identity is available on the preparation host. Direct downloads may be blocked
  by Gatekeeper; follow [Apple's per-app instructions](https://support.apple.com/en-us/102445)
  where local policy allows. Quarantined-download acceptance has not been tested.
- Practical library rebuild instructions and the marked libsndfile replacement
  evidence are provided in RELINKING.md and the separate LGPL source kit.

## Fonts and updates

UI fonts prefer Arial, then Segoe UI, Helvetica, DejaVu Sans and Liberation Sans;
code prefers Menlo, then Consolas, DejaVu Sans Mono, Liberation Mono and Courier New.
Other installed readable fonts are discovered; code fonts must have fixed advances.
No font binaries are redistributed. A host without a readable system monospace
font needs one installed.

Updates replace the application while retaining the external user-data directory.
No accounts, telemetry, internet requirement, cloud saves or automatic updater.
Detached editor, Rogue, Martial Artist, passive skills and deeper build systems
are future proposals, not v0.1.0 features.
