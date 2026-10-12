# Normal dungeon objectives

Every normal dungeon selects one objective on entry. The sidebar, paused World details and immutable
`world.objective()` view show its name, requirement, progress/required, completion,
boss-defeated fact and next action. Targets remain hidden by ordinary fog.
Abyss Trials retain their existing boss objective without seals or Purge accounting.

All four [themes](DUNGEON_THEMES.md), including Winding Ossuary and Ember Halls,
support these same objectives and selection probabilities. Their default layouts
have enough ordinary rooms for three seals. Mandatory terrain remains connected
through ordinary openable doors; Evade is never required for reachability.

| Objective | Selection probability | Exit requirement |
| --- | --- | --- |
| Boss Hunt | 60% | Defeat the original boss |
| Purge | 25% | Defeat every initial dungeon hostile, including the original boss |
| Seal Breaker | 15% | Activate all objective seals and defeat the original boss, in either order |

Selection uses `Random(seed ^ 0x0B1EC71 ^ (tier << 16))` and one `randrange(100)`:
0–59 Boss Hunt, 60–84 Purge, 85–99 Seal Breaker. Seal placement continues only
this dedicated stream. Geometry, ordinary population, optional-event placements,
combat and loot streams do not consume objective RNG. Host fixtures can set
`DungeonConfig(objective=...)`; gameplay entry commands provide no override.
Boss Hunt keeps the original geometry, enemies, boss rewards and exit loop.

Purge snapshots the IDs of the generated enemy roster before optional interactions
can spawn enemies. Each first authoritative death removes one ID and increases
progress once, regardless of whether the player or a friendly Summoner minion
lands the final hit. Required hostile summoners count; their later summoned
hostiles do **not** count. Friendly minions, training actors, Cursed Cache guards,
Elite Hunt members, Trial Chamber waves and every other later actor are excluded.
Only aggregate counts are public; no hidden enemy IDs, names or locations.
Generated rooms and population retain the existing connected-room/pathfinding
invariants, with ordinary doors that the player can open. No transient roster
scan determines completion.

Seal Breaker places three seals in distinct ordinary rooms (two in a minimum
four-room fixture). Seals avoid existing objects and initial monsters. They add
no encounter or reward. They appear as cyan rings and discovered minimap markers.
`world.seals()` returns only discovered `ObjectView` values. Click/E and
`player.interact(seal)` submit the same authoritative `Interact` command with
normal discovery, range, geometry and living-player checks. Each seal changes
from `unused` to `used` once. Repeated activation cannot add progress. Seals can
be activated before or after the boss; the exit remains locked until both rules
are satisfied. Pathfinding never routes to undiscovered seals.

[Random events and optional encounters](DUNGEON_EVENTS.md) remain independent.
Accepting, refusing, failing or ignoring them cannot change the objective or gate
its exit. Mandatory interactions consume no optional event rewards. Combat keeps
the existing exactly-once ordinary XP/drop pipeline; objectives add no economic
bonus. Completion unlocks the existing portal once and emits `objective_completed`
with only `objective_type`. Each discovered activation emits `seal_activated`.
Returning through the portal uses the existing tier/progression/completion path.

During active gameplay, **R** returns a living player to town from anywhere in a
normal dungeon or Abyss Trial; scripts can queue `world.return_to_town()`.
This ends the run as incomplete, retaining earned XP, owned items and currencies
and restoring HP/resource. Uncollected ground loot and run-local encounters are
discarded. Returning this way never records a clear, unlocks the next Trial or
grants completion XP, even when the objective and boss are already complete.
Use **E/click at the active exit** or nearby `world.exit_dungeon()` to complete the
run. Open panels and the focused editor retain their keys; close them or focus
gameplay before using the return shortcut.
Manual return pauses running Python with its script state retained; F6 resumes.
The API leaves automation under the script's control.

Objective membership stores integer IDs only and is never serialized. Death
invalidates it; recovery/return to town clears it. Runtime close/restart clears it;
character restoration creates a fresh town simulation. Saves keep acquired
resources/builds, with no mid-dungeon resume. Run numbers and initial IDs prevent
late old deaths from progressing a new objective. Detached views remain immutable
observation facts and cannot mutate authority.

The maintained full bot (example 08) reacts to discovered seals through public
queries and ordinary approach/interaction. Beginner examples remain small teaching
policies; existing player-authored scripts are preserved and may need objective
awareness to finish Seal Breaker. There is no hidden-route or strategy API.

Abyss Trial rules and completion XP policy: [Dungeon Mutators](DUNGEON_MUTATORS.md).
