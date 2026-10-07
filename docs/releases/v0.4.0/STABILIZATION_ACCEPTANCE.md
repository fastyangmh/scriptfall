# Combined F1–F27 integration candidate and owner desktop acceptance

2026-10-07 (Asia/Tokyo). Gameplay/content development is frozen through F27.
Application **0.4.0**, save schema **16**, scripting API **1.0**. Historical F7
attribution remains **E — unresolved**. Stop after candidate preparation; no F28,
version choice, Git write, publication or notarization is authorized.

## Definitive candidate and evidence

**C** is `/Users/austin_yang/Desktop/scriptfall/build/validation/f1-f27-20261007/candidate`.
This is a new candidate; F22 and all older artifacts remain preserved. Its sorted
per-file source manifest, read-only Git HEAD, staged/unstaged state and content
identity are in `C/candidate-inputs.json`. The manifest includes uncommitted
integration documentation explicitly. Its SHA-256 identity is a content identity,
not a Git commit. `C/source-snapshot-final/` is the exact candidate input checkout;
source, resources, tests, canonical examples, catalogs, build configuration and
locked dependencies are hashed. Actual catalogs contain nine classes, 126 skills,
54 Talent nodes, 18 Sets/72 pieces, 26 bases, 51 examples and 150 asset entries.
The initial complete collection contains 4,893 cases; final pass/failure/skip
counts are recorded in `C/full-final/summary.json`. Private user data and generated evidence are
excluded. `C/previous-acceptance.md` retains the preceding F22 handoff verbatim;
no previous native PASS or owner observation was established there.

Frozen scope: skill ranks 1–10, Attributes, Build Presets including equipment and
Talents, Paragon, Talents; Warrior, Ranger, Mage, Rogue, Martial Artist, Summoner,
Knight, Barbarian, Assassin; F11 Legendary powers, original/F26 Sets, F20 bases,
enhancement/reroll, stash, protection/bulk actions, Loot Filter/Auto-Loot;
universal Evade, F15 navigation, Elite affixes/Grave Warden phase, tactical
archetypes; events/optional encounters, Boss Hunt/Purge/Seal Breaker, Winding
Ossuary/Ember Halls, Trial Mutators; Programming Window/Example Browser,
controls/rebinding and F22 UI fixes. No new gameplay/content is introduced.

The definitive result receipts are `C/full-final/summary.json`, `C/validators.json`,
`C/f27-reuse.json`, `C/fixture-results.json`, `C/build-status.json`,
`C/artifact-results.json`, `C/notices-built.json`, `C/notices-extracted.json` and
`C/final-verification.json`. Inspect their actual exit/status fields; this checklist
alone does not establish PASS. They record exact commands, elapsed times, current
counts, initial failures and any separately labelled retries. Automated evidence
is **TOOL_OBSERVED**, independent of the owner matrix below.

The full maintained command is the repository's locked Python running
`-m tools.run_tests --workers 4 --output C/full-final`, from the final snapshot (with read-only original GIT_DIR and explicit snapshot GIT_WORK_TREE). Every collected
case must run exactly once; failure/error/skip and duplicate/missing cases fail.
Maintained validators run in that snapshot so default outputs cannot overwrite
old evidence. Generated API/controls/examples are checked against canonical
inputs; generation is needed only for drift. Catalogs/assets remain authoritative
maintained inputs, with no redundant generated documentation.

## Deterministic regression evidence map

| Area | Current automated protection / authoritative receipts |
| --- | --- |
| Combat/rewards | full combat/class/progression tests; campaigns; mobility parity; F11/F12/F19/F26 measurement receipts |
| Navigation | full F15/F17 tests; F17 traversal and generation measurements |
| Dungeon generation/themes | full dungeon/objective/F17 fingerprints; F17 measurements |
| Encounters/monsters | full F16/F18 tests; F16/F18 measurements and exact replay |
| Inventory ownership/transactions | full economy/item-safety/stash/F24/F26 tests; economy/enhancement scenarios; catalog audit |
| Build Presets/equipment | full presets/F24 tests; F24 measurements with A→B→A ownership and independent readers |
| Talents | full F25 tests; F25 grant/replay/loadout measurements |
| Sets/Legendary/base items | full F11/F20/F26/Set tests; F11/F12/F20/F26 measurements; item-value/catalog audits |
| Loot/economy | natural-economy and Set-economy flows; full F13 tests; reused F27 ledger/replay audit |
| Settings/controls | full controls/F22/focus tests; generated controls check |
| Editor/document lifecycle | full Programming Window/browser/clipboard/runtime/document tests; examples validation |
| Trial Mutators | full F23 tests; F23 controlled/natural/replay measurements |

All newly run module logs and command receipts are under C. F27's expensive
natural 1→40 runs are **REUSED**, not newly rerun, only after exact production
source digest agreement. Existing [F27 report](FEATURE_F27_REPORT.md) and
`build/validation/f27-ledger-audited/audit.json` remain authoritative: all nine
classes reached 40 under both policies, deterministic replay/ledger audits passed,
no production tuning justified. Early Ranger policy deaths remain a playtest
observation; automation does not establish human balance. Initial full-suite failures are retained in `C/full/`: three missing documentation
links and an isolated-checkout historical Git archive path error. F27 local tool/
receipt paths now use explicit code text; findings and evidence remain unchanged.
Final full-suite results are in `C/full-final/`. Integration corrects
the stale schema/class/Paragon introductory text in the current progression
guide; historical F27 findings remain intact.

## Save compatibility and isolation

Maintained save-layout/migration tests and fresh-process fixture receipts protect
supported old characters without Attributes/Talents/new fields, old Build-only
presets, equipment-aware F24 and Talent-aware F25 presets, F26 Set and F20 base
items, and run-local F23 cleanup. No candidate-preparation migration is added.
Every database is synthetic or copied into a verified isolated directory; original
saves/scripts/settings are never opened for mutation. Fresh-process restoration,
integrity, ownership, script bytes and transient-state cleanup are checked.

Explicit `--user-data` is supported by the actual candidate CLI/UserPaths.
It contains `scriptfall.db`, schema backups (`scriptfall.db.bak`), settings in the
database, UUID `scripts/<id>/player.py`, logs and import markers. It suppresses
working-directory legacy import. Do not add `--legacy-root`, external `--database`
or `--script`, or omit the explicit root. No normal user-data fallback is allowed.

`C/fixtures-final-verified/` and `C/fixtures-f27-verified-03/` contain declared initialized acceptance fixtures,
not natural-play balance evidence. `C/desktop-source/run-01/` and
`C/desktop-extracted/run-01/` are separate writable copies. Each retry requires a
new copy/root. Never run SOURCE and FROZEN against one database or mutate bases.
Source launch (normal owner desktop; no dummy video or frame limit):

```sh
PYTHONPATH=/Users/austin_yang/Desktop/scriptfall/build/validation/f1-f27-20261007/candidate/source-snapshot-final/src /Users/austin_yang/Desktop/scriptfall/.venv/bin/python -m scriptfall --user-data /Users/austin_yang/Desktop/scriptfall/build/validation/f1-f27-20261007/candidate/desktop-source/run-01
```

Extracted-frozen launch:

```sh
/Users/austin_yang/Desktop/scriptfall/build/validation/f1-f27-20261007/candidate/extracted/frozen/Scriptfall.app/Contents/MacOS/Scriptfall --user-data /Users/austin_yang/Desktop/scriptfall/build/validation/f1-f27-20261007/candidate/desktop-extracted/run-01
```

Use a fresh absent root for real new-character creation. Other prepared classes
and Set/Talent/preset fixtures can be copied to new run directories for sampling.

## Build, archive and signing

The maintained build is locked Python `-m tools.build_release --platform macos
--output-dir C/frozen`, with snapshot cwd, explicit snapshot PYTHONPATH and isolated
PyInstaller cache. Exact command/environment/status are retained. Final archive:
`C/Scriptfall-F1-F27-integration.zip`. `C/artifact-results.json` records its absolute
and relative path, byte size and SHA-256; `C/SHA256SUMS.txt` records the checksum.
A fresh `C/extracted/` is used. Every archive payload, extracted file and symlink
must agree with the build. Static inspection compares packaged Python source and
embedded executable code, current catalogs/examples/generated references/assets,
notices, links, architecture/version and hygiene. Mapped native notices are
reviewed for both built and extracted apps. This establishes package consistency,
not native interaction or legal clearance.

Established signing is **ad-hoc**, verified with `codesign --verify --deep --strict`
for both apps. No Developer ID or notarization/distribution-ready claim. Build or
inspection failures remain retained, and a replacement requires a fresh candidate
directory. Full source validation must remain applicable to the final build.

## Bounded owner acceptance

All owner-operated observations use **USER_REPORTED**; tool receipts use
**TOOL_OBSERVED**. Neither tests, static inspection, screenshots lacking relevant
motion/interaction, nor silence imply native PASS. Unperformed checks stay
**UNTESTED**. Record expected/observed behavior, mode, fixture/class/seed, retry,
PASS/FAIL and evidence path. SOURCE and FROZEN native acceptance are independently
**UNTESTED**; no owner observations have yet been supplied for this candidate.

| SOURCE group | Representative check | Owner observation / status |
| --- | --- | --- |
| A Launch/nine-class smoke | Create/Continue; all nine sprites/resources/starters | — / UNTESTED |
| B HUD/F14 combat | Resource/four slots/cooldowns/Evade; readable telegraphs and animations | — / UNTESTED |
| C Skills/F19/Talents | First/last entry, rank/points/slots, Talent path/node readability; Attributes/Paragon | — / UNTESTED |
| D Inventory/equipment/stash/F20 | Long base names, comparison, protection/bulk actions, services and tooltips | — / UNTESTED |
| E Sets/Legendary | Old/new Set descriptions and thresholds versus power | — / UNTESTED |
| F F24 equipment presets | Preview/cancel/apply A→B→A, missing-owned-item reason, readable equipment changes | — / UNTESTED |
| G Controls | Key/mouse rebinding/conflicts/reset/apply/reload, ergonomics/fixed Enter/Esc | — / UNTESTED |
| H Programming/Examples | Independent-window focus, no key leakage, clipboard/undo/dirty lifecycle/modal cancel, search/load/run | — / UNTESTED |
| I Dungeon objectives/events | Representative Hunt/Purge/Seal, choice/cost/optional encounter distinction | — / UNTESTED |
| J F16/F17/F18 | One new theme/archetype/Elite and Grave Warden presentation; motion/telegraph clarity | — / UNTESTED |
| K Trial Mutators | One nonzero entry/HUD/reward and return cleanup | — / UNTESTED |
| L Persistence | Save/quit/fresh-process Continue; build/gear/stash/settings/script, transient cleanup | — / UNTESTED |

| FROZEN critical sample | Owner observation / status |
| --- | --- |
| Launch; one old class plus several new classes | — / UNTESTED |
| Talents and equipment preset swap | — / UNTESTED |
| New Set/base tooltip and Controls | — / UNTESTED |
| Programming Window/clipboard/focus/modal lifecycle | — / UNTESTED |
| One new dungeon/monster/Elite and one Trial Mutator | — / UNTESTED |
| Save/quit/fresh-process persistence outside checkout | — / UNTESTED |

Prioritize text readability, clipping, mouse hit targets, key ergonomics,
animation/telegraphs, tooltips, Talent nodes, Set descriptions, preset preview,
clipboard, window focus and modal behavior. Sample supported window scales,
fullscreen and editor resizing; no class × build × theme × objective cross product.
Do not redo deterministic arithmetic through native checks. Subjective progression,
drops, early Ranger spacing, forge/Merchant choices and human balance remain
owner playtest limitations; automation does not prove perfect balance.

## Bounded defect loop and decision boundary

Reproduce any real defect, retain initial evidence, implement the smallest fix
with focused regression, rerun affected validators and full suite when its source
identity is invalidated, then rebuild into a fresh directory. Never weaken budgets,
assertions, skips or unrelated expectations. Preserve failed candidates.

A passing final automated/package receipt makes this candidate ready for **owner
acceptance**. It supplies technical evidence for a subsequent separate release-
version decision, but owner SOURCE/FROZEN acceptance and human balance remain
pending. No release-version decision or distribution-ready approval is established.
Stop at F27 candidate preparation; the user performs all Git/release operations.
