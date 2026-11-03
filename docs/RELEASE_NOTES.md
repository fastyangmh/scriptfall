# Scriptfall 1.0.0rc2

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

The latest RC test and artifact links are maintained in issue #2.
Human first-hour play, physical keyboard/CJK-IME/audio/display and multi-monitor
acceptance remain open. One historical concurrent-campaign wall deadline could
not be assigned an exact scheduling cause; repeated full replays passed, and a
controlled suspension reproduces wall timeout with low CPU use. These limits are
not a claim of completed human acceptance or a published final v1.0.

## RC2 deadline and performance correction

- Install the trace/signal instrumentation before starting the callback clock.
  A deterministic delayed-setup regression test fails on RC1 and passes on RC2.
- Check elapsed time when an untraced C/builtin callback returns, before committing
  commands, including hosts without a POSIX timer. Sleeping/runaway scripts still
  fail under the same 100ms wall and 20,000-line limits; no automatic retry runs
  player side effects twice.
- Distinguish line-budget and wall-deadline failures, recording callback-scoped
  wall/thread CPU, non-CPU time and line-event count separately from host work.
- Replace ambiguous live timing comparisons with an additional matched-work CPU
  gate, preserving raw live frame/presentation and CPU measurements separately.

The historical 101.83ms incident has no recoverable CPU/scheduling trace. RC2 fixes
a reproduced setup-accounting defect; it does not prove that defect caused the
historical event. A process suspended during actual player execution can still
hit the deliberately enforced wall deadline.
