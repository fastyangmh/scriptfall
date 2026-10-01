# Scriptfall 0.4.0.dev0 — Phase 4 integration validation

Phase 4 is technically complete. The final suite passes **1,512/1,512**, all
maintained scenario gates pass, and source/final frozen macOS acceptance passes
**5/5 classes each**. Recommend v0.4.0-rc1 preparation as a separate manual task.
Human playtesting remains deferred; technical completion does not establish
human-validated balance. No RC preparation has begun.

## Candidate and scope

Started 2026-10-01 from clean HEAD
`caffef7e8958e19e41e9dd3c740d1e747ec9b8e7`. The tested candidate is that HEAD plus
the actual working-tree validation changes, recorded in
`build/validation/phase4/source-identity.json`; HEAD alone is not the final snapshot.
That manifest's SHA-256 is
`721e428e99f535f333c7f2a90f8de6005efad6983083932fcf6ee1d4e5ab0f29`.
The frozen executable SHA-256 is
`8637ce42478094beddb97997a597ee8feb5ecfdae44315801bdc757da27b9203`.
Both identities were rechecked after validation.
Production gameplay and dependency inputs are unchanged. Code confirms application
**0.4.0.dev0**, save schema **11**, scripting API **1.0**, five classes, four shared
active/passive slots, rank 5 and enhancement +5. Character cap is 40, normal tiers
1–10, Trials 1–15. Normal monster/item maxima are 51/52; overall maxima are **66/67**.
Eight advanced affixes reach tier 4 at item level 40; there is no stronger tier at 67.

The newly built validation bundle is
`dist/Scriptfall-macOS-0.4.0.dev0-phase4/Scriptfall.app`. Production Python, assets,
examples, packaged gameplay/API/controls documents and lock inputs were unchanged
through build and final validation. Later edits concern validation tools/tests and
this unbundled development report. Full version remains 0.4.0.dev0; numeric Apple
version is 0.4.0. Deep strict ad-hoc signature verification and bundled notices pass
(28 native libraries). No package-composition/dependency change or licensing reopening.
No staging, commits, tags, release archives, publication, cleanup or RC work.

## Coverage audit and reuse

Phase 1–3 reports, architecture, API/controls, progression/challenge/population,
reward, migration and maintained validation paths were audited. Detailed initial
coverage is retained in ignored `build/validation/phase4/evidence-audit.md`.

| Requirement | Existing evidence / source identity and configuration | Still applies / completed gap |
| --- | --- | --- |
| Progression, limits, deterministic rules | Phase 1 `f1fe4081`, Phase 2 `987fb279`, Phase 3 `caffef7e`; seeded production-rule comparisons | Production unchanged; focused/final suites and exact maintained comparisons |
| Existing-player compatibility | Real stable schema-9 copy; four characters, 13 items, 48 affixes, 381 history rows | Re-audit originals; actual copied-player progression and fresh process |
| Fresh progression | Five fresh three-run campaigns; ten natural reward/service flows | Refresh same seed/scripts; bounded levels/tiers/duration, no full-campaign claim |
| High tiers / highest Trial | Phase 3 legal level-40 four-slot source-57 +5 fixtures, five Trial-15 clears and two Set clears | Refresh 22 density cases plus two Sets; damage/resource receipts |
| Economy | Twelve paired Phase-3 runs: Gold +9.3%, items +6.0%, time +1.5%; unchanged formulas | Exact natural/Set flows; current high-end income and transaction soak |
| Encounter/fog/telegraphs | Phase 2 20 encounter cases + two Sets; Phase 3 bounds, query and native checks | Same gameplay outcomes; final immutable/fog-safe and native checks |
| Persistence / transactions | Historical migrations, failed-save rollback and schema-10/11 history boundaries | Copied phase-source saves; corrected obsolete audit helpers; final tests |
| Deadline and frames | Phase 3 dense callbacks pass; earlier Mage tier-2 deadline cause unconfirmed | Same 0.1s/20,000-line budget; targeted repeats and equivalent native probes |
| Lifecycle / memory | Phase 3 eight iterations, 700.57s, final-four RSS span 49,152 bytes | Extended maintained soak; earned-reward buy/enhance/sell and exact reload |
| Native editor / Continue | Phase 3 source/frozen 5/5 with documented launch/focus/harness retries | New source/final frozen 5/5 and native town/Set services |

Prior failures/retries remain evidence, not erased by these passes. Counts below
refer to distinct cases within each named suite; replays, setup, native observations
and overlapping assertions are not summed into an aggregate test total.

## Progression and gameplay integration

The copied real Ranger starts level 20 / XP 0 and reaches level 40 / XP 0 through
**three clears in 342.72 simulation seconds**, selecting tiers **7, 8, 10** and
unlocking all normal tiers. No progression, money or gear grants, invulnerability
or private combat mutation. The maintained full bot uses production equipment
upgrade choices and no potions. Original item IDs and copied custom script bytes
remain intact; exact durable state reloads and a new Python process loads level 40
in town. Original save SHA-256 stays
`2f1eb0c9288a846c3bed4ad78ee41940cdcb582d1db1341a27070ad97dec8d5e`.
This already-developed player's rapid post-cap progress is one configuration,
not evidence of natural level-1→40 pacing or human balance.

Five new lower-tier initialized samples start level 20 with legal four rank-5
slots and source-37 +0 gear; seeds 123 and alternating themes use the same fixed
gear/currency-collecting strategy as the high-tier driver. All clear tier 3.
All five fresh characters naturally reach **level 15** after three clears,
selecting tiers **1, 2, 3**. Simulated durations are Warrior 383.92s, Ranger
325.52s, Mage 341.62s, Rogue 302.32s and Martial Artist 329.22s; no deaths or
script errors. These production-rule samples use the maintained full bot and
ordinary starter progression/equipment choices. They do not demonstrate 1→40.
The default density matrix remains 22 cases; these five complementary samples
are listed separately. A Warrior lower-profile replay and the final high-end smoke match exactly.
The high-end fixtures start level 40, with +0 source-37 gear for normal tiers,
and legal generated source-57 +5 gear for Trials; remaining points satisfy the
actual 80-point budget. No Set is forced except the two declared Stormforged
Trial-15 fixtures. No potion is used in these fixed-policy samples.

| Economy/build sample | n / clears | Simulation seconds/run | XP retained / nominal | Collected Gold/run (per minute) | Scrap / Dust/run | Items / levels | Non-Set Rare / Legendary / Set |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Tier 3, initial level 20 | 5 / 5 | 97.52–126.22 | 2,619 / 2,619 | 867 (412–533) | 16 / 6 | 19–21 / 13–17 | 3–7 / 0–1 / 0–2 |
| Normal tier 8/10, initial 40 | 12 / 12 | 83.92–141.32 | 0 / 166,006 total | 40,204 total (1,710 aggregate) | 264 / 102 total | 298 total / 38–42 and 48–52 | 69 / 9 / 7 total |
| Trial 11 | 5 / 5 | 83.52–93.02 | 0 / 17,145–17,655 | 4,414–4,762 (2,926–3,235) | 41–43 / 20 | 25–29 / 55–59 | 4–8 / 1–3 / 0–3 |
| Trial 15 | 5 / 5 | 110.42–143.32 | 0 / 22,004–22,574 | 6,580–6,910 (2,893–3,576) | 46–47 / 22 | 29–35 / 63–67 | 6–9 / 0–1 / 0–1 |

All sample deaths/Potion uses are zero; Essence is not a monster drop. Detailed
per-run resource decreases, gear/affix/rank/slot declarations, material income,
rarities and timing are retained in `lower-economy-final.json` / `density.json`;
`economy-rates.json` records XP, Gold, each material and item income per run and
per simulation minute for all 27 configurations.
Lower-tier damage dealt/received ranges 3,078–4,789 / 9.97–17.74.
Trial-15 damage and observed resource use differ by class:

| Class / legal build | Trial 15 seconds | Damage dealt / received | Observed resource decreases | Result |
| --- | --- | --- | --- | --- |
| Warrior Whirlwind | 143.32 | 8,543 / 85.54 | 149.60 | Clear |
| Ranger AOE | 110.42 | 8,368 / 48.09 | 150.41 | Clear |
| Mage Frost | 124.52 | 10,027 / 35.14 | 273.93 | Clear |
| Rogue Trap | 121.32 | 12,611 / 82.33 | 408.80 | Clear |
| Martial Spirit | 136.42 | 11,194 / 110.68 | 153.00 | Clear |

The two legal Stormforged fixtures also clear Trial 15 in 139.92/135.52 seconds.
The unchanged inputs match previous gameplay measurements exactly; there is no
intended gameplay difference. Lower/higher profiles differ in level, gear and
content, so cross-row per-minute income is descriptive, not a controlled causal
balance comparison. Twelve normal profiles retain Phase 3's controlled
before/after density evidence. Rare +5 costs at level 67 remain 6,300 Gold /
30 Scrap / 3 Dust versus sale 536; Legendary costs 8,400 versus sale 1,072.
Potion price remains 15; buy/sell 30/2 plus enhancement cannot generate profit.
No free enhancement, duplicate payout or density economy explosion was found.
These short, strong-fixture samples do not establish natural funding or balance;
no normalization, training-dummy rating or balance adjustment was made. Natural Merchant/Blacksmith/Potion flows use earned rewards; Set flows
explicitly use test Set weight 100 and therefore do not measure production Set
acquisition probability. Complementary flows cover builds, town, economy, content,
Python automation, saves, quit and fresh-process continuation.

Boundary tests retain level-40 overflow discard, tier-10 rejection/access,
Trial 10→11 and sequential access through 15, invalid requests, completion-history
preservation, source-level reward bounds and actual affix eligibility. Default
starting population remains ≤28, room population ≤4, special population ≤2,
Cantor recipients ≤2, and Catacombs lifetime summons ≤6 (≤34 total spawned).
Entry safety, legal placements, connectivity, composition, support refresh/expiry,
telegraph damage/cancellation, reward-once behavior and immutable fog-safe
render/Python observations use the existing meaningful tests and query/native probes.
No gameplay rebalance or architectural replacement was justified or made.

## Persistence and demonstrated fixes

An additional real schema-8 backup copy also preserves all original fields and
four scripts through schema 11. Three richer, explicitly initialized saves made
by the actual Phase 1/2/3 source cover level 40, four rank-5 slots, source-52
exact affixes/+5, Set membership, positive Gold/materials, five Potions and a
Legendary library unlock. All original fields/scripts in those copies survive.
These initialization grants are compatibility fixtures, not natural acquisition.
Copied audits preserve every original named field, IDs and rolls, ranks/loadouts,
Gold/materials/consumables, enhancement/Set/power/library fields, history and settings.
All four original custom scripts retain their bytes. Compatibility covers the
real stable schema-9 save and copies migrated/saved using each phase's actual
archived source: Phase 1/2 schema 10 and Phase 3 schema 11. These are representative
phase-produced copies, not claimed owned historical phase artifacts. Historical
schema support and rollback are additionally covered by retained migration tests
and the maintained schema-5/6 economy migration driver. No new migration.

Demonstrated validation defects and minimal fixes:

- `save_audit` rejected schema 9/10/11 and hard-coded a schema-6 result. It now
  derives the current target, audits copies, compares original columns by name,
  checks integrity/restored builds, and hashes source database/scripts. Three new
  regression cases pass for schemas 9/10/11, including the reordered-column path.
- `build_migration_smoke` incorrectly asserted migration stopped at schema 6.
  It now derives the target while retaining schema-5 starter/owned-field checks.
- Existing receipts omitted fresh/initialized and tier facts, and density
  damage/resource use. Additive factual fields supply them without changing
  simulation inputs. Net per-tick resource decreases can undercount gross spending
  when regeneration shares a tick; they are not advertised as gross costs.
- The maintained density soak lacked town transactions. Optional `--services`
  buys a level-1 helmet for 30 Gold, enhances +1 for 10 Gold/2 Scrap, sells for
  2 Gold, and checks the exact 38-Gold net cost using earned rewards. A full
  inventory first sells a carried item. No balance grants or combat changes.

Failed-save tests validate buy/sell inventory, currency and sequence; enhancement
also checks equipment/derived stats and materials; salvage/reroll/Legendary tests
preserve complete items, materials, library and counters and reject success events.
Potion rollback/cooldown and duplicate reward/transaction guards remain intact.

## Native, timeout and resource findings

Source and final frozen acceptance each pass **5/5 classes**: both themes, Trial 15
selection, observable SLAM/CHANT/HASTE and expiry, controls/builds, detached-window
open/focus, typing, external Unicode clipboard, Save/Reload, syntax-error recovery,
close/reopen, movement isolation, save/quit and fresh-process Continue. These are
initialized native room observations, not additional Trial clears. Inspected frozen images show level-40 MAX, Trial 15 and SLAM cues; dense
elite/item labels still overlap. These are automated/AI observations, not human
findings. Source/frozen
native town/Set services also pass (sale, enhancement, potion purchase, 2/3/4-piece
thresholds/removal, focus and restart persistence); their balances/Set pieces are
explicit fixtures. Frozen processes use foreign directories without checkout env.

The initial sandboxed source launch fails with “The video driver did not add any
displays”; desktop-access acceptance then passes. No Phase-4 deadline, focus/input
or harness-timeout failure was observed in the completed valid runs. Earlier Phase-1/2 focus and
launch causes remain uncertain; Phase-3 scene-budget/stage bugs are documented in
its report, separately from its genuine Mage tier-2 runtime deadline failure.
The first lower-profile harness incorrectly adds XP to the already-level-20
benchmark; its receipts are invalid for level-20 claims and retained separately.
The corrected final profile asserts level 20 / XP 0 before combat.
An integration receipt initially fails on a missing import path, then on treating
inventory `(slot,item)` tuples as items; corrected harness receipts are retained.
No product assertion, execution budget or original expectation was weakened.

Host: Apple M4 Pro, 14 logical CPUs, macOS 26.6.2 arm64, locked Python 3.13.2.
Input source measured **com.apple.keylayout.ABC**, unchanged. Cocoa windowed
960×540, scale 2 / logical 480×270, audio off; detached editor closed versus
idle-open (800×500). Lock SHA-256 remains
`ba5b38d896bf350d01b66f96726d8cbf84273b94240d5418281c6f5931d20a2e`.
Equivalent source/frozen 300-frame probes run sequentially, both themes/modes,
with ordinary incoming damage and legal defensive public scripting. One headless
encounter gate overlaps; recorded load averages span approximately 2.86–3.45.
They are rendering measurements, not headless throughput or a strict benchmark
under an idle host.

| Native metric across four probes/build | Source | Frozen |
| --- | --- | --- |
| Dense frames (≥3 visible enemies), of 300 | 263–291 | 265–291 |
| Frame p95 | 21.02–21.09 ms | 20.81–21.16 ms |
| Frame p99 | 22.15–22.51 ms | 21.93–25.37 ms |
| Maximum frame | 28.44 ms | 28.94 ms |
| Worst simulation p95 | 0.274 ms | 0.294 ms |
| Maximum script callback | 4.062 ms | 4.251 ms |
| Script errors / deadline failures | 0 / 0 | 0 / 0 |

A deadline error places scripting in Error state and discards that callback's
command batch; gameplay/manual controls remain available and explicit reload/run
recovers automation. Passing retries do not identify or fix the historical cause.
Across 22 high-tier runs, 24,904 callbacks produce zero runtime errors, maximum
14.83 ms; worst callback p95/p99 is 11.85/12.24 ms. Simulation-update
p95/p99 maxima are 0.295/0.393 ms, maximum 3.368 ms. Observed peaks are
30 spawned/28 living enemies, two summons, one warning, two enemy effects,
512 events and 100 logs. Headless measurements are
separate from frame times. Two predefined repeats of the historical Mage seed-12345 three-run case pass
(67.26/66.60 wall seconds), each **24,361 ticks**, tiers 1/2/3 and **4,061 callbacks**.
Both exactly match each other and the archived Phase-3 current probe's ticks,
tiers and events. Wall callback maxima are **38.71/33.90 ms**, CPU maxima
**35.61/33.35 ms**, wall p99 **31.69/31.60 ms**; zero deadline errors. These passing
bounded repeats do not resolve the cause of the earlier failure.

The final `--iterations 20 --services` soak passes **20/20**, 15 clears/five declared
forced-death branches (fixture HP-zero injection, separate from legal clear claims), **1,808.55 simulation seconds**, both themes, tier 10 and Trial 15.
Every iteration buys/enhances/sells using earned rewards, saves/reloads exact
state, preserves script bytes and stops/reloads the runtime/editor lifecycle.
Brains/hazards/VFX/corpses clear; two town actors remain. Buffers respect events
512, logs 100, VFX 128 and corpses 32. Current RSS is measured separately from OS
peak: 75,153,408→78,364,672 bytes, final-five span 278,528 bytes. Durable history
also grows; this short sample does not isolate that allocation or prove a leak
absent. The earlier services-free 20-iteration receipt (1,747.02s) and two-iteration
service smoke remain separate, not added to the final soak count.

## Final gates and remaining risk

One complete final pytest run passes **1,512/1,512 in 1,549.88 seconds**, zero
failures/skips/errors. All 1,509 previous collected IDs remain; the only additions
are three copied-save audit regressions. No full baseline/final rerun cycle.
Receipts are in ignored `build/validation/phase4/`, including exact source/build
identities, collection changes, per-suite unique identities, failures and retries.

| Maintained gate | Final result / unique cases |
| --- | --- |
| Release headless families | 25 campaigns, 3 manual/Python movement, 10 natural economy/service flows, 5 Set flows: all pass (43 named flows) |
| Initialized progression/services | 15/15 tier-8/9/10 campaigns, all five classes; 5/5 +5 item-52 service/save/history flows |
| Phase 2 encounters | 20/20 plus 2/2 fixed Set cases; exact previous gameplay fields |
| Phase 3 density / Trials | 22/22 plus 2/2 legal Trial-15 Set clears; exact previous gameplay fields |
| Additional lower economy profiles | 5/5; exact Warrior replay; final unchanged Trial-15 smoke exact |
| Deterministic build/rank audit | 15/15 fixtures, exact repeat/previous results; 84 skills × five ranks |
| Maintained public-runtime examples | 42/42, exact previous results |
| Fog-safe observation fixtures | 4/4; 100 repetitions of four queries per fixture |
| Compatibility / transaction tests | Owned schema-8/9 copies, six phase-produced copies, historical schema-5/6 driver, current boundary/rollback tests: pass |
| Docs / resources | 43 Markdown files, two generated API references, 136 snippets, 42 syntax/API examples, controls and required licenses: pass |
| Final native acceptance | Source 5/5, frozen 5/5; source/frozen town/Set service cases pass |
| Native density performance | Four 300-frame probes per build; zero runtime errors |
| Final transaction/lifecycle soak | 20/20; 15 clears, five forced-death transition fixtures, 1,808.55s |
| Historical timeout-case probes | 2/2 predefined repeats; exact ticks/tiers/events; zero deadline errors |

The initialized progression suite retains the original maintained functions and
writes separate Phase-4 receipts, preserving the older Phase-1 output. Its service
fixtures grant funds/materials and inject a death to verify failed tier-10 history;
these are persistence checks, not legal combat-clear or natural-funding claims.
Per-family unique identities are checked; replays, repeated setup, shared combats,
subset pytest checks and native room probes are not added as distinct tests.
All previous gameplay fields compare exactly for unchanged fixed inputs; only
wall-clock telemetry and newly added receipt fields are outside that comparison.
No expectation was overwritten. Earlier profiles already changed intentionally
in Phase 3; this phase changes no production gameplay profile.

| Severity | Remaining issue / practical limit |
| --- | --- |
| Blocker | None known after completed gates |
| High | None known after completed gates |
| Medium | Historical isolated wall-clock deadline cause remains unconfirmed. Current normal/dense probes and final suite pass; a future timeout stops automation until reload/run, not the application. |
| Medium | Balance and natural long-term funding/Potion pacing remain provisional. Fresh samples reach 15; one developed owned character reaches 40 quickly. No full natural 1→40 campaign or human findings. |
| Medium | Short soak shows bounded transient cleanup but continuing small RSS growth. Durable history/allocator effects are not isolated; long-session behavior remains unmeasured. |
| Low | Dense labels overlap; warning readability is not human-validated. Native measurements cover windowed scale 2 and closed/idle editor modes, not every window/input/host-load configuration. |

Dedicated human playtesting remains deferred and is not a new mandatory gate.
The unchanged deterministic/compatibility contracts, completed integration checks
and measured supported density support **technical completion and a recommendation
for separate v0.4.0-rc1 preparation**, with the residual limitations above. Work
stops at this report/recommendation: version remains 0.4.0.dev0; no staging, commit,
tag, push, publication, cleanup, new content or RC preparation.
