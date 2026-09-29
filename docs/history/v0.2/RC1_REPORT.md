# Scriptfall v0.2.0-rc1 technical release report

> Historical v0.2 development record; stable v0.2.0 is complete. Version and result claims below describe the original session.

**Version:** `0.2.0-rc1`. Scripting API **1.0**; save schema **6**. macOS Apple Silicon, Python 3.13.2. Feature scope is frozen. No gameplay content or balance coefficients changed for RC1.

## Features included

Rogue and Martial Artist bring the roster to five classes. Skill points, ranks 1–5, active/passive skills and four shared slots support the expanded skill/passive and Legendary/affix rosters. The detached Programming Window retains editor state and shares the game runtime. Public Python API additions expose builds, ranks, passives, resources and class mechanics. See [RC1 release notes](../../releases/v0.2.0/RELEASE_NOTES.md).

## Automated tests

**1210 collected; 1210 passed; 0 failed; 0 skipped; 0 errors.** Wall duration **1098.65s**. Complete coverage across four disjoint groups: 96 + 44 + 40 + 1030.

The supplied historical baseline was 1,206; the current checkout collects 1,210. The first attempt exposed an outdated packaging test requiring v0.1 notes. It now requires the current v0.2 notes; the final complete-suite rerun includes that correction. No assertion was weakened.

## Headless and five-class campaigns

Current campaign result: **25/25 completed scenarios** (15 representative normal builds, five fresh three-run campaigns and five Trial 1 builds). The three additional Rank-2 movement scenarios pass **3/3** exact replay and manual/Python parity. Headless acceptance passes **28/28 current scenarios**, without counting replay executions as new scenarios.

The concurrent first campaign run hit the ordinary 0.1s script budget once for Ranger mobility during inventory comparison. An isolated rerun passed, and all campaigns are rerun sequentially with unchanged budgets. This is validation-load sensitivity, not accepted balance evidence.

Bosses, loot and progression are exercised by campaigns. Death/return, crafting, persistence, class mechanics and scripting are additionally covered by the complete regression suite; successful fixture campaigns have zero deaths.

## Native Cocoa and Programming Window

**Source Cocoa: 5/5 classes passed. Packaged Cocoa: 5/5 classes passed on the final rebuild.** Warrior, Ranger, Mage, Rogue and Martial Artist each use isolated saves, declared level-20 fixtures, actual native Continue input and the current build panel. Packaged screenshots were inspected for all five class/resource HUDs, including Rogue Combo and Martial Artist Flow. Class creation uses the supported startup options.

The unchanged native controller verifies F4/two windows, native input isolation, game continuation, Unicode clipboard copy/cut/paste/undo/redo, Save/Reload, syntax-error recovery, runtime controls, close/reopen, retained unsaved text/geometry, manual and public Python combat, build/rank/point persistence and main-window quit. These are automated Cocoa events, not physical-keyboard human testing. Headless GUI isolation remains covered by the suite.

Initial source/packaged harness attempts failed during native focus/timing assertions. Runs were isolated and repeated without relaxing assertions. Successful source evidence is consolidated across isolated class runs; the final packaged five-class run passed together.

## Packaged acceptance

The actual frozen app launches from foreign temporary directories with checkout environment variables removed. It passes title/Continue, five-class build/editor/native combat acceptance, edit/paste → Save/Reload → automation, dungeon clear → save → quit → fresh process → reload. The real dungeon smoke uses Mage, clears one run, retains 23 items and preserves owned rows. Its final reload uses `--play`, which shares Continue loading; native title Continue is exercised separately by the five-class Cocoa harness.

The final package reports `0.2.0-rc1` in diagnostics and Info.plist. Repository, packaged resource and canonical API reference copies are identical. RC1 release notes replace historical v0.1 notes in release tooling. Package inspection found no database/save backup, personal script or temporary validation evidence. `codesign --verify --deep --strict` passes both for the built app and after extracting the zip.

## Save migration and preservation

The real schema-5 `saves/scriptfall.db.bak` migrates through a temporary copy to schema 6. All old columns/rows are preserved, including characters, levels/XP, inventory, equipment/affixes, materials, Legendary library, Trial/history and settings. Initial points are twice level, legacy skills start at rank 1 and the original four-slot loadout is retained. Source database/script digests remain unchanged.

The actual existing schema-6 save (four characters) loads unchanged through a copy. Another **23 declared representative Phase 1–5 schema-6 layouts** pass owned-state, points/ranks/slots/preferences and script preservation across fresh reloads, including Rogue and Martial Artist. These fixtures reproduce phase layouts; they are not claimed as archived saves from every phase.

Frozen migration independently reproduces a populated schema-5 Mage layout, verifies schema 6, nine equipped items, inventory, three material balances, Legendary library, Trial/history, preferences, correct build initialization and byte-preserved custom CRLF Python. Frozen script preservation verifies **five character scripts plus one legacy script**, including Unicode/CRLF, across title, play and editor launches.

## Skills, powers and scripting/API

**84 class-skill entries × ranks 1–5** resolve; all four adjacent-rank steps have changed fields. The suite verifies paid ranks, four-slot enforcement, active/passive mixtures, hooks, respec/accounting, movement and public/private command parity. Current catalogs contain **23 Legendary powers and 50 affixes**; all 50 affixes independently round-trip through SQLite, and all 23 powers independently pass extraction, application, equipment activation and fresh-load persistence. Every power class/skill/tag reference resolves. Conditional/capped refunds and bounded proc paths are additionally covered by combat regressions. No broad rebalance or new content is introduced.

**42/42 examples** compile, pass public API attribute checks and execute for 600 ticks on matching classes. Both generated API references are regenerated and identical to the canonical catalog. The suite covers immutable/fog-safe views, resources, ranks, equipped skills/passives, events and Rogue/Martial Artist mechanics. No strategy helper is added.

## Fifteen build fixtures

All fifteen ten-second training fixtures pass observed/unobserved exact replay, deal damage and retain bounded resources. Normal campaign data below is separate from training resource/mechanic observations. Fixture order is preserved; no rankings or tier list. Character level 20, equipment item level 37.

| Build | Normal | Ticks | Damage | Taken | Deaths | Training paid/generated | Training mechanic facts |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| warrior_whirlwind | clear | 8173 | 4987.69 | 56.49 | 0 | 74.80/44.92 | passive_triggers=16, legendary_activations=5 |
| warrior_burst | clear | 8455 | 7495.96 | 60.46 | 0 | 47.60/34.00 | passive_triggers=12, legendary_activations=4 |
| warrior_defensive | clear | 9091 | 4418.37 | 82.07 | 0 | 27.20/0.00 | retaliations=9, passive_triggers=9 |
| ranger_crit | clear | 7117 | 5812.33 | 11.21 | 0 | 81.60/0.00 | passive_triggers=25 |
| ranger_aoe | clear | 7003 | 3941.02 | 13.30 | 0 | 209.88/0.00 | passive_triggers=14, legendary_activations=9 |
| ranger_mobility | clear | 7333 | 4786.80 | 12.27 | 0 | 48.40/0.00 | passive_triggers=1, legendary_activations=2 |
| mage_fire | clear | 8581 | 5260.74 | 14.15 | 0 | 137.15/0.00 | burn_applications=6, passive_triggers=66, legendary_activations=2 |
| mage_frost | clear | 8383 | 4601.30 | 13.64 | 0 | 266.10/0.00 | passive_triggers=78, legendary_activations=3 |
| mage_lightning | clear | 8401 | 5734.55 | 11.95 | 0 | 225.94/0.00 | passive_triggers=9, legendary_activations=3 |
| rogue_crit | clear | 7177 | 8139.48 | 86.20 | 0 | 285.20/0.00 | combo_generated=27, combo_spent=27, legendary_activations=9 |
| rogue_poison | clear | 7123 | 6420.11 | 54.27 | 0 | 170.80/59.00 | combo_generated=7, combo_spent=4, passive_triggers=28, legendary_activations=4 |
| rogue_trap | clear | 6949 | 4972.43 | 40.59 | 0 | 309.70/0.00 | combo_generated=13, combo_spent=11, trap_triggers=3, legendary_activations=3 |
| martial_flurry | clear | 7243 | 3620.03 | 58.86 | 0 | 119.70/119.70 | flow_gained=3, passive_triggers=7, legendary_activations=7 |
| martial_counter | clear | 7345 | 3785.63 | 62.83 | 0 | 27.20/20.40 | flow_gained=3, counters_triggered=3, passive_triggers=3, legendary_activations=4 |
| martial_spirit | clear | 7273 | 6415.63 | 65.27 | 0 | 85.50/85.50 | flow_gained=12, flow_consumed=9, legendary_activations=4 |

## Performance observations

Fifteen observed/unobserved fixture pairs take **4.59s**, versus the retained Phase 5 **4.09s**. Host/load variation limits this comparison. Resource bounds and exact replay pass; peak event/status/trap counts are retained in generated audit JSON.

| Native mean | Closed editor | Idle detached editor |
| --- | ---: | ---: |
| Frame interval | 16.980 ms | 16.963 ms |
| Game render | 0.331 ms | 0.330 ms |
| Programming work | 0.001 ms | 0.210 ms |
| Editor repaint | — | 0.845 ms |

Each native mode runs 300 frames, excluding 30 warmup frames. Retained v0.2 Phase 3 frame means were 16.927/16.985 ms, game rendering 0.329/0.323 ms and editor repaint 0.853 ms. Current results show no obvious regression. Sustained combat/VFX and multi-monitor performance are not established by these short samples. No optimization is made.

## Issues and validation limits

- Known Blockers: **none identified in completed validation**; any pending gate still prevents readiness.
- Known High issues: **none identified in completed validation**.
- Medium/Low: no newly confirmed gameplay defect remains. Low presentation limitation: long skill names can clip in default HUD tiles. Native acceptance timing/focus and script wall-budget sensitivity under competing validation load are recorded above. Historical balance outliers remain investigations, not accepted severe defects.
- Platform: macOS Apple Silicon only; Windows/Linux acceptance is outstanding.
- Signing: ad-hoc signed, not Apple-notarized.
- Input/display: full CJK IME preedit/candidate composition and native 3× scaling remain unverified; only one monitor was available.
- Human feedback and final class/build balance validation remain outstanding.

## Human-playtest status

**Automated validation complete; human playtesting deferred by release decision.** Empty human-session records remain deferred/pending. No human findings or final balance validation are claimed.

Human playtesting for the complete v0.2 feature set has been deferred. RC1 validation is currently based on automated, headless, native Cocoa and packaged acceptance testing.

## Artifacts and recommendation

- App: `dist/Scriptfall-macOS-0.2.0-rc1/Scriptfall.app`
- Archive: `dist/Scriptfall-macOS-0.2.0-rc1.zip`
- Archive SHA-256: `4b3e6d0620eb8825c6f30b51cfe0b3b15d38e4539fcca00d8c62c5cc06f49b26`

**Recommendation: ready to commit and tag `v0.2.0-rc1`.** No commit or tag was created.

## Reproduction

Current maintained tools reproduce these checks against v0.2.0, writing ignored `build/validation/` output. Original session captures used `docs/v020-rc1-*`. Run from the repository root with the locked editable environment:

```sh
UV_CACHE_DIR=/private/tmp/scriptfall-uv-cache uv pip install --python .venv/bin/python --no-deps --no-build-isolation -e .
.venv/bin/python -m tools.run_tests
.venv/bin/python -m tools.campaigns
.venv/bin/python -m tools.mobility_parity
.venv/bin/python -m tools.build_audit
.venv/bin/python -m tools.save_layouts
.venv/bin/python -m tools.validate_examples
.venv/bin/python -m tools.catalog_audit
.venv/bin/python -m tools.check_docs
.venv/bin/python tools/programming_acceptance.py --controller tools/native_content_controller.py
PYINSTALLER_CONFIG_DIR=/private/tmp/scriptfall-rc1-pyinstaller .venv/bin/python tools/build_release.py --platform macos
.venv/bin/python tools/programming_acceptance.py --controller tools/native_content_controller.py --label packaged --executable dist/Scriptfall-macOS-0.2.0/Scriptfall.app/Contents/MacOS/Scriptfall
.venv/bin/python -m tools.release_upgrade --executable dist/Scriptfall-macOS-0.2.0/Scriptfall.app/Contents/MacOS/Scriptfall --output build/validation/packaged-migration.json
.venv/bin/python -m tools.script_preservation_smoke --executable dist/Scriptfall-macOS-0.2.0/Scriptfall.app/Contents/MacOS/Scriptfall --output build/validation/packaged-scripts.json
.venv/bin/python -m tools.packaged_smoke --executable dist/Scriptfall-macOS-0.2.0/Scriptfall.app/Contents/MacOS/Scriptfall --output build/validation/packaged-campaign.json
.venv/bin/python -m tools.native_performance
```

Run desktop acceptance sequentially with native desktop/Quartz permission. Do not run competing source/frozen keyboard controllers simultaneously. No RC2 or v0.3 work has begun.
