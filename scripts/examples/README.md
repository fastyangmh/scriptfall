# Example progression

Run a script with `--script scripts/examples/<name>.py --auto` or open Programming (F4), choose **Examples**, preview and explicitly Load it
into the current editor buffer. Save and Run/Reload remain separate actions. Class strategies require the matching class. These are
player-authored policies, not engine scores or recommended optimal builds.

| Stage | Examples | Purpose |
| --- | --- | --- |
| Combat and observations | 01_basic_combat, 02_health_and_survival, 03_class_skills | Attacks, health/resource checks and class skill readiness |
| Loot and navigation | 04_loot_pickup, 05_auto_equip, 06_dungeon_explorer | Ownership, conservative stat comparisons and public exploration |
| Scripting loop | 07_events, 08_full_bot | Event cursors and a complete combat/loot/dungeon loop |
| Build policies | 09_whirlwind_build, 10_crit_ranger, 11_fire_mage, 12_frost_mage | Small configured strategies using the shared scripts/build_strategy helper |
| Loot and crafting | 13_fire_loot_filter, 14_salvage, 15_reroll, 16_legendary_library | Class loot preference, salvage, reroll and power library commands |
| Endgame and measurement | 17_challenge_runner, 18_training | Finite challenge entry and training measurements |
| Character stash | 19_stash | Inspect character storage or transfer one explicitly chosen ID through town authority |
| Equipment policies | warrior_build, ranger_build, mage_build | Short examples of distinct class stat tradeoffs without a dungeon bot |

## Complete class strategies

Each has a four-slot build, public navigation and loot loop, and a specific
combat policy. Higher-level skills are learned only when available in town.
The [build guide](../../docs/gameplay/BUILDS.md) describes their policies and
requirements. Examples do not inject equipment or grant ranks.

| Class | Examples | Combat policy |
| --- | --- | --- |
| Warrior | warrior_whirlwind, warrior_burst, warrior_defensive | Area Rage spending, Rally setup, guarded retaliation |
| Ranger | ranger_crit, ranger_aoe, ranger_mobility | Priority burst, group shots, slow/reposition windows |
| Mage | mage_fire, mage_frost, mage_lightning | Maintain burn, slow before Ice Lance, Mana and chain targets |
| Rogue | rogue_crit, rogue_poison, rogue_trap | Priority finishers, poison spreading, controlled trap placement |
| Martial Artist | martial_flurry, martial_counter, martial_spirit | Flow generators/multihits, visible threat timing, centered burst |

## Simpler starter policies

`rogue_crit_starter`, `rogue_poison_starter`, `rogue_trap_starter`,
`martial_flurry_starter`, `martial_counter_starter` and `martial_spirit_starter`
use smaller skill selections and simpler combat decisions. Compare them with
the matching complete strategies to study target selection, generator choice,
passive choices and setup timing. Both sets use the same public API and ordinary
command rules; starter here describes the policy, not a guaranteed level-1 loadout.

`tools.check_docs` statically checks all 52 Python examples; it does not run them.
For bounded execution on matching classes and isolated fixtures, run:

```sh
.venv/bin/python -m tools.validate_examples --output build/validation/examples-review.json
```

Choose a new output filename for each run; the validator refuses to overwrite an
existing receipt. This is a separate command, not a result implied by a docs check
or package build, and does not guarantee every strategy clears every seed.
Full strategies retain their own boilerplate. Examples 09–12 and 14 use helpers
included in source and packaged installs.

## Shared helpers and compatibility

`scripts/build_strategy.py` is the supported shared policy builder for examples
09–12. `scripts/loot_filter.py` is an editable keep/salvage policy used by example
14 and the scripting guide. `scripts/player.py` is the retained legacy three-class
combat/loot strategy for compatibility; fresh characters use the minimal starter
from `scriptfall.scripting.templates`. The maintained complete tutorial bot is
`08_full_bot.py`. None of these repository files is a developer's local save script.

Example 03 reads the currently equipped active skills and falls back to the basic
attack when no supported ready cast is available. Example 08 and the legacy bot
resolve their named skills by ID, so empty or reordered slots do not replace their
combat policy. They do not allocate points or restore a player's loadout.

The Loot Hunter template and examples 04/13 skip unreachable known items, require
current visibility before pickup, and leave full inventories alone. Their filters
still determine which items they consider; they do not open doors or fight enemies.

Example 14 skips protected items before applying its keep/salvage policy.
Example 16 can apply Twin Flame to successive eligible carried Legendaries, at
most one per callback, spending one Legendary Essence for each successful change.
Review the items and stop the example when your intended changes are complete.

## Summoner examples

- `summoner_guard_starter`: level-one Spirit Bolt and Summon Guard equipped;
  two guards, nearest-target focus and one regroup after combat. No purchases,
  attributes, gear or Paragon required.
- `summoner_mixed_tactical`: level three or higher, rank-one Spirit Bolt, Summon
  Guard, Summon Spirit and Spirit Training on the board. Learn the
  latter two in town for two points. One guard and two spirits focus the lowest
  visible HP target. Below 35% owner HP, regroup while using a ready potion,
  approaching a discovered healing shrine or returning through an open exit;
  resume at 60%. With no reachable recovery, continue fighting/exploring rather
  than waiting for HP regeneration.

Both run in a dungeon or active training session, activate required seals, explore/open nearby doors and
return through an unlocked exit. Enter a dungeon yourself; these scripts leave
town build management to you. Missing required gems print a requirement message and stop
movement. Neither script reallocates points, equips gear or changes your build.
Cooldown/Mana/cap checks defer casting; placement rejection spends nothing and
attempts back off ten callbacks. Dead minions free capacity for paid resummoning.
Orders use observed state and target changes, rather than repeating every callback.
Load the chosen example explicitly, then Save and Run. Validation uses temporary
characters and the public runtime; it never overwrites `scripts/player.py`.

## Catalog and loading

`catalog.json` is the authoritative metadata allowlist for all 52 examples.
Introductory snippets, standalone strategies, class/build policies, inventory/economy
and exploration/objective lessons have distinct labels. A snippet is not a complete
bot. Requirements distinguish mandatory Summoner loadouts from suggested full-build
unlock levels; unspecified minimum levels are reported honestly. Preview the exact
code and prerequisites before loading. Browser filters include class-independent
lessons when selecting a class.

Loading changes only the current buffer and can be undone. Dirty buffers use
Save / Discard / Cancel, with conflict-safe saves; a failed Save prevents replacement.
Only explicit Save changes the user script. Run/Reload executes the saved file;
already Running scripts retain their existing saved-file watching policy.
Bundled examples remain read-only. See [the programming guide](../../SCRIPTING.md#browse-maintained-examples).

Packaged copies are generated with `python -m tools.sync_examples` from this catalog
and the canonical `scripts/build_strategy.py` / `scripts/loot_filter.py` helpers.
`python -m tools.sync_examples --check` verifies byte correspondence; do not edit
`src/scriptfall/resources/examples` or generated helper copies by hand.

## Knight examples

- [Knight starter](knight_starter.py): level one, Knight Strike / Shield Guard;
  deliberate guards toward a visible nearby threat and free melee attacks.
- [Knight Resolve position](knight_resolve.py): level five, Knight Strike /
  Judgment / Sanctuary / Resolve Discipline; hold a finite position and spend
  Resolve on burst. Intelligence allocation is optional.

Both use only public APIs, preserve the build, and require explicit runtime
activation. Loading from the catalog changes the editor buffer only.

## Barbarian examples

- [Barbarian starter](barbarian_starter.py): level-one defaults, Fury Strike /
  Heavy Swing; generate with ordinary attacks and spend within range.
- [Barbarian Berserk](barbarian_berserk.py): level five, Fury Strike / Heavy Swing /
  Berserk / Reckless Power. Learn/equip the last two in town (two points). Commit
  Fury to offensive windows with +20% eligible incoming combat damage.

Both require explicit loading/enabling, make no build edits and require no gear.
They work with dungeon navigation and ordinary training. Neither promises a clear
on every seed or modifies the user's player.py automatically.

## Assassin examples

- [Assassin starter](assassin_starter.py): actual level-one Cut/Mark defaults.
- [Assassin mobile](assassin_mobile.py): level-five Mark/Precision/Step/Energy Reserve;
  explicitly configure in town, then enable. Basic attack uses its legal rank-one
  fallback. Both use public APIs and never edit a build or load automatically.

`mage_gem_board.py` uses a Mage’s actual board to preview legal rotations for a stored Spread support in town. It places the support only when Fireball gains a link, then uses the socketed spell by ID. Pause the script to try the same arrangement with native Auto-cast enabled.
