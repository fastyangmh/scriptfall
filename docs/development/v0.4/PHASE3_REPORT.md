# Scriptfall 0.4.0.dev0 — Phase 3 density and finite Trials

Phase 3 implementation and all required automated validation gates are complete.

## Audit and baseline

Started 2026-10-01 at clean HEAD `987fb279d2117921aa11dab0484740a6408b265b`.
HEAD, empty staged/unstaged binary diffs and actual porcelain status were captured
under ignored `build/validation/phase3/`. Phase 1/2 reports, current progression,
monster/economy/architecture/API documentation, population, elite/summon, loot,
history and runtime paths were inspected. Phase 2 is implemented at HEAD, not an
assumed uncommitted baseline. Version stays 0.4.0.dev0; level cap 40, normal tiers
1–10, five classes, four slots, rank 5, +5 enhancement, themes, bosses, item catalogs
and economy formulas are retained. No Git mutations or release operations.

| Profile | Before → after room / ordinary group limits | Starting population budget* | Special limit | Elites | Monster / item levels | Access |
| --- | --- | --- | --- | --- | --- | --- |
| Normal 1–7 | 3 / 2 → unchanged | ≤25 → unchanged | ≤1 per room; first room none | Guaranteed rooms; extra 0/15/30/45/60/70/80%; 1 modifier below 6, 2 at 6+ | Existing bands, overall 1–36 / 1–37 | Character 1/4/8/12/16/18/20 |
| Normal 8 | 3 / 2 → 4 / 3 in ≤3 eligible rooms | ≤25 → ≤28 | unchanged; additions exclude special rooms | 80%, 2 modifiers; no extra elite slot | 39–41 / 38–42 | Character 25 |
| Normal 9 | same bounded change | ≤25 → ≤28 | same | same | 44–46 / 43–47 | Character 30 |
| Normal 10 | same bounded change | ≤25 → ≤28 | same | same | 49–51 / 48–52 | Character 35 |
| Trial 1–10 | 3 / 2 → unchanged | ≤25 → unchanged | unchanged | Existing 0–70% ordinary promotion; 2 modifiers at 7+ | 36–56 / 35–57 collectively | Character 20 + normal 7; sequential |
| Trial 11 | 3 / 2 → 4 / 3 in ≤3 eligible rooms | ≤25 → ≤28 | unchanged | Promotion capped 70%, 2 modifiers | 56–58 / 55–59 | Completed 10 |
| Trial 12 | appended bounded profile | ≤28 | same | same | 58–60 / 57–61 | Completed 11 |
| Trial 13 | appended bounded profile | ≤28 | same | same | 60–62 / 59–63 | Completed 12 |
| Trial 14 | appended bounded profile | ≤28 | same | same | 62–64 / 61–65 | Completed 13 |
| Trial 15 | appended bounded profile | ≤28 | same | same | 64–66 / 63–67 | Completed 14 |

*Default 8–10 rooms. Explicit other room configurations retain the formula
`3 × (rooms−2) + boss + ≤3 additions`. Grave Warden's existing lifetime six-summon
limit makes total spawned entities ≤34; Infernal has no summons and stays ≤28.
Actual population depends on guaranteed/random elite rooms. Trials may promote
all four members of a room; the four-entity cap includes those promotions.
Special population stays at most two per default dungeon (one per eligible room);
there is no separate active-threat cap/director. Current LOS/doors govern engagement.

Existing controls: `DungeonConfig` limits rooms/geometry; `DungeonTier` controls
level/access/elite chance; two-member encounter tables control special composition;
`modify_layout` controls Trial level/promotion/modifiers/shrines; AI bounds summons
and preparations; shared progression loot controls source-level ±1. A small frozen
`DensityProfile(extra_rooms=0..3)` extends the generator after original content
selection using its own RNG. No encounter framework, waves or respawns were added.

## Content, scaling and compatibility

Trial range is **1–10 → 1–15**. Old Trials and normal tiers 1–7 are unchanged for
identical inputs. High normal tiers intentionally add placements; new Trials use
the same bounded profile before existing scaling/promotion. Introductory, boss,
entrance and special rooms receive no additions. Additions select ordinary melee
roles, avoid occupied/object/door cells and stay inside traversable room interiors.
Special timing, immutable warnings, support recipient limit two, refreshable haste
and AI identities remain unchanged. No additional warning sources or helper entities.
Existing Grave Warden skeleton summons remain real reward-bearing monsters; no new
transient combat entity or reward source was introduced.

Trial N still adds 2N source levels, 8N% health/4N% damage and boss extra 4N%/2N%.
These use the existing additive shared modifiers. Promotion probability stops at
Trial 10's 70%, rather than reaching 100% at 13. New Trials each remove one shrine,
retain two modifiers per elite and require the preceding completion. The detailed
per-Trial scaling/access table is in [progression](../../gameplay/PROGRESSION.md).
Normal maximum remains monster/item 51/52; overall maximum becomes **66/67**.
XP/Gold/material/rarity/drop formulas remain unchanged. Higher displayed item level
does not unlock affixes stronger than existing level-40 tier 4. It raises sale and
enhancement values and supplies existing elite-quality rewards through more combat.

Schema **10 → 11** is required by SQLite's `challenge BETWEEN 0 AND 10` constraint.
Forward migration replaces only that column/check, copying exact values and IDs
inside the existing transaction. Historical migrations 1–10 are unchanged.
No completions are granted. Existing valid Trial 10 history unlocks 11 on load.
Owned item rolls, balances, skills, settings and Python bytes retain their storage;
no transient AI or active dungeon is serialized. API remains 1.0: existing frozen
challenge views now include 15 entries, validation uses the shared finite maximum,
and manual selection uses the same available list. Forge progress wraps to two rows.

## Economy and five-class outcomes

Twelve paired runs use the same class, level 40, four rank-5 slots, generated
item-level-37 +0 equipment, no Set, existing Legendary powers, fixed script,
theme, seed and no-potion policy. The public controller collects currencies
between fights and retains declared gear. Baseline runs import an archive of HEAD;
there is no production legacy mode. Per-pair inputs/deltas are retained in
`economy-pairs.json`. These are initialized fixtures, not natural progression.

| Twelve paired normal runs (ten tier-10, two tier-8) | Before | After |
| --- | ---: | ---: |
| Completions / deaths | 12 / 0 | 12 / 0 |
| Nominal kill XP / retained XP at cap | 156,422 / 0 | 166,006 / 0 |
| Available and collected Gold | 36,780 | 40,204 |
| Scrap / Dust / Essence drops | 254 / 102 / 0 | 264 / 102 / 0 |
| Equipment drops | 281 | 298 |
| Rare (excluding Sets) / Legendary / Set | 59 / 9 / 8 | 69 / 9 / 7 |
| Potions used / replacement cost | 0 / 0 | 0 / 0 |
| Total simulation seconds | 1,389.4 | 1,410.3 |
| Mean Gold income per run | 3,065 | 3,350.3 |
| Aggregate Gold per simulation minute | 1,588.3 | 1,710.4 |
| Aggregate nominal XP per simulation minute | 6,755.5 | 7,062.6 |

Gold volume rises 9.3%, nominal XP 6.1%, items 6.0%, and time 1.5%. Per-minute
Gold rises 7.7% using aggregate time. Scrap/Dust collection totals match their
available drops. Essence is not a monster drop; the controller does not salvage.
Item levels remain source appropriate: tier 8 within 38–42, tier 10 within 48–52.
Per-pair rare/Legendary/Set rolls can differ after additional kills consume loot RNG.
No drop-rate, XP, economy or potion-price adjustment was justified by this sample.

| New Trial sample | Runs / clears | Nominal XP per run | Collected Gold | Scrap / Dust | Items | Item levels | Simulated clear seconds |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 11 | 5 / 5 | 17,145–17,655 | 4,414–4,762 | 41–43 / 20 | 25–29 | 55–59 | 83.52–93.02 |
| 15 | 5 / 5 | 22,004–22,574 | 6,580–6,910 | 46–47 / 22 | 29–35 | 63–67 | 110.42–143.32 |

Trial samples use both themes, selected seeds 7/123 and all five classes; their
cross-Trial differences are descriptive, because seeds/themes vary. Trial 11/15
Gold per minute is 2,926–3,235 / 2,893–3,576. Non-Set Rare/Legendary/Set counts
are 4–8/1–3/0–3 for 11 and 6–9/0–1/0–1 for 15. All use zero potions; capped XP
is discarded. The high-end fixtures use fresh generated item-level-57 gear
with ordinary legal rolls and +5 enhancement, existing powers, four rank-5 slots
and 61–62 unspent points out of the actual 80-point budget. Full equipment/affix,
rank and slot declarations are retained in `economy-after.json`.

| Declared build | Trial 11 seconds | Trial 15 seconds | Highest-Trial result |
| --- | ---: | ---: | --- |
| Warrior Whirlwind | 93.02 | 143.32 | Clear |
| Ranger AOE | 83.52 | 110.42 | Clear |
| Mage Frost | 86.92 | 124.52 | Clear |
| Rogue Trap | 90.52 | 121.32 | Clear |
| Martial Spirit | 88.32 | 136.42 | Clear |

Two additional legal Warrior Stormforged Trial-15 fixtures clear Catacombs/Infernal
in 139.92/135.52 seconds with 2/3/4-piece thresholds, +5 source-57 Set pieces and
remaining existing Legendary gear. No invulnerability, combat-state mutation or
production damage alteration is used in clear measurements. Initialized native
room probes and deliberate soak deaths are separate from these completion claims.

Higher item levels do not improve affixes above the existing level-40 ceiling.
Trial 15 still rewards more existing elite-profile loot, Gold, sale value and
finite completion history. A level-67 Rare +5 costs 6,300 Gold plus 30 Scrap/3 Dust;
Legendary costs 8,400, versus sales 536/1,072. Crafting/enhancement remain meaningful
costs in these fixtures; natural funding and cheap potion pacing remain provisional.
Existing transactional/economy flows cover buy/sell/material-loop guards. This
small initialized sample does not justify a global economy rebalance.

## Determinism, observation and saves

Exact archived-baseline comparison passes 15 fixed build fixtures, 84 ranked skills,
14 monster/boss definitions, 160 item rolls, 24 sampled low-tier layouts and
40 old-Trial layouts. Six sampled tier-10 layouts retain original geometry, objects,
placements, levels and modifiers exactly and append three placements. Whole high-tier
campaign rewards/timing intentionally differ; no combat golden was overwritten.
Owned RNG streams and ID tie-breaking remain in use. The original fixed fixture
implementation and maintained example bytes are unchanged.

Fog-limited queries and warning/status views remain immutable and factual. Four
Trial-15 observation fixtures (both themes, two seeds, 100 repetitions/query)
measure public enemy/hazard/event query p95 ≤0.120 ms and path-to-visible-enemy
p95 ≤0.212 ms. Event/log limits stay 512/100. Measured events reach the existing
512-entry bound; no per-frame special events, hidden observations or advice helpers
are introduced. Native fixtures still verify SLAM/CHANT/HASTE and expiry.

A copied real schema-9 save migrates through unchanged schema 10 and new schema 11
with every original named row/value preserved: four characters, 13 items, 48 affixes,
13 equipment rows, 381 history rows, 12 material balances and 20 settings. Integrity,
foreign keys and repository validation pass. Original SHA-256 remains
`2f1eb0c9288a846c3bed4ad78ee41940cdcb582d1db1341a27070ad97dec8d5e`;
original script hashes also remain identical. Focused schema-10 fixtures preserve
successful history 1–10 exactly, unlock 11 without replay, round-trip history 15,
reject 16, and roll back injected migration failure. Item-level-67 Common/Rare/
Legendary +5 round trips preserve exact rolls and identity.

## Performance and resource lifecycle

Host: macOS 26.6.2 arm64, Python 3.13.2, 14 logical CPUs; locked pygame-ce 2.5.8,
SQLAlchemy 2.1.1, pytest 9.1.1 and PyInstaller 6.22.3. Lock SHA-256 remains
`ba5b38d896bf350d01b66f96726d8cbf84273b94240d5418281c6f5931d20a2e`.
Native runs use Cocoa, windowed 960×540 (scale 2, logical 480×270), one display,
audio off and an 800×500 detached editor. Closed and open/idle editor modes are
recorded separately. Fullscreen and human acceptance remain outside this sample.
Some tests/headless work overlap; recorded host load averages are retained in
`environment.json` and per-probe receipts. Source/frozen comparisons use the same
fixture, strategy, theme, seed and window settings.

Across 22 new-content headless runs and 24,904 callbacks, maximum callback latency
is 22.516 ms; worst per-run callback p95/p99 is 12.393/12.664 ms. Zero deadline
failures occur. The real runtime limit remains **0.1 seconds**, including its guards
and timeout tests. Worst per-run simulation update p95/p99 is 0.296/0.401 ms;
maximum observed update is 3.394 ms. These are headless update measurements, not
render frame times. Peaks are 30 spawned/28 living enemies, two actual summons,
one visible warning, two enemy effects, 512 events and 100 logs. Configuration
bounds account for all six possible lifetime summons, even though these scripts
kill the boss sooner. No spatial index or speculative optimization was needed.

The complete native-input acceptance harness reports source frame p95 18.16–18.61 ms
and frozen 24.53–25.15 ms; its repeated object scans/native operations make it a
separate workload. A dedicated 300-frame probe per theme/editor mode instead uses
actual public runtime, legal Bulwark defense for 240 frames, then ordinary combat.
Retaliation is unequipped through a legal four-slot fixture so threats survive
long enough to measure; actual incoming damage remains enabled. The original
probe has 265–290 frames with at least three visible threats, matching
source/frozen HP outcomes.
Detailed render/simulation/callback p95/p99 and maxima are retained separately.
The early aggressive probe supplied only 2–4 dense frames; a first defensive
attempt still had retaliation and supplied 55. Those receipts are retained and
are not the sustained-density evidence. The strengthened sample passes in both
builds. Original source/frozen frame p95 is approximately 21 ms, with callbacks
below 4.1 ms. Final probes additionally capture `runtime.last_error` directly
instead of relying on a log-prefix filter: all eight cases report zero errors
with the unchanged 0.1-second deadline. Final source frame p95 is 22.04–23.39 ms
and frozen 22.22–22.84 ms, with callback maxima 8.90 ms and
264–293 frames with at least three visible threats. The final source's last
case and frozen first case briefly overlap at process handoff; these refreshed
receipts verify sustained correctness and errors, rather than a strict paired
timing comparison. Short samples and remaining frame jitter limit conclusions
about long sessions.

Four paired normal-tier-10 source probes also use archived/current code with the
same seed/theme/gear and scene selection: population 25→28. Frame p95 spans
20.67–20.80 ms before and 20.95–21.05 ms after; simulation p95 0.230–0.246→
0.246–0.274 ms and callback p95 3.049–3.113→3.214–3.281 ms. These small measured
increases support the bounded profile without changing runtime policy. The paired
receipts retain per-mode values; neither acceptance nor headless throughput is
substituted for these rendering measurements.

Eight soak iterations total **700.57 simulated seconds**: six actual clears and
two declared death branches, alternating themes, normal tier 10 and Trial 15.
Each iteration saves/reloads exact progression, gear, ranks, history and currencies;
editor Save/reopen, runtime stop/reload and script-byte preservation are checked.
Enemy brains, hazards, combat VFX and corpses clear; two town actors remain.
A legitimate same-tick town healing number expires during the 60-tick settle.
Peak VFX/corpses are 14/3, within 128/32 buffers. Current RSS is measured through
read-only `ps`, separately from OS peak RSS. Current RSS rises from 75,382,784 to
76,562,432 bytes including warm-up; iterations 5–8 span 76,513,280–76,562,432
(49,152 bytes). This bounded sample shows no retained encounter objects, but the
small continuing allocation increase and growing durable history do not establish
or rule out a leak. A longer controlled soak remains appropriate for integration.
Initial soak harness failures were a wrong runtime method, an overstrict assertion
against the legitimate healing number, then sandbox denial of `ps`; corrected
desktop-access measurements retain all original logs. No production cleanup rule
or safety policy was altered to make the harness pass.

## Native/frozen acceptance and failure history

Source and final frozen acceptance each pass **5/5 classes**, taking 71.09/71.55
seconds of harness acceptance time. They retain native controls, detached-window
focus/typing, external Unicode clipboard, Save/Reload, manual/Python combat,
SLAM response/Counter, CHANT/HASTE/expiry, save/quit and fresh-process Continue.
New checks select Trial 15 with N/E, observe four-member rooms in both themes,
exercise actual production death/return and verify transient cleanup. These
initialized room probes claim observation/control coverage, not Trial clears.
Frozen runs use isolated foreign working directories without checkout Python env.
Inspected frozen images show the Trial-15 HUD and readable SLAM circle. Long
existing elite/item labels still overlap in dense rooms; human readability and
provisional balance remain open observations.

Initial source launch again reports “The video driver did not add any displays.”
Initial sandboxed frozen launch returns nonzero with empty stderr; its exact cause
is not confirmed. Desktop source retries first expose a repeated completed-training
assertion after real Trial entry reset training, the old 600-frame scene budget,
a completed-Phase-2 timeout still applied to new scenes, and a harness stage check
that skipped second-theme/cleanup stages. The final controller checks each inherited
scene until completion and keeps separate Phase-3 timeouts; all prior assertions
remain. Initial failures and four desktop retry receipts are retained individually;
final source/frozen runs use confirmed ABC and restore the original source with
return code zero. Earlier Phase 1/2 launch/focus failures and uncertain historical
focus root cause remain preserved in their reports, without reclassification.

Packaging first fails on PyInstaller's global cache outside sandbox permissions.
A workspace-local cache succeeds; the final bundle is
`dist/Scriptfall-macOS-0.4.0.dev0-phase3/Scriptfall.app`, with strict deep ad-hoc
signature verification, full version 0.4.0.dev0 and Apple's numeric 0.4.0. No
release archive, Git mutation, tag, RC, push or publication was performed.

## Validation gates and next scope

The final quiet full suite passes all **1,509 tests**, with zero failures, skips or
errors, in **1,572.20 seconds**. Receipts are retained under
`build/validation/phase3/pytest-final/`. The initial complete suite collected 1,506:
1,500 passed and six failed in 1,595.41 seconds. All six are the old tier-10 room
maximum assertion; it now allows four only at selected high tiers and retains
all low-tier, geometry, eligibility and special checks. Focused prototype failures
(missing collision argument and duplicate fixture UUIDs) were corrected before
full validation. The final suite includes 42 new focused cases and preserves all
1,467 existing cases. The second complete run collects 1,509 and finishes with 1,508 passes plus one
real 0.1-second deadline failure in the Mage seed-12345 three-run campaign (tier 2,
before any Phase-3 density profile). Its isolated retry passes in 67.82 seconds;
an additional seed-123 replay check passes in 122.09 seconds. The failure was
initially identified from progress dots as a replay; the completed traceback
corrects that identification. Archived/current CPU-versus-wall probes both complete with exact matching ticks,
tiers and event logs: worst callbacks 34.24/34.81 ms and CPU times 34.10/34.81 ms.
The final quiet complete rerun passes and is retained separately. The timeout's precise
cause is unconfirmed; it is not labeled an environmental flake. No timeout
assertion or runtime guard was removed or widened.

| Gate | Result |
| --- | --- |
| Full final current pytest | 1,509/1,509; zero failures/skips/errors; 1,572.20 seconds |
| New density/Trial/item boundaries | 42/42 |
| Existing headless flows | 43/43: 25 campaigns, 3 movement, 10 natural economy/service, 5 Set flows |
| Fixed build/rank audit | 15/15 exact repeats; 84 skills × five ranks |
| Maintained examples | 42/42 public-runtime executions |
| Maintained Phase-2 encounters | 20/20 plus two fixed Set scenarios |
| Phase-3 density/Trial matrix | 22/22; 12 paired normal runs, five Trial-11 and five Trial-15 |
| Additional dense Set fixtures | 2/2 legal Stormforged Trial-15 clears |
| Copied real save / schema boundaries | Exact rows/scripts preserved; schema-10 history and item-67 round trips pass |
| Final UI/docs/presentation/package subsets | 47/47 and 135/135; canonical API copies, 136 snippets, 42 syntax examples and controls pass |
| Native acceptance | Source 5/5 and frozen 5/5 after recorded failures/retries |
| Native sustained-density performance | Four 300-frame probes per build, both themes/editor modes; zero deadline errors |
| Soak | 8/8 iterations, six clears/two deaths; exact save/script preservation |

Counts describe each maintained suite; controllers/setup and replay executions
are shared and are not added into an aggregate unique-scenario total. The baseline
fixture content is unchanged; increased high-tier results are intentional.

No known Blocker/High gameplay regression has been found after the final passing
suite; the earlier isolated deadline failure remains documented above with an
unconfirmed cause. Balance is provisional. Natural 1→40 progression, human
encounter readability, long-session memory and long-term enhancement/potion pacing
remain unmeasured by these fixtures. Recommend Phase 4 integration validation of
these precise configurations, owned-save compatibility, natural funding/XP and
longer resource observations. Phase 4, further content, cleanup and RC work have
not begun. Work stops after Phase 3; all final gates are recorded.
