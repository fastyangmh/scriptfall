# Scriptfall v0.3.0-rc1 technical report

## Candidate and frozen baseline

The frozen starting HEAD was `3279c3cee5f85abb7ea886b8248bb2c11c38ddf9` on `main`, with a clean worktree, no staged changes, and no unexplained feature changes. The authoritative source version is `0.3.0-rc1`; the save schema remains **9** and the scripting API remains **1.0**. `uv.lock` is unchanged (SHA-256 `ba5b38d896bf350d01b66f96726d8cbf84273b94240d5418281c6f5931d20a2e`). The editable package metadata was refreshed from the locked environment and normalizes the PEP 440 version to `0.3.0rc1`.

The candidate consists of the starting HEAD plus the uncommitted RC1 changes. No commit or tag has been made. The working tree must be reviewed as the exact commit candidate before commit or tag.

## Scope

The release candidate includes the completed v0.3 town NPC/service architecture, Blacksmith, Merchant, persistent Gold, deterministic material economy, Health Potions, guaranteed +5 enhancement, five Equipment Sets and cumulative bonuses, named input actions, dynamic hints, town navigation, and Programming Window focus work. No gameplay feature was added during RC preparation.

## Validation results

| Gate | RC1 result |
| --- | --- |
| Full pytest | 1,386 collected, 1,386 passed, 0 failed, 0 skipped, 0 errors in 1,857.15 seconds |
| Scripting deadline and reload reliability | Historical Warrior case passed 20/20 isolated repetitions (36.807–38.388 seconds each); 100/100 edit/reload cycles, 20/20 town/dungeon/death transitions and a five-run economy/persistence soak passed. No timing failure. |
| Headless campaigns and fixtures | 43/43 flows passed: 25 campaigns, 3 movement parity, 10 natural economy/service, 5 integrated Set. All 15 build fixture results and observations and all 84 ranked-skill audits equal a fresh run from frozen starting HEAD. |
| Economy and transaction rollback | 233 focused crafting, economy, Set and persistence tests passed, including injected save failures for Blacksmith and Merchant mutations. |
| Schema 5–9 compatibility and scripts | Full and focused suites passed schema 5/6/7/8 migrations and schema-9 round trips. The current-code test of actual v0.2.0 schema-5 and schema-6 saves passed; the frozen RC1 upgraded a real schema-6 save to 9 with owned rows and script bytes preserved. |
| Scripting API 1.0 and maintained examples | Documentation audit passed: 42 example syntax/API checks and 136 Python snippets; all 42 examples passed public-runtime execution. |
| Five-class native Cocoa acceptance | Source and frozen Cocoa Programming Window/content runs passed for Warrior, Ranger, Mage, Rogue and Martial Artist. Each checked input isolation, combat, dummy interaction, build persistence and focus recovery. All five frozen clean-data class flows passed dungeon rewards, Merchant purchase, Blacksmith +1, save and relaunch. Warrior exercised service UI; the other four used declared service proximity fixtures and authoritative buy/enhance commands. |
| Frozen RC1 acceptance | Actual `0.3.0-rc1` app passed windowed and fullscreen controls, Merchant/Blacksmith/Set/dummy/editor/dungeon/reload controller, and five-class native content. |
| Clean install and fresh relaunch | Empty-data Mage dungeon/relaunch passed with unchanged owned rows and script. Separate empty-data flows for all five classes passed dungeon → Gold/materials/items → Merchant Potion → Blacksmith +1 → save → fresh relaunch, with unchanged owned rows and byte-identical scripts. |
| Stable v0.2 upgrade | Actual v0.2.0 tag `dac36fa3617019c133a937287e3ea3ae466cf9e6` produced schema-6 data; frozen RC1 migrated it to schema 9, preserved item/affix/ownership rows and kept the player script byte-identical. |
| Performance | RC1 native idle frame p95: 17.98 ms closed, 18.31 ms with idle editor, versus Phase 5 19.31/19.92 ms. Five-run soak ended at 131,072 database bytes, with logs capped at 100 and events below 512; no obvious regression. |
| Compliance and package hygiene | Actual signed app and zip passed audit: 1,947 archive entries, no saves/databases/logs/test artifacts/`.egg-info`; required API reference, licenses and notices present. pygame-ce 2.5.8, PyInstaller 6.22.3 and the complete native-library inventory match Phase 5, including FluidSynth 3.5.6, mpg123 and libsndfile 1.0.37. Existing source/provenance material remains applicable. |

The 233 focused tests include +0→+5 deterministic cost/stat/resource consumption; equipped and Set-item enhancement; reroll, salvage and Legendary interactions; Set drops, 2/3/4 threshold activation and deactivation, save/reload and scripting inspection; Merchant invalid/duplicate/full-inventory/insufficient-Gold behavior; and injected save failures. Blacksmith salvage, reroll, Legendary replacement and enhancement and Merchant buy/sell restore Gold, materials, inventory/equipment, item state and library state on failed persistence. Training Dummy tests confirm unlimited use without XP, loot, Gold or progression side effects and DPS reset. Native source and frozen controls cover movement, four skills, Potion, interaction, Inventory/Build, Escape/back and F4 focus.

The Warrior clean-install economy result measured 94 Gold, 9 Scrap, 3 Dust, one Potion, one completed dungeon and +1 enhancement after the services. Ranger, Mage, Rogue and Martial Artist also passed with natural dungeon rewards; their trusted validation controller uses a declared NPC proximity fixture and the ordinary domain commands for the service transactions. The Warrior controller exercises the actual Merchant and Blacksmith UI. An earlier extended Ranger validator failed because its object-graph scan exceeded the intentional 20,000-line scripting budget; the validator was corrected to use the host's existing binding. This was a validation-script defect, not a production-code change. The integrated Set campaign deliberately raises Set category weight to 100 for mechanics coverage; ordinary drop weights remain unchanged. All maintained examples ran against the public API without using development-only internals.

## Known issues and human testing

The scripting runtime intentionally enforces a 0.1-second wall-clock execution deadline. Severe host CPU contention can charge scheduler delay against a healthy script. Phase 4 observed one overlapping-validation failure; Phase 5 repeated the same case 20/20 successfully in isolation and passed the complete suite. No normal gameplay failure has been demonstrated. This remains a **Medium** risk; the execution guard was not changed without a justified replacement test design.

Dedicated human playtesting of the complete v0.3 feature set was deferred. RC1 validation is based on automated, deterministic, headless, native Cocoa and frozen-package testing.

No Blocker or High issue remains in the completed validation. The deadline contention risk above is the one Medium issue. Native acceptance uses automated posted Cocoa/SDL input; physical-keyboard human playtesting was deferred.

## Artifacts and disposition

Application: `dist/Scriptfall-macOS-0.3.0-rc1/Scriptfall.app`.
Archive: `dist/Scriptfall-macOS-0.3.0-rc1.zip` (40,762,011 bytes; SHA-256 `7cfba12fd56290cc7bed1387325b6a77310b8a9c36a27d43acdeb6821ee0275a`).

Evidence under `build/validation/`: `rc1-pytest.log`, `rc1-deadline-repeats.json`, `rc1-fixture-comparison.json`, `campaigns.json`, `rank-headless.json`, `phase5/natural-five-class.json`, `phase5/integrated-scenarios.json`, `rc1-transactions-save.log`, `examples.json`, `rc1-cocoa-*`, `rc1-frozen-*`, `rc1-five-class-*`, `rc1-clean-install.json`, `rc1-clean-economy.json`, `rc1-upgrade.json`, `performance.json` and `rc1-package-audit.json`.

Recommendation: **RC1 technical gate passed**. Review and commit the RC1 changes, then tag `v0.3.0-rc1`. Do not commit or tag automatically. Stable promotion and v0.4 work remain separate decisions.
