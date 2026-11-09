# Maintenance tools

Run from the repository root with the locked `.venv/bin/python`. Unless a row
specifies a file command, use `python -m tools.NAME`; append the listed arguments.
Choose a new path beneath ignored `build/validation/` for each measurement.
Source-controlled tools contain procedures and fixtures, not validation receipts.

## Routine checks and generated resources

```sh
.venv/bin/python -m tools.run_tests
.venv/bin/python tools/check_docs.py
.venv/bin/python -m tools.controls_docs --check
.venv/bin/python -m tools.sync_examples --check
```

| Entry | Purpose and retained dependency |
| --- | --- |
| `local_acceptance --output NEW_DIR` | Serial local lint, documentation, full suite, example execution and packaging-input checks. Saves each step's log and source/environment identity, stops on failure and rejects changed sources. Output stays under `build/validation/`; native macOS and human acceptance remain pending. See the [local acceptance guide](../docs/validation/LOCAL_ACCEPTANCE.zh-TW.md). |
| `run_tests` | CI and local full-suite runner; verifies every collected case ran exactly once with no skips. Defaults to one worker and a unique `build/validation/tests-<UTC>-<nonce>/` directory; explicit `--output` must not exist. Invocation/summary retain initial source identity and environment, including on failure/interruption. Completed worker results also record final source identity and changed paths; differing source bytes reject acceptance. `--workers N` is an explicitly parallel diagnostic; `--timings previous.xml` balances shards without filtering cases. |
| `check_docs` | Check Markdown links/anchors, both generated API/Controls copies, Python snippet/example syntax and direct canonical API members/call signatures, current schema/example counts, required notices and validation-output locations. Both CI workflows run this command; it never executes snippets. Aliases and argument values are not inferred; dynamic `*args`/`**kwargs` defer signature checks. |
| `controls_docs` | Generate both Controls copies from the keymap and interaction contract; `--check` detects drift. |
| `skill_catalog_docs` | Check the Traditional Chinese player catalog against class definitions. Use `--write` to regenerate only the class counts and skill tables. |
| `sync_examples` | Generate packaged examples from the canonical example catalog; `--check` detects drift. |
| `validate_examples --output NEW_FILE` | Execute maintained player examples through the public runtime on matching classes. Salvage, reroll and both stash transfers use isolated legal item/material fixtures and require successful events plus exact ownership/resource outcomes; stash IDs are injected only into temporary copies. |
| `generate_assets` | Rebuild the original pixel-art and synthesized audio assets offline. This writes product assets; inspect the resulting diff. |

Use focused pytest cases while editing, followed by the full runner for shared
changes. Keep failures and their receipts; a passing retry is a separate result.
The runner compares all maintained file hashes before collection and after worker
completion. Added, edited or removed source files make the receipt fail even when
all tests pass; their test totals, JUnit output and worker exit codes remain
available alongside both identities and `changed_source_files`. Finish source
edits before running the acceptance suite, then rerun if the content changed.

## Gameplay and progression

| Entry | Purpose / required arguments |
| --- | --- |
| `campaigns` | Deterministic normal/Trial campaigns using maintained public strategies; also exercised by stabilization tests. |
| `natural_progression --output DIR` | Fresh level-1 characters, natural rewards/services, checkpoints through level 40, event-ledger reconciliation and save/reload. `--classes warrior --arms general --workers 1 --max-ticks N` bounds a diagnostic; `--require-endgame` requires all selected runs to reach the endgame without bounded stops. `--journey` continues through every Trial to the journal ending and requires its progress to survive save/reload; it does not inject levels, equipment or clears. |
| `natural_progression --arms gems --retain-saves --output NEW_DIR` | Earned gem-focused builds using public placement and skill APIs, per-skill cast telemetry and exact board/bindings/preset save checks. Retained character copies include provenance and a standalone player script for later manual acceptance. `gem_campaigns` supplies this policy; it is not a second campaign runner. |
| `progression_scenarios` | Initialized level-40 campaigns and high-level economy services; does not establish natural progression. |
| `encounter_scenarios --output FILE` | Controlled monster/theme encounters; `--set` includes equipped-Set scenarios. |
| `boss_measurements --output FILE` | Bounded public-runtime Boss duels with scalar combat telemetry; `--complete` expands the encounter matrix. |
| `density_scenarios --output FILE` | Controlled dense-combat, reward and callback-deadline probes; `--set` adds Set profiles. |
| `density_queries --output FILE` | Fog-limited observation fixtures for dense rooms. |
| `mobility_parity` | Manual/public-Python movement-skill parity on real maps. |
| `economy_scenarios` | Combat rewards, town transactions and save/reload through ordinary domain rules. |
| `enhancement_scenarios` | Earned rewards, Blacksmith enhancement, potions and persistence. |
| `natural_economy_campaigns` | Maintained five-class reward-to-service campaigns. |
| `set_economy_scenarios` | Nine-class integrated Set collection, economy and campaign scenarios. |
| `catalog_audit` | Persist current affixes and exercise powers, crafting and round trips. |

The natural-progression driver retains production simulation and runtime budgets.
A short diagnostic that stops before level 40 is not a completed progression run.
Recorded script errors and failed save round trips always produce nonzero exits;
`--require-endgame` additionally rejects otherwise legal bounded stops.
Initialized fixtures, natural campaigns and native playtesting answer different
questions; retain the class, seed, policy and fixture description with each result.

## Combat fixtures and definition measurements

These modules remain because regression tests or maintained tools import their
fixtures. Numeric module names are compatibility names, not a release checklist.
Use the actual supported class/recipe set rather than assuming every tool covers
all nine classes.

| Entry | Purpose / retained users |
| --- | --- |
| `gem_invariants --output NEW_FILE` | Deterministic catalog-wide shape, rotation, edge, support-tag, Prism, effect and forging-conservation checks. Reports coverage counts and unchanged source identity; does not enumerate every possible multi-gem board. |
| `gem_balance --output NEW_FILE` | Catalog coefficients, shape/support space costs and controlled real casts for all nine expansion skills. Reports fixture assumptions separately from sustained DPS, natural progression and human balance judgments. See [measurement interpretation](../docs/validation/GEM_BALANCE.zh-TW.md). |
| `build_audit` | Deterministic declared builds plus every class's skill ranks. |
| `build_measurements --output FILE` | Skill-build comparisons imported by skill-build tests. |
| `balance_report` | Shared benchmark states and factual combat/campaign measurements; used by tests and economy/save tools. |
| `starter_measurements` | Starter strategies and incoming-hit facts used by class-mechanic tests. |
| `strategy_measurements --output FILE` | Shared single/group/reactive measurements used by skill-catalog tests and build tools. |
| `set_measurements` | Same-base Set comparisons; imported by combat-feedback tests. |
| `enhancement_measurements` | Same-weapon Training Dummy comparisons at enhancement +0/+3/+5. |
| `item_value_measurements --output FILE` | Item-definition/distribution and price facts; helpers are covered by item-value tests. |
| `f4_measurements` | Summoner public-strategy fixtures used by `validate_examples`. |
| `f11_measurements --output FILE` | Mechanic-power comparisons; fixtures used by power and Set tests. |
| `f12_measurements --output FILE` | Controlled equipment/Set comparisons used by Set tests. |
| `f16_measurements --output FILE` | Initialized encounters and exact replay helpers used by skill/mutator tests and other matrices. |
| `f17_measurements --output FILE` | Fixed-seed theme topology, connectivity and reachability; used by theme tests. |
| `f18_measurements --output FILE` | Combat archetypes and spawn sanity; fixtures used by mutator tests. |
| `f19_measurements --output FILE` | Legal skill-build matrices used by Talent measurements. |
| `f24_measurements --output FILE` | Controlled preset ownership/switching; used by preset tests. |
| `f25_measurements --output FILE` | Talent loadout comparisons; helpers used by Talent and Set tests. |

`build_fixtures` provides shared initialized builds; `rank_audit` enumerates ranked
skill definitions for `build_audit`; `failure_context` writes bounded campaign
failure facts without copying a player's complete script. These are importable
helpers, not independent CLI entry points. `metrics` normalizes process RSS units for the measurement tools.

## Persistence, long sessions and performance

| Entry | Purpose / required arguments |
| --- | --- |
| `save_audit SAVE...` | Audit temporary copies of supplied saves; originals stay read-only. Hash-checks Python scripts beside the database and, for legacy `saves/` layouts, beside that directory. |
| `build_migration_smoke --source SAVE --output FILE` | Copy-only legacy build migration audit; also used by `save_audit`. |
| `save_layouts` | Representative equipment, editor and build layouts through save/reload. |
| `economy_migrations` | v0.2.0 source-generated schema 6 and its synthetic schema-5 derivative; used by economy tests. |
| `release_upgrade --executable APP --output FILE` | Populated schema-5 installation migration against a frozen host. |
| `stable_save_upgrade --executable APP --output FILE` | Source-generated schema-6 save and script preservation against a frozen host. |
| `script_preservation_smoke --executable APP --output FILE` | Byte-preserving Continue/upgrade for independent character scripts and a legacy script. |
| `economy_soak` | Repeated combat/economy/script/persistence lifecycle. |
| `density_soak --output FILE` | Dense combat, save/reload and presentation lifecycle; `--iterations N --services` expands the bounded run. |
| `python tools/release_soak.py --output FILE` | Persisted multi-run campaign soak; `--runs N` bounds duration. |
| `script_reload_stress` | Repeated edit/reload/run with runtime boundedness checks. |
| `script_runtime_transitions` | Reloads across town, dungeon, death and save/load. |
| `observation_profile --output DIR` | Sequential callback/observation profiling; any disabled reuse is a diagnostic process only. |
| `session_save_profile --output DIR` | Bounded session/save cost and state growth; `--cycles N --samples N` controls scope. |
| `native_performance` | Cocoa closed/idle-Programming comparison: 300 frames per mode, 30 warmup frames. Measures the active `host_frames.draw`, `GameScreen.draw` or `CharacterWorkspace.draw` path and the secondary window. Requires one main render, frame interval and secondary-loop sample per measured frame. |
| `native_density_performance --output FILE` | Source/frozen dense-room frame/runtime probe; optional `--executable APP` and `--tier 10`. Uses `native_density_performance_controller`; retains the observed SDL driver and callback budget before host shutdown. |
| `fixed_render_profile --output NEW_FILE` | Fixed seeded town and two dense-room snapshots, 50 warmup draws and 500 measured draws (`--samples N`). Retains raw wall/process CPU samples, common fixture fingerprints and unchanged state/RNG checks. Candidate CI compares baseline and candidate in ABBA order. This controls render work, not live frame pacing or human usability. |

`historical_save_fixture` is an isolated schema-fixture helper imported by save,
stash, build and progression tests. Old-source migration tools require the actual
`v0.1.0`/`v0.2.0` tags and source objects in a normal checkout. Do not manufacture
tags, downgrade original saves or skip provenance assertions when history is
missing. Performance results must record host load and execution mode; do not
relax runtime budgets to suppress a failure.

## UI rendering and native acceptance

| Entry | Purpose / required arguments |
| --- | --- |
| `game_screen_acceptance --output DIR` | Nine-class gameplay HUD plus combined boss/objective/effect fixtures; verifies nonoverlapping fixed text outside the world, complete scrolling information and unchanged snapshot/RNG. |
| `character_workspace_acceptance --output DIR` | Seven-section Character workspace, Overview and fitted-size screenshots from disposable fixtures. |
| `ui_panel_acceptance --output DIR` | Underlying Inventory/Build component fixtures and complete skill-detail scrolling. |
| `elite_gallery --output FILE` | Render every current elite modifier in its own labelled, bounded card, with a catalog-derived count. Immutable visual fixtures only; this does not validate gameplay or balance. |
| `controls_acceptance` | Source/frozen Cocoa controls launcher; optional `--executable APP`, `--fullscreen`, `--output DIR`. Uses `native_controls_controller`. |
| `programming_acceptance` | Two-window editor/focus/clipboard launcher; optional `--executable APP`, `--class CLASS`, `--output-dir DIR`; separate Save/Discard runs each cancel a dirty close first (`--exit-choice Save Discard`). Uses `native_programming_controller` by default. |
| `programming_acceptance --controller tools/native_content_controller.py` | Initialized skill/content checks; choose the declared `--fixture-level`. |
| `programming_acceptance --controller tools/native_encounter_controller.py` | Adds native enemy-mechanic encounters to content checks. |
| `programming_acceptance --controller tools/native_density_controller.py --fixture-level 40 --completed-trial-fixture 14` | Adds declared dense-room and finite-Trial checks. |
| `mobility_acceptance` | Native movement-skill smoke; optional `--executable APP`; uses `native_mobility_controller`. |
| `native_build_smoke --data NEW_DIR --output FILE` | Uses injected keyboard events on Cocoa to learn a passive, place a fifth skill, bind it, link Spread to two spells and verify the entire board after save/reload. |
| `native_clipboard_clean_install --bundle BUNDLE --output FILE` | Frozen fresh install, OS clipboard and persisted Continue; uses `native_clipboard_acceptance`. |
| `native_fullscreen` | Fullscreen game and detached Programming focus/lifecycle. |
| `set_economy_cocoa --output DIR` | Native town/Set/economy/reload; uses `native_set_economy_controller`. |
| `set_economy_packaged --executable APP --output DIR` | Frozen equivalent of the integrated Set/economy loop. |
| `clean_install_economy --executable APP --output FILE --class CLASS` | Frozen fresh-data reward/service/persistence sequence. |

Controller files are trusted launcher payloads, not player APIs or standalone
commands. `native_events` supplies the Cocoa event helper. `native_payload` embeds that
helper into explicit source/frozen controller payloads; launchers never split a
controller to extract code. `native_editor_acceptance` retains the distinct
legacy CapsLock, punctuation and character cases; compose it with
`python -m tools.native_payload tools/native_editor_acceptance.py --output FILE`
before passing that file as the isolated host’s `--script`. Native tools
can activate windows and use the OS clipboard; clipboard launchers restore all native pasteboard representations in a finally block; run them in an attended test
session with disposable data. They do not switch the OS input source. Record the
active keyboard layout; Cocoa injection does not establish physical keyboard,
IME, multi-monitor or human gameplay acceptance. Rendering fixtures do not
establish native acceptance.

The default window is 1280×720; stored sizes 1/2/3 select 640×360, 1280×720 and
1920×1080. Main GameScreen uses native 16/18-pixel antialiased HUD text around a
360×210 pixel-art scene projected into `(16, 16, 936, 546)`. Check sidebar live
scrolling, paused M details, exact world/control hit testing and letterboxing.
Character uses its own 1280×720 workspace; embedded Programming retains its
separate legacy 640×520 combined canvas. Section/editor transitions preserve the
physical window size. Component screenshots alone do not validate either full
workspace. See the [controls reference](../docs/controls/CONTROLS.md) and
[art direction](../ART_DIRECTION.md) for the current interaction/layout contract.

## Packaging and release maintenance

| Entry | Purpose / required arguments |
| --- | --- |
| `python tools/build_release.py --platform macos` | Build the native application after checking interpreter/architecture against maintained CPython provenance. Records source and complete bundle identities. Checks staged documentation links/anchors and packaged-example synchronization, not the full `check_docs` gate; run the routine checks first. `--validate-only` checks inputs across platforms without claiming a native build. Used by release CI. |
| `prepare_release_assets --lgpl-kit DIR --acceptance FILE` | Create app/source/rebuild delivery archives only when source, candidate, passed receipt and reviewed kit match. Reject recipes at reserved README/distribution/relinking paths before changing delivery files; transform in private staging, revalidate the final kit and POSIX entry executable, and write success checksums last. |
| `packaged_smoke --executable APP --output NEW_FILE` | Native frozen executable from a fresh foreign working directory; result is bound to source and complete bundle identities. Candidate CI runs this after building. |
| `release_smoke --phase create --data NEW_DIR --output FILE` | Source title/create/editor/campaign/quit flow; run `--phase continue` against the same disposable data for Continue. |
| `lgpl_rebuild_smoke --library FILE` | Validate replacement-library rebuild behavior, restoring the environment, with a unique nonce/receipt directory. `--output-dir NEW_DIR` selects one explicitly. `--probe-only --executable APP` probes existing candidate bytes; `--library` must be that exact bundled library and no rebuild/restoration is claimed. |
| `review_notice_artifact --bundle BUNDLE --output FILE` | Read-only notices/font inventory of the actual bundle. |
| `prepare_reconstructed_release --kit PATH --reconstruction PATH --review FILE --acceptance FILE` | Require an explicit hash-bound review record and successful reconstruction, bind a copied kit to the exercised rebuilt candidate, then prepare application/project-source/dependency-source archives and checksums. Never changes the retained original kit. |
| `reconstruct_dependencies --kit PATH --output NEW_DIR` | On a disposable Apple Silicon runner, verify kit hashes, rebuild the native dependency chain in an isolated prefix, and build/repair pygame. Upstream curl downloads use retained archives only; no system cleanup runs. Reconstruction evidence does not automatically approve source correspondence. |
| `collect_dependency_sources --bundle BUNDLE --output NEW_DIR` | Collect locked pygame-ce, pinned macOS dependencies and GCEM; verify archive checksums and upstream recipe Git blobs. Produces a candidate-bound source kit with content review explicitly pending. Never executes upstream scripts or authorizes distribution. |

`release_entry.py` is the frozen application's entry point; `hooks/hook-pygame.py`
is its PyInstaller hook. They are build inputs rather than maintenance commands.
Native source success does not validate a frozen candidate: record the exact
candidate, environment and tested paths before making a packaging acceptance claim.

`source_identity` shares the build/source-archive allowlist: maintained source,
assets, tests, tools, docs, workflows and named root guides/configuration. It counts
dirty and new source bytes, including maintained inputs hidden only by Git ignore.
Git supplies provenance and does not select the content set. Both Git checkouts
and source exports use the same maintained-path filter; `*.egg-info`,
`*.dist-info` and declared generated paths are excluded. Review attachments, credentials, saves,
build output and caches are excluded. New root guides need an explicit allowlist
entry; ordinary files below maintained directories are discovered automatically.
The digest represents actual content rather than requiring a clean Git tree.

The locked pygame-ce 2.5.8 still deprecates `Window.from_display_module()`.
Existing legacy-display native controllers retain that compatibility path until
the main host migrates coherently to the Window API. Do not suppress its warnings
or replace it with private APIs; main/secondary window identity and focus must be
revalidated with that migration.

## Deadline and performance regression checks

`python -m tools.compare_runtime_work --baseline CHECKOUT --output NEW_DIRECTORY`
runs two serial ABBA cycles against the baseline source using the same interpreter,
6,000 ticks per scene and unchanged script limits. Each version 3 receipt keeps
complete public-state/RNG hashes, which must repeat within each side. Revisions
using the same layout format must also match in full across sides.

When one checkout predates the gem board, the fixture runs the same four bound
skills with autocast off and no linked supports. The `RC2-compatible combat`
comparison checks every legacy combat observation and the full RNG state. It
removes the board and redundant socket indicators only after checking the
layout. Historical skills must retain zero extra projectiles, inner-radius ratio
and close-range cutoff. Only the class's new, unused catalog entry can be
omitted. The fixture starts with zero expansion loot, monitors kills and gem
counts every tick, and records each side's earned copies by ID at every
checkpoint. An expansion gem must stay unmastered and unsocketed throughout.
Each side must reproduce its own loot counts, and same-layout runs must agree
across sides. Native autocast, linked attacks and use of new gems are exercised
in separate gameplay scenarios.

The gate compares median per-run thread-CPU mean/p50/p95/p99 values
with a 10% allowance; every raw sample, including unfavorable samples, is retained.
Before comparison, versioned receipts must contain complete ABBA cycles, the
expected ordered scenes, matching tick/interpreter/platform/clock/tool metadata,
and stable source identities within each side and throughout each sample. The
baseline and candidate source identities may differ. Checkpoint and raw-sample
counts are validated; summaries must agree with finite, nonnegative raw values
and have positive CPU costs. Malformed receipts raise an error rather than pass.
Run it without other deliberate CPU-heavy local tests. Native CI compares RC1 to
the current candidate. This does not establish physical frame rate.

Native density receipts distinguish thread CPU, wall time, presentation blocking
and frame intervals. Paused/stopped updates are not callback samples. Runtime-update
measurements include host preparation and commit; exception diagnostics instead
include the separately bounded callback's wall/thread-CPU time, non-CPU time and
line-event count. Non-CPU time includes sleeping, I/O and descheduling; it cannot
identify which of those caused a historical stall.
