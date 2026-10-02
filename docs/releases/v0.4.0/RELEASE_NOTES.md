# Scriptfall v0.4.0 release notes

This prepares the local stable candidate; publication remains the owner’s decision.
Application version **0.4.0**,
save schema **11**, scripting API **1.0**. Intended release scope is macOS
Apple Silicon. No supported Windows package is provided.

## Changes since v0.3

- Character progression continues from level 20 through **40**. Normal tiers
  **8–10** unlock at levels 25, 30 and 35; tiers 1–7 retain their access rules.
  Five classes, four shared active/passive slots, skill rank 5 and enhancement
  +5 remain. Skill points remain two per level; some classes saturate their
  finite skill catalog before spending all level-40 points.
- **Crypt Mauler** appears in Catacombs from tier 2 with a fixed 1.2-second
  SLAM warning. **Ember Cantor** appears in Infernal from tier 3 with CHANT and
  temporary nonstacking HASTE for at most two ordinary allies. Seeded paired
  encounters retain introductory-room safety and bounded special composition.
- Normal tiers 8–10 and new **Abyss Trials 11–15** add at most three melee
  placements across eligible rooms, with at most four monsters per room.
  Trials require level 20, completed normal Tier 7, then sequential completion.
  Trial 15 is the finite cap. Default starting population is at most 28;
  Catacombs has at most six lifetime boss summons (34 total spawned).
- Normal monster/item levels reach **51/52**; Trials reach **66/67**. Eight
  existing advanced affixes gain tier 4 at item level 40, with no stronger tier
  above that level. Sets, Legendary powers, sale and salvage rules remain.
- Enhancement Gold prices now stop at definition-derived pricing ceilings:
  item level 1 for Common and 40 for Magic/Rare/Legendary and Sets. The rule
  applies to future enhancements of existing and new gear; stored item levels,
  rolls, +N and balances are preserved, with no historical refunds.
- Stabilization adds pending-save retries, pointer targeting and eligible-loot
  pickup fixes, dirty-script Save/Discard/Cancel exits, and clearer Potion,
  effective-skill, elemental-stat and death feedback.
- Python observes immutable visible SLAM circles and CHANT/HASTE effects through
  existing queries. Hazard views now include compatible duration/label fields.

See [progression rules](../../gameplay/PROGRESSION.md),
[monster counterplay](../../gameplay/MONSTERS.md),
[controls](../../controls/CONTROLS.md) and the [scripting guide](../../../SCRIPTING.md).

## Compatibility and distribution

Supported older saves migrate forward to schema 11, including stable v0.3
schema 9 and v0.4 schema 10/11. Migration preserves owned state and script bytes;
previously discarded capped XP is not reconstructed. Back up the external data
folder before updating. Characters resume in town; active dungeons do not resume.
Schema-11 saves cannot be opened by v0.3. Replacing the app retains external saves.

The macOS builder signs the app ad hoc; it does not perform Apple notarization.
Distribute the macOS ZIP together with the exact Scriptfall source ZIP and corresponding LGPL source
kit; local preparation does not establish public availability. Graphics/audio
remain placeholders. No key remapping or additional platform support is added.

## Validation disclosure and remaining limits

Current stabilization has automated source/domain coverage. Native macOS and
frozen-package acceptance for these changes remain pending: the 2026-10-02
preflight found no usable graphical display, and no new validation candidate was
built. See the [combined acceptance status](STABILIZATION_ACCEPTANCE.md) and
[C3 source validation](STABILIZATION_C3_REPORT.md). Earlier native/frozen results
apply to their recorded snapshots. Dedicated human playtesting of the complete
v0.4 feature set remains deferred; balance is provisional.

Earlier human testing of older versions retains its historical context. The
[release report](RELEASE_REPORT.md) preserves RC1 findings and earlier stable
preparation results; it does not certify the current stabilization snapshot.
Legal initialized high-end fixtures and accelerated service fixtures do not
establish natural level-1-to-40 pacing or long-term funding/Potion balance.
Historical and initial RC1 isolated scripting deadline failures have an unconfirmed cause;
a timeout stops automation until explicit reload/run while manual play remains
available. The runtime retains its 0.1-second/20,000-line budget. Short soak
results do not establish long-session memory behavior. Dense labels can overlap;
warning readability and other display/input configurations await human testing.
