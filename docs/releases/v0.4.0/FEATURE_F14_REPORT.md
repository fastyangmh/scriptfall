# F14 — Universal Evade / Dodge

> Historical baseline record. Counts, outcomes and task-scope statements describe
> this report’s original run. Use [the current index](../../README.md) for present rules;
> prior results do not establish current native or gameplay acceptance.

Implemented from a clean worktree: nine classes, application 0.4.0, schema 16,
API 1.0. Prior F13 receipts report 3,199 tests; F14 adds focused action coverage.
No Git/release mutations, version changes, original user-data writes or integration
candidate builds. Historical F7 attribution remains E — unresolved.

## Contract and integration

All classes receive **40-unit maximum displacement**, **0.20-second window**,
**2 charges**, **sequential fixed 4-second recharge**. Spending charge two leaves
charge one's deadline unchanged. No haste/CDR/stat/gear scaling. Town allows use
and simulation-time recharge. Evade is outside the four skill/passive slots.
The existing skill-cooldown dictionary cannot model a charge pool; a bounded
transient state advances alongside it with the same simulation delta.

**C toward the world pointer** submits the same `Evade(dx, dy)` command as
`player.evade("east")` or `player.evade((dx, dy))`. Vectors normalize, including
diagonals and extreme finite magnitudes. Zero/nonfinite direction, dead player,
active window, empty pool and fully blocked movement reject without cost. A pointer
outside the world viewport submits invalid direction, never an automatic fallback.
Frozen `player.evade_state` contains charges/max_charges, next_charge_seconds,
active, distance, window_seconds, recharge_seconds and status.

Reuses `_move`'s two-unit axis sweeps and three-unit terrain clearance. Walls,
closed doors, map bounds and undiscovered tile centers stop/slide the displacement;
partial movement consumes one charge, fully blocked movement consumes none.
Only normal discovery runs afterward. Displacement is fixed despite haste/slows;
harmful statuses remain. Only player navigation/pursuit is cleared; minions and
AI state remain intact. Later FIFO movement/attack commands may resume normally.

The window is **[start, start + 0.20s)**, using the existing 1e-9-second timer
boundary tolerance. Each tick advances timers/DoT, then drains commands FIFO,
then resolves ordinary movement and enemy attacks. Accepted Evade therefore wins
against incoming enemy hits later on that tick; prior damage is never undone.
Exact expiry lands normally. Movement completes immediately and the window
continues; multiple qualifying attacks can dodge without additional charges.

Living, owned hostile enemy direct hits against the living player qualify,
including direct specials and elemental damage. DoT, persistent hazards,
self/friendly/invalid sources, event HP costs and scripted health mutations do not.
Avoidance resolves before damage/RNG, Counter, Guard, Berserk incoming modification
and successful-hit procs. Enemy attacks/recovery are consumed normally. Zero damage,
no attacker healing/slow/retaliation/resource benefit; one `evade_dodged` outcome
redacts unseen sources. No incoming attack prediction or fog information is exposed.

Current casts and basic attacks commit immediately: no general pending cast/channel
lock exists to interrupt. Movement, Guard, Berserk, Mark preparation and minion
orders permit Evade, without canceling/refunding skills. Guard geometry follows
normal position rules; dodges grant no Resolve or Guard powers/Sets. Berserk and
its later incoming drawback persist. Mark persists; no Measured Step effects fire.
Counter remains armed without triggering. Summoner orders/positions persist until
normal updates. Ranger/Mage mobility remains separate.

Charges/recharge survive map changes, matching ordinary skill cooldowns. Map
transitions (including rejected portal interactions), training reset, death,
character binding switch, restart and host teardown clear windows without refilling
the old pool. Training deliberately preserves charges despite resetting skill
cooldowns, preventing repeated service cleanup from granting charges. Fresh process
load/restart starts full, as non-persistent skill cooldowns do. Presets, attribute
and Paragon resets do not touch Evade. No saved representation or migration; active
windows never load. Python pause/stop alone does not cancel a manual Evade.

Compact world HUD: charge count, seconds to next charge, brief dodge/rejection text
and an original outline ring. Existing focus routing owns text/modal/editor keys;
one press triggers once, repeated unavailable input does not spam notifications.
Generated controls/API and gameplay/class/scripting docs updated; no additional
public example needed, and no player.py overwritten.

## Controlled evidence

Initialized level-20 rank-one starters, no gear/allocated attributes/Paragon, seed 7,
eight canonical full-HP level-40 Tier-7 Skeleton Archers in the fixed combat room;
unchanged monster stats/attack timings. Same fixture per arm, 30s maximum. Level
remains 20 throughout. Conservative offline policy uses ordinary visible position,
reach and current cooldown facts, attacking then explicitly stepping perpendicular
to a visible ready attacker. It is a validation controller, not automatic gameplay
or new API. Every arm completes with zero failures/deaths and exact replay.

| Class | Damage dealt none / Evade | Damage received none / Evade | Duration none / Evade (s) | Attempts / accepted / rejected / consumed | Avoided hits | Recharge busy fraction |
| --- | ---: | ---: | ---: | --- | ---: | ---: |
| warrior | 696.00 / 696.00 | 148.87 / 109.17 | 9.567 / 10.050 | 3 / 3 / 0 / 3 | 18 | 0.9983 |
| knight | 696.00 / 696.00 | 174.33 / 127.12 | 10.167 / 10.617 | 3 / 3 / 0 / 3 | 18 | 0.9984 |
| barbarian | 939.60 / 939.60 | 266.03 / 214.30 | 15.333 / 16.033 | 5 / 5 / 0 / 5 | 17 | 0.9990 |
| assassin | 885.83 / 885.83 | 166.64 / 89.41 | 8.700 / 8.600 | 3 / 3 / 0 / 3 | 17 | 0.9981 |
| ranger | 968.75 / 937.50 | 155.93 / 98.48 | 8.417 / 7.317 | 2 / 2 / 0 / 2 | 5 | 0.9977 |

No-Evade arms attempt/accept/reject/consume/avoid zero and have zero recharge busy
fraction. Busy fraction is the average fraction of simulation steps with a missing
charge (the sequential recharge timer running). Damage totals include ordinary
overkill; dodged hits consume no damage RNG, so downstream critical rolls may differ.
These initialized fixtures demonstrate survival/positioning, not natural-progression
balance or a requirement to increase DPS. All ten result dictionaries replay exactly.

## Performance

Final isolated receipt: `build/validation/batch-f14/measurements-accepted.json`.
Timer/action kernel (1,200 simulation steps, median of five runs): no input
0.00004990 ms/step; repeated Evade 0.00012493 ms/step;
amortized addition **0.00007503 ms/step**. With 64 direct enemy hits per
step, no input **0.7571 ms/step** versus repeated Evade
**0.7224 ms/step**: dodges skip normal damage/proc calculation.
The controlled encounters' complete simulation tick means span 0.0197–0.0227 ms.
These are local in-memory simulation/kernel costs, excluding rendering, disk saves
and native/frozen behavior; microbenchmark differences are not universal speedups.

No new full-world polling, frame snapshots, attack-ID history or retained enemy
objects. Charge/window state is constant-sized; avoidance checks occur only at the
existing authoritative hit entry point. Existing hostile membership validation
remains per hit, and feedback uses the bounded event buffer. No budgets widened.

## Validation and retained retries

Final complete command:
`.venv/bin/python -m tools.run_tests --workers 4 --output build/validation/batch-f14/full-suite-complete-retry`

**3,261 passed**, zero failures/errors/skips; every collected case executed once.
**61 F14 tests**, plus one Programming Window focus test; final focused controls/
window/action check **129 passed**. Eleven maintained validators cover **47 headless
flows** (25 campaigns, three mobility, ten natural economy, nine Set/economy),
**51 examples**, **23 save layouts**, **15 ranked build fixtures**, **112 skills ×
ten ranks**, **50 affixes / 33 powers**, generated API/controls and example matching.
Exact preceding F13 comparisons preserve **15 legacy combat**, **12 F11** and
**36 F12** result dictionaries. No golden changes or widened runtime budgets.

Retained failures and retries under `build/validation/batch-f14/`:

- `focused-initial.txt`: 99 passed / two failed, from incorrect StatusEffect and
  Application fixture constructors. Correct constructors preserve the assertions.
- `focused-retry.txt`: 122 passed / one failed; Blood Altar fixture was not in a
  dungeon. Corrected to real generated dungeon context; `focused-final.txt`:
  125 passed, then `focused-polished.txt`: 127 passed.
- `full-suite-final/`: 3,259 passed before the final two lifecycle tests.
- `focused-complete.txt`: 128 passed / one failed; portal rejection fixture was
  actually within interaction range. `full-suite-complete/`: 3,260 passed / the
  same one failure. Corrected fixture to an explicitly distant tile; final focused
  retry 129 passed and complete retry 3,261 passed. No assertions weakened/skips.
- Initial measurement receipts remain: early custom melee fixture measured
  positioning but no dodges; canonical ranged comparisons replaced it. Scaled
  enemy HP initialization and bounded-history accounting were corrected; the
  accepted measurements use full canonical HP and per-resolution scalar totals.

Gameplay/API/control documentation and whitespace checks pass. Source changes
stopped before the final complete suite; report/receipt completion follows checks.

## Native/frozen acceptance

**Pending.** No unchanged display blocker reprobed, no existing integration
candidate rebuilt/overwritten. The old candidate cannot prove F14 acceptance.
Instant displacement, a small outline ring and brief HUD text remain placeholders;
automation does not establish human readability, pointer ergonomics or frozen UX.

With disposable data on a usable desktop, then a separately manually prepared F14
candidate:

1. Press C toward cardinal/diagonal world pointers; test wall sliding, closed doors,
   narrow passages, fog edges, map bounds and fully blocked/zero directions.
2. Observe 2→1→0 charges, sequential four-second recharge, brief window/dodge ring
   and rejection feedback without repeated notifications.
3. Compare direct enemy hits during/after the window with DoT/hazards; verify
   Guard/Counter gain nothing from dodges and Mark/Berserk/minions remain correct.
4. Type C in Programming, modal text/search/preset fields and inactive windows;
   verify no gameplay action, then return and make a fresh game press.
5. Check death, portal/failed portal, training reset, character switch and process
   restart: no retained window, no cleanup refill, full new-process pool.

Stop at F14; no F15 or Git/release operations performed.

