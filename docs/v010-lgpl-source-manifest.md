# Corresponding source manifest — Scriptfall 0.1.0

Actual bundle paths are relative to `Scriptfall.app/Contents/Frameworks/`.

| Component | Version | License | Packaged path | Scriptfall modifications |
| --- | --- | --- | --- | --- |
| pygame-ce | 2.5.8 | LGPL 2.1 (declared package license; source headers preserve historical version-2-or-later grants) | `pygame/*.so` | No Scriptfall modifications. |
| FluidSynth | 2.5.7 | LGPL-2.1-or-later | `pygame/__dot__dylibs/libfluidsynth.3.5.6.dylib` | No Scriptfall modifications. |
| mpg123 | 1.33.7 | LGPL 2.1 with source exceptions | `pygame/__dot__dylibs/libmpg123.0.dylib` | No Scriptfall modifications. |
| libsndfile | 1.2.2 | LGPL-2.1-or-later | `pygame/__dot__dylibs/libsndfile.1.0.37.dylib` | No Scriptfall modifications. |

PyInstaller changes Mach-O load paths and ad-hoc signatures during packaging; no library source changes are shipped. The marked replacement is isolated test output, excluded from the stable binary.

FluidSynth and libsndfile runtime version functions and mpg123 binary string match the exact pygame 2.5.8 native recipes. All three native archives match the recipes’ SHA-512 digests. Full pygame tagged checkout includes the exact recipes omitted from upstream export archives. GCEM is FluidSynth’s pinned required build submodule (Apache 2.0); optional manual test data is not needed to build the library. No Scriptfall modifications.

| Source archive under `sources/` | Upstream | SHA-256 |
| --- | --- | --- |
| `fluidsynth-2.5.7.tar.gz` | https://github.com/FluidSynth/fluidsynth/archive/v2.5.7.tar.gz | `ce27840221ab00dd59bf27e85ecbba480c6c2a7c9fbec4243658f68f59c07f4a` |
| `gcem-012ae73c6d0a2cb09ffe86475f5c6fba3926e200.tar.gz` | https://github.com/kthohr/gcem/tree/012ae73c6d0a2cb09ffe86475f5c6fba3926e200 | `34ab0ee87a9eb26d3087fa9b49c2572ea8ee03db0c9705b83648301a3a3fc172` |
| `libsndfile-1.2.2.tar.xz` | https://github.com/libsndfile/libsndfile/releases/download/1.2.2/libsndfile-1.2.2.tar.xz | `3799ca9924d3125038880367bf1468e53a1b7e3686a934f098b7e1d286cdb80e` |
| `mpg123-1.33.7.tar.bz2` | https://www.mpg123.de/download/mpg123-1.33.7.tar.bz2 | `31d0e35a4ca567ec9b5ebda6c3062bb4435d6d3eacd6ef0d95cadd7854dc03ee` |
| `pygame-ce-2.5.8-full-tag.tar.gz` | https://github.com/pygame-community/pygame-ce/tree/2.5.8 (commit c8200a9eaa530f884a0a4c3384cefc48006e58be; complete checkout without .git) | `d973273913d4a643be666a6d28e5c57bb82a490556e7e11680bea31af2919fe7` |
| `pygame-ce-2.5.8.tar.gz` | https://codeload.github.com/pygame-community/pygame-ce/tar.gz/refs/tags/2.5.8 | `a0c26ad6fca9146a9541a2b34bcb498a93c642eeea6df2349b668cb67975298c` |

Every included source archive is unmodified. Original licenses, headers and build files remain inside the archives. `licenses/` also contains verbatim distributed LGPL notices. The full pygame checkout is a local tar of the exact upstream tag, not current main. Native recipes are provenance/build references; the macOS CI cleanup script removes system files and should be reviewed rather than executed on a personal host.
