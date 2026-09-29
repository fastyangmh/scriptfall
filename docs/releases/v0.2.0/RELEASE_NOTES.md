# Scriptfall v0.2.0-rc1

Technical release candidate for macOS Apple Silicon; API 1.0, save schema 6.

Changes since v0.1.0:

- Rogue and Martial Artist bring the roster to five playable classes.
- Skill points, ranks 1–5, active/passive skills and four shared build slots.
- Expanded skills, passives, Legendary powers and affixes for build diversity.
- Detached Programming Window with retained editor state and Save/Reload.
- Public Python inspection of ranks, builds, passives, resources and class mechanics;
  Rogue and Martial Artist automation examples.
- Schema-5 migration to schema 6 preserves existing owned state and scripts.

Human playtesting for the complete v0.2 feature set has been deferred. RC1 validation
is currently based on automated, headless, native Cocoa and packaged acceptance testing.
Balance remains provisional. Native and packaged results are recorded in the
[RC1 report](../../development/v0.2/RC1_REPORT.md).

Platform scope remains macOS Apple Silicon. The app uses an ad-hoc signature and
is not Apple-notarized. CJK IME and desktop scaling limitations remain as documented
in the historical platform reports; sustained physical-keyboard and multi-monitor
comfort has not been human validated. No v0.3 features are included.
