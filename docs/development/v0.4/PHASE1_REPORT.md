# Scriptfall 0.4.0.dev0 — Phase 1 progression expansion

## Baseline and scope

Started on 2026-10-01 from clean HEAD `2f54ec51cbc7d90b967b0469735d4c7c8f782b64`.
The annotated `v0.3.0` tag object is `0aeac884bebc038b559bfbaafdfc6f1a5ff5d9ef`;
its peeled commit equals HEAD. The initial unpeeled lookup was corrected before
implementation; there is no baseline inconsistency. Stable release records remain
frozen. No commits, tags, pushes, publication, resets, cleanup or user-change disposal
were performed. The authoritative version is `src/scriptfall/version.py`.

| Rule | Stable baseline | Phase 1 |
| --- | --- | --- |
| Application version | 0.3.0 | 0.4.0.dev0 |
| Character cap | 20 | 40 |
| Normal dungeon tiers | 1–7 | 1–10 |
| Normal monster/item maxima | 36 / 37 | 51 / 52 |
| Overall monster/item maxima, including Trials | 56 / 57 | 56 / 57 |
| Advanced affix tiers | 3, minimum item levels 10/20/30 | 4, adds minimum 40 for eight definitions |
| Save schema | 9 | 10 (SQLite checks require migration) |
| API / classes / shared slots / skill ranks / enhancement | 1.0 / 5 / 4 / 5 / +5 | unchanged |
| Trials / themes / bosses / monster definitions | 10 / 2 / existing catalog | unchanged |

`uv.lock` is unchanged, SHA-256
`ba5b38d896bf350d01b66f96726d8cbf84273b94240d5418281c6f5931d20a2e`.
The locked macOS arm64 environment uses Python 3.13.2, SQLite 3.47.1, pygame-ce
2.5.8, SQLAlchemy 2.1.1, platformdirs 4.12.0, pytest 9.1.1 and PyInstaller 6.22.3.
Only editable Scriptfall metadata was rebuilt locally to reflect 0.4.0.dev0;
dependency versions and lock inputs were not changed.

## Integration and progression

Centralized `Progression` retains `100 + 40 × (level−1)` XP thresholds, multi-level
rewards and additive class growth; only the cap extends. Max-level XP remains zero
with overflow discarded. Level-up retains absolute current HP/resource amounts,
with ordinary maximum clamping. Equipment/effects remain independent inputs to
derived stats. No UI/script final-stat mutation or alternate progression engine
was introduced. The shared difficulty definitions append tiers 8–10; the existing
population, scaling and loot paths handle them. The HUD shows the cap and MAX;
immutable API snapshots reflect the same progression and unlocked tiers.

| Level | Cumulative XP | Next-level threshold | Earned skill points | Four free starters maxed: cost / left | Four nonstarters maxed: cost / left |
| --- | ---: | ---: | ---: | --- | --- |
| 20 (old maximum) | 8,740 | 860 (formerly capped) | 40 | 16 / 24 | 20 / 20 |
| 30 | 19,140 | 1,260 | 60 | 16 / 44 | 20 / 40 |
| 40 | 33,540 | 0 (cap) | 80 | 16 / 64 | 20 / 60 |

Warrior/Ranger/Mage receive four free rank-one starter grants; Rogue/Martial Artist
receive six. Each has 12 nonstarter catalog entries. After the representative
starter/nonstarter loadouts, remaining points can learn all 12/8 remaining
nonstarters respectively at every listed level, and then rank alternatives.
Four arbitrary max-rank slots cost 16–20. The earned/spent invariant remains
`unspent + sum(rank − free starter rank) = 2 × level`, including reload/respec.

At level 40 Warrior/Ranger/Mage can maximize their complete 16-skill catalogs for
76 points and have four unspendable points; Rogue/Martial Artist need 84 to maximize
18 skills. This finite-catalog saturation is explicitly accepted as a provisional
balance limitation. The class-neutral existing formula preserves earned allocations;
changing it or adding ranks/content merely to consume surplus is not justified
for this bounded phase. Equipped-slot choices remain limited to four.

Linear class growth from 20 to 40 raises unmodified HP/attack power by approximately
66–80%, without new multiplicative growth. Existing growth is retained; no natural
level-1→40 playtest evidence justifies retuning it yet. The complete class-growth
and source-range tables are in [progression rules](../../gameplay/PROGRESSION.md).

| New normal tier | Access level | Ordinary monsters | Elite/boss/chest source | Ordinary item levels | Elite/boss/chest item levels | Health multiplier | Damage multiplier | XP multiplier before rounding |
| --- | ---: | --- | ---: | --- | --- | --- | --- | --- |
| 8 | 25 | 39–41 | 41 | 38–42 | 40–42 | 4.50–4.64 | 2.89–2.96 | 9.84–10.25 |
| 9 | 30 | 44–46 | 46 | 43–47 | 45–47 | 4.97–5.11 | 3.145–3.215 | 11.66–12.10 |
| 10 | 35 | 49–51 | 51 | 48–52 | 50–52 | 5.44–5.58 | 3.40–3.47 | 13.63–14.10 |

Ordinary XP rewards at tiers 8/9/10 are 197–205 / 233–242 / 273–282;
elites award 615 / 726 / 846 and both bosses award 2,050 / 2,420 / 2,820.
Elites use existing two-modifier selection and triple XP. Bosses use their original
base stats/XP with the upper-endpoint multiplier. Extra elite chance stays at 80%,
with existing guaranteed rooms. Themes, bosses and encounter counts are unchanged
for equivalent seeds/configurations. Any unlocked normal tier is selectable.
Python entry still validates ordinary access and proximity.

All monster, elite, boss and chest sources use source-level ±1 for item level.
Normal sources now reach 51/52; unchanged ten Trials already reach 56/57. Merchant
stock remains item level 1; original developer training loot remains 1–12, while
the permanent town dummy has no rewards. Crafting inherits owned-item level.
Base required character level remains separate (current bases require level 1).
Tier-7 completion and level-20 Trial unlock/history semantics remain unchanged.

Eight advanced affixes add tier 4 at item level 40, preserving IDs and old ranges:
mighty, nimble, learned, reinforced, of_endurance, of_discipline, of_celerity,
of_guarding. The new range is 4× rank-one versus tier 3's 3×. No new affix catalog,
Sets, powers, currencies, potion types or enhancement steps were introduced.

## Economy and compatibility

Existing integer prices/costs and bounded transaction rules are retained. At
source level 51, ordinary/elite/boss Gold ranges are 51–153 / 102–306 / 153–459.
At item levels 42/47/52/57, Rare sales are 336/376/416/456 Gold and complete +5
costs are 4,050/4,500/4,950/5,400, with 30 Scrap + 3 Dust. Legendary sales are
672/752/832/912; enhancement totals are 5,400/6,000/6,600/7,200. Reroll cost remains
2×(1+reroll_count) Scrap and (1+reroll_count) Dust for Rare/Legendary, with no item-level
multiplier. Legendary services and salvage yields are unchanged. Potions cost 15
and heal 30% maximum HP, remaining useful at higher levels. No numeric overflow,
zero-cost step or new Merchant arbitrage was found; enhancement funding/pacing
remain provisional. Existing high-level formulas already supported Trial-level gear.

Initialized level-40 clears generated 2,964–3,087 Gold in tier 8, 3,281–3,419 in
tier 9 and 3,845 in tier 10 across five class fixtures. Their existing build
controllers collect equipment rather than currency, so actual Gold picked up
was zero: these are available drop totals, not wallet income or human funding
measurements. Observed generated item levels were within 38–42 / 43–47 / 49–52;
the configured tier-10 lower bound is 48, which this seed did not roll. Separate
five-class service fixtures used declared 10,000 Gold / 100 Scrap / 20 Dust and
completed level-52 Rare +0→+5 for 4,950 Gold, sold it for 416, bought/used a 15-Gold
Potion and preserved 5,451 Gold, points, consumables and tier-10 level-40 history
across reload. No natural enhancement-funding rate is inferred from those grants.

Schema 9 could not represent new character/run levels or normal tiers because of
SQLite CHECK constraints. Schema 10 replaces only those constrained columns within
the existing migration transaction, preserving every named value and foreign key;
SQLite 3.35+ is required. Historical migrations 1–9 are unchanged. Existing backup,
validation, ownership reconstruction and recovery remain authoritative.

A copied real schema-9 repository save migrated with all named rows unchanged
except the normal last-played timestamp: four characters, 13 items, 48 affixes,
13 equipment rows, 381 run-history records, 12 material balances and 20 settings.
The selected character remained level 20 / XP 0. The original SHA-256 remained
`2f1eb0c9288a846c3bed4ad78ee41940cdcb582d1db1341a27070ad97dec8d5e`.
No original save or custom script was modified. An injected error after the schema-10
DDL restored the exact original SQL dump and clean foreign-key checks.
Owned items are reconstructed from exact saved rolls/identity rather than regenerated.
No discarded XP is invented or automatic levels granted. Schema-10 saves cannot
be opened by v0.3; forward compatibility does not imply backward compatibility.

## Behavioral classification and validation

Intended differences: rewards can level characters beyond 20, including during
old normal/Trial campaigns; those gains affect later stats/skill points. New tiers
and new high-source-level affix rolls are available. New Trial drops and explicitly requested rerolls at item level
40+ qualify for the eight tier-4 affixes, although Trial definitions/source levels
remain unchanged. The schema number and HUD cap label also change.

Exact stable comparison passed for unchanged inputs against the peeled stable
commit: 1,440 generated items at item levels 1/10/20/30/37/39, 720 loot rolls,
42 seeded layouts across tiers 1–7 and both themes, 20 class/level stat snapshots,
and the first 19 XP thresholds. Item/loot RNG states also match exactly. No golden
combat or loot expectation was overwritten.

Old-cap invalid-input assertions intentionally moved from level 21 / capped XP
at 20 to level 41 / capped XP at 40. The advanced-affix assertion now includes
minimum item level 40; schema/version assertions follow the current development
version. One legacy migration test now compares every original field by name,
because replaced SQLite columns move in physical order. Meaningful old save
coverage is retained. Native tools now derive current schema facts instead of
hard-coding schema 9.

Focused validation passed **40/40 in 0.54 seconds** (39 new expansion cases plus
the strengthened historical migration check). Initial new tests failed four cases
on expected last-played timestamp changes, then four on a test-only equipment tuple
access mistake; both harness issues were corrected and original logs retained.
An overlapping focused baseline run was deliberately interrupted after 45 passes;
the first full-suite attempt was interrupted after **84 passes and one failure
in 67.82 seconds**, exposing the column-order assertion, then restarted after correction.
Neither interrupted run is counted as a complete pass.

The complete current pytest suite passed **1,425/1,425 in 1,833.75 seconds**
(30m 33.75s), with zero failures/skips/errors in the completed run. This retains
all 1,386 baseline cases and adds 39 focused expansion cases.

| Gate | Result |
| --- | --- |
| Current pytest suite | 1,425/1,425; 1,833.75s; no failures/skips/errors |
| 25 campaign flows | 25/25 plus two exact deterministic replays; 846.86s |
| Movement parity | 3/3; Python repeat and manual equality; 0.27s |
| Natural five-class economy/service flows | 10/10; 95.69s |
| Integrated Set scenarios | 5/5 plus exact Warrior replay; 97.10s; declared Set weight 100 |
| Total maintained headless flows | 43/43 |
| Build fixtures / ranked skills | 15/15 fixtures with exact repeats and resource/effect guards; 84 skills × five ranks; 5.43s |
| Maintained examples | 42/42 public-runtime executions; 15.38s |
| Docs / generated references / controls | Both canonical API copies, 42 syntax/API examples, 136 snippets, local links and generated controls pass; 4/4 focused documentation tests in 0.23s |
| Stable fixture comparison | 15 fixtures and 84 ranked-skill results/observations equal the stable tag exactly; 5.51s |
| Initialized high-level scenarios / services | 15/15 campaigns (five classes × tiers 8/9/10), plus 5/5 level-52 enhancement/sale/Potion/save/tier-10-history flows; 306.16s |
| Source macOS acceptance | 5/5 classes; initialized level 40, native tier-10 selection, cap/XP facts, four-slot ranked content, editor/focus and save/reload; 29.38s |
| Frozen macOS acceptance | 5/5 classes with the same checks from isolated foreign working directories; 29.76s |
| macOS development package | Built in 10.03s; strict deep ad-hoc signature verification passed; full version 0.4.0.dev0 |

Native launch initially failed inside the filesystem/process sandbox: Cocoa could
not access displays, and the source app reported “The video driver did not add any
displays.” Both source/frozen initial logs are retained. A desktop-access retry
passed all ten class runs under confirmed `com.apple.keylayout.ABC`, and the
original input source was restored successfully. These launch failures are not
the historical focus-timing observation and do not reclassify its cause. No new
scripting deadline failure or native focus assertion failure occurred. Source and
frozen HUD screenshots confirm native-selected Tier 10 and `Level 40/40 MAX`.

Development output is `dist/Scriptfall-macOS-0.4.0.dev0/Scriptfall.app`; its
`ScriptfallVersion` is 0.4.0.dev0. Apple's numeric bundle version is 0.4.0, as
required by the existing packaging scheme; no 0.4.0 stable release/RC/tag exists.
The current progression guide is included in the bundle and sidecar. No release
archives, corresponding-source release rebuild, push or publication were attempted.

Evidence is retained under ignored `build/validation/phase1/`, with maintained
runners' usual JSON under `build/validation/`.

## Limits and next scope

High-level scenarios use declared level-40 fixtures with ordinary production
simulation and level-37 benchmark gear. Service tests use declared funds/materials.
These do not prove natural level-1→40 pacing or human balance acceptance.
The 15 existing level-20 normal fixtures finish at level 28; five Trial-1 fixtures
finish at 28–29. Fresh three-run campaigns finish at level 15 for all five classes.
The rapid initialized-fixture gains should inform later XP/pacing review; no
post-20 XP retuning is claimed from these fixtures. Fresh three-run campaigns
use production tuning; integrated Set scenarios retain their
explicit accelerated Set-weight fixture. No scripting deadline was widened or disabled.

Dedicated human playtesting remains deferred. The 0.1-second wall-clock scripting
deadline remains sensitive to severe host CPU contention. The historical frozen
focus-timing assertion failed once and passed on an unchanged retry; its cause
has not been conclusively established as environment-only. These observations
remain accurately preserved, including any new failures/retries recorded here.

Phase 2 should separately scope monster variety and encounter-density feedback,
using these progression measurements to guide tuning. Additional Trials, new
powers/Sets/currencies, RC preparation, publication and cleanup were not begun.
