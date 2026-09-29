# Scriptfall roadmap

## v0.1.0 — macOS release preparation

macOS Apple Silicon only. MIT project license. Release gates are tracked in
MACOS_RELEASE_REPORT.md; no new gameplay scope is part of stabilization.

## v0.1.x

Bug fixes, data preservation, launch/save regressions and onboarding/UX fixes.

## v0.2 development

### Programming UX

- Detached Programming Window: implemented in Phase 3; see report below.

### Classes

- Rogue: complete in Phase 2.
- Martial Artist: complete in Phase 2.

### Skills

- Ranked skills/passive framework: complete in Phase 1.
- More active skills and passives in a future Phase 4.

### Builds

- Deeper Legendary/skill synergies.
- Additional class archetypes.

### Platforms

- Investigate Windows support and native validation.

Scope will be selected after release and playtest feedback.

## Historical development milestones

The archived MVP numbering below records completed development, not future planning.

| Milestone | Scope | Acceptance |
| --- | --- | --- |
| MVP-0 — complete | Room, player/enemies, move/attack/death, shared commands, script reload, placeholder UI | Original 10 regression tests retained; launch works |
| MVP-1 — complete | Central stats/modifiers, three classes with two skills each, resources/cooldowns, seeded damage/crit/armor, cone/AoE targeting and Frost Nova slow | 54 total tests; scripted victories and headless launch checks for all classes |
| MVP-2 — complete | 20 bases, 30 tiered/restricted weighted affixes, four rarities, ground loot, inventory/equipment, stat comparison and command/API/UI parity | 103 total tests; seeded generation; scripted kill/drop/pickup/equip/stat-change/combat flow; all-class launch checks |
| MVP-3 — complete | Town, seeded room/corridor dungeon, doors/chests/shrines/exit, five normal monsters, two elites and boss | 143 total tests; all classes complete seeds 7/123/12345 through public APIs; deterministic replay |
| MVP-4 — complete | SQLite/SQLAlchemy save/load, settings, waypoints/history | 177 total tests; exact item/build round trips, transactional failures, migrations and two-dungeon restart integration |
| MVP-5 — complete | Persistent XP/levels, class growth, four level-unlocked skills/class, tier access/scaling and progression loot | 235 tests; all-class three-seed campaigns, migration and progression restart checks |
| MVP-6 — complete | First-class Python editor/console/API reference, lifecycle/error handling, bounded execution, events, tutorials/examples and preferences | 303 passing tests, including all 235 regressions; deterministic all-class campaigns and native Cocoa programming smoke test |
| MVP-7 — complete | 12 Legendary powers, 48 affixes, two themes, 10 normal monsters, six elites, two bosses, tiers 1–7 and schema 4 | 387 passing tests; measured builds, all-class three-seed theme runs, exact migrations/rollback and native Cocoa content smoke |
| MVP-8 — complete | Original pixel assets, four-direction animation, visual projectiles, twelve skill VFX, bounded feedback/camera, HUD/gear/coding UX and optional persisted audio/comfort | 431 passing tests; exact gameplay replay, native all-class/two-theme campaigns, fullscreen/no-audio and documented limitations |
| MVP-9 — complete | Town salvage/materials, locked one-affix rerolls, Legendary library, finite challenges, dummy measurements, filters and balance tooling; schema 5 | 593 passing tests; deterministic crafting/challenge/reload tests, all-class/two-theme endgame campaigns, exact MVP-8 migration and native Cocoa forge/presentation checks |
| MVP-10 — technical RC complete | Title, named character selection, separate scripts, safe player data, backup/recovery/logging and native release packaging | 617 passing tests; macOS frozen campaign/reload and populated upgrade pass; licensing blocks public distribution, Windows native and human QA remain follow-ups |

MVP-9 is the final major gameplay-system milestone before release preparation.
MVP-10 prepares the 0.1.0-rc1 release: title/character/onboarding flows, safe paths,
local recovery/logging, native packaging and release acceptance. See MVP10_REPORT.md
for completed checks and outstanding human/platform/distribution validation.

After this milestone development uses versions: **v0.1.x** for bug fixes and
release blockers and onboarding/UX fixes; **v0.2** scope will be chosen later from
real playtest feedback. During RC validation only release blockers and clear
regressions are fixed.

## MVP-1 scope clarification

The original plan placed XP and four skills per class in MVP-1. The subsequent
MVP-1 request explicitly limits implementation to six skills and excludes a
complete progression system. Those features remain planned follow-up combat work,
with timing to be agreed before implementation; they are not silently folded into
MVP-2. MVP-2 remains the item, inventory and equipment milestone above.

At completion of MVP-1, the command/simulation/render boundary was preserved;
loot, equipment, dungeons, database and progression were still unimplemented. Remaining validation:
human playtesting on a real display and eventual combat tuning.

## MVP-2 completion

Equipment adds modifier inputs to the existing stat system; damage and skills are
unchanged. Item actions use the shared queue, while views and comparisons are
immutable. A separate explicit loot RNG protects the combat RNG sequence.
The skeleton table guarantees one development drop per kill (configurable).
Legendary is only a rarity tier; item levels govern affix tiers, not XP/progression.

The guaranteed skeleton drop remains a training-room setting; MVP-3 dungeon loot
uses configured normal/elite/boss/chest profiles. SQLite stays MVP-4.
Remaining MVP-2 validation is human playtesting and content/probability tuning;
there is no persistence until its planned milestone.

## MVP-3 completion

The complete town/dungeon/town loop now uses seeded connected room/corridor maps,
authoritative collision, deterministic A*, explicit doors, one-shot chests and
healing/power shrines. Five normal monster definitions, Fast/Armored elites and a
summoning Grave Warden use existing stats/combat/loot. Boss death unlocks the exit.
Discovery filters public views and the minimap; exploration and sample automation
use ordinary commands. Legendary integrity was verified without a redesign.

All 103 prior tests remain passing. Forty new tests include nine complete runs
(Warrior/Ranger/Mage × seeds 7/123/12345), a deterministic replay, generation,
collision, navigation, visibility, AI and interaction checks. Real-display manual
playtesting, balance and final art remain future work.

## MVP-4 completion

SQLite/SQLAlchemy persistence now lives outside runtime game models. Character
identity, exact items/affix rolls, stable inventory positions, equipment assignments,
preferences, town waypoint, dungeon history and counters survive restart. Final
stats are recomputed; active dungeons reload safely in town. Saves and lightweight
schema upgrades are atomic, foreign keys are enforced, and invalid saves fail
clearly without deletion. New characters retain earlier character rows.

Thirty-four persistence tests cover fresh/populated databases, timestamps, exact
item IDs/rolls, gaps/rings/capacity, migrations and transactional DDL rollback,
foreign keys, mid-save rollback, compatibility/corruption, conservative autosave,
character/run loot namespaces and full public-script dungeon → save → destroy →
load → next dungeon play. All 143 earlier tests remain passing.

MVP-4 ended with progression and polish still deferred. Character selection can build on the
retained multi-character schema later. Real-display playtesting and balancing
remain outstanding. MVP-4 itself added no XP, vendors, crafting, cloud services or
full dungeon serialization.

## Intentional scope adjustment and MVP-5 completion

This development request changes MVP-5 from API/UI polish to **Character Progression
and Difficulty Progression**. The earlier polish/API-parity/content scope is now
**MVP-6**. XP and the additional class skills previously deferred from MVP-1 now
belong to MVP-5; no skill tree or skill-point system is included.

MVP-5 adds level 1–20 XP, class growth through centralized stats, four skills per
class (unlock levels 1/1/6/10), five unlocked dungeon tiers, shared monster/boss/
elite scaling and level-derived loot. Existing affix tiers now follow item-level
progression naturally. Python reads immutable facts and submits normal tier/cast
commands; strategy remains in player code. Minimal XP/skill/tier UI and death-to-town
recovery support the progression loop.

Schema 3 preserves MVP-4 builds while adding XP/level and run progression metadata.
Tests cover XP thresholds/multiple levels/cap, growth/equipment/effects, locks and
new skill execution, tier access/scaling/loot, three seeds at multiple tiers,
deterministic three-run campaigns for all classes, migration rollback and populated
save → destroy runtime → load → continued higher-tier play.

The subsequent MVP-6 request replaces broader content with programming UX.
Character selection UI and sustained human playtesting/balance remain follow-up. No skill trees, crafting,
vendors, quests, extra themes, legendary powers or online systems were added.

## MVP-6 completion

The baseline audit passed all 235 tests and found core gameplay parity already in
the shared queue. SCRIPTING.md records every meaningful supported/unsupported
action and intentional host/read-query differences. Eight advanced affixes have
future-only third tiers at item level 30; their tiers at 10/20 remain reachable.
No progression or content tables were changed.

MVP-6 adds multiline file-backed editing with selection/scroll/undo, conflict-safe
atomic saves, opt-in templates, external reload, explicit Python lifecycle, useful
tracebacks/stdout, bounded execution/output/commands and retained healthy reloads.
Immutable structured fog-safe events, API discovery generated from one catalog,
a six-lesson tutorial, eight learning scripts and three class build examples make
programming the main player loop. Debugging/pause/step, toggled panels, lightweight
damage/interaction feedback and validated preferences preserve the existing ARPG.

Tests cover runtime failures/recovery/budgets, stdout restoration, public API names
and signatures, manual/Python command parity, event retention/immutability/fog,
editor file protection and real pygame input, old/new settings and the complete
starter → edited strategy → combat → loot event → comparison/equipment → exploration
→ boss → town scenario. No multiplayer, new themes, crafting, AI strategy helpers,
secure hostile-code sandbox or MVP-7 work is included.

Final MVP-6 validation: **303 tests pass**. Native Cocoa programming smoke ran
165 frames with editor saves, API discovery, stdout, syntax/runtime/runaway errors,
recovery and exactly one paused tick. All classes still complete seed 123 through
the public full-bot example; existing all-class/three-seed progression campaigns pass.

## MVP-7 completion

The 303-test baseline passed before edits. Legendary instances now reference a
typed, eligible, weighted power definition. Cached equipped effects reuse shared
damage/targeting/effects/stats and leave strategy in player Python. Four named
build controllers plus tank/arrows variants and a loot filter inspect powers and
choose objective stat trade-offs. There are no engine build scores or subclasses.

Infernal Crypt is the second configuration of the existing generator. Five new
normal monsters and ranged/ground-fire Ash Tyrant reuse AI/combat/loot/XP. Six
composable elite modifiers gain deterministic two-modifier encounters at tiers
6–7. Fire/cold resistance and damage bonuses, CDR and final regeneration support
real build differences. Tiers 6/7 unlock at levels 18/20 and make minimum-30 affix
tiers reachable without changing the character cap or existing affix definitions.

Schema 4 preserves older characters, rolls, ownership, progression and settings;
old Legendaries remain powerless. It adds power IDs/run themes and transactionally
widens run-history tier validation. Manual theme/tier controls and public APIs
share EnterDungeon. New tests measure effects, equip lifecycle, composability,
fog, deterministic content/replays, true schema-3 migration and rollback, and
public find → equip → detect → altered combat → higher-tier completion.
See [MVP7_REPORT.md](MVP7_REPORT.md) for final validation and known limits.

## MVP-8 completion

The audit read README/architecture/roadmap/MVP-6/MVP-7 reports, passed all 387 tests
and ran native Cocoa baseline smoke for both themes and programming. New assets,
clips, camera, VFX and optional audio surround snapshots/events. Two additive
success/visible-boss facts preserve simulation authority and API compatibility.
Projectiles are presentation-only; no systems expansion or balance change occurred.

Gameplay and coding canvases use integer scaling, with an inverse input transform.
Settings persist in the existing schema. Inventory comparisons remain objective,
minimap discovery remains authoritative and editor focus owns keyboard input.
See ART_DIRECTION.md and MVP8_REPORT.md for reproduction commands and evidence.
At that milestone, MVP-9 had not started. Commercial art/audio and sustained human
ergonomics testing remain release follow-ups; current RC status is in MVP10_REPORT.md.

## v0.2 Phase 2 — Rogue and Martial Artist

The source now extends the Phase 1 framework with Rogue (Energy/Combo Points/
poison/traps) and Martial Artist (hit-generated Spirit/Flow/multihit/Counter).
Each has six ranked actives, seven class passives, three four-slot examples and
three Legendary powers. Existing caps, schema 6, loot/affixes and shared command
paths remain in place. See [Phase 2 report](V020_PHASE2_REPORT.md) for validation
and balance facts. Economy features remain deferred.

## v0.2 Phase 3 — detached Programming Window

Programming UI uses one native SDL window alongside the unchanged game window.
Editor, console, API and event views share the existing controller and runtime.
Input routing isolates focus; hiding/reopening retains unsaved editor state.
Settings use schema 6. See [Phase 3 report](V020_PHASE3_REPORT.md) for full pytest,
native Cocoa, frozen macOS, five-class and performance evidence.

Phase 4 is described below. Remaining playtesting should cover deeper builds,
Legendary synergies, balance and human usability. Equipment sets,
gold, upgrade materials, enhancement, cap increases, additional classes/themes
and large monster expansion remain outside this phase and its recommendation.

## v0.2 Phase 4 — expanded build archetypes

The Phase 4 implementation expands all five classes to eight actives and
8/8/8/10/10 passives, with selected rank 3/5 mechanical milestones, conditional
hooks, five additional Legendary powers, two damage affixes and fifteen
representative public Python fixtures. Exactly four slots and schema 6 remain.
See [Phase 4 report](V020_PHASE4_REPORT.md) for validation and measured results.
Phase 5 remains separately authorized; economy, sets, enhancement, additional
classes/themes and higher caps remain outside v0.2 Phase 4.
