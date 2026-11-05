# Scriptfall: Code Your Destiny

Scriptfall is an offline programmable ARPG. Explore procedural dungeons, collect
gear and build a character, using manual controls or your own Python strategy.
Both submit commands to the same simulation: visibility, range, movement,
cooldowns, resource costs and item ownership follow the same rules.

```python
from scriptfall import player, world


def update():
    enemy = world.nearest_enemy()
    if enemy:
        player.attack(enemy)
```

See the [release candidate notes](docs/RELEASE_NOTES.md).

The application version is **1.0.0rc4**, scripting API **1.0**, save schema **17**.
The nine classes are Warrior, Ranger, Mage, Rogue, Martial Artist, Summoner,
Knight, Barbarian and Assassin. Every class uses a **5×5 skill gem board**. Fit learned active and passive gems on the board,
then put compatible supports against their edges. Four quick bindings give direct manual
access. An unbound active still works through gem autocast or a Python strategy. See the
[gem board guide](docs/gameplay/SKILL_SYSTEM.md) for placement, linking and progression.
The [完整技能圖鑑 / bilingual skill catalog](docs/gameplay/SKILL_CATALOG.zh-TW.md) lists
135 distinct class skills by name, Python ID, starting ownership, level and cost.
Six support gems and the Prism are listed separately.
Normal levels end at 40, dungeon tiers at 10, Trials at 15 and Paragon at 20.
See the [gameplay guides](docs/README.md#play-and-build-a-character) for the rules.

## Start playing

From a macOS Apple Silicon build, open `Scriptfall.app`, then create or continue
a named character. The packaged game needs no separate Python installation.
Controls, Learn to Play and Settings are available from the title and Pause menu.
Esc or Back in Controls returns to the screen that opened it; during rebinding
or confirmation, Esc cancels that operation first.
For source installation and building, see [Develop](#develop).

| Default control | Action |
| --- | --- |
| Arrow keys | Walk; diagonal speed is normalized |
| Tab / Shift+Tab or Z | Select next / previous visible enemy |
| Space | Attack in place |
| 1–4 | Use equipped active skills |
| C / Q | Evade along movement or last facing / use a Health Potion |
| E / F | Interact with a nearby object / collect nearby loot |
| R | Return to town from a dungeon; restart while dead |
| I / B | Open Inventory / Skills in the Character workspace |
| M | Open paused World details and discovered map |
| F4 | Open or focus the Programming Window |
| F3 / Esc | Settings / cancel the innermost action, then Pause |

Keyboard skills use your selected target, movement or facing. Shift+skill uses
an explicit world-pointer aim. Clicking an enemy, item or object submits an
in-range action; clicking ground never starts walking or pursuit. Gameplay
bindings can be changed in Controls; arrows and recovery/editor shortcuts stay
fixed. The [controls reference](docs/controls/CONTROLS.md) lists every action,
mouse alternative, context and confirmation flow.

During active dungeon gameplay, press **R** to return to town from any location
without waiting to die or reaching the exit. You keep earned XP, carried/equipped
items and currencies, and recover full HP and class resource. The current run
ends as incomplete: uncollected ground loot and temporary encounters are lost,
and no clear, next Trial unlock or completion XP bonus is awarded, even if the
objective is already complete. Use **E at the active exit** to complete a run.
R has no return action for a living player already in town or training; open
panels and the focused editor retain their own input.
Manual return pauses running Python so it cannot immediately enter another
dungeon. Its script state is preserved; press **F6** to resume automation.

## Read the screen and manage your character

The default window is **1280×720**. Settings sizes 1/2/3 select
640×360 / 1280×720 / 1920×1080. The complete canvas fits resized windows with
nearest-neighbor scaling and centered letterboxing. Changing sections or opening
the embedded editor preserves the chosen window size.

Click a ground item name to inspect its properties and equipment comparison;
inspection stays live and pickup still requires range and inventory capacity.
Wheel over the right sidebar to read status/objective messages without pausing;
M opens paused World details, Discovered map and Journey.
Journey connects ten normal tiers and fifteen Abyss Trials into seven chapters,
with next-goal guidance and an ending at level 40 after all tiers and Trials are
completed. Successful exits count; repeats, deaths and retreats do not add progress.
Existing saves receive recognition from their saved run history. See the
[journey guide](docs/gameplay/JOURNEY.md).

**Character** has seven sections: **Overview, Inventory, Skills, Attributes,
Presets, Paragon and Talents**. I opens Inventory; B opens Skills. Use tabs or
[ / ] to switch sections, Tab to change focus and Esc to cancel the innermost
operation. The [controls reference](docs/controls/CONTROLS.md) covers selection,
scrolling, item inspection and confirmations.

Character sections, World details, town services, Settings and Pause freeze both
simulation and Python. Valid management commands still apply and save; closing
resumes without catch-up. Dungeon event choices and Programming remain live
unless explicitly paused.

Approach town NPCs to trade, craft or use the 60-item Character Stash; carried
inventory holds 30 items. Protected items cannot be sold or salvaged. Batch
services preview their items, rewards and warnings before confirmation. See
[economy](docs/gameplay/ECONOMY.md) for transactions and storage, and
[builds](docs/gameplay/BUILDS.md) for equipment, attributes and presets.

## Write a strategy

F4 opens the Programming Window. **Examples** offers searchable lessons and
read-only previews. Load replaces the editor buffer only, with Save/Discard/Cancel
for unsaved edits. Cmd/Ctrl+S saves; F5 runs the saved file. Running scripts watch
saved-file changes. F6 pauses/resumes Python, F9 stops it, F7 pauses the simulation
and F8 advances one tick. Opening programming itself does not pause play.

Manual arrows temporarily take priority over automation. Python `player.attack`
can pursue and repeat its basic attack; manual Space attacks once in place.
Scripts are trusted local Python with execution limits, not a security sandbox.
Start with the [programming guide](SCRIPTING.md), [example catalog](scripts/examples/README.md)
and [generated API reference](API_REFERENCE.md).

## Saves and scripts

Packaged macOS data lives in `~/Library/Application Support/Scriptfall/`, outside
the application. It contains `scriptfall.db`, per-character
`scripts/<character UUID>/player.py` and local logs. Repository launches use
`saves/` by default. Use `--user-data /path` or `SCRIPTFALL_USER_DATA` to isolate
data; the command-line data directory takes precedence over the environment.
Explicit `--database` and `--script` paths are supported and remain independent
of that directory. Without a data-directory override, repository launches with
either path use its parent for other user data, preferring the database parent
when both paths are supplied. Packaged launches retain the platform data directory
unless it is explicitly overridden.

Existing scripts are preserved. Save migrations retain a coherent `.db.bak`;
unsupported or corrupt saves open recovery instead of resetting data. Characters
resume in town. Normal Quit and Return to Title save the character and prompt for
unsaved editor changes. Back up the data folder before updating or recovery.
There are no accounts, telemetry, uploads or automatic updates.

Settings and control bindings are shared by characters in the same database.
Ordinary character saves preserve preferences changed by another session;
other open sessions load those changes when reopened, not live.

**Characters → Delete Character** requires confirmation and permanently removes
that character's progress and items, but keeps scripts and global settings.
Names, UTC timestamps and short IDs help distinguish identical names. A running
session that detects deletion at a save boundary stops play and Python instead
of recreating the character. Return to Title and Quit remain available.

Character menus use installed fonts. Missing glyphs fall back to `[U+XXXX]` with
an installation hint; saved names are unchanged. System fonts are not bundled.
See [architecture](ARCHITECTURE.md) for persistence and multi-session contracts.

## Develop

Use Python 3.12+ and the locked dependencies:

```sh
uv sync --locked --extra dev --extra build
.venv/bin/python -m scriptfall --help
.venv/bin/python -m scriptfall
.venv/bin/python -m tools.run_tests
.venv/bin/python tools/check_docs.py
```

`--training` starts a nonpersistent session. `--new --class mage --auto` creates
an automated character; choose a matching class when supplying a class-specific
`--script`. Review example policies before running them.
`--seed` accepts integers from **-9223372036854775808 to 9223372036854775807**.
Invalid seed overrides exit before opening a save. New characters default to 0;
implicit dungeon seeds add the entered-run count and wrap within that signed
64-bit range. Explicit script entry seeds follow the same supported range; see
[the programming guide](SCRIPTING.md#api-discovery-and-immutable-views).

Build the macOS Apple Silicon application with:

```sh
uv sync --locked --extra dev --extra build --python 3.13.2
.venv/bin/python tools/check_docs.py
.venv/bin/python -m tools.sync_examples --check
.venv/bin/python tools/build_release.py --platform macos
```

The version module determines output under `dist/`; `--output-dir` selects an
isolated build destination. Building checks staged documentation links, but does
not replace the full documentation check above or the test suite. Local building
does not publish or notarize an app.
Validation output belongs in ignored `build/validation/` or temporary directories.
See [Contributing](CONTRIBUTING.md), [Architecture](ARCHITECTURE.md),
[Art direction](ART_DIRECTION.md), [tools](tools/README.md) and [Roadmap](ROADMAP.md).
The [documentation index](docs/README.md) groups the maintained guides by task.

Scriptfall source uses the [MIT License](LICENSE), copyright © 2026 Austin Yang.
Bundled dependencies retain their own licenses; see [credits](CREDITS.md),
[third-party notices](THIRD_PARTY_LICENSES.md), [LGPL distribution](LGPL_DISTRIBUTION.md)
and [rebuild instructions](RELINKING.md).
