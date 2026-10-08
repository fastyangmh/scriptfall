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

The [latest pinned-source assessment](docs/reviews/2026-10-07/current-source/REPORT.md)
and [individual findings](docs/reviews/2026-10-07/current-source/FINDINGS.md) record
evidence and next steps at their stated commit. Later repairs are described by
the [current documentation index](docs/README.md).

The [maintenance follow-up](docs/reviews/2026-10-07/MAINTENANCE.md) implements
catalog-to-presentation coverage, later-class natural powers, sub-level XP saving,
Set text corrections, preview reuse, native-controller catalog checks and automatic
source CI. Original finding records retain their review baseline.

1. Investigate any remaining callback tail latency with unchanged execution budgets;
   preserve initial failures and distinguish complete acceptance runs from retries.
2. Verify owner source/frozen interaction on a newly built candidate, then measure
   manual first-hour pacing, early Ranger spacing, passive-slot value, Set collection
   and endgame motivation.
3. Profile save/load write/query/history costs before optimizing persistence; retain
   atomic ownership, rollback and upgrade/recovery contracts.
4. Maintain current catalog/schema/heading documentation and separate it from dated
   feature/review evidence. Balance changes require measurements of the affected loop.

Use [the baseline playtest guide](docs/reviews/2026-10-07/PLAYTEST.md) with
[current source expectations](CONTRIBUTING.md#current-source-manual-checks) to record
individual observations. Future gameplay changes, new content, Windows support,
release versioning and publication need their own implementation scope.

## Completed releases and foundations

The historical v0.3 report records commit
`2f54ec51cbc7d90b967b0469735d4c7c8f782b64`. The GitHub tag inventory checked on 2026-10-07
exposes v0.1.0 and v0.2.0, not v0.3.0; the historical report does not establish a
currently available v0.3 tag. Its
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
