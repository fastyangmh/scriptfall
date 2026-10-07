# F26 Second Equipment Set Wave

> Historical baseline record. Counts, outcomes and task-scope statements describe
> this report’s original run. Use [the current index](../../README.md) for present rules;
> prior results do not establish current native or gameplay acceptance.

2026-10-07 (Asia/Tokyo). Exactly nine new Sets, eighteen total. Schema 16, API 1.0 and application version retained. No Git/release operations or original user-data writes. F7 remains **E — unresolved**. Native/frozen acceptance remains pending; older candidates do not represent F26.

## Catalog and architecture

The [Set catalog](../../gameplay/SETS.md#f26-second-equipment-wave) lists exact piece identities, bases, thresholds and old/new build directions. Existing nine definitions are unchanged. Stable piece IDs are `<set_id>:helmet/chest/gloves/boots`; all are Rare and use cumulative 2/3/4 thresholds. Equipped distinct slots/instances count only for the owning class. Four armor slots prevent dual four-piece activation; ordinary partial mixing remains legal. Existing tooltip, stash, protection, bulk actions, F13 filtering, enhancement/reroll/value/salvage, F20 base identities and serialization contracts are reused. No new framework, slot, rarity, Talent, Legendary power or progression layer.

| Class | New ID / name | Primer → discounted follow-up | 3-piece utility |
| --- | --- | --- | --- |
| warrior | `ironpromise` / Iron Promise | bulwark → heavy_strike | Bulwark duration +0.5s. |
| ranger | `trailbinding` / Trailbinding | binding_arrow → spacing_shot | Binding Arrow slow duration +0.5s. |
| mage | `pulsekeeper` / Pulsekeeper | arcane_pulse → ice_lance | Arcane Pulse radius +6. |
| rogue | `duelistweave` / Duelist Weave | quick_strike → finisher | Quick Strike range +4. |
| martial_artist | `returninghand` / Returning Hand | counter → turning_sweep | Counter readiness window +0.2s. |
| summoner | `wardcaller` / Wardcaller | summon_guard → directed_ward | Directed Ward duration +0.5s. |
| knight | `oathbreaker` / Oathbreaker | judgment → resolve_wave | Judgment range +6. |
| barbarian | `stillfury` / Still Fury | heavy_swing → fury_surge | Heavy Swing range +4. |
| assassin | `patientedge` / Patient Edge | prepared_dart → precision_strike | Prepared Dart range +6. |

Every 2-piece bonus reduces the named follow-up cost by 10%. Every 4-piece bonus grants one additional 30% cost reduction on that follow-up within 3 seconds after a valid primer, once per 8 seconds. Discounts multiply (combined ×0.63 before other preparation effects). Damaging primers require positive primary damage; Bulwark/Counter/Summon Guard require accepted support actions. Follow-up commitment consumes even on a miss; rejected actions and observations do not consume or prime. Other skills preserve the window. Multihit/AoE primes once; no extra damage/RNG/refund/recursive dispatch occurs. Effects use existing bounded actor statuses and existing cleanup. Counter readiness remains separate from Evade and successful retaliation.

## Interactions, ownership and persistence

108 real sequence fixtures cover nine Sets × zero/A/B/mixed legal level-40 Talent allocations × no power/two class powers. No allocation gates activation. F19 skills are direct follow-ups for Ranger, Martial Artist, Summoner, Knight and Barbarian, and the Assassin primer. Old skills remain primers and follow-ups elsewhere. Wardcaller extends Directed Ward, not Summon Guard, whose buff duration is unused.

Nine fresh-process fixtures preserve exact new membership and transient-free activation. Each performs old A → new B → old A → new B full-preset switching with exact canonical IDs, no duplicated ownership, cleanup and preserved Paragon. Existing F25 preset fixtures independently validate Talent restoration. Nine additional ownership audits cover stash, protection, bulk salvage, off-class behavior and character switching. Nine maintained lifecycle fixtures cover inventory-capacity rollback, successful unequip, reset, transition and death. Catalog-wide existing tests now include all new Sets for +1 through +5 enhancement, reroll identity, sale/salvage and persistence.

## Controlled diversity measurements

54 initialized ten-second cases replay exactly: nine classes × no Set/old four-piece/new four-piece at zero Talents plus new Set A/B/mixed. Level 40, rank-five four-slot skills, attributes, Paragon, armor bases/rolls, seed 16 and scaled tier-3 Grave Warden are held fixed within each class. Full damage received, generated/spent/regenerated resource, allocation, casts, Set/Talent facts, duration, deaths, Potions and Evades are in `build/validation/batch-f26/final-measurements.json`. All 54 cases had zero deaths/Potions/Evades. This policy does not optimize the old/new builds; some old signature skills are absent. It establishes repeatable resource sequencing, not superior balance or natural progression. Set fact totals count opening and consumption separately.

| Class | Damage no/old/new | Resource spent no/old/new | New Set facts |
| --- | --- | --- | --- |
| assassin | 2566.0 / 2566.0 / 2566.0 | 100.3 / 96.9 / 91.579 | 2 |
| barbarian | 2373.4375 / 2373.4375 / 2373.4375 | 93.5 / 88.4 / 91.8 | 1 |
| knight | 2584.194444 / 2584.194444 / 2584.194444 | 127.5 / 121.38 / 117.81 | 2 |
| summoner | 2639.560333 / 2732.323333 / 2639.560333 | 62.9 / 58.31 / 56.61 | 2 |
| warrior | 2539.675 / 2539.675 / 2539.675 | 91.8 / 91.8 / 80.614 | 2 |
| ranger | 2349.699074 / 2349.699074 / 2349.699074 | 95.2 / 86.36 / 88.808 | 2 |
| mage | 2412.99 / 2412.99 / 2412.99 | 115.0 / 115.0 / 109.186 | 2 |
| rogue | 2386.569444 / 2411.840972 / 2386.569444 | 81.6 / 65.45 / 75.939 | 2 |
| martial_artist | 2579.165741 / 2579.165741 / 2579.165741 | 74.8 / 74.8 / 68.408 | 2 |

Mechanical differences: Stormforged multi-target Whirlwind refunds → Iron Promise defense-to-single-spender timing; Volleyguard Multishot → Trailbinding control-to-spacing; Ashwalker repeated fire → Pulsekeeper generator-to-cold; Venomknife poison/Combo → Duelist Weave physical generator-to-finisher; Flowweaver Flow/multihit → Returning Hand Counter-to-cone; Concordant paired Focus → Wardcaller summon-to-Ward; Vigilant block-to-Sanctuary → Oathbreaker offensive Resolve; Tempered calm-to-Berserk duration → Still Fury spender-to-speed without extending Berserk; Wayfarer Mark-to-Step recovery → Patient Edge Dart-to-Precision economy. Direct sequence tests establish a consumed bounded opportunity for every class; the encounter policy does not always consume every available opportunity (notably Barbarian).

## Drop distribution

180,000 deterministic rolls: nine classes × four maintained profiles × 5,000, seed 26. **5,562 Set results**, all eighteen identities; each class is eligible for both old and new Sets. Profile drop chance, rarity context, category weight 4, ordinary RNG and Legendary reservation are unchanged. Counts are a bounded sanity sample, not long-term certification. The separate integrated flow explicitly boosts category weight to 100 and filters only public pickup choices to avoid duplicate/unrelated inventory saturation; generation and run/runtime limits remain unchanged.

| New Set | Old count | New count |
| --- | --- | --- |
| Iron Promise | 307 | 298 |
| Trailbinding | 323 | 278 |
| Pulsekeeper | 325 | 330 |
| Duelist Weave | 270 | 280 |
| Returning Hand | 278 | 300 |
| Wardcaller | 323 | 353 |
| Oathbreaker | 295 | 298 |
| Still Fury | 336 | 320 |
| Patient Edge | 337 | 311 |

Slot counts: gloves 1474, boots 1424, chest 1372, helmet 1292. Full profile/rarity counts are retained in the JSON receipt.

## Validation and limitations

Final complete maintained suite: **4,893 passed; zero failures, errors or skips**, 54.684s, eight workers; every collected case executed exactly once. Final focused tests: **171 passed**, 3.67s. Prior complete receipts are preserved (4,776, 4,884); final production utility correction and lifecycle additions are included in the 4,893 result. All 56 headless flows passed: campaigns 25, mobility 3, natural economy 10, integrated Sets 18 with exact Warrior replay. Also passed: 51 public-runtime examples; 23 representative save layouts; build/rank audit; 50-affix/33-power catalog audit; controls/example synchronization; generated references and links (78 Markdown files, 51 syntax/API checks, 193 snippets). F11 12, F12 36, F19 135, F23 24 controlled plus 12 natural Trial runs, F24 six A/B/A ownership/loadout cases (18 switches) and F25 36 Talent cases passed maintained replay/validation tools. Final F26 matrix: 54 exact replays; 45 exact utility threshold checks. Receipts and initial failure logs are in `build/validation/batch-f26/`.

Failures and corrections are retained under `build/validation/batch-f26/`: initial five one-Set drop expectations, missing Flow fixture, duplicate seeded IDs in preset fixture, Talent-window expiry assertion, and expanded-pool inventory saturation. The collection retry initially used mapping keys instead of equipment values; corrected. Ownership audit adaptation initially assumed Mage was always off-class and then used raising `inventory.get` to assert removal; corrected. No skips, weaker budget assertions, runtime widening, unrelated goldens or production drop tuning. The source audit corrected Wardcaller’s initially unused utility before the final production suite and final matrix.

Quiet local simulation timings, after other validation finished: six runs per class/workload (one warm-up, five measured), 600 steps each; medians in ms/step. Same initialized policy and huge-HP timing fixture; inactive means no commands. These measure the existing on-demand Set framework plus new hooks, without per-frame enemy scans, continuous snapshots or retained hit history. No budgets widened. Earlier concurrent timings remain in the matrix receipts and are superseded for overhead interpretation.

| Class | No Set idle | New Set idle | No Set active | New Set active | Active delta |
| --- | --- | --- | --- | --- | --- |
| assassin | 0.0193 | 0.0253 | 0.0371 | 0.0485 | 0.0114 |
| barbarian | 0.0197 | 0.0241 | 0.0368 | 0.0486 | 0.0118 |
| knight | 0.0202 | 0.0249 | 0.0370 | 0.0488 | 0.0118 |
| summoner | 0.0195 | 0.0240 | 0.0906 | 0.1243 | 0.0338 |
| warrior | 0.0195 | 0.0240 | 0.0369 | 0.0481 | 0.0111 |
| ranger | 0.0190 | 0.0245 | 0.0375 | 0.0494 | 0.0119 |
| mage | 0.0196 | 0.0234 | 0.0390 | 0.0492 | 0.0102 |
| rogue | 0.0194 | 0.0244 | 0.0442 | 0.0558 | 0.0116 |
| martial_artist | 0.0197 | 0.0238 | 0.0372 | 0.0495 | 0.0123 |


Native/frozen checks remain pending. One human checklist: inspect all nine tooltip names/effects and 2/3/4 states; equip/unequip and old/new Set switching; full preset A/B/A including Talent restoration; confirm long text and opportunity timing are readable. Headless font widths are below 468 pixels, but fixtures cannot certify human readability/build balance. No candidate overwrite, desktop blocker reprobe, publication or F27 work.
