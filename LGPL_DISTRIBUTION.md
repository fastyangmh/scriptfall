# macOS LGPL source and replacement delivery — unresolved

This is a factual release-gate record, not a compliance claim or written source
offer. **Do not publicly distribute this candidate yet.**

## Covered components

| Component | Version evidence | License |
| --- | --- | --- |
| pygame-ce | installed metadata/source 2.5.8 | LGPL 2.1 |
| FluidSynth | runtime 2.5.7 and matching recipe; dylib ABI 3.5.6 | LGPL 2.1 |
| mpg123 | 1.33.7 in pygame 2.5.8 build recipe; dylib ABI 0 | LGPL 2.1 / source exceptions |
| libsndfile | runtime 1.2.2 and matching recipe; dylib ABI 1.0.37 | LGPL 2.1 |

Do not treat ABI filename versions as upstream release numbers. In particular,
FluidSynth 3.5.6 is not evidence of upstream FluidSynth 3.5.6.

## Source evidence and remaining delivery work

Pygame's tagged macOS recipe uses shared builds and the dependency recipes at
https://github.com/pygame-community/pygame-ce/tree/2.5.8/buildconfig/manylinux-build/docker_base
with checksum validation. The matching pygame source archive recovered during
RC work is present locally, but a source archive alone omits native recipes.
Reviewed recipe copies/hashes are in `docs/lgpl-provenance/`.

No complete verified corresponding-source kit is delivered with this candidate.
No public source download location or binding written source offer is configured.
No upstream tag/recipe is asserted to prove all wheel build inputs and patches.

The intended delivery method is to accompany the final binary with a versioned
source archive containing exact LGPL sources, patches, build recipes, checksums,
required interfaces and build/install instructions. Publish it alongside the
binary with equivalent download access. Include Scriptfall MIT source and its
locked build tooling. This plan has **not** been executed or accepted: verify the
wheel provenance (or rebuild dependencies from controlled sources), gather all
inputs including FluidSynth's required submodule/dependencies, and demonstrate
reconstruction/replacement before approving the stable version.

## Replacement mechanism requiring acceptance

Pygame native modules and dependent libraries are separate Mach-O images under
`Contents/Frameworks/pygame/`, including `__dot__dylibs`. `otool -L` records
FluidSynth → libsndfile → codec libraries. Separate files alone do not prove
usable replacement.

On a disposable app copy, rebuild ABI-compatible modified LGPL libraries or
pygame extensions for arm64, preserve dependency install names/rpaths, replace
the copies at the recorded paths, and ad-hoc re-sign changed images and the app.
Verify `codesign --verify --deep --strict`, then native launch, editor,
clipboard, Python automation and continued gameplay using the modified copy.
Document exact successful commands, required development tools and observed
modified code behavior. Re-signing unchanged bytes is not a replacement test.
MIT terms permit modification; there is no project EULA restricting debugging
those modifications. Signature changes are separate from notarization.

No modified-library build/replacement acceptance has passed in this session.
These are instructions for resolving the gate, not a delivered working mechanism.

## Included files and reference material

The candidate contains project MIT LICENSE, third-party acknowledgments,
pygame copyright, full LGPL texts, native notices, CPython notices and this
status document. It does not contain the promised source kit or verified
replacement instructions/results. LGPL 2.1 sections 4 and 6 and the
[GNU FAQ](https://www.gnu.org/licenses/gpl-faq.en.html#LGPLStaticVsDynamic)
are the primary reference material. Library binary source delivery and an
application's usable library replacement are distinct obligations to review.
