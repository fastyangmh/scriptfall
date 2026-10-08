# F16 — Elite affixes and Grave Warden phases

> Historical baseline record. Counts, outcomes and task-scope statements describe
> this report’s original run. Use [the current index](../../README.md) for present rules;
> prior results do not establish current native or gameplay acceptance.

Verified starting state: **3,288 collected tests**, nine classes, application 0.4.0, schema 16, API 1.0, clean worktree. Original player data, scripts, settings, backups and prior candidates were not modified. Fixtures are initialized in memory or use disposable isolated databases. Historical F7 attribution remains **E — unresolved**. Stop at F16; no staging, commits, tags, push, publication, version bumps or candidate rebuilds.

## Architecture and contracts

Four additions join the existing six-ID elite registry, ordinary spawn/stat/reward pipeline and MonsterAI. Existing elites already permit one modifier, or two at Tier 6+/Trial 7+. Tier 1–2 fast/armored placements and explicit optional compositions stay unchanged. Ordinary enemies gain no modifiers. Selection forks the current encounter RNG state, consumes the historical legacy sample on the authoritative stream, and uses the fork to sample distinct F16 IDs with a 50% replacement chance per slot. Duplicate IDs and counts over two are rejected; bosses receive no elite modifiers. Subsequent RNG state and every unreplaced legacy slot remain exact. No combat RNG, additional tier or generalized modifier framework was introduced.

| ID | Timing and bounded state | Damage / response |
| --- | --- | --- |
| `volatile` | Death-position radius 20; 1.2s warning; one resolution, then removal | 1× captured attack power, fire **ground hazard**; leave the circle |
| `warden` | First preparation after 3 engaged seconds; 1s warning, 2s active, 5s recovery | Existing damage calculated once, then halved; wait, switch target or attack through mitigation |
| `pursuer` | First preparation after 3 engaged seconds; 1s warning, 3s active, 5s recovery | 1.6× current movement through existing collision/navigation; base speed unchanged |
| `arcane_zone` | First placement after 3 engaged seconds; radius 20 at legal, currently visible player position; 1.2s warning, 3s active, .5s ticks including activation/expiry; 8s placement cooldown | 1× attack power per fire **ground-hazard** tick; one zone/source; leave the committed circle |

Volatile stores detached death-time damage facts, not the original corpse; a weak-reference test verifies the corpse can be collected while its warning remains pending. It survives roster removal for its remaining warning, but not run teardown. Arcane Zone cancels on source death/removal. Neither damages other enemies or creates secondary death chains. Status timers expire through existing effects; grounded damage, Evade, class defenses, minions and kill attribution use the existing authoritative pipelines.

**Selected boss: existing Grave Warden.** Base HP 180, armor 8, attack power 3, movement 26, melee reach 20, detection 112; stats/primary melee and lifetime six-Skeleton cap are unchanged. Existing summons start after 2 active AI seconds and repeat after 5. Maintained Catacombs boss/campaign fixtures provide a melee/add reference, unlike the existing Ash Tyrant ground-blast identity. Ash Tyrant remains unchanged.

Phase 1 is exact prior behavior. At the first engaged update with **HP ≤ 50%**, one transition emits factual visible feedback and pauses actions for **1.2s**, with no immunity, heal, kill, reward or mark removal. Phase 2 adds a fixed **36-unit** boss-origin circle with **1.2s WARDEN CLEAVE** warning, then one **2× attack power physical direct hit** against player/minions inside the circle with LOS. Movement, ordinary attacks and summon clocks pause during transition/cleave preparation. Ordinary behavior resumes through **6s cleave recovery**. Death cancels preparation. Add timing/counts can consequently differ from the reference, while each actual death retains its original reward contract.

`world.hazards()` exposes only currently visible committed geometry, remaining simulation time, type, duration and label; `ARCANE ACTIVE` describes active lifetime. Visible entity effects expose warning/active protection, pursuit and phase facts. No future RNG, hidden cooldown or dodge direction is exposed. The UI shares these observations and adds affix colors/status/phase labels. Mechanically the new damage warnings provide **1.2s** before resolution; headless timing does not establish native readability, fun or human fairness.

## Class, navigation, reward and persistence integrity

Evade retains its .2s qualifying direct-hit window: it can avoid the cleave, but cannot negate persistent ground hazards, remove zones, cancel phases or interrupt recovery. It grants no Resolve, Counter or Measured Step successful-hit effects. Shield Guard only mitigates eligible frontal physical direct cleaves and generates existing bounded Resolve; fire hazards remain excluded. Eligible Berserk damage retains the **1.2×** drawback; hazards retain exclusions. Valid Assassin marks survive phase transition. Counter and minion damage/targeting/owner attribution remain the existing contracts. Normal movement and ranged attacks provide legal responses without a required class.

Pursuer uses movement effects and the existing Navigator without clearing routes on speed changes; boss preparation clears only that source route when stopping movement. Four-neighbor A*, collision, door/fog rules, stale-waypoint cleanup and **0.25s unchanged failed-search cadence** remain authoritative. Ground cleanup reuses the existing ownership reconciliation; no extra global entity poll, hazard-aware routing or global route cache was added. State is proportional to current elite sources, one current zone/source, and bounded pending Volatile deaths. After removal/teardown, brains/routes/ground effects return to zero. Current-roster corpse brains retain only the existing F15 bounded dead-state policy.

Exactly-once death handling alone drives XP, Paragon XP, loot, Purge and optional completion. Phases/affix windows are not kills. Focused tests cover repeated death observations, minion final hits, Paragon at cap and optional Volatile completion without Purge increments. Combat state was already transient: no telegraph/window/zone/phase persistence, migration, schema or API version change; save layouts remain valid.

## Controlled measurements

Authoritative evidence: `build/validation/batch-f16/measurements-completion.json`. **38 exact replays**: four affixes × Warrior/Ranger/Summoner/Knight/Assassin, three requested Warrior pairs, and prior/Phase-1/full Grave Warden for all five policies. Seed 16; initialized level-20 rank-one starters, no gear/attributes/Paragon, canonical level-40 Tier-3 enemies. Elite policies wait 5s before attacking to activate mechanics; observations include 2s after source death and have a 40s cap. Summoner uses Guard, Knight uses Shield Guard, Assassin uses visible-warning Evade. These are initialized duels, not natural progression or full-floor clears. All 38 source fights complete; zero player deaths.

| Warrior source | Observation seconds | Damage dealt / received | Source deaths / XP / loot objects |
| --- | ---: | ---: | --- |
| volatile | 7.617 | 87.000 / 21.404 | 1 / 382 / 4 |
| warden | 8.217 | 87.000 / 17.616 | 1 / 382 / 4 |
| pursuer | 7.617 | 87.000 / 17.616 | 1 / 382 / 4 |
| arcane_zone | 7.617 | 87.000 / 28.979 | 1 / 382 / 4 |
| volatile + pursuer | 7.617 | 87.000 / 21.404 | 1 / 382 / 4 |
| warden + arcane_zone | 8.217 | 87.000 / 36.554 | 1 / 382 / 4 |
| pursuer + arcane_zone | 7.617 | 87.000 / 28.979 | 1 / 382 / 4 |

Each elite receipt records activated warnings/windows, attempts by damage category, damage, deaths, Evades, Guard, duration, objective progress, XP, loot, navigation searches and cleanup. Peak current source zones are one. The Summoner hazard and final-hit checks separately verify minion damage and owner credit.

| Boss policy | Prior seconds / damage received | Phase-1-only seconds / received | Full phases seconds / received |
| --- | ---: | ---: | ---: |
| warrior | 15.950 / 170.133 | 15.950 / 170.133 | 14.750 / 140.862 |
| ranger | 13.417 / 101.971 | 13.417 / 101.971 | 11.017 / 76.478 |
| summoner | 10.950 / 0.000 | 10.950 / 0.000 | 9.717 / 14.567 |
| knight | 21.033 / 141.830 | 21.033 / 141.830 | 21.033 / 145.053 |
| assassin | 17.700 / 151.500 | 17.700 / 151.500 | 15.750 / 126.250 |

All five Phase-1-only dictionaries equal the read-only HEAD AI reference, except the explicit mode label. Full encounters transition once and exercise the cleave; Summoner records two target attempts for one player/minion cleave. Assassin uses two Evades in the full fight. Boss/objective credit is once; total XP/loot may differ because preparation pauses change real add spawns/kills, not reward multiplicity. All receipts retain the actual totals.

Performance: 600 fixed simulation steps, five repetitions, median cost including bounded state sampling in each arm; no rendering/disk. Baseline is an existing armored elite. Absolute local costs below do not claim a universal speedup. Volatile is alive in this fixed-step arm; its triggered Warrior duel separately measures death capture/resolution at **0.031486 ms/tick**, peak one hazard.

| Scenario | ms/step | Searches | Peak effects / hazards | Retained brains / ground / routes |
| --- | ---: | ---: | ---: | --- |
| baseline | 0.012728 | 1 | 0 / 0 | 0 / 0 / 0 |
| volatile | 0.012527 | 1 | 0 / 0 | 0 / 0 / 0 |
| warden | 0.013247 | 1 | 1 / 0 | 0 / 0 / 0 |
| pursuer | 0.013137 | 1 | 1 / 0 | 0 / 0 / 0 |
| arcane_zone | 0.014211 | 1 | 0 / 1 | 0 / 0 / 0 |
| combined | 0.014527 | 1 | 1 / 1 | 0 / 0 / 0 |
| boss_phase1 | 0.018929 | 3 | 0 / 0 | 0 / 0 / 0 |
| boss_phase2 | 0.016799 | 2 | 2 / 1 | 0 / 0 / 0 |

F15 measurement replay (`navigation-completion.json`) keeps all ten entity/health/event receipts, search counts, heap-pop work, route-cell totals and peak routes/waypoints exact. Unreachable eight-source pursuit still makes **320 searches / 4,800 requests / 11,200 heap pops**; Pursuer-specific focused checks bound retries while its speed window starts/ends. No runtime budgets or golden tolerances changed.

## Validation and retained corrections

Final focused command: `.venv/bin/python -m pytest -q tests/test_f16_encounters.py tests/test_boss_counterplay.py tests/test_f14_evade.py tests/test_f15_navigation.py` — **134 passed**. There are **34 new F16 cases**, plus four additional cases from the existing registry-parametrized elite test. The only preexisting expected inventory change adds the four IDs to the exact registry assertion; unrelated expectations are untouched.

Final complete command: `.venv/bin/python -m tools.run_tests --workers 4 --timings build/validation/batch-f16/full-suite-accepted/full.xml --output build/validation/batch-f16/full-suite-completion-retry`. **3,326 passed**, zero failures/errors/skips; four zero worker exits, every collected case executed exactly once, **47.38s**. Final JUnit/summary receipts are in `full-suite-completion-retry/`.

Fourteen isolated maintained validators (`maintained-completion/summary.json`) all exit zero: **47 headless flows** (25 campaigns + 3 mobility + 10 natural economy + 9 Set/economy), **51 examples**, **23 save layouts**, generated API/controls, example synchronization, **15 strategy fixtures**, **6 build fixtures**, and F11/F12/F14 replays. `comparisons-completion.json` confirms **73 historical combat dictionaries** exact (15 legacy + 12 F11 + 36 F12 + 10 F14), ten navigation receipts/work exact, plus five Phase-1/reference comparisons.

Initial failures and bounded corrections are retained under `build/validation/batch-f16/`; no skips, relaxed assertions or widened budgets:

- First focus command named a nonexistent `test_navigation.py` (zero tests); retry used the maintained `test_f15_navigation.py`.
- First broad focus: 198 passed / one failure exposed a detached pending boss warning after death. Clear its state before releasing the brain; existing assertion retained.
- First F16 run: 19 passed / four fixture access errors (`_routes` vs `routes`, `kind` vs `type`). Corrected those fixture reads.
- First interaction run: 28 passed / one fixture expectation used 1.25 rather than existing Berserk 1.2. Corrected to the authoritative existing contract.
- First complete runner request used a nonexistent timings input (no workers executed). Retry supplied a verified prior XML. Subsequent complete runs passed 3,321, then 3,324 after three added checks. Final source/fixture changes justify the last complete run.
- Initial elite duels killed sources before activation; retained receipts are superseded by declared 5s warmup measurements. State review found manual boss ID 101 had not advanced the allocator, causing first-add ID reuse; fixed both new fixture allocators and reran all 38 receipts. `measurements-completion.json` is authoritative. Earlier evidence is retained, not overwritten.

- Arcane expiry/Counter regression initially failed because old-zone cleanup removed a newly created Volatile warning. Cleanup now removes only the resolved zone and stops live-source pulses after death; the focused test passes.
- A final perception fixture initially assumed a world visibility range greater than the actual 112 units; the final initialized fixture uses a configured enemy detection range of 64 within world visibility. The explicit range guard passes without changing canonical enemy behavior. The initial focused probe failed, and its already-started complete run retained **3,325 passed / one failed**, zero errors/skips. Corrected focused retry: **134 passed**; final full retry: **3,326 passed**. These receipts remain preserved.

## Native/frozen pending

No unchanged display blocker was reprobed and no integration candidate was rebuilt or overwritten. The prior candidate predates F11–F16 and cannot certify this feature. Native owner checklist: identify all four elite cues; inspect warning/active-state differentiation and circle timing; observe Grave Warden transition/cleave/recovery; try normal movement plus Evade/Guard and minion hazard interactions; verify death/run cleanup. Human readability/fairness and frozen acceptance remain **pending**.
