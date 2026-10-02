# Scriptfall: Code Your Destiny

Scriptfall is an offline programmable ARPG where manual play and Python automation
share the same authoritative game simulation. Explore procedural dungeons, collect
gear, and edit your strategy while the game runs. Python submits ordinary actions;
movement, combat, cooldowns, resources and item ownership follow the same rules.

```python
from scriptfall import player, world


def update():
    enemy = world.nearest_enemy()
    if enemy:
        player.attack(enemy)
```

## Current state

The current source version is **0.4.0**,
with scripting API **1.0** and save schema **13**.

Five classes are playable: **Warrior, Ranger, Mage, Rogue and Martial Artist**.
Each has eight active skills; Warrior/Ranger/Mage have eight passives each,
and Rogue/Martial Artist have ten each. Skills have ranks 1–5, a skill-point
budget and exactly four shared active/passive loadout slots. Build changes and
free respec take place in town. Ordinary attack remains available outside the slots.
The detached Programming Window shares the game runtime and retains unsaved
editor state when hidden and reopened.

Current v0.4.0 stabilization has source regression coverage; native/frozen
acceptance remains pending. Dedicated human playtesting remains deferred and
balance is provisional. See the
[v0.4 release notes](docs/releases/v0.4.0/RELEASE_NOTES.md),
[current acceptance status](docs/releases/v0.4.0/STABILIZATION_ACCEPTANCE.md) and
[roadmap](ROADMAP.md).

## Play the macOS candidate

The v0.4.0 release target is **macOS on Apple Silicon only**. Windows has no
supported v0.4.0 release. No public download is configured in this repository.
Open `Scriptfall.app`, create or continue a named character, and use Learn to Play,
Controls and Settings from the title or Escape menu. Packaged players need no
Python installation or terminal. The build uses an ad-hoc signature and is not
Apple-notarized; distribution limitations are recorded in the
[v0.4 release notes](docs/releases/v0.4.0/RELEASE_NOTES.md) and
[earlier preparation report](docs/releases/v0.4.0/RELEASE_REPORT.md).
Native/frozen acceptance for the current stabilization changes remains
environment-blocked; no new validation candidate has been built. See the
[current acceptance report](docs/releases/v0.4.0/STABILIZATION_ACCEPTANCE.md).
The release includes all five classes listed above.

In the current build, WASD/arrows move, Space attacks, 1–4 use equipped
actives, F collects nearby loot and E interacts. Approach town NPCs before using
services. I opens Inventory, B opens Build/Skills, and Q uses a Health Potion.
The dungeon HUD shows Potion count/readiness and the current binding; Build shows
base and effective costs/cooldowns separately. Inventory statistics include final
poison/lightning bonuses (percentages, not DPS). Death shows a brief run/context
notification after returning to town, with unknown damage cause left unknown. F4 opens/focuses programming;
Command/Ctrl+S saves code in the editor and F5 runs the saved file. With programming
focus, F6 pauses/resumes automation; F9 stops it. F7 pauses simulation and F8 steps
one tick. The [authoritative controls reference](docs/controls/CONTROLS.md) covers the
full keymap and panel navigation. See [Python workflow and controls](SCRIPTING.md) and the in-game Controls
for the full workflow.

There are two dungeon themes, normal tiers 1–10, a level-40 character cap, Legendary
powers, salvage/material crafting, affix rerolls, a power library, fifteen finite
challenges and a permanent town training dummy. The Blacksmith owns existing
salvage/reroll/Legendary crafting. The General Merchant offers fixed equipment and Health Potions
and buys carried equipment for integer Gold. Merchant Left/Right selects Buy/Sell; E/C selects Equipment/Consumables;
Enter previews then confirms; Escape closes. Equipped items must be unequipped
before sale. Gold drops use normal pickup and take no inventory slots.

Town dummy attacks use existing DPS instrumentation indefinitely. Approach it
and press E to reset metrics. It grants no XP, loot or Gold. The Python
`world.start_training()` lesson retains its bounded ten-second measurement and
now requires proximity to the dummy. `player.gold`, `world.gold_drops()`,
`world.town_npcs()` and `world.merchant_offers()` expose read-only economy facts.
Schema 5–12 saves migrate forward to schema 13. Existing gear and Gold are preserved;
older saves receive default +0 enhancement, empty potions and non-Set membership where needed.
Guaranteed +5 Blacksmith enhancement and Merchant Health Potions are implemented.
Five [Equipment Sets](docs/gameplay/SETS.md) add cumulative equipped 2/3/4-piece
class bonuses, normal enhancement/reroll/salvage/sale and factual Python inspection.
Blacksmith H opens Enhance and V returns to Forge; see
[economy rules and controls](docs/gameplay/ECONOMY.md). Visuals and audio remain placeholders.
Current [progression rules](docs/gameplay/PROGRESSION.md) cover finite Trials 1–15.
Schema-13 saves cannot be opened by v0.3; use copied data for compatibility testing.
[Monster roles](docs/gameplay/MONSTERS.md) describe warned melee, support encounters
and bounded high-tier density.

## Saves and scripts

Packaged macOS data lives in `~/Library/Application Support/Scriptfall/`, outside
the app, without version subfolders. It contains `scriptfall.db`, per-character
`scripts/<character UUID>/player.py` and bounded local logs. Repository launches
use `saves/`. Use `--user-data /path` or `SCRIPTFALL_USER_DATA` to isolate data;
explicit `--database` and `--script` paths are supported.

Existing scripts are preserved. Schema upgrades retain a coherent `.db.bak`
backup; corrupt or unsupported saves open recovery instead of resetting data.
Characters resume in town. Normal quits and Return to Title save game state;
unsaved editor buffers require Command/Ctrl+S. Back up your data before updating
or recovering a save. Replace the application to update and retain the data folder.
There are no accounts, telemetry, uploads or automatic updates.

## Develop

Python 3.12+ and uv are developer tools:

```sh
uv sync --locked --extra dev --extra build
.venv/bin/python -m scriptfall
.venv/bin/python -m pytest -q
.venv/bin/python tools/check_docs.py
```

See [contributing guidelines](CONTRIBUTING.md) for repository organization, coding
conventions, generated documentation and validation requirements.

Maintained validation tools write reproducible results under ignored
`build/validation/`:

```sh
.venv/bin/python -m tools.run_tests
.venv/bin/python -m tools.campaigns
.venv/bin/python -m tools.mobility_parity
.venv/bin/python -m tools.build_audit
.venv/bin/python -m tools.validate_examples
.venv/bin/python -m tools.catalog_audit
.venv/bin/python -m tools.save_layouts
```

The campaign runner defaults to one worker to preserve ordinary script budgets.
Native window/build acceptance uses `tools.programming_acceptance` with
`--controller tools/native_content_controller.py`; pass `--executable` for the
frozen build. These checks use temporary saves and require native desktop access.

`--new --class mage --auto` and `--play` are developer shortcuts; `--training`
is nonpersistent. Run an example with
`--new --class mage --script scripts/examples/mage_fire.py --auto` after
reviewing its policy; choose the matching character class for class-specific scripts.
Build the current stable candidate on an Apple Silicon macOS host:

```sh
.venv/bin/python tools/build_release.py --platform macos
```

Use CPython 3.13.2 for the candidate's retained runtime notices/provenance:
`uv sync --locked --extra dev --extra build --python 3.13.2`.

For an isolated validation build, add `--output-dir dist/Scriptfall-macOS-validation`.
The application version is 0.4.0. Local stable preparation does not publish a release.

The version module determines the output directory, currently
`dist/Scriptfall-macOS-0.4.0/`. Stable validation is recorded in the release report.
Reproduced validation output belongs in ignored `build/validation/` or an isolated
temporary directory. Ordinary test receipts and screenshots do not belong in `docs/`.

## Documentation

- [Architecture](ARCHITECTURE.md): simulation, persistence, scripting and UI boundaries.
- [Contributing](CONTRIBUTING.md): source layout, coding conventions and checks.
- [Scripting](SCRIPTING.md): controls, lifecycle, lessons and public strategies.
- [API reference](API_REFERENCE.md): generated catalog and live signatures.
- [Art direction](ART_DIRECTION.md): visual guidance and asset workflow.
- [Roadmap](ROADMAP.md): remaining work and future candidates.
- [Build roster](docs/gameplay/BUILDS.md): current skills and strategies.
- [Release records](docs/releases/v0.4.0/RELEASE_REPORT.md): versioned preparation and validation.

Scriptfall source uses the [MIT License](LICENSE), copyright © 2026 Austin Yang.
See [credits](CREDITS.md), [third-party notices](THIRD_PARTY_LICENSES.md),
[LGPL source delivery](LGPL_DISTRIBUTION.md) and [rebuild instructions](RELINKING.md).
Bundled dependencies retain their own licenses; required notices and LGPL
provenance remain in the repository and release resources.

F1 [attribute allocation](docs/gameplay/BUILDS.md#attribute-allocation-f1) adds
a separate level-derived budget, class allocation benefits, pure previews and
free town reset. B → Tab opens Attributes; native/frozen interaction acceptance
remains pending.

F1.1 [saved build presets](docs/gameplay/BUILDS.md#saved-build-presets-f11) stores
up to three complete attribute/skill recipes per character. B → Tab → Tab opens
Presets; previews use current gear, and applying a recipe never switches items
or Python scripts. All mutations require a living character in town.
