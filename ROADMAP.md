# Scriptfall roadmap

## Completed v0.2.0

The stable macOS Apple Silicon release is **0.2.0**, scripting API 1.0,
save schema 6. Five classes, ranked skills and skill points, four shared
active/passive slots, expanded builds and the detached Programming Window
are complete. Manual input and Python share the authoritative simulation.

Automated validation passed; dedicated external human playtesting was deferred.
Balance remains provisional. See the [stable release report](docs/releases/v0.2.0/RELEASE_REPORT.md)
and [archived human playtest record](docs/history/v0.2/HUMAN_PLAYTEST_REPORT.md).
Current rules are in [gameplay documentation](docs/gameplay/BUILDS.md).

## v0.3 release candidate

Phase 1 town services, Gold and merchant transactions are complete. Phase 2 adds
Health Potions and deterministic +5 Blacksmith enhancement using Scrap/Arcane Dust.
See the [Phase 2 report](docs/development/v0.3/PHASE2_REPORT.md).

Phase 3 adds five [Equipment Sets](docs/gameplay/SETS.md), deterministic loot and
cumulative equipped thresholds; implementation and validation are complete in
the [Phase 3 report](docs/development/v0.3/PHASE3_REPORT.md).
Phase 4 introduces named keyboard actions, coherent combat/panel defaults and
clearer town interaction UX; implementation and validation are complete.
Save schema remains 9; see the
[Phase 4 report](docs/development/v0.3/PHASE4_REPORT.md) and
[controls reference](docs/controls/CONTROLS.md). Phase 5 technical integration,
economy, stability and regression validation is complete; see the
[Phase 5 report](docs/development/v0.3/PHASE5_REPORT.md). The first technical release candidate is **0.3.0-rc1**.
No level, monster, difficulty or dungeon cap increases are part of these phases.

## v0.4 candidates

Higher character/item/monster caps, more monster types, greater encounter density
and higher difficulty/dungeon/endgame caps.

These are candidates, not committed release promises. Windows support requires
separate platform investigation and native acceptance.

## Completed foundations

Shared manual/Python simulation, persistent characters and gear, procedural
dungeons, Legendary powers, crafting and finite challenges shipped in v0.1.
Version-specific release records live under `docs/releases/`; useful development
and human feedback history lives under `docs/history/`.
