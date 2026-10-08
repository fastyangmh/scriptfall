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
with scripting API **1.0** and save schema **16**.

Nine classes are playable: **Warrior, Ranger, Mage, Rogue, Martial Artist, Summoner, Knight, Barbarian and Assassin**.
Assassin prepares one visible target and consumes a finite mark window with a deliberate melee hit.
Barbarian generates Fury on melee hits and spends it on heavy blows or vulnerable
Berserk windows; see [the Barbarian rules](docs/gameplay/CLASS_MECHANICS.md#barbarian-core-f9).
Knight uses Resolve, a committed frontal guard and a finite defensive position; see
[the Knight rules](docs/gameplay/CLASS_MECHANICS.md#knight-core-f8).
The foundational Summoner core started with four actives, three passives and two transient
minion types; see [its gameplay rules](docs/gameplay/CLASS_MECHANICS.md#summoner-core-f4).
After F19, Warrior/Ranger/Mage each have nine actives and nine passives;
Rogue/Martial Artist each have nine actives and eleven passives.
Summoner/Knight/Barbarian/Assassin each have five actives and four passives. Skills have ranks 1–10, a skill-point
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

## Maintenance after the 2026-10-07 review

Current source has complete active-skill feedback mappings, class-matched natural
Legendary drops for all nine classes, tick-boundary sub-level XP autosaves and
shorter Set tooltip text. The [maintenance record](docs/reviews/2026-10-07/MAINTENANCE.md)
links regression evidence and remaining limits. The [original findings](docs/reviews/2026-10-07/FINDINGS.md)
retain their earlier baseline observations. Owner native/frozen acceptance and
human balance remain unverified for the repaired source.

## Play the macOS candidate

The v0.4.0 release target is **macOS on Apple Silicon only**. Windows has no
supported v0.4.0 release. No public download is configured in this repository.
Open `Scriptfall.app`, create or continue a named character, and use Learn to Play,
Controls and Settings from the title or Escape menu. Packaged players need no
Python installation or terminal. The build uses an ad-hoc signature and is not
Apple-notarized; distribution limitations are recorded in the
[v0.4 release notes](docs/releases/v0.4.0/RELEASE_NOTES.md) and
[earlier preparation report](docs/releases/v0.4.0/RELEASE_REPORT.md).
The 2026-10-07 integration handoff records a locally prepared candidate; its
receipts live on the owner desktop. Owner-operated source/frozen acceptance
remains untested. See the [acceptance handoff](docs/releases/v0.4.0/STABILIZATION_ACCEPTANCE.md).
The [repository review](docs/reviews/2026-10-07/REPORT.md) records newly reproduced
baseline defects and validation limits; see the maintenance record for repaired source behavior.
The current source includes all nine classes listed above; Summoner, Knight, Barbarian and Assassin native/frozen acceptance is pending.

With default controls, WASD/arrows move, Space attacks, 1–4 use equipped
actives, F collects nearby loot and E interacts. Approach town NPCs before using
services. I opens Inventory, B opens Build/Skills, and Q uses a Health Potion.
The dungeon HUD shows Potion count/readiness and the current binding; Build shows
base and effective costs/cooldowns separately. Inventory statistics include final
poison/lightning bonuses (percentages, not DPS). Death shows a brief run/context
notification after returning to town, with unknown damage cause left unknown. F4 opens/focuses programming;
The **Examples** tab provides searchable maintained lessons, requirements and read-only
previews; explicit Load replaces only the buffer with dirty-script protection.
Command/Ctrl+S saves code in the editor and F5 runs the saved file. With programming
focus, F6 pauses/resumes automation; F9 stops it. F7 pauses simulation and F8 steps
one tick. Inventory, Build, Forge, Settings and Pause freeze combat and automation;
management actions still validate and save without advancing time. A TARGET ring
identifies the last selected living, visible enemy. Ordinary resolved ranged hits
show an immediate trace and impact; ground-hazard warnings precede their damage.
The [authoritative controls reference](docs/controls/CONTROLS.md) covers the
full keymap and panel navigation. See [Python workflow and controls](SCRIPTING.md) and the in-game Controls
for the full workflow. Controls supports confirmed remapping, conflict rejection and
reset-one/reset-all. Custom controls persist as global user settings; C remains
the default Evade key. Menu recovery and Programming shortcuts remain fixed.

There are four [dungeon themes](docs/gameplay/DUNGEON_THEMES.md), normal tiers 1–10, a level-40 character cap, Legendary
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
Schema 5–15 saves migrate forward to schema 16. Existing gear and Gold are preserved;
older saves receive default +0 enhancement, empty potions and non-Set membership where needed.
Character Stash holds 60 equipment items per character; carried inventory remains
30 slots. Approach the town chest and interact normally. Select one item, then
Enter or the labeled transfer button deposits/withdraws it without auto-equipping.
Tab switches inventory/stash; Escape closes. Both lists offer name/rarity/level
sorting and text/rarity/slot filtering. See [scripting and organization rules](SCRIPTING.md#inventory-organization-and-character-stash).
Sale/salvage protection follows each item through inventory, equipment and stash.
L protects and Shift+L unprotects the inspected item while alive in town (stored items
require chest access). Protection covers sale/salvage only. Merchant Sell and
Blacksmith Salvage use explicit Space/click multi-selection; sorting/scrolling
preserve IDs, filtering clears hidden IDs. Enter opens an exact paged preview,
then confirms; Escape cancels. Legendary, Set and enhanced items show warnings.
Both manual and Python batch actions revalidate service access and unchanged
quotes, persist once, and roll back the whole batch on failure. See
[the F6.2 contract](SCRIPTING.md#item-protection-and-bulk-salesalvage).
Guaranteed +5 Blacksmith enhancement and Merchant Health Potions are implemented.
Eighteen [Equipment Sets](docs/gameplay/SETS.md) add cumulative equipped 2/3/4-piece
class bonuses, normal enhancement/reroll/salvage/sale and factual Python inspection.
Blacksmith H opens Enhance (Shift+H from bulk Salvage; H there filters slots) and V returns to Forge; see
[economy rules and controls](docs/gameplay/ECONOMY.md). Visuals and audio remain placeholders.
Current [progression rules](docs/gameplay/PROGRESSION.md) cover finite Trials 1–15.
Current schema-16 saves cannot be opened by v0.3; use copied data for compatibility testing.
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

- [Documentation index](docs/README.md): current guides and historical evidence.
- [Latest pinned-source review](docs/reviews/2026-10-07/current-source/REPORT.md): technical/gameplay assessment and individual findings at its recorded baseline.
- [Baseline playtest guide](docs/reviews/2026-10-07/PLAYTEST.md) and [current source checklist](CONTRIBUTING.md#current-source-manual-checks): native checks and subjective gameplay observations.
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
up to three attribute/skill/Talent recipes per character, with optional exact
equipment capture. B → Tab → Tab opens Presets. Build-only application retains
current gear; full equipment application moves the captured owned items between
equipment, inventory and stash atomically. Python scripts are never switched. All mutations require a living character in town.

## Bounded Paragon progression (F3)

Paragon belongs to each character and unlocks at normal level 40. Normal level,
Skill Point supply, skill costs, attribute budget, dungeon/Trial access and four
skill slots are unchanged. Paragon levels 0–20 each earn one Paragon Point.
Available points are level minus validated investments: 20 total points versus
40 possible investments, so even a capped character chooses a profile.

Existing eligible monster-death XP uses one simulation pipeline. Below level 40,
only normal XP advances. An award crossing level 40 spends exactly what normal
progression needs and sends the remainder to Paragon once. Subsequent eligible
awards advance Paragon; no normal level-up rewards are granted. Dummies remain
ineligible. At Paragon 20 progress is zero, the UI shows MAX, and further eligible
XP is discarded with no hidden bank or future completion grant. Old discarded
XP is never reconstructed.

For transitions 0→1 through 19→20, provisional requirements are
10,000 / 12,000 / 14,000 / 16,000 / 18,000 / 20,000 / 22,000 / 24,000 /
26,000 / 28,000 / 30,000 / 32,000 / 34,000 / 36,000 / 38,000 / 40,000 /
42,000 / 44,000 / 46,000 / 48,000 XP, totaling 580,000. These are finite,
centralized thresholds, not the normal level curve. The F3 report records legal
high-tier XP samples and estimated run counts; initialized fixtures do not prove
natural campaign progression or human-approved pacing.

| Node ID | Flat effect per point | Investment cap |
| --- | --- | --- |
| `max_health` | +10 maximum health | 10 |
| `armor` | +1 armor | 10 |
| `max_resource` | +2 maximum primary resource | 10 |
| `resource_regeneration` | +0.2 primary resource/second | 10 |

All classes use these existing stats, including Martial Artist Spirit regeneration
through the derived-stat tick resolver. Modifiers add once to existing sources;
ordinary percentage modifiers and stat caps apply. Preview final values can differ
from nominal flat gains or appear rounded. Zero investments preserve combat stats.

Open the existing Build panel and cycle Tab through Skills, Attributes, Presets,
and Paragon. Up/Down selects a node; Enter previews then confirms one point;
Esc cancels; R previews free reset and Enter confirms. Allocation/reset require a
living level-40 character in town and revalidate current budget/node cap. Current
HP/resource only clamp downward; these actions do not heal, refill or reset
cooldowns. Reset clears only investments, preserving earned level/XP.

Python uses `player.paragon` (immutable level, xp, xp_required, allocations,
available_points, capped), `player.preview_paragon(node, quantity=1)`,
`player.allocate_paragon(node, quantity=1)` and `player.reset_paragon()`.
Preview returns current investment/budget, cost/remaining, nominal effect/node cap,
and authoritative before/after final Stats without RNG, events, spending or saving.
Commands share manual authority; observations reuse the existing callback snapshot.

Presets contain attributes, learned ranks and ordered four slots; F24 optionally
captures exact equipment IDs. Old presets remain Build only. In Presets, F3
selects capture during save/overwrite and F4 selects Full / Build only apply.
Saving a preset excludes Paragon; applying preserves current Paragon progression
and investments. Preset/attribute/skill previews include active Paragon modifiers.

Schema 14 adds one forward migration from schema 13 with character-local level 0,
XP 0 and zero investments. Normal level/XP and existing budgets, presets, items,
rolls, currencies, history and scripts retain their existing contracts. No retroactive
points or conversion of capped normal XP. Invalid structures/budgets use normal
corruption handling. Failed ordinary XP saves remain pending; failed allocation/
reset rolls back and retry captures live state. Stale readers cannot overwrite a
newer committed character. Native/frozen interaction acceptance remains pending.

Optional seeded dungeon encounters now offer explicit health, combat, and Gold risks.
See [F5.1 dungeon events](docs/gameplay/DUNGEON_EVENTS.md) for choices and rewards.

Normal dungeons now select Boss Hunt, Purge or Seal Breaker. The HUD shows the
requirement and progress; mandatory targets remain fog-hidden. See the
[dungeon objective guide](docs/gameplay/DUNGEON_OBJECTIVES.md) for the rules and
public scripting API. Abyss Trials retain their current boss objective.


### Ground Loot Filter and Auto-Loot (F13)

The existing settings panel provides separate Show ground and Auto-Loot rules for
Common, Magic, Rare, Legendary, Set, Gold and materials. Show ground defaults to
all categories. Set metadata takes precedence over rarity; hiding Sets or
Legendary requires its own explicit toggle. There are no presets or scoring rules.
Hide changes presentation only: markers, labels and manual click/F-key selection.
Known ground drops remain in scripting queries, and `player.pickup(drop_or_id)`
can explicitly collect a filtered drop under normal sight/range/capacity rules.
Fog discovery and current line of sight remain separate from display filtering.

Auto-Loot defaults off. Its independent category policy initially allows Gold and
materials only. It examines at most 64 live candidates every 250 ms and uses the
normal 24-unit pickup radius, current sight and canonical pickup command. Full
inventory leaves equipment in the world; independently eligible currency/materials
continue. Status appears on the ground HUD without repeated pickup notifications.
Potions have no ground-drop representation and therefore no ground policy toggle.
Auto-Loot never equips, protects, stashes, sells or salvages items.

Rules persist in existing global game settings, shared between characters using
the same database, with no gameplay schema or API version change. Existing settings
load show-all and Auto-Loot off. Python exposes frozen `player.loot_filter`,
`player.auto_loot_policy`, `player.auto_loot_enabled` and `player.auto_loot_status`;
configuration changes use the manual settings panel. Ordinary pickup and Auto-Loot
share the existing deferred application-save lifecycle: failed saves retain live
ownership for retry, rather than rolling back or acknowledging durable storage.

The Skills list supports arrows, mouse wheel and row clicks. Long row names use
ellipsis while the selected full skill name remains visible below the list;
rank/type and the four shared slots stay explicit. Skills details include all
current and next-rank facts, wrapped to the measured column
width. PageUp/PageDown or the wheel over Skills details scrolls them; the wheel
over the list selects skills. Small windows fit the complete canvas with matching
pointer coordinates; larger windows retain integer scaling.
Enhance and Forge reroll/power selection follow item identity when owned gear
changes. If the selected item is removed, select again before previewing; pending
quotes are cancelled.
The current bounded owner desktop checklist is in the
[combined acceptance handoff](docs/releases/v0.4.0/STABILIZATION_ACCEPTANCE.md).

## Class Talent Specializations (F25)

Build Tab cycles **Skills → Attributes → Presets → Paragon → Talents**. Each of
nine classes has two ordered three-node paths. Talent Points are separate from
Skill, Attribute and Paragon Points: one is earned at each of levels **20, 24,
28, 32, 36, 40**, for six total. Tier 1/2/3 cost **1/1/2**; previous-tier
prerequisites apply. A full path costs four, both cost eight, so level 40 can
complete one path and take the other path's first two nodes. Mixing is legal.

| Class | Path A | Path B |
| --- | --- | --- |
| Warrior | Vanguard: deliberate Rage spending and advance sequencing | Juggernaut: finite Bulwark/War Cry pressure |
| Ranger | Marksman: binding and precision | Pathfinder: Reposition and cost windows |
| Mage | Arcanist: successful Pulse generation and spell sequencing | Elementalist: burn/cold interaction |
| Rogue | Venom: existing poison and finishers | Duelist: full Combo cycling |
| Martial Artist | Flow: full Flow and Turning Sweep | Retaliation: class Counter follow-through |
| Summoner | Commander: finite Focus/Regroup ward opportunity | Binder: summon/paired ward efficiency |
| Knight | Bastion: frontal Guard inside Sanctuary | Arbiter: positional Resolve spending |
| Barbarian | Berserker: committed vulnerable speed windows | Ravager: calm-state Fury Strike sequencing |
| Assassin | Precision: single ready Mark and Prepared Dart | Wayfarer: Measured Step preparation |

Up/Down or click selects; Enter previews then confirms; R previews a free reset
in town; Esc cancels and the wheel scrolls details. Nodes show textual locked,
available or allocated states, prerequisites, exact costs and effect contracts.
Allocation/reset use one required save; failures restore allocation, stats,
absolute vitals and transient tokens. Reset refunds weighted Talent costs only.
No heal/refill or skill cooldown refresh occurs. Invalid boosted class windows
are removed after successful persistence; existing resolved DoT snapshots remain
cast-earned outcomes. Equipment, skills, attributes and Paragon are preserved.

New Build-only and Build + Equipment presets capture Talents, including explicit
empty allocation. Old presets **without** Talent data preserve current Talents.
F24 Full and Build-only application both apply Talents atomically with the build;
Build-only preserves equipment and both modes preserve Paragon. Existing schema
16 and API 1.0 remain: character build JSON optionally contains a `talents` map,
preset JSON optionally contains a `talents` recipe. Old characters default to zero
spent points, with earned points derived from level, without automatic allocation.

The [F25 report](docs/releases/v0.4.0/FEATURE_F25_REPORT.md) lists all 18 path IDs,
54 stable node IDs, exact mechanics, controlled receipts and acceptance limits.
