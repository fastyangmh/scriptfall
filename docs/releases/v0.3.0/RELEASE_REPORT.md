# Scriptfall v0.3.0 stable release report

> Historical baseline record. Counts, outcomes and task-scope statements describe
> this report’s original run. Use [the current index](../../README.md) for present rules;
> prior results do not establish current native or gameplay acceptance.

## Baseline and scope

The `v0.3.0-rc1` tag resolves to `9d35695fc1138e86d7133582afa2eebbd9c0c227` (`release: prepare v0.3.0-rc1`). The working tree was clean at the start of stable preparation, and `git diff v0.3.0-rc1..HEAD` was empty. Stable preparation changes the authoritative application version to **0.3.0** and updates release documentation and packaging metadata. Gameplay source, save schema **9**, and scripting API **1.0** remain unchanged.

## Stable validation before final cleanup

The complete single-process pytest suite passed: **1,386 collected, 1,386 passed, 0 failed, 0 skipped, 0 errors in 1,894.45 seconds**. A release-version assertion still expected `0.3.0-rc1` in the first run; it was updated to `0.3.0` before the passing final run. No gameplay code changed.

| Gate | Stable result |
| --- | --- |
| Headless gameplay | **43/43** flows passed: 25 campaigns, 3 movement parity flows, 10 natural five-class economy/service flows and 5 integrated Set scenarios. All deterministic gameplay fields equal RC1; elapsed wall time was excluded from campaign comparison. |
| Build fixtures and ranked skills | 15 fixture results and observations, and 84 ranked-skill audits, equal RC1 exactly after excluding measurement durations. |
| Transactions and persistence | **233/233** focused crafting, economy, Set and persistence tests passed. Injected persistence failures verify atomic salvage, reroll, Legendary, enhancement and Merchant buy/sell rollback. |
| Save compatibility and scripts | Full suite passed schema 5–9 migration and round-trip coverage. A real v0.2.0 schema-6 save upgraded in the frozen stable app to schema 9 with item instances, affixes, inventory/equipment ownership and a character-specific Python script preserved byte-for-byte. A separate frozen check preserved five character-specific scripts and one legacy script byte-for-byte across title, play and editor launches. |
| API and examples | API **1.0**; repository and packaged API references match the canonical generator. **42/42** maintained examples passed public-runtime execution, plus 42 syntax/API and 136 documentation snippet checks. |
| Native Cocoa controls and Programming Window | Frozen stable app passed windowed and fullscreen native controls, four skill slots, Potion, Merchant, Blacksmith, dummy, editor typing/clipboard/undo/redo, focus recovery and pause/back checks. |
| Frozen Set/economy loop | Stable package passed Set thresholds and removal, Merchant sale, Potion purchase, Blacksmith +1, Programming Window focus, dungeon skill interaction and save/reload. |
| Five-class clean install | Warrior, Ranger, Mage, Rogue and Martial Artist each completed a fresh frozen-app dungeon, acquired rewards, bought a Potion, enhanced equipment at the Blacksmith, saved and relaunched in a fresh process. Owned rows were unchanged on relaunch and scripts remained byte-identical. Warrior exercised the service UI; the other four used declared NPC proximity fixtures and ordinary domain commands. |
| Performance sanity | Native idle-frame p95 was 19.28 ms closed and 19.27 ms with idle editor, versus RC1 17.98/18.31 ms; this small host-sensitive difference does not show an obvious regression. The five-run soak ended at 131,072 database bytes, with logs capped at 100, events below 512 and +5 enhancement preserved. |
| Compliance | Stable dependency and native-library inventories match RC1 exactly. MIT license, credits, third-party and pygame-ce notices, CPython and native notices, LGPL source provenance and deep strict ad-hoc signature verification passed. |
| Archives and source rebuild | Stable app, exact source and LGPL corresponding-source archives pass integrity and SHA-256 verification. The source archive extracted into an isolated directory, rebuilt a signed macOS app, and the rebuilt executable reported version 0.3.0, API 1.0 and schema 9. |

The historical scripting deadline case passed **20/20** stable isolated repetitions (36.549–37.223 seconds each), following RC1's 20/20. The wall-clock limit remains 0.1 seconds; no timeout or runtime behavior changed.

The pre-cleanup five-class editor/content rerun was unreliable under Zhuyin
and was not claimed as a pass. After cleanup, the final rebuilt source/frozen
controllers passed for all five classes under confirmed `com.apple.keylayout.ABC`.
The input source was restored afterward. Final windowed/fullscreen controls and
Set/economy/save-reload acceptance also passed. Physical-keyboard human testing,
IME composition and physical multi-monitor testing remain separate limits.

## Known issue and human testing

The scripting runtime uses a 0.1-second wall-clock execution deadline. Severe host CPU contention may charge scheduling delay against a healthy script. RC1's targeted case passed 20/20 isolated repetitions and its complete suite passed. No normal gameplay failure has been demonstrated. This remains a **Medium** risk; the timeout was not changed during stable preparation.

Dedicated human playtesting of the complete v0.3 feature set was deferred. Release validation is based on automated, deterministic, headless, native Cocoa and frozen-package testing. Balance remains provisional.

## Release scope

The intended release target is macOS on Apple Silicon. The app is ad-hoc signed; no Apple notarization is claimed. No Windows package is part of this release.

## Final cleanup and artifacts

The cleanup report (archived externally during v0.4 cleanup) records the complete file audit and final
validation. The source candidate has **433 files** versus 462 in the starting
index, 64 tool files versus 74, and 31 docs files versus 50. All 27 test modules,
42 examples, 115 raster/audio assets and required license/provenance material
remain. API 1.0, schema 9 and migrations 5–9 are preserved; no balance/gameplay
feature changed. The complete post-cleanup suite passed **1,386/1,386** in
**1,871.39 seconds**, with zero failures/skips/errors. All **43/43** headless
flows, 15 build results/observations and 84 ranked-skill audits equal fresh RC1
runs. Examples passed **42/42**; focused transaction/persistence tests passed
**233/233 in 30.86 seconds**. Quiet deadline repeats passed **5/5**, plus 100/100
reloads and 20/20 transition cycles. Source/frozen ABC editor/content acceptance
passed all five classes; the previous Zhuyin automation gate is resolved for ABC.
All five frozen clean-install/economy/save/relaunch flows passed.

The supplied checkout had no `dist/` artifacts. The cleaned stable macOS app and
reviewed corresponding-source kit were reconstructed from locked build inputs
and exact pinned upstream sources. Final outputs are:

- `dist/Scriptfall-macOS-0.3.0/Scriptfall.app`
- `dist/Scriptfall-macOS-0.3.0.zip`
- `dist/Scriptfall-0.3.0-source.zip`
- `dist/Scriptfall-LGPL-Source-0.3.0.tar.gz`
- `dist/SHA256SUMS.txt`

The sidecar contains fresh hashes and avoids a self-referential source-archive
checksum. The source archive includes this report, cleanup report, release notes,
locked build inputs and original assets without local state or ordinary validation
evidence. All six corresponding-source archives verify against their manifest;
five upstream archive hashes match the historical provenance exactly, and the
full pygame container records a fresh hash for the identical pinned tag commit.
MIT, LGPL, CPython and native notices/provenance remain; byte equality and deep
strict ad-hoc signing passed. Fresh archives pass integrity, exact-source and SHA-256 checks: 2,258 binary
entries, 433 source files and 59 LGPL kit entries. The ZIP-extracted app passes
strict signing/notices, fullscreen controls, Set/economy/save-load and all five
ABC editor/content runs. One extra windowed attempt hit a fixed-frame focus/
movement assertion; its event batch contained key-down/up followed by focus loss,
which cleared held movement. The same unchanged archive passed the isolated
windowed retry. Both attempts are retained; the initial ZIP batch is not claimed
as a zero-failure run. No pre-cleanup package is being released.

Known Blockers: **0**. Known High issues: **0**. The existing scripting deadline
contention risk is the one Medium issue. Dedicated human playtesting, full IME
and physical multi-monitor validation remain deferred. The cleaned **v0.3.0 is technically ready for review, commit and tag**. No stable commit
or tag has been created.
