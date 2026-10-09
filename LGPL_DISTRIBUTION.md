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

`tools.prepare_release_assets --lgpl-kit PATH --acceptance RECEIPT` consumes a
separately reviewed kit containing `sources/` and `SOURCE_MANIFEST.json`, plus the
passed packaged-smoke receipt for the exact candidate. The build metadata, current
maintained source digest, complete bundle digest, receipt and kit must agree before
any archives are written. Dirty/new maintained sources are supported. The tool creates:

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

The manifest is a schema-version-1 object with `source_sha256`,
`candidate_sha256`, `content_review` (`status: reviewed`, `reviewer`, `reference`),
and a nonempty `components` list. Every component records `component`, `version`,
`upstream_revision`, unique archive `name`, `sha256`, nonempty `required_members`,
and a `recipe` containing its kit-relative `path` and `sha256`. All declared members
must be present and nonempty in a readable tar/zip archive; recipes must be contained
in the kit with matching hashes. Include `pygame-ce` and the candidate's FluidSynth,
mpg123 and libsndfile families, plus GCEM when FluidSynth is present. The installed
pygame version is compared directly; native ABI filenames cannot establish upstream
versions, so the pinned native versions still require documented content review.

These automatic checks establish identity, archive readability and declared-input
coverage. They do not establish complete dependency reconstruction, successful
relinking or legal clearance. Actual rebuild tests, manual source-content review and
legal assessment remain separate evidence. A pending content review blocks archiving.

[RELINKING.md](RELINKING.md) describes the available replacement and rebuild
workflow. Build receipts, source probes and replacement-test results belong under
ignored `build/validation/`; old release reports are not current validation.
