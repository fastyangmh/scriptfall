# Documentation index and scope

Current reference baseline: Scriptfall 0.4.0, API 1.0, schema 16, reviewed against
`7631d7b5628e8110b753ca187c6543d4eafcce32` on 2026-10-07, with the
[correctness follow-up](reviews/2026-10-07/MAINTENANCE.md) and
[remaining-issue repairs](reviews/2026-10-07/FOLLOWUP.md) applied afterward.

| Need | Current source |
| --- | --- |
| Start/develop/status | [README](../README.md), [Roadmap](../ROADMAP.md) |
| Engine and contributor rules | [Architecture](../ARCHITECTURE.md), [Contributing](../CONTRIBUTING.md) |
| Python behavior and signatures | [Scripting](../SCRIPTING.md), [generated API](../API_REFERENCE.md) |
| Controls | [generated controls](controls/CONTROLS.md) |
| Skills/builds/classes | [Skills](gameplay/SKILL_SYSTEM.md), [Builds](gameplay/BUILDS.md), [Mechanics](gameplay/CLASS_MECHANICS.md) |
| Progression/equipment/economy | [Progression](gameplay/PROGRESSION.md), [Sets](gameplay/SETS.md), [Bases](gameplay/EQUIPMENT_BASES.md), [Economy](gameplay/ECONOMY.md) |
| Encounters/replay variety | [Monsters](gameplay/MONSTERS.md), [Themes](gameplay/DUNGEON_THEMES.md), [Events](gameplay/DUNGEON_EVENTS.md), [Objectives](gameplay/DUNGEON_OBJECTIVES.md), [Mutators](gameplay/DUNGEON_MUTATORS.md) |
| Review and individual findings | [Assessment](reviews/2026-10-07/REPORT.md), [Findings](reviews/2026-10-07/FINDINGS.md), [machine-readable findings](https://github.com/fastyangmh/scriptfall/blob/work/repository-review-20261007/docs/reviews/2026-10-07/FINDINGS.json) |
| Human verification | [Current playtest guide](reviews/2026-10-07/PLAYTEST.md), [owner candidate handoff](releases/v0.4.0/STABILIZATION_ACCEPTANCE.md) |
| Documentation audit | [Per-file audit and cleanup record](reviews/2026-10-07/DOCUMENTATION_AUDIT.md) |
| Build/validation tools | [Tool guide](../tools/README.md) |
| Historical releases and required provenance | [Release-record policy](releases/README.md), `compliance/`, `lgpl-provenance/` |

A feature report states its own baseline. Its old counts, instructions, receipts,
and stop/authorization statements apply to that historical run, not to later
maintenance. Append-only feature sections in current guides describe foundations;
read their F19/F24/F25/F26 additions for current roster, presets, Talents and Sets.
The generated API and controls copies under package resources are intentional.

A source check establishes file/link/catalog correspondence, not perfect balance,
subjective readability, current native acceptance or distribution compliance.
The review identifies those limits explicitly instead of certifying unseen evidence.
