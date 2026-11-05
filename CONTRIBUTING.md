# Contributing to Scriptfall

Use Python 3.12+ for development and the locked dependencies:

```sh
uv sync --locked --extra dev --extra build
```

The macOS build workflow uses CPython 3.13.2 on Apple Silicon. Use
`--python 3.13.2` when syncing that build environment. The pull-request and manual GitHub Actions
workflow builds an artifact; it does not publish or notarize a release.

## Repository layout

| Location | Contents |
| --- | --- |
| `src/scriptfall/game/` | Authoritative simulation, commands and gameplay definitions |
| `src/scriptfall/scripting/` | Public API, observations, runtime and generated reference catalog |
| `src/scriptfall/persistence/` | Validated saves, repositories and historical migrations |
| `src/scriptfall/ui/` | pygame rendering, input, editor and host lifecycle |
| `src/scriptfall/assets/` | Manifest, original placeholder sprites and synthesized audio |
| `src/scriptfall/resources/` | Packaged guides and dependency notices |
| `scripts/` | Copyable public strategies and their shared policy helpers |
| `tests/` | Regression and deterministic behavior checks |
| `tests/support/`, `tests/conftest.py` | Shared drivers/helpers and opt-in fixtures; tests do not import other test modules |
| `tools/` | Build, audit and acceptance tools; see [the tool guide](tools/README.md) |
| `docs/gameplay/`, `docs/controls/` | Current gameplay rules and generated controls |
| `build/validation/`, `dist/` | Ignored generated evidence and build output |

Keep local saves, environment files, bytecode, validation receipts and screenshots
out of tracked source. Maintained documentation describes current behavior. Remove
obsolete feature reports, superseded instructions and duplicate guides instead of
appending a new historical section. Keep required license texts and current
distribution/rebuild instructions; place generated acceptance evidence under
`build/validation/` with the source/build identity.

Packaged API/controls copies deliberately duplicate their repository references.
`scripts/player.py` retains the legacy entry point, while `08_full_bot.py` remains
independently copyable. Identical placeholder images retain distinct names in the
asset manifest so individual art can be replaced without changing runtime keys.
Check callers, packaging inputs, documentation and compatibility paths before
removing a file based on identical contents or apparently unused imports.

## Code conventions

Follow the surrounding Python style: four-space indentation, `snake_case`
functions and variables, `PascalCase` classes and `UPPER_CASE` constants. Use
module docstrings to explain responsibility and type hints at public boundaries.
Avoid unrelated reformatting; no repository-wide formatter is currently configured.

Manual input and scripts submit ordinary commands to the same simulation. Keep
pygame and SQLAlchemy out of the game domain, use explicit seeded random streams,
and return detached immutable observations. Rendering and reads must not advance
the simulation. See [the architecture](ARCHITECTURE.md) for the contracts.

Validate persistent state before mutation. Database failures exposed to the host
use `PersistenceError`; transactional gameplay changes must roll back on failure.
Preserve existing saves and player scripts. Append new migrations instead of
changing historical ones. Keep application version, scripting API version and
save schema version separate.

Extend shared lifecycle and validation boundaries instead of duplicating setup:

| Responsibility | Maintained boundary |
| --- | --- |
| Simulation restoration and transaction callbacks | `Application._restore_simulation()` in `application.py`; new persistent domains need coverage after restart and reload |
| World command validation and object dispatch | `WorldActions.execute()` in `game/dungeon/interactions.py`; preserve rejection precedence, seeded streams and event order |
| CLI definitions and launch policy | `ui/launch_options.py`; `ui/app.py` assembles the desktop and owns logging/recovery |
| Desktop input and frame scheduling | `ui/host_input.py` routes modal decisions/commands; `ui/host_frames.py` advances and renders frames using explicit `host_state.py` records |
| Resource release | `ui/lifecycle.py` attempts every host cleanup even after failure; database release also survives encounter cleanup errors |
| Save revision acknowledgements | `SaveRepository` owns loaded/committed state; Application receives the same initialized repository through its constructor |

For transaction coverage, read committed state through an independent database
connection before another tick or shutdown can autosave. Exercise commit failure
as well as success, and verify rollback does not enqueue provisional state for
ordinary retry. Command refactors should retain range/geometry boundaries and
the distinction between completing a dungeon and abandoning it.

Write regression tests for changed behavior and observed failures. Acceptance
tools use isolated saves and retain generated evidence outside maintained guides. A passing retry does
not explain a failure, and headless tests do not establish native keyboard, IME,
multi-monitor or human gameplay acceptance.

## Validation and documentation

Run checks from the repository root:

```sh
.venv/bin/ruff check src tests tools scripts
.venv/bin/python -m tools.run_tests
.venv/bin/python tools/check_docs.py
.venv/bin/python -m tools.controls_docs --check
.venv/bin/python -m tools.sync_examples --check
git diff --check
```

Use targeted pytest cases while developing, then run the complete suite for
changes spanning shared code. `tools.run_tests` verifies that every collected case
ran exactly once, with no skips. Additional gameplay, save and native checks are
documented in [tools/README.md](tools/README.md).

The locked Ruff rules reject unused imports/locals, redefinitions and unresolved
names. Only the explicitly composed native-controller payload files exempt F821;
their declared launcher namespace is not a general exemption for production code.
Keep shared test helpers in `tests/support` and shared fixtures in `conftest.py`.
Retain behavior assertions in each test; avoid asserting private implementation
details or replacing real persistence/host boundaries with mocks unnecessarily.

Update current guides alongside behavior. Regenerate both API references after
catalog changes:

```sh
.venv/bin/python -m scriptfall.scripting.reference --write API_REFERENCE.md
.venv/bin/python -m scriptfall.scripting.reference --write src/scriptfall/resources/API_REFERENCE.md
```

After changing a skill name, unlock level, cost or class membership, regenerate the
[bilingual player catalog](docs/gameplay/SKILL_CATALOG.zh-TW.md) with
`.venv/bin/python -m tools.skill_catalog_docs --write`. The documentation check
compares its tables with the definitions used in play.

Regenerate both controls copies with
`.venv/bin/python -m tools.controls_docs`. `tools/check_docs.py` checks local links
and anchors, both API and Controls copies, Python snippet/example syntax and
direct canonical API members/call signatures, current schema/example counts,
required notices and documentation output locations. It does not execute snippets
or prove prose behavior; aliases, argument values and dynamic arguments require
separate review. Run `tools.validate_examples` explicitly for runtime example
checks; see [the tool guide](tools/README.md).

Both CI workflows run the full documentation check. A direct local release build
checks staged links/anchors and packaged-example synchronization, not the full
documentation gate: run the routine checks above before building. Asset validation
checks sprites/audio and requires resolved paths inside the asset directory.
The builder preserves the guides' repository structure and adjusts root-alias
links. Use code-formatted paths for source files absent from the distribution.

## Manual checks

Record the source commit or candidate hash, class, seed, font, display scale and
input bindings for each observation. These are acceptance expectations, not
completed native or human verification. Use disposable characters.

| Check | Current expectation |
| --- | --- |
| Management panels | Inventory, Build, Forge, Settings and Pause freeze simulation and Python. Permitted management commands still validate, apply and save; closing resumes without catch-up. Programming retains explicit live/pause/step controls, and dungeon event choices remain live. |
| Character workspace | I opens Inventory and B opens Skills in the same seven-section workspace. Overview shows all nine gear slots, complete grouped stats and four quick bindings together. Check gem placement, rotation, links and an unbound socketed skill. Tab changes focus; brackets change sections; Esc cancels the innermost operation. |
| Skill inspection | Inspect all nine classes, locked/passive/empty slots, resource requirements, cooldowns, Berserk and higher ranks. Overview and gameplay cards share readiness rules; full details remain scrollable without selecting another skill. |
| World guidance | Fixed HUD text stays outside the scene; object labels and aim/loot markers remain readable. Sidebar wheel shows full feedback and class/objective facts without pausing; M opens paused World details. Locked exits describe unfinished objectives. |
| Remapped orders | Remap Summoner focus/regroup and confirm both input and HUD hints use the new bindings. |
| Window sizing | At scales 1/2/3 and after shrinking below the logical canvas, all four canvas corners remain visible and pointer actions hit their displayed targets. |
| Native and frozen host | Independently test real keyboard/focus, CJK/IME, clipboard, audio, multi-monitor placement, save recovery and packaged resources on the exact candidate. Dummy SDL and source tests do not establish these results. |
