# Scriptfall review and remediation

Review date: **2026-10-12**. Reviewed baseline:
[`523824c2afa4ee1f9dbd8a7a624e420939e3858e`](https://github.com/fastyangmh/scriptfall/commit/523824c2afa4ee1f9dbd8a7a624e420939e3858e).

This review examines the current offline ARPG, its trusted local Python controller,
UI and presentation, persistence, maintained examples and developer documentation.
It combines source inspection, executable before/after reproductions, ordinary
command and host integration, deterministic combat fixtures, earned progression
and rendered UI inspection. Severity describes observed impact; a reviewed area
does not automatically require a redesign.

**All four confirmed findings are corrected and regression-verified; none remains
open in this review.** Each reproduction fails against the reviewed baseline and
passes after its correction. Final delivery also requires the complete unchanged-
source acceptance gates below and the pushed commit's own main-branch CI result.
Native and subjective verification limits are stated separately.

## Findings and correction status

P1 denotes durable data loss or failure to preserve valid progress. P2 denotes an
observable gameplay, input, rendering or runtime contract violation. P3 denotes a
bounded consistency problem with an available recovery path.

| ID | Severity | Finding | Status |
| --- | --- | --- | --- |
| G3-01 | P2 | Explicit ground-position mobility stops short when an enemy occupies the exact destination | Fixed; regression verified |
| G3-02 | P2 | An occluded player prevents monsters from selecting a visible eligible summon | Fixed; regression verified |
| T3-01 | P2 | Valid UTF-8 Python scripts with a byte-order mark fail to run | Fixed; regression verified |
| U3-01 | P3 | System-modified ground-loot shortcuts pick up items or change inspection unexpectedly | Fixed; regression verified |

### G3-01: distinguish positional mobility from entity approach

At the baseline, Ranger Dash and Mage Teleport from `(184, 136)` to the explicit
position `(216, 136)` land at the requested position when it is empty. With an
enemy at that exact point, they instead land at `(204, 136)`. A destination only
eight units away can consume the skill without moving. Reposition and Measured
Step share the defect. The movement helper uses incidental zero-radius hit
candidates to apply the 12-unit entity-approach spacing to a positional command.
It consequently validates the substituted position, allowing an occupied,
undiscovered-destination fixture to bypass the intended knowledge check.

`Simulation._prepare_skill_movement()` now uses the command's explicit selector.
Only `target_id` requests an approach; a `position` remains the movement destination
through range, discovered-floor, geometry and collision validation. Charge,
Pressing Advance, Shadowstep and Dash Strike retain their existing standoff,
including no approach when already within 12 units. Validation still precedes
costs, cooldowns and movement.

Regression tests cover all four affected skills through the public Python API,
pointer commands and keyboard target selection; nearby occupied points; all four
entity-based movement skills; closed doors and undiscovered destinations; costs,
cooldowns, emitted aim/position, unchanged nondamaging RNG and immutable prior
observations. Before/after render fixtures use the actual baseline method and
verify that the effect endpoint follows the committed landing. Eight images were
generated; representative Dash before/after and corrected Teleport were inspected.
See `tests/test_review3_gameplay.py` and
[skill targeting rules](gameplay/SKILL_SYSTEM.md#visibility-and-level-notices).

### G3-02: consider visible summons when the player is occluded

A Cultist at tile `(3, 4)` with a wall at `(3, 3)` cannot see the player at
`(3, 1)`. A normally summoned Guard at `(7, 3)` remains visible and within the
Cultist's reach. The player is 48 units away; the Guard is about 65.97 units away.
The baseline selects the occluded player because minions receive a line-of-sight
filter while the player candidate does not. The real AI then remains idle instead
of attacking the eligible visible Guard.

`Simulation.enemy_target()` now filters both player and minion geometry before
choosing among candidates when summons are present. Existing minion detection
limits, stable distance/ID ordering and the no-minion path remain in place. When
nobody has clear geometry, ordinary player pursuit remains available; the central
attack authority still prevents blocked damage. Opening a door immediately restores
a nearer player's eligibility.

Regressions exercise real walls and doors through both ordinary AI updates and
full simulation ticks, verifying actual minion damage and cooldowns. Additional
controls cover opened doors, dead/hidden/absent minions and stable distance ties.
The change retains ordinary and special attack policy boundaries, minion ownership
and the single reward pipeline. See `tests/test_review3_gameplay.py` and
[Summoner mechanics](gameplay/CLASS_MECHANICS.md).

### T3-01: accept valid UTF-8 source with an initial byte-order mark

A valid Python strategy saved with an initial UTF-8 byte-order mark passes Python's
byte-source compiler. The baseline runtime decodes it as plain UTF-8, retaining
an invisible `U+FEFF`, and then fails with `SyntaxError` before `update()` runs.
The editor reports a successful load while retaining that same leading character.
This breaks an ordinary external-editor workflow, including scripts with Chinese
text and CRLF line endings.

Runtime and editor source reads now use `utf-8-sig`, recognizing the optional
initial signature under the existing UTF-8 source policy. The existing 256 KiB
limit applies to raw bytes before decoding, including the signature. Loading or
refreshing does not rewrite the original file. Explicit editor Save writes UTF-8
without a signature. An actual `U+FEFF` inside a string remains content.

Nine regressions cover LF/CRLF source, ordinary queued commands, byte-preserving
loads, hot reload, recovery to the healthy strategy after invalid UTF-8, meaningful
external-edit conflicts, explicit save normalization, invalid-byte preview and
exact/over-limit sources. Invalid encoding still suspends Python and cannot be
silently overwritten by ordinary Save. See `tests/test_review3_integrity.py`,
[programming](../SCRIPTING.md) and
[runtime architecture](../ARCHITECTURE.md#scripting-runtime-and-catalog).

### U3-01: keep system-modified keys out of live loot actions

With an ordinary dropped item selected for inspection, Ctrl+Enter, Cmd+Enter and
Alt+Enter each submit `PickupItem` at the baseline. The shared gameplay action
resolver excludes these shortcuts, but the inspector handles raw Enter earlier.
Modified Tab, PageUp/PageDown and Escape similarly change or close inspection.
This is a bounded control inconsistency; ordinary navigation and recovery work.

`GroundLoot.handle()` now declines Ctrl/Cmd/Alt-modified keyboard events before
handling local controls. The event continues through the normal host chain.
Shift+Enter still opens inspection, Tab/Shift+Tab cycles items, PageUp/PageDown
scrolls, Escape closes the live inspector, and Enter picks up its selected stable
ID. Pointer controls and authoritative pickup range/capacity are unchanged.

Three actual-host scenarios cover all three modifier families, including combined
system-modifier + Shift+Enter. They verify unchanged ground items, inventory,
selection and scroll during modified shortcuts, then verify normal navigation,
live close and exactly one ordinary pickup. Simulation ticks continue throughout.
Both Controls references were regenerated from the maintained source. See
`tests/test_review3_experience.py`, [controls](controls/CONTROLS.md) and
[art and interaction guidance](../ART_DIRECTION.md).

## Review coverage and evidence

| Review area | Contracts and evidence examined | Result |
| --- | --- | --- |
| UI/UX and operation | Actual host routing, modified shortcuts, modal ownership, live loot inspection, keyboard/pointer alternatives, fitted coordinates, Settings and confirmations | U3-01 corrected; existing navigation and pause behavior retained |
| Character appearance | Nine-class HUD/workspace fixtures, actor identity, selection/facing and current sprite/animation contracts | No additional identity/layout defect reproduced; current placeholder art remains within its documented scope |
| Hit feedback and effects | Skill aim versus committed landing, movement effects, warnings, damage labels, immutable rendering and deterministic RNG | G3-01 corrected; inspected before/after landing and effect images |
| Audio | Current event/cue dispatch, class skill roles, optional missing/device failures, reserved ambience channel, scene transitions and playback limits | Existing audio-resilience regressions pass in the focused suite; no additional audio defect established |
| Gameplay and builds | Target selectors, mobility, class resources, ranks, four-slot budgets, passives, Talents, Paragon, minion lifecycle and reward ownership | G3-01 corrected; current builds and resource rules retained |
| Monster design and counterplay | Ordinary/tactical/Boss AI, detection/geometry, doors, summon targets, committed warnings and final damage validation | G3-02 corrected with real AI/full-tick damage evidence |
| End game and replayability | Tier/Trial gates and finite caps, density, XP/Paragon overflow, optional encounters, reward ownership and current progression tools/tests | Existing high-tier/Trial contracts remain in the full-suite gate; additional Summoner earned-progression evidence is stated below |
| Persistence and lifecycle | Application restoration/restart/close, transaction rollback, immutable reads, item ownership, validation, concurrency guards, migrations and staged import | No new defect established; schema 16 and existing save compatibility retained |
| Code and architecture | Shared command/simulation authority, selector-dependent movement, single target boundary, runtime module/error lifecycle and host event propagation | Focused changes reuse existing boundaries; independent cross-review found no remaining blocker |
| Unit tests and maintenance | Exact-baseline failures, ordinary command and actual-host regressions, unchanged-source full-suite accounting | 53 new regression cases; no excluded failing test or relaxed execution budget |
| Documentation and examples | Current mechanics, external source encoding, controls generator/copies, local links, API copies and canonical/package examples | Current guides updated; all 51 public-runtime examples pass |

The earlier seed, post-movement attack geometry, committed Boss BLAST, facing,
module registration, R-return, run-history, transaction and observation corrections
remain covered by their maintained tests. They are not counted as new findings.

A suspected malformed item-Boolean issue was excluded after historical migration
constraints rejected the invalid database write. A suspected nearest-object
interaction issue also failed to reproduce. Neither received a speculative change.

### Regression accounting

| Test file | New cases | Exact baseline result | Corrected result |
| --- | ---: | --- | --- |
| `tests/test_review3_gameplay.py` | 41 | 25 fail, 16 control cases pass | 41 pass |
| `tests/test_review3_integrity.py` | 9 | 7 fail, 2 over-limit control cases pass | 9 pass |
| `tests/test_review3_experience.py` | 3 | 3 fail at unintended pickup | 3 pass |

Focused gameplay, runtime/editor and UI/audio groups passed **669**, **255** and
**105** cases respectively. An earlier read-only persistence/runtime/lifecycle
group passed **330** cases. These groups overlap each other and the complete suite;
their totals must not be added as unique coverage. The final complete collection
contains **6,520 cases**, including the 53 additions.

### Render and example checks

Acceptance generators produced 15 GameScreen images covering nine classes,
18 Character workspace images, and 55 individual management-panel images with
130 skill-detail inspections plus an atlas. Additional fixtures produced four
Settings/Controls surfaces and eight mobility before/after images. Representative
Boss/objective HUD, Warrior Overview, panel atlas, Settings, controls confirmation
and mobility images were visually inspected. Generated image counts do not imply
that every image received an independent human review.

All **51** maintained examples were executed through the public runtime on their
matching class. The economy examples also verify their actual transaction and
ownership outcomes. Canonical and packaged example sources correspond. Local
links, both generated API references, both generated Controls references and
current schema/example claims pass the maintenance checks.

### Earned progression through end game

An additional maintained Summoner mechanic campaign used seed **27004**, a fresh
level-1 character with no starting gear, ordinary public commands, naturally earned
loot and production execution budgets. It completed its endgame/town gate after
**62,803 ticks**, before the 120,000-tick limit, with `--require-endgame` passing.

| Campaign evidence | Observed result |
| --- | --- |
| Normal progression | Level 1 to 40; every normal tier, 1–10, completed |
| Dense Tier 10 | Three complete runs; the first entered at level 39 and reached 40 |
| Trial progression | Trial 1 completed twice, including an Elite Vanguard/Ironclad run |
| Run outcomes | 15 entered, 15 completed; zero player deaths |
| Runtime/commands | Zero callback errors and command rejections; no bounded stop |
| Final build | Summon Guard, Summon Spirit, Directed Ward and Spirit Bolt, all rank 10 |
| Final skill budget | 80 earned = 74 spent + 6 unspent |
| Final Paragon | Level 3 with 14,774 XP |
| Durability | Save/reload and currency/material/skill/attribute/talent ledger checks passed |

The first Tier 10 run used four rank-9 skills and naturally acquired item-level
10–46 gear. Later Tier 10 runs used rank-10 skills and naturally acquired gear;
all equipment remained at enhancement +0. No levels, equipment, completions,
history, rewards or combat outcomes were injected. The diagnostic took about
66 seconds on the test host; that is accelerated execution time, not human playtime.

The earlier 30,000-tick diagnostic is retained separately: it reached level 26
and stopped during tier 6 after six completions. The later completed run provides
the endgame evidence above. These measurements establish one class, seed and
policy through normal Tier 10 and Trial 1; they do not establish final Trial 15
completion or a comparative nine-class balance study.

### Final acceptance gates

All source and documentation edits finish before the complete serial gate:

```sh
.venv/bin/python -m tools.run_tests --workers 1 --output build/validation/audit3-final
.venv/bin/python tools/check_docs.py
.venv/bin/python -m tools.controls_docs --check
.venv/bin/python -m tools.sync_examples --check
git diff --cached --check
```

The runner rejects missing/duplicated cases, failures, errors, skips and source
changes during execution. Its receipt contains exact source hashes, environment,
per-case accounting and outcome. Focused checks establish each correction before
this gate; delivery requires the full receipt to pass. The pushed commit is checked
again by its own
[Source validation workflow](https://github.com/fastyangmh/scriptfall/actions/workflows/ci.yml).
A successful run for a previous commit is not acceptance for this correction set.

Generated evidence stays under ignored `build/validation/audit3-*`, including
`audit3-final/summary.json`, the per-area before/after receipts, render fixtures,
Summoner campaign results and `audit3-examples.json`. This maintained report records
findings, corrections, evidence scope and delivery requirements; generated receipts
retain execution-specific details and the exact tested source identity.

## Validation limits

Headless rendering and injected-event tests establish the stated layout, input,
cue-selection and read-only-rendering contracts. They do not establish physical
speaker/headphone quality, macOS IME/keyboard and multi-monitor behavior, or
subjective long-session enjoyment. Those use the native procedures in the
[tool guide](../tools/README.md). The current original placeholder artwork and
synthesized audio are reviewed against [art direction](../ART_DIRECTION.md).
This review does not certify finished production art, a comprehensive nine-class
balance study or complete human playthroughs of all final Trials. Remaining product
priorities are described by the [roadmap](../ROADMAP.md).
