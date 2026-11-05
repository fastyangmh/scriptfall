# Class combat mechanics

All nine classes share two Skill Points per level, ranks 1–10, a 5×5 gem board
and four quick bindings, equipment and the same validated manual/Python commands. This guide explains
resource and timing rules; [Builds](BUILDS.md) covers slot choices, attributes and
presets, and [Skills](SKILL_SYSTEM.md) covers ranks and universal Evade.

The gameplay sidebar shows class status and effects without covering the scene.
Hover-wheel scrolls the complete live text; **M** opens paused World details.
**B** opens Skills in the Character workspace. Keyboard combat uses held arrows,
selected targets and last facing; **Shift+skill** explicitly uses pointer aim.
See [Controls](../controls/CONTROLS.md) for targeting priorities and remapping.

## Damage types and defenses

Physical damage uses armor; fire and cold damage use fire resistance and cold
resistance respectively. Each uses the multiplier `100 / (100 + defense)`.
Lightning and poison have no corresponding resistance field and do not use those
three defenses. Other eligible defensive mechanics still apply under their own
rules. Skill coefficients, costs, area, timing and status interactions differ, so
the damage type alone does not determine a build's damage or survivability.

## Warrior, Ranger and Mage

| Class | Primary attribute | Base resource / regeneration | Core choices |
| --- | --- | --- | --- |
| Warrior | Strength | 60 Rage / 5 per second | Melee generation, area spending, short approach and defensive/buff windows. |
| Ranger | Dexterity | 80 Energy / 8 per second | Ranged single-target, cone and ground attacks with validated repositioning. |
| Mage | Intelligence | 100 Mana / 10 per second | Elemental damage/control, short-range Mana generation and teleportation. |

These classes have ten actives and nine passives each. Their four starter skills
are free rank-one grants. Equipped passives and optional powers/Sets change the
shown preparation values; ordinary Mage attack still spends Mana. See the
[core skill tables and rank milestones](BUILDS.md#core-active-choices) and
[sequencing choices](BUILDS.md#sequencing-and-positioning).

## Rogue

Dexterity melee class: 88 base HP, 70 Energy, 9 Energy/second, 108 movement speed,
18% base critical chance. Per level: +9 HP, +3 Dexterity, +1 attack power.
Quick Strike and Poison Blade generate one Combo Point on a successful hit,
up to 3. Finisher requires at least one point, consumes all points on a hit and
multiplies ranked damage by `1 + 0.75 × points`. Empty/rejected casts generate
no points. Energy costs and cooldowns prevent unrestricted finisher/poison spam.

| Active | Rank-1 facts |
| --- | --- |
| Quick Strike | 0.5s cooldown, 4 Energy, 0.85 × attack, melee range 20, +1 point |
| Fan of Knives | 3s, 20 Energy, 1.1 × attack, radius 42 |
| Shadowstep | Level 6; 5s, 10 Energy; visible target within 70; validated approach |
| Finisher | 1.8s, 18 Energy; 0.8 × attack before point scaling; range 22 |
| Poison Blade | 2s, 14 Energy; 0.65 × attack plus four-second poison; range 22; +1 point |
| Poison Trap | Level 6; 5s, 24 Energy; range 65, radius 36, lifetime 6s; poison |

Foundational class passives: Deadly Precision (crit chance/damage), Venom Mastery
(poison potency/duration), Toxic Momentum (refund when hitting already poisoned
victims, capped at half the paid cost), Energy Discipline (regeneration), Opportunist (isolated visible
victim), Prepared Traps (damage/radius/lifetime), Elusive Steps (temporary armor
after mobility). Shared Endurance remains available.

Poison has **one stack**. Each application replaces potency and refreshes duration
while preserving the existing tick phase. Ticks occur each simulation second,
including a tick on the expiration boundary. Tick damage snapshots attack power
and ranked poison multiplier at application; it does not crit or consume RNG.
Poison damage has an equipment affix; generic attack power,
Dexterity, crit, speed and resource affixes remain useful.

Traps are authoritative simulation objects, capped at two (oldest replaced),
arm after 0.5 simulation seconds, and expire after their ranked lifetime. Placement
requires visible discovered walkable floor with clear geometry. A trap triggers
only on currently visible enemies within its radius with clear trap-to-target
geometry. Trigger deals one area hit and applies poison to survivors. There is
no hidden-enemy detection. Own trap views reveal no enemy positions or decisions.

## Martial Artist

Dexterity melee class: 105 base HP, 60 Spirit, **zero intrinsic idle regeneration**,
103 movement speed, 10% base critical chance. Per level: +10 HP, +3 Dexterity,
+0.5 armor, +1 maximum Spirit. Generic equipment regeneration remains applicable.

Jab restores Spirit on successful hits. Alternating successful Flow-tagged
techniques gain one Flow, up to 3, and restore 2 Spirit when Flow actually rises.
Repeating the same technique refreshes Flow's 2.5-second timer without raising
Flow. Empty casts generate neither Flow nor Spirit. Spirit Burst consumes current
Flow; Flurry benefits from maintained Flow. This rewards alternating techniques
and spending in windows rather than waiting for the resource bar to regenerate.

| Active | Rank-1 facts |
| --- | --- |
| Jab | 0.45s, no cost, 0.7 × attack, range 20; generates 7 Spirit on a hit |
| Roundhouse Kick | 1.5s, 10 Spirit, 1.15 × attack, radius 32 |
| Dash Strike | Level 6; 4s, 10 Spirit, 0.85 × attack; validated approach within 65 |
| Counter | 5s, 8 Spirit; one-second reaction window |
| Flurry | 2s, 18 Spirit; three 0.45 × attack hits; range 22; +8% damage per Flow |
| Spirit Burst | 4s, 30 Spirit; radius 44, 1.4 × attack × (1 + 0.35 × Flow); requires Flow |

Foundational class passives: Swift Hands (speed), Flowing Form (retention), Spirit
Discipline (Jab generation/Burst efficiency), Measured Sequence (Flow damage),
Iron Counter (window/retaliation), Thousand Hands (multihit refunds), Fleet Stance
(temporary speed after mobility). Shared Endurance remains available.

Counter consumes its window on the next incoming hit, reduces that hit's damage
to 35% before the ordinary mitigation pipeline, and retaliates against a living
attacker within physical sight and range if the player survives. On terrain maps,
physical sight requires a distance of at most 112 units and clear current geometry;
training without terrain has no perception cap. Retaliation benefits from rank,
current Flow and Iron Counter; a successful reaction restores 6 Spirit.
An attacker on undiscovered floor can receive retaliation, while its identity
remains redacted from damage, Counter and reward feedback. An attacker behind a
wall or closed door, or beyond physical sight range, still consumes the defense
window but receives no retaliation.
The window expires on simulation time. Manual and Python play have identical
rules; there is no frame-perfect input requirement.

Retaliatory Guard uses the same physical sight eligibility during Bulwark or War
Cry, with hidden identities redacted.

Rogue and Martial Artist each have ten actives and eleven passives, including
Endurance. Rogue also has Crippling Cut, Venom Burst, Venom Throw and Gall Bloom. Martial
Artist also has Palm Strike, Centering, Turning Sweep and Thunder Relay.
See the [complete current roster](SKILL_CATALOG.zh-TW.md) for these skills, additional passives
and rank milestones. The tables above describe the six foundational actives.

## Ranks, builds and Python

For Rogue and Martial Artist, the six foundational actives are free rank-1 grants;
level-gated mobility/trap skills become usable at level 6. First four actives are
the default slots; the other two can replace them through B or the generic build commands.
All passives cost a skill point to learn. Active damage, cost, cooldown and effect
duration use the existing rank tables; Jab generation grows 5% per rank step.
Conditional passive magnitudes scale with rank. No rank is an unranked exception.

B opens the Skills section, whose scrollable list and full detail area expose
category/rank, current/next-rank facts, points and class state. The bottom resource
row displays Combo Points or Flow; skill cards expose current readiness/cost. Character creation and
selection use factual class names and descriptions from the class catalog.

Factual API members: `player.combo_points`, `max_combo_points`, `flow`,
`max_flow`, `flow_remaining`, `traps()` and `effects()`. Views are detached/frozen.
`skill_ready()` considers point/Flow requirements and equipped Spirit efficiency.
Existing `cast()`, `attack()`, `skills()`, build and equipment commands remain the
only action paths. No scripts mutate mechanic state.

Standalone public examples:

- `scripts/examples/rogue_crit_starter.py`: build points, spend at three, approach with Shadowstep.
- `scripts/examples/rogue_poison_starter.py`: refresh poison near expiry, use area damage for groups.
- `scripts/examples/rogue_trap_starter.py`: prepare a trap near visible enemies, then fight in its area.
- `scripts/examples/martial_flurry_starter.py`: maintain Flow and spend Spirit on multihits.
- `scripts/examples/martial_counter_starter.py`: arm a timed defensive window near enemies.
- `scripts/examples/martial_spirit_starter.py`: alternate Jab/Roundhouse, then consume three Flow.

These examples install four-slot builds in town and use starters until level-gated
skills become available. They support the existing town dummy as well as dungeons.
They never import engine internals. They remain educational strategies, without
in-game build scores or rankings.

## Legendary powers and persistence

Foundational powers use the existing typed hook/library/crafting system:
Assassin's Edge (finisher tag damage), Lingering Venom (poison duration), Prepared
Ambush (trap radius/lifetime), Flowing Fists (additional multihit), Counter Rhythm
(one-second armor buff on Counter), Spirit Crescendo (Spirit-tagged damage).
Duplicate power IDs retain the existing nonstacking equipment semantics.
The full current affix/power roster also includes expanded build synergies. New powers are eligible on
existing swords, axes, shields, armor and accessories; ordinary equipment has no
class restrictions.

Combo Points, Flow, traps and reaction windows are transient combat state and
reset on transition/death/training reset. Saves retain the durable build,
equipment, materials, Legendary library, scripts and history through existing
persistence. Loading resumes in town, following existing save semantics.

Structured facts include combo gain/finisher, poison application, trap
placement/trigger, Flow changes and counter triggers. Event retention remains
bounded at 512. Presentation reads these facts for colored feedback; it owns
neither effects nor combat clocks. Training adds mechanic counters and incoming
damage to its existing frozen measurement view. `resource_used` continues to
measure net cast depletion; refund and generation can reduce that number.
`passive_triggers` counts explicit resource-refund/mobility-buff triggers, while
`passive_casts` counts casts made with continuous stat passives equipped.
When a committed cast first hits the permanent town dummy, its damage, resource
and class-mechanic facts belong to the same measurement, including facts resolved
before that hit. Rejected casts and earlier casts that did not hit the dummy do
not start a measurement or carry facts into it. Explicit training interaction
still resets the session; subsequent casts count once.

Allocated points provide class-specific **allocation-only** effects to Strength, Dexterity and
Intelligence. Existing class mechanics, automatic growth and equipment attribute
conversions are unchanged. The per-point formulas and caps are listed in
[Builds](BUILDS.md#attribute-allocation).

## Summoner

Summoner (`summoner`) uses Mana and Intelligence. Base stats: 80 HP, 100 Mana,
12 Intelligence, 4 armor, 8 attack power before the common attribute conversion,
85 movement speed, 5% critical chance and 9 Mana/second. Each normal level adds
8 HP, 3 Intelligence, 3 maximum Mana and 1 attack power. Normal progression,
Paragon, equipment, town services, Trials and build resets use the common systems.
Summoner has six actives and four passives. The core roster below is supplemented
by Directed Ward and Paired Binding in the [sequencing table](BUILDS.md#sequencing-and-positioning).

| Skill | Unlock/grant | Rank-one effect |
| --- | --- | --- |
| Spirit Bolt | Level 1, free | Free lightning attack: 2 + 0.8 × owner attack power, range 110, cooldown 0.7 seconds. Ordinary attack remains available when unequipped. |
| Summon Guard | Level 1, free | 24 Mana, 4 seconds; spawn one melee guard on adjacent legal visible floor. |
| Summon Spirit | Level 3, learn | 30 Mana, 5 seconds; spawn one ranged lightning spirit. |
| Spirit Ward | Level 5, learn | 18 Mana, 10 seconds; owner-only +14 armor for 3 seconds. |
| Mana Discipline | Level 1, learn | Equipped: +0.6 owner Mana/second per rank through five; +0.3 thereafter. |
| Bound Vigor | Level 1, learn | Equipped: minion maximum HP +4% per rank through five; +2% thereafter. No healing. |
| Spirit Training | Level 1, learn | Equipped: minion attack power +4% per rank through five; +2% thereafter. |

Active damage/duration/cost/cooldown use the existing rank tables. Summon costs
and cooldowns scale with those tables; caps stay **three total, two per type**.
Guard attack range is 18 and rate is 0.9/second; spirit range is 90 and rate is
0.75/second. Both move at 90 units/second and have zero critical chance.

Let H, A and R be the owner's permanent derived maximum HP, attack power and
armor, excluding temporary buffs and combat procs. Let K = 1 + 0.08 × (rank − 1).
Guard HP = (45 + 0.45H) × K; attack = (3 + 0.45A) × K; armor = 6 + 0.35R.
Spirit HP = (28 + 0.25H) × K; attack = (4 + 0.55A) × K; armor = 2 + 0.15R.
Apply Bound Vigor to the resulting HP and Spirit Training to attack once.
Minions inherit only the three named permanent owner stat inputs; owner elemental
damage, critical chance, attack speed and temporary buffs are not copied.
Directed Ward, minion-specific Legendary powers and equipped Set bonuses apply
their explicit effects separately; see [dedicated powers](#dedicated-legendary-mechanics)
and [Sets](SETS.md).
Live gear, rank, attributes and Paragon changes refresh these values. Existing
HP only clamps downward, never heals; temporary owner buffs never become summon
stats. There are no minion proc chains, inventory or permanent companion levels.

Friendly actors have explicit character/actor ownership, distinct entity IDs,
source skills and map/run lifetime. They are separate from enemies. Normal enemy
attacks choose the nearest eligible player/minion with line of sight, with stable
ID tie-breaking. An occluded player does not take priority over a visible minion;
opening a door immediately restores the player's eligibility. Without minions,
or when neither player nor minions have clear geometry, enemies retain ordinary
player pursuit; a blocked ordinary attack still cannot hit. Elite on-hit
behavior applies to the struck actor. Boss ground and mauler/cantor special aims
retain their owner-targeted policy. Minion damage uses the central damage/death
pipeline; eligible hostile deaths award owner rewards and Paragon XP once.
Friendly deaths grant no rewards, never count as player deaths or unlock exits.
Hostile summons retain their existing reward policy.

G focuses the selected visible enemy (Tab/Shift+Tab or Z selects); H regroups through ordinary navigation.
Python uses `player.focus_minions(target)` and `player.regroup_minions()` through
the same authoritative commands. Orders spend no resource, deal no instant damage,
heal nothing and reset no cooldown. Regroup suppresses attacks until focus resumes.
Autonomous follow/engage selects nearby owner-visible enemies by distance then ID.
Planning retries run at most every 0.25 seconds per minion; valid routes are cached.
Minions use known floor, cannot open doors, reveal rooms or teleport through walls.
Unreachable targets idle and retry within that bound. Hidden positions/targets are
omitted from immutable `player.minions()` observations.

Summoning requires a learned, equipped, unlocked active, sufficient Mana, ready
cooldown, capacity and an unoccupied adjacent spawn position with clear geometry.
Failure spends nothing and replaces nothing. A dead minion requires a new paid
cast. Removing the source skill dismisses dependent actors after a successful
build transaction; failed preset/reset saves preserve them. Saving a preset alone
does not change them. Owner death, map transitions, training reset, character/runtime
replacement and teardown clear minions and routes. Active minion HP, positions,
orders and AI never enter character saves or presets. Loading spawns none.

Summoner has two dedicated Legendary powers, Bound Concord and Regrouping
Stride. Current Sets are Concordant Host and Wardcaller. Natural Legendary drops attach eligible
Summoner powers by equipment type and level; unsupported restricted tables use Rare.
Town summons can attack the immortal training dummy, never service NPCs or award
progression. Rendering uses original geometric minion markers and an independent
Summoner atlas with a bone headdress. Selected skill icons reuse existing shapes
through explicit asset-manifest aliases; the player sprite is distinct from Mage.

## Knight

Knight (`knight`) uses Strength and the ordinary primary resource **Resolve**.
Base: 100 HP, 60 Resolve, 3 Resolve/second, 8 armor, 10 Strength, 10 base attack
power and 85 movement speed. Shared primary conversion adds 5 attack power at
level one. Each level adds 10 HP, 3 Strength, 0.5 armor and 1 Resolve capacity.
Regeneration continues during combat; a zero-cost attack and guard prevent a
resource deadlock. No second resource ledger or counter tokens exist.

| Skill | Availability | Rank-one contract |
| --- | --- | --- |
| Knight Strike (`knight_strike`) | Free learned/equipped starter | Physical melee, range 20, 1× attack power, cost 0, 0.65s cooldown |
| Shield Guard (`shield_guard`) | Free learned/equipped starter | Directional guard, cost 0, 1.2s active duration, 10s cooldown |
| Judgment (`judgment`) | Learn at level 3 | Physical melee, range 26, 2.2× attack power, cost 24 Resolve, 4s cooldown |
| Sanctuary (`sanctuary`) | Learn at level 5 | Fixed radius 32 at caster position, cost 18 Resolve, 2.5s duration, 20s cooldown |
| Steadfast (`steadfast`) | Learn at level 1; passive slot | Inside own Sanctuary: +3 armor per rank through five, +1.5 thereafter |
| Resolve Discipline (`resolve_discipline`) | Learn at level 1; passive slot | Judgment/Sanctuary cost reduction: 4% per rank through five, 2% thereafter; shared 50% efficiency cap |
| Tempered Blade (`tempered_blade`) | Learn at level 1; passive slot | +1 attack power per rank through five, +0.5 thereafter |

These core skills plus Resolve Wave and Sanctuary Momentum occupy cells on the skill gem board. Guard is an ordinary
active that must be socketed to cast. Ordinary Attack uses
Knight Strike under the existing basic-attack fallback: if unequipped, rank one;
if equipped, learned rank. Starter rank-one grants do not consume the two initial
Skill Points. Additional learning and upgrades use the unchanged point budget.

### Guard geometry and damage

Activation has no preparation delay and commits a normalized cast direction.
A direction vector or explicit visible target may be used; invalid/zero direction
rejects before costs or cooldown. A target-direction cast uses the same normal
150-unit targeting range. Protection never rotates automatically. Movement is
allowed at half speed during the active window; the cone moves with the Knight.

The eligible source must be a living owned hostile in the current enemy roster,
visible from the Knight, with a nonzero displacement. Use its authoritative world
position at hit resolution. A direct physical attack is frontal when the dot
product of the committed facing and normalized source displacement is **>= 0.5**,
an inclusive 120-degree cone (60 degrees either side). Flank/rear attacks receive
no guard reduction. Coincident, absent or hidden sources are explicitly excluded.
The UI draws this same angle around the current player position; the indicator
radius is illustrative and does not impose an incoming-attack distance limit.

Guard reduces eligible damage by 50% after the normal single armor/type/critical
calculation. It never runs a second damage calculation, rerolls a critical,
reflects damage or retaliates. Each synchronous damage event is resolved once.
Resolve gain is `min(6, prevented damage, remaining 18-point window budget)`.
The budget consumes the qualifying gain even if the resource cap prevents its
storage. There is no retained enemy object, observation side effect or per-tick
hit replay. With Sanctuary active the combined prevented damage is used, still
subject to these event/window limits. The ordinary resource-cap clamp applies.

Only direct incoming combat uses this path. Damage-over-time, ground blasts,
self-damage, event costs (including Blood Altar), friendly effects, arbitrary HP
changes and zero-damage probes generate no Resolve. Elemental direct attacks do
not qualify for Shield Guard. Reads and repeated UI rendering generate nothing.

### Sanctuary and bounds

Sanctuary is one refreshable status instance at a fixed cast position. A successful
recast replaces it; it cannot multiply. While within its inclusive 32-unit radius,
the owner takes 20% less visible direct hostile damage of any damage type.
Shield Guard plus Sanctuary is capped at 60% reduction, never immunity. Leaving
loses protection and Steadfast armor; returning during the same finite instance
restores their applicability. DoT, ground hazards and event payments are excluded
from zone damage reduction too. The zone has no party, aggro or taunt behavior.
Steadfast armor uses normal armor semantics for all damage while applicable.

Guard rank duration is capped at 2s; Sanctuary at 4s. Because attack speed has no
global upper cap, both actual durations additionally cap at **60% of their new
cast's effective cooldown**. This shortens defenses at extreme haste without
altering cooldown formulas or countdowns. The preview reports the same duration.
No rank, haste or cooldown-reduction combination provides continuous protection.

Ranks 1–10 use shared level gates 1/1/1/1/1/21/25/30/35/40 (also respecting each
skill unlock level) and incremental point costs 1/1/1/1/1/2/2/3/3/4. Shared damage
scales are 1/1.1/1.2/1.35/1.5, then +0.1 per rank; duration scales are
1/1.1/1.2/1.3/1.5, then +0.05, subject to the defense caps. Cost/cooldown factors
are 1/1/0.95/0.9/0.85, then -0.02 per rank (0.75 at ten). Passive continuous
scaling uses full ranks through five, then half increments: 7.5× at rank ten.
Thus Steadfast reaches 22.5 armor, Tempered Blade 7.5 attack power and Resolve
Discipline 30% cost reduction; shared cost-efficiency cap remains 50%.

### Builds, saves and equipment

Allocation-only Knight benefits supplement unchanged shared attribute conversion:
Strength +2 HP/+0.25 armor per point; Dexterity +0.002 critical chance; Intelligence
+1 Resolve capacity/+0.1 regeneration. Strength remains the primary attribute
(+0.5 attack power per point). Forty-level allocation budget remains 39 points.
A Strength allocation favors melee/durability; Intelligence favors repeated Resolve
spending. Critical chance caps at 1; the shared cooldown-reduction cap is 0.75.
No Knight allocation changes other class profiles or grants additional points.
Paragon uses the existing +10 HP/+1 armor/+2 capacity/+0.2 regeneration nodes and
ordinary vitals clamps, with no additional Skill or attribute points.

Guard-oriented: Strike/Guard/Sanctuary/Steadfast with Strength allocation.
Resolve-oriented: Strike/Judgment/Sanctuary/Resolve Discipline with Intelligence
allocation. They have different slot tradeoffs; neither needs all passives.

The three character-owned presets retain the complete learned-rank configuration,
allocations, board placements and four quick bindings. Saving a recipe leaves combat state alone. Applying
a valid recipe preserves existing cooldowns and surviving defense instances,
including their original facing, remaining duration and window budget. Removing
the relevant equipped skill cancels its instance **after** persistence succeeds.
Failed preset/build/reset saves retain old effects, stats, vitals and cooldowns;
no reset/reapply grants duration, healing or Resolve. Passive changes affect only
normal current stat resolution. A subsequent A→B→A does not recreate an effect.

Class validators derive eligibility from the current catalog.
Progression and recipes persist; guard/zone instances never do. Town restoration,
fresh process, death, map/run exit and runtime teardown clear transient defenses.
Knight kills use the ordinary exactly-once XP/Paragon/loot/objective path;
defensive events are not kills and do not advance Purge.

Existing ordinary gear is compatible under current rules. Shield Guard is a class
ability, available without owning a shield; optional shield equipment supplies
its normal armor only. A shield never grants the ability to another class.
Knight has two dedicated Legendary powers, Guarded Rebuke and Sanctified
Advance. Current Sets are Vigilant Bastion and Oathbreaker. Natural Knight
Legendary drops use eligible class/type/level powers; unsupported restricted tables
fall back to Rare. Old item identities remain unchanged.

## Barbarian

Barbarian (`barbarian`) uses Strength and the existing primary resource **Fury**.
Base: 110 HP, 60 Fury, 10 Strength, 6 armor, 10 base attack power (15 after
common primary conversion), movement speed 90. Per level: +10 HP, +3 Strength,
+0.5 armor and +1 capacity. Intrinsic Fury regeneration is **zero**. Additive
regeneration from equipment, allocated Intelligence and shared Paragon remains
fully effective; it is distinct from direct attack generation. Creation, normal
load and town-return use the existing full-resource restoration policy. Build
changes keep absolute HP/Fury and clamp to new maxima, never refill them.

| Active / stable ID | Availability | Rank-one contract |
| --- | --- | --- |
| Fury Strike / `fury_strike` | Free learned/equipped level-one grant | Free physical melee, range 20, 0.9× attack, 0.65s cooldown; positive direct owner hits generate 10 Fury once per action. |
| Heavy Swing / `heavy_swing` | Free learned/equipped level-one grant | Physical melee, range 24, 2.2× attack, 20 Fury, 2s cooldown. |
| Ground Slam / `ground_slam` | Learn at level 3 | Physical area radius 30, 1.1× attack, 15 Fury, 6s cooldown; refreshable 35% movement slow for 2s. No knockback. |
| Berserk / `berserk` | Learn at level 5 | Self effect, 30 Fury, nominal 14s cooldown; +25% attack-power modifier and +20% eligible incoming damage for 3s. |

Fury Strike follows existing basic-attack semantics: equipped uses learned rank;
unequipped ordinary Attack uses rank one. The six actives and four passives,
including Fury Surge and Calm Cycle, compete for gem board space.
Free grants spend none of the two initial Skill Points. The shared rank 1–10
level gates, incremental costs and damage/cost/cooldown/duration tables apply.
Strike gain grows 5% per rank step, capped at **15 per action**, irrespective of
victim/hit count. Only positive damage events from this designated owner attack
qualify, before unrelated Legendary after-cast damage. A monotonic action ID and
source identity reject duplicate/old grant processing; no enemy references are
retained. Resource-cap waste consumes that action's opportunity. The
`fury_generated` fact distinguishes eligible budget from stored gain. No extra
RNG or damage calculation is used. Empty, rejected, zero-damage, periodic,
minion, self-damage and health-payment actions generate nothing. Training dummy
hits follow the same rule and continue granting no XP, loot or objective credit.

Berserk's benefit/drawback form one finite effect. Its attack-power modifier uses
the ordinary additive-percent stat calculation. Incoming damage is multiplied
by 1.2 **after** ordinary armor/type/critical resolution, without recalculating
or rerolling. Eligible hits are direct combat from a living hostile currently
owned by the enemy roster and visible at resolution, of any damage type. Hidden,
unknown, friendly-target, zero-effect, DoT, ground hazards and event health
payments are excluded. This is a provisional offensive commitment, not defense,
reflection, healing or a new damage type.

Ranked duration uses the shared table (3s at rank one, 5.25s at ten). New cast
cooldown is `max(shared ranked/haste/CDR cooldown, ranked duration + 4s)`.
Existing countdowns do not recalculate when stats change. Recasting during an
active window is rejected. Thus arbitrary supported haste cannot remove the
four-second post-window recovery. `SkillView.active_remaining` and
`recovery_remaining` expose the active time and remaining countdown minus active
time separately; both are zero for other skills. `remaining_cooldown` still
reports total time until readiness. Current effective values come from the same
preparation used by casts. The Skills section and HUD show these facts, drawback and
rejections. Manual slots and Python `cast`/`attack` share authoritative commands;
queries remain detached/pure and use existing callback snapshot reuse.

| Passive / stable ID | Equipped rank-one effect |
| --- | --- |
| Thick Hide / `thick_hide` | +2 armor per rank through five, +1 per rank thereafter. |
| Measured Fury / `measured_fury` | Heavy Swing/Ground Slam cost −4% per rank through five, −2% thereafter; existing 50% efficiency cap. Berserk is excluded. |
| Reckless Power / `reckless_power` | +1 attack power per rank through five, +0.5 thereafter. |

Allocation-only bonuses: each Strength adds +2 max HP/+0.25 armor; Dexterity
adds +0.002 critical chance; Intelligence adds +1 Fury capacity/+0.1 Fury per
second. Common +1 attribute and Strength's primary +0.5 base attack conversion
also apply; existing caps and final-stat previews are reused. Other class profiles
are unchanged. Shared bounded Paragon, stash, protection, crafting, rewards and
objective owner attribution are unchanged. There are no new points or nodes.

Presets capture unequipped rank investments, ordered slots, attributes and Talents.
Build-only application preserves current gear; Full application also applies a
captured equipment arrangement using currently owned item IDs. Current Paragon,
currencies and scripts remain unchanged. See [saved build presets](BUILDS.md#saved-build-presets)
for ownership and transaction rules. Saving alone does not affect combat.
Successful build changes retain Berserk if still equipped,
without refreshing it. Removing/resetting its source cancels **both** benefit and
drawback only after persistence succeeds, preserving cooldown/recovery. Failed
transactions restore exact build/stats/vitals and leave the effect/countdown
untouched. Preset previews account for pair removal using actual final stats.
Town/map return, death (including periodic), training reset, character replacement
and runtime teardown clear transient effects/action identity under existing
lifecycle policy; no persistent post-death penalty is added.

Durable builds persist; active Berserk, cooldowns and action identities do not. Ordinary item
bases and generic stats work; Barbarian has two dedicated Legendary powers,
Berserk Economy and Measured Slam. Current Sets are Tempered Fury and Still Fury. Natural Barbarian Legendary drops attach eligible class/type/level powers;
unsupported restricted tables fall back to Rare.

Legal directions: controlled spending equips Fury Strike, Heavy Swing, Measured
Fury and Thick Hide; committed offense equips Fury Strike, Heavy Swing, Berserk
and Reckless Power (level five). Neither passive set is mandatory. The
[level-one starter](../../scripts/examples/barbarian_starter.py) uses creation
slots; the [burst policy](../../scripts/examples/barbarian_berserk.py) needs the
stated level-five four-slot build. Examples never edit builds, automatically load
or replace player scripts.

## Assassin

Assassin (`assassin`) uses Dexterity and **Energy**: base capacity 70,
regeneration 7/sec, 88 HP, 5 armor, movement 103. Level growth adds 9 HP,
3 Dexterity and 1 attack power. Normal equipment, common attribute conversion,
allocation and shared Paragon resource effects remain active. Creation/load/town
use the normal full-resource policy. No second meter or Combo Points are added.
Rogue currently generates three Combo Points, spends them on finishers and uses
refreshable poison/traps; Assassin commits to one timed target opportunity instead.

| Active | Rank-one cost / cooldown | Effect |
| --- | --- | --- |
| Assassin Cut (`assassin_cut`) | 0 / 0.65s | 0.9x melee, range 20; free starter |
| Patient Mark (`patient_mark`) | 8 / 5s | visible hostile or training dummy, range 100; free starter |
| Precision Strike (`precision_strike`) | 18 / 3s | 1.8x melee, range 24; learn at level 3 |
| Measured Step (`measured_step`) | 10 / 6s | move at most 45 over clear discovered floor; learn at level 5 |

Two starter grants occupy slots 0/1, with two empty slots and the normal two
level-one Skill Points. Basic Attack retains the existing equipped ranked /
unequipped rank-one semantics and works with zero Energy. All nine skills use
existing rank-1–10 gates and incremental point costs; later actives cost a point
to learn. Damage, costs and cooldowns use the shared rank tables. Mark has a
separate conservative rank cooldown table (1/.95/.9/.85/.8 through rank five,
then -.02 per rank), but its preparation never shortens with rank or haste.
Effective previews and countdowns use normal speed/CDR rules.

**One mark**, owned by the current runtime/player/run, stores stable target ID,
cast action identity and snapshot timing/bonus; it retains no enemy object.
Preparation is **1 simulation second**, followed by **2 seconds ready**. Commands
execute in queue order after that tick's clock advance: marking and attacking in
the same tick gives ordinary damage; an attack at the maturity boundary qualifies.
Expiration at the end of the ready window takes precedence over queued attacks.
Active recasts reject without moving the mark, spending Energy or resetting time.

The first **positive owner-origin primary single-target direct hit** by Cut or
Precision on the selected marked target receives **+75% of its resolved damage**
(including normal critical/armor calculation and temporary Warden/Keeper defenses),
and consumes once. The trigger event reports that same resolved bonus before
the existing overkill clamp. Preparation hits
remain ordinary. One multi-hit action amplifies only its first positive eligible
hit. Other area victims, chain victims, periodic damage, secondary powers/Sets,
friendly actors, self damage and event health payments never consume. Rejected
or zero-damage hits leave the mark. Damage resolves once with one ordinary RNG
roll, then ownership clears before downstream proc/reward hooks. No health-based
execution or automatic strike is supplied; ordinary kills follow exactly-once
XP/Paragon/loot/objective handling. Marking/expiry never advances Purge.

Passives require normal shared slots: **Patient Focus** adds .1s ready time per
rank through five, .05s thereafter (maximum 2.75s total); **Energy Reserve** adds
.6 Energy/sec per rank through five, .3 thereafter; **Light Footwork** adds 2%
movement speed per rank through five, 1% thereafter using ordinary stat limits.
The mark snapshots its ready window and fixed bonus at cast; ordinary strike
stats remain live. No refunds or stacking mark versions are introduced.

Allocation-only bonuses, additional to common conversions: Strength +2 HP and
+.25 armor; Dexterity +.005 critical damage; Intelligence +1 capacity and +.1
Energy/sec. Strength defense, Dexterity offense and Intelligence sustain are
available without changing other profiles. Final attribute/rank previews use the
normal cap/rounding resolver; shared Paragon nodes, caps and rewards are unchanged.

Presets save a persistent build recipe, including optional exact equipment.
Previewing is read-only; saving persists the recipe without changing combat state.
Successful skill changes (including upgrades/reset), preset applications (even
identical), attribute or Paragon changes conservatively cancel any mark **after
persistence succeeds**; existing cooldown/resource policies remain. Failed saves
restore the prior build/vitals and exact mark; pending unrelated autosave work
survives. Thus preparation cannot be carried across a build swap or restarted for
free. Equipment affects ordinary live damage under its existing eligibility rules.

Target death, owner death, expiry, source removal, run/map exit, character switch,
restart/training reset and teardown clear transient ownership. Save/load never
persists targets or timers.

Marking grants no vision. `player.mark` is an immutable owned timer or `None`;
its `target_id` becomes `None` outside current visibility. Its `ready` property is
factual, with no optimal target/timing helper. Acquisition/attacks still require
ordinary visibility, range and geometry. HUD shows preparation/ready time and a
ring only on a currently visible marked enemy; standard skill slots and Build
previews show costs, cooldowns and rejection. No extra free marking key exists.

Ordinary equipment/stash/protection/crafting/events/objectives use existing
systems. Assassin has two dedicated Legendary powers, Patient Followthrough
and Measured Reserves. Current Sets are Wayfarer's Measure and Patient Edge. Natural
Assassin Legendary drops use eligible class/type/level powers; unsupported
restricted tables fall back to Rare. Rogue content is not reassigned.
The independent Assassin atlas uses a mask and scarf; selected skill icons reuse
Rogue and mobility shapes through asset-manifest aliases. No stealth, invulnerability,
dual wield, facing rules, new damage types or content/cap expansion is included.

## Dedicated Legendary mechanics

Natural acquisition uses eligible class/type/level powers for all nine classes. Restricted tables with
no compatible weighted base fall back to ordinary Rare gear; extraction, ownership,
replacement and off-class inactivity rules remain unchanged.

The [generated catalog](../../API_REFERENCE.md#legendary-power-catalog) lists all
33 stable IDs, supported equipment and exact effects. Each of Summoner, Knight,
Barbarian and Assassin has exactly two dedicated powers. Ordinary armor and
accessories support all eight; Summoner additionally uses staff/wand/focus, and
the other three use sword/axe/shield. All eight start at item level one.

Bound Concord requires a positive Guard hit, then a positive Spirit hit on the
same enemy before two seconds elapse. The contributing Guard must still be owned
and alive. The Spirit consumes the marker; it gives the owner +4 Mana regen/s for
two seconds, at most once per four seconds. Regrouping Stride gives existing owned
minions +50% movement speed for two seconds after accepted Regroup, at most once
per six seconds. Focus does not trigger it; new summons do not inherit it. These
explicit minion effects are separate from permanent owner-stat inheritance.

Guarded Rebuke rewards the first qualifying prevented frontal physical hit per
Shield Guard, using the existing damage outcome. It primes one damaging cast for
+35% damage within two seconds. Sanctuary primes one damaging cast for +30%
damage within three seconds through Sanctified Advance; leaving the zone changes
ordinary defense and does not cancel this offensive opportunity. Both primes
multiply if consumed together (1.35 × 1.30); they do not change Resolve gain or
Guard/Sanctuary mitigation.

Berserk Economy halves Heavy Swing's Fury cost during active Berserk. Measured
Slam reduces Ground Slam cost by 25% outside Berserk. These conditions are
exclusive. Normal passive cost reduction follows the power's modified cost in
the shared cast/preview pipeline. Neither changes Fury generation, damage,
cooldowns, Berserk duration/recovery, or its +20% incoming-damage drawback.

Patient Followthrough grants one +25% damaging-cast prime for two seconds only
after authoritative positive primary consumption of a ready owned Mark. The
consuming cast does not spend the new prime, including its remaining multihits.
Secondary damage and periodic effects cannot grant it. Measured Reserves grants
+4 Energy regen/s for two seconds after accepted Measured Step. Its normal cost,
movement validation and cooldown remain. Step can coexist with the Mark followup
without consuming it because Step deals no damage.

Duplicate equipped IDs activate once. Wrong-class items preserve their IDs and
class eligibility in immutable views and saves, while their combat power remains
inactive. The stash is character-local and rejects cross-character commands;
there is no shared cross-class transfer feature. The established Forge rule checks
unlock, equipment type and item level; it permits explicit off-class power
replacement. Such an item keeps the chosen class eligibility and stays inactive
for its current owner. No item is retargeted on load.

Dedicated power effects, minion markers and gates are transient: ordinary time advances them;
unequip, death, run/training reset and teardown clear them. Successful skill or
preset applications, attribute changes/resets and Paragon changes clear these
transients after persistence succeeds. Failed saves preserve the prior legal
state and emit no committed proc. Saving a preset alone does not change combat
state. Build + Equipment capture records exact owned item IDs and empty equipment
slots; Build only omits equipment. Capturing never moves or copies items.

Dedicated [Sets](SETS.md) add optional command and timing choices: mixed
Guard/Spirit Focus windows, Sanctuary after a guarded hit, calm Fury spending
before Berserk, and Measured Step recovery from one ready-Mark consumption.
The ordinary caps, frontal geometry, Berserk drawback and primary Mark boundary
remain authoritative. Set transients share successful-build and reset cleanup
with dedicated Legendary powers. Equipment presets reference owned items; inventory, stash and
equipment retain authority over item ownership.

## Universal Evade interactions

[Evade](SKILL_SYSTEM.md#universal-evade) occupies no skill slot. Knight Guard keeps
its normal directional geometry after movement; avoided hits grant no Resolve or
Guard Set/Legendary activation. Barbarian Berserk persists, including its incoming
damage drawback on hits outside the window. Assassin Mark preparation persists;
Evade neither counts as Measured Step nor triggers its powers/Sets. Summoner minions
keep their positions/orders until normal updates, without automatic Regroup/Focus.
Martial Artist Counter remains armed and produces no counter/resource benefit from
a dodged hit. Ranger/Mage mobility and ranged positioning skills remain separate.

## Optional sequencing

The [sequencing roster](BUILDS.md#sequencing-and-positioning) documents every active
and passive contract and additional build direction. Class resource bases/caps,
Combo/Flow, Counter, frontal Guard, Sanctuary, Berserk drawback and single Mark
remain unchanged. Prepared Dart is not a Mark consumer. Directed Ward only affects
existing eligible summons; Focus/Regroup remain independent commands and caps
remain three total/two per type. Evade does not activate these passives.

Primary cast outcomes drive refunds/extensions once per committed action or
unique victim. Multi-hit/area damage shares the same action identity; burn/poison
ticks, minion damage and Legendary secondary damage do not re-enter these hooks.
Only a pre-existing owned poison may be extended, only toward six seconds
remaining, leaving longer poison unchanged, with no tick-phase reset. Calm Cycle and Mobile Preparation retain only
one two-second effect each, refreshed in place, with no combat history.

Legendary/Set explicit skill/order/ready-Mark triggers remain unchanged. Existing broad
contracts apply normally: next-damaging-cast primes can benefit Pressing Advance,
Spacing Shot, Thermal Exchange, Venom Throw, Turning Sweep and Resolve Wave;
Combo-finisher bonuses apply to Venom Throw; Spirit/Flow bonuses apply to Turning
Sweep; ranged efficiency applies to new ranged attacks. Paired minion attacks may
occur faster during Directed Ward, while their original bounds remain. No new
active counts as Guard, Sanctuary, Berserk, Measured Step, Focus, Regroup or
ready-Mark consumption. These choices share the same finite board space as the class’s other active and passive gems.
