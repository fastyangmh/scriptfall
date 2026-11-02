# Retained native source review

Reviewer: Codex technical source-content review, 2026-11-02.
Scope: the exact component/recipe vector bound by `tools/native_source_review.json`,
used to reconstruct a new pygame wheel. This does not certify unrelated prebuilt
wheels or replace human gameplay acceptance.

Evidence: [complete reconstruction and extracted frozen smoke](https://github.com/fastyangmh/scriptfall/actions/runs/41391361708).
All 29 archives contain source files and retained upstream notices. pygame's LGPL
text is `docs/LGPL.txt`; its component notices are under `docs/licenses/`. The
full pinned Git material preserves build scripts and the applied Vorbis
`pr-89-part.patch`, omitted from the PyPI source distribution. Freetype's internal
patch material is retained as well. Both original and adapted orchestration
scripts are delivered; the adapter omits system cleanup, uses an isolated prefix,
excludes host Homebrew discovery and supplies GCEM from its pinned archive.

The review compared every native build recipe's version, URL and build options
with the kit pins, inspected the source/notice/patch inventory, and checked the
successful build's native link map. No runtime library links outside the isolated
prefix/system locations were accepted. The reconstructed wheel has exactly the
same 28 native dylib basenames as the locked wheel. FFTW and libsamplerate are
retained build inputs, not extra libraries copied into that wheel. SDL uses the
external built codec/font libraries; unsupported optional codecs are not silently
added. The full chain, pygame wheel, 51 public examples and rebuilt application
were exercised, followed by an extracted-install smoke test.

Review found missing GCEM notices in the application resources. The pinned
Apache license and NOTICE are now included and required whenever FluidSynth is
bundled. Their complete Git blob hashes are tested; notice inspection runs on the
actual rebuilt candidate before archive preparation.

The original collection remains pending for its original prebuilt candidate.
Only a copied kit can be approved for a new candidate, after its installed wheel
SHA-256 matches the reconstruction receipt and frozen-host acceptance matches
its exact source/bundle identity. Unknown or changed archive/recipe vectors fail.
The final archive workflow must pass before its checksums are accepted.

| Component | Version | Source files |
| --- | --- | --- |
| pygame-ce | 2.5.8 | 340 |
| pygame-ce-build-material | 2.5.8 | 341 |
| brotli | 1.2.0 | 118 |
| bzip2 | 1.0.8 | 15 |
| flac | 1.5.0 | 198 |
| fluidsynth | 2.5.7 | 190 |
| freetype | 2.14.3 | 513 |
| harfbuzz | 14.3.0 | 187 |
| libjpeg-turbo | 3.1.4.1 | 282 |
| libpng | 1.6.58 | 98 |
| fftw | 3.3.10 | 3091 |
| libsamplerate | 0.2.2 | 33 |
| tiff | 4.7.2 | 141 |
| libwebp | 1.6.0 | 236 |
| libxmp | 4.7.2 | 288 |
| mpg123 | 1.33.7 | 203 |
| libogg | 1.3.6 | 5 |
| libvorbis | 1.3.7 | 91 |
| opus | 1.6.1 | 403 |
| opusfile | 0.12 | 13 |
| portmidi | 2.0.7 | 43 |
| SDL2 | 2.32.10 | 1203 |
| SDL2_image | 2.8.12 | 251 |
| SDL2_mixer | 2.8.2 | 307 |
| SDL2_ttf | 2.24.0 | 776 |
| libsndfile | 1.2.2 | 208 |
| wavpack | 5.9.0 | 57 |
| zlib-ng | 2.3.3 | 175 |
| gcem | 012ae73c6d0a2cb09ffe86475f5c6fba3926e200 | 116 |
