# Random dungeon events and risk/reward decisions (F5.1)

Each normal dungeon or Trial has one or two optional events, selected and placed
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
combat, XP, and drops. A cache does not unlock the exit: boss defeat still does.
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
See [scripting](../../SCRIPTING.md#optional-dungeon-events-f51) for observation
fields and event facts.
