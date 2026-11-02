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
maintained source digest, complete bundle digest, receipt and kit must agree. The
entry at `Contents/MacOS/Scriptfall` must remain inside the bundle and executable
on POSIX; a matching content digest alone does not prove this. Dirty/new maintained
sources are supported. The tool creates:

- `Scriptfall-macOS-<version>.zip`: the prepared application and current guides.
- `Scriptfall-<version>-source.zip`: the maintained project source, including
  changed and new maintained files regardless of Git ignore rules.
- `Scriptfall-LGPL-Source-<version>.tar.gz`: the supplied dependency source kit
  with the current delivery and rebuilding instructions.
- `SHA256SUMS.txt` and a project source-file hash list.

The version comes from `src/scriptfall/version.py`. The tool does not commit,
tag, upload or publish anything. Archive preparation requires an existing native
build and a source kit matching its dependencies.

Preparation uses private staging and revalidates the transformed kit against the
same candidate before archiving and before replacing delivery files. Validation
failures leave earlier delivery files intact. The final `SHA256SUMS.txt` is written
last; a failure during delivery replacement invalidates the previous checksum
marker. Do not treat incomplete files as accepted delivery. Keep the reviewed input
kit outside the generated `Scriptfall-LGPL-Source-<version>` directory; preparation
never rewrites that input kit.

## Source-kit inputs

`tools.collect_dependency_sources --bundle BUNDLE --output NEW_DIR` collects the
locked pygame-ce source and the macOS dependency archives pinned by pygame-ce
2.5.8, including FluidSynth's GCEM input. It checks upstream archive digests and
recipe Git blobs without executing upstream scripts. Candidate CI retains this
review kit. Its manifest deliberately says `content_review.status: pending`;
archive collection and the separate libsndfile replacement smoke do not establish
complete source correspondence or reconstruction. Review the actual candidate's
inventory and all transitive build inputs before accepting the kit.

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

The kit-root paths `README.md`, `LGPL_DISTRIBUTION.md` and `RELINKING.md` are reserved
for delivery guides. Recipes cannot use those paths or aliases to them. For an
older kit that uses one, retain the reviewed recipe bytes under `recipes/`, update
the manifest's recipe path, and review that manifest change. Do not replace the
recipe with a generated guide or change its hash to match a different document.

These automatic checks establish identity, archive readability and declared-input
coverage. They do not establish complete dependency reconstruction, successful
relinking or legal clearance. Actual rebuild tests, manual source-content review and
legal assessment remain separate evidence. A pending content review blocks archiving.

[RELINKING.md](RELINKING.md) describes the available replacement and rebuild
workflow. Build receipts, source probes and replacement-test results belong under
ignored `build/validation/`; old release reports are not current validation.
