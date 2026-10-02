# Rogue and Martial Artist mechanics

The five established classes share skill points (2 per level), ranks 1–10, four active/passive
slots, equipment, Legendary extraction/application, dungeon rules and Python
commands. Existing characters keep their definitions and saved builds. Version
is `0.4.0`; database schema is 14; scripting API remains 1.0.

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
to 35% before the ordinary mitigation pipeline, and retaliates against a visible
living attacker if the player survives. Retaliation benefits from rank, current
Flow and Iron Counter; a successful reaction restores 6 Spirit. Hidden attackers
still consume the defense window but are not identified or retaliated against.
The window expires on simulation time. Manual and Python play have identical
rules; there is no frame-perfect input requirement.

Each class now has eight actives and ten passives including shared Endurance.
Rogue adds Crippling Cut/Venom Burst; Martial Artist adds Palm Strike/Centering.
See the [complete current roster](BUILDS.md) for these skills, additional passives
and rank milestones. The tables above describe the six foundational actives.

## Ranks, builds and Python

The six foundational actives are free rank-1 grants; level-gated
mobility/trap skills become usable at level 6. First four actives are the default
slots; the other two can replace them through B or the generic build commands.
All passives cost a skill point to learn. Active damage, cost, cooldown and effect
duration use the existing rank tables; Jab generation grows 5% per rank step.
Conditional passive magnitudes scale with rank. No rank is an unranked exception.

With game focus, the B panel scrolls seven rows, retains all four slots, shows category/rank,
current/next-rank facts, skill points and class mechanic state. HUD slots display
ranks; resource row displays Combo Points or Flow. Character creation and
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
class restrictions. No new item system or currencies are introduced.

Schema 6 already stores arbitrary class IDs, ranked skills and four slots.
There is no new migration; historical schema-5→6 migration is untouched.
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

F1 adds class-specific **allocation-only** effects to Strength, Dexterity and
Intelligence. Existing class mechanics, automatic growth and equipment attribute
conversions are unchanged. The per-point formulas and caps are listed in
[Builds](BUILDS.md#attribute-allocation-f1).

## Summoner core (F4)

Summoner (`summoner`) uses Mana and Intelligence. Base stats: 80 HP, 100 Mana,
12 Intelligence, 4 armor, 8 attack power before the common Intelligence conversion,
85 movement speed, 5% critical chance and 9 Mana/second. Each normal level adds
8 HP, 3 Intelligence, 3 maximum Mana and 1 attack power. Normal progression,
Paragon, equipment, town services, Trials and build resets use the common systems.
This is a four-active/three-passive core roster, without full older-class parity.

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
Owner elemental damage, critical, attack-speed and Legendary/Set combat hooks
are owner-only; minions inherit only the three named permanent stat inputs.
Live gear, rank, attributes and Paragon changes refresh these values. Existing
HP only clamps downward, never heals; temporary owner buffs never become summon
stats. There are no minion proc chains, inventory or permanent companion levels.

Friendly actors have explicit character/actor ownership, distinct entity IDs,
source skills and map/run lifetime. They are separate from enemies. Normal enemy
attacks choose the nearest eligible player/minion with line of sight, with stable
ID tie-breaking; without minions they retain player targeting. Elite on-hit
behavior applies to the struck actor. Boss ground and mauler/cantor special aims
retain their owner-targeted policy. Minion damage uses the central damage/death
pipeline; eligible hostile deaths award owner rewards and Paragon XP once.
Friendly deaths grant no rewards, never count as player deaths or unlock exits.
Hostile summons retain their existing reward policy.

G focuses the enemy under the pointer; H regroups through ordinary navigation.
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

Summoner has no class Legendary powers or Sets in F4. Its Legendary loot rolls
become ordinary Rare gear; existing-class loot streams retain their rules.
Town summons can attack the immortal training dummy, never service NPCs or award
progression. Rendering uses original geometric minion markers and existing licensed
Mage/icon placeholders, declared in the asset manifest.
