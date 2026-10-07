# F7 — In-game example browser and safe script loading

> Historical baseline record. Counts, outcomes and task-scope statements describe
> this report’s original run. Use [the current index](../../README.md) for present rules;
> prior results do not establish current native or gameplay acceptance.

Implemented against HEAD `0f63f4df14cb3008db3e977026436c8a46f159f3` and an
actually clean initial working tree. The HEAD, porcelain status, staged diff and
initial save/script hashes are recorded in ignored
`build/validation/batch-f7/baseline.json`. Application remains **0.4.0**, public API
**1.0**, schema **16**. No Git/release operation, version change, gameplay API,
migration, inventory expansion or subsequent feature batch was performed.

The existing Programming Window, file-backed CodeEditor, atomic conflict-safe
Save, shared ExitGuard Save / Discard / Cancel flow, grouped undo, Menu, Organization
search text handling, resource_path and window focus routing are reused. Previously
only four learning templates were exposed in-game; the maintained examples required
checkout discovery/copying. The new **Examples** tab exposes them inside the same
window. The embedded fallback has a clickable editor-header entry. Templates and
the existing explicit Save/Run controls remain available.

## Catalog, resources and workflow

There are still **45** intentional examples, with stable filename-stem IDs and one
canonical `scripts/examples/catalog.json`: 4 Introduction, 7 Inventory/economy,
3 Exploration/objectives, 1 Standalone strategies and 30 Class/build entries.
Independently, 16 entries are labeled teaching **snippets** and 29 **standalone**
strategies. Standalone describes their intended loop, not universal success.
Metadata records purpose, applicable classes, setup, known minimum levels and
suggested full-build unlock levels verified against current skill definitions.
Unknown minimum levels remain unspecified; suggested skills/powers are not promoted
to mandatory requirements. Both Summoner examples are searchable: level-one
Bolt/Guard, and level-three rank-one Bolt/Guard/Spirit/Spirit Training, with two
learning points and all four skills equipped manually for the latter.

Search matches ID/name/purpose. Category/class filters cycle by clicking; class
filters include class-independent lessons. Selection uses IDs, not row positions;
hiding an entry clears selection. Click a row, or use Up/Down then Enter, to preview
wrapped metadata and read-only code; wheel/arrows/page keys scroll. Preview offers
explicit Load and Back. Load names the example and summarizes class/type/levels
before confirmation. Search/browser input is consumed before gameplay/runtime
shortcuts. No new keyboard binding, OS window, file picker or framework was added.

Load snapshots supported resource text and replaces only the current document,
with one undo operation. Dirty buffers use Save / Discard / Cancel; Save must succeed
through CodeEditor.save before replacement. Save failures/external conflicts retain
the old buffer; cancellation leaves document/runtime untouched. The character path
and bundled source are retained; dirty state uses the document's saved-text baseline.
Browsing/loading do not save, run, reload, allocate points or change equipment.
The existing Running policy watches saved-file edits, so an explicit Save can reload
a running script on its next callback; preview/documentation say so. Pause/stop first
when reviewing a saved revision before execution. Runtime state remains visible.
Pending actions are invalidated on document/path/session changes, tab departure or
window hiding; existing character-exit protection is preserved. Trusted local Python
execution limits are not described as a security sandbox.

`tools.sync_examples` generates exact packaged texts, catalog and both helpers
from canonical maintained material; `--check`, example validation and native build
configuration verify correspondence. Source, wheel and frozen configuration share
the existing package resource loader. Frozen configuration adds only allowlisted
example files and explicit helper imports. No private scripts/caches are enumerated.
Examples 09–12 and 14 now import bundled build_strategy/loot_filter helpers rather
than checkout-only `scripts` modules. Example 17 now resolves its 08_full_bot helper
from package resources instead of beside the character's player.py. Its actual
level-20/completed-normal-Tier-7 requirements are recorded. Training metadata correctly
states that the example itself starts a town training window. These are the only six
maintained Python example changes; no task action writes user-owned player.py files.

## Validation

Focused attempts all passed, with no initial test failures or retries:
58 tests (0.77s), expanded 85 (1.52s), routing focus 39 (0.52s), final combined
100 (1.78s). These are fast focused selections, not the complete suite; no separate
fast/full marker split exists. After final relevant source/test changes, exactly one
complete `.venv/bin/python -m tools.run_tests --output
build/validation/batch-f7/full-final` run passed **2,519 tests**, zero failures/errors/
skips, eight zero worker exits, every collected case exactly once (27.50s).
The initial HEAD has 2,497 cases; 22 focused F7 cases were added, none removed.
No skips, assertions, runtime budgets or combat expectations were weakened.
A later isolated-HEAD collection attempt initially failed before collection because
resolving the virtualenv interpreter symlink selected Python without pytest. One
bounded invocation correction retained the virtualenv path; collection then confirmed
exactly 2,497 baseline cases. Both receipts are retained. This did not require a
complete-suite retry.

| Maintained command (`.venv/bin/python -m tools.<name>`) | Result |
| --- | --- |
| campaigns --workers 4 | 25 flows; deterministic replays preserved |
| mobility_parity | 3 manual/Python parity flows |
| natural_economy_campaigns | 10 fresh three-run Merchant/Potion/progression flows |
| set_economy_scenarios | 5 integrated flows; exact Warrior replay |
| validate_examples | 45 matching-class examples, 600 ticks each, no script errors |
| save_layouts | 23 layouts, isolated script preservation and fresh reload |
| strategy_measurements | All 15 comparisons exactly equal to isolated initial HEAD |
| build_audit | 15 deterministic fixtures; 91 skills × ten ranks |
| check_docs | 56 Markdown files, both API references, 45 examples, 176 snippets |
| controls_docs --check; sync_examples --check; git diff --check | Passed |

All **43** maintained headless flows passed. No flow/example/layout/combat/package
retry was needed. An isolated source copy produced a separate validation wheel;
a foreign-directory process with isolated Python loaded all 45 packaged resources
and both helpers. ZIP inspection verifies byte-identical canonical text, metadata
and helper content, with no cache files. This proves package availability, not native
or frozen desktop interaction. Prior JSON receipts were copied before maintained
tools wrote their usual destinations. Logs, complete-suite collection/JUnit receipts,
package artifact and combat comparisons are under ignored `build/validation/batch-f7`.
Boundary verification confirms unchanged HEAD/staging and six intentional maintained
example changes. Its initial unchanged-data assertion failed: `saves/scriptfall.db`
and one character's `player.py` had different hashes. The script modification time
postdates validation completion. Validation commands use temporary data paths; the
current original files were left untouched. External provenance cannot be proven
from hashes alone, so unchanged-user-data hashes are not claimed. Both baseline and
final digests are retained in `boundaries-final.json`. No restoration or discard was
attempted. Released artifacts were not rebuilt or replaced.

## Native/frozen status and limitations

Native/frozen interaction remains **pending** under the recorded display limitation.
No unchanged desktop probe or blocked acceptance workflow was restarted. Logical
SDL-dummy routing/render tests do not establish desktop readability, IME or window
manager behavior. On a desktop, use the real application with a fresh isolated path:
`.venv/bin/python -m scriptfall --user-data <fresh temporary directory>`.

1. Open Examples; search, filter and scroll, including both Summoner entries. Verify
   metadata/code readability at minimum and larger window sizes and input isolation.
2. Preview/load Basic Combat; cancel a dirty-buffer load, explicitly discard another,
   and induce save failure/external conflict in isolated copies; check buffer retention.
3. Save and Run explicitly; verify the documented Running file-watching policy,
   syntax-error recovery and undo. Close/reopen Programming and switch characters
   while a confirmation is open; verify the intended document is preserved.
4. Repeat resource discovery and affected interactions on a separately prepared
   frozen candidate, outside the checkout, without replacing released artifacts.

Compact filter labels, wrapped long code lines and confirmation presentation still
need native usability review. Snippets require composition; advanced strategies can
use lower-level fallback policies and some configure skills/equip loot when run.
Economy snippets require inspection before acting on valued gear. This batch exposes
existing maintained material and does not turn it into universal automation. Stop after F7.


## Bounded F7 data-boundary investigation — 2026-10-03

**Outcome: E (unresolved attribution / insufficient baseline evidence), separately
for both files.** No writer, data loss, safe preservation, or F7 boundary violation
is established. Diagnostic material is retained without replacing prior receipts in
`build/validation/batch-f7/data-boundary-investigation/` (`observations.json`,
`candidate-inventory.json`, `source-review.txt`, `static-path-review.json`).
Investigation began with a clean tree at `569bd4eb6b2e34577b1e6a08c172cb16db07ec49`
(the committed F7 implementation), rather than the original F7 baseline HEAD.
No production source, tests, user data, staging, versions or Git history were changed;
only this report and ignored diagnostics were written. No game, test collection,
suite, migration or SQLite connection was run during this investigation.

**Identities and historical observations.** The receipts report:

| Reported path | Baseline SHA-256 | Final SHA-256 | Recorded final file mtime (Taipei) |
| --- | --- | --- | --- |
| `saves/scriptfall.db` | `fc502df834758f11d62310fb817b89a46cfdc16d337cba92778607356a390e95` | `cfb32ab14aeef21b2e21c008449d45186e947699ab1ef551edfa718e82a7bcc8` | 08:14:56.235801 |
| `saves/scripts/6d3f746b-0dbc-4982-94f2-b1485cdcbcca/player.py` | `108ecfed4bbb7914152d69f1bb911ab77c24d7a4059ec215c5dcca0855191330` | `71d22dbd0cfd700b3c48e6b8b1a343854485f18425ab0e41acc0c40400f501bd` | 08:16:53.487193 |

Both paths are relative to the reported checkout. Their present absolute lexical
paths, also returned by **non-strict** resolution, are respectively
`/Users/austin_yang/Desktop/scriptfall/saves/scriptfall.db` and
`/Users/austin_yang/Desktop/scriptfall/saves/scripts/6d3f746b-0dbc-4982-94f2-b1485cdcbcca/player.py`.
At 09:16 Taipei, the entire `saves` directory was absent. These are reported original
user-data paths, not identified fixtures; original-versus-copy ownership cannot now
be independently verified. Non-strict resolution of missing paths is not proof of
their historical real paths. No historical device/inode, link count, symlink target,
file size or per-file hash observation time was recorded. Thus equal lexical audit
scope is supported, but identical physical file identity across observations is not
confirmed. Absence now does not establish deletion, movement, or its cause.

Baseline evidence is `baseline.json`; final evidence is `boundaries-final.json`.
Their current receipt mtimes are 08:01:41.700398 and 08:19:11.368271 on October 3,
respectively. These approximate receipt chronology, not exact content observation
times or writer identity. Both contain digests, not recoverable content. No pre-run
content copy or matching final copy was located in the bounded inventory of
`build/validation`, `/private/tmp` and the current resolved temporary directory.
Unverified candidate files were inventoried, not opened through SQLite or treated
as snapshots. No enumerated symlink resolved to either missing original path;
historical aliases/hard links cannot be excluded. Copies outside this scope remain
unknown. The earlier F6-2 receipt records database digest
`9bc6c93b1160e48ed767a9e27eefd6f71f3856b3d70d6dcaddb99bb95243362c` at the same lexical
path, different from F7's initial digest: a pre-F7 byte change is suggested if identity
was continuous, not proof of continuous activity or its writer. That receipt tracks
a different character; pre-F7 changes to this character's script are unknown.

**Content and data impact.** Only reported digest inequality is established. Neither
script version is available for exact-byte, encoding/newline, executable-content,
example/template/fixture matching or semantic comparison. Formatting-only writes
would still require boundary attribution. Database page/layout, schema, settings,
timestamps/history, progression/balances, ownership/rolls and script/character
associations cannot be compared. Actual historical journal mode, WAL/SHM state and
snapshot consistency were not recorded and cannot be inspected on the absent data.
Main-file hashes alone do not cover committed WAL state. No checkpoint, journal-mode
change, sidecar creation or non-atomic database copy was attempted. Restoration
cannot be justified from digests, and no historical values were reconstructed.
Concurrent owner activity during F7 or this investigation remains unknown.

**Relevant command reconstruction and boundary review.** Receipt mtimes place wheel
build/resource output at 08:14:08, full-suite summary at 08:14:35, maintained command
summary at 08:15:33, and the isolated-HEAD collection failure/retry receipts around
08:19:11–12. The failure says the uv-managed Python lacked pytest; the current virtualenv
interpreter symlink targets that interpreter. The successful receipt records 2,497
collected cases. This is consistent with the report's virtualenv-path correction,
not evidence that the failed interpreter wrote user data. File mtimes identify no
process; in particular, the script mtime postdates the maintained summary but does
not prove owner activity. Exact baseline/package/focused shell invocations, inherited
environment, temporary roots and module origins are not retained in these receipts.

Static review of the committed F7 paths found `run_tests` collects in checkout ROOT
using inherited environment before creating worker temporary directories. Workers
receive isolated basetemp/cache paths, but no explicit user-data environment override.
Pytest selects `src` via project configuration. Static screening found no direct
module-level data-opening/writing statements in test modules and no zero-argument
`Database()` or `Application.open()` test calls; this does not prove all dependency
or pytest-plugin import side effects absent. Host tests that call `app.main()` pass
explicit temporary scripts and, where persistent, temporary databases; monkeypatch
handles their argv/environment teardown. Maintained persistence scenarios and save
layouts use `TemporaryDirectory`; other reviewed measurements use in-memory state
and read maintained strategies. Resource generation targets packaged resources;
`--check` reads them. Wheel receipts establish build/resource success, without an
independent record of the original isolated cwd/environment.

A real developer launch without overrides selects checkout `saves`; default
`Application.open`/`Database` also select `saves/scriptfall.db`. `UserPaths.resolve`
accepts `SCRIPTFALL_USER_DATA` and resolves aliases. Explicit test database/script
arguments remain explicit, although inherited user-data settings could affect host
logging/root selection. No reviewed executed F7 path was identified as writing these
two originals, but historical environment and alias gaps prevent a complete dynamic
isolation proof. The current relevant environment has TMPDIR only among the checked
settings; it cannot reconstruct F7's environment. No full environment or secrets
were captured.

Catalog listing/search/preview read allowlisted resources without executing them.
Loading snapshots text and calls `replace_buffer`; Save is reachable through the
explicit dirty-document guard or established Save controls. Guard Save failure
retains the old buffer and pending decision; editor Save uses temporary-sibling
replacement and advances its disk baseline only after success. Startup starter
creation is exclusive and retains existing scripts. The Running watcher observes
saved-file mtime/size and reloads on its next callback after an explicit Save;
unsaved loading does not require runtime reload. This policy was retained. Existing
F7 tests cover these decisions using temporary fixtures. No reproduction was run:
without historical content/identity, a passing sentinel run would not attribute
these recorded changes.

**Next minimal evidence and disposition.** An owner-context question was issued about
game use or script editing/saving during October 3, 08:01–08:19 Taipei; no answer was
available when this section was written. Owner activity, a historical alias/baseline
identity mismatch, or an unrecorded tooling/import path remain hypotheses, not B/C/D
classifications. The appropriate handoff is owner confirmation of that window and
the actual location/identity of the reported originals, plus any existing pre-F7
script bytes and independently consistent pre/final database snapshots with WAL
provenance. If such database evidence does not exist, a consistent owner-assisted
snapshot after a voluntary application close, or a trusted backup/export process,
can establish current state only; it cannot recover the missing baseline. Do not
replace originals or reset baseline hashes.

No responsible path is established, so no narrow production fix or regression test
is justified yet; the historical boundary discrepancy remains open for that handoff.
If tooling attribution is subsequently established, fix only that isolation/guard
path and test it with disconnected sentinel fixtures before further feature work.
The existing 2,519-test receipt, focused F7 tests, maintained gates, combat comparisons
and wheel/resource evidence remain applicable to their recorded implementations and
isolated fixtures, not proof that these two original files were preserved.
Native/frozen interaction remains pending. This investigation stops here; no F8,
release work or broader audit was started.
