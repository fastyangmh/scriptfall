# The Scriptfall journey

Open **M → Journey** (or your rebound World details key), then use **[ / ]** to
switch pages and **PageUp/PageDown**, arrows or the wheel to read. Inspection
pauses simulation and Python. The town sidebar also shows the next goal.

The broken archive beneath town gives your character a finite seven-chapter
journey, from a first expedition to mastery of the Abyss. This is a journal over
the existing game rules, not a separate campaign mode or a new set of levels.

| Chapter | Goals |
| --- | --- |
| First Light | Successfully exit normal tier 1 |
| The Lost Roads | Successfully exit normal tiers 2 and 3 |
| A Memory of Embers | Successfully exit normal tiers 4 and 5 |
| The Breach | Successfully exit normal tiers 6 and 7 |
| The Last Vault | Successfully exit normal tiers 8, 9 and 10 |
| Into the Abyss | Successfully exit each Abyss Trial 1–5 |
| Code Your Destiny | Successfully exit each Abyss Trial 6–15 and reach level 40 |

Each distinct required tier or Trial is one goal. Level 40 is one additional goal
in the final chapter. Every theme counts; there is no requirement to replay a
tier in each theme. A Trial on tier-7 geometry counts as a Trial, not a normal
tier-7 clear. Completed later goals remain recognized if earlier goals are missing.
The next goal selects the earliest incomplete chapter. It explains the level
requirement when a normal tier is still locked. This guidance is not a promise
that your current build can defeat that tier.

Finish the dungeon objective **and interact with its active exit** to earn a
clear. Killing its boss, completing an objective without exiting, dying or using
Return to Town does not complete a journey goal. Repeating an earned clear still
provides ordinary gameplay rewards but adds no duplicate chapter progress.
Training does not count. See [objective rules](DUNGEON_OBJECTIVES.md) and
[progression](PROGRESSION.md) for tier access, Trials and XP.

Completed chapters reveal their aftermath. Completing all seven reveals the
ending and leaves the character playable: refine a build, earn Paragon levels,
replay tiers/Trials or create another class. There are no additional journal
rewards, achievements, stat bonuses or unlock restrictions.

## Existing characters and Python

The journal derives from each character's current level and saved successful-run
records. Existing characters receive earned recognition immediately. No new save
schema, quest counter or claim transaction is introduced. Normal save/recovery
rules still apply; unsaved gameplay does not become durable by opening the journal.

`world.journey` exposes the same detached, immutable facts to Python. Reading it
does not move, enter a dungeon, consume RNG, save, advance time or grant rewards.
See [the API reference](../../API_REFERENCE.md) for all fields.
