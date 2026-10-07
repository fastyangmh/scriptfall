# Random dungeon events and risk/reward decisions (F5.1 / F5.2)

Each normal dungeon or Trial keeps its one or two F5.1 optional events, selected and placed
by seed in ordinary rooms. Events avoid doors, existing objects, monsters,
the entrance room, and the boss room. Event generation uses a separate random
stream and preserves existing geometry, encounters, and ordinary loot rolls.

Approach the diamond `!` marker to see the risk and reward. Click the named
accept button or **Leave**. Interact inspects the event without spending anything.
Choices do not pause combat; clear nearby threats before deciding. Leaving
consumes that event for the current run without a cost or reward.

| Event | Risk | Reward |
| --- | --- | --- |
| Blood Altar | Pay 25% of maximum HP, rounded up; current HP must exceed the cost | +20% attack power for 20 seconds and two chest loot rolls |
| Cursed Cache | Spawn three guardians at the current dungeon/Trial level | Three elite loot rolls after every guardian dies |
| Forgotten Wager | Pay 20 Gold per dungeon tier; 50% chance of losing the stake | A win pays three times the stake, for a net gain of twice the stake |

Rewards use existing progression-adjusted loot tables and appear on the ground;
rolls retain those tables' drop chances. Guardians also have ordinary monster
combat, XP, and drops. A cache does not unlock the exit: the normal dungeon objective (or Trial boss) does.
The altar buff refreshes rather than stacking with another blood altar.

Choices resolve once. Insufficient health/Gold, an overflowing Gold reward,
blocked geometry, unavailable guardian space, or an invalid/stale target reject
the decision without consuming the event. Wager outcomes are deterministic for
the same seed, tier, Trial, and event placement and consume no combat or item RNG.

Events and buffs follow the existing run lifecycle: death, restart, or returning
to town discards dungeon objects and unfinished caches. Saves retain character
resources and acquired gear, while loading starts in town; saves do not resume
an in-progress dungeon. Event completion adds no permanent progression unlock.

Python can inspect `world.dungeon_events()` and submit
`player.choose_event(event, "accept")` or `player.choose_event(event, "leave")`.
See [scripting](../../SCRIPTING.md#optional-dungeon-events-f51--f52) for observation
fields and event facts.


## Optional dangerous rooms (F5.2)

After F5.1 placement, a separate `seed ^ 0xF502 ^ (tier << 16) ^
(challenge << 24)` stream makes one 40% spawn roll. A successful roll appends at
most one Elite Hunt or Trial Chamber marker (equal type selection) to an existing
ordinary room. Rooms containing a F5.1 event, the entrance and boss rooms are
excluded. At least four free interior cells must exist; otherwise placement may
be omitted. No walls, doors, ordinary monsters, F5.1 placements or loot streams
change. Discovery uses the existing fog rules: hidden markers, hidden enemies
and unrolled rewards are unavailable through Python. Neither encounter is needed
for the boss, exit, tiers or progression.

| Encounter | Explicit risk | Completion bundle |
| --- | --- | --- |
| Elite Hunt | Fight two complementary elites; kiting is allowed | Both defeated: 10 Gold/tier and 2 elite loot rolls |
| Trial Chamber | Remain in the marked room through two waves of two enemies; leaving fails | All four defeated: 10 Gold/tier and 3 elite loot rolls |

Hunts in Ashen Catacombs and Winding Ossuary pair an armored Crypt Mauler (frontline/slam) with a fast
Skeleton Archer (ranged pressure). Infernal Crypt and Ember Halls pair an armored Bone Knight
with a fire-enchanted Pyromancer. Chamber wave one pairs Zombie/Archer or
Bone Knight/Pyromancer; wave two pairs fast Fallen/Cultist or fast Hellhound/Wraith.
All use existing AI, stats, modifiers and tier/Trial scaling. There are no bosses,
new monster types, timers, or infinite waves. Ordinary room enemies can remain
nearby, so clearing the room before acceptance reduces interference.

The diamond `!` marks an available optional encounter. Inspecting it shows the
requirements; click **Start hunt**, **Start chamber**, or **Leave**. Combat does
not pause. The nearby panel shows active state and chamber wave, then terminal
state. Logs show activation, wave changes, completion/reward and rejection/failure.
The Programming Window focus and command-routing rules are unchanged.

Encounter IDs are the existing run-qualified object IDs. Undiscovered objects
are absent from public views; a discovered marker is `available`. Accept moves
it to `active`; leave moves it to `expired`. Completion moves it to `completed`
before resolving its single reward bundle. Repeated commands and later update
passes cannot spawn enemies or grant that bundle again. Membership is a private
tuple of enemy IDs, not serialized enemy objects. Two simultaneous final deaths
resolve once. Missing encounter members fail rather than count as kills.

For the chamber, the player must remain within the existing room's cell rectangle
at each simulation update; no new arena geometry is added. Leaving, death, missing
members or unavailable second-wave space sets `failed` and removes surviving
encounter members without unearned drops. Ordinary rewards from already defeated
members remain earned. Hunt activation commits its enemies until defeat, player
death or return to town; leaving its room does not cancel the hunt. Returning to
town discards active encounters with a failure fact. Death/load/restart use the
existing run cleanup. Town-only save restoration remains unchanged: saves keep
acquired inventory/resources, but do not restore active encounters or ground loot.
Restarting a dungeon creates a new run, not a replay of a completed reward ID.

Friendly minions fight through ordinary owner attribution and the existing
exactly-once monster XP/drop path; they cannot choose events. Completion watches
all required enemy deaths, independent of the killer or control method. Ordinary
monster rewards remain separate from the one completion bundle.

Equipment uses the existing progression-adjusted elite table, including its drop
chance and rarity weights; no Legendary/Set guarantee is added. The completion
Gold is placed through the existing currency/pickup system. Equipment and Gold
completion rolls use separate SHA-256 streams keyed by seed/tier/Trial/cell/type,
purpose, run and existing loot namespace. They do not advance ordinary combat or
item RNG. Ordinary member deaths still consume their normal loot streams.
`tools.f5_2_measurements` records 100 samples per encounter at tiers 1/3/7/10 and
Trial 15 plus twelve six-class public-runtime combat fixtures. These are initialized
automated measurements, not human-validated economy balance. See the
[F5.2 report](../releases/v0.4.0/F5_2_REPORT.md) for measured outputs and acceptance status.

Python uses the unchanged `world.dungeon_events()` and
`player.choose_event(event, "accept" / "leave")` authority. Immutable views expose
`effect`, `state`, public `description`, `choices`, and current `wave`; they provide
no strategy advice, hidden reward contents, private membership, or future rolls.
Facts additionally include `dungeon_event_wave` and `dungeon_event_failed`.

F5.3 [normal dungeon objectives](DUNGEON_OBJECTIVES.md) exclude all optional event
enemies from mandatory progress. Boss defeat alone unlocks Boss Hunt/Trials;
Purge and Seal Breaker also require their declared mandatory content.
