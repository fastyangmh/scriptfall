# Scriptfall v0.2.0

> Historical baseline record. Counts, outcomes and task-scope statements describe
> this report’s original run. Use [the current index](../../README.md) for present rules;
> prior results do not establish current native or gameplay acceptance.

Stable release for macOS Apple Silicon; public scripting API 1.0, save schema 6.
Changes since v0.1.0:

- Five classes: Warrior, Ranger, Mage, Rogue and Martial Artist.
- Character builds: skill points, ranks 1–5, active and passive skills, exactly
  four shared active/passive slots, and free town respec.
- Rogue adds Combo generation/spending, poison and traps. Martial Artist adds
  Flow, counters and spirit-oriented skills. Class resources and mechanics
  are visible through the HUD and Python API.
- Expanded skill rosters and passives, new Legendary synergies and additional
  affixes support fifteen deterministic representative build archetypes.
- Detached Programming Window: F4 opens/focuses it, the game continues while
  editing, keyboard input is isolated, external clipboard is supported,
  Save/Reload applies edits, and syntax/runtime error recovery retains editor state.
- Python API exposes skill ranks, build slots, passives, resources and class
  mechanics; class-specific automation examples accompany the canonical reference.
- Schema-5 migration to schema 6 preserves existing owned state and custom scripts.

The complete v0.2 feature set was not subjected to a dedicated external human playtest cycle before release. Automated, deterministic, native Cocoa and packaged acceptance validation were completed. Balance may continue to evolve based on future player feedback.

Platform scope is macOS Apple Silicon. The app is ad-hoc signed and not
Apple-notarized. Full CJK IME preedit/candidate composition and native 3×
display scaling remain unverified. Sustained multi-monitor performance and
physical-keyboard comfort have not been human validated.

Final readiness and evidence are recorded in the [release report](RELEASE_REPORT.md).
