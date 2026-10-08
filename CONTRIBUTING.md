# Contributing to Scriptfall

Use Python 3.12+ for development and the locked dependencies:

```sh
uv sync --locked --extra dev --extra build
```

The current macOS candidate uses CPython 3.13.2 on Apple Silicon, matching the
retained runtime notices and provenance. Use `--python 3.13.2` when syncing a
release build environment. The manual GitHub Actions workflow builds a candidate;
it does not establish native interaction acceptance or publish a release.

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
| `tools/` | Build, audit and acceptance tools; see [the tool guide](tools/README.md) |
| `docs/gameplay/`, `docs/controls/` | Current gameplay rules and generated controls |
| `docs/releases/`, `docs/compliance/` | Versioned findings and source provenance |
| `build/validation/`, `dist/` | Ignored generated evidence and build output |

Keep local saves, environment files, bytecode, validation receipts and screenshots
out of tracked source. Preserve historical release findings and compliance inputs;
they describe their original baselines. Do not replace them with current results.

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

Write regression tests for changed behavior and observed failures. Acceptance
tools use isolated saves and retain their original evidence. A passing retry does
not explain a failure, and headless tests do not establish native keyboard, IME,
multi-monitor or human gameplay acceptance.

## Validation and documentation

Run checks from the repository root:

```sh
.venv/bin/python -m tools.run_tests
.venv/bin/python tools/check_docs.py
.venv/bin/python -m tools.controls_docs --check
git diff --check
```

Use targeted pytest cases while developing, then run the complete suite for
changes spanning shared code. `tools.run_tests` verifies that every collected case
ran exactly once, with no skips. Additional gameplay, save and native checks are
documented in [tools/README.md](tools/README.md).

Update current guides alongside behavior. Regenerate both API references after
catalog changes:

```sh
.venv/bin/python -m scriptfall.scripting.reference --write API_REFERENCE.md
.venv/bin/python -m scriptfall.scripting.reference --write src/scriptfall/resources/API_REFERENCE.md
```

Regenerate both controls copies with
`.venv/bin/python -m tools.controls_docs`. `tools/check_docs.py` checks local links,
API references, example syntax/API names, required notices and documentation
output locations. Release asset validation checks sprites and audio, including
that resolved paths stay inside the asset directory. The release builder stages
guides with their repository directory structure and validates their local links.
Copies at the resource/distribution root use adjusted links; historical source
documents retain their original text in versioned directories.

## Current source manual checks

Record the source commit or candidate hash, class, seed, font, display scale and
input bindings for each observation. These are acceptance expectations, not
completed native or human verification. Use disposable characters.

| Check | Current expectation |
| --- | --- |
| Management panels | Inventory, Build, Forge, Settings and Pause freeze simulation and Python. Permitted management commands still validate, apply and save; closing resumes without catch-up. Programming retains explicit live/pause/step controls, and dungeon event choices remain live. |
| Skill inspection | Inspect all nine classes, including Berserk and higher ranks. Current/next-rank facts fit the details column; PageUp/PageDown or the wheel over details reveals the full text without selecting another skill. |
| World guidance | Town service labels remain separate; nearby prompts show full object names. Locked exits describe the unfinished Boss Hunt, Purge or Seal Breaker work. |
| Remapped orders | Remap Summoner focus/regroup and confirm both input and HUD hints use the new bindings. |
| Window sizing | At scales 1/2/3 and after shrinking below the logical canvas, all four canvas corners remain visible and pointer actions hit their displayed targets. |
| Native and frozen host | Independently test real keyboard/focus, CJK/IME, clipboard, audio, multi-monitor placement, save recovery and packaged resources on the exact candidate. Dummy SDL and source tests do not establish these results. |

The [baseline playtest guide](docs/reviews/2026-10-07/PLAYTEST.md) supplies broader
gameplay observations. Apply the current pause expectations above in place of
its historical live-settings expectation; retain the dated baseline record.
