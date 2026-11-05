# Scriptfall: v0.4 to v1.0

## Product target

Ship a complete offline programmable ARPG on macOS Apple Silicon: a player can
learn manual combat, develop one of nine classes, complete a finite journey,
transition into Python automation and continue experimenting with endgame builds.
Manual input and Python retain identical simulation authority. Preserve existing
characters and scripts. No accounts, telemetry, multiplayer or live service.

Current application version is 1.0.0rc4 (API 1.0, save schema 17). Source includes
nine classes, ten normal tiers, fifteen Abyss Trials, four dungeon themes (two
art families), class skill gems, a shared 5×5 board with adjacency supports,
Talents, Sets, economy, crafting, stash, presets and Paragon. These systems need integration and validation more than additional
classes or a higher level cap. A version number is not an acceptance receipt.

## Iterations and exit criteria

Iterations describe intended releases, not completed releases. Implemented work
and the remaining release gates are recorded in [candidate readiness](docs/V1_READINESS.md).

| Iteration | Player-facing outcome | Required work and acceptance |
| --- | --- | --- |
| 0.5 — A complete journey | Know what to do next and when the game is complete | Seven chapters over earned tier/Trial clears, town guidance, paused journal, ending and Python observation. Journey and onboarding implemented; test first-hour manual play for every class and improve Learn to Play where players stall. Verify historical saves, repeat clears, death, retreat, training and class isolation. |
| 0.6 — Encounter identity | Regions and fights require recognizably different decisions | Review existing themes, enemy roles, bosses, optional events and objectives before adding content. Prioritize distinct encounter composition, boss cues and optional-event decisions; add a third visual region only with a distinct encounter/boss design and full asset coverage. Every addition needs deterministic generation, reachable exits, legal manual/Python interaction, clear telegraphs and seeded regression cases. |
| 0.7 — Earned build progression | Every class can progress naturally with meaningful build choices | Run nine classes with at least three seeds through fresh progression; measure deaths, time to unlock, stuck runs, potion/Gold/material flow, Set acquisition and callback failures. Compare at least two viable policies per class. Fix repeatable blockers and dominant strategies with targeted changes; keep initialized fixtures separate from earned campaigns. Require successful save/reload and no unexplained timeout/deadline failures. |
| 0.8 — Comfortable play and programming | Long sessions remain readable and recoverable | First-hour onboarding, clear resource/skill failures, item comparison and management feedback. Validate keyboard-only use, rebinding, all window scales, CJK/IME, clipboard, editor unsaved changes and multi-monitor placement on macOS. Resolve clipped critical information and focus traps; preserve explicit pause and trusted-local-Python contracts. |
| 0.9 — Presentation and performance | A coherent, responsive release candidate | Review silhouettes, animation, ground loot, elite/boss telegraphs, audio hierarchy and reduced-flash behavior. Replace ambiguous placeholders with original/license-tracked assets. Profile crowded combat, callbacks, snapshot allocation and save/load; compare same-machine median/p95/p99 to 0.4. Any regression above 10% requires explanation or a fix; never hide it by raising script budgets. Run extended lifecycle soak and recovery checks. |
| RC3 — Skill gem builds | Arrange gems, learn why a support changes the next cast, and play with manual, automatic or scripted input | Convert all nine classes and existing saves. Verify footprints, legal links, shape variants, owned inventory, save/reload and preset rollback. Play a mixed pack and a boss with different layouts and check targeting, cost, range and cooldown on both manual and automatic casts. |
| RC4 — Class skill expansion | Nine level-10 active gems introduce annuli, relays, traps, minion-centered pulses and close-range bonuses | Verify acquisition, casts through the shared combat path, linked effects and existing save compatibility. |
| 1.0 RC → 1.0 | A reproducible installable game with preserved player data | Freeze features, finish mandatory acceptance below, fix release blockers, build exact macOS candidate, run frozen-host and human/native checks, verify dependency source/relink kit and checksums, then tag/publish the verified candidate. Release notes must list platform and known limitations. |

The 10% performance threshold is a proposed regression budget, not a measured
result. Record reference hardware, interpreter, scenario and raw distributions
before judging it. New content must earn its place through playtesting; do not
inflate tier counts, duplicate skills or extend grinding to imply completeness.

## Mandatory v1.0 acceptance

- A new manual player can create a character, understand resources and aiming,
  finish an objective, collect loot, exit, improve a build and continue a save.
  Record first-hour findings for all nine classes; automated input is not human
  usability evidence.
- Journey goals and the ending are reachable using earned progression. Review
  pacing and farming costs, not merely high-level fixture victories.
- Every new enemy/event/region has a gameplay purpose, readable cues, documented
  rules, assets and manual/Python parity. Existing content remains reachable.
- Run all collected tests once with no skips, plus documentation, Controls,
  packaged-example and runtime-example checks. Preserve failures and source
  identity. Do not relabel a passing retry as an explanation for a failure.
- Test migration/recovery with preserved scripts and separate old-save copies;
  verify transactional rollback, deletion handling and long-session save growth.
- Profile dense combat, script observation and save/load on fixed scenarios and
  hardware. Repeated callback budget failures, leaks, stalls and data loss block
  release. Record before/after numbers for optimizations.
- Build on supported CPython 3.13.2 / macOS arm64. Validate exact frozen bundle
  from a foreign directory and fresh user-data path; test Continue and upgrades.
- Test real keyboard input and rebinding, clipboard, audio and display scaling
  on the candidate. CJK/IME and multi-monitor placement are optional follow-up checks.
- Complete distribution notices, corresponding dependency sources, replacement
  and relinking exercise, archive validation and checksums for that exact build.
- No open critical/high-severity crash, save-loss, progression-blocking or
  inaccessible-critical-control defects. Record remaining lower-severity issues.

Use the maintained [tools](tools/README.md), [manual checks](CONTRIBUTING.md#manual-checks)
and [distribution instructions](LGPL_DISTRIBUTION.md). Store generated receipts
under ignored `build/validation/` and associate native evidence with the actual
source and candidate hashes. This roadmap records intent, not completed checks.

## Scope after 1.0

Windows support, multiplayer, online leaderboards, cloud saves, mod marketplaces,
additional classes and infinite progression are separate projects. None is
required to finish the offline macOS game. Revisit these after core playtesting
and a stable release establish what players need.
