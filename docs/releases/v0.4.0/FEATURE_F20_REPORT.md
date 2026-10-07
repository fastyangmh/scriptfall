# F20 — Equipment Base and Drop Variety

> Historical baseline record. Counts, outcomes and task-scope statements describe
> this report’s original run. Use [the current index](../../README.md) for present rules;
> prior results do not establish current native or gameplay acceptance.

F20 adds exactly six class-neutral ordinary bases through the existing item
catalog and generation pipeline. No old base stats, slots, rarities, currencies,
materials, class rules, power triggers, Sets or version numbers changed. Git and
release operations remain manual; no candidate was rebuilt. Original saves,
backups, settings and player scripts were not used as writable fixtures.
Historical F7 attribution remains **E — unresolved**.

## Discovered architecture

Verified starting collection: **3,836 tests**; nine classes, nine equipment slots,
20 bases, four rarities, 50 affixes, 33 Legendary powers, nine four-piece Sets,
schema **16**, API **1.0**, application **0.4.0**. Maintained coverage is 47
headless flows, 51 examples and 23 save layouts. The tool guide's obsolete
43-flow/five-Set count is corrected to 47/nine.

Bases contain stable ID/name/type/slot, required level and immutable base
modifiers. All old and new bases support integer item levels >=1 with no
base-specific upper bound; base stats do not scale with item level. Affixes have
level-based tiers and type-based eligibility, with no duplicate families.
Legendary eligibility is type/class/level based. Sets use fixed piece-to-existing-
ordinary-base mappings; there is no separate dedicated Set base catalog.
Generic instance IDs/rolls/level/rarity/enhancement/protection/power/Set fields
are shared by carried inventory, equipment and the character stash.

See the complete [26-base catalog](../../gameplay/EQUIPMENT_BASES.md), including
all unchanged old definitions, selection order and the existing service/API
contracts. Generated API references were regenerated and remain byte-identical:
immutable ItemView already exposes factual base identity and statistics.

## Exact additions and power budget

| New ID / name | Existing slot | Base profile at +0 | Exchange against reference |
| --- | --- | --- | --- |
| balanced_sword / Balanced Sword | weapon (sword) | attack power 6; speed +3% | Iron Sword: -2 power, +3% cadence |
| warding_focus / Warding Focus | offhand (focus) | intelligence 2; armor 4 | Arcane Focus: -2 intelligence, +4 armor |
| padded_chest / Padded Chest | chest | armor 6; health 10 | Plate Chest: -6 armor, +10 health |
| duelist_gloves / Duelist Gloves | gloves | speed +1.5%; attack power 1 | Leather Gloves: -1.5% cadence, +1 power |
| guard_ring / Guard Ring | either ring | health 2; armor 2 | Copper Ring: -3 health, +2 armor |
| flow_amulet / Flow Amulet | amulet | resource capacity 2; regeneration 0.2/s | Silver Amulet: -3 capacity, +0.2/s regeneration |

Six slots span offense, offhand/armor durability and accessory resource choices.
Budgets use halves of existing profiles and small existing-stat exchanges:
3% is the old glove cadence magnitude; 4 armor is half a shield; 10 health is
two old ring profiles. Guard Ring uses half a gauntlet's armor; Flow Amulet needs
15 uncapped seconds to recover its lost capacity. No reference gets a free extra
stat, and each disadvantage remains at +5. All four rarities use the ordinary
pools, +5 cap, 10% base-stat enhancement steps, eight-decimal rounding and current
character stat caps. This is a bounded budget convention, not an equipment score
or a proof of global balance.

## Drop integration and deterministic RNG

Each of the six reference bases shares its existing weight-1 interval with its
same-type new variant: 0.5 each, adjacent in the existing order. Total weight
remains 20; all old type/slot boundaries are unchanged. Each new variant has
2.5% ordinary base selection before Legendary fallback/Set replacement. All
normal/elite/boss/chest profiles inherit the canonical table. Drop chances,
rarity weights, scheduled rolls and non-equipment rules remain unchanged.

The equipment stream chooses drop chance, base (which determines slot), rarity,
level, affix count/families/values, UUID and power; Legendary ineligible-base
fallback uses that same stream. Pairing same-type variants preserves eligibility,
affix RNG consumption and fallback boundaries. Tests compare 500 scheduled
rolls for each of nine classes at levels 1/20/67: **13,500 paired rolls** preserve
exact RNG state after every roll, drop decisions, type, rarity, level, UUID,
affixes, powers and Set membership. Ordinary base identity/modifiers can differ.

Sets retain all fixed pieces and category weights. Classification uses its
existing detached UUID-derived stream; preserved UUIDs keep fixed-schedule Set
results exact. New bases are not Set pieces. The four newer classes still convert
natural Legendary rolls to Rare under their existing no-drop-roster rule;
dedicated-power eligibility and controlled F11 behavior remain unchanged.
Gold/materials use independent monster-keyed streams; Potions are fixed merchant
supply rather than a random drop table. Combat, map/population/objective and AI
streams remain separate. Equipping different gear can naturally change later
combat and therefore an actual campaign's death/drop schedule.

An initial equal-weight 26-base expansion changed type intervals and later
unrelated equipment draws: 719 versus 692 drops, with 27 extra realized drops
in the fixed sample despite unchanged probabilities. It also broke two seeded
legacy fixtures. This measured approach was replaced by interval splitting,
without adding draws or redesigning RNG. Initial evidence is retained; it is not
the final distribution.

## Final bounded natural-generation sample

36 generated maps: tiers 1/4/10 × four themes (Ashen Catacombs, Infernal Crypt,
Winding Ossuary, Ember Halls) × seeds 7/42/123. Ordinary death callbacks and chest
rolls are invoked directly; this samples natural layout/drop tables, not played
progression. **1,056 scheduled attempts; 692 equipment drops**, exactly matching
the old-table total, slots, rarities, powers and Set counts.

| New base | Tier 1 | Tier 4 | Tier 10 | Total |
| --- | ---: | ---: | ---: | ---: |
| balanced_sword | 6 | 9 | 1 | 16 |
| warding_focus | 11 | 3 | 2 | 16 |
| padded_chest | 7 | 3 | 2 | 12 |
| duelist_gloves | 0 | 3 | 4 | 7 |
| guard_ring | 3 | 6 | 11 | 20 |
| flow_amulet | 3 | 2 | 0 | 5 |

New/old: **76/616** (10.98% new, including all equipment categories).
Rarities: Common **285**, Magic **199**, Rare **152**, Legendary **56**.
Legendary powers **56**; Set drops **30**, included in Rare.
Slots: weapon **179**, offhand **67**, helmet **115**, chest **96**, gloves **53**,
boots **101**, ring base **58**, amulet **23** (rings can equip in either slot).
Item levels span 1–4, 18–22 and 48–52 in the respective tiers. The authoritative
receipt records frequencies for every old/new ID and each map. All six appear;
zero early Duelist Gloves/high Flow Amulet counts are bounded-sample absences,
not eligibility restrictions. Direct generation covers every new base at levels
1/20/67 and every rarity. No repeated tuning to equalize frequencies.

## Controlled base/build comparisons

48 old/new pairs (96 arms), each exactly replayed: Warrior, Ranger, Mage and
Knight × six bases × +0/+5. Fixed level-20 characters, item-level-20 Rare gear,
identical seed/affixes within each same-type pair, rank-one policies, no attribute
or Paragon investment, and otherwise empty equipment isolate the compared base.
Ten-second immortal-dummy fixtures use basic attacks for melee/ranged/Knight and
Fireball every 0.5s for Mage. They record all effective stats, training damage,
resource start/end, a canonical 20-power physical incoming hit, economy and +5
results. These are initialized factual samples, not DPS equality requirements.

Examples at +0 (old → new):

- Warrior Iron Sword → Balanced Sword: damage **1030 → 1039.5**, with attack
  power **-2**, cadence **+0.03**. Mage fixed Fireball schedule instead records
  **1410 → 1370**; cadence does not increase that fixed cast schedule.
- Ranger Leather Gloves → Duelist Gloves: damage **1156.25 → 1111.25**;
  Knight records **696 → 712**. Attack power rises while cadence falls; tick
  boundaries and crit sequences affect this short sample.
- Mage Arcane Focus → Warding Focus: intelligence **-2**, attack power **-1**,
  armor **+4**; damage **705 → 695**, incoming physical hit **20 → 19.23**.
- Warrior Plate Chest → Padded Chest: health **+10**, armor **-6**; incoming hit
  **14.18 → 14.81**. Copper Ring → Guard Ring: health **-3**, armor **+2**;
  incoming hit **15.50 → 15.27**.
- Mage Silver Amulet → Flow Amulet: capacity **-3**, regeneration **+0.2/s**;
  final Mana **188 → 188.5** from each arm's half-capacity start. Warrior reaches
  the lower new capacity (**100 → 97**) instead. Capped and uncapped time matter.

At +5, exchanged base values multiply by 1.5: sword -3 power/+4.5% speed,
focus -3 intelligence/+6 armor, chest -9 armor/+15 health, gloves -2.25%
speed/+1.5 power, ring -4.5 health/+3 armor, amulet -4.5 capacity/+0.3/s.
No global best-item or build-quality inference follows from these fixtures.

## Services, F13, economy and presentation

New bases pass pickup, equip/unequip, stash deposit/withdraw, protected enhancement,
affix reroll, single protected sale/salvage rejection and explicit bulk operations.
Enhancement failure restores inventory position, Gold and materials; +5 rejects
further enhancement. Reroll changes only the selected affix and keeps base,
enhancement and protection. Bulk previews retain names, rarity, enhancement and
power/Set warnings. Existing ownership/location and deterministic merchant IDs
remain authoritative. The merchant has three fixed equipment offers; Forge
modifies owned items. Neither has a rotating pool requiring new-base insertion.

F13 checks each rarity's hide/show and Auto-Loot rules. Pickup does not equip,
protect, stash, sell or salvage. No base-specific filter was added. Existing
sort/name search, rarity, item level and slot filters work, including ring_2.
Tooltips retain base names and separated base/affix/total columns, and now show
slot and explicit base enhancement. Headless rendering checks cover every new
base. Existing comparison presents positive and negative final-stat deltas.

Sale/salvage depend on rarity/level rather than the new profile. Every compared
Rare level-20 item sells for **160 Gold**, salvages to **2 scrap/1 arcane dust**,
and has enhancement costs **120/240/360/480/600 Gold**, totaling **1,800 Gold**,
**30 scrap/3 dust**, identical to its reference. No surcharge or discount.
The item-value validator covers **104 base/rarity categories**, level-40/67
roll-distribution parity, **312 ordinary pairs**, all **108 Set pairs** and existing
enhancement traces. Merchant fixed prices and generation remain unchanged.

Five-repeat sequential timings, archived HEAD → F20 median milliseconds:

| Operation | HEAD | F20 |
| --- | ---: | ---: |
| 1,000 Rare generations | 27.237 | 27.562 |
| 1,000 generated views | 36.559 | 36.933 |
| 1,000 tooltip fact/label sets | 1.165 | 1.288 |
| 1,000 comparisons, warm cache | 0.566 | 0.531 |
| Sort/filter 1,000 views | 0.278 | 0.350 |
| Three fixed merchant generations | 0.032 | 0.033 |

The first comparison pass costs ~19–20ms (cold cache), retained in maxima.
These bounded timings show small absolute differences, not statistical performance
certification. No per-frame scanning, long-lived owned-item index or ownership
memory model change was added; existing caches and inventory limits remain.

## Persistence and exact validation

Schema **16** and API **1.0** remain unchanged. Four fresh-process save fixtures
cover all six bases at all four rarities, protected/+1, across inventory/stash/
equipment with exact field and location restoration. Four disposable saves made
by actual archived HEAD contain all **80 old base/rarity items**, protected/+3,
and reload with exact logical snapshots under F20. Maintained 23 layouts also pass.
No old item is migrated to a new base or rerolled.

Final full command:

```text
.venv/bin/python -m tools.run_tests --workers 4 --timings build/validation/batch-f20/full-final/full.xml --output build/validation/batch-f20/full-protection-final
```

**4,030 passed**, zero failures/errors/skips, four zero worker exits, every
collected test executed once, **56.90s**. Collection grows by **194**: 140 focused
F20 cases plus 54 existing catalog parametrizations. No production changes follow
this run. The preceding full suite also passed 4,030 cases in 63.18s; final
review added direct protected-enhancement and bulk-name/warning assertions,
then reran the complete suite without changing production code. Focused final F20 suite: **140 passed**; corrected earlier broad item
focus: **815 passed** before the 27 interval-preservation cases were added.

All **18** maintained validators run in a disposable working directory with isolated
user databases and retained outputs. Final results cover **47 headless flows**
(25 campaigns/3 mobility/10 natural economy/9 Set economy), **51 examples**,
**23 save layouts**, generated API/docs/controls/example synchronization,
50-affix/33-power catalog audit, 15 strategy fixtures, six build fixtures,
130 skill entries × ten ranks, economy/enhancement validation, item-value
categories and F11/F12 replays. Final **63 historical combat dictionaries**
(15 strategy/12 F11/36 F12) match actual archived HEAD exactly. **36 archived
maps** match topology/population/objects and Gold/material receipts exactly.

Retained failures and corrected retries under `build/validation/batch-f20/`:

- Initial F20 focus: **34 failed/73 passed**. Same-seed fixtures produced duplicate
  UUIDs; enhancement fixtures lacked Gold for all five steps. Corrected broad
  retry: **5 failed/804 passed** (four ring comparisons selected empty ring_2,
  and one equal-weight-table base fingerprint changed). Explicit ring_1 fixes
  yielded **159 passed**, later tooltip expansion **165 passed**, broad **815**.
- Initial maintained Set/economy command failed its post-death four-piece assertion.
  Diagnostic records show the general bot re-equipped benchmark helmet/gloves
  during the fixed Set phase. Natural collection stays unchanged; the disposable
  controller omits its equipment-selection step only after save/reload, keeping
  the initialized Set input fixed. All original threshold assertions remain.
  Corrected retry and final nine flows pass.
- Initial complete suite: **4,001 passed/2 failed** out of 4,003, no skips/errors.
  The equal-weight expansion lost a seeded Rare-weapon pickup and killed the
  seed-123 Assassin Infernal campaign. Both pass after preserving type intervals;
  targeted correction **167 passed**. The original seed/rarity/completion
  assertions remain intact; no fixture was changed to hide these failures.
- Initial equal-table sample/performance receipts are retained separately from
  authoritative `measurements-interval.json`. No assertions were weakened, skips
  added, runtime budgets widened or unrelated goldens rewritten.

Evidence: `full-protection-final/summary.json`, `maintained-final/summary.json` and its
`receipts/`, `measurements-interval.json`, `performance-baseline.json`,
`performance-current.json`, `historical-baseline.json`, `historical-final.json`,
`map-drop-comparison.json`, old-save receipts and every focus/initial/retry log.
Read-only baseline source came from `git archive HEAD` in `/tmp`; no Git index,
branch or release operation was performed.

## Native/frozen status and limits

**Native/frozen acceptance remains pending.** The unchanged display blocker was
not reprobed. Prior integration candidates do not contain F20 and were not rebuilt.
Headless checks cannot establish human item readability or satisfying loot variety.
Sampling does not establish overall balance, natural played progression or equal
base frequencies. Existing type sprites are reused.

One focused desktop checklist: inspect all six names, separated base/affix/total
stats, slot/+enhancement and Legendary details; compare each base with its listed
reference; sort/filter/search including both rings; pick up, equip/unequip and
stash each; preview and perform enhancement while checking each tradeoff. Check
natural loot variety and text readability in ordinary play. Stop after F20.
