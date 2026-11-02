# Scriptfall 1.0.0rc1

This is a release candidate for macOS Apple Silicon, using CPython 3.13.2.
Scripting API 1.0 and save schema 16 remain unchanged. Existing characters and
scripts retain their data; journey progress is derived from earned run history.

- Seven journey chapters connect normal tiers 1–10, Abyss Trials 1–15, level 40
  and an ending, with a paused journal, next objective and Python observations.
- Encounter briefing explains regions, visible enemy roles, boss state and optional
  objectives. Manual expedition onboarding and remapped key guidance are clearer.
- Information layout uses a bounded cache. Script time-limit diagnostics include
  CPU time without raising the 100ms wall budget or changing command rollback.
- Native dependency sources, recipes and patches are retained and reconstructed.
  Rebuilt-wheel provenance, actual notices, extracted installs and source-bound
  archive checksums are verified by the release workflows.

Use the inner macOS install ZIP from the workflow artifact; raw Actions artifact
files lose executable permissions. The app is ad-hoc signed, not notarized.
Keep a backup of existing user data before testing a candidate.

The final RC test and artifact links are maintained in PR #3 and issue #2.
Human first-hour play, physical keyboard/CJK-IME/audio/display and multi-monitor
acceptance remain open. One historical concurrent-campaign wall deadline could
not be assigned an exact scheduling cause; repeated full replays passed, and a
controlled suspension reproduces wall timeout with low CPU use. These limits are
not a claim of completed human acceptance or a published final v1.0.
