# Dependency source delivery

Scriptfall application code is MIT licensed. The macOS runtime also includes
pygame-ce and native libraries with their own licenses. Keep the complete notices
under `src/scriptfall/resources/licenses/` and the current
[third-party inventory](THIRD_PARTY_LICENSES.md) with the application.

## Build and archive

Build the native candidate with `tools.build_release` and validate that exact
candidate before preparing distribution archives. The builder collects installed
package notices and records the dependency inventory; it does not download or
create a corresponding-source kit.

`tools.prepare_release_assets --lgpl-kit PATH` consumes a separately prepared kit
containing `sources/` and `SOURCE_MANIFEST.json`. Each manifest entry names a
source archive and its SHA-256. The tool verifies those bytes and creates:

- `Scriptfall-macOS-<version>.zip`: the prepared application and current guides.
- `Scriptfall-<version>-source.zip`: the current project source, including
  uncommitted tracked changes and nonignored new files.
- `Scriptfall-LGPL-Source-<version>.tar.gz`: the supplied dependency source kit
  with the current delivery and rebuilding instructions.
- `SHA256SUMS.txt` and a project source-file hash list.

The version comes from `src/scriptfall/version.py`. The tool does not commit,
tag, upload or publish anything. Archive preparation requires an existing native
build and a source kit matching its dependencies.

## Source-kit inputs

For the locked macOS pygame-ce 2.5.8 environment, retain the complete pygame tag
and its build material together with the matching FluidSynth, mpg123, libsndfile
and required build-dependency sources, including FluidSynth's GCEM dependency.
The kit must record its actual archive hashes and pinned upstream revisions.
Use its matching upstream build recipes when rebuilding dependencies; do not
substitute evidence or hashes from an older application build.

[RELINKING.md](RELINKING.md) describes the available replacement and rebuild
workflow. Build receipts, source probes and replacement-test results belong under
ignored `build/validation/`; old release reports are not current validation.
