# Combined F1–F5 integration candidate and desktop acceptance

2026-10-03 (Asia/Taipei). Implemented F1–F5 scope is frozen at F5.3.
This is one bounded validation candidate, not a versioned RC or stable release.
Native source and frozen interactive acceptance remain pending. No gameplay,
balance, version, dependency installation, Git index, commit, tag or publication
changes are authorized or performed by this handoff.

## Identity and evidence

Actual application **0.4.0**, schema **14**, public API **1.0**, verified from
`version.py`, `persistence/migrations.py` and `scriptfall.api_version`.
HEAD is `067fbaf286aa186792321b340c2085eac3e86536`.
The initial tree/index were clean; candidate contents are recorded individually,
including intended nonignored files, assets, lock, examples, tests, tools and
packaged documentation, rather than identified by HEAD alone. Private saves,
user scripts, logs and caches are excluded. The source snapshot identity is
`1e72512651d1` **prefix only**; use the full hash in `source-identity.json`.
The output directory is `build/validation/integration-1e72512651d1/` (ignored).
`candidate-inputs.json` records the final documentation correction separately
and supplies the definitive build-input snapshot. The application version stays
0.4.0; snapshot and artifact hashes distinguish this candidate from older apps.

The existing interpreter resolves `scriptfall.__file__` to this checkout's
`src/scriptfall/__init__.py`; installed metadata also reports 0.4.0. Python 3.13.2,
macOS 26.6.2 arm64, PyInstaller 6.22.3. Dependencies were not reinstalled/updated.
`uv.lock` and installed distribution inventory are retained in the manifest.

Final F5.3 receipts are reused: **2,354 tests**, no failures/errors/skips,
every collected case executed once; **43** maintained headless flows (25 campaign,
3 mobility, 10 natural economy, 5 Set economy); **44** public examples; **23** save
layouts; **18** six-class/objective completions. Boss Hunt's six-class gameplay
results match the preceding baseline excluding new objective metadata. These
are automated evidence, not GUI behavior or natural progression balance.
Current clean contents match the committed F5.3 changes and reported final path
set; the report and retained receipts tie evidence to that change set. F5.3 did
not retain an independent per-file final manifest, so this is report/commit
provenance, not a claimed cryptographic comparison to a historical tested
snapshot. Receipt hashes and the F5.3 commit patch are retained. No full-suite
rerun solely for integration naming.

| Frozen feature group | Applicable automated evidence at F5.3 source | Remaining native/frozen coverage |
| --- | --- | --- |
| F1 attributes; F1.1 ranks | Attribute/skill-build contracts in final suite; build audit (15 fixtures, 91 skills × 10 ranks) | Preview, exact quotes, allocation/reset and rejection readability |
| F2 presets | Preset contracts and persistence in final suite; F2 report's initialized replay scenarios are historical supporting evidence | Preview/apply/cancel, persistence and dirty transitions |
| F3 Paragon | Paragon contracts in final suite; F3 initialized scenarios are supporting evidence | Progress/allocation/reset and preset preservation |
| F4 Summoner | Minion/class/lifecycle contracts, current 18 objective runs including minion participation; F4 report | Discovery, cap feedback, focus/regroup, reconciliation, rewards, reload cleanup |
| F5.1 events; F5.2 optional encounters | 49 event tests and encounter/objective contracts in final suite; campaigns | Decision UI, refusal/failure independence, Elite Hunt/Trial Chamber feedback |
| F5.3 objectives | 32 objective tests, 18 completions, six-class Boss Hunt equality | Requirements/progress, fog-safe seals, completion/return |
| Shared save/editor | Final suite persistence/migration/lifecycle/editor contracts; 23 layouts | Actual typing/paste/focus, dirty exits, normal quit/fresh Continue |

Maintained commands use `.venv/bin/python -m tools.<name>`: `run_tests --output
<directory>`, `campaigns`, `mobility_parity`, `natural_economy_campaigns`,
`set_economy_scenarios`, `validate_examples`, `save_layouts`, `build_audit`,
`strategy_measurements`, `f5_3_measurements`, `check_docs`, `controls_docs --check`.
Reuse final receipts under `build/validation/batch-f5-3/`; earlier F1–F4 reports
are supporting historical evidence only. Focused checks and original failures
for this assembly are retained under the integration directory.

## Capability, safe source launch and fixtures

One current CoreGraphics query succeeded and returned **zero active displays**.
No GUI launch/retry, offscreen acceptance, input injection, permission grant or
OS setting change occurred. Build capability is assessed independently below.
Input source, actual display/scale, IME and physical versus automated input must
be recorded on the interactive Mac; they have not been exercised here.

Required source entry point, from `/Users/austin_yang/Desktop/scriptfall`:

```sh
.venv/bin/python -m scriptfall
```

The bare command can select developer/legacy data and must not be used for this
acceptance. The exact supported isolated alternative (owner approved on 2026-10-03 solely for this acceptance run) is:

```sh
.venv/bin/python -m scriptfall --user-data "$PWD/build/validation/integration-1e72512651d1/desktop-source"
```

`--user-data` resolves database/adjacent backups, UUID character scripts,
database-backed preferences/window settings and logs/diagnostics under that
root. Explicit isolation disables automatic working-directory legacy imports;
omit `--legacy-root` and external `--database`/`--script` paths. No invented flags
or variables. The owner explicitly approved this exact isolation argument on 2026-10-03.
No interactive launch has occurred.

Prepared small isolated fixtures (see `fixture-results.json`): Warrior level 1
**new character**, Mage and Summoner level 40 **initialized high-level fixtures**.
Existing grant-XP/save/reload tooling patterns were reused; exact logical state,
town restoration and starter script bytes survive reopen. No fixture claims
natural progression balance. Make a directory copy of one fixture before each
interactive session, then pass the copied directory as `--user-data`; never run
source and frozen simultaneously against a database. Six-class title creation
needs only fresh level-one characters, not six high-level saves.

The level-40 fixtures also have initialized Paragon level 3, 9,999 XP and
three unallocated points, prepared through `simulation.grant_xp` and verified
on reopen; a small earned XP reward can demonstrate the next threshold. No grind
is required. These initialized points do not prove natural progression balance. Objective starter scripts under
`fixtures/enter-*.py` explicitly select normal public entry seeds: **0 Boss Hunt,
1 Purge, 5 Seal Breaker**, tier 1, default theme. Paste a starter script into the
copied character's Programming Window, save/run once to enter, then stop automation
and perform the manual checks. Source fixture preparation verified actual kinds
and requirement counts 1/19/3. `objective-fixtures.json` records placement:
seed 0 includes Blood Altar and Trial Chamber; seed 5 includes Cursed Cache and
Elite Hunt. Coordinates are host fixture setup evidence, not permission to expose
undiscovered objects through the public API. Use ordinary exploration.

Original saves/backups/settings/scripts have not been opened or altered. No real
existing-save copy was needed for fixture creation. Existing-copy migration
acceptance remains explicit: on the Mac, use SQLite's read-only source connection
and backup API to make a consistent copy, copy associated scripts byte-for-byte,
then migrate only that copy. Record original/copy character, item/roll/+N/balance
and script hashes before/after. The final suite's migration evidence is reused;
it does not substitute for this owner's particular save comparison.

## One combined interactive record

Every actual column below is **pending**. The operator records observed results,
screenshots/log paths and evidence type per row: user manual report, automated
native controller, or source inspection. Source inspection and headless passes
cannot fill a native pass. Use representative combinations; no class × objective
× theme × preset Cartesian run. Repeat affected rows against the frozen candidate
and a separately extracted ZIP with a fresh isolated data copy.

| Step / representative fixture | Expected observation | Source actual | Frozen / extracted ZIP actual |
| --- | --- | --- | --- |
| 1. Fresh root: create/select all six classes at smoke depth | Correct names, resources and starter skills; selection persists | Pending | Pending |
| 2. Mage 40: attributes and high ranks | Preview leaves state unchanged; allocate/reset and high-rank level/attribute requirements and costs match action; rejected actions preserve state | Pending | Pending |
| 3. Mage 40: presets and initialized Paragon points | Preview/cancel unchanged; apply matches preview; save/reopen retains preset; allocation/progression correct; preset application preserves Paragon | Pending | Pending |
| 4. Summoner 40: example discovery and commands | Starter/tactical examples discoverable; caps reject with useful feedback; focus/regroup work; skill/build changes reconcile source minions | Pending | Pending |
| 5. Summoner combat and reload | Owner/minion kills reward exactly once; save/normal quit/fresh Continue restores town and no transient minions | Pending | Pending |
| 6. Seed 0 Blood Altar or seed 5 Cursed Cache | One representative F5.1 decision shows cost/result and respects ordinary discovery/authority | Pending | Pending |
| 7. Seed 0 Trial Chamber and seed 5 Elite Hunt | State/start/success readable; one refusal or failure leaves mandatory completion possible; optional actors do not enlarge Purge membership | Pending | Pending |
| 8. Seeds 0/1/5 objective runs | Boss Hunt requires Boss; Purge counts initial required hostiles including Boss; Seal Breaker requires three seals AND Boss; progress/completion/exit correct | Pending | Pending |
| 9. Seed 5 fog/seals, representative boss/seal order | Undiscovered seals absent from public queries/minimap; discovered click/E works once; completed seals cannot repeat; no completion before both seal and Boss requirements | Pending | Pending |
| 10. Programming Window in one representative run | Ordinary typing and external multiline paste; Save/Reload; controlled syntax error and recovery; correct game/editor focus, no stuck inputs | Pending | Pending |
| 11. Dirty script exit/dialog | Save/Discard/Cancel each preserves intended file/buffer and destination; save failure retains recoverable buffer | Pending | Pending |
| 12. Existing-save copy and fresh-process Continue | Character/items/balances/script bytes preserved after supported migration; save/normal quit/new process selects intended character in town | Pending | Pending |

Summoner tactical examples may require learned/equipped skills: use their declared
requirements, not silently weakened scripts. Optional encounters remain independent
of mandatory completion. These are **not Boss-free dungeon modes**. Town-only
restoration is unchanged; returning to town without transient minions is policy,
not automatically save loss. Keep original failed attempts and bounded retries;
do not remove assertions, widen budgets or infer deadline root causes from a pass.

## Frozen candidate and disposition

Supported build command (existing tooling; unchanged application version):

```sh
.venv/bin/python -m tools.build_release --platform macos --output-dir build/validation/integration-1e72512651d1/frozen
```

Build/static results, actual bundle/ZIP paths, SHA-256, signing and notarization
status are recorded in `artifact-results.json` and the final disposition below.
A build/static inspection never counts as executed frozen gameplay. For desktop
launch use the built `Scriptfall.app/Contents/MacOS/Scriptfall` executable with
`--user-data <fresh isolated copy>`; repeat using the extracted ZIP's executable.
Older frozen apps cannot certify F1–F5.

Known environment limitation: no active display. Historical Ranger/Mage deadline
root causes remain unresolved; sidebar readability/focus and human pacing remain
unaccepted. No new runtime defect has been reproduced by this assembly. Original
F5.3 fixture/measurement/baseline failures and corrected receipts remain intact;
no balance/assertion/budget changes were made. Scope excludes additional classes,
skills, powers, Sets, Paragon content, events/objectives, density/tier changes,
preset import/export, tuning, redesign or cleanup.

Owner decisions remaining: execute/record the
combined native and frozen/extracted acceptance, compare an existing save copy,
review human pacing and inherited observations, select any eventual release
version/signing/notarization and perform Git/release operations manually. No user
acceptance or risk acceptance is inferred. Stable-release readiness is not claimed.
Stop after this candidate and handoff; no recurring gate or feature batch follows.

Final assembly disposition: **Built and statically inspected; interactive frozen
acceptance pending.** Bundle: `build/validation/integration-1e72512651d1/frozen/Scriptfall.app`.
Validation ZIP: `build/validation/integration-1e72512651d1/Scriptfall-integration.zip`;
full checksums and bundle-file manifest are in `artifact-results.json`.
Ad-hoc signing/strict verification is recorded; no Developer ID or notarization
was performed. Assets, all 44 examples, canonical/package API, control docs and
license/notice resources are checked by bytes against inputs. Hygiene excludes
user databases, caches, editable metadata and validation logs from the bundle.
Source/frozen/extracted interactive checks: **not executed**.

Focused documentation/controls checks and 61 persistence/release tests passed;
fixture creation/reopen and explicit objective selection passed. The first test
command referenced nonexistent `test_migrations.py`/`test_paths.py` and ran no tests;
the corrected command uses maintained `test_persistence.py`/`test_release.py`.
Both receipts remain. First packaging attempt failed on PyInstaller's external
cache permission; one bounded retry used supported `PYINSTALLER_CONFIG_DIR`
inside the ignored integration directory, without dependency changes or broader
permissions. Use that same cache environment prefix if this context is reused.
The prior combined handoff is retained byte-for-byte as
`previous-stabilization-acceptance.md` in the integration directory, including
historical unresolved observations and earlier acceptance provenance.

Packaging correction: `tools/build_release.py` now rebases the relocated
`examples/README.md` through the existing documentation alias resolver. Initial
bundle link inspection found `../../docs/gameplay/BUILDS.md` missing from that
relocated directory; the original `scripts/examples/README.md` was already valid.
This changes packaging only; gameplay evidence remains applicable. Bundle docs
were refreshed, ad-hoc signed and rechecked without another gameplay build.
Affected release/docs checks were rerun. The static helper's initial invocation
also failed to import repository `tools` from `/tmp`; the corrected repository
invocation and original broken-link receipt are retained, without passing them
off as product runtime failures.

## Resumed owner-operated desktop handoff — 2026-10-03

**TOOL_OBSERVED, static only:** before this handoff edit, all 502 files match
`candidate-inputs.json`, definitive snapshot
`68783dad5140cdc90397613e95133bfc206780d6fc95fda0b80ea339a3d95a3e`.
Initial snapshot remains
`1e72512651d11ca0b94165c775f84052167d0d3f342a42f02ec1c00c333e130c`.
Current HEAD is `fec5ceec2dc0ca797031337533d67e2ec4676891`; initial status was
clean. The two differences from the initial manifest are the documented packaging
correction and handoff. The definitive candidate inputs are unchanged; no rebuild
or full-suite rerun is warranted. This acceptance text update is outside the
preserved package; do not refresh bundle documentation during acceptance.

Actual ZIP SHA-256:
`a6e84799f34dc26a79351b6b93731af15a9ac53619109c320a80fd42afac6fbd`.
All 498 recorded bundle files match in the built app, extracted app and archive.
The ZIP actually contains `frozen/Scriptfall.app`; existing extracted executable
is `extracted/frozen/Scriptfall.app/Contents/MacOS/Scriptfall`.
Both bundles pass current strict/deep signature verification. Signing is ad-hoc,
TeamIdentifier unset; existing record says notarization was not performed.
Version/schema/API remain 0.4.0/14/1.0. Raw verification is retained in
`build/validation/integration-1e72512651d1/acceptance-resume-verification.json`.

No agent GUI-control tool is available and no new usable interactive session has
been established. The prior zero-display condition was not reprobed; no app was
launched and no native input, permission or OS setting was changed. Use the local
Mac desktop commands below. This is the existing checklist's executable handoff,
not another validation phase. Source, built-frozen and extracted-frozen rows 1–12
are all **UNTESTED**. There are no USER_REPORTED results in this resumed run.

Isolation is verified by source inspection: explicit `--user-data` is resolved
before logging, overrides environment/default root selection, and suppresses
working-directory legacy save AND script imports when `--legacy-root` is omitted.
Database is `<root>/scriptfall.db`, upgrade backup is adjacent `.db.bak`, settings
are database-backed, scripts are `<root>/scripts/<UUID>/player.py`, logs and their
rotations are `<root>/logs/`. The frozen entry imports the same `ui.app.main`;
retained frozen runtime byte evidence matches the source, so this is verified
shared argument handling, not an assumption from source CLI behavior. Actual
frozen parsing/desktop launch remains UNTESTED. Omit all other launch arguments.
Normal user data was not read or changed. Existing-save migration comparison is
UNTESTED; owner approval here does not authorize reading normal saves to create it.

On the interactive Mac, run this setup once from the repository. It refuses any
existing acceptance destination, preserves prepared fixtures, rejects symlinks,
and creates independent data roots without accessing normal saves:

```sh
cd /Users/austin_yang/Desktop/scriptfall
.venv/bin/python - <<'PYSETUP'
from pathlib import Path
import shutil
base = Path('build/validation/integration-1e72512651d1')
roots = [base / name for name in ('desktop-source', 'desktop-frozen', 'desktop-extracted')]
fixtures = [base / 'fixtures' / name for name in ('mage-level-40', 'summoner-level-40')]
assert all(p.is_dir() for p in fixtures), 'Missing verified fixture; stop'
assert not any(p.is_symlink() for root in fixtures for p in [root, *root.rglob('*')]), 'Symlink; stop'
assert not any(p.exists() or p.is_symlink() for p in roots), 'Existing acceptance data; preserve it and stop'
for root in roots:
    root.mkdir()
    for fixture in fixtures:
        shutil.copytree(fixture, root / fixture.name)
PYSETUP
```

Exact fresh-root source command (row 1):

```sh
.venv/bin/python -m scriptfall --user-data "$PWD/build/validation/integration-1e72512651d1/desktop-source"
```

Exact built frozen command, after quitting source normally:

```sh
"$PWD/build/validation/integration-1e72512651d1/frozen/Scriptfall.app/Contents/MacOS/Scriptfall" --user-data "$PWD/build/validation/integration-1e72512651d1/desktop-frozen"
```

Exact extracted candidate command, after quitting the built app normally:

```sh
"$PWD/build/validation/integration-1e72512651d1/extracted/frozen/Scriptfall.app/Contents/MacOS/Scriptfall" --user-data "$PWD/build/validation/integration-1e72512651d1/desktop-extracted"
```

For rows 2–3, quit normally and use the same executable/argument form with
`/mage-level-40` appended to its corresponding data root. For rows 4–9 use
`/summoner-level-40`. These are initialized level-40 fixtures with initialized
Paragon, not natural progression. Paste the existing `fixtures/enter-*.py` through
the Programming Window for the matching objective rows. Never recopy a fixture
over an exercised root. For fresh-process Continue, rerun the SAME command/data
root after normal quit; do not repeat setup or restore fixtures.

Begin with row 1: create/select Warrior, Ranger, Mage, Martial Artist, Rogue and Summoner
at smoke depth through the title UI; inspect each class's names, resources and
starter skills. Select Summoner, save and quit normally, rerun the same source
command, then Continue. Expected: intended selection persists and resumes in town.
Record actual observations before proceeding. Follow the existing rows in order
with their expected observations; repeat separately for built and extracted apps.
Record display/scale, input source/IME and physical input alongside each run.
Owner reports must be labeled USER_REPORTED; only directly inspected evidence is
TOOL_OBSERVED. Unperformed subchecks remain UNTESTED. If no usable desktop is
available, stop here without attempting a launch.

Original verification-helper failures: one summary helper treated the fixture
JSON list as an object; one archive helper assumed the wrong ZIP prefix. Bounded
corrections used the observed JSON shape and archive layout and completed static
checks. These are test-controller errors, not product failures; no runtime retry
occurred. Historical failures/retries above remain intact. No new product defect
was observed. Interactive save/script preservation, pacing, focus, clipboard,
error recovery and migration acceptance remain UNTESTED. The candidate is ready
for owner-operated acceptance, **not ready for a stable-release decision** while
required interactions remain unperformed. No source/package changes, Git writes,
release actions or automatic repairs were performed.
