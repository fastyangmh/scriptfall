# Combined F1–F10 nine-class candidate and owner acceptance

2026-10-05 (Asia/Tokyo). **F1–F10 feature development is frozen.** This is one
integration validation candidate, not a release or a new feature batch. Application
**0.4.0**, schema **16**, API **1.0** remain unchanged. No version proposal is
applied, and no staging, commits, tags, pushes or publication are performed.
Native source, frozen and extracted-frozen interaction are **UNTESTED**; there
are no USER_REPORTED results. Static inspection cannot fill those columns.

## Source identity and bounded changes

HEAD: `7d9dd68b4a6714608cd048971fccb89cc9088db0` (completed F10). Initial index and
worktree were clean. Raw evidence is in the new ignored directory
`build/validation/integration-nine-ab9732f95112/`, abbreviated **candidate root**
below. The initial 589-file snapshot identity is
`ab9732f95112dc6344aaa6f3074007eafc4e1a66eaa3080bdb25271f396b14dc`.
The definitive build inputs and full identity are in `candidate-inputs.json`;
HEAD alone does not identify this uncommitted candidate. Inputs include source,
assets, lock/build configuration, all canonical/bundled examples and helpers,
generated API/control metadata, tests/tools and documentation. Saves, private
scripts/settings, logs, caches, environments and unrelated files are excluded.
`source-snapshot/` is the isolated build checkout, with all intended changes.

The existing `.venv/bin/python` imports this checkout's Scriptfall, version 0.4.0;
Python 3.13.2, native macOS arm64, PyInstaller 6.22.3. Distribution inventory and
lock hash are recorded. No dependency/environment reinstall or update occurred.

One actual product defect was reproduced: Summoner had a Mage sprite alias but
no actor animation metadata, causing `AssetError: summoner/idle/down` in the live
renderer. The small correction adds the existing Mage actor alias; it changes no
skills, balance or content asymmetry. Nine parametrized renderer tests now check
all ordinary states/directions. Two stale documentation phrases now distinguish
the five expanded catalogs and the nine-class shared Skill Point budget. This
handoff replaces the obsolete six-class/schema-14 acceptance document in place;
its previous bytes remain in `previous-stabilization-acceptance.md`. No previous
app, ZIP, report or validation receipt is overwritten.

Nine registries agree: **Warrior, Ranger, Mage, Rogue, Martial Artist, Summoner,
Knight, Barbarian, Assassin**. Creation/selection, resource labels, starting grants,
skill/rank/profile catalogs, preset owner/class validation, save validation,
example filters/prerequisites and assets were checked. The five expanded catalogs
retain eight actives; the four bounded cores retain four actives/three passives.
Shared four slots/ranks 1–10 and Paragon limits are unchanged. Dedicated powers/
Sets are not invented or reassigned. Existing subset lists in historical scenario
and native-controller tools describe their supported fixtures, not the playable
roster; those tools are not used as all-nine-class acceptance controllers.

## Small evidence map

F10's **2,912-test**, 43-flow, 51-example, 23-layout and 16-prior-class comparison
receipts remain supporting evidence at the committed F10 source. Its final patch
and committed additions/report establish provenance; no independent historical
per-file manifest is claimed. Receipt hashes are retained in `reused-evidence.json`.
The Summoner presentation correction warranted one complete final suite:
**2,921 passed**, zero failures/errors/skips, every collected case once, **31.556s**.
This count includes nine added rendering cases; it is not added to the old suite
or focused counts. The real Assassin starter outcomes are reused, not rerun or
rebalanced for wins. Historical F7 remains **E — unresolved attribution**.

| Frozen group | Applicable automated coverage / supported save paths | Remaining source/frozen work |
| --- | --- | --- |
| F1 attributes/ranks; F2 presets; F3 Paragon | Final suite: budgets, rank gates/previews, complete recipes/rollback/owner isolation, shared capped progression; progression/presets saved in schema 16 | Preview/readability, allocate/reset/apply/reject, Paragon preserved |
| F4 Summoner | Final minion/lifecycle tests; new all-nine actor rendering regression; minions never persisted | Summon caps/focus/regroup, visible feedback, death/reload cleanup |
| F5 events/optional encounters/objectives | Final event/encounter/objective tests; reused 43 maintained flows; three current objective seeds verified | Representative decisions, refusal/failure independence, progress/seal fog |
| F6 stash/organization/protection/bulk | Final stash/item-safety tests: canonical ownership, protected rejections, preview purity, atomic commit/rollback; schema 15→16 coverage | Sort/filter, exact bulk preview/confirmation, cancel and protected feedback |
| F7 example browser/editor safety | Final example/browser/programming tests, 51 synchronized examples/API; dirty buffer/save/reload protection | Filter/prerequisites, explicit safe loading, focus, dirty exit |
| F8 Knight | Final guard/zone/preset/restart/rollback tests; transient effects/cooldowns absent after restore | Guard/zone directions, feedback and cleanup |
| F9 Barbarian | Final Fury/Berserk paired-effect/recovery/preset/death/restart tests; no balance change | Benefit/drawback/window/recovery and removal |
| F10 Assassin | Final 62 mark tests plus common rendering coverage; timers/targets never persisted; documented starter outcomes retained | Preparation/ready/one-hit/fog/recast and build/removal behavior |
| Shared persistence/package | Final migration/layout/editor tests, reused 23 current-schema layouts; nine-class round trips; representative consistent-copy schema 14→16 upgrade; current package static inspection | Owner's own supported-save copy, normal quit/fresh-process Continue, extracted runtime |

Actual maintained full command: `.venv/bin/python -m tools.run_tests --workers 8
--output build/validation/integration-nine-ab9732f95112/full-suite`.
No fast/full marker split is configured; focused selections are subsets.
Focused presentation/example/documentation/release checks: **154 passed**.
**18** nine-class fixed optional-encounter fixtures exactly match a disposable
read-only HEAD archive after the metadata correction; no combat expectation changed.
The reused 43 flows/51 runtime examples/23 layouts overlap suite contracts and are
reported separately, not summed as independent tests. Current static example/API/
controls checks and package-byte checks address candidate resource evidence.

Original F10 failures/retries remain linked by receipt hashes and the F10 report.
Assembly attempts are also retained: raw fixture helper initially lacked repository
imports, then assumed every example declared a minimum level; catalog inspection
confirmed existing separate intended-build prerequisites. A retained attempt hit
its own already-created empty directory. The next identified missing Summoner
actor metadata (reproduced separately as the product defect above), and another
used nonexistent fixture base `leather_boots`; corrected to existing `travel_boots`.
Fresh final fixtures succeeded without altering failed outputs. These preparation
errors are not native/input failures. No assertions, skips, deadlines or balance
coefficients were changed to make results green. Any later build/static retry is
recorded in `artifact-results.json` and its original logs rather than hidden.

## Verified isolation and prepared fixtures

Explicit `--user-data` resolves before logging, overrides normal data selection,
and disables working-directory legacy save/script imports when `--legacy-root`
is omitted. Database/adjacent migration backups, UUID scripts, database-backed
preferences/window settings and logs/rotations stay under that root. Do not use
external `--database`/`--script` paths, `--legacy-root`, or bare normal-data launch
for this acceptance. Frozen entry uses the same `ui.app.main`; static byte checks
verify shared inputs, while actual frozen parsing/interaction remains UNTESTED.
No original user save/backup/settings/script is an execution input or write.

`fixture-results.json` records freshly prepared **schema-16** fixtures under
`fixtures-final/`, with successful logical reopen and exact script-byte checks:

- `nine-class-level-one`: nine real creation defaults in one database, for title
  selection/Continue. A fresh empty root is also prepared by the setup below.
- `mage-level-40`, `summoner-level-40`, `knight-level-40`, `barbarian-level-40`,
  `assassin-level-40`: **initialized boundary fixtures, not natural progression**.
  Legal ranks 10, 39 allocated attribute points, two legal persistent presets,
  initialized Paragon 3/15,999 XP (one XP below its next threshold), one allocated
  resource node/two available points, ordinary initialized items across equipment,
  inventory and stash, one protected inventory item. No borrowed powers/Sets.
  Restore is town-only with no minions/guard/zone/Berserk/mark/cooldowns.
- `supported-schema-14`: synthetic supported old-save fixture, not a user save.
  SQLite read-only source plus backup API made `supported-upgrade-copy`; only the
  copy migrated to 16. Original database/script hashes stayed unchanged, backup
  and logical round trip passed. Existing broader migration coverage is reused.

Use the current `fixtures-final/enter-*.py` helpers only by explicit buffer load,
save/run once, then stop automation. Current tier-one default-theme seeds:
**0 Boss Hunt** (1 Boss; Blood Altar/Trial Chamber), **1 Purge** (19 initial
hostiles), **5 Seal Breaker** (3 seals plus Boss; Cursed Cache/Elite Hunt).
Optional actors do not enlarge Purge membership. Discover normally; host fixture
coordinates/state are not public vision. These are not Boss-free dungeon modes.
No old schema-14 high-level fixture is silently reused.

On the owner's desktop, from `/Users/austin_yang/Desktop/scriptfall`, create the
three independent acceptance roots once. Setup refuses existing destinations and
symlinks and copies only closed, verified fixtures; it never reads normal data:

```sh
.venv/bin/python - <<'PYSETUP'
from pathlib import Path
import shutil
base = Path('build/validation/integration-nine-ab9732f95112')
fixtures = base / 'fixtures-final'
names = ('nine-class-level-one', 'mage-level-40', 'summoner-level-40',
         'knight-level-40', 'barbarian-level-40', 'assassin-level-40',
         'supported-schema-14')
roots = [base / name for name in ('desktop-source', 'desktop-frozen', 'desktop-extracted')]
assert all((fixtures / name).is_dir() for name in names), 'Missing final fixture; stop'
assert not any(p.is_symlink() for p in [fixtures, *fixtures.rglob('*')]), 'Symlink; stop'
assert not any(p.exists() or p.is_symlink() for p in roots), 'Existing acceptance data; preserve and stop'
for root in roots:
    root.mkdir()
    (root / 'fresh').mkdir()
    for name in names:
        shutil.copytree(fixtures / name, root / name)
PYSETUP
```

Required source entry point remains `.venv/bin/python -m scriptfall`. Exact fresh
isolated source command:

```sh
.venv/bin/python -m scriptfall --user-data "$PWD/build/validation/integration-nine-ab9732f95112/desktop-source/fresh"
```

For prepared data replace only `fresh` with one copied fixture name. Quit normally
before changing roots; never run two processes against one database.

## Final-source build and artifact inspection

The current host supports a GUI-free native macOS build. No unchanged display
probe is repeated and no GUI/runtime candidate launch is attempted. Build uses
existing `tools.build_release`, the locked interpreter, a new `source-snapshot/`
checkout, candidate-local build/docs/notices/cache paths and `frozen/` output.
The root checkout's older build/notice/release outputs are not touched.

For an owner rebuild using the preserved snapshot, choose a new output (this
command refuses existing owner output/cache). It preserves the authoritative
0.4.0 version and uses the repository-supported build arguments:

```sh
scriptfall_checkout="$PWD"
scriptfall_candidate="$scriptfall_checkout/build/validation/integration-nine-ab9732f95112"
test ! -e "$scriptfall_candidate/owner-build" && test ! -e "$scriptfall_candidate/owner-build-cache" && (
  cd "$scriptfall_candidate/source-snapshot"
  PYINSTALLER_CONFIG_DIR="$scriptfall_candidate/owner-build-cache" \
  PYTHONPATH="$PWD/src:$PWD" \
  "$scriptfall_checkout/.venv/bin/python" -m tools.build_release --platform macos \
    --output-dir "$scriptfall_candidate/owner-build"
)
```

Definitive candidate paths: `frozen/Scriptfall.app`,
`Scriptfall-nine-class-integration.zip`, and
`extracted/frozen/Scriptfall.app`. Full SHA-256 is in `SHA256SUMS.txt` and
`artifact-results.json`; the archive and extracted-file identities are verified.
Disposition: **Built and statically inspected; native/frozen interaction pending.**
The static receipt records nine runtime registries, 51 examples and helpers,
137 assets plus all-nine actor definitions, generated API/control metadata,
source/embedded-code identity, notices/licenses, package hygiene and strict/deep
bundle signature verification. Signing is **ad-hoc**, not Developer ID;
notarization is **not performed**. No legal-clearance or runtime acceptance claim.
Bundle documentation and manifest refer to this final-source candidate; source
snapshot identity distinguishes it from older apps also displaying 0.4.0.

After source quit, exact frozen and extracted commands are:

```sh
"$PWD/build/validation/integration-nine-ab9732f95112/frozen/Scriptfall.app/Contents/MacOS/Scriptfall" --user-data "$PWD/build/validation/integration-nine-ab9732f95112/desktop-frozen/fresh"
"$PWD/build/validation/integration-nine-ab9732f95112/extracted/frozen/Scriptfall.app/Contents/MacOS/Scriptfall" --user-data "$PWD/build/validation/integration-nine-ab9732f95112/desktop-extracted/fresh"
```

Replace `fresh` with that branch's own fixture copy as needed. An older app cannot
validate F10. Executing one command does not imply the others passed.

## One combined owner-operated record

Record each actual result, fixture/candidate identity, observation, screenshot/log
path and evidence kind only after execution. Owner observations become
**USER_REPORTED** only after receiving the actual report; agent tool observations
must be labeled separately. Current rows are all **UNTESTED**. Repeat the bounded
rows against source and the final extracted frozen candidate; do not require a
class × theme × objective × build Cartesian matrix.

| Step / fixture | Expected observation | Source | Final extracted frozen |
| --- | --- | --- | --- |
| 1. Fresh / nine-class level-one copy | Create/select all nine at smoke depth; correct names/resource/grants, four slots; chosen character persists | UNTESTED | UNTESTED |
| 2. Summoner 40 | Summon visible guards/spirits; cap feedback, focus/regroup, source removal; no renderer error or duplicate rewards | UNTESTED | UNTESTED |
| 3. Knight 40 | Committed guard/zone benefit, direction/range/cost/rejection, leaving zone and source cleanup | UNTESTED | UNTESTED |
| 4. Barbarian 40 | Zero-Fury basic generation; Berserk benefit/drawback together, finite active/recovery, removal; ordinary cooldown policy | UNTESTED | UNTESTED |
| 5. Assassin 40 / legal level-one smoke | Preparation then ready window, one qualifying hit, rejected recast, expiry and fog-safe ring; zero-Energy basic; Precision/Step costs/walls | UNTESTED | UNTESTED |
| 6. Mage 40; other boundary fixture as needed | Attribute/rank preview is pure and matches action/caps; reset/rejections; preset A/B apply/cancel/persistence; shared Paragon preserved and next threshold | UNTESTED | UNTESTED |
| 7. Boundary items / stash and services | Sort/filter, stash ownership, protected sale/salvage refusal; exact atomic bulk preview; cancel and confirm, no duplicate item/spend | UNTESTED | UNTESTED |
| 8. Example browser / one editor | All class filters and prerequisites; explicit safe buffer load, dirty Save/Discard/Cancel; no automatic build/script execution | UNTESTED | UNTESTED |
| 9. Seeds 0/1/5, representative runs | Boss Hunt/Purge/Seal requirements/progress/exit; fog-safe seals, representative Boss/seal ordering | UNTESTED | UNTESTED |
| 10. One event and one optional encounter | Cost/result readable; refusal or failure leaves mandatory completion possible; optional actors do not enlarge Purge | UNTESTED | UNTESTED |
| 11. Programming Window | Typing/multiline paste/focus, Save/Reload, syntax-error recovery, dirty-buffer exit/save failure; no stuck movement | UNTESTED | UNTESTED |
| 12. Normal quit/fresh-process Continue | Persistent build/items/stash/protection/Paragon/script bytes survive; returns to town, no restored transient combat state | UNTESTED | UNTESTED |
| 13. Synthetic schema-14 copy; separately approved owner-save copy | Upgrade only a consistent copy; preserve original database/script bytes; verify character/items/rolls/balances/settings before/after | UNTESTED | UNTESTED |

For an owner's real save, first select the source explicitly and make a SQLite
read-only backup into a **new** acceptance root; copy associated scripts by bytes.
Never copy a live database as a loose file or launch against its original path.
Record original/copy hashes/logical state, schema and script hashes before/after.
No owner save is selected/read by this task. The synthetic headless upgrade is
supporting coverage, not acceptance of a particular user save.

Remaining owner decisions: perform/record source and extracted-frozen acceptance,
review human pacing/readability, test the selected supported-save copy, choose any
future release version, signing/notarization and manually perform Git/release work.
No human balance, package certification, release readiness or risk acceptance is
claimed. Historical Ranger/Mage deadlines and F7 attribution remain unresolved;
no new attribution claim is made. Stop after this candidate/handoff; no F11,
starter rerun, recurring audit phase or new balance development follows.
