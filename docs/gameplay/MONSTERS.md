# Monsters and encounters

Scriptfall 0.4.0 retains two themes, the existing density and reward rules,
and scripting API 1.0. Tuning below is provisional; human playtesting is deferred.

## Existing role audit

| Monster ID | Theme | Role | Behavior and counterplay | Reusable components / overlap |
| --- | --- | --- | --- | --- |
| skeleton | Catacombs | melee | Ordinary pursuit; kite or defend | navigation, basic damage; frontline |
| fallen | Catacombs | melee | Faster fragile pursuit; focus or kite | same AI; frontline |
| zombie | Catacombs | melee | Slow durable pursuit; keep distance | same AI; durability, no telegraph |
| skeleton_archer | Catacombs | ranged | Physical shot, retreats nearby; close or break sight | range, LOS, visual arrow |
| cultist | Catacombs | ranged | Fire shot, retreats; close or use resistance | ranged elemental pipeline |
| grave_warden | Catacombs | boss/melee | Up to six Skeleton summons; defeat source or adds | bounded summons; no new summoner needed |
| imp | Infernal | melee | Fast fragile pursuit; focus or kite | ordinary frontline |
| hellhound | Infernal | melee | Fast repeated melee; defend or kite | attack cooldown; no actual charge |
| pyromancer | Infernal | ranged | Fire shot at longer distance; close or break sight | elemental ranged damage |
| bone_knight | Infernal | melee | Armored slow frontline; elemental attacks or kite | durability; no warned heavy attack |
| wraith | Infernal | ranged | Cold shots, periodic legal reposition; close or break sight | collision, reposition; reuse rather than add teleporter |
| ash_tyrant | Infernal | boss/ranged | Reposition and fixed delayed ground blast; leave warning circle | existing ground warning already fills delayed-area role |
| elite modifiers | both | modifiers | fast, armored, vampiric, fire_enchanted, frozen, teleporting | stats, healing, elemental damage, slow, reposition; no normal support role |

## Existing Boss mechanics and counterplay

Both Bosses have base health **180**, attack power **3**, attack speed **1**
and detection **112 units**. Grave Warden has armor 8, movement 26 and melee
reach 20; Ash Tyrant has armor 6, movement 24, fire resistance 30 and fire-shot
reach 90. Ordinary attacks resolve immediately with clear sight and reach,
then start a `1 / attack_speed` cooldown; there is no committed windup or
projectile collision for these attacks. Moving out of reach or breaking sight
prevents subsequent attacks, not a hit already resolved. Ordinary attacks use
the live player position. Both use the ordinary armor/resistance, Counter and
retaliation damage pipeline.

**Grave Warden** summons up to two Skeletons in walkable horizontal neighbor
cells after **2 active AI seconds**, then at **5-second** intervals, with a
lifetime cap of **six**, including dead adds. Blocked cells reduce that wave;
there is no guaranteed two-add wave or replacement of killed adds. Summons use
the source's current monster level, dungeon tier and Trial scaling, with normal
Skeleton base stats and no inherited Boss-only bonus. There is no preparation
warning, locked future target or special recovery: ordinary melee continues.
The visible summon event and newly visible Skeletons are the factual cues.
Defeat the source to stop future waves; kill or kite threatening adds when their
pressure warrants delaying source damage. Killing adds does not reset the cap.
Existing adds survive source death until killed or the run ends.

**Ash Tyrant** starts a ground warning after **3 active AI seconds** when sight
is clear. Its center is the player's position at acquisition, fixed for the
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

These clocks can pause on the legacy idle/perception and distant-return paths;
they are not unconditional wall-clock timers. Boss death cancels its pending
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
hidden Boss clocks. Automated avoidance is engineering evidence, not human
readability acceptance.

For monster level M, tier T and Trial C (zero outside Trials), Boss health is
`180 × (1 + .07×(M−1) + .12×(T−1) + .12×C)` and attack power is
`3 × (1 + .035×(M−1) + .08×(T−1) + .06×C)`. Normal tiers use their upper monster
level for Bosses; Trials use tier 7's upper level plus `2×C`. Timing, reach and
radius do not scale. Counterplay measurements for Batch C2 retain these rules
unchanged; isolated full-health level-40 starter duels are not complete Trial
clears or natural progression. See the current stabilization report for scope
and measured policy tradeoffs.

## Added roles and counterplay

**Crypt Mauler** (`crypt_mauler`, Catacombs, tier 2+) fills the normal warned
heavy-melee gap. Base durability equals Zombie rather than increasing global
scaling. Within 26 units with clear sight and detection, it stops and fixes a
26-unit circle at its own position. The SLAM warning lasts **1.2 simulation seconds**.
It resolves once for 2× ordinary physical damage if the player remains in that
circle and both source-to-center and center-to-player sight are clear. Walls and
closed doors block damage. It then waits **4 seconds** before preparing again;
it can pursue during recovery but has no instant basic attack. Leave the circle,
use mobility, defend/counter, or kill it during preparation. Slows affect pursuit,
not the preparation timer. Death cancels the slam. Losing perception does not
move the fixed warning; it prevents new acquisition and hidden-player pursuit.
There is no stun/interrupt framework added here.

**Ember Cantor** (`ember_cantor`, Infernal, tier 3+) fills the nearby-support gap.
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

## Composition and eligibility

Tier 1 keeps the original cycling roster and population RNG behavior exactly.
Tier 2+ uses immutable two-member encounter definitions in
`game/dungeon/themes.py`, cycling from a seeded offset: frontline, protected
ranged, and one special paired with one ordinary frontline. Catacombs combines
Skeleton/Zombie, Fallen/Archer, Zombie/Cultist, or Mauler/Skeleton. Infernal combines
Imp/Hellhound, Bone Knight/Pyromancer, Hellhound/Wraith; Cantor/Imp joins at tier 3.
The first ordinary room never uses the new roles. At most one new special occurs
per room; there are no support/heavy combinations. Theme unlocks are unchanged.

At normal tiers 1–7, each ordinary room has **two normal placements plus at most
one existing elite placement**. Higher-tier density is bounded as described below. The elite uses the original theme pool and probability, never
a new role. Boss rooms and the empty entrance room are unchanged. Layout,
placement coordinates, level draws and elite draws retain their owned RNG streams;
a separate seeded composition stream selects roles. No extra waves or respawns.
Trials inherit tier-7 theme content; the appended Trials use the bounded density profile below.
Their existing promotion rule can turn either new normal type into an elite;
normal dungeon elite slots continue to select only the original pool.

Normal profile, base XP 20, source-level scaling, Gold/material and item-generation
paths apply unchanged to the additions. No guaranteed special loot is added.
Changing roles can change combat outcomes and subsequent reward RNG consumption;
same-layout equality does not imply same whole-campaign loot.

## Python and persistence

`world.hazards()` returns only visible warning circles. Existing frozen
`HazardView` fields remain compatible; `duration` (default 1 second) and `label`
(default BLAST) now describe the visible timer and cue. A SLAM has duration 1.2
and label SLAM. Positions stay fixed. Reading views does not advance time.
`world.enemies()` exposes CHANT/HASTE through existing immutable `effects`.
Haste's source is the generic `ember_chant` string, never a hidden Cantor ID.
No new queries, future decisions, helper destinations, or event spam are added.

Current save schema is **11**; application version remains **0.4.0**. Definitions
and encounter tables are static; enemies, warnings and temporary effects are not
serialized into town. Character caps, skills, equipment and economy are unchanged.

## Bounded density profiles

Normal tiers 1–7 and Trials 1–10 keep two ordinary slots plus at most one room
elite. Tiers 8–10 and Trials 11–15 add one melee monster to up to three ordinary
rooms per dungeon. Introductory, special, entrance and boss rooms are excluded.
The additional slot never introduces ranged pressure or a second Mauler/Cantor.
Normal additions are not elite; new Trials use the existing promotion rules,
capped at Trial 10's 70% ordinary promotion and two modifiers per elite.

Room population is at most four (three ordinary slots plus the normal elite
slot); default 8–10 rooms give a starting bound of 28, versus 25 previously.
Grave Warden retains a lifetime maximum of six summons, including dead summons;
there are no waves/respawns. Total spawned entities are bounded by 34 (28 in
Infernal). The total bounds scale with an explicitly supplied room configuration:
`3 × (rooms − 2) + 1 + at most 3`, plus six Catacombs summons.
A single brain holds at most one special preparation and one boss blast. Existing
nonstacking haste targets two ordinary allies; no buff multiplication is added.
These are population bounds, not a new active-threat director. Existing sight,
doors and acquisition determine how many enemies engage at once.
