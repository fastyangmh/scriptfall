# MVP-9 implementation report

MVP-9 adds an explicit loot → keep/equip/salvage → materials → controlled crafting
→ finite challenge loop to the existing repository. MVP-10 has not begun.

## Audit and integration plan

README, ARCHITECTURE, ROADMAP, SCRIPTING, MVP7_REPORT and MVP8_REPORT were reviewed,
along with item generation/affixes/powers, ownership, saves, progression, loot,
compare(), immutable APIs and town interactions. The preserved staged MVP-8 tree
passed **431 tests in 756.91 seconds** in an isolated copy. Baseline public seed-123
campaigns completed at Warrior 7,885 / Ranger 7,111 / Mage 7,549 ticks; post-change
normal campaigns reproduce those exact results, final HP/stats and item counts.

The integration plan kept five boundaries: frozen item instances/static content;
command-owned town crafting; detached character resources and atomic SQLAlchemy
saves; existing dungeon generation/scaling/history for challenges; frozen snapshots
for manual UI and Python. No combat, inventory, scripting or persistence rebuild
was introduced. Earlier staged files and player.py remain intact; no commit or
staging changes were made.

## Validation

**593 tests passed in 894.16 seconds**, retaining all 431 baseline cases.
The final mouse-hit-area adjustment additionally passed 61 UI/presentation checks
and another native Cocoa forge run. The strengthened sole-source Legendary
activation/reload check also passed. New tests cover 113 crafting cases,
38 endgame/measurement cases, four forge UI cases, two end-to-end scenarios and five automatically discovered example parameters.

Crafting validates type/level/tier, prefix/suffix preservation, duplicate-family
prevention, unchanged other affixes, locked slot, increasing costs, insufficient
materials, stale choices, immutable views, extraction/application eligibility,
duplicate unlocks, exact reloads, mid-save rollback/retry and migration rollback.
Challenge generation covers all ten levels across both themes; public automation
completes Challenge 1 with all three classes in both themes. Death retains gear/XP,
returns to town and does not complete a challenge. Training tests compare actual
combat measurements, critical counts, fixed simulation duration, DPS and replays.

The first broad run found missing-layout compatibility issues in two older
hand-built dungeon fixtures. Those paths now treat missing challenge metadata as
zero; targeted regressions pass. An initial live baseline reference-file check
also overlapped API document regeneration; the isolated 431-test baseline above
removes that ambiguity.

## Materials, salvage and transactions

`game/crafting.py` owns the economy. Balances are separate character resources,
never inventory instances. Salvage requires an alive character in town and an
owned carried item; equipped/foreign/stale items reject before changes. Successful
salvage permanently removes the item and grants deterministic configured materials.

| Rarity | Scrap | Arcane Dust | Legendary Essence |
| --- | ---: | ---: | ---: |
| Common | 1 | 0 | 0 |
| Magic | 2 | 0 | 0 |
| Rare | 2 | 1 | 0 |
| Legendary | 0 | 2 | 1 |

Yield depends only on rarity for this milestone. Configuration is centralized in
SALVAGE_YIELDS. Legendary salvage also unlocks its power ID once; duplicate
extraction grants the same material yield. Old powerless Legendaries grant materials
without unlocking anything. No gold, vendor or implicit engine auto-salvage exists.

Application captures the coherent runtime operation and saves item deletion,
balances, unlocks, provenance and character sequence inside one existing repository
transaction. Injected failure while inserting balances preserves the entire prior
commit. The runtime retains the coherent pending operation, logs failure and retries
on later ticks; gameplay salvage has no undo. UI confirmation occurs before command
submission. As with existing autosaves, a process exit before a successful retry
can lose an unsaved operation; SQLite never contains a partial salvage transaction.

## Reroll architecture and determinism

ItemInstance remains frozen. Inventory.replace preserves UUID/position; reroll
replaces exactly one roll and reconstructs modifiers from the base and ordered
rolls. Static BaseItem/AffixDefinition/LegendaryPowerDefinition data is untouched.
Generation and reroll share eligible_affixes(), roll_affix() and item_modifiers().
Candidates obey item types, minimum levels, strongest eligible tiers, same affix
kind and exclusion of other rolled families. Up to three weighted candidates are
selected without duplicate families or the current definition. All other affixes,
base, rarity, item level and power remain unchanged.

First commit stores reroll_slot; every subsequent commit must use that index.
reroll_count increases on success. Cost is `2 × (1 + count)` Scrap; Rare/Legendary
also cost `1 + count` Arcane Dust. Magic uses Scrap only; Common has no reroll slot.
No candidate scoring or universal stat preference exists in the engine.

A fresh Random uses SHA-256 of character UUID integer + item UUID + persisted
crafting sequence + selected index. Preview consumes neither materials nor any
combat/loot/generation RNG stream. Only committed randomized rerolls advance the
character sequence. Repeated preview and save/load at identical state produce
identical choices. Commands carry the preview sequence and reject stale choices.
This provides local consistency, not anti-cheat protection for trusted Python code.

Item provenance stores reroll_slot/count and power_changed, with natural/old-item
defaults None/0/False. The inventory marks the modified affix `[R]`. No verbose
action audit log or static-definition mutation is stored.

## Legendary library

Library rows persist only character ID + power ID, with a composite primary key.
The runtime set prevents duplicates. Applying a known unlocked eligible power to
a carried Legendary costs one Essence, replaces only its power and sets provenance.
Type/minimum-item-level rules remain the static power eligibility rules. Applying
an existing identical power, an unknown/locked/ineligible power, a non-Legendary or
an unaffordable operation rejects safely. No aspect inventory, power ranks or
affix rerolls accompany replacement. Existing off-class powers remain inactive
for the wrong class under the unchanged combat hook rules.

The Legendary end-to-end test uses declared deterministic test-only loot tables;
ordinary combat produces Legend A and Legend B, public pickup brings them to town,
salvage extracts Twin Flame and application replaces Frozen Heart. The transferred
item is the only equipped Twin Flame source; ordinary Fireball
produces its actual extra hit before and after runtime destruction/reload.
The loot-chase scenario uses normal production tables: clear Tier 7, collect rares,
salvage one, reroll another, equip it, complete Challenge 1, observe higher-level
loot, then destroy/load runtime and verify all materials/provenance/progress exactly.

## Finite endgame

Abyss Trials are 1–10. Access derives from character level 20 plus a successfully
returned normal Tier 7 run; completing N unlocks N+1. Interrupted or failed runs do
not complete a trial. Completion sets are runtime caches rebuilt from run history,
not additional persisted unlock flags. EnterDungeon has a default-zero challenge
field; world.enter_challenge() and manual selection submit that same command.
Existing portal range/theme/level rules and death-to-town behavior still apply.

Challenges modify the existing Tier 7 layout and existing monster/elite/boss systems.
Geometry remains seed-only. Challenge choices use a separate
`Random(seed XOR 0xAB755 XOR (level << 24))`. Normal geometry, population, loot and
combat RNG ownership remain intact. Monster levels add 2 × challenge; normal stat
scaling remains `health +7% per monster level/+12% per tier`, damage
`+3.5% per monster level/+8% per tier`, composed with the bounded modifiers below.
Summons inherit challenge scaling. Loot/chests use ordinary level-derived tables.

| Modifier | Trial configuration |
| --- | --- |
| Monster health | Add +8% × challenge to normal stat modifier sum |
| Monster damage | Add +4% × challenge to normal stat modifier sum |
| Boss strength | Additional +4% health/+2% damage × challenge |
| More elites | From Trial 4: each previously normal placement has 10% × (challenge−3) conversion chance |
| Elite complexity | One modifier at Trials 1–6; two distinct modifiers at 7–10 |
| Shrine frequency | From Trial 5: remove one deterministically chosen shrine |

Original Tier 7 elites remain placements; challenge mode chooses its declared
modifier count independently. More elites reuse the existing higher-yield elite
loot profile, without another equipment ecosystem or new rarity inflation rule.
Higher item levels stay factual progression; affix value caps remain unchanged,
and no new affix tiers above the existing level-30 tier are invented.

| Progression range | Ceiling |
| --- | ---: |
| Character level | 20 |
| Normal dungeon tier | 7 |
| Challenge level | 10 |
| Normal monster level | 36 |
| Challenge monster/boss level | 56 |
| Normal item level | 37 |
| Challenge item level | 57 |

All 48 definitions' intended tiers are reachable. Normal Tier 7 item range is
33–37; Challenge 1 is 35–39; Challenge 10 is 53–57. No endless scaling exists.

## Build measurement and economy instrumentation

The town dummy uses ordinary skills/damage/power hooks against an inert zero-armor
high-health target. It grants no loot/XP and never attacks. Start/reset restores
vitals, clears test cooldowns/effects and resets combat RNG. Damage/hits/criticals
accumulate over exactly ten simulation seconds; F7/F8 pause/step that window.
DPS means damage/window duration. Results are frozen, transient and never graded.

`tools/balance_report.py` declares a level-20/nine-generated-level-37-item fixture,
normal Tier 7 completion history and character seed 123. The next entry uses
dungeon seed 124 under the existing retained-run seed progression. Six preferred-skill/basic-fallback
policies measure the existing build themes. Duplicate powers use ordinary dedup.
These are single-target observations, not rankings, exact dungeon-controller
performance, AoE effectiveness or survivability measurements.

| Build fixture | Damage / 10s | Hits | Criticals | DPS |
| --- | ---: | ---: | ---: | ---: |
| Whirlwind Warrior | 4458.9066 | 31 | 9 | 445.8907 |
| Defensive Warrior | 3385.7460 | 21 | 6 | 338.5746 |
| Crit Ranger | 2663.9496 | 20 | 8 | 266.3950 |
| AoE Ranger | 3374.3362 | 24 | 10 | 337.4336 |
| Fire Mage | 6454.4360 | 50 | 15 | 645.4436 |
| Frost Mage | 5420.5305 | 29 | 9 | 542.0531 |

The campaign command records clear ticks, actual damage dealt/received, deaths,
Rare/Legendary drops, item levels and potential material yield. `--salvage`
explicitly submits public salvage commands after return to measure actual income,
with those extra ticks reported separately. It never loads/writes the user's save.

| Class / Trial 1 theme | Clear ticks | Received damage | Rare / Legendary drops | Scrap / Dust / Essence income |
| --- | ---: | ---: | ---: | ---: |
| Warrior / Ashen | 7723 | 69.3766 | 6 / 2 | 34 / 10 / 2 |
| Ranger / Ashen | 7033 | 16.8933 | 6 / 0 | 41 / 6 / 0 |
| Mage / Ashen | 7645 | 13.6407 | 5 / 4 | 31 / 13 / 4 |
| Warrior / Infernal | 7831 | 87.0575 | 4 / 0 | 39 / 4 / 0 |
| Ranger / Infernal | 7093 | 33.9701 | 7 / 2 | 42 / 11 / 2 |
| Mage / Infernal | 8023 | 23.2820 | 8 / 2 | 40 / 12 / 2 |

All six complete alive, with zero deaths. Campaign outputs and declared fixture
metadata are in docs/mvp9-balance.json. Ordinary public seed-123 campaigns retain
MVP-8 exact ticks/HP/equipment counts. Training measurements replay exactly; legal
candidate/generation/save-boundary replay checks are in the tests.

## Persistence migration and compatibility

Schema 5 appends character crafting_sequence, item reroll_slot/reroll_count/
power_changed and dungeon_run challenge. It creates material_balances with
nonnegative quantities/known IDs and legendary_unlocks with unique character/power
IDs. Foreign keys cascade with character deletion. Static definitions stay out of
SQLite; mapper validation covers resource/provenance/library/history consistency.
Historical migrations 1–4 are unchanged. Fresh/migrated characters receive zero
resources and an empty library; old item rolls/powers are never regenerated.

A copy of the actual MVP-8 repository database migrated 4→5 and loaded successfully.
All original table columns matched exactly: **4 characters, 73 item instances,
122 affix rows, 50 inventory rows, 23 equipment rows, 19 run records and 14 settings**.
The source save was not changed. docs/mvp9-migration.json records the comparison.
A genuine isolated schema-4 fixture also verifies item equality and forced DDL/
version rollback. Existing migration/save corruption and cross-character checks
remain in the regression suite.

## UI, scripting and events

G opens the town Forge; S/R/P selects tabs, arrows select item/candidate/power,
A chooses affix slot, Enter previews then confirms and Escape cancels. Mouse input
uses the shared display transform. The current-affix row can cycle slots; tabs,
items, candidates and confirm/cancel support clicks. Unequip gear before crafting.
Material balances occupy the forge only. All ten trial states are shown factually.
N/[ ]/T/F or portal click selects mode/level/theme and enters; Y starts the dummy.
Inventory retains Equip/Drop/Unequip/Compare and links to Forge, marking `[R]`.

Python additions (all reads immutable; all writes ordinary commands):

- player.materials(), legendary_powers(), salvage_yield(), salvage().
- player.reroll_cost(), reroll_options(), reroll(..., sequence=...), apply_legendary_power().
- world.available_challenges(), highest_completed_challenge(), challenge_progress().
- world.current_challenge(), challenge_modifiers(), enter_challenge().
- world.start_training(), training_dummy(), training_results().

The shared catalog and generated API_REFERENCE are updated. API version stays 1.0
under the existing compatible-addition practice. Objective item comparison remains
unchanged. Examples 14–18 and scripts/loot_filter.py teach editable explicit policies.

Bounded structured events include item_salvaged, materials_gained, affix_rerolled,
legendary_power_unlocked, legendary_power_applied, challenge_completed,
training_started, training_hit and training_completed. dungeon_entered additionally
carries challenge. History remains capped at 512 facts; no duplicate event bus exists.

Native Cocoa validation passed all six existing class/theme campaigns at the same
MVP-8 ticks, including bosses, skills, audio, gear/editor/settings and pause/step.
The new 111-frame Cocoa forge harness confirms salvage/reroll/extraction/application,
actual dummy attacks, one paused step and manual challenge entry, then checks saved
resources/provenance/history. Captures were inspected; the town hint layout was
adjusted after an overlapping prompt was observed, and rerun successfully.
Evidence: docs/mvp9-native-results.json, docs/mvp9-forge-results.json and screenshots.
Dummy-display training launch with unavailable audio and --no-audio also passes.
Native smoke uses accelerated ordinary fixed ticks, not sustained human playtesting.

## Known limitations and MVP-10

Crafting is deliberately small: three materials, rarity-only deterministic yields,
one locked affix, one fixed-cost power replacement and no power ranks. Crafting
requires carried gear in town; no bulk UI salvage exists. UI truncates long item
names and uses a compact confirmation flow. Preview consistency is not anti-cheat.

Training is one zero-armor single target and resets test vitals/cooldowns/effects;
its measurement is not a build rating. Results are transient. Challenge modifiers
are a small deterministic level-based configuration, not a large random mutator
system. Affix values stop growing at existing strongest tiers; higher late-game
levels do not promise stronger values on every drop. More high-level elites improve
loot opportunities; rarity weights are unchanged. All-class verification targets
Trial 1 with declared gear, not a claim every build/seed clears Trial 10.

Active dungeons still reload in town; interrupted trials remain incomplete. Failed
saves leave a pending coherent runtime change and the previous durable commit.
The trusted local Python runtime retains its documented isolation limits. Final
assets/audio, sustained human balance/usability testing and release packaging are
not claimed. MVP-10 release preparation remains unstarted, with no additional
classes/themes, infinite scaling, gold/vendors, trading, sockets, multiplayer,
seasons, leaderboards, story or Steam integration added.

## Exact launch and verification commands

```sh
.venv/bin/python -m scriptfall
.venv/bin/python -m scriptfall --editor --console
.venv/bin/python -m scriptfall --auto --script scripts/examples/14_salvage.py
.venv/bin/python -m scriptfall --auto --script scripts/examples/15_reroll.py
.venv/bin/python -m scriptfall --auto --script scripts/examples/16_legendary_library.py
.venv/bin/python -m scriptfall --auto --script scripts/examples/17_challenge_runner.py
.venv/bin/python -m scriptfall --auto --script scripts/examples/18_training.py
.venv/bin/python -m pytest -q --durations=10
.venv/bin/python -m pytest tests/test_crafting.py tests/test_endgame.py tests/test_forge_ui.py tests/test_loot_chase.py -q
.venv/bin/python -m scriptfall.scripting.runner --class warrior --seed 123 --script scripts/examples/08_full_bot.py
.venv/bin/python -m scriptfall.scripting.runner --class ranger --seed 123 --script scripts/examples/08_full_bot.py
.venv/bin/python -m scriptfall.scripting.runner --class mage --seed 123 --script scripts/examples/08_full_bot.py
.venv/bin/python tools/balance_report.py --campaigns --salvage --output /private/tmp/scriptfall-balance.json
.venv/bin/python tools/forge_smoke.py --output /private/tmp/scriptfall-forge
.venv/bin/python tools/visual_smoke.py --output /private/tmp/scriptfall-native
SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=unavailable .venv/bin/python -m scriptfall --training --no-audio --frames 3
.venv/bin/python -m scriptfall.scripting.reference --write API_REFERENCE.md
.venv/bin/python -m compileall -q src tools scripts
git diff --check
```

Review the salvage policy before running it on valued gear. Challenge automation
requires a legitimately unlocked persisted character near the town portal.
The native tools and offline report always use isolated fixtures.

## Files added and changed

Relative to the preserved pre-MVP-9 working tree: **23 files added, 30 changed**.
The five new example paths additionally expand existing example-discovery tests.

Added:

- `MVP9_REPORT.md`.
- `docs/mvp9-balance.json`.
- `docs/mvp9-dummy.png`.
- `docs/mvp9-forge-results.json`.
- `docs/mvp9-forge.png`.
- `docs/mvp9-migration.json`.
- `docs/mvp9-native-results.json`.
- `scripts/examples/14_salvage.py`.
- `scripts/examples/15_reroll.py`.
- `scripts/examples/16_legendary_library.py`.
- `scripts/examples/17_challenge_runner.py`.
- `scripts/examples/18_training.py`.
- `scripts/loot_filter.py`.
- `src/scriptfall/game/challenges.py`.
- `src/scriptfall/game/crafting.py`.
- `src/scriptfall/game/training.py`.
- `src/scriptfall/ui/forge.py`.
- `tests/test_crafting.py`.
- `tests/test_endgame.py`.
- `tests/test_forge_ui.py`.
- `tests/test_loot_chase.py`.
- `tools/balance_report.py`.
- `tools/forge_smoke.py`.

Changed:

- `API_REFERENCE.md`.
- `ARCHITECTURE.md`.
- `README.md`.
- `ROADMAP.md`.
- `SCRIPTING.md`.
- `src/scriptfall/application.py`.
- `src/scriptfall/game/commands.py`.
- `src/scriptfall/game/dungeon/generation.py`.
- `src/scriptfall/game/dungeon/interactions.py`.
- `src/scriptfall/game/dungeon/world.py`.
- `src/scriptfall/game/inventory.py`.
- `src/scriptfall/game/items/generation.py`.
- `src/scriptfall/game/items/models.py`.
- `src/scriptfall/game/items/views.py`.
- `src/scriptfall/game/models.py`.
- `src/scriptfall/game/monsters/ai.py`.
- `src/scriptfall/game/monsters/spawning.py`.
- `src/scriptfall/game/simulation.py`.
- `src/scriptfall/persistence/mappers.py`.
- `src/scriptfall/persistence/migrations.py`.
- `src/scriptfall/persistence/models.py`.
- `src/scriptfall/persistence/repositories.py`.
- `src/scriptfall/scripting/api.py`.
- `src/scriptfall/scripting/reference.py`.
- `src/scriptfall/ui/app.py`.
- `src/scriptfall/ui/input.py`.
- `src/scriptfall/ui/items.py`.
- `src/scriptfall/ui/presentation.py`.
- `tests/test_builds.py`.
- `tests/test_persistence.py`.
