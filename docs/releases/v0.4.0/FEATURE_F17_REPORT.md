# F17 — Dungeon map and theme variety

> Historical baseline record. Counts, outcomes and task-scope statements describe
> this report’s original run. Use [the current index](../../README.md) for present rules;
> prior results do not establish current native or gameplay acceptance.

Starting state verified: **3,326 collected tests** (original two-theme catalog), nine classes,
application 0.4.0, schema 16, API 1.0, clean worktree. Fixtures use memory or
isolated disposable databases/scripts. Original saves, settings, scripts and
backups were untouched. Historical F7 attribution remains **E — unresolved**.
No Git/release operations, version changes or candidate rebuilds were performed.

## Architecture and bounded change

The existing generator rejects overlapping rectangular rooms with a two-tile
margin and carves one-tile L corridors between room centers. Existing IDs are
`ashen_catacombs` and `infernal_crypt`; both use 8–10 rooms sized 6–9 tiles,
64×48 terrain, 16 units/tile, placement-order chain connections and 2,000 bounded
room proposals. Configuration minimums: four rooms, room size five, tile size 12,
dimensions at least maximum room size + 4; no hard maximum dimensions. If desired
room count cannot fit, minimum count is accepted; fewer than minimum raises the
existing clear error. There is **no whole-map regeneration/retry policy** to reuse.
Connected construction and existing A* room-center checks select the farthest
boss room; exit, enemies, objects and optional content use legal room locations.

The same pipeline now accepts two static room profiles and nearest-earlier-room
connections, plus the shortest unused room pairs in stable distance/ID order.
Existing themes take the original connection/RNG branch unchanged. Explicit host
room constraints override profile defaults; dimensions/tile size/objective/attempt
bounds are preserved. No new navigation algorithm, retained generation state,
progression, difficulty, objective, affix, skill, boss or currency was introduced.

| ID / name | Default rooms / sizes | Connection tree / extra links | Assets / boss |
| --- | --- | --- | --- |
| `winding_ossuary` / Winding Ossuary | 10–12 / 6–7 | Nearest earlier room / 1 | Catacombs / Grave Warden |
| `ember_halls` / Ember Halls | 7–9 / 9–11 | Nearest earlier room / 4 | Infernal / Ash Tyrant |

Both unlock at the existing level-10 theme boundary. Geometry uses the original
`Random(seed ^ 0xA11CE)`; new parameters intentionally change that stream's draws,
without theme hashing or another generator. All population/level/elite/composition/
density/challenge/event/objective streams remain separate. Same seed, theme,
tier and objective reproduce exact layouts/placements. **30 old-theme layout
fingerprints** captured before edits cover both old themes × five fixed seeds ×
tiers 1/3/8 and remain exact; no old golden was rewritten.

## Integration and measurements

Authoritative matrix: `build/validation/batch-f17/generation-final.json`.
Seeds **7, 42, 123, 1701, 2026** were declared before outcomes. Three themes ×
five seeds × all three objectives = **45 successful cases and exact replays**.
All generated objects/enemies/seals/exit/boss locations are reachable with ordinary
openable doors. There are zero generation or target-validation failed searches,
zero whole-map retries. Boss Hunt, Purge initial-roster membership and three fog-
hidden seals keep their existing selection/completion rules. Event placement avoids
mandatory/occupied cells; Blood Altar, Cursed Cache, Forgotten Wager, Elite Hunt and
both Trial Chamber waves have focused legal-room/guardian-capacity coverage.
Infernal optional compositions now use the existing boss/content family, allowing
Ember Halls to share them. New ordinary rooms cycle their existing five-member pool;
old tier-gated paired encounter catalogs remain unchanged.

Median topology across the fixed five seeds (objectives do not change geometry):

| Metric | Ashen Catacombs | Winding Ossuary | Ember Halls |
| --- | ---: | ---: | ---: |
| Rooms / average room area | 8 / 56 | 10 / 42.9 | 7 / 97.78 |
| Carved connection links / extra links | 7 / 0 | 10 / 1 | 10 / 4 |
| Corridor tiles / branch cells | 132 / 9 | 97 / 12 | 86 / 10 |
| Contracted graph dead ends / branches | 2 / 13 | 3 / 15 | 1 / 15 |
| Contracted graph cycle rank | 8 | 9 | 13 |
| Walkable tiles | 580 | 554 | 800 |
| Start→boss / exit path cost | 88 / 91 | 69 / 68 | 49 / 48 |

Corridor-only degree-one dead ends are zero for all sampled maps. Contracted graph
metrics collapse each room to one node and retain corridor cells, measuring
connectivity proxies rather than a “fun score.” Wide room entries can contribute
cycles; extra planned links can merge while carving, so they are not guaranteed
independent physical loops. Raw floor-grid cycle rank is retained separately in
JSON and includes open-room grids.

Five uninstrumented generation samples/case give local median times of about
**1.398 / 1.254 / 1.452 ms**, respectively, including world/event/objective setup.
Room proposal ranges are **10–34 / 16–34 / 13–168**, within 2,000.
Median generation A* heap pops are **1,454 / 1,175 / 873**; instrumented all-target
reachability costs are approximately **4.28 / 3.64 / 3.58 ms**. These are local
measurements with diagnostics kept separate, not universal performance promises.
Generation validation was not reduced. Explored-cell counts are distinct within
each search and summed across searches: generation medians equal the heap-pop
medians above; all-target validation medians are **7,503 / 6,099 / 5,341** cells.
A supplemental **40** new-theme Tier-8/all-objective and Trial-15 cases also pass
all-target reachability and standing-clearance checks.

`tools.f17_traversal` uses the maintained public full bot at initialized level 20,
tier 1, bare rank-one starters; Summoner adds Spirit. Warrior/Boss Hunt,
Ranger/Purge and Summoner/Seal Breaker run each theme at seeds 7/42. All **18**
complete through real fog, doors, normal collision and combat, with no deaths,
script errors, entity relocation or roster deletion. They use the unchanged
30,000-tick bound. Return-to-town routes/brains/ground effects/minions are zero.
Authoritative receipt: `traversal-completion.json`. All 18 gameplay dictionaries
and navigation searches/cost/state peaks equal the first traversal replay.
The final diagnostic separates Navigator heap pops from all A* work (including
public fog-path queries); first-run heap counters included both. Median navigation
measurements across six traversals/theme:

| Navigator metric | Catacombs | Ossuary | Halls |
| --- | ---: | ---: | ---: |
| Searches / failed searches | 161.5 / 0 | 171.5 / 0 | 182.5 / 0 |
| Heap pops / explored cells | 1,870.5 / 1,870.5 | 1,762 / 1,762 | 2,488.5 / 2,488.5 |
| Summed successful path costs | 720.5 | 702 | 888 |
| Peak routes / waypoints | 4 / 73.5 | 4 / 89 | 3 / 90.5 |
| Simulation tick range | 4,795–6,043 | 4,705–7,177 | 5,593–7,897 |

There are **six** failed Navigator searches total: five in old-theme Summoner
fixtures and one in Ember Halls/Summoner seed 7; none in Ossuary. Separate failed-
search diagnostics verify all six goals were still undiscovered and unrestricted
terrain routes existed. These are fog constraints, not disconnected targets. No
pathfinding changes or geometry workaround was needed. Receipts retain actual
damage and minion credit. This is controlled traversal, not natural-progression
balance.

F15 four-neighbor ordering, .25-second unchanged failed-search retry, waypoint
cleanup and bounded entity state are unchanged. Focused fixtures traverse all
room routes with player, enemy, Guard and Spirit, and cover Focus/Regroup, target
death and minion cleanup. F14 wall collision/Evade remains unchanged; normal
movement reaches every room without Evade. F16 placement/windows/hazards and
Grave Warden phase behavior remain authoritative and use valid terrain. No
minion teleport or theme-specific affix buff was added.

## Persistence, API and validation

Run history stores generic theme strings validated against the registry. Both new
IDs round-trip through isolated saves; restore still creates town and discards
active maps/objectives/AI. **Schema 16 and API 1.0 remain unchanged**, with no save
migration. Public selection/current-theme observations include the new IDs through
existing catalogs. Fog-safe map/seal/event APIs expose no new hidden topology or
routes. Theme/objective/event docs and both generated API references are updated.

Final broad focused command covers F17, dungeon/objective/event, F15, F16, F14 and
presentation suites: **413 passed**. After diagnostic tooling updates, the F17-only
check passes **110 cases**; final docs check passes all 67 Markdown files, both
generated API references, 51 examples and 184 Python snippets. F17 adds **110 focused cases**; the new catalog
also expands **50 existing parametrized cases**. Complete maintained command:
`.venv/bin/python -m tools.run_tests --workers 4 --timings
build/validation/batch-f16/full-suite-completion-retry/full.xml --output
build/validation/batch-f17/full-suite-completion` — **3,486 passed**, zero
failures/errors/skips, four zero worker exits, every collected case executed once,
**46.69s**. No production changes followed this complete run.

All **14 isolated maintained validators exit zero** (`maintained-completion/summary.json`):
**47 headless flows** (25 campaigns, 3 mobility, 10 natural economy, 9 Set/economy),
**51 examples**, **23 save layouts**, docs/controls/example-sync checks, 15 strategy
fixtures, 6 build fixtures and F11/F12/F14 measurements. `comparisons-completion.json`
confirms **73 historical combat dictionaries exact** (15 legacy, 12 F11, 36 F12,
10 F14), all **ten F15 navigation receipts/work exact**, and **38 F16 encounter
receipts exact**. F16 uses its actual read-only pre-feature AI reference
`35d0310`, since current HEAD contains F16; no prior evidence/source was modified.
Unreachable eight-source F15 pursuit retains **320 searches / 4,800 requests /
11,200 heap pops**, with unchanged bounded state and retry cadence.

Collection correction: the first `collection-before.txt` command ran after the
registry extension and counted 3,376 cases, including 50 automatic catalog cases.
An isolated collection-only process restored the two original catalog entries and
excluded the new F17 test file: **3,326** (`collection-original-catalog.txt`). No
source, assertions or execution selection were changed for complete validation.

Retained fixture corrections: first focus **89 passed / 3 failed** corrected
arrival-vs-advance semantics and a per-seed corridor-junction assumption to the
specified seed-matrix property. Extra focus **101 passed / 3 failed** corrected
an invented phase event name to actual `boss_ability/phase_2` and replaced direct
level mutation with a valid initialized level-20 simulation/skill budget. Retries
keep production contracts, assertions, runtime budgets and existing goldens intact.
Logs remain under `build/validation/batch-f17/`; no skips were added. The first
F16 replay wrapper failed to import `tools` before executing any encounter; one
retry supplied the repository PYTHONPATH and passed. The first inline supplemental
probe had an invalid import syntax and executed no workloads; its corrected
single retry passed all 40 cases. Both original failures are retained. There were
no generation, combat traversal, maintained-validator or complete-suite failures.

## Native/frozen pending

The two profiles reuse existing stone/embers tiles and ambience, with no bespoke
art or claimed rendered palette from historical unused color metadata. Automated
surface rendering passes without native desktop access; human readability,
visual quality and replayability remain **pending**. No unchanged display blocker
was reprobed. The existing integration candidate predates F11–F17 and was neither
rebuilt nor overwritten.

Owner checklist: select both profiles; inspect narrow/open layout readability,
wall/door collision and Evade; follow boss/exit/seal discovery markers; try all
optional room encounters and F16 hazard cues; observe enemy and Guard/Spirit
Focus/Regroup through corridors/loops/room transitions; verify return/death cleanup.
Stop at F17.
