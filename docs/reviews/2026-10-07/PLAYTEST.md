# Current source and candidate playtest guide

Baseline: `7631d7b5628e8110b753ca187c6543d4eafcce32`, 2026-10-07.
This guide replaces the obsolete v0.1 primary checklist. It records proposed human
checks, not completed acceptance. Every human/native check below is **UNTESTED**
in this review. See the [assessment](REPORT.md) for source measurements and the
[owner handoff](../../releases/v0.4.0/STABILIZATION_ACCEPTANCE.md) for its separate
candidate identity and prior observations.

## Record each observation

Record source commit or exact archive/hash, app/API/schema, OS/architecture/runtime,
font/display scale, input language/layout, class, seed, tier, script/manual policy,
and starting gear/skills. Label SOURCE or FROZEN and USER_REPORTED or TOOL_OBSERVED.
For each case record steps, expected/actual behavior, pass/fail/untested, duration,
comfort/readability notes, evidence and next action. Preserve minor observations,
failed attempts and crash traces individually. Never copy a historical pass into
this run. Use temporary characters or copies for migration/failure checks.

The original review found missing active feedback, blocked later-class natural
powers and font-dependent Set overflow. Those source defects are repaired in the
[maintenance follow-up](MAINTENANCE.md). The owner-local frozen candidate predates
these repairs; record the exact newly built source/frozen identity before testing.
All human/native cases below remain UNTESTED in this environment.

## First session and combat

| Check | Observation to record | Status |
| --- | --- | --- |
| Fresh character, each of nine classes | Warrior, Ranger, Mage, Rogue, Martial Artist, Summoner, Knight, Barbarian, Assassin: starter action, movement, attack, resource, accepted casts, death and return | UNTESTED |
| First ten minutes without full reference | Learn to Play, manual targeting, acquire/equip gear, choose first skill, enter/complete objective, understand return and reward | UNTESTED |
| First automation | Edit/save/run, pause/resume, deliberate syntax/runtime failure, recover without losing text; understand requirements and four shared slots | UNTESTED |
| Defensive counterplay | Two-charge Evade, recharge, direct-hit window versus ground/DoT damage, hazard shape/timing, enemy windup and elite cues | UNTESTED |
| Ranged intent | Nearest-target fallback, 12-unit click hit radius, misses, walls and already-resolved shot visuals | UNTESTED |
| All active-skill families | Commit actual casts through presentation/world drawing, including minions, wards, throws, stances and conditional resource techniques | UNTESTED |
| Early Ranger follow-up | Multiple seeds and conservative versus aggressive policies at early Tier 2; record positioning, deaths and resource decisions | UNTESTED |

## Builds, progression and collection

| Check | Observation to record | Status |
| --- | --- | --- |
| Passive-inclusive four-slot builds | At least two materially different builds per class; skill/rank cost clarity, level gates, free respec, active/passive opportunity cost | UNTESTED |
| Normal progression | Ten unlock thresholds, level 40/80 SP endpoint, reward rate and repetitive town overhead; measure simulated versus real play time separately | UNTESTED |
| Talents and Paragon | Six Talent points with weighted paths; capture/refund/application; Paragon cap 20 and selected node effects | UNTESTED |
| Trials | Entry level 20 plus normal Tier 7 prerequisite, sequential 15 Trials, tier/level scaling and mutator completion reward | UNTESTED |
| Set/power acquisition | Class/type/level eligibility, both Sets per class, duplicate streaks, first extraction/library replacement; verify later-class natural acquisition after the repair | UNTESTED |
| Marginal upgrades | Base versus affix scaling, enhancement +5 cap, item levels above 40 and understandable actual stat differences | UNTESTED |
| Economy | Potion stock/heal/cooldown, Gold/material costs, sell/bulk protection, repair-free death incentives and meaningful late spending | UNTESTED |
| Replay experience | Three objectives, four themes, elite/tactical roles, optional events, two bosses and repeated seeds; identify decisions rather than count content | UNTESTED |
| Training | Reset/counters, no rewards, sustain/defense/AoE limitations and transfer of practice to normal runs | UNTESTED |

## UI, host, ownership and packaging

| Check | Observation to record | Status |
| --- | --- | --- |
| Actual display/font | Scale 1/2/3, crowded HUD, all Set tooltip widths, world warnings and reduced-flash/volume settings | UNTESTED |
| Focus and live menus | Programming/game focus, Escape/close, dirty Save/Discard/Cancel, combat continuing behind settings, movement safety | UNTESTED |
| Input and text | Remap conflicts/reserved keys, alternate keyboard, Traditional Chinese glyphs and IME composition, clipboard, external-editor conflicts, multi-monitor/key-window behavior | UNTESTED |
| Inventory and presets | 30 carried/60 character stash, three presets, exact equipment transfers, missing-item Build-only choice, Talent capture, capacity/rollback errors | UNTESTED |
| Continue and failure | Normal quit rewards, abrupt-loss XP window, town/vitals restore, active dungeon not resumed, history/unlocks and isolated schema upgrades/recovery | UNTESTED |
| Source versus frozen | Repeat independently on exact owner candidate; resources/examples/docs/notices, writable user directory and no source checkout dependence | UNTESTED |
| Long sessions | Host latency while scripting/saving at capacity and with long history; retain p95/p99, callback deadline traces and failure provenance | UNTESTED |

Compare perceived fun, threat clarity, build identity, frustration, pacing and
reasons to replay against the [individual findings](FINDINGS.md). Do not infer human
balance from initialized catalog fixtures or a single automated lucky run.
