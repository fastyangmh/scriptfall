# Scriptfall roadmap

## Current source and release status

Source **0.4.0**, API **1.0**, save schema **16**. The current catalog contains
nine classes, 126 unique skill definitions (130 per-class catalog entries),
54 Talent nodes, 18 Sets/72 pieces, 33 Legendary powers and 26 equipment bases.
Normal levels end at 40; normal tiers at 10; sequential Trials at 15; Paragon at 20.

The 2026-10-07 [integration handoff](docs/releases/v0.4.0/STABILIZATION_ACCEPTANCE.md)
records a locally prepared macOS Apple Silicon candidate and owner desktop receipt
paths. Owner-operated source/frozen acceptance remains UNTESTED. This repository
review did not receive or independently inspect that candidate. Human balance
remains provisional; ad-hoc signing does not establish notarization.

## Review priorities

The [full repository assessment](docs/reviews/2026-10-07/REPORT.md) and
[individual findings](docs/reviews/2026-10-07/FINDINGS.md) record evidence and next steps.

1. Repair missing presentation mappings for 13 active skills and validate real
   committed casts, including the free Summon Guard starter.
2. Resolve the four later classes' blocked natural Legendary acquisition; catalog
   powers and initialized fixtures do not supply an obtainable first drop.
3. Investigate retained runtime deadline failures without increasing execution
   budgets; fix font-dependent Set tooltip overflow.
4. Verify owner source/frozen interaction, then measure manual first-hour pacing,
   early Ranger spacing, passive-slot value, Set collection and endgame motivation.
5. Improve semantic documentation checks and keep current guides distinct from
   baseline-specific feature reports. Review findings are open unless explicitly
   marked corrected; this review does not tune production gameplay.

Use [the current playtest guide](docs/reviews/2026-10-07/PLAYTEST.md) to record
individual observations. Future gameplay changes, new content, Windows support,
release versioning and publication need their own implementation scope.

## Completed releases and foundations

The stable annotated `v0.3.0` tag is recorded at commit
`2f54ec51cbc7d90b967b0469735d4c7c8f782b64`. Its
[release records](docs/releases/v0.3.0/RELEASE_REPORT.md) describe five classes,
town services, Gold/Potions, enhancement, five original Sets and schema 9.
The [v0.2 report](docs/releases/v0.2.0/RELEASE_REPORT.md) describes five classes,
ranked skills, four shared slots and the Programming Window with schema 6.
v0.1 supplied shared manual/Python simulation, characters/gear, procedural
maps, powers, crafting and finite challenges.

Historical reports describe their recorded baselines, including unresolved
observations. They are evidence rather than current feature specifications.
Required source correspondence remains under `docs/compliance/` and
`docs/lgpl-provenance/`; see [the documentation index](docs/README.md).
