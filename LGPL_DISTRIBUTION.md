# macOS LGPL source and rebuild delivery

Scriptfall 0.4.0 uses the MIT application source plus corresponding LGPL source
and rebuild route. Distribute these three artifacts together:

- `Scriptfall-macOS-0.4.0.zip`
- `Scriptfall-0.4.0-source.zip`
- `Scriptfall-LGPL-Source-0.4.0.tar.gz`

The separate kit contains actual pygame-ce 2.5.8, FluidSynth 2.5.7,
mpg123 1.33.7 and libsndfile 1.2.2 source, required pinned GCEM source,
complete tagged pygame build material, exact hashes and verbatim licenses.
The kit SOURCE_MANIFEST.json records current archive hashes. The full pygame
tag archive was freshly assembled from the same upstream commit; its container
hash differs from the historical v0.1 archive.
Dependency versions are unchanged from the v0.3 release and v0.4 Phase 4. No Scriptfall modifications to these libraries are shipped. PyInstaller adjusts
load paths/signatures. See `docs/compliance/v0.1.0/v010-lgpl-source-manifest.md` and RELINKING.md.

The isolated replacement smoke rebuilt Scriptfall through its existing macOS
builder with a marked libsndfile built from included source. Native frozen launch
verified the marker and decoded PCM through that library. Optional codecs were
disabled only in that test; the stable bundle retains its original libraries.
Evidence is `docs/compliance/v0.1.0/v010-lgpl-rebuild-smoke.json`. No exhaustive replacement matrix
or graphical replacement subsystem is required by this release strategy.

MIT application source, locked dependencies, hooks, build scripts and assets are
provided in the source archive. Public hosting/tagging remains the owner's next
publication action; local assets alone are not evidence of public availability.
This record describes engineering evidence and makes no legal clearance claim.
