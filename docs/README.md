# Scriptfall guides

Start with [the README](../README.md) for installation, default controls and the
screen layout. These guides describe the current source; generated references
are checked against the code. Test receipts and screenshots belong under ignored
`build/validation/`, not in this guide index.

## Play and build a character

| Task | Guide |
| --- | --- |
| Find every class skill, English name, Python ID, starting gem and unlock level | [完整技能圖鑑 / bilingual skill catalog](gameplay/SKILL_CATALOG.zh-TW.md) |
| Learn controls, mouse alternatives and confirmation flows | [Controls](controls/CONTROLS.md) |
| Place and link skill gems, reforge shapes, assign shortcuts and use gem autocast | [Skill system](gameplay/SKILL_SYSTEM.md) |
| Allocate attributes, save presets and choose build policies | [Builds](gameplay/BUILDS.md) |
| Understand each class's resource and combat mechanics | [Class mechanics](gameplay/CLASS_MECHANICS.md) |
| Find your next goal and track the seven-chapter journey | [Journey](gameplay/JOURNEY.md) |
| Understand levels, unlocks, Trials and Paragon | [Progression](gameplay/PROGRESSION.md) |
| Buy, sell, craft, enhance, store and protect items | [Economy](gameplay/ECONOMY.md) |
| Compare equipment bases and equipped Set bonuses | [Equipment bases](gameplay/EQUIPMENT_BASES.md), [Sets](gameplay/SETS.md) |
| Recognize enemy roles, hazards and boss behavior | [Monsters](gameplay/MONSTERS.md) |
| Choose a dungeon and complete its required objective | [Themes](gameplay/DUNGEON_THEMES.md), [Objectives](gameplay/DUNGEON_OBJECTIVES.md) |
| Make optional event decisions and inspect Trial rules | [Dungeon events](gameplay/DUNGEON_EVENTS.md), [Mutators](gameplay/DUNGEON_MUTATORS.md) |

## Write Python strategies

| Task | Guide |
| --- | --- |
| Edit, save, run, inspect failures and use immutable observations | [Programming guide](../SCRIPTING.md) |
| Find exact signatures, view fields and catalogs | [Generated API reference](../API_REFERENCE.md) |
| Choose a lesson or class strategy and check prerequisites | [Examples](../scripts/examples/README.md) |

## Develop and distribute

| Task | Guide |
| --- | --- |
| Set up the repository, validate changes and maintain docs | [Contributing](../CONTRIBUTING.md) |
| Understand simulation, persistence, input and rendering boundaries | [Architecture](../ARCHITECTURE.md) |
| Maintain pixel art, readable UI and presentation assets | [Art direction](../ART_DIRECTION.md) |
| Run tests, gameplay audits, native checks and builds | [Tool guide](../tools/README.md) |
| Run local source gates and organize Mac / human acceptance | [本機驗證與實機驗收](validation/LOCAL_ACCEPTANCE.zh-TW.md) |
| Interpret gem coefficients, spatial costs and controlled combat measurements | [技能寶石平衡量測](validation/GEM_BALANCE.zh-TW.md) |
| Review remaining product work | [Roadmap](../ROADMAP.md) |
| Review source/dependency licensing and rebuild obligations | [License](../LICENSE), [Credits](../CREDITS.md), [Third-party notices](../THIRD_PARTY_LICENSES.md), [LGPL distribution](../LGPL_DISTRIBUTION.md), [Relinking](../RELINKING.md) |

The package copies of API and controls references are generated intentionally.
Update their sources and regenerate both copies instead of editing copies by hand.

- [Native source review](NATIVE_SOURCE_REVIEW.md) and [release candidate notes](RELEASE_NOTES.md).
