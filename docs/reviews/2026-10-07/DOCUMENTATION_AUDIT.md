# Documentation audit and cleanup record

> Baseline record retained. Subsequent correctness changes and current validation
> are recorded in [MAINTENANCE.md](MAINTENANCE.md); the observations below describe
> the original source review and do not claim those repairs were already present.

Baseline `7631d7b5628e8110b753ca187c6543d4eafcce32`; reviewed 2026-10-07.
This record covers every original Markdown document individually. All 648 baseline
files were inventoried; 79 were Markdown. JSON catalogs/manifests/provenance,
Python sources/examples, license text, packaging configuration and resources were
also inspected where relevant to the [assessment](REPORT.md). A file inventory is
not a proof of every statement in every branch of code.

## Disposition rules and completed corrections

Current manuals must describe the current inspected implementation, including
known limitations. Dated reports retain their original measured findings; explicit
historical scope notices prevent old class/schema/authorization statements being
read as current specifications. Required licenses, provenance and rebuild recipes
are retained. Local candidate paths are evidence references, not available files.

Deleted `docs/releases/v0.1.0/PLAYTEST_CHECKLIST.md`: it claimed to be the primary
workflow, used an obsolete three-class/Windows scope and linked the removed MVP10
record. The [new playtest guide](PLAYTEST.md) covers nine classes and modern systems
with every unperformed human/native check labelled UNTESTED. Dated clipboard
results remain. No further file was identified as an obsolete active workflow;
old measurement reports have continuing evidence value.

Corrected README/Architecture/Art Direction/Roadmap/current release notes/Scripting,
Builds/Mechanics/Skills/Sets/Progression/Events and tool documentation. Changes
include current roster and Set counts, schema 16, ranks/slots, exact equipment and
Talent presets, owner-candidate status, natural Legendary limitations, module
ownership, historical migration scope and the broken event section anchor.
Generated controls/API/example resources remain canonical and matched.

Current legal/provenance records are not upgraded to certification of an unseen
binary, public release or legal clearance. Human readability/balance and native
focus/font/IME acceptance remain outstanding. The review preserves these limits
and open defects; “corrected” refers to documentation, not gameplay repairs.

## Final checks

| Check | Final result |
| --- | --- |
| Repository-local document links and required license resources | PASS: 84 Markdown files |
| Canonical API and example syntax/API names | PASS: both references, 51 examples, 193 maintained entry-reference snippets |
| All Markdown Python blocks | PASS: 367 compile; syntax only |
| Local heading fragments | PASS: 53 checked section links, zero unresolved GFM-style heading slugs |
| Generated controls and canonical/package examples | PASS; 51 examples correspond |
| Documentation/packaging source contracts | PASS: all 12 focused tests |
| Whitespace/diff integrity | PASS: git diff --check |
| Change boundary | Documentation-only: no production Python, test, asset, lockfile or version changes |

The first post-edit documentation packaging check identified source/JSON links
whose targets were absent from the documentation-only archive. Source evidence
now links to the pinned GitHub baseline; JSON links to this review branch. A
release-root title contract was also restored. The final focused suite above
passes with the original tests unchanged. Source links therefore require access
to this private GitHub repository; the finding text remains readable offline.

The initial complete gameplay test run and independently labelled retry are
recorded with every failed case in [REPORT.md](REPORT.md). Neither is represented
as a green full suite. No test, deadline, production stat or tag was changed to
make validation pass.

## Original Markdown inventory

| File | Disposition | Accuracy/evidence boundary |
| --- | --- | --- |
| [API_REFERENCE.md](../../../API_REFERENCE.md) | Generated reference retained | Generated correspondence, public API names, examples and/or binding registry checked |
| [ARCHITECTURE.md](../../../ARCHITECTURE.md) | Current guide corrected | Catalog/schema/module/status/limitations checked against inspected source; see individual documentation findings |
| [ART_DIRECTION.md](../../../ART_DIRECTION.md) | Current guide corrected | Catalog/schema/module/status/limitations checked against inspected source; see individual documentation findings |
| [CONTRIBUTING.md](../../../CONTRIBUTING.md) | Current reference retained | Content inspected in subsystem context; local links/snippet syntax checked; no specific correction identified |
| [CREDITS.md](../../../CREDITS.md) | Current reference retained | Content inspected in subsystem context; local links/snippet syntax checked; no specific correction identified |
| [LGPL_DISTRIBUTION.md](../../../LGPL_DISTRIBUTION.md) | Required provenance retained | Source/package attribution and corresponding-source instructions inspected; unseen distribution not verified |
| [README.md](../../../README.md) | Current guide corrected | Catalog/schema/module/status/limitations checked against inspected source; see individual documentation findings |
| [RELINKING.md](../../../RELINKING.md) | Required provenance retained | Source/package attribution and corresponding-source instructions inspected; unseen distribution not verified |
| [ROADMAP.md](../../../ROADMAP.md) | Current guide corrected | Catalog/schema/module/status/limitations checked against inspected source; see individual documentation findings |
| [SCRIPTING.md](../../../SCRIPTING.md) | Current guide corrected | Catalog/schema/module/status/limitations checked against inspected source; see individual documentation findings |
| [THIRD_PARTY_LICENSES.md](../../../THIRD_PARTY_LICENSES.md) | Required provenance retained | Source/package attribution and corresponding-source instructions inspected; unseen distribution not verified |
| [docs/compliance/v0.1.0/v010-lgpl-source-manifest.md](../../compliance/v0.1.0/v010-lgpl-source-manifest.md) | Required provenance retained | Source/package attribution and corresponding-source instructions inspected; unseen distribution not verified |
| [docs/compliance/v0.2.0/DEPENDENCY_AUDIT.md](../../compliance/v0.2.0/DEPENDENCY_AUDIT.md) | Required provenance retained | Source/package attribution and corresponding-source instructions inspected; unseen distribution not verified |
| [docs/controls/CONTROLS.md](../../controls/CONTROLS.md) | Generated reference retained | Generated correspondence, public API names, examples and/or binding registry checked |
| [docs/gameplay/BUILDS.md](../../gameplay/BUILDS.md) | Current guide corrected | Catalog/schema/module/status/limitations checked against inspected source; see individual documentation findings |
| [docs/gameplay/CLASS_MECHANICS.md](../../gameplay/CLASS_MECHANICS.md) | Current guide corrected | Catalog/schema/module/status/limitations checked against inspected source; see individual documentation findings |
| [docs/gameplay/DUNGEON_EVENTS.md](../../gameplay/DUNGEON_EVENTS.md) | Current guide corrected | Catalog/schema/module/status/limitations checked against inspected source; see individual documentation findings |
| [docs/gameplay/DUNGEON_MUTATORS.md](../../gameplay/DUNGEON_MUTATORS.md) | Current reference retained | Content inspected in subsystem context; local links/snippet syntax checked; no specific correction identified |
| [docs/gameplay/DUNGEON_OBJECTIVES.md](../../gameplay/DUNGEON_OBJECTIVES.md) | Current reference retained | Content inspected in subsystem context; local links/snippet syntax checked; no specific correction identified |
| [docs/gameplay/DUNGEON_THEMES.md](../../gameplay/DUNGEON_THEMES.md) | Current reference retained | Content inspected in subsystem context; local links/snippet syntax checked; no specific correction identified |
| [docs/gameplay/ECONOMY.md](../../gameplay/ECONOMY.md) | Current reference retained | Content inspected in subsystem context; local links/snippet syntax checked; no specific correction identified |
| [docs/gameplay/EQUIPMENT_BASES.md](../../gameplay/EQUIPMENT_BASES.md) | Current reference retained | Content inspected in subsystem context; local links/snippet syntax checked; no specific correction identified |
| [docs/gameplay/MONSTERS.md](../../gameplay/MONSTERS.md) | Current reference retained | Content inspected in subsystem context; local links/snippet syntax checked; no specific correction identified |
| [docs/gameplay/PROGRESSION.md](../../gameplay/PROGRESSION.md) | Current guide corrected | Catalog/schema/module/status/limitations checked against inspected source; see individual documentation findings |
| [docs/gameplay/SETS.md](../../gameplay/SETS.md) | Current guide corrected | Catalog/schema/module/status/limitations checked against inspected source; see individual documentation findings |
| [docs/gameplay/SKILL_SYSTEM.md](../../gameplay/SKILL_SYSTEM.md) | Current guide corrected | Catalog/schema/module/status/limitations checked against inspected source; see individual documentation findings |
| [docs/releases/v0.1.0/HUMAN_CLIPBOARD_RETEST.md](../../releases/v0.1.0/HUMAN_CLIPBOARD_RETEST.md) | Historical record retained | Baseline results/instructions retained as evidence; not current acceptance or specification |
| [docs/releases/v0.1.0/MACOS_RELEASE_REPORT.md](../../releases/v0.1.0/MACOS_RELEASE_REPORT.md) | Historical record retained | Baseline results/instructions retained as evidence; not current acceptance or specification |
| `docs/releases/v0.1.0/PLAYTEST_CHECKLIST.md` | Removed obsolete active workflow | Superseded v0.1 primary checklist; broken old MVP10 reference; replaced by current playtest guide |
| [docs/releases/v0.1.0/RELEASE_NOTES.md](../../releases/v0.1.0/RELEASE_NOTES.md) | Historical record retained | Baseline results/instructions retained as evidence; not current acceptance or specification |
| [docs/releases/v0.1.0/RELEASE_REPORT.md](../../releases/v0.1.0/RELEASE_REPORT.md) | Historical record retained | Baseline results/instructions retained as evidence; not current acceptance or specification |
| [docs/releases/v0.2.0/RELEASE_NOTES.md](../../releases/v0.2.0/RELEASE_NOTES.md) | Historical scope clarified | Baseline results/instructions retained as evidence; not current acceptance or specification |
| [docs/releases/v0.2.0/RELEASE_REPORT.md](../../releases/v0.2.0/RELEASE_REPORT.md) | Historical scope clarified | Baseline results/instructions retained as evidence; not current acceptance or specification |
| [docs/releases/v0.3.0/RELEASE_NOTES.md](../../releases/v0.3.0/RELEASE_NOTES.md) | Historical scope clarified | Baseline results/instructions retained as evidence; not current acceptance or specification |
| [docs/releases/v0.3.0/RELEASE_REPORT.md](../../releases/v0.3.0/RELEASE_REPORT.md) | Historical scope clarified | Baseline results/instructions retained as evidence; not current acceptance or specification |
| [docs/releases/v0.4.0/F5_2_REPORT.md](../../releases/v0.4.0/F5_2_REPORT.md) | Historical scope clarified | Baseline results/instructions retained as evidence; not current acceptance or specification |
| [docs/releases/v0.4.0/F5_3_REPORT.md](../../releases/v0.4.0/F5_3_REPORT.md) | Historical scope clarified | Baseline results/instructions retained as evidence; not current acceptance or specification |
| [docs/releases/v0.4.0/FEATURE_F10_REPORT.md](../../releases/v0.4.0/FEATURE_F10_REPORT.md) | Historical scope clarified | Baseline results/instructions retained as evidence; not current acceptance or specification |
| [docs/releases/v0.4.0/FEATURE_F11_REPORT.md](../../releases/v0.4.0/FEATURE_F11_REPORT.md) | Historical scope clarified | Baseline results/instructions retained as evidence; not current acceptance or specification |
| [docs/releases/v0.4.0/FEATURE_F12_REPORT.md](../../releases/v0.4.0/FEATURE_F12_REPORT.md) | Historical scope clarified | Baseline results/instructions retained as evidence; not current acceptance or specification |
| [docs/releases/v0.4.0/FEATURE_F13_REPORT.md](../../releases/v0.4.0/FEATURE_F13_REPORT.md) | Historical scope clarified | Baseline results/instructions retained as evidence; not current acceptance or specification |
| [docs/releases/v0.4.0/FEATURE_F14_REPORT.md](../../releases/v0.4.0/FEATURE_F14_REPORT.md) | Historical scope clarified | Baseline results/instructions retained as evidence; not current acceptance or specification |
| [docs/releases/v0.4.0/FEATURE_F15_REPORT.md](../../releases/v0.4.0/FEATURE_F15_REPORT.md) | Historical scope clarified | Baseline results/instructions retained as evidence; not current acceptance or specification |
| [docs/releases/v0.4.0/FEATURE_F16_REPORT.md](../../releases/v0.4.0/FEATURE_F16_REPORT.md) | Historical scope clarified | Baseline results/instructions retained as evidence; not current acceptance or specification |
| [docs/releases/v0.4.0/FEATURE_F17_REPORT.md](../../releases/v0.4.0/FEATURE_F17_REPORT.md) | Historical scope clarified | Baseline results/instructions retained as evidence; not current acceptance or specification |
| [docs/releases/v0.4.0/FEATURE_F18_REPORT.md](../../releases/v0.4.0/FEATURE_F18_REPORT.md) | Historical scope clarified | Baseline results/instructions retained as evidence; not current acceptance or specification |
| [docs/releases/v0.4.0/FEATURE_F19_REPORT.md](../../releases/v0.4.0/FEATURE_F19_REPORT.md) | Historical scope clarified | Baseline results/instructions retained as evidence; not current acceptance or specification |
| [docs/releases/v0.4.0/FEATURE_F1_1_REPORT.md](../../releases/v0.4.0/FEATURE_F1_1_REPORT.md) | Historical scope clarified | Baseline results/instructions retained as evidence; not current acceptance or specification |
| [docs/releases/v0.4.0/FEATURE_F1_REPORT.md](../../releases/v0.4.0/FEATURE_F1_REPORT.md) | Historical scope clarified | Baseline results/instructions retained as evidence; not current acceptance or specification |
| [docs/releases/v0.4.0/FEATURE_F20_REPORT.md](../../releases/v0.4.0/FEATURE_F20_REPORT.md) | Historical scope clarified | Baseline results/instructions retained as evidence; not current acceptance or specification |
| [docs/releases/v0.4.0/FEATURE_F21_REPORT.md](../../releases/v0.4.0/FEATURE_F21_REPORT.md) | Historical scope clarified | Baseline results/instructions retained as evidence; not current acceptance or specification |
| [docs/releases/v0.4.0/FEATURE_F22_REPORT.md](../../releases/v0.4.0/FEATURE_F22_REPORT.md) | Historical scope clarified | Baseline results/instructions retained as evidence; not current acceptance or specification |
| [docs/releases/v0.4.0/FEATURE_F23_REPORT.md](../../releases/v0.4.0/FEATURE_F23_REPORT.md) | Historical scope clarified | Baseline results/instructions retained as evidence; not current acceptance or specification |
| [docs/releases/v0.4.0/FEATURE_F24_REPORT.md](../../releases/v0.4.0/FEATURE_F24_REPORT.md) | Historical scope clarified | Baseline results/instructions retained as evidence; not current acceptance or specification |
| [docs/releases/v0.4.0/FEATURE_F25_REPORT.md](../../releases/v0.4.0/FEATURE_F25_REPORT.md) | Historical scope clarified | Baseline results/instructions retained as evidence; not current acceptance or specification |
| [docs/releases/v0.4.0/FEATURE_F26_REPORT.md](../../releases/v0.4.0/FEATURE_F26_REPORT.md) | Historical scope clarified | Baseline results/instructions retained as evidence; not current acceptance or specification |
| [docs/releases/v0.4.0/FEATURE_F27_REPORT.md](../../releases/v0.4.0/FEATURE_F27_REPORT.md) | Historical scope clarified | Baseline results/instructions retained as evidence; not current acceptance or specification |
| [docs/releases/v0.4.0/FEATURE_F2_REPORT.md](../../releases/v0.4.0/FEATURE_F2_REPORT.md) | Historical scope clarified | Baseline results/instructions retained as evidence; not current acceptance or specification |
| [docs/releases/v0.4.0/FEATURE_F3_REPORT.md](../../releases/v0.4.0/FEATURE_F3_REPORT.md) | Historical scope clarified | Baseline results/instructions retained as evidence; not current acceptance or specification |
| [docs/releases/v0.4.0/FEATURE_F4_REPORT.md](../../releases/v0.4.0/FEATURE_F4_REPORT.md) | Historical scope clarified | Baseline results/instructions retained as evidence; not current acceptance or specification |
| [docs/releases/v0.4.0/FEATURE_F6_1_REPORT.md](../../releases/v0.4.0/FEATURE_F6_1_REPORT.md) | Historical scope clarified | Baseline results/instructions retained as evidence; not current acceptance or specification |
| [docs/releases/v0.4.0/FEATURE_F6_2_REPORT.md](../../releases/v0.4.0/FEATURE_F6_2_REPORT.md) | Historical scope clarified | Baseline results/instructions retained as evidence; not current acceptance or specification |
| [docs/releases/v0.4.0/FEATURE_F7_REPORT.md](../../releases/v0.4.0/FEATURE_F7_REPORT.md) | Historical scope clarified | Baseline results/instructions retained as evidence; not current acceptance or specification |
| [docs/releases/v0.4.0/FEATURE_F8_REPORT.md](../../releases/v0.4.0/FEATURE_F8_REPORT.md) | Historical scope clarified | Baseline results/instructions retained as evidence; not current acceptance or specification |
| [docs/releases/v0.4.0/FEATURE_F9_REPORT.md](../../releases/v0.4.0/FEATURE_F9_REPORT.md) | Historical scope clarified | Baseline results/instructions retained as evidence; not current acceptance or specification |
| [docs/releases/v0.4.0/RELEASE_NOTES.md](../../releases/v0.4.0/RELEASE_NOTES.md) | Current guide corrected | Catalog/schema/module/status/limitations checked against inspected source; see individual documentation findings |
| [docs/releases/v0.4.0/RELEASE_REPORT.md](../../releases/v0.4.0/RELEASE_REPORT.md) | Historical scope clarified | Baseline results/instructions retained as evidence; not current acceptance or specification |
| [docs/releases/v0.4.0/STABILIZATION_ACCEPTANCE.md](../../releases/v0.4.0/STABILIZATION_ACCEPTANCE.md) | Historical record retained | Current owner-local handoff retained; referenced binaries/receipts absent here and not certified |
| [docs/releases/v0.4.0/STABILIZATION_B1_REPORT.md](../../releases/v0.4.0/STABILIZATION_B1_REPORT.md) | Historical scope clarified | Baseline results/instructions retained as evidence; not current acceptance or specification |
| [docs/releases/v0.4.0/STABILIZATION_B2_REPORT.md](../../releases/v0.4.0/STABILIZATION_B2_REPORT.md) | Historical scope clarified | Baseline results/instructions retained as evidence; not current acceptance or specification |
| [docs/releases/v0.4.0/STABILIZATION_C1_REPORT.md](../../releases/v0.4.0/STABILIZATION_C1_REPORT.md) | Historical scope clarified | Baseline results/instructions retained as evidence; not current acceptance or specification |
| [docs/releases/v0.4.0/STABILIZATION_C2_REPORT.md](../../releases/v0.4.0/STABILIZATION_C2_REPORT.md) | Historical scope clarified | Baseline results/instructions retained as evidence; not current acceptance or specification |
| [docs/releases/v0.4.0/STABILIZATION_C3_REPORT.md](../../releases/v0.4.0/STABILIZATION_C3_REPORT.md) | Historical scope clarified | Baseline results/instructions retained as evidence; not current acceptance or specification |
| [scripts/examples/README.md](../../../scripts/examples/README.md) | Generated reference retained | Generated correspondence, public API names, examples and/or binding registry checked |
| [src/scriptfall/assets/LICENSE.md](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/assets/LICENSE.md) | Current reference retained | Content inspected in subsystem context; local links/snippet syntax checked; no specific correction identified |
| [src/scriptfall/resources/API_REFERENCE.md](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/resources/API_REFERENCE.md) | Generated reference retained | Generated correspondence, public API names, examples and/or binding registry checked |
| [src/scriptfall/resources/CONTROLS.md](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/resources/CONTROLS.md) | Generated reference retained | Generated correspondence, public API names, examples and/or binding registry checked |
| [src/scriptfall/resources/licenses/README.md](https://github.com/fastyangmh/scriptfall/blob/7631d7b5628e8110b753ca187c6543d4eafcce32/src/scriptfall/resources/licenses/README.md) | Required provenance retained | Source/package attribution and corresponding-source instructions inspected; unseen distribution not verified |
| [tools/README.md](../../../tools/README.md) | Current guide corrected | Catalog/schema/module/status/limitations checked against inspected source; see individual documentation findings |

## Added current records

| File | Purpose |
| --- | --- |
| [docs/README.md](../../README.md) | New current index/review record |
| [docs/releases/README.md](../../releases/README.md) | New current index/review record |
| [docs/reviews/2026-10-07/DOCUMENTATION_AUDIT.md](DOCUMENTATION_AUDIT.md) | New current index/review record |
| [docs/reviews/2026-10-07/FINDINGS.md](FINDINGS.md) | New current index/review record |
| [docs/reviews/2026-10-07/PLAYTEST.md](PLAYTEST.md) | New current index/review record |
| [docs/reviews/2026-10-07/REPORT.md](REPORT.md) | New current index/review record |

The structured [FINDINGS.json](https://github.com/fastyangmh/scriptfall/blob/work/repository-review-20261007/docs/reviews/2026-10-07/FINDINGS.json) contains the same 88 independently
numbered records as the Markdown finding log. Current source guides remain at
[the documentation index](../../README.md); dated releases are scoped by the
[release index](../../releases/README.md).
