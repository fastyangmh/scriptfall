# Scriptfall 0.4.0.dev0 — Phase 2 monster and encounter variety

## Baseline and boundaries

Started 2026-10-01 at HEAD `f1fe4081ae23102bc392b256bbafe14b267d5dd5`
with a clean staged and unstaged working tree. HEAD and both empty binary diffs
plus porcelain status were captured under ignored `build/validation/phase2/`.
Phase 1 was verified in its existing report and current code, and was not restarted.
No staging, commits, tags, pushes, publication, resets, stash, cleanup or RC work
was performed. Original saves and player scripts were preserved.

Version **0.4.0.dev0**, API **1.0**, schema **10**, level cap **40**, normal tiers
**1–10**, ten Trials and their unlocks, five classes, four skill slots, five skill
ranks, +5 enhancement, class growth/XP curve and economy formulas remain unchanged.
No new bosses, themes, player skills, Sets, powers, currencies or engine were added.

## Role audit and selected roster

The complete ID/theme/role/behavior/counterplay/component/overlap matrix is in
[the current monster guide](../../gameplay/MONSTERS.md). Existing normal roles:
Catacombs Skeleton/Fallen/Zombie are ordinary pursuit frontlines; Archer/Cultist
provide physical/fire ranged pressure. Infernal Imp/Hellhound provide fast melee,
Bone Knight armored melee, Pyromancer fire ranged and Wraith cold/repositioning.
Neither theme had normal preparation-based melee or nearby support. Grave Warden
already has bounded summons, and Ash Tyrant already has delayed ground attacks;
these boss roles were retained rather than duplicated. Existing elite modifiers
already cover speed, armor, life steal, elemental on-hit, slows and teleportation.

Two additions were selected and stated before implementation: **Crypt Mauler**
(Catacombs, tier 2+) and **Ember Cantor** (Infernal, tier 3+). This deliberately
smaller roster fills two real normal-role gaps without renamed stat variants or
forcing all four suggested directions into the catalog.

## Behaviors and counterplay

| Role | Acquisition and fixed facts | Preparation / execution | Recovery and cancellation |
| --- | --- | --- | --- |
| Mauler | Clear sight, within existing 112 detection and 26 melee range; circle fixes at source position | 1.2s SLAM, radius 26; once, 2× physical damage if player remains inside and both relevant LOS segments are clear | 4s after resolution; pursues during recovery, no instant basic attack; source death/transition cancels |
| Cantor | Clear sight within existing detection; chant origin fixes at source position | 1s CHANT; nearest two living ordinary allies within 64 and LOS, ties by ID; excludes bosses, elites and Cantors; recipient selection at resolution | 6s after resolution; ordinary short-range fire/retreat between chants; source death/transition cancels preparation |

Mauler counterplay: leave its actual fixed circle, use existing mobility, defend,
counter, or kill it. Cantor counterplay: kill during CHANT, separate allies, or
wait out HASTE. HASTE is one refreshable movement multiplier of 1.25 for 3 seconds;
it never stacks, modifies permanent stats or accelerates attacks. Existing slows
take precedence. Applied haste expires normally after source death and contains
no source entity reference. There is no new stun/interrupt mechanic; slow affects
movement rather than stopping the clock. Lost perception prevents new acquisition
and live hidden-player pursuit; an already fixed slam does not track the player.

Both use simulation time. Preparation freezes source movement, and door/wall
checks govern acquisition, recipients and damaging geometry. One pending special
per brain bounds storage. There are no helper entities, extra rewards, summons or
per-frame events. Existing navigation and swept collision are reused. Map teardown
clears brains and discards enemy effects; rendering never resolves hits.

## Encounter composition and density

Immutable two-member encounter definitions substitute frontline, protected ranged,
or one special/ordinary partner within the existing two normal slots. A separately
owned seeded stream chooses a cycling composition offset. The first ordinary room
never introduces a new special. Tier 1 retains the original cycling population
exactly; later eligibility follows existing tiers and unchanged theme unlocks.
Each room still has two ordinary monsters plus at most one existing elite. Normal elite-slot
probabilities, original slot roster, coordinates, levels, boss placement, empty
entrance, population targets, waves and respawns are unchanged. No room combines
support with another new special. Trials naturally inherit tier-7 theme content;
their count/unlocks/scaling were not changed. Existing Trial promotion can make
the new normal types elite; its probabilities and modifier rules are unchanged.

## Combat, presentation and observation

Damage uses `Simulation.enemy_damage`, centralized stats/damage, ordinary on-hit
handling and death/loot/XP guards. Counter and retaliation continue through existing
nonrecursive hooks. Haste uses `StatusEffect`, existing expiry and movement rules; neutral multipliers now leave haste intact,
while slows still take precedence;
no base-stat multiplication or alternate healing/damage system was introduced.

Original hammer/halo indicators distinguish reused Zombie/Pyromancer sheets through
the existing asset manifest/generator. Cantor ranged attacks use existing visual-only
fire projectiles. SLAM is drawn from the same immutable `HazardView` used by
`world.hazards()`, with compatible defaulted `duration` and `label` fields.
Visible statuses supply CHANT/HASTE to both UI and Python. Haste reports the generic
source string `ember_chant`, never a hidden source ID. Existing visibility filters
apply; no new query, hidden target list or advice helper was added. Canonical API
catalog and both generated references were updated together.

## Determinism and economy observations

Against a read-only archive of the recorded clean HEAD, exact comparison passed:
**15 fixed build fixtures**, **84 ranked skills**, **160 generated item rolls**,
**12 original definitions**, and **12 original monster/boss combat fixtures × 600
ticks**, including damage and combat RNG states. **30 seeded layouts** across both
themes and tiers 1/2/3/6/10 preserve all content except intentional normal monster
ID substitutions; **six Tier-1 layouts** match completely. No golden expectations
were blindly overwritten and no production legacy mode was added. Existing roster
count and generation tests were updated for intentional content eligibility.

Twenty initialized level-20, item-level-37 fixtures (five classes × two themes ×
two layout seeds, tier 3) passed before and after. Detailed per-fixture deltas are
in ignored `encounter-comparison.json`, including completion, ticks, damage,
deaths, resource proxy, skill/status usage, kills, XP and generated rewards.
`net_resource_spent` measures positive per-tick net loss after regeneration, not
exact total cast cost. These are declared build fixtures, not fresh-character balance.

| Theme, ten fixtures each | Before | After |
| --- | --- | --- |
| Catacombs clear ticks | 6,499–8,431 | 6,433–8,563 |
| Catacombs damage received | 5.66–25.22 | 2.65–22.64 |
| Infernal clear ticks | 6,409–8,437 | 6,385–8,605 |
| Infernal damage received | 10.47–37.93 | 6.48–28.70 |
| Completion / deaths | 20/20 / zero | 20/20 / zero |
| XP earned per run | 2,427–2,628 | 2,427–2,628 |
| Available Gold per run | 787–1,075 | 787–1,075 |
| Scrap / Dust per run | 17 / 5–6 | 17 / 5–6 |

Matching ranges do not mean every paired outcome is equal. Changed clear times can
alter existing Grave Warden summon kills, XP, Gold and subsequent item rolls.
One of twenty pairs changes kills/XP/Gold; thirteen change item rolls. These
differences are explicitly recorded. After-change item counts span 19–26
(Catacombs) and 19–22 (Infernal), with source-appropriate item levels 13–17.
These controllers picked up zero Gold: available drops are not wallet income.
No reward/economy tuning was performed.

Maulers began 13 preparations across the Catacombs fixtures; Cantors began 15 in
Infernal. The overgeared campaign controllers eliminated eligible frontlines before
observable haste accumulated (zero recorded recipient-seconds). Focused tests and
all ten native source/frozen fixtures do exercise application and expiry. This is
an explicit limitation of initialized campaign evidence, not proof of natural
support pacing. Two additional fixed Stormforged/Whirlwind fixtures cleared both
themes with all 2/3/4-piece thresholds active and 19 passive-trigger events each.
Their controller retains declared gear; ordinary maintained examples remain intact.

## Save compatibility

Static content and transient AI require no new migration. A copy of the real
repository schema-9 save went through the existing Phase-1 schema-10 migration,
preserving every original named field except schema version and last-played time:
4 characters, 13 items, 48 affixes, 13 equipment rows, 381 runs, 12 material balances
and 20 settings. Integrity and foreign keys passed. Original SHA-256 remains
`2f1eb0c9288a846c3bed4ad78ee41940cdcb582d1db1341a27070ad97dec8d5e`.
All ten native source/frozen runs save, quit and continue in a fresh application
process with exact skill ranks/slots restored in town and no transient enemy AI
or hazards. Existing supported migrations remain covered by pytest.

## Validation

| Gate | Result |
| --- | --- |
| Full current pytest suite | 1,467/1,467; 1,563.53s; zero failures/skips/errors (1,425 baseline + 42 new cases) |
| New focused behavior tests | 42/42; 0.18s |
| Final behavior/presentation/documentation/packaging subset | 119/119; 0.90s |
| Existing headless flows | 43/43: 25 campaigns + 3 mobility + 10 natural economy/service + 5 Set flows |
| Existing campaign determinism | Two exact replays; Set suite also retains exact Warrior replay |
| Build fixtures/ranked definitions | 15/15, exact repeats; 84 skills × five ranks; 5.50s |
| Maintained examples | 42/42 matching-class public-runtime executions |
| New encounter fixtures | 20/20 before and after; five classes, both themes, two layout seeds |
| New Set encounter fixtures | 2/2, both themes, full Stormforged thresholds |
| Docs/API/controls | Both canonical copies, 42 syntax/API examples, 136 snippets, local links and generated controls pass |
| Source native acceptance | 5/5 classes after desktop retry; 55.11s total acceptance time |
| Final frozen native acceptance | 5/5 classes after desktop retry; 55.23s total acceptance time |

The initial full suite completed with **1,466 passes and one failure** in
1,594.65s: the packaging test retained its old 115-entry asset count after two
role aliases made the catalog 117. The corrected assertion also verifies both
aliases and the packaged monster guide; its focused rerun passed. The complete
suite was rerun, then deliberately interrupted after identifying neutral-status
suppression of HASTE. The movement selector now ignores neutral multipliers;
existing slow behavior remains identical and focused poison/burn/haste coverage
passes. The fresh final full run passed all 1,467 cases in 1,563.53s. Both original and interrupted logs
are retained in `pytest-initial/` and `pytest-interrupted/`; interrupted coverage
is not counted as a complete pass. The interrupted run had 653 passing cases
(96 build + 44 combat + 40 dungeon + 473 in the remaining group), with no
observed failures before interruption. Final 22 encounter/Set reruns match the
previous measurements exactly apart from wall-clock duration.

Early test-development mistakes (wrong test helper/skill names and a nonisolated
mobility target attack) were corrected without weakening slam assertions. The
initial extra Set scenario failed because the ordinary example replaced declared
Set gear; its explicitly fixed-equipment retry passed, retaining the original
failure log. The initial copied-save harness treated the existing schema migration
as a field mismatch; the comparison now explicitly permits only schema version
and last-played timestamp changes. No scripting deadline or production assertion
was relaxed. Generated evidence remains in ignored `build/validation/phase2/`.

## Native/frozen history and package

[Phase 1's recorded native launch failures and retry](PHASE1_REPORT.md) remain intact.
This phase's initial sandboxed source launch again reported Cocoa service errors
and “The video driver did not add any displays.” The initial sandboxed frozen
launch returned nonzero with empty stderr; its precise cause was not established.
Both initial logs were retained. Initial failures used the sandboxed inherited
environment; their input source was not measured. Desktop-access retries passed all five classes
for each build under confirmed `com.apple.keylayout.ABC`; original input selections
were restored with return code zero. Early retries began with ABC; final source
and frozen runs began with `com.apple.inputmethod.TCIM.Zhuyin`, selected ABC for
automation, and restored Zhuyin successfully. Earlier passing native runs and
their environment records remain retained alongside the final receipts. These are automated native observations,
not manual human findings, and are not clean first-launch successes.

Packaging initially failed when PyInstaller tried cleaning its global cache outside
the writable sandbox. A workspace-local ignored cache allowed the build to succeed.
Final output is `dist/Scriptfall-macOS-0.4.0.dev0-phase2/Scriptfall.app`, rebuilt after
the final combat/presentation changes; deep strict ad-hoc signature verification
passed. Full bundle version is 0.4.0.dev0, numeric Apple version 0.4.0, with current
monster guide and API references included. No release archives or publication.

The native encounter controller extends the maintained editor/content harness and
retains all its assertions: actual Cocoa windows, typing/focus, external Unicode
clipboard, Save/Reload, ordinary movement/combat, pause/step, class content and
native close. It additionally observes the fixed SLAM circle, casts Bulwark/Dash/
Teleport/Shadowstep/Counter, observes CHANT/HASTE/expiry in Infernal, captures
screenshots, requires a fresh encounter response cast and an actual timed Counter
trigger against the slam, and verifies a fresh-process town continuation. Earlier
controller assertions could accept a historical training cast while a new cast
was on cooldown; final acceptance resets declared fixture cooldowns and gates
response events by their new event IDs. All ten strengthened final runs passed;
earlier weaker receipts are retained, not used as final response evidence. Declared isolated
room fixtures use the production map, AI, pipeline and renderer. Inspected frozen
screenshots show SLAM/CHANT/HASTE cues and original hammer/halo markers.

## Limits and bounded next phase

Human playtesting remains deferred. Warning timings, damage cadence, haste range,
recipient count and encounter mix are conservative provisional choices. Initialized
fixtures do not demonstrate fresh-character balance or natural support pacing.
Existing scripting budget remains 0.1 seconds; the historical frozen focus-timing
failure/retry and uncertain cause recorded by Phase 1 are not reclassified here.

Recommended Phase 3: bounded encounter/counterplay and fresh-character pacing
measurements, with human observations when available, before any narrowly justified
tuning. Do not infer a density/cap/Trial expansion from this recommendation.
No Phase 3, increased density, extra Trials, higher caps, RC or cleanup was begun.
