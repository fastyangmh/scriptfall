# F18 — Monster Archetype Variety

> Historical baseline record. Counts, outcomes and task-scope statements describe
> this report’s original run. Use [the current index](../../README.md) for present rules;
> prior results do not establish current native or gameplay acceptance.

Verified start: **3,486 tests**, 14 monsters, nine classes, application **0.4.0**,
schema **16**, API **1.0**, clean worktree. F18 adds exactly four ordinary enemies
(18 total, 16 non-boss). No boss, affix family, class, progression, damage type or
difficulty addition. Original user data and prior candidates/evidence were untouched;
fixtures use memory, temporary scripts and isolated databases. No staging, commits,
tags, pushes, publication, version bumps or candidate rebuilds. F7 remains
**E — unresolved**; it was not reopened. Stop at F18.

## Contracts and integration

| ID / name | Role | Additional combat contract |
| --- | --- | --- |
| `bone_skirmisher` / Bone Skirmisher | Physical ranged spacing; reach 72, preferred 40 | After a shot, at most once per 4s, one legal adjacent destination within attack reach; ordinary F15 movement for at most .75s. No teleport or endless retreat. |
| `ossuary_brute` / Ossuary Brute | Slow physical melee; reach 24, speed 16 | Fixed source-centered radius 24 SLAM: 1.2s warning, one direct ×2 resolution per eligible victim, .6s recovery, 5s cooldown from resolution. Ordinary attacks remain available. |
| `cinder_hexer` / Cinder Hexer | Fire ranged ground pressure; reach 80, preferred 48 | Perceived legal target position, radius 20 HEX WARNING for 1.2s, then existing fire hazard ticks every .5s for 3s; 8s casting cadence. |
| `crypt_keeper` / Crypt Keeper | Physical ranged support; reach 56, preferred 32 | Source-owned 15% mitigation, radius 64 plus sight, at most four living non-boss/non-Keeper enemy recipients; .25s query, .5s refreshed effect. |

Existing MonsterDefinition/stat scaling, Brain states, attack scheduling,
Navigator, GroundEffect, StatusEffect, damage/reward and renderer infrastructure
are reused. New ranged roles approach preferred spacing through cached pursuit
while firing within reach; they do not indefinitely hold distant doorway angles.
Tactical acquisitions require actual sight/detection, never a hidden aim. A failed
Skirmisher goal stays fixed: unchanged searches retry at .25s, changed inputs
retry immediately, and the attempt is abandoned at .75s. No new route algorithm.

All four accept **Volatile, Warden, Pursuer and Arcane Zone** generically. Hexer
and Arcane Zone share **one zone slot/source**, first scheduled owns the slot.
Volatile replaces it with the existing single delayed death burst, without extra
rewards. Pursuer retains its finite speed window and cannot extend Skirmisher's
one-tile goal/.75s attempt. Keeper cover never stacks; an existing living source
keeps ownership until cleanup/expiry. Warden multiplies cover, temporarily totaling
57.5% mitigation. There is no healing loop or permanent stat mutation.

Existing passive/on-hit Elite modifiers work normally, including correct Brute
minion-hit proc recipients. Narrow incompatibility: legacy `teleporting` is illegal
for Skirmisher. Normal composition selects another original slot; manual spawn
rejects that pair. Trial reassignment uses the first absent existing modifier in
Pursuer/Warden/Arcane Zone/Volatile order, preserving draw count and affix count.
The other three retain legacy reposition outside Brute preparation/recovery.

Brute uses unchanged F14 direct-hit Evade and Knight frontal physical Guard rules.
Hexer uses existing hazard semantics: positional escape works; Evade grants no
hazard immunity and Guard grants no hazard Resolve. Avoided hits grant no Resolve.
Barbarian drawback, Assassin Mark/Measured Step and Guard/Spirit targeting remain
normal. Minion final hits credit owner XP/loot/Paragon exactly once; player/minions
never receive Keeper cover. No player class was rebalanced.

Purge initial membership includes the new ordinary enemies; Boss Hunt, Seal
Breaker, optional Hunt/Trial and boss gates remain unchanged. Effects are not extra
hostiles or kill events. Death/removal clears tactics, warning/zone/support and
navigation state; existing map/run/objective/runtime teardown clears everything.
Keeper death removes owned cover immediately; leaving radius/sight or roster
removal clears it on the next authoritative AI update. At most four recipient IDs
are tracked per source; no historical actor references are retained.

## Composition and determinism

One separate `Random(seed ^ 0xF180 ^ (tier << 16))` draw out of ten per eligible
ordinary room replaces at most one uniformly chosen **original encounter slot**,
including legal Elite slots. First ordinary room, boss and rooms containing old
Mauler/Cantor specials are excluded. Density additions are unchanged. No enemy
count, position, level, affix, object, objective selection or topology change.

| Theme | Skirmisher / Brute / Hexer / Keeper tickets | Retain room |
| --- | --- | ---: |
| Ashen Catacombs | 1 / 1 / 1 / 1 | 6 |
| Infernal Crypt | 1 / 1 / 2 / 1 | 5 |
| Winding Ossuary | 2 / 1 / 1 / 2 | 4 |
| Ember Halls | 1 / 2 / 2 / 1 | 4 |

All tiers and themes retain mixed old/new encounters. Weights were declared once,
not tuned to frequency results. Existing RNG streams stay exact; full layout
digests intentionally differ where IDs change and ensuing natural combat/loot
outcomes can differ. **30 historical layout goldens were retained verbatim**:
legacy composition still matches them, and current layouts separately prove exact
non-roster fields and every placement field except the intended monster ID.
All 45 F17 matrix cases retain exact topology, room attempts, events and seals.
No unrelated combat golden was rewritten.

Natural sanity: seeds **0–23**, tiers **1/3/8**, four themes, **288 maps** and exact
replays. Counts below are observed monsters, not the room-ticket percentages.

| Theme (72 maps each) | Total enemies | Skirmisher | Brute | Hexer | Keeper |
| --- | ---: | ---: | ---: | ---: | ---: |
| Ashen Catacombs | 1,453 | 36 | 36 | 31 | 41 |
| Infernal Crypt | 1,453 | 36 | 37 | 77 | 35 |
| Winding Ossuary | 1,797 | 125 | 45 | 66 | 113 |
| Ember Halls | 1,271 | 39 | 63 | 76 | 40 |

All four also appeared in Elite slots in every theme; individual counts are in
`build/validation/batch-f18/measurements-completion.json`.

## Controlled encounters and performance

`tools.f18_measurements` records **51 initialized encounters and exact replays**:
four solo roles × Warrior/Ranger/Summoner/Knight/Barbarian/Assassin, nine mixed
real-theme-room fixtures, all 16 role/F16-affix pairs, Brute+Hexer and Warden
Keeper with ordinary allies. Level-20 rank-one starters and level-20/tier-3 enemies;
5s preparation before visible attack policy, 40s cap, .3s warning reaction policy.
All enemies were defeated, zero player deaths, durations **7.016667–11.966667s**
including 2s post-kill observation. Five Guard events and one Evade activation;
these policy runs record zero direct dodge events, with Evade/Guard semantics also
covered by focused mechanical tests. Purge progress credits each initial enemy;
these boss-free fixtures deliberately do not certify objective completion.
Receipts contain actions, warning/support/reposition activations, damage attempts,
actual damage, deaths, XP, loot and objective progress. No natural balance claim.

All **18** maintained public-policy traversals across Catacombs/Ossuary/Halls,
Warrior/Ranger/Summoner, seeds 7/42 and the three objectives complete within the
unchanged 30,000-tick bound: **4,777–7,921 ticks**, zero deaths/script errors,
one objective completion each, actual Summoner damage and zero state after return.

Ten-second stationary-player performance, three exact repeats/case; local median
simulation time includes tick work, with diagnostic instrumentation separate.
No runtime budget was widened. Keeper's radius query is cadenced, not per-frame;
per-frame cleanup visits only bounded registered recipients via the AI roster index.

| Workload | ms/step | Path searches | Peak ground zones / effects / support recipients |
| --- | ---: | ---: | --- |
| Skirmisher | .0206 | 6 | 0 / 0 / 0 |
| Brute | .0175 | 1 | 0 / 0 / 0 |
| Hexer | .0182 | 0 | 1 / 0 / 0 |
| Keeper alone | .0173 | 0 | 0 / 0 / 0 |
| Mixed four | .0342 | 7 | 1 / 3 / 3 |
| Keeper + six ordinary enemies | .0454 | 6 | 0 / 4 / 4 |
| Hexer + Arcane Zone | .0189 | 0 | 1 / 0 / 0 |
| Pursuer Skirmisher | .0208 | 6 | 0 / 1 / 0 |

Brains, routes, zones, support registry and minions are **zero after cleanup** in
all measured cases. Failed Skirmisher attempt coverage measures exactly three
searches over the .75s bounded attempt. Ten historical F15 receipts/work remain
exact: unreachable eight-source pursuit retains **320 searches / 4,800 requests /
11,200 heap pops**, peak eight routes and no waypoints.

A supplemental source-level Ossuary/Summoner seed-42 traversal diagnostic explains
its 1,038 total searches: 880 belong to the three minions, 138 to the player.
Skirmisher makes **5 searches / 577 requests**, Hexer **1 / 98**, Keeper **2 / 61**;
no new archetype recomputes a route each frame. Requests, route/waypoint peaks and
cleanup are retained in traversal receipts. These are local workload measurements,
not universal speed or human-fairness guarantees.

## Validation, persistence and visual limits

Final focused command covers F18/F14/F15/F16/F17, old encounters, density/Trials,
presentation and release metadata: **572 passed**. F18 adds **106 cases**.
After final gameplay changes, complete maintained command:

```text
.venv/bin/python -m tools.run_tests --workers 4 --timings build/validation/batch-f18/full-suite-final/full.xml --output build/validation/batch-f18/full-suite-completion
```

**3,592 passed**, zero failures/errors/skips, four zero worker exits, every case
executed exactly once, **52.16s**. No gameplay changes followed that run.
All **14 isolated maintained validators exit zero**: **47 headless flows**
(25 campaigns, 3 mobility, 10 natural economy, 9 Set/economy), **51 examples**,
**23 save layouts**, docs/controls/example synchronization, 15 strategy fixtures,
six build fixtures and F11/F12/F14 measurements. Historical comparison confirms
**73 combat dictionaries**, **ten F15 receipts/work**, **38 F16 receipts** exact;
F16 uses its retained actual pre-feature reference `35d0310`. F17 generation
matrix adds **45 cases and exact replays**; current geometry matches prior facts.

Retained failures/retries under `build/validation/batch-f18/`: initial spawn focus
**88 failed / 128 passed** (eligibility and roster-inclusive historical digests);
next **4 failed / 263 passed** corrected invented animation key `animations` to
actual `states`; retry **267 passed**, expanded focus **406 passed**. First full
**44 failed / 3,517 passed** exposed fixed-roster assertions and density-dependent
slot choice; original slots were isolated and legacy assertions retained, yielding
**297 passed** in the affected group. Legacy-affix focus **1 failed / 320 passed**
and isolated retry **1 failed** exposed Trial teleport reassignment; corrected
eligibility yielded **145 passed**, then broad **570 passed**. Second full
**1 failed / 3,589 passed** exposed Keeper doorway holding in Rogue policy;
preferred-spacing pursuit fixed it. First Rogue diagnostic used an invalid power
and executed no workload; corrected diagnostic captured the repeated rejected
moves. Its intentional stop is retained. Final on-hit/spacing focus **1 failed /
106 passed** corrected an accidentally wall-placed player fixture; completion
**572 passed** and final complete suite above are green. No assertion weakening,
skips, runtime-budget changes or unrelated golden rewrites.

Schema **16**, API **1.0**, application **0.4.0** remain unchanged. An isolated
save round-trip with all four active roles restores town with zero F18 transients;
new enemy IDs remain static content, not new persisted combat state.

Catalog/theme/mechanics docs and both generated scripting references are updated.
Visible IDs/names, current SLAM/HEX warnings/active zones and cover effects use
existing fog-authoritative observations. No future destination/decision, hidden
placement, priority helper or prediction API is exposed.

Sheets reuse Skeleton Archer/Zombie/Cultist/Bone Knight, with complete existing
idle/walk/attack/cast/hit/death metadata and runtime role labels/cover rings.
Registry/animation/resource and headless surface checks pass. **Native/frozen
acceptance remains pending**; no unchanged display blocker was reprobed and the
existing candidate predating F11–F18 was not rebuilt. Reused art and headless
reaction windows do not establish human readability or natural progression balance.

Single owner checklist: identify all four roles; inspect Brute warning/range and
Evade/frontal Guard timing; inspect HEX warning/active zones with Arcane Zone;
observe Keeper recipients, multiple-source non-stacking and Warden/source-death
cleanup; follow Skirmisher/Pursuer through walls/doors and close with melee; verify
return/death cleanup. Evaluate visual identity and natural-progression balance on
a usable desktop. Stop at F18.
