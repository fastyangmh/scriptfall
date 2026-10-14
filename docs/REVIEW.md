# Markdown review — 2026-10-14

## Scope

Baseline: `ec0001a7efae3a98c0c880d2ac1969b79874ce36` on `main`.
This is a documentation-only review of the 32 maintained Markdown files, including
packaged references and notices. It changes no gameplay, tests, dependencies,
workflows, application/API/schema versions or release artifacts.

The previous gameplay findings and their before/after test evidence remain in
[the revision-pinned October 13 review](https://github.com/fastyangmh/scriptfall/blob/ec0001a7efae3a98c0c880d2ac1969b79874ce36/docs/REVIEW.md).
They are not new findings or measurements from this pass.

## Changes

| Guide | Correction or simplification |
| --- | --- |
| `README.md` | Shorten repeated UI and save-management detail; retain controls, return-versus-complete semantics, pause behavior, save safety and links to the full guides. Run documentation checks explicitly before the local build recipe. |
| `CONTRIBUTING.md` | Describe the current static check accurately and distinguish it from executing examples or checking staged package links. |
| `tools/README.md` | Match the checker and builder descriptions to their actual entry points. A direct build does not run the complete documentation gate. |
| `scripts/examples/README.md` | Separate static checks from explicit, bounded example execution; provide the command and its non-overwriting output requirement. |
| `docs/REVIEW.md` | Keep this audit and its evidence boundary brief instead of appending another historical feature report. |

## Code alignment

| Documentation family | Source of truth / review method |
| --- | --- |
| Getting started, architecture and programming | Version/schema modules, launch options, user-data paths, simulation/runtime boundaries and public API signatures. |
| Gameplay and builds | Class, skill, item, progression and dungeon definitions plus their command handlers and regression tests. |
| API and Controls references | Canonical generators and both checked-in copies; copies are intentional and must not be edited independently. |
| Tools, examples and contributing | Actual CLI arguments, example catalog, documentation staging and the two CI workflow definitions. |
| Art, roadmap and notices | Asset manifest, implemented UI layout, explicitly deferred product work and retained dependency provenance. License texts are unchanged; this is not a legal compliance certification. |

All maintained pages participate in local link/anchor and Python snippet checks.
The baseline static pass found no broken local destinations, invalid direct API
calls or stale schema/example-count claims, and both API copies matched their
generator. Prose review is separate: static checks do not establish every gameplay
combination, argument value or native interaction.

## Reproduce validation

From a normal checkout with the locked environment:

```sh
uv sync --locked --extra dev --extra build --python 3.12
uv run --no-sync python tools/check_docs.py
uv run --no-sync python -m tools.controls_docs --check
uv run --no-sync python -m tools.sync_examples --check
uv run --no-sync python -m tools.run_tests
git diff --check
```

The test runner chooses a unique directory under ignored `build/validation/`.
A custom `--output` must not already exist. Finish edits before running it:
acceptance requires every collected case exactly once, no failures/errors/skips,
and unchanged maintained source bytes. Use the **Source validation** run and
its receipt for the exact commit's results, not an older review's totals.

No native macOS playthrough, package build, notarization, subjective gameplay
acceptance or new legal review is claimed by this documentation pass.
