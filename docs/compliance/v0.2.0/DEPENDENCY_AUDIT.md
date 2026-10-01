# v0.2.0 dependency and compliance regression audit

The locked dependencies and tracked license resources are unchanged between
v0.1.0 and the frozen RC1 commit, and remain unchanged for stable. The authoritative
application version is the only application-source change.

| Component | v0.1 / RC1 / stable | Verification |
| --- | --- | --- |
| pygame-ce | 2.5.8 | Installed metadata and bundled inventory |
| FluidSynth | 2.5.7 | Stable library runtime version function |
| mpg123 | 1.33.7 | Stable binary version marker and pinned recipe |
| libsndfile | 1.2.2 | Stable library runtime version function |
| SQLAlchemy | 2.1.1 | Locked environment and bundled inventory |
| platformdirs | 4.12.0 | Locked environment and bundled inventory |
| typing_extensions | 4.16.0 | Locked environment and bundled inventory |
| PyInstaller (build tool) | 6.22.3 | Locked environment and bundled inventory |
| CPython | 3.13.2 | Build metadata |

All 27 stable pygame native libraries are byte-identical to the retained unpacked
RC1 package. Existing dependency notices, source provenance and the validated
replacement/rebuild route remain applicable. No complete legal review was repeated.

The stable app includes MIT LICENSE, credits, third-party notices, pygame-ce
copyright/LGPL text, native dependency notices, CPython license and Python native
dependency notices, LGPL distribution documentation and rebuild instructions.

The stable LGPL source kit was assembled using unchanged upstream versions:
FluidSynth 2.5.7, mpg123 1.33.7, libsndfile 1.2.2, pygame-ce 2.5.8 and pinned GCEM.
Each upstream source archive matches the historical SHA-256 recorded in
[the original manifest](../v0.1.0/v010-lgpl-source-manifest.md).
The full pygame tag archive was freshly assembled from commit
c8200a9eaa530f884a0a4c3384cefc48006e58be, including tagged build recipes.
Its tar container hash differs from the historical archive; the kit
SOURCE_MANIFEST.json records the current hash and exact commit. The kit includes
licenses, sources and rebuild documentation. No library source was modified.

The v0.1 replacement smoke is retained as historical engineering evidence;
it was not represented as a new stable replacement test.
