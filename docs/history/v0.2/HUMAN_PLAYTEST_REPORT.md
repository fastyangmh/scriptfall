# v0.2 human playtest report

> Archived v0.2 record/template. No active playtest cycle is implied.

**Human playtesting deferred by release decision. Records pending; no human validation claimed.** The user confirmed no feedback is available yet. Automated simulations/native event controllers are not human testers. No class, build, slot, rank, passive or editor feedback is claimed.

Use [the checklist](PLAYTEST_CHECKLIST.md) for sessions. Add one anonymous tester record and one build record per attempt; do not include names, contact details or unrelated player code.

## Coverage register

| Class | Human sessions | Three archetypes | Four-slot feedback | Rank/passive feedback | Editor feedback |
| --- | ---: | --- | --- | --- | --- |
| Warrior | 0 | pending | pending | pending | pending |
| Ranger | 0 | pending | pending | pending | pending |
| Mage | 0 | pending | pending | pending | pending |
| Rogue | 0 | pending | pending | pending | pending |
| Martial Artist | 0 | pending | pending | pending | pending |

## Tester template (blank; not an actual tester)

```text
Tester ID: T__
Experience: ARPG novice/experienced; Python novice/experienced
Candidate/version; source or packaged; OS/architecture:
Session date; display count/scale:
Classes tested:
Builds tried:
Major feedback (answer checklist questions 1–9):
Bugs (issue IDs):
Balance observations and supporting comparisons:
Programming/editor observations:
Early / mid / high normal / Trial coverage:
Untested steps and reasons:
```

## Build attempt template (copy for each build/run)

```text
Tester ID / session / attempt:
Class / build label / character level:
Four slots (skill ID and rank for each; empty if unused):
Other learned skill ranks / points remaining:
Active count / passive count:
Equipped Legendary power IDs:
Major equipment (base, item level, relevant affixes; changes since comparison):
Strategy (manual or Python; generator/spender, positioning, threat/status logic):
Dungeon theme / tier / Trial number / seed if known:
Normal packs / elites / boss observations:
Clear / fail / abandoned:
Simulation ticks / simulation seconds (source of measurement):
Damage dealt / damage received / deaths:
Resource type / explicitly generated / gross spent:
Continuous regeneration (measured separately, or unknown):
Combo generated/spent; Flow gained/spent/expired; counters; traps; burns; retaliation:
Crits / hits:
Relevant burn/poison/slow uptime (measurement definition):
Passive activations / Legendary activations (continuous effects identified separately):
Starvation or loop reproduction:
Dummy test metrics (separate from dungeon metrics):
Metrics unavailable: unknown, with reason
Evidence paths:
```

Current UI does not display every aggregate for an ordinary dungeon. Do not infer gross payment from net resource change, or substitute dummy DPS for dungeon damage. Record unknowns; an organizer may reproduce the reported build with the offline fixture tools to obtain separate automated evidence. Human records are not automatically executable fixtures.

## Issue template

```text
Issue ID / tester ID:
Severity: Blocker / High / Medium / Low
Category: balance / UI / programming / persistence / difficulty / performance
Expected / actual:
Reproduction steps; occurrences/attempts:
Candidate, class/build, tier, ranks, gear:
Evidence:
Status: reported / reproduced / accepted / rejected / deferred / fixed
Decision and reason:
Before measurement:
Smallest proposed correction:
After measurement:
Focused regression result:
```

No issues have been reported by human testers. This does not establish absence of Blockers or exploits. No subjective scores are generated. Keep cosmetic/preference feedback distinct from demonstrated defects.

## Deferred request register

| Target | Retained request | Phase 5 disposition |
| --- | --- | --- |
| v0.3 | equipment sets; gold; upgrade materials; equipment enhancement | deferred; not implemented |
| v0.4 | higher character, item and monster level caps | deferred; not implemented |
| v0.4 | more monster types; increased monster density; higher difficulty | deferred; collect current density/downtime/group/elite observations |
| v0.4 | higher dungeon and endgame caps | deferred; not implemented |
