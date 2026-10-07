# F23 Endgame Dungeon Mutators

> Historical baseline record. Counts, outcomes and task-scope statements describe
> this report’s original run. Use [the current index](../../README.md) for present rules;
> prior results do not establish current native or gameplay acceptance.

2026-10-06 (Asia/Tokyo). Implemented F23 only. Application **0.4.0**, schema **16**,
API **1.0** unchanged. Native/frozen acceptance remains pending; F23 is absent
from the preserved F22 candidate. F7 attribution remains **E — unresolved**.
Existing owner changes to STABILIZATION_ACCEPTANCE.md were preserved. No Git
mutation, release operation, original user-data write or F24 work.

## Architecture and policy

Verified normal tiers 1–10 (unlock levels 1/4/8/12/16/18/20/25/30/35).
Enemy health scales additively by 7% per level above one plus 12% per tier above
one; attack by 3.5% and 8%. Existing XP uses level/tier factors and ×3 Elite XP.
Trials 1–15 reuse Tier 7: level 20 plus completed normal Tier 7 unlock Trial 1,
then completion unlocks the next. Trials add 8% health/4% attack per Trial,
with an extra 4%/2% for bosses, monster levels +2 per Trial, more Elites from
Trial 4, two affixes from Trial 7, one fewer shrine from Trial 5, and expanded
population above Trial 10. Loot item level remains capped by existing content
(Trial-15 maximum 67). F23 changes none of those base formulas.

Important verified distinction: Trials already use **boss-only completion**;
normal objective selection returns Boss Hunt/Purge/Seal Breaker. F23 does not
introduce normal objective selection into Trials. Theme selection, event streams,
mandatory membership and seal discovery remain separate.

Only Trials roll mutators. Count is uniform 0–3, ordered-registry shuffle without
replacement, dedicated seed/tier/Trial stream. Maximum challenge six; every pair
and triple is legal. No manual selection or incompatible combinations. Elite
composition uses another dedicated stream. Selection consumes no layout, objective,
combat, event or loot draws. Zero-mutator layouts are exact existing layouts.

| Stable ID / name | Value | Mechanical effect and bound |
| --- | --- | --- |
| `relentless` / Relentless | 2 | Ordinary enemy attack recovery ×0.8, floor 0.4s. No player cooldown, special recovery, simulation-speed or telegraph change. |
| `drought` / Drought | 1 | Effective ordinary regeneration ×0.8 via existing stat modifiers, including equipment/effect percentages. Zero intrinsic Fury remains zero; external generation unchanged. |
| `thin_vials` / Thin Vials | 1 | Run Potion healing 24% maximum HP versus 30%; quantity, saved cooldown, 30s cooldown and town/store rules unchanged. |
| `elite_vanguard` / Elite Vanguard | 2 | Promote floor(15% of eligible ordinary nonboss placements); upgrade one-affix Elites to two, retain first affix, duplicates forbidden, existing maximum two. |
| `restless_ground` / Restless Ground | 2 | Arcane Zone/Hexer activation timer 8s→6s; existing 1.2s warning, 3s active duration, radii and shared one-zone/source cap unchanged. |
| `ironclad` / Ironclad | 1 | +15 flat enemy armor on existing stat path, subject to existing armor percentages. No HP multiplier; existing physical mitigation formula remains finite. |

Warden's finite 50% mitigation and Keeper's finite 15% cover multiply with
ordinary armor mitigation; no immunity or additional stacking window. Brute heavy
warnings, Grave Warden's 1.2s transition/cleave and phase-once authority remain.
Skirmisher navigation remains ordinary; promotion excludes Teleporting. Volatile
identity, Pursuer identity and Evade distance/charges/window/recharge are unchanged.
Optional guardians share combat rules and composition; boss summons share combat
rules but retain ordinary summon composition. All five event costs, explicit
payouts and optional status remain unchanged. No class/global progression rebalance.

Town Trial preview shows actual default-seed names, magnitudes, challenge and
reward. Explicit-seed scripts receive actual rules at entry in logs; compact
in-run HUD shows names/challenge/reward. Immutable factual API additions:
`world.mutators()`, `world.mutator_challenge()`, `world.mutator_reward_percent()`.
No future rolls or recommendation helpers. See the maintained
[gameplay/UI reference](../../gameplay/DUNGEON_MUTATORS.md).

## Reward and persistence authority

Completion combat XP percent = **100 + 5 × challenge**, capped at **130**.
Existing once-only kill grants stay unchanged. The run accumulates those raw XP
amounts and successful exit grants exactly one bonus:
`base * (percent - 100) // 100`. Optional combat kills and boss summons count;
explicit event rewards do not. No Gold/material/loot-count/rarity bonus. The
existing normal-level→Paragon overflow and caps apply; no new permanent progression.

Exact controlled successes: base **1,026 XP**, one-value bonus **51** (final
1,077), two-value bonus **102** (1,128), six-value bonus **307** (1,333).
Focused authority test: base 101/challenge six gives 30 once; repeat exit gives
zero additional XP. Level-39 boundary with one normal XP remaining yields one
normal plus 29 Paragon XP; capped Paragon retains zero overflow. Optional Elite
Hunt explicit payout remains exactly 70 Gold at Tier 7.

Active dungeons are not resumed by existing persistence. No new mid-run save,
schema migration, saved timers or mutator history. Town return/death recovery
clears IDs and accumulator and removes resource penalty through normal stat sync.
Potions retain their normal saved stack/cooldown; healing penalties never serialize.

## Controlled and natural measurements

Authoritative receipt: `build/validation/batch-f23/measurements-final-corrected.json`.
24 initialized room encounters plus exact replays: six classes × four profiles.
Held fixed: level 40, rank-one free starters, no gear/allocations/Paragon, combat
seed 16, generated-room seed 42, theme Ashen Catacombs, Purge room (external boss
prerequisite explicitly satisfied), four level-36/Tier-7/Trial-1 F18 enemies,
first enemy Warden+Arcane, existing F18 policy/40s cap. All **24 completed**,
zero deaths/runtime failures. This is encounter completion, not full-floor balance.

Cells are **seconds / damage received**. A=none; B=Ironclad; C=Drought+Thin Vials;
D=Relentless+Elite Vanguard+Restless Ground.

| Class | A | B | C | D |
| --- | --- | --- | --- | --- |
| Warrior | 11.97 / 168.39 | 12.75 / 172.79 | 11.97 / 168.39 | 12.53 / 215.01 |
| Ranger | 10.02 / 177.41 | 10.62 / 187.08 | 10.02 / 177.41 | 10.02 / 224.45 |
| Summoner | 10.52 / 156.75 | 10.52 / 156.75 | 10.52 / 156.75 | 10.52 / 181.37 |
| Knight | 13.47 / 191.84 | 13.47 / 191.84 | 13.47 / 191.84 | 13.72 / 274.94 |
| Barbarian | 13.45 / 201.93 | 15.03 / 217.84 | 13.45 / 201.93 | 13.70 / 284.43 |
| Assassin | 11.32 / 194.05 | 12.75 / 198.44 | 11.32 / 194.05 | 10.67 / 231.22 |

Raw receipt records damage dealt/received, deaths, Potion use, ordinary regeneration,
external generation/spending, Evades, affix/hazard activations, XP/rewards and paths.
Potion use is zero under this policy; sustain behavior is independently asserted.
Summoner ordinary regeneration 84→75.72 under C, spending 24 both; Barbarian
intrinsic generation stays zero and external Fury generation stays 20. This basic
policy leaves C's outcomes unchanged, and the four-member composition permits
zero Vanguard promotions; neither demonstrates broad human balance.

Natural sample: **12/12 full Trial-1 Warrior runs completed**, seeds 0–11,
three per each of four themes, all existing boss-only objectives, unchanged
maintained full-bot policy and tick cap. Frequencies: Relentless 1, Drought 4,
Thin Vials 6, Vanguard 2, Restless Ground 3, Ironclad 1. Canonical combinations:
none 3; Thin Vials 2; Drought+Thin Vials 2; Drought 1; Restless Ground 1;
Drought+Relentless+Thin Vials 1; Vanguard+Ironclad+Restless Ground 1;
Vanguard+Restless Ground+Thin Vials 1. Independent 256-seed selection sanity
frequencies: 66/65/55/46/60/60 respectively. No frequency tuning.

Three-repetition 600-step timing medians (local simulation, not native latency):
none **0.03650 ms/step**, Ironclad **0.03594**, triple **0.03795**. Each has seven
path searches, peak two zones/four effects. Seven-enemy F18/F16 stress receipt
`dense-performance.json`: **0.04718 ms/step**, 11 searches, peak three zones.
All receipts retain zero brains/routes/zones/support/minions/mutators/accumulator
after cleanup. No new per-frame scan, navigation cache or unbounded history.

## Validation and retained retries

Initial collection **4,152**; final complete maintained suite **4,376 passed**,
zero failures/errors/skips, **52.53199s**, four workers, every case exactly once
(`full-final/summary.json`). Focused final **452 passed**. Added 224 tests include
all 20 triples × nine classes, bounded mechanics, rewards, lifecycle and metadata.

All **18 maintained validators passed** in a fresh isolated working directory:
47 headless flows, 51 runtime examples, 23 save layouts, builds/economy/catalog,
controls/example synchronization and generated references. Additional F16/F17/F18/
F19/F20 measurement commands all passed. Historical comparisons: **63 combat
values**, **36 normal layout/currency receipts**, **10 F15 navigation receipts**
match retained maintained receipts exactly (`historical-summary.json`). Full suite
also covers F21 controls and F22 UI; no old assertion, skip, golden or budget changed.

All initial logs retained under `build/validation/batch-f23/`:
- Regression initial: 193 passed/8 failed, missing StatModifier import; corrected
  201 passed.
- F23 initial: 34 passed/2 failed, fixture reversed seed/tier; corrected 36 passed.
- Expanded initial: 178 passed/44 failed, fixture assumed zero-resource Mage/Rogue
  could act immediately, Trial objectives existed, and wrong Paragon constant.
  Corrected fixture waits for existing legal regeneration and asserts actual
  Trial/normal semantics. Next 221 passed/1 failed exposed capped XP reset; final
  legal capped fixture passes in the 452-test group.
- Measurement initial failed on actual Trial objective=None. First corrected
  receipt misclassified cleared room fights because the fixture lacked the boss
  prerequisite; retained as superseded. Completing that initialized prerequisite
  exposed a missing exit object (StopIteration), also retained. Final corrected
  room fixture has the prerequisite and exit, with exact replays and real once-only
  completion bonuses. These are harness corrections, not gameplay tuning.

Final docs/reference and whitespace checks are recorded separately. No native
probe was repeated against the unchanged display-blocked environment. Owner checks
remain: read Trial preview, compare entry roll/HUD/API, observe fast attacks and
unchanged warnings/Evade, inspect six-second zones and Potion healing, complete a
Trial and verify reward message, then town/death/restart cleanup in source and a
future owner-built F23 frozen candidate. No human fairness/readability PASS claimed.
