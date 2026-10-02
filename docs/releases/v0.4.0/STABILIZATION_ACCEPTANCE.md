# Combined native and frozen stabilization acceptance

2026-10-02 (Asia/Taipei). **Environment-blocked handoff; acceptance remains
pending. Not ready for the user's manual release review as an accepted candidate.**
No implementation batch, gameplay fix, full regression run or package build was
started. Batches A/B1/B2/C1/C2/C3 retain their existing scope and findings.

## Source and evidence identity

- HEAD: `7c8ab4a12666664135616e8dabb4196769184556`.
- Actual version **0.4.0**, schema **11**, API **1.0**, from
  `src/scriptfall/version.py`, `persistence/migrations.py` and `__init__.py`.
- Initial Git status was empty. All **467** tracked/nonignored untracked regular
  files match the union of C3 `start-identity.json` and overriding
  `final-identity.json`: zero changed, missing or additional paths. C3's earlier
  HEAD/index identity differs, but its actual tested file snapshot matches.
- Acceptance source manifest SHA-256:
  `eea3cd274c9c602a97fbf5dc9cfaa6d35a40207dae80e7c09955544306c7ebe3`.
  The only intended new nonignored file is this report. No source/test/build
  implementation changed. Hashes include dependency lock, assets, licenses,
  documentation, examples, tests and tools.
- Interpreter: repository `.venv/bin/python`, Python **3.13.2**;
  macOS **26.6.2**, arm64. Exact installed distribution inventory and source
  hashes are in `build/validation/combined-acceptance-20261002/source-identity.json`.
  Dependency inventory matches the retained B2 final identity; `uv.lock` and
  `pyproject.toml` match C3.

Reused, not rerun: C3 final JUnit contains **1,763 cases, zero failures/errors/
skips**, matching its collection receipt; C3 combat output contains **20 fixtures**;
the maintained public-example receipt records **42 passing examples**. Receipt
hashes are retained in `evidence-preflight.json`. C3's report records 102.86s for
the final suite and exact combat equality to C2/C1 without golden regeneration.
The maintained final progression/density/example runner receipts have exit zero.
The full suite includes long campaigns; no fast/full exclusion split is documented.

The matching full suite includes migration, script preservation, transaction
rollback/autosave retry, targeting/pickup, dirty exits, lifecycle and history
contracts. Earlier B1 snapshot-reuse measurements and B2 40-cycle/20-save samples
remain historical evidence for their unchanged mechanisms, not native timing,
an absolute memory bound or a historical deadline diagnosis. Focused B2 hash
applicability is recorded in `reuse-assessment.json`; later simulation/presentation
changes must be covered by current C3 contracts rather than treated as identical
to the entire earlier application. Reports remain beside this file; raw evidence
remains under ignored `build/validation/batch-b1`, `batch-b2`, `batch-c1`,
`batch-c2` and `batch-c3`.

## Current capability check and safe isolation

One read-only current capability preflight established:

| Capability | Current evidence / disposition |
| --- | --- |
| Real graphical launch/display | CoreGraphics active-display query succeeded but returned **zero displays**. No usable display configuration or window size exists for acceptance. |
| Observe windows | `CGWindowListCopyWindowInfo` returned null; on-screen enumeration unavailable. |
| External keyboard/mouse input | `AXIsProcessTrusted()` returned false. External input authorization is absent; in-process Cocoa synthetic input remains untested and cannot bypass the missing display. |
| Input source | `com.apple.inputmethod.TCIM.Zhuyin`; no switch performed. |
| Test clipboard workflow | Pending with the unavailable graphical session. Controller uses test `pbcopy` text and Cocoa shortcuts; neither it nor unrelated clipboard contents were read/exercised. |
| Frozen build/interaction | Build tooling is present, but graphical interaction is blocked. Build feasibility was not exercised because an untestable build is unnecessary. |

The input-source query also emitted macOS HIServices connection-invalid errors.
No Accessibility prompt, permission grant, OS setting change, dummy renderer or
input injection occurred. Current probes are in `environment.json` and
`window-preflight.json` under `build/validation/combined-acceptance-20261002/`.
Earlier C1/C2/C3 isolated launches failed with **The video driver did not add any
displays**; their original logs remain retained. The current zero-display result
was sufficient to stop: **zero application launches and zero retries this task**.

Inspected `UserPaths.resolve`, app launch/parser, database backup, diagnostics and
preferences paths. The supported safe alternative to the bare source command is:

```text
.venv/bin/python -m scriptfall --user-data <dedicated-isolated-root>
```

Run from the verified repository root. `--user-data` covers database and adjacent
backups, UUID character scripts, database-backed presentation/window preferences,
and logs/diagnostics. Without `--legacy-root`, this explicit override disables
automatic working-directory legacy imports. Avoid explicit database/script paths
outside isolation. Optional supported `--no-audio`, `--scale` and bounded `--frames`
are documented acceptance controls, not new flags. No launch was performed.
No original saves/backups/player scripts were opened or mutated; no save copy or
script edit was needed for this blocked preflight. Actual save/script preservation
through native actions therefore remains pending, rather than claimed proven.

## Source and frozen group results / resumption checklist

Every row is **pending due to environment**, not a pass or a product failure.
Use one GUI session at a time, no concurrent heavy work. Record actual display,
scale, input source and whether input is physical or Cocoa/controller synthetic.
Fixture initialization must be distinguished from natural gameplay.

| Group | Source | Frozen | Required acceptance when capabilities are available |
| --- | --- | --- | --- |
| A — saves/lifecycle | Pending | Pending | Coherent isolated representative existing-save copy; Continue intended character; compare items/rolls/+N/balances; enter/return repeatedly; save/normal quit/fresh-process Continue; compare unedited script bytes and discarded-state retention. Reuse current rollback/retry/bookkeeping contracts. |
| B — targeting/pickup | Pending | Pending | Two visible enemies, nearer different from pointer target; verify camera/window conversion and UI click isolation. Full gear inventory with overlapping equipment/Gold/materials: eligible rewards once, blocked gear retained, meaningful rejection. |
| C — combat information | Pending | Pending | Potion count/readiness/remaining/rejections/bindings; poison/lightning percentages and units; distinct base/effective/new-cast versus remaining skill facts; legal equipment/build changes; bounded non-obstructing death result, no false death on normal return/reload, no unintended pause/input behavior. |
| D — enhancement | Pending | Pending | Legal same-base/rarity fixed-roll fixtures: Common ceiling 1 and above; other rarities below/at/above 40; supported Sets and precedence; +0 and already enhanced. Quote/action exact Gold/material deduction, base-stat change only, insufficient-resource no mutation, +N update, fresh-process preservation, no historical balance adjustment. |
| E — editor/focus/exit | Pending | Pending | Open/focus, normal typing, multiline external test paste, Save/Reload, syntax error/recovery; game/editor isolation; close/reopen retention; Return to Title and Quit dirty Save/Discard/Cancel; controlled isolated safe save conflict/failure retaining buffer; no stuck movement/skill/Potion after focus changes. |

Existing `programming_acceptance`, native editor/clipboard/controls and clean
install/upgrade tools may supply relevant host paths after checking their fixture
and exit coverage. Cocoa-dispatched NSEvents are synthetic native events, not a
physical keyboard or IME-composition test. Do not present existing headless/model
coverage as interaction acceptance or assume every checklist row is automated.

## Behavior and quote consistency

Actual code confirms `EnhancementPanel.preview`, economy action and public
inspection consume the authoritative `enhancement_cost` resolver. Its cached
ceiling derives from base requirements, applicable affix tiers and eligible
Legendary power thresholds: Common **1**, current other rarities **40**; defined
Sets use their actual Rare rarity. Pricing bounds the level-derived factor only.
Stored item level, rolls, power, Set identity and sale/salvage are unchanged;
enhancement scales original base modifiers with the existing +5 cap. No migration
or retroactive balance adjustment was added. These are code/domain findings;
displayed-quote versus actual native action remains pending.

Separate behavior categories: deterministic combat remains unchanged in the
20 retained fixtures; prospective enhancement Gold prices intentionally change
above category pricing bands; C1 presentation adds Potion/stat/skill/death facts;
A/B lifecycle/persistence changes protect retries, buffers and state retention
and reduce unchanged history writes. The stabilization series is not globally
free of observable behavior changes. No human economy/Boss balance acceptance
is established.

## Frozen candidate and findings

**No validation candidate was built; identity/path/signature/notarization are
not available.** Older packages cannot certify current C1/C3 UI/pricing. After
source acceptance, supported tooling is
`.venv/bin/python -m tools.build_release --platform macos --output-dir
<fresh-distinct-validation-directory>`; preserve 0.4.0. Inspect assets/docs/license
resources and exclusions of user data/caches/validation outputs; bind build to
the recorded source/dependency hashes. Tooling requests an ad-hoc signature and
strict verification, which does not establish Developer ID or notarization.
Verify the actual resulting candidate and repeat affected groups before review.

- **Blocker:** current graphical display/window access unavailable; native and
  frozen A–E remain unaccepted, with no candidate to review as validated.
- **High:** inherited Ranger/Mage deadline root causes remain unresolved; passing
  fixed runs do not prove repair. No new reproduced High product defect.
- **Medium:** inherited sidebar truncation/readability/focus uncertainty and
  human pacing questions remain; earlier bounded lifecycle observations are not
  an unlimited memory/latency guarantee. No user risk acceptance is inferred.

No acceptance fix, assertion/budget change, skip or regression rerun occurred.
C3's initial full result (1,758 passed/4 obsolete-price assertion failures),
corrected final 1,763-pass result, initial progression expectation failure and
single corrected retry remain distinct in its report/receipts. Earlier batch
controller/fixture failures and instrumented deadlines remain retained, without
new root-cause conclusions. Current capability failure received no retry.
No staging, commits, tags, push, publication, version change, cleanup or release
operation occurred. Stop here for the explicitly permitted environment-blocked
handoff; resume acceptance on a host with a usable graphical session.
