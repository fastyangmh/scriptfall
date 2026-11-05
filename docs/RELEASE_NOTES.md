# Scriptfall 1.0.0rc4

This candidate adds one original level-ten active for each of the nine classes. Learn one with a mastery point or find its class stone as a level-eligible drop. None is granted to new or migrated characters automatically. The schema is 17 and the scripting API is 1.0.

- Cinder Reach and Thunder Relay jump between nearby enemies. Shatterline Arrow travels farther and rewards shooting enemies that are already slowed.
- Rime Halo hits a ring around the Mage, while Vesper Ring places a ring around a chosen point. Area supports move the inner and outer edges together.
- Gall Bloom plants an arming poison trap. Lantern Concord pulses from living summons, with one hit per visible enemy even where the pulses overlap.
- Crater Fist rewards fighting in the inner part of a frontal cone. Veil Needle hits twice and deals more damage at close range.

Find the 74 active skills, 61 distinct passives, starter grants, exact Python IDs, nine new skill descriptions and two spatial builds in the [繁體中文 / bilingual skill catalog](gameplay/SKILL_CATALOG.zh-TW.md). The six support gems and Prism belong to their own collection. Final release and native acceptance are tracked separately in [readiness](V1_READINESS.md).

## RC3 skill gem boards

RC3 introduces a 5×5 skill gem board for Warrior, Ranger, Mage, Rogue, Martial Artist, Summoner, Knight, Barbarian and Assassin. Moving a support to a different edge can change which active it modifies. Socketing an extra active beyond the four quick bindings works through native autocast or Python. Start with the [Mage pack/boss layouts](gameplay/SKILL_SYSTEM.md#arrange-a-build) to see the tradeoff in play.

- **Skills and progression.** Mastery points still improve class skill ranks. Found skill stones can introduce a class ability at base strength. Dungeon kills award Ash and can drop support or class gems. Earned copies can be reforged into compact, bulky or bent shapes. Prism enables an adjacent foreign support.
- **Control.** In town, open Skills to arrange stones, inspect adjacency and set shortcuts. New characters use gem autocast by default. The desktop yields combat control to an active Python strategy. Manual input, native autocast and Python casts share the same validation, costs, cooldowns and targeting rules.
- **Saves.** Save schema **17** stores board placements, bindings, stock, shapes, Ash and autocast. Existing four-slot builds migrate with ranks and shortcut order intact. Migrated autocast starts off. Build presets restore a layout against the character's current stones without duplicating loot or refunding crafting costs. Keep a separate backup before upgrading your own data.
- **Python.** Scripting API **1.0** adds board inspection and commands. Existing shortcut-based scripts continue to use the four bindings for legacy equip operations. [Scripting guide](../SCRIPTING.md)

## Platform and verification

The supported release target is macOS Apple Silicon with CPython 3.13.2. An installable candidate must pass validation on that platform. GitHub Actions billing blocked earlier runs from starting. Check the source and candidate identity in the current workflow artifacts before using an install ZIP. The macOS workflow produces an ad-hoc signed build.

The intended manual acceptance includes first-hour play of all nine classes, physical keyboard and rebinding, audio, and display scaling. See [readiness](V1_READINESS.md) for the remaining gates. The following diagnostic notes describe RC2.

## RC2 deadline and performance correction

- Install the trace/signal instrumentation before starting the callback clock.
  A deterministic delayed-setup regression test fails on RC1 and passes on RC2.
- Check elapsed time when an untraced C/builtin callback returns, before committing
  commands, including hosts without a POSIX timer. Sleeping/runaway scripts still
  fail under the same 100ms wall and 20,000-line limits; no automatic retry runs
  player side effects twice.
- Distinguish line-budget and wall-deadline failures, recording callback-scoped
  wall/thread CPU, non-CPU time and line-event count separately from host work.
- Replace ambiguous live timing comparisons with an additional matched-work CPU
  gate, preserving raw live frame/presentation and CPU measurements separately.

The historical 101.83ms incident has no recoverable CPU/scheduling trace. RC2 fixes
a reproduced setup-accounting defect; it does not prove that defect caused the
historical event. A process suspended during actual player execution can still
hit the deliberately enforced wall deadline.
