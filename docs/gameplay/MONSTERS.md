# Monsters and encounters

Four [dungeon themes](DUNGEON_THEMES.md) combine ordinary roles, warned attacks,
finite support effects and bosses. All cues below describe simulation facts;
visibility, range and terrain still determine whether an attack can resolve.
Walls, closed doors and blocked diagonal corners obstruct sight in both directions:
an enemy cannot shoot through a corner that blocks the player's reverse sight
check. Opening a door immediately changes the applicable geometry check. Terrain
discovery and current actor visibility remain separate; a discovered tile does
not guarantee that its occupant is currently visible or targetable.

Player enemy observations and target candidates require the enemy's tile to be
discovered, a distance of at most 112 units and clear current sight. Explore uses
that same enemy list for interruption. An enemy on an undiscovered boundary tile
therefore cannot stop exploration before ordinary movement reveals its floor.
Enemy discovery and Boss events apply the same rule when emitted; previously
observed events remain detached history. A visible enemy does not guarantee a
reachable route through known terrain.

Warnings are disclosed according to their own position, so a hazard on visible,
known floor remains readable even when its source is hidden. Hidden sources do
not disclose their identity through damage, death, Counter or reward feedback;
reward records use `Unseen enemy` when necessary. Owned minions retain readable
health while their position and enemy target follow observation rules. These
disclosure rules do not change monster perception, committed damage, Counter,
Guard, reward amounts or random rolls.

## Ordinary roles and bosses

| Monster ID | Theme | Role | Behavior and counterplay | Combat cues |
| --- | --- | --- | --- | --- |
| skeleton | Catacombs | melee | Ordinary pursuit; kite or defend | navigation, basic damage; frontline |
| fallen | Catacombs | melee | Faster fragile pursuit; focus or kite | same AI; frontline |
| zombie | Catacombs | melee | Slow durable pursuit; keep distance | same AI; durability, no telegraph |
| skeleton_archer | Catacombs | ranged | Physical shot, retreats nearby; close or break sight | range, LOS, visual arrow |
| cultist | Catacombs | ranged | Fire shot, retreats; close or use resistance | ranged elemental pipeline |
| grave_warden | Catacombs | boss/melee | Up to six Skeleton summons; at half HP, warned Phase-2 cleave; defeat source or adds | bounded summons and cleave warning |
| imp | Infernal | melee | Fast fragile pursuit; focus or kite | ordinary frontline |
| hellhound | Infernal | melee | Fast repeated melee; defend or kite | attack cooldown; no actual charge |
| pyromancer | Infernal | ranged | Fire shot at longer distance; close or break sight | elemental ranged damage |
| bone_knight | Infernal | melee | Armored slow frontline; elemental attacks or kite | durability; no warned heavy attack |
| wraith | Infernal | ranged | Cold shots, periodic legal reposition; close or break sight | collision and reposition |
| ash_tyrant | Infernal | boss/ranged | Reposition and fixed delayed ground blast; leave warning circle | fixed ground warning |
| elite modifiers | both | modifiers | fast, armored, vampiric, fire_enchanted, frozen, teleporting; volatile, warden, pursuer, arcane_zone | stats, healing, elemental damage, slow, reposition; finite effects |

## Warned melee and support

**Crypt Mauler** (`crypt_mauler`, Catacombs, tier 2+) uses a warned heavy-melee attack. Base durability equals Zombie. Within 26 units with clear sight and detection, it stops and fixes a
26-unit circle at its own position. The SLAM warning lasts **1.2 simulation seconds**.
It resolves once for 2× ordinary physical damage if the player remains in that
circle and both source-to-center and center-to-player sight are clear. Walls and
closed doors block damage. It then waits **4 seconds** before preparing again;
it can pursue during recovery but has no instant basic attack. Leave the circle,
use mobility, defend/counter, or kill it during preparation. Slows affect pursuit,
not the preparation timer. Death cancels the slam. Losing perception does not
move the fixed warning; it prevents new acquisition and hidden-player pursuit.
There is no general stun/interrupt mechanic.

**Ember Cantor** (`ember_cantor`, Infernal, tier 3+) supports nearby allies.
Within existing 112-unit detection and clear sight, it stops for a **1-second**
CHANT preparation at a fixed origin. At resolution it selects at most **two**
living ordinary allies within **64 units**, with clear sight from that origin,
ordered by distance then entity ID. Bosses, elites and other Cantors are excluded.
Recipients are selected at resolution; there is no hidden promised target list.
HASTE increases movement by **25% for 3 seconds**; one shared `ember_haste` effect
refreshes rather than stacking. Existing slows take precedence through the
existing movement-effect rule. No attack speed, permanent stats, healing or
rewards are multiplied. The chant has **6 seconds** of cooldown after resolution.
Ordinary short-range fire attacks and retreat resume between chants. Focus the
Cantor to cancel preparation, separate allies, or wait out haste. Applied haste
expires normally even if its source dies; it retains no source entity reference.
Preparation ends on source death; transitions discard all enemy state.

Both roles reuse existing animations with original hammer/halo indicators. CHANT
and HASTE labels derive from observable statuses. SLAM circles derive from the
same immutable warning data used by Python. This is placeholder presentation,
not final art or human-validated readability.

## Tactical ordinary archetypes

The following four roles use ordinary level/tier/Trial scaling, XP/loot, minion
owner credit and initial hostile/objective membership.

| ID / name | Role and ordinary attack | Additional contract |
| --- | --- | --- |
| `bone_skirmisher` / Bone Skirmisher | Physical ranged shot, reach 72; speed 30 | After a shot, at most once per 4 seconds, selects a legal adjacent tile still within attack range. Moves with ordinary navigation for at most .75 seconds, then resumes ordinary combat. No teleport or endless retreat. |
| `ossuary_brute` / Ossuary Brute | Physical melee, reach 24; speed 16 | Fixed source-centered 24-unit circle, visible SLAM warning for 1.2 seconds, one direct physical ×2 attack resolution, .6-second movement/attack recovery and 5-second special cooldown from resolution. Ordinary attacks continue between specials. |
| `cinder_hexer` / Cinder Hexer | Fire ranged shot, reach 80; speed 22 | Visible perceived target position, legal 20-unit ground circle, 1.2-second HEX WARNING, then fire hazard ticks every .5 seconds for 3 seconds. Eight-second cast cadence. |
| `crypt_keeper` / Crypt Keeper | Physical ranged shot, reach 56; speed 22 | 15% incoming damage reduction for at most four nearby living non-boss enemies within 64 units and clear sight. A .25-second query refreshes .5-second source-owned `keeper_cover` effects. |

Keeper cover excludes other Keepers and all player minions. One shared effect ID
never stacks: the existing living source keeps ownership; another source can take
over after cleanup or expiry. Warden's finite 50% protection multiplies cover
(57.5% total reduction while both apply). Death, removal, leaving radius or losing
sight removes cover on the next authoritative AI update; authoritative death
removes it immediately. Base stats are never mutated. Each source stores at most
four recipient IDs, with no retained actor history. No healing or resurrection.
Public enemy/player status views and discovery/death events show `source='unseen'`
when an effect's hostile owner is outside current perception. Internal source IDs
remain intact for cover ownership and cleanup; visible source IDs return only in
fresh views after the source enters sight. Previously returned facts stay detached.

Hexer and Arcane Zone share the existing **one ground-zone slot per source**;
the first scheduled cast owns it until expiry. Volatile replaces that zone with
its existing single delayed death burst. All four support all four timed/ground affixes without special definitions. Existing
passive/on-hit affixes remain generic. The legacy `teleporting` affix is illegal
for Skirmisher because it conflicts with ordinary movement; generation selects
another original slot for that ticket, and manual spawning rejects that pair. Trial reassignment replaces that one
incompatible legacy modifier with the first absent timed/ground modifier in
Pursuer/Warden/Arcane Zone/Volatile order, consuming no extra RNG draw.
The other three retain its old reposition primitive outside Brute preparation
and recovery. Pursuer changes Skirmisher
movement speed during its finite existing window, never the one-tile destination
or .75-second reposition bound.

Ranged roles approach their preferred 40/48/32-unit spacing using ordinary
pursuit, while firing within reach; they do not hold distant doorway angles
indefinitely. All acquisitions require sight and detection; hidden targets are not chased by
these roles. An unreachable Skirmisher destination stays fixed during its bounded
attempt: unchanged failures retry every .25 seconds, changed inputs retry
immediately, and the destination is discarded after .75 seconds. Ordinary pursuit
retains cached four-neighbor A*. All transient state is cleared on death,
removal and existing run/runtime/objective teardown boundaries.

Brute heavy attacks use normal direct-hit Evade semantics and Knight's
frontal physical Guard rules. Hexer zones use existing hazard semantics: Evade
can reposition out of a zone but confers no hazard immunity; Guard generates no
Resolve from hazards or avoided hits. Barbarian drawback, Assassin Mark/Measured
Step, Guard/Spirit targeting and owner XP/Paragon/loot attribution remain normal.

The four actors have independent atlases and directional silhouettes: Skirmisher
has a bow/scarf, Brute broad ribs/fists, Hexer a forked staff and Keeper a tower
shield. They share the existing idle/walk/attack/cast/hit/death timing metadata.
Runtime role labels, cover rings and existing warning circles add factual cues.
These are original placeholder sprites; role labels and warning shapes remain
necessary cues beside their sprites.
## Boss mechanics and counterplay

Both Bosses have base health **180**, attack power **3**, attack speed **1**
and detection **112 units**. Grave Warden has armor 8, movement 26 and melee
reach 20; Ash Tyrant has armor 6, movement 24, fire resistance 30 and fire-shot
reach 90. Ordinary attacks resolve immediately with clear sight and reach,
then start a `1 / attack_speed` cooldown; there is no committed windup or
projectile collision for these attacks. Moving out of reach or breaking sight
prevents subsequent attacks, not a hit already resolved. Ordinary attacks use
the live player position and recheck source-to-target geometry after any
movement in the same update. A blocked ordinary attack consumes no attack RNG
or recovery and triggers no damage, Counter or elite on-hit effects.
Both use the ordinary armor/resistance, Counter and
retaliation damage pipeline.

**Grave Warden** summons up to two Skeletons in walkable horizontal neighbor
cells after **2 active AI seconds**, then at **5-second** intervals, with a
lifetime cap of **six**, including dead adds. Blocked cells reduce that wave;
there is no guaranteed two-add wave or replacement of killed adds. Summons use
the source's current monster level, dungeon tier and Trial scaling, with normal
Skeleton base stats and no inherited Boss-only bonus. Phase 1 has no preparation warning or special recovery: ordinary melee continues.
Phase 2 below adds finite preparation pauses without changing summon scaling or cap.
The visible summon event and newly visible Skeletons are the factual cues.
Defeat the source to stop future waves; kill or kite threatening adds when their
pressure warrants delaying source damage. Killing adds does not reset the cap.
Existing adds survive source death until killed or the run ends.

**Ash Tyrant** starts a ground warning after **3 active AI seconds** when the
player is within its inclusive **112-unit detection range** with clear sight.
Ongoing pursuit beyond detection does not authorize a new ground aim. Its center
is the player's position at acquisition, fixed for the
entire **1-second** BLAST warning, with **32-unit** radius. At expiry it resolves
once for **2× attack power** as fire damage before resistance/defensive effects,
only when the player is inside or on the circle and center-to-player sight is
clear. It does not track later player movement. A wall or closed door can block
the blast. The Tyrant continues moving and ordinary fire attacks during the
warning; leaving the circle is not invulnerability against its shots. After
resolution, five active seconds elapse before another warning, so the usual
warning-to-warning interval is six seconds. There is no dedicated recovery
pause. Reposition attempts start after four active seconds and repeat every six
seconds, choosing a legal unoccupied destination from existing nearby offsets
that maximizes distance from the player. They have no advance warning and do
not move an existing blast center. At under 48 units it also retreats normally.
Once committed, the BLAST countdown continues on simulation time even if the
player moves out of detection or beyond the Tyrant's 240-unit return leash.
Losing perception prevents new acquisition; it does not freeze a pending circle.

Counter and retaliation resolve during the triggering hit. If that reaction kills
the attacker, its remaining actions stop in the same update: no follow-up ordinary
attack, summon wave, or on-hit elite effects occur. Volatile still follows its
explicit once-only delayed death-burst contract.

Acquisition, summon and reposition clocks can pause on idle/perception and
distant-return paths; the committed BLAST countdown continues. All these clocks
freeze when simulation is paused. Boss death cancels its pending
warning and future summons. No general stun/interrupt mechanic exists; slows
affect movement rather than these preparation clocks. Run transitions discard
Boss brains, warnings and enemy effects.

| Mechanic | Observable cue | Possible response | Cost of ignoring it |
| --- | --- | --- | --- |
| Warden melee | Visible enemy position/reach and attack cooldown | Keep distance, defend/Counter, spend resources on source | Repeated physical damage |
| Warden summons | Visible summon event and visible Skeletons; no advance countdown | Focus source, kite, or remove nearby threatening adds | Additional melee pressure; add-first play can prolong the duel |
| Tyrant ground blast | Fixed BLAST circle, radius and remaining time | Leave and hold outside until resolution, use mobility/defense, kill source | One double-power fire hit if still inside with clear sight |
| Tyrant fire shots/retreat/reposition | Visible position, reach/cooldown and actual movement | Close during useful attack windows, break sight, budget defense | Repeated fire damage or lost attack time while pursuing |

Native warnings and public Python `world.hazards()` use the same immutable,
fog-filtered circle facts. `world.enemies()` exposes visible positions, health,
reach, cooldown and statuses; visible Boss ability events describe actions
already begun. Scripts cannot query the future summon/reposition decision or
hidden Boss clocks.

For monster level M, tier T and Trial C (zero outside Trials), Boss health is
`180 × (1 + .07×(M−1) + .12×(T−1) + .12×C)` and attack power is
`3 × (1 + .035×(M−1) + .08×(T−1) + .06×C)`. Normal tiers use their upper monster
level for Bosses; Trials use tier 7's upper level plus `2×C`. Timing, reach and
radius do not scale.

### Grave Warden phases

Grave Warden is the Catacombs melee/summoning boss. Its phases share the base
stats, ordinary attacks and six-summon lifetime cap described above.

Phase 1 uses ordinary melee and summons. The first engaged update at **HP ≤ 50%**
enters Phase 2 once, emits visible phase-change feedback, and pauses attacks,
movement and the summon clock for **1.2s**. There is no immunity, healing, mark
removal or kill event. `boss_transition` and `boss_phase_2` are transient visible
status facts; the phase marker lasts until encounter cleanup.

Phase 2 retains core melee/summons between cleaves. In current perception it locks
a **36-unit** circle at its own position, stops moving/attacking/summoning during
**1.2s** of `WARDEN CLEAVE` warning, then resolves once for **2× attack power**
physical **direct** damage to the player and owned minions in the circle with LOS.
The boss cannot move its committed center. It resumes ordinary behavior during
**6s** of cleave recovery, then may prepare again. Death during transition/warning
cancels that pending strike. Existing adds survive boss death as before. There is
no active fight persistence or schema change.

Once started, both the transition and cleave countdown continue on simulation
time if the player leaves detection range, including a phase that began before
the boss's ordinary idle state changed. Returning to the circle does not postpone
its original deadline. An escaped target takes no damage outside the circle or
through blocked geometry; a completed countdown does not grant perception for
a fresh cleave or advance the paused summon clock.

Evade's existing .2s direct-hit window can avoid the cleave. Ground hazards remain
hazardous during Evade; Evade does not remove zones or interrupt any timer. Frontal
physical Shield Guard can mitigate the cleave and generate existing bounded Resolve;
it cannot guard fire zones or Volatile. Eligible Berserk incoming damage retains
its 1.2× drawback; hazards retain existing exclusions. Mark, Measured Step and
Counter retain existing contracts. No class-specific response is required: normal
movement can leave each committed circle, and ranged attacks remain legal.

## Elite combat affixes

Volatile, Warden, Pursuer and Arcane Zone share the elite registry and reward
classification with Fast, Armored, Vampiric, Fire Enchanted, Frozen and Teleporting.
Ordinary enemies gain no affixes. Existing Tier 1–2 fast/armored slots and optional
encounter compositions retain their declared baseline modifiers. Tier 3–5 selects
one modifier; Tier 6+ and Trial 7+ select at most two, without duplicates. Lower
Trials normally retain one; the [Elite Vanguard mutator](DUNGEON_MUTATORS.md)
upgrades one-affix nonboss Elites to two, including optional encounter members.
Selection snapshots encounter RNG state, selects one/two modifiers from the six
stat/on-hit/reposition IDs, then uses that snapshot for a 50% per-slot chance to
substitute a distinct timed/ground modifier. The detached substitution stream does
not advance subsequent encounter draws. No combat RNG is used.

| Stable ID | Simulation-time contract | Response / category |
| --- | --- | --- |
| `volatile` | Exactly one death-position circle, radius 20; 1.2s warning, one fire hit at expiry, then removed | Leave the circle; ground hazard, 1× source attack power; no secondary enemy kills or rewards |
| `warden` | First warning after 3 engaged seconds; 1s warning, 2s protection at 50% incoming damage, 5s recovery | Wait, change target or attack through reduced damage; one damage calculation, no immunity or permanent stats |
| `pursuer` | First warning after 3 engaged seconds; 1s warning, 3s at 1.6× current movement, 5s recovery | Reposition/use terrain; ordinary collision and ordinary navigation; base speed unchanged |
| `arcane_zone` | First placement after 3 engaged seconds; fixed current visible player position, legal floor; radius 20, 1.2s warning, 3s active, fire ticks every .5s including activation/expiry; earliest next placement 8s after prior placement | Leave the circle; persistent ground hazard, 1× attack power each tick; one zone per source |

Warden/Pursuer status observations are `warden_warning`, `warden_active`,
`pursuer_warning`, `pursuer_active`; absence means inactive/recovering, and hidden
scheduling is not exposed. Once acquired, a warning resolves after its full
one-second simulation interval even if the player escapes and the source returns
home to idle. Its finite protection/speed effect then expires normally; returning
cannot replay an expired warning. Idle enemies outside detection acquire no new
warnings, and acquisition/recovery clocks retain their engaged-AI timing.
Hazard labels distinguish `VOLATILE`, `ARCANE WARNING`
and `ARCANE ACTIVE`. Only currently visible geometry enters observations.
Warnings mechanically provide the listed intervals before resolution; these are
not native readability or human fairness claims. Zones affect the player and owned
minions, with ordinary resistance/LOS checks. They do not damage other enemies.

All state is transient. Death removes protection, pursuit and Arcane Zone; Volatile
alone survives corpse removal until its single delayed resolution. Run teardown
clears every pending mechanic. Existing death accounting owns XP, Paragon, loot,
Purge membership and optional completion exactly once. Supported pairs include
Volatile/Pursuer, Warden/Arcane Zone and Pursuer/Arcane Zone; counts stay at two.

## Composition and eligibility

Ashen Catacombs and Infernal Crypt use a cycling ordinary roster at tier 1.
Tier 2+ uses immutable two-member encounter definitions in
`game/dungeon/themes.py`, cycling from a seeded offset: frontline, protected
ranged, and one special paired with one ordinary frontline. Catacombs combines
Skeleton/Zombie, Fallen/Archer, Zombie/Cultist, or Mauler/Skeleton. Infernal combines
Imp/Hellhound, Bone Knight/Pyromancer, Hellhound/Wraith; Cantor/Imp joins at tier 3.
The first ordinary room excludes Maulers and Cantors. At most one of these roles occurs
per room; there are no support/heavy combinations. Theme unlocks are unchanged.

At normal tiers 1–7, each ordinary room has **two normal placements plus at most
one elite placement**. Higher-tier density is bounded as described below. The
initial elite uses the five-member theme pool; tactical substitutions are separate. Boss rooms and the empty entrance room are unchanged. Layout,
placement coordinates, level draws and elite draws retain their owned RNG streams;
a separate seeded composition stream selects roles. No extra waves or respawns.
Trials inherit tier-7 theme content and use the density profile below.
Their promotion rule can turn Maulers or Cantors into elites. See
[theme composition](DUNGEON_THEMES.md) for tactical substitutions.

Normal profile, base XP 20, source-level scaling, Gold/material and item-generation
paths apply to every ordinary role. There is no guaranteed role-specific loot.
Changing roles can change combat outcomes and subsequent reward RNG consumption;
same-layout equality does not imply same whole-campaign loot.

## Bounded density profiles

Normal tiers 1–7 and Trials 1–10 keep two ordinary slots plus at most one room
elite. Tiers 8–10 and Trials 11–15 add one melee monster to up to three ordinary
rooms per dungeon. Introductory, special, entrance and boss rooms are excluded.
The additional slot never introduces ranged pressure or a second Mauler/Cantor.
Normal density additions are not elite. Trials use their ordinary promotion roll,
whose per-enemy chance caps at Trial 10's 70%; this is not a bound on the resulting
Elite share. Elite Vanguard can additionally promote 15% of the remaining eligible
ordinary placements, rounded down. Every Elite still has at most two modifiers.

Ordinary generated room population is at most four: three ordinary placements
and one room elite. Initial placement has an upper bound of
`3 × (rooms − 2) + 1 + at most 3`, counting the boss and excluding the entrance.
Room counts vary by theme. Grave Warden can separately summon at most six
Skeletons over its lifetime. Optional events add their own bounded guardians or
waves, described in [Dungeon events](DUNGEON_EVENTS.md); they are not included in
the initial-placement bound.

A brain retains bounded preparation/phase timers. Each current source owns at
most one ground zone; a pending Volatile death retains its one delayed burst.
Nonstacking haste affects at most two ordinary allies. Sight, doors and acquisition
determine how many enemies engage simultaneously; population bounds do not imply
a separate active-threat director.

## Python and persistence

`world.hazards()` returns visible warnings and active ground hazards. Existing frozen
`HazardView` fields remain compatible; `duration` (default 1 second) and `label`
(default BLAST) describe the visible timer and cue. A SLAM has duration 1.2
and label SLAM. Positions stay fixed. Reading views does not advance time.
`world.enemies()` exposes CHANT/HASTE through existing immutable `effects`.
Haste's source is the generic `ember_chant` string, never a hidden Cantor ID.
Views expose no future decisions or recommended destinations.

Definitions and encounter tables are static. Enemies, warnings and temporary
effects are run-local and do not resume when a character loads in town.
