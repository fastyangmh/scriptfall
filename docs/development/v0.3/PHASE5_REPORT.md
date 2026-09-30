# Scriptfall v0.3 Phase 5 — integration and release audit

Status: **technical validation complete**. RC1 has **not** begun. Development version
`0.3.0.dev0`, scripting API `1.0`, save schema `9`. Baseline HEAD was
`fe665808424c70a3800e5a80f4d258f79e55a55a` with a clean worktree;
the Phase 4 collection had 1,382 cases. Phase 1–4 reports were read before
changes. No gameplay content or economy constants have changed.

The frozen economy baseline is: non-dummy monster Gold 1–3 × monster level,
with elite ×2 and boss ×3; normal-monster Scrap 1 at 25% seeded chance, elite
2 Scrap + 1 Dust, boss 3 Scrap + 1 Dust; Potion 15 Gold, five carried,
30% maximum HP healing and 30-second cooldown; equipment offers 30 Gold;
Set category weight 4% of eligible non-Legendary equipment results; and the
guaranteed +5 enhancement formula below. Schema 9 and API 1.0 were confirmed
in source and in native/frozen acceptance.

## Complete loop and five-class campaigns

The Phase 2 natural-loot campaigns were rerun on the current code for Warrior,
Ranger, Mage, Rogue and Martial Artist. They collect Gold/Scrap/Dust in a normal dungeon,
enhance a weapon, buy and use a Health Potion after dungeon damage, and verify
save/reload. Existing Merchant campaigns for all five classes sell one acquired
item, buy equipment, salvage it and verify persistence. Evidence:
`build/validation/phase5/natural-five-class.json`.

The new integrated scenario additionally runs all five class Set campaigns:
dungeon and loot pickup, three distinct Set pieces, 2/3 thresholds, Blacksmith
enhancement, Merchant purchase, Potion use, save/reload, threshold removal and
restoration, then a second dungeon with script updates and a forced death/return
that preserves the 2/3/4 thresholds. All five pass; Warrior
replays exactly. Set category weight is explicitly **100** in this validation
fixture, while actual piece choice remains random. This is a mechanics test,
not a natural Set acquisition estimate. The injured Potion user in this scenario
is an explicit fixture; the separate natural-loot campaigns wait for dungeon
damage. Evidence: `build/validation/phase5/integrated-scenarios.json`.

## Economy measurements

Seed 123 normal dungeon, one completed run, collected drops. All five
observations use the current controller and rules.

| Class | Gold collected | Scrap collected | Dust collected | Items carried | One item sold | Gold from sale | All carried sale value |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Warrior | 104 | 10 | 3 | 11 | 1 | 2 | 192 |
| Ranger | 104 | 10 | 3 | 12 | 1 | 2 | 110 |
| Mage | 102 | 10 | 3 | 12 | 1 | 2 | 206 |
| Rogue | 104 | 10 | 3 | 12 | 1 | 24 | 176 |
| Martial Artist | 104 | 10 | 3 | 11 | 1 | 2 | 192 |

The sale is a representative selected item, not all loot sold. The final column
is the hypothetical value of selling all carried items at the Merchant, not
Gold actually earned. Carried-item
values in these runs span rarity and level; the Merchant buys carried equipment
for 2/4/8/16 Gold per item level by rarity. The three fixed equipment offers
cost 30 Gold; a Health Potion costs 15 Gold. A run's roughly 102–104 collected
Gold pays for six Potions, or a level-1 Common item's full 150-Gold enhancement
ladder only after roughly two runs **if** enough materials are also available.
One run yields about 10 Scrap and 3 Dust; +0→+5 needs 30 Scrap and 3 Dust, so
Scrap requires roughly three such runs. These are arithmetic comparisons of
sampled income, not predictions of every run.

Each natural campaign bought one 15-Gold Potion and used it after dungeon
damage. The recorded heal was 1.06–11 HP because the test used the first
injury and healing is capped at maximum HP; the definition heals 30% maximum
HP when enough health is missing. A five-Potion carry cap and 30-second
simulation cooldown bound repeated use. Purchase/use and cooldown persistence
have direct regression coverage.

For a level-1 Common item, +1 through +5 cost 10/20/30/40/50 Gold,
2/4/6/8/10 Scrap, and 0/0/0/1/2 Dust. Rare Set pieces use triple Gold and
the same materials; Legendary items use quadruple Gold. Each level adds 10%
of the original base modifiers, reaching +50% at +5. Affixes and Legendary
powers do not scale. A paired Warrior Whirlwind Training Dummy fixture using
the identical weapon, affixes, power, build and targets measured 8,229.12 damage
at +0, 8,497.83 at +3 and 8,676.97 at +5 over ten simulated seconds. That is
3.27% and 5.44% more total damage than +0. The increase is visible, while the
unchanged affixes/Legendary power still contribute. This one build does not
prove every build's relative value. Evidence:
`build/validation/phase5/enhancement-dummy.json`.

The current-code Set-roll audit reproduced the Phase 3 frequencies: 282 of 20,000
normal rolls (1.41%), 662 of 20,000 elite rolls (3.31%), 583 of 20,000 boss
rolls (2.915% per roll), and 781 of 20,000 chest rolls (3.905% per roll).
All four piece identities appear; duplicates are allowed. With uniform piece
choice, the expected count is about 2.33 Set drops for two distinct pieces,
4.33 for three, and 8.33 for all four. The 15–21 eligible forced-Set drops
observed per integrated run imply roughly 0.6–0.84 natural Set drops per run
at the 4% category weight. On those particular runs, that suggests roughly
3–4 runs for two distinct pieces, 5–8 for three, and 10–14 for all four.
These are arithmetic expectations, not observed natural completion times or
a guarantee; duplicate variance and inventory decisions matter. A Set piece
sells for 8 × level Gold and salvages for 2 Scrap + 1 Dust at every enhancement
level.

The current-code Set measurement reran all five class builds at 0/2/3/4
pieces (**20** paired Training Dummy samples) while retaining their benchmark
Legendary equipment. All build results, Set trigger counts, four loot-profile
samples and economy values match Phase 3 exactly; no proc storm or script
deadline appeared. Evidence:
`build/validation/phase5/set-measurement-comparison.json`.

## Exploits, transactions and persistence

Wallet and material balances reject underflow/overflow. Merchant offers have
fixed prices; a purchased level-1 Common item sells for 2 Gold, so buy→sell
loses 28 Gold. A new 20-cycle regression checks that repeated buy/sell cannot
generate Gold; the inverse sell→buy order also loses Gold. Existing tests cover
stale sequences, duplicate buys/sales, full inventory, equipped/foreign item
sale, missing offers, stack cap and save failure rollback. Potions have a
five-unit stack cap, 30 simulation-second cooldown and 30% max-HP heal; no
buyback. Enhancement is deterministic, capped at +5, and salvage does not
refund invested Gold/materials. Reroll costs increase with prior rerolls;
invalid commands do not consume resources.

**Atomicity fix:** Blacksmith salvage, affix reroll and Legendary replacement
previously mutated live inventory/materials/library/sequence and relied on the
next tick to save. An injected SQL failure left the mutation active in memory,
although the database remained unchanged, and silently retried on a later tick.
They now save synchronously through the existing persistence callback and restore
their exact pre-command state if it fails. Transaction events emit only after a
successful save. `Application.save()` also refreshes its ownership fingerprint
after a successful explicit save, so a rolled-back command does not trigger an
unrelated retry. The injected SQL failure and callback-failure cases for all
three actions pass; the focused economy/crafting/Set suite passed **246 tests**.
This is a correctness fix, with no balance constants changed. The complete
suite after the fix passed as recorded below.

The schema 5/6 historical fixtures, schema 7 Phase 2 fixture, schema 8 Set
fixture and schema 9 reload tests are part of the full collection. They check
item identity, rolls, ownership, builds, Gold/materials/Potions where present,
enhancement, Set membership and active thresholds. Scripts live outside the
database; existing script-preservation checks cover user script files. The
targeted schema 5–9 matrix passed **10/10** cases after the full suite. Evidence:
`build/validation/phase5/save-matrix.txt`.

## Set, Legendary, town and controls

The five-class integrated run verifies 2/3 thresholds activate, remove and
restore across equip/unequip and save/load. Existing Set cases cover +0→+5,
reroll, all five class mechanics, 4-piece thresholds, item replacement,
malformed Set identity, and Set with a Legendary in another slot. Set pieces
cannot receive Legendary powers; existing tests reject that combination and
check that coexisting procs do not duplicate. The Phase 4 native controller
already covers real E interaction, Merchant/Blacksmith, dummy, inventory/Build,
all four skill slots, Q Potion, Esc/back and editor focus. The current Phase 5
native/frozen results are recorded below.

## Script deadline investigation

Phase 4's exact failing case was
`test_public_find_equip_detect_build_and_clear_higher_tier[warrior-whirlwind_echo-09_whirlwind_build.py]`.
It did not finish its 30,000-tick test campaign because `ScriptRuntime` raised
`ExecutionLimit: execution deadline exceeded (0.1s)`. The runtime uses a
monotonic deadline in its line tracer and a POSIX `ITIMER_REAL`/`SIGALRM` wall
timer on the main thread. CPU scheduling time therefore counts against a script
even when the script is not executing. The Phase 4 failures occurred while
package/native validation competed for CPU, and the exact case passed on
isolated retry. Phase 5 ran **20/20** isolated repetitions successfully,
36.735–38.365 seconds per case, with the original 0.1-second limit unchanged.
No Cocoa state or subprocess/thread synchronization occurs inside this test;
the pytest process is a subprocess of the repeat harness only. A 100-cycle
edit/reload/run check passed with fresh module state on every reload, no
progressive slowdown (first/last 20 mean 0.207/0.173 ms), restored signal
handler and bounded 100-entry log. This supports a host-contention timing
classification. **Flake gate classification: environmental/transient under
severe host CPU contention**, with no reproducible failure at normal isolated
load. A heavily loaded player's machine can likewise make a wall-clock budget
expire, so the limitation remains Medium rather than being hidden. Evidence:
`build/validation/phase5/deadline-repeats.json` and
`build/validation/phase5/reload-stress.json`.

A further **20/20** script transition cycles passed across town, dungeon,
forced death/return, edited script revision, explicit save and reload. No missed
deadline, stuck runtime or unbounded event/log history appeared. The lethal
damage is a declared validation fixture, not an observed natural defeat.
Evidence: `build/validation/phase5/runtime-transitions.json`.

## Five-run soak, events and storage

A deterministic Warrior soak completed five dungeon cycles with scripted combat
and pickup, Merchant equipment/Potion purchases, a Potion use, +1 through +5
Blacksmith enhancement, save and reload after every run, and SQLite integrity
and foreign-key checks. It simulated **577.78 seconds** of game time. The
enhancement item remained the same persisted item ID and reached +5; Gold and
materials stayed nonnegative. The database grew from **114,688** bytes after
initial setup to **131,072** bytes after run 2, then remained at 131,072 through
run 5. Item rows stabilized at 39 after run 2; dungeon-run rows increased one
per run. Event history was 192–236 entries (cap 512), and logs remained at
their 100-entry cap. OS peak RSS rose from **67.8 MB** after run 1 to **74.0 MB**
after run 5. Because this is peak RSS and includes warmup/caches, it cannot
establish current live memory or prove a leak; the five-run increase is small
and there was no unbounded event, log or database growth. Evidence:
`build/validation/phase5/soak.json`.

Native Cocoa idle/frame sampling used 300 frames per mode with 30 warmup frames.
The frame p95 was **19.31 ms** with the editor closed and **19.92 ms** with an
idle detached editor. Main render p95 was 1.57/1.41 ms; idle editor loop p95
was 2.41 ms. A separate headless dungeon render sample measured p95 **0.312
ms** with no effects and **0.564 ms** with 128 effects, excluding game ticks
and the frame limiter. These samples found no obvious performance blocker;
they are not a cross-version benchmark. No optimization was made. Evidence:
`build/validation/phase5/native-performance.json` and
`presentation-bench.json`.

## Headless and fixture regression

All **28/28** existing headless scenarios passed: 15 build campaigns, five
fresh three-run class campaigns, five Trial 1 campaigns and three rank-2
manual/Python movement parity scenarios. Two declared campaign replays also
matched exactly. Phase 5 additionally passed **10/10** natural economy/service
campaigns (Merchant and enhancement/Potion for each class) and **5/5**
integrated Set campaigns, for **43/43** declared headless flows in total.
The integrated Warrior replay matched exactly. The build audit passed **15**
fixtures with exact within-run replay and **84** ranked-skill progressions.
Every deterministic fixture result
and the full rank audit equal the retained Phase 4 baseline. Evidence:
`build/validation/campaigns.json`, `build/validation/rank-headless.json`,
`build/validation/audit.json` and
`build/validation/phase5/fixture-comparison.json`.

## Native and packaged macOS acceptance

Source Cocoa acceptance passed in both windowed and fullscreen modes at **210
controller frames each**. It checked real native NSEvents for WASD, four skills,
dummy combat, Q Potion, Merchant and Blacksmith panels, I/Build/Esc, detached
Programming Window typing/clipboard/undo/redo, focus return and no stuck keys.
The updated Set/economy Cocoa controller passed in **312 frames** using trusted
posted SDL events against a real Cocoa window and authoritative UI/domain paths:
Training Dummy interaction, Merchant sale and Potion purchase, Blacksmith
enhancement, Set inspection/equip at 2/3/4 pieces, dungeon Whirlwind
Set refund, threshold removal, Programming Window and reload. The controller's
old Merchant `S` key was changed to current `Right`, and synthetic keydown events
now pair with keyup so Phase 4's fresh-press rule is exercised accurately. The
launcher now deletes prior result/restart/progress artifacts before each run;
an early rerun exposed stale output that otherwise could have caused a false pass.

A fresh ad-hoc signed macOS candidate was built under
`build/validation/phase5/frozen-candidate`; strict deep signature verification
passed. It was rebuilt after the final gameplay-doc correction. Frozen windowed
and fullscreen controls acceptance both passed the same
210-frame checks from a foreign working directory. Frozen Set/economy acceptance
passed with five bundled Sets and schema 9, plus the sale, enhancement, dungeon,
Set threshold and persistence checks. These are automated native checks; no
physical-keyboard human result is claimed. Evidence:
`build/validation/phase5/cocoa-windowed/result.json`,
`cocoa-fullscreen/result.json`, `cocoa-set-economy/result.json`,
`frozen-controls-windowed/result.json`, `frozen-controls-fullscreen/result.json`,
`frozen-set-economy/result.json` and `package-build-final.log` in that same directory.

## Full pytest and release disposition

The final serial full collection ran **1,386 collected, 1,386 passed, 0 failed,
0 skipped, 0 errors** in **1,867.10 seconds**. This includes four new
regression cases versus the 1,382-case Phase 4 baseline: one Merchant-cycle
case and three Blacksmith persistence-failure cases. The previously failing
Warrior higher-tier script case passed in this run, in addition to its 20/20
isolated repetitions. Evidence: `build/validation/phase5/collection-final.txt`,
`pytest-final.txt` and `pytest-summary.json`.

**Human playtesting deferred.** No Blocker or High issue was found in the
technical checks. The remaining Medium issue is that the intentional 0.1-second
script wall deadline can stop an otherwise healthy strategy when the host is
severely CPU-contended; this was reproducible in Phase 4's overlapping
validation and absent in 20/20 quiet repeats, the final serial suite, 100
reloads and 20 transition cycles. The Medium classification reflects the
possible effect on loaded player machines, not a reproduced deadlock or leak.
Low limitations are placeholder town art, small fixed Merchant stock and compact
Set details. Human keyboard comfort/IME/multi-monitor testing remains deferred;
key remapping, extra content and higher caps remain deferred features.

| Severity | Remaining item |
| --- | --- |
| Blocker | None found |
| High | None found |
| Medium | Script wall deadline may fire under severe host CPU contention; see the 20/20 repeat evidence and the Phase 4 overlap failure |
| Low | Placeholder NPC art, fixed small Merchant stock, compact Set details |
| Deferred validation | Human keyboard comfort, IME and multi-monitor playtesting |
| Deferred feature | Key remapping, extra Potions/Sets/NPCs, monsters, higher caps and themes |

With no known Blocker/High issue, Phase 5 is technically complete and the
candidate is **ready to enter `v0.3.0-rc1` preparation** under the stated policy
that human playtesting is deferred. This report does not start RC1, change the
version, tag a release or publish a build.

No new class, skill, set, currency, NPC, enhancement mechanic, key remapping,
monster, cap, difficulty tier or theme was added. Future content requests stay
deferred.
