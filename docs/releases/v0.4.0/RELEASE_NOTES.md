# Scriptfall v0.4.0 release notes

Current source: application **0.4.0**, save schema **16**, scripting API **1.0**.
The intended package scope is macOS Apple Silicon. No supported current Windows
package or public download is configured. These notes describe source content;
publication and owner native acceptance are separate from this review.

## Changes since v0.3

- Nine classes: Warrior, Ranger, Mage, Rogue, Martial Artist, Summoner, Knight,
  Barbarian and Assassin. After F19, the first three have nine actives/nine
  passives, Rogue/Martial Artist nine/eleven, and the later four five/four.
- Normal level 40, normal tiers 1–10 and sequential Abyss Trials 1–15. Trials
  require level 20 and completed normal Tier 7. Monster/item ceilings are 51/52
  in normal runs and 66/67 in Trials. Item levels above 40 do not unlock a fifth
  affix tier or raise fixed equipment-base stats.
- Skill ranks 1–10 share an 80-point cap budget and four active/passive slots.
  Attributes earn 39 points; six Talent Points fund two ordered paths per class.
  Per-character Paragon ends at 20 with four capped node types.
- Three build presets per character support attributes, ranks, slots and Talents,
  with optional exact owned equipment capture. Build-only application retains
  current equipment; full captured application transfers ownership atomically.
  Both preserve current Paragon and scripts.
- Character Stash: 60 equipment slots, alongside 30 carried slots. Sorting and
  filtering, item protection and confirmed bulk sale/salvage preserve item IDs.
- Four dungeon themes, three normal objective types, seeded optional events/
  encounters, tactical archetypes, ten Elite modifiers and warned boss attacks.
  Bounded extra density and six finite Trial Mutators vary existing encounters.
- Universal Evade, ground Loot Filter/Auto-Loot and persisted control remapping.
  Remapping validates conflicts; recovery/menu/programming shortcuts remain fixed.
- 26 equipment bases, 18 Sets/72 pieces and 33 catalog Legendary powers.
  **Acquisition limitation:** the four later classes' normal Legendary rolls still
  convert to Rare; their defined powers do not have a natural first-drop path.
- Guaranteed +5 base enhancement, affix rerolls and extracted-power library.
  Enhancement pricing ceilings are level 1 for Common and 40 for other current
  categories. Gold, rolls and old investments are retained without refunds.
- Programming Window/Example Browser, 51 packaged lessons, dirty-buffer guards,
  effective-skill/Potion/death feedback, save retry and input/ownership fixes.
  Art and synthesized audio remain placeholders.

See [progression](../../gameplay/PROGRESSION.md),
[monsters](../../gameplay/MONSTERS.md),
[class mechanics](../../gameplay/CLASS_MECHANICS.md), [Sets](../../gameplay/SETS.md),
[controls](../../controls/CONTROLS.md) and [scripting](../../../SCRIPTING.md).

## Compatibility and distribution

Supported schema-5–15 saves migrate forward to schema 16. Migration preserves
owned gear/builds, balances and scripts; old capped XP is not reconstructed.
Back up external data before upgrading. Loading starts in town; active dungeons,
combat transients and unsaved editor buffers are not resumed. Older applications
cannot open current schema-16 data. Replace the app while retaining external saves.

The macOS builder signs ad hoc and does not notarize. Engineering delivery uses
an application ZIP, matching Scriptfall source ZIP and corresponding LGPL kit;
see [source delivery](../../../LGPL_DISTRIBUTION.md) and
[rebuild instructions](../../../RELINKING.md). This review does not inspect a
macOS artifact or establish public availability or legal clearance.

## Open review findings and evidence limits

The [2026-10-07 repository review](../../reviews/2026-10-07/REPORT.md) reproduced
an accepted Summon Guard cast raising `KeyError` in presentation; 13 active IDs
lack effect mappings. It also records the Legendary acquisition gap, a
font-dependent Set tooltip overflow and retained callback-deadline failures.
These remain open; documentation cleanup does not fix production behavior.

That source run executed all 4,893 collected tests once: 4,879 passed, 14 failed,
zero skipped/errors. One separate sequential retry of the same 14 cases passed
12 and failed two (historical tag unavailable and tooltip width). Initial failures
remain authoritative observations; a passing retry does not identify their cause.

The [integration handoff](STABILIZATION_ACCEPTANCE.md) records owner desktop
candidate/receipt locations. Owner source/frozen observations remain UNTESTED;
older native results certify only their own baselines. The
[F27 report](FEATURE_F27_REPORT.md) contains prior natural 1→40 automated evidence
for all nine classes under two policies. Those expensive campaigns were not
rerun here; initialized build checks and automation do not prove human balance.
The [historical preparation report](RELEASE_REPORT.md) retains its original scope.
