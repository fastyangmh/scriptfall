# F7 — In-game example browser and safe script loading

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
