# Scriptfall roadmap

## Current scope

Scriptfall supports nine classes, four shared active/passive skill slots, ranked
skills, attributes, Talents, exact-item build presets and character-local storage.
The level cap is 40, normal dungeon tiers end at 10, Trials at 15 and Paragon at 20.
Manual controls and Python strategies share the same simulation and save authority.
The game has a 1280×720 HUD with a separate pixel-art scene and one Character
workspace for equipment, stats and growth.

The supported application build target is macOS Apple Silicon. Artwork, audio and
balance remain areas for further development. The [current guides](docs/README.md)
describe implemented behavior; this roadmap does not serve as an acceptance receipt.

## Priorities

1. Evaluate first-hour manual play across all classes: target selection, resource
   feedback, skill learning, town transactions and the transition into scripting.
2. Improve long-session readability, native keyboard/IME and clipboard behavior,
   small-window usability and multi-monitor Programming Window placement.
3. Measure build diversity, passive-slot value, equipment/Set acquisition and
   endgame pacing using ordinary earned progression alongside controlled fixtures.
4. Profile callback and save/load latency while preserving script budgets,
   deterministic RNG, atomic ownership and recovery behavior.
5. Replace placeholder art/audio with consistent readable assets while preserving
   factual combat cues, reduced-flash support and optional audio.

Use the [manual checklist](CONTRIBUTING.md#manual-checks) and maintained
[validation tools](tools/README.md) for each source or packaged candidate. Record
its identity and distinguish automated checks from physical desktop interaction
and human gameplay assessment. New content, Windows support, publication and
release versioning require their own implementation and validation scope.
