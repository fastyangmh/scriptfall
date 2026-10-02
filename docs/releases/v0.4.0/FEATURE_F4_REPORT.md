# Feature F4: Summoner core gameplay

## Baseline and boundaries

HEAD `afe6b350943c8a400eb01742686a63fa8ddbbe05`; actual initial index and working
tree were clean (receipts under ignored `build/validation/batch-f4/`). F3 report
and implementation verified: shared normal/Paragon XP, level 40 plus Paragon 0–20,
four capped nodes, town transactions, preserved preset Paragon and schema 14.
Version remains **0.4.0**, API **1.0**, schema **14**. Class IDs and ranked builds
are catalog-validated strings/JSON; no schema migration is required. No Git/release
operations, original save/script writes or released-artifact changes occurred.

## Class, resource and attributes

Exactly one class, `summoner` / Summoner. Mana: 100 base, +3 per normal level,
9/second regeneration. Base HP 80, Intelligence 12, armor 4, attack power 8 before
common primary conversion, movement 85, critical chance 5%. Growth per normal
level: +8 HP, +3 Intelligence, +3 maximum Mana, +1 attack power.

Four actives: Spirit Bolt (free level 1, 2 + .8×AP lightning, range 110,
0 Mana/.7s), Summon Guard (free level 1, 24 Mana/4s), Summon Spirit (learn at
level 3, 30 Mana/5s), Spirit Ward (learn at level 5, owner +14 armor for 3s,
18 Mana/10s). Three learnable passives: Mana Discipline (+.6 Mana/s), Bound Vigor
(+4% minion HP), Spirit Training (+4% minion AP) per rank through five, half
increments thereafter. Existing active rank damage/duration/cost/CD tables apply.
Two Skill Points per level, existing rank 1–10 costs/gates and four shared slots.

Allocated points retain common +1 attribute and primary Intelligence +.5 AP.
Additional allocation-only contributions: Strength +2 HP/+ .25 armor;
Dexterity +.002 critical chance; Intelligence +1 Mana/+ .1 Mana/s. Five prior
profiles unchanged. Equipment, crafting/economy, normal dungeons, Trials, resets,
Paragon and presets use existing systems. No new Legendary powers or Sets;
Summoner Legendary loot rolls yield ordinary Rare gear instead of failing or
borrowing another class's powers.

## Owned actors, stats and four-slot policy

Separate transient friendly collection; explicit character identity, owner actor
reference, unique entity ID, source skill and terrain/map/run lifetime. Never
inserted in enemies. **3 total / 2 of each type**, unchanged across ranks.
Guard: melee physical, reach 18, .9 attacks/s; spirit: ranged lightning, reach 90,
.75 attacks/s. Both speed 90, zero critical chance, no equipment/inventory.

Permanent owner H=maximum HP, A=AP, R=armor; K=1+.08×(summon rank−1):
Guard HP=(45+.45H)K, AP=(3+.45A)K, armor=6+.35R.
Spirit HP=(28+.25H)K, AP=(4+.55A)K, armor=2+.15R.
Explicit minion passives multiply resulting HP/AP once. Live rank, gear,
attributes and Paragon refresh values; existing HP only clamps, never heals.
Temporary owner buffs, elemental/critical/speed modifiers and combat procs do not
transfer. Permanent owner calculation caches its modifier signature; no per-minion
owner snapshots. Minion attacks call central damage directly, without owner
Legendary/Set hooks or recursive passive procs.

Summons validate learned/equipped/unlocked, cooldown/resource, caps and adjacent
visible discovered standable floor with clear geometry and actor/NPC separation.
No legal space/cap means clear rejection with no spending, replacement or spawn.
Source removal dismisses actors only after successful build/preset save; rollback
preserves build, vitals and minions. Saving a recipe alone changes no minions.
Build/reset commands now have transaction persistence hooks, matching presets.

## Orders, combat and observations

G explicitly focuses the enemy under the pointer; H regroups. Python equivalents:
`player.focus_minions(target)` / `player.regroup_minions()`, shared commands.
No instant damage/healing/resource refill/stat buff/CD reset/teleport. Regroup
suppresses attacks until focus resumes. Follow/engage selects nearby owner-visible
live enemies by distance then ID. Known-floor navigation uses existing pathfinding,
closed-door geometry, cached routes and actor separation. Failed paths idle/retry;
planning interval .25 seconds per actor. Minions never discover rooms/open doors.

Normal enemies choose nearest eligible player/minion with line of sight; no-minion
behavior unchanged. Elite on-hit effects apply to the struck actor. Boss ground
and mauler/cantor special aims remain owner-targeted. Hostile summon rewards are
unchanged. Minion hits retain their actor source, but hostile death rewards enter
the owner's existing once-only loot/XP/Paragon pipeline. Friendly deaths award
nothing, never produce player deaths or complete runs.

Immutable `player.minions()` reports ID/type, owner ID, HP/max HP, source skill,
state/order and permitted position/target. Hidden position/target is None. Events
use fog-safe IDs; HUD shows counts, health markers, orders and rejection feedback.
Build panel shows ranked summon scaling/cost/cooldown. Existing Mage/icon manifest
aliases and original geometric markers are placeholders, with no asset subsystem.

## Lifecycle and persistence

Clear actors/routes/orders on owner death, map/run transition, town training reset,
runtime replacement/character restart and teardown; reconcile invalid/detached
owners and removed source skills. Effects/damage are synchronous; no late minion
callbacks survive discarded runs. Active HP/position/order/AI never serialize.
Load/save/preset contents never auto-spawn actors. Presets preserve Paragon.
Town training targets only the immortal enemy dummy; service NPCs are ineligible,
and dummy damage yields no XP/Gold/loot.

## Strategies and measurements

Public API strategies, seed 123; fresh is natural level 1→5. Guard/mixed are
initialized level 10, high initialized level 40; rank-one legal builds, no gear.
Guard slots: Bolt/Guard/Bound Vigor/Ward. Mixed/high: Bolt/Guard/Spirit/Training.
All four completed; high is normal tier 7 with the full allowed cap. No player or
minion deaths and zero resummons in these samples; final minion/enemy counts zero
on return. These samples do not establish campaign pacing or human balance.

| Fixture | Ticks | Player/minion damage | Player/minion received | Mana spent | Focus/regroup | Peak | Callback ms/call / simulation ms/tick |
| --- | --- | --- | --- | --- | --- | --- | --- |
| fresh | 4399 | 681.8 / 58.2 | 55.1 / 8.8 | 48 | 24 / 8 | 2 | 0.369 / 0.065 |
| guard | 3661 | 780.0 / 35.5 | 25.0 / 3.4 | 48 | 20 / 8 | 2 | 0.373 / 0.064 |
| mixed | 3517 | 624.0 / 175.3 | 22.4 / 0.0 | 84 | 17 / 8 | 3 | 0.367 / 0.076 |
| high | 3595 | 1960.8 / 747.3 | 62.7 / 13.0 | 84 | 19 / 10 | 3 | 0.396 / 0.085 |

Same seed/level/slots/tier without summoning: guard and mixed both completed in
3,697 ticks, 811.2 player damage, 29.1 received, zero Mana spent. Timing receipts
include those controls; sub-millisecond timings are host samples, not native/frozen
performance certification. Three-minion samples used bounded plans and stat refreshes;
events retain the existing 512 cap, routes at most one per live actor. Source
removal, death replacement, unreachable geometry, fog, passive/rank/gear updates,
rollback and actual save/reload have focused tests. No deadline interruption was
counted as combat defeat; accepted .1s scripting budget and tick limits unchanged.

## Validation and failures/retries

Prior reported full baseline: 2,169. Added catalog-parametrized cases plus 25
focused F4 cases yield **2,263 tests**. Complete command:
`.venv/bin/python -m tools.run_tests --output build/validation/batch-f4/final-verified`.
Final result: 2,263 passed, zero failures/errors/skips, every collected case exactly
once. `pytest` is the fast focused route; it does not replace the complete suite.

Maintained commands `.venv/bin/python -m tools.<module>`:
`campaigns` 25, `mobility_parity` 3, `natural_economy_campaigns` 10,
`set_economy_scenarios` 5: **43 flows pass**. `validate_examples` **42**,
`save_layouts` **23**, `build_audit` **15 replay fixtures / 91 skills×10 ranks**,
`catalog_audit` **50 affixes / 25 powers**, `check_docs`, `controls_docs --check`
and `git diff --check` pass. Save/reload/preset A→B→A additional F4 fixtures pass.
**15/15 five-class fixed gameplay dictionaries match actual initial HEAD**.
New catalog metadata is intentional: seven Summoner skills, summon_type/power
fields, three API methods, two bindings and five placeholder sprite aliases.
Historical old-skill hash excludes only new default metadata and new skills;
its recorded pre-F2 digest remains unchanged.

Retained initial failures: smoke event payload used reserved `type` (corrected to
minion_type); focused 17 pass/5 failures used town-only build actions in a training
fixture (corrected fixture; combined 567 passed). Initial complete suite:
2,180 pass/47 failures/11 errors, mostly missing API catalog descriptions plus
old roster/point-count assumptions, no Summoner Legendary pool, new metadata hash,
and missing asset aliases. Retry: 2,259 pass/one failure (manifest content check).
Added declared placeholder aliases. Focused 199 pass/one failure attempted to
patch a frozen terrain instance; patched its class instead. Measurement first
invocation used nonexistent `skill_catalog`; corrected to `available_skills`.
One asset-edit command had a quoting SyntaxError and made no edits; rerun via a
literal script. Subsequent complete 2,263 passed; final live-target guard was then
added and the complete suite rerun. No assertions/budgets removed for green.

## Native/frozen acceptance and limits

One desktop check: **The video driver did not add any displays**. Verified existing
`--user-data` / `SCRIPTFALL_USER_DATA` isolation in paths/parser; no source GUI
launch or frozen interaction claimed. Native/frozen acceptance remains pending.
On a working display use `.venv/bin/python -m scriptfall --user-data
<fresh-isolated-directory>`; separately repeat on a compatible frozen candidate:
Summoner creation; guard/spirit casting and cap/placement rejection; G pointer focus
and H legal regroup; movement/readability/health HUD; attribute/Paragon/build/preset
changes and dismissal; save/quit/Continue with zero restored minions; Programming
Window focus and typing isolation. Released artifacts were not overwritten.

Four-actives/three-passives is intentionally below older-class content parity.
No third summon, Legendary/Set support, minion gear, permanent progression, offline
combat, new difficulty or production art. Balance coefficients are provisional;
strong ranged owner attacks can make guard damage small, and corridors can delay
actors. Native readability, sustained high-tier/Trial balance and human acceptance
remain unverified. Work stops at this playable Summoner core.
