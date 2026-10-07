# F27 Natural Progression and Loot Economy Validation

> Historical baseline record. Counts, outcomes and task-scope statements describe
> this report’s original run. Use [the current index](../../README.md) for present rules;
> prior results do not establish current native or gameplay acceptance.

2026-10-07 (Asia/Tokyo). **No production tuning justified by this bounded sample.** Nine fresh characters per policy reached level 40 through legal rewards, normal tiers and early Trials. This is deterministic automation, not human balance acceptance. Schema **16**, API **1.0**, application version unchanged. Original saves/settings/scripts/backups and Git/release state were not modified. Native/frozen acceptance stays pending; F7 remains **E — unresolved**; stop at F27.

## 1. Actual model, inspected in current code

- XP: cap 40; next level `100 + 40*(L-1)`, **33,540** cumulative XP. Rewards cross thresholds exactly once; level-40 character XP is zero and overflow/future rewards enter Paragon. Paragon unlocks at 40, cap 20; next point `10,000 + 2,000*P`, **580,000** total XP to cap; node cap 10. No XP injection or cap-transition mismatch observed.
- Skills: two points at creation, two per gained level, `2*L` earned. Four shared slots. Free starter ranks: four Warrior/Ranger/Mage; six Rogue/Martial Artist; two others. Paid learning costs one. Rank 2–10 costs **1/1/1/1/2/2/3/3/4**; rank 6–10 character gates **21/25/30/35/40**, plus skill unlock gate. Full catalogs cost **338** (Warrior/Ranger/Mage), **374** (Rogue/Martial Artist), **169** (others), versus 80 points at cap.
- Attributes: one per gained level, 39 at cap; each adds one attribute, primary attribute adds 0.5 Attack Power. Strength commonly adds HP/Armor; Dexterity adds class-specific critical chance/damage or attack speed; Intelligence adds resource/regen, with explicit per-class exceptions in `game/attributes.py`. Allocations preserve HP/resource amounts. Talent grants **20/24/28/32/36/40**, six total; path costs **1/1/2**, prerequisites require earlier tiers, enabling a capstone at 32 plus two first/second-tier points in the other path at 40.
- Normal tier unlock levels **1/4/8/12/16/18/20/25/30/35**; ordinary enemy bands **1–3/9–11/14–16/19–21/24–26/29–31/34–36/39–41/44–46/49–51**. Source upper endpoint for elites/boss/chests; gear ±1 (minimum 1), normal maximum 52. Extra elite chances **0/.15/.30/.45/.60/.70/.80/.80/.80/.80**. Enemy HP multiplier `1+.07*(M-1)+.12*(T-1)`; damage `1+.035*(M-1)+.08*(T-1)`; XP `round(base*(1+.1*(M-1))*(1+.15*(T-1))*elite_factor)`, elite factor 3; ordinary base XP 20, boss 200.
- Abyss eligibility: level ≥20 **and completed normal tier 7**; sequential Trials 1–15 reuse tier 7, add `2*N` source levels, HP +8%/Trial (+4% extra boss), damage +4%/Trial (+2% extra boss); maximum item level **67**. Higher Trials add existing elites/density. F23 chooses 0–3 mutators from an independent stream; reward bonus **5% per challenge point**, budget six. Potion mutator healing is 24%, otherwise 30%.
- Item level gates affix tiers, not base stats or character equipment eligibility; bases remain fixed. Advanced affix tiers reach their last boundary at 40. All 26 F20 bases are class-neutral; total ordinary base weight 20: six historical bases split 0.5/0.5 with their new variants, other bases weight 1. F11 powers exist in the catalog for later classes, but current `roll_loot` explicitly converts their Legendary rolls to Rare; F12/F26 Sets remain naturally available for all nine.
- Equipment chance/roll count: normal **35%/1**, elite **90%/1**, boss **100%/3**, chest **100%/2**. Common/Magic/Rare/Legendary weights: normal/chest **60/28/10/2**, elite **10/55/30/5**, boss **0/25/55/20**. Legendary selection filters class/type/level, rerolls an ineligible base, reserves Legendary rolls from Set conversion. Sets replace **4% of non-Legendary results** on an instance-ID/class SHA-256 stream; two class-specific identities × four equally eligible pieces. Ordinary/combat RNG streams are preserved.
- Gold: fresh zero; kills drop uniform 1–3 × monster level × (boss 3, elite 2, ordinary 1). Scrap per kill: boss 3, elite 2, ordinary 25% for one; Dust: boss/elite one, ordinary zero. Detached deterministic streams. Potions have **no ground acquisition**, start zero, Merchant price **15**, stack five, heal 30% max HP, cooldown 30s. Merchant Common level-1 Helmet/Ring/Staff each **30**.
- Sale Common/Magic/Rare/Legendary: **2/4/8/16 × item level**. Salvage Scrap/Dust/Essence: **1/0/0, 2/0/0, 2/1/0, 0/2/1**. Reroll has **no Gold cost**: `2*(1+rerolls)` Scrap, Rare/Legendary also `1+rerolls` Dust. Power replacement costs one Essence. Enhancement +0–5 scales only original base by `1+.1*N`; next step Gold `10*step*rarity_multiplier*(1+floor((pricing_level-1)/5))`, rarity multiplier 1–4; pricing level clamps to last base/category eligibility threshold. Scrap `2*step`, Dust `max(0,step-3)`; +0→5 costs **30 Scrap/3 Dust**. Rare high-level total ceiling **3,600 Gold**, Legendary **4,800**.

At the F27 review baseline, `docs/gameplay/PROGRESSION.md` had a stale introduction and XP-discard paragraph (five classes/schema 13/discard). Authoritative code established nine classes/schema 16/Paragon overflow. The integration update corrected that guide; this remains a historical documentation finding, not evidence for changing XP.

## 2. Reproducible policies and boundaries

Runner: `tools/f27_measurements.py`. Fresh `Application.open(new=True)` in a verified temporary directory, normal `Application.tick`, durable transactions and save/reopen checks. Actual creation provides zero Gold/Potions/materials and **empty equipment**; free starter ranks and two SP are the legal starter grants. No hidden enemy state, private combat hooks, grants, DB edits or modified loot RNG. Stable disposable character IDs fix the loot namespace. Default show-all/Auto-Loot off is preserved.

Primary seeds, fixed before observations: Assassin 27001, Barbarian 27002, Knight 27003, Summoner 27004, Warrior 27005, Ranger 27006, Mage 27007, Rogue 27008, Martial Artist 27009. Paired policies share seeds, navigation, weighted effective-stat upgrades, primary/Strength allocations (two primary then one Strength), Talent route, services and one-tier advancement after successful completion. Failed runs retain legal XP/loot and retry; limits are 180,000 ticks, 150 entries, 12 deaths, or 300 simulation seconds without reward/completion progress. Defaults are never weakened.

**General:** basic attack, evenly rank equipped starter skills, no forced enhancement. **Mechanic:** starter technique, legal town respec at ≥10, focused existing F19/F26 recipe, contextual resource/Combo/Flow/Mark/minion rules. Recipes:
- warrior: cleave, bulwark, pressing_advance, heavy_strike.
- ranger: binding_arrow, reposition, aimed_shot, spacing_shot.
- mage: arcane_pulse, flame_wave, thermal_exchange, ice_lance.
- rogue: poison_blade, quick_strike, finisher, venom_throw.
- martial_artist: jab, roundhouse, counter, turning_sweep.
- summoner: summon_guard, summon_spirit, directed_ward, spirit_bolt.
- knight: sanctuary, shield_guard, judgment, resolve_wave.
- barbarian: fury_strike, berserk, heavy_swing, fury_surge.
- assassin: patient_mark, prepared_dart, precision_strike, measured_step.

Summoner maintains Guards/Spirit and issues public Focus orders; Rogue saves finishers for three Combo; Martial Artist saves Flow spenders for three Flow and conditions Counter; Assassin prepares one owned Mark; Barbarian uses Fury generation before spenders/Berserk; Knight guards, establishes Sanctuary and spends Resolve. Mobility destinations requiring human tactics (Measured Step/Reposition) remain slotted but are not automatically cast. Other casts use public readiness/range, plus discovered clear floor for approach skills. Navigation explicitly handles remembered targets, known reachable closed doors, objectives and loot. Gear scoring does **not** optimize dedicated powers/Set completion; combat viability never requires them.

## 3. Nine-class progression and leveling pace

| Class | Seed | General seconds 20/30/40 | Mechanic seconds 20/30/40 | Completed at 40 | Deaths G/M | Potions G/M |
| --- | --- | --- | --- | --- | --- | --- |
| warrior | 27005 | 368/487/615 | 356/479/605 | 9+active | 0/0 | 0/0 |
| ranger | 27006 | 344/512/643 | 511/673/798 | 8+active | 0/1 | 0/5 |
| mage | 27007 | 442/630/749 | 434/609/735 | 8+active | 0/0 | 0/0 |
| rogue | 27008 | 387/493/573 | 379/484/563 | 8+active | 0/0 | 0/0 |
| martial_artist | 27009 | 373/486/618 | 351/462/593 | 9+active | 0/0 | 0/0 |
| summoner | 27004 | 363/538/662 | 370/539/662 | 10+active | 0/0 | 0/0 |
| knight | 27003 | 367/560/667 | 394/591/708 | 9+active | 0/0 | 0/0 |
| barbarian | 27002 | 312/443/551 | 287/411/532 | 9+active | 0/0 | 0/0 |
| assassin | 27001 | 295/405/534 | 299/410/531 | 8+active | 0/0 | 0/0 |

Times are fixed-step gameplay simulation seconds (60 ticks/s), including movement/town decisions, not human playtime or wall-clock runtime. Checkpoints are the first reward crossing each requested level; multi-level rewards retain the actual observed level. Town-entry snapshots record subsequent legal investment. Raw per-tier runs include completion/failure, time, XP, damage dealt/received, deaths, Potion use and rejected action events.

### Focused-policy checkpoints

| Class | Requested/observed L | Seconds | Runs | Tier | XP | Deaths/Potions | Gold | Scrap/Dust | Gear avg/min–max | Legendary/Set drops |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| warrior | 1/1 | 0 | 0 | town | 0 | 0/0 | 0 | 0/0 | empty | 0/0 |
| warrior | 5/5 | 67 | 0 | 1 | 2 | 0/0 | 63 | 7/2 | 3.0/2–4 | 1/1 |
| warrior | 10/10 | 145 | 2 | 3 | 31 | 0/0 | 1013 | 22/7 | 8.0/1–16 | 2/4 |
| warrior | 20/20 | 356 | 4 | 4 | 664 | 0/0 | 4643 | 61/19 | 16.3/2–22 | 4/7 |
| warrior | 30/30 | 479 | 7 | 7 | 15 | 0/0 | 10750 | 99/33 | 21.9/2–32 | 4/9 |
| warrior | 40/40 | 605 | 9 | 9 | 0 | 0/0 | 20258 | 135/44 | 32.4/21–42 | 5/10 |
| ranger | 1/1 | 0 | 0 | town | 0 | 0/0 | 0 | 0/0 | empty | 0/0 |
| ranger | 5/5 | 57 | 1 | 2 | 5 | 0/0 | 26 | 12/4 | 2.8/1–4 | 0/0 |
| ranger | 10/10 | 331 | 2 | 3 | 99 | 1/5 | 877 | 28/8 | 8.9/1–17 | 1/0 |
| ranger | 20/20 | 511 | 4 | 5 | 86 | 1/5 | 4487 | 59/19 | 21.1/17–27 | 6/1 |
| ranger | 30/30 | 673 | 6 | 7 | 287 | 1/5 | 10456 | 96/33 | 25.8/17–37 | 7/3 |
| ranger | 40/40 | 798 | 8 | 9 | 0 | 1/5 | 18279 | 135/45 | 32.7/20–40 | 10/4 |
| mage | 1/1 | 0 | 0 | town | 0 | 0/0 | 0 | 0/0 | empty | 0/0 |
| mage | 5/5 | 92 | 0 | 1 | 28 | 0/0 | 73 | 8/2 | 2.7/2–4 | 1/0 |
| mage | 10/10 | 223 | 2 | 3 | 20 | 0/0 | 952 | 22/6 | 8.0/1–12 | 3/2 |
| mage | 20/20 | 434 | 4 | 5 | 152 | 0/0 | 4684 | 58/17 | 16.7/10–22 | 5/2 |
| mage | 30/30 | 609 | 6 | 7 | 465 | 0/0 | 10228 | 97/32 | 23.0/10–32 | 7/5 |
| mage | 40/40 | 735 | 8 | 9 | 0 | 0/0 | 18512 | 133/45 | 34.4/17–42 | 10/6 |
| rogue | 1/1 | 0 | 0 | town | 0 | 0/0 | 0 | 0/0 | empty | 0/0 |
| rogue | 5/5 | 63 | 0 | 1 | 10 | 0/0 | 96 | 9/3 | 3.5/3–4 | 0/1 |
| rogue | 10/10 | 199 | 2 | 3 | 41 | 0/0 | 943 | 24/7 | 7.7/1–12 | 2/2 |
| rogue | 20/20 | 379 | 4 | 5 | 315 | 0/0 | 4858 | 60/19 | 18.4/12–25 | 4/3 |
| rogue | 30/30 | 484 | 6 | 7 | 184 | 0/0 | 10685 | 93/31 | 23.0/12–32 | 7/3 |
| rogue | 40/40 | 563 | 8 | 9 | 0 | 0/0 | 20190 | 129/43 | 31.4/17–47 | 9/6 |
| martial_artist | 1/1 | 0 | 0 | town | 0 | 0/0 | 0 | 0/0 | empty | 0/0 |
| martial_artist | 5/5 | 106 | 0 | 1 | 94 | 0/0 | 94 | 6/2 | 3.2/2–4 | 0/0 |
| martial_artist | 10/10 | 175 | 2 | 3 | 127 | 0/0 | 905 | 26/8 | 6.7/1–11 | 1/0 |
| martial_artist | 20/20 | 351 | 5 | 5 | 52 | 0/0 | 4324 | 62/20 | 16.7/10–26 | 6/1 |
| martial_artist | 30/30 | 462 | 7 | 7 | 38 | 0/0 | 10334 | 101/33 | 26.1/15–37 | 7/1 |
| martial_artist | 40/40 | 593 | 9 | 9 | 0 | 0/0 | 17372 | 140/45 | 31.7/15–42 | 10/4 |
| summoner | 1/1 | 0 | 0 | town | 0 | 0/0 | 0 | 0/0 | empty | 0/0 |
| summoner | 5/5 | 93 | 1 | 1 | 14 | 0/0 | 29 | 10/1 | 2.3/1–3 | 0/1 |
| summoner | 10/10 | 181 | 3 | 3 | 3 | 0/0 | 649 | 31/8 | 7.3/1–12 | 0/1 |
| summoner | 20/20 | 370 | 5 | 5 | 71 | 0/0 | 4318 | 65/20 | 16.6/1–27 | 0/1 |
| summoner | 30/30 | 539 | 8 | 8 | 155 | 0/0 | 11851 | 102/32 | 24.4/10–37 | 0/3 |
| summoner | 40/40 | 662 | 10 | 10 | 0 | 0/0 | 20046 | 133/43 | 37.1/11–46 | 0/5 |
| knight | 1/1 | 0 | 0 | town | 0 | 0/0 | 0 | 0/0 | empty | 0/0 |
| knight | 5/5 | 98 | 0 | 1 | 136 | 0/0 | 76 | 8/2 | 2.7/1–4 | 0/1 |
| knight | 10/10 | 196 | 2 | 2 | 9 | 0/0 | 671 | 30/9 | 7.2/2–12 | 0/2 |
| knight | 20/20 | 394 | 5 | 5 | 287 | 0/0 | 5968 | 71/22 | 16.8/2–27 | 0/5 |
| knight | 30/30 | 591 | 6 | 6 | 245 | 0/0 | 10495 | 105/35 | 21.9/12–32 | 0/8 |
| knight | 40/40 | 708 | 9 | 9 | 0 | 0/0 | 19562 | 146/51 | 32.1/20–45 | 0/11 |
| barbarian | 1/1 | 0 | 0 | town | 0 | 0/0 | 0 | 0/0 | empty | 0/0 |
| barbarian | 5/5 | 67 | 1 | 2 | 22 | 0/0 | 16 | 8/2 | 2.4/1–4 | 0/1 |
| barbarian | 10/10 | 153 | 2 | 3 | 68 | 0/0 | 1046 | 20/6 | 6.3/1–11 | 0/1 |
| barbarian | 20/20 | 287 | 5 | 5 | 34 | 0/0 | 5288 | 57/19 | 13.4/3–21 | 0/3 |
| barbarian | 30/30 | 411 | 7 | 7 | 82 | 0/0 | 10093 | 93/31 | 19.0/3–31 | 0/3 |
| barbarian | 40/40 | 532 | 9 | 9 | 0 | 0/0 | 17347 | 125/41 | 26.0/3–43 | 0/4 |
| assassin | 1/1 | 0 | 0 | town | 0 | 0/0 | 0 | 0/0 | empty | 0/0 |
| assassin | 5/5 | 64 | 1 | 2 | 28 | 0/0 | 2 | 9/3 | 3.0/1–4 | 0/0 |
| assassin | 10/10 | 127 | 2 | 3 | 2 | 0/0 | 973 | 21/8 | 8.0/1–15 | 0/2 |
| assassin | 20/20 | 299 | 4 | 5 | 15 | 0/0 | 5065 | 60/21 | 15.5/1–21 | 0/5 |
| assassin | 30/30 | 410 | 6 | 7 | 127 | 0/0 | 11188 | 100/35 | 23.4/1–32 | 0/8 |
| assassin | 40/40 | 531 | 8 | 9 | 0 | 0/0 | 19388 | 134/45 | 32.4/20–46 | 0/10 |

All checkpoint rarity distributions, individual slots/enhancement/powers/Set membership, SP/AP/TP earned/spent/unspent, ranks/slots, final effective stats and resource quantities are retained in 18 ledger-audited campaign receipts at `build/validation/f27-ledger-audited/f27-complete/`. Extra checkpoints 24/28/32/36 validate Talent grant transitions. Zero XP at 40 and all save/reopen checks hold.

### Representative tier evidence (all focused classes)

| Tier | Attempts | Complete | Failed | Mean seconds | Mean XP incl Paragon | Total damage dealt/received |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 10 | 10 | 0 | 72.5 | 625 | 7922/245 |
| 2 | 10 | 10 | 0 | 63.6 | 1279 | 16390/162 |
| 3 | 12 | 11 | 1 | 78.9 | 1850 | 26651/680 |
| 4 | 10 | 10 | 0 | 63.6 | 2613 | 29508/156 |
| 5 | 9 | 9 | 0 | 76.6 | 4087 | 37924/177 |
| 6 | 9 | 9 | 0 | 50.5 | 4644 | 37542/149 |
| 7 | 9 | 9 | 0 | 67.7 | 6389 | 55570/251 |
| 8 | 9 | 9 | 0 | 50.1 | 7562 | 71371/175 |
| 9 | 9 | 9 | 0 | 61.2 | 10110 | 101571/249 |
| 10 | 19 | 19 | 0 | 68.2 | 12413 | 235827/600 |

The elite-rich upper tiers accelerate XP according to the inspected formula. No long dead zone, cap overflow loss, exactly-once reward error or persistent recovery spiral appeared. A general policy intentionally underuses skills; a stronger automation outcome does not establish human difficulty. No difficulty reduction followed an isolated failure.

## 4. Skill, Attribute and Talent investment/build evolution

| Class | Requested/observed L | SP earned/spent/free | AP earned/spent/free | TP earned/spent/free |
| --- | --- | --- | --- | --- |
| warrior | 20/20 | 40/20/20 | 19/14/5 | 1/0/1 |
| warrior | 30/30 | 60/36/24 | 29/26/3 | 3/2/1 |
| warrior | 40/40 | 80/60/20 | 39/37/2 | 6/5/1 |
| ranger | 20/20 | 40/20/20 | 19/16/3 | 1/0/1 |
| ranger | 30/30 | 60/36/24 | 29/26/3 | 3/2/1 |
| ranger | 40/40 | 80/60/20 | 39/38/1 | 6/5/1 |
| mage | 20/20 | 40/20/20 | 19/16/3 | 1/0/1 |
| mage | 30/30 | 60/36/24 | 29/26/3 | 3/2/1 |
| mage | 40/40 | 80/60/20 | 39/38/1 | 6/5/1 |
| rogue | 20/20 | 40/17/23 | 19/17/2 | 1/0/1 |
| rogue | 30/30 | 60/33/27 | 29/25/4 | 3/2/1 |
| rogue | 40/40 | 80/57/23 | 39/36/3 | 6/5/1 |
| martial_artist | 20/20 | 40/17/23 | 19/17/2 | 1/0/1 |
| martial_artist | 30/30 | 60/33/27 | 29/27/2 | 3/3/0 |
| martial_artist | 40/40 | 80/57/23 | 39/38/1 | 6/4/2 |
| summoner | 20/20 | 40/18/22 | 19/15/4 | 1/0/1 |
| summoner | 30/30 | 60/34/26 | 29/28/1 | 3/3/0 |
| summoner | 40/40 | 80/58/22 | 39/38/1 | 6/4/2 |
| knight | 20/20 | 40/19/21 | 19/18/1 | 1/0/1 |
| knight | 30/30 | 60/27/33 | 29/23/6 | 3/2/1 |
| knight | 40/40 | 80/59/21 | 39/36/3 | 6/4/2 |
| barbarian | 20/20 | 40/18/22 | 19/17/2 | 1/0/1 |
| barbarian | 30/30 | 60/34/26 | 29/24/5 | 3/2/1 |
| barbarian | 40/40 | 80/58/22 | 39/36/3 | 6/5/1 |
| assassin | 20/20 | 40/19/21 | 19/17/2 | 1/0/1 |
| assassin | 30/30 | 60/35/25 | 29/26/3 | 3/2/1 |
| assassin | 40/40 | 80/59/21 | 39/34/5 | 6/4/2 |

- warrior final: SP 76/80; slots/ranks cleave 10, bulwark 10, pressing_advance 10, heavy_strike 10; AP 39/39; TP 6/6; HP 760, APower 176.5, Armor 256.8. Resource sampled 18.6–147.0; zero in 0/8406 callbacks.
- ranger final: SP 76/80; slots/ranks binding_arrow 10, reposition 10, aimed_shot 10, spacing_shot 10; AP 39/39; TP 6/6; HP 491, APower 216.0, Armor 137.0. Resource sampled 57.5–196.0; zero in 0/10398 callbacks.
- mage final: SP 76/80; slots/ranks arcane_pulse 10, flame_wave 10, thermal_exchange 10, ice_lance 10; AP 39/39; TP 6/6; HP 492, APower 216.0, Armor 206.0. Resource sampled 71.8–334.0; zero in 0/9997 callbacks.
- rogue final: SP 73/80; slots/ranks poison_blade 10, quick_strike 10, finisher 10, venom_throw 10; AP 39/39; TP 6/6; HP 490, APower 196.0, Armor 194.0. Resource sampled 31.1–234.0; zero in 0/8197 callbacks.
- martial_artist final: SP 73/80; slots/ranks jab 10, roundhouse 10, counter 10, turning_sweep 10; AP 39/39; TP 6/6; HP 659, APower 179.5, Armor 225.8. Resource sampled 5.4–231.0; zero in 0/8591 callbacks.
- summoner final: SP 74/80; slots/ranks summon_guard 10, summon_spirit 10, directed_ward 10, spirit_bolt 10; AP 39/39; TP 6/6; HP 495, APower 202.0, Armor 251.2. Resource sampled 76.8–356.0; zero in 0/9647 callbacks.
- knight final: SP 75/80; slots/ranks sanctuary 10, shield_guard 10, judgment 10, resolve_wave 10; AP 39/39; TP 6/6; HP 651, APower 194.0, Armor 242.2. Resource sampled 0.4–407.0; zero in 0/9058 callbacks.
- barbarian final: SP 74/80; slots/ranks fury_strike 10, berserk 10, heavy_swing 10, fury_surge 10; AP 39/39; TP 6/6; HP 671, APower 179.0, Armor 253.2. Resource sampled 10.6–236.0; zero in 0/7254 callbacks.
- assassin final: SP 75/80; slots/ranks patient_mark 10, prepared_dart 10, precision_strike 10, measured_step 10; AP 39/39; TP 6/6; HP 535, APower 227.0, Armor 169.2. Resource sampled 54.1–188.0; zero in 0/7946 callbacks.

Evolution is starter → legal level-10 focused respec → rank gates 21/25/30/35/40 → Talent specialization/capstone → naturally upgraded endgame equipment. Dedicated drops are incidental support. Six TP fund one full path plus the other first two nodes; capstones become affordable at 32. Focused four-skill investments are achievable and full-catalog maxing remains impossible; no SP/TP increase is supported. Unequipped/mobility skill investment still costs points, demonstrating selection rather than free catalog access. Effective-stat results show distinct class growth/profile effects, but one allocation rule does not prove an optimal or universally dominant allocation.

## 5. Equipment, F20 variety, Legendary and Set acquisition

| Class | Gear at 40 | Final gear | Final rarity slots | First Legendary | Legendary drops | First Set | Set drops | Set duplicates | Acquired 2/3/4 thresholds | Equip events |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| warrior | 32.4/21–42 | 41.1/25–51 | Magic:4,Rare:5 | R1/L3 | 7 | R1/L5 | 10 | 5 | R2/L6/R2/L8/R3/L9 | 44 |
| ranger | 32.7/20–40 | 40.3/32–51 | Legendary:2,Magic:3,Rare:4 | R2/L7 | 13 | R6/L19 | 4 | 1 | R9/L34/—/— | 43 |
| mage | 34.4/17–42 | 38.6/31–50 | Legendary:1,Magic:2,Rare:6 | R1/L4 | 19 | R2/L5 | 8 | 2 | R5/L20/R6/L27/— | 40 |
| rogue | 31.4/17–47 | 43.7/17–52 | Legendary:1,Magic:2,Rare:6 | R2/L9 | 13 | R1/L4 | 6 | 1 | R2/L6/R3/L13/— | 45 |
| martial_artist | 31.7/15–42 | 39.0/22–50 | Magic:3,Rare:6 | R2/L9 | 15 | R5/L18 | 10 | 4 | R8/L33/R9/L34/— | 44 |
| summoner | 37.1/11–46 | 46.7/36–52 | Magic:1,Rare:8 | — | 0 | R2/L4 | 9 | 3 | R7/L24/R12/L40/— | 51 |
| knight | 32.1/20–45 | 41.2/26–52 | Magic:1,Rare:8 | — | 0 | R1/L1 | 17 | 10 | R3/L9/R7/L25/R11/L40 | 46 |
| barbarian | 26.0/3–43 | 43.8/37–51 | Magic:1,Rare:8 | — | 0 | R2/L5 | 8 | 4 | R3/L10/—/— | 46 |
| assassin | 32.4/20–46 | 41.9/32–51 | Magic:1,Rare:8 | — | 0 | R2/L7 | 12 | 7 | R3/L11/R13/L40/— | 39 |

Thresholds above mean **distinct acquired pieces within one identity**, not automatically equipped bonuses. Actual equipped membership is in every checkpoint; scoring may retain an older high-quality/power item, so item-level lag alone is not a defect. Slot min/max and replacement counts show normal turnover; no missing slot was injected. Later classes have zero Legendary drops by explicit current conversion policy, not random scarcity; their cores still reach endgame. Older classes receive class/type-eligible powers, including duplicates; equipped power identities and first-drop stream IDs are in receipts.

| F20 base | Drops | Equipped events | Sold | Salvaged | Stashed |
| --- | --- | --- | --- | --- | --- |
| iron_sword | 50 | 5 | 40 | 7 | 0 |
| battle_axe | 97 | 15 | 86 | 7 | 2 |
| wooden_shield | 104 | 26 | 90 | 4 | 1 |
| iron_helmet | 132 | 24 | 107 | 8 | 12 |
| plate_chest | 62 | 13 | 48 | 3 | 10 |
| short_bow | 96 | 7 | 90 | 5 | 1 |
| long_bow | 115 | 25 | 105 | 6 | 1 |
| leather_hood | 90 | 23 | 71 | 7 | 12 |
| leather_armor | 119 | 25 | 97 | 6 | 14 |
| oak_staff | 92 | 4 | 86 | 6 | 0 |
| apprentice_wand | 87 | 4 | 81 | 5 | 0 |
| arcane_focus | 56 | 4 | 51 | 2 | 3 |
| cloth_hood | 91 | 11 | 74 | 4 | 9 |
| mage_robe | 102 | 12 | 87 | 2 | 8 |
| leather_gloves | 65 | 10 | 46 | 1 | 15 |
| iron_gauntlets | 129 | 29 | 106 | 7 | 11 |
| travel_boots | 95 | 14 | 70 | 7 | 14 |
| iron_boots | 128 | 30 | 97 | 6 | 20 |
| copper_ring | 50 | 24 | 42 | 4 | 2 |
| silver_amulet | 63 | 16 | 55 | 1 | 1 |
| balanced_sword | 52 | 7 | 47 | 4 | 1 |
| warding_focus | 53 | 9 | 51 | 1 | 1 |
| padded_chest | 62 | 5 | 55 | 5 | 1 |
| duelist_gloves | 58 | 11 | 51 | 5 | 1 |
| guard_ring | 51 | 27 | 38 | 4 | 0 |
| flow_amulet | 55 | 18 | 43 | 6 | 3 |

Sold/salvaged counts include replaced ownership, not unique current inventory. Protected named drops are stashed; ordinary junk uses explicit public bulk previews/commands. All seen/equipped/sold/salvaged/stashed counts are evidence, not equal-distribution targets.

### Set dilution: exact rules plus natural streams

| Any same-identity threshold | Old expected Set draws | F26 expected Set draws | Old eligible item results | F26 eligible item results |
| --- | --- | --- | --- | --- |
| 2 | 2.333 | 2.905 | 58.3 | 72.6 |
| 3 | 4.333 | 5.876 | 108.3 | 146.9 |
| 4 | 8.333 | 11.590 | 208.3 | 289.8 |

These exact finite coupon expectations assume the inspected equally eligible four/eight pieces and 4% category selection; eligible results exclude reserved Legendaries and are **not dungeon runs**. A chosen particular F26 Set takes twice the old expected draws (full Set: 16.667 Set draws, 416.7 eligible results). Accepting either Set raises expected complete acquisition from 8.333 to 11.590 Set draws (~39%), not 100%. Actual class-relevant drop streams above establish visibility/duplicates/partial thresholds; natural pieces need not form a particular four-piece Set. No targeting/pity/crafting or drop-rate change is justified by catalog enlargement alone.

| Fixed extra Warrior seed | Seconds to 40 | Set drops | Acquired 2/3/4 | Legendary drops | Deaths |
| --- | --- | --- | --- | --- | --- |
| 27101 | 575 | 6 | R4/L17/—/— | 17 | 0 |
| 27201 | 640 | 14 | R3/L11/R5/L19/— | 13 | 0 |
| 27301 | 526 | 9 | R6/L23/R9/L40/— | 6 | 0 |

The primary Warrior acquired a complete Set unusually early (run 3/level 9); fixed-seed comparisons above preserve this lucky outcome rather than raising a drop rate from one sample. Expectations describe averages, not guarantees.

Extra seeds were fixed before outcomes and rerun full natural progression around drop/partial-threshold uncertainty. They measure variation; no selected-seed success is substituted for the primary nine-class results.

| Fixed extra Ranger seed | Deaths | Failure ranges | Potions | Seconds to 40 |
| --- | --- | --- | --- | --- |
| 27101 | 2 | T2/L5–7,T2/L7–8 | 6 | 857 |
| 27201 | 0 | — | 0 | 590 |
| 27301 | 0 | — | 0 | 449 |

Same-seed conservative comparison (27101): level 40, 0 deaths, 0 Potions; 583s to 40. Early Ranger failures are a specific policy/build concern at tiers 2–3, not a nine-class tuning mandate. All failures recover legally with XP/items retained and reach endgame. The policy does not kite or evade like a human and may cast starter mobility toward threats. Keep this concern for owner playtesting; no difficulty reduction follows one seed.

## 6. Gold, materials, Merchant, sale/salvage and enhancement

| Class | Loot Gold | Sale Gold | Merchant Gold | On hand | Scrap loot/salvage | Scrap/Dust hand | Sold/salvaged | Town visits/purchases |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| warrior | 20862 | 27402 | 105 | 48159 | 202/24 | 226/77 | 206/14 | 15/6 |
| ranger | 23050 | 24846 | 180 | 47716 | 209/24 | 233/83 | 189/13 | 15/11 |
| mage | 22013 | 24974 | 105 | 46882 | 209/23 | 232/80 | 190/13 | 14/6 |
| rogue | 22600 | 27916 | 105 | 50411 | 210/22 | 232/80 | 217/13 | 14/6 |
| martial_artist | 23083 | 24592 | 105 | 47570 | 218/28 | 246/85 | 204/14 | 15/6 |
| summoner | 22024 | 31736 | 105 | 53655 | 206/27 | 233/78 | 215/15 | 16/6 |
| knight | 21071 | 26776 | 75 | 47772 | 202/28 | 230/85 | 210/14 | 15/5 |
| barbarian | 19762 | 22680 | 75 | 42367 | 185/26 | 211/71 | 197/14 | 15/5 |
| assassin | 21003 | 26430 | 105 | 47328 | 197/24 | 221/77 | 186/13 | 14/6 |

Baseline enhancement/reroll spending is zero by explicit policy, not proof of inaccessibility. Town visits above count one service circuit per fresh start/completed/failed return (callbacks are separately recorded). Seven of nine focused runs purchased one useful early empty-slot equipment item; the other purchases are Potion stock. Merchant visits/callbacks and purchases are recorded; Potion spending is identifiable at 15 each, any equipment purchase at 30. Fixed level-1 equipment is an empty-slot alternative only and quickly loses appeal; Potion stock is affordable. Automation usually needs few Potions, so its purchases mostly fund insurance. Sale makes Gold abundant for this policy; the baseline alone cannot establish human service irrelevance or justify inflation/cost tuning. Dust/Essence stockpiles reflect little reroll/forging use; those services retain documented costs and prior regression coverage.

| Class | Seconds to 40 baseline → enhance | First enhance recorded by | Enhance actions | Final avg/max +N | Enhance Gold | Scrap spent | Gold hand before → after | Scrap hand before → after | Deaths |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| warrior | 605 → 610 | entry 3/L8/126s | 59 | 2.67/3 | 18980 | 224 | 48159 → 29179 | 226 → 2 | 0 |
| mage | 735 → 740 | entry 3/L9/221s | 58 | 3.00/3 | 20570 | 218 | 46882 → 26312 | 232 → 14 | 0 |
| barbarian | 532 → 536 | entry 3/L9/139s | 55 | 2.67/3 | 17490 | 208 | 42367 → 24633 | 211 → 3 | 0 |

Secondary policy deliberately enhances naturally owned gear to **+3**, only while leaving 75 Gold and having materials; no grants, shared progression/RNG rules retained. Replacements can lose sunk enhancement investment. This establishes meaningful access and a real sink, without forcing enhancements in the main policy. It is a policy comparison, **not before/after production tuning**; +4/+5 Dust affordability and human willingness to invest remain bounded uncertainties.

## 7. Presets and level-40/Paragon/Trial transition

| Class | Completed normal tiers | Paragon at 40 → final level/XP | Trial 1 completed/attempts | Trial mutators | Level-10 preset now |
| --- | --- | --- | --- | --- | --- |
| warrior | 1,2,3,4,5,6,7,8,9,10 | 0:174 → 3:9670/16000 | 2/2 | elite_vanguard,ironclad; zero | missing references |
| ranger | 1,2,3,4,5,6,7,8,9,10 | 0:525 → 3:13709/16000 | 2/2 | zero; ironclad,restless_ground | missing references |
| mage | 1,2,3,4,5,6,7,8,9,10 | 0:703 → 3:12863/16000 | 2/2 | zero; ironclad,restless_ground | missing references |
| rogue | 1,2,3,4,5,6,7,8,9,10 | 0:113 → 3:15851/16000 | 2/2 | ironclad,restless_ground; restless_ground,ironclad,drought | missing references |
| martial_artist | 1,2,3,4,5,6,7,8,9,10 | 0:34 → 4:1268/18000 | 2/2 | elite_vanguard,restless_ground,relentless; drought,ironclad | missing references |
| summoner | 1,2,3,4,5,6,7,8,9,10 | 0:438 → 3:14774/16000 | 2/2 | elite_vanguard,ironclad; zero | missing references |
| knight | 1,2,3,4,5,6,7,8,9,10 | 0:257 → 3:8161/16000 | 2/2 | zero; ironclad,restless_ground | missing references |
| barbarian | 1,2,3,4,5,6,7,8,9,10 | 0:24 → 3:4139/16000 | 2/2 | thin_vials; zero | missing references |
| assassin | 1,2,3,4,5,6,7,8,9,10 | 0:223 → 3:7410/16000 | 2/2 | zero; relentless,ironclad | missing references |

First Paragon point is recorded by the next dungeon-entry snapshot: warrior after 11 completed runs/by 704s; ranger after 10 completed runs/by 909s; mage after 10 completed runs/by 860s; rogue after 10 completed runs/by 702s; martial_artist after 11 completed runs/by 720s; summoner after 11 completed runs/by 733s; knight after 11 completed runs/by 804s; barbarian after 11 completed runs/by 664s; assassin after 10 completed runs/by 655s. These are observation bounds, not claimed exact within-run award ticks; per-run Paragon XP and cap overflow are retained.

A level-10 equipment-aware milestone preset is valid when captured and commonly incomplete after ordinary referenced gear replacement/sale/salvage; no replacement gear is injected. The diagnostic preview preserves ownership; it demonstrates natural lifecycle behavior, not human usefulness of switching. A separate read of final build state avoids counting equipment changes as build transitions. Endgame sample is four completed runs after first town entry at 40; two normal high-tier attempts followed by eligible Trial 1 attempts where available. Progression toward the finite 580,000-XP Paragon cap is measured without redoing that grind. Early Trials include naturally selected zero/nonzero F23 mutators; highest Trial success is not required. Character gear/build/currencies remain coherent, with further Paragon allocation, higher sequential Trials and Set/power refinement as available goals.

## 8. Findings and tuning gate

- **A — correctness:** no reproduced production progression/persistence defect. Early harness failures came from skipping application observation/save lifecycle and reading equipped skills as a full catalog; these were corrected in tooling. Stale progression documentation is recorded above. Checkpoint grant, zero-at-cap, legal budget and save/reopen evidence passed.
- **B — pacing:** high-tier XP accelerates as elites and source levels increase; measured runs/times are above. No dead zone/overflow error supports XP tuning. Fast scripted completion is not an arbitrary target for slower/faster leveling.
- **C — economy:** baseline Gold/material surplus; explicit enhancement comparison shows affordable access and replacement cost. Low Potion/reroll use is policy-dependent. Evidence does not select a smallest production adjustment with defensible secondary effects; leave values unchanged.
- **D — distribution:** actual F20 availability and class-relevant Set streams are measured; Set-catalog dilution is quantitatively real but partial thresholds/visibility remain represented. Specific complete Sets are not required. Later-class Legendary conversion is intentional current behavior. No severe new distribution failure supports a general drop-weight change.
- **E — class/build balance:** early Ranger technique policy has deaths at tiers 2–3 in two of four seeds; two seeds are clean, all recover to cap, and the conservative same-seed comparison is recorded above. This is a bounded class/policy concern, without evidence establishing a production defect or smallest safe class adjustment. Scripted policy failures/navigation stops are retained, not attributed to classes. Extra fixed seeds test the bounded drop/progression uncertainty, not nine-class human equivalence.
- **F — human experience:** fun, readable mechanics, drop excitement, satisfying pace, Merchant/forge choice and difficulty remain owner playtesting questions.

**Accepted production changes: none.** No formula/rate migration, schema/version change or new gameplay system. Therefore no before/after production-tuning table or final full-suite rerun is warranted. Paired-policy measurements above cannot be labeled tuning improvements.

## 9. Exact validation, reproducibility and retained retries

- Final baseline (gameplay unchanged; duplicated bulk counters reconciled in derived receipts): **18 campaigns, 18 level-40 outcomes, 18 save/reopen passes, 0 runtime errors**; elapsed **347.87s**, summed worker execution **1000.38s**. Gameplay cost is the checkpoint/run simulated seconds, not these host times.
- Enhancement: 3 campaigns, 3 level-40, 3 roundtrips, 0 runtime errors; elapsed 133.00s.
- Replay: 1 campaign, 1 level-40, 1 roundtrip, 0 runtime errors; elapsed 79.78s.
- Corrected-counter verification: 1 campaign, 1 level-40, 1 roundtrip, 0 runtime errors; elapsed 54.53s.
- Ranger conservative diagnostic: 1 campaign, 1 level-40, 1 roundtrip, 0 runtime errors; elapsed 43.70s.
- Ranger seed 27101: 1 campaign, 1 level-40, 1 roundtrip, 0 runtime errors; elapsed 55.28s.
- Ranger seed 27201: 1 campaign, 1 level-40, 1 roundtrip, 0 runtime errors; elapsed 53.53s.
- Ranger seed 27301: 1 campaign, 1 level-40, 1 roundtrip, 0 runtime errors; elapsed 42.87s.
- Fixed seed 27101: 1 campaign, 1 level-40, 1 roundtrip, 0 runtime errors; elapsed 88.15s.
- Fixed seed 27201: 1 campaign, 1 level-40, 1 roundtrip, 0 runtime errors; elapsed 95.09s.
- Fixed seed 27301: 1 campaign, 1 level-40, 1 roundtrip, 0 runtime errors; elapsed 80.37s.
- Ledger audit: **29 campaigns / 713 snapshots** reconcile Gold, all materials, SP, AP and weighted TP costs; bulk item counts match independent policy row counts. The harness accidentally accumulated each bulk receipt twice; only bulk sell/salvage count and bulk Gold/material counter families were halved in a new derived directory. Authoritative state, XP, loot IDs, actions and times are untouched; originals are preserved. See audit and source hashes at `build/validation/f27-ledger-audited/audit.json`. The shipped runner removes the duplicate and enforces these ledger checks. Fresh corrected-counter replay independently confirms the derived Warrior receipt.
- Final shipped ledger guard also passes all 30 complete campaign receipts (29 derived plus the fresh counter verification). A final 1,500-tick runtime smoke passes creation/transaction/ledger/save/reopen checks and correctly records its intentional tick-budget stop; it is not a level-40 outcome. Production source digests agree across all recorded batch manifests.
- Exact Warrior replay matches seed, every checkpoint/town checkpoint, final state, runs, drops/instance IDs, base actions, service counters, preset preview and resource samples; host elapsed time is excluded. Manifests record commands, fixed seeds and tool/production SHA-256 digests.
- Focused maintained tests: **701 passed, 18.63s**, zero failures/skips; progression expansion, economy, attributes, Paragon, F25 Talents, F20 bases and F13 loot. Current full collection: **4,893 tests**, 0.54s. No production code/data changed; F26 final maintained receipt remains **4,893 passed, 54.684s**, zero failures/errors/skips, each case once (`batch-f26/final-maintained.log`). Its headless flows/examples/save layouts/economy/catalog/historical combat/F11/F12/F19/F23/F24/F25/F26 evidence remains applicable; unrelated heavy validators were not rerun.
- Retained infrastructure trials: `f27-smoke-01` Stats-property error; `-02` Gold facade error; `-03` erroneous Gold-query rename; `-04` working short Warrior pilot. `f27-diagnostic-01`, `f27-baseline-01/02` exposed skipped host lifecycle save rejections and navigation stalls. `f27-runtime-pilot-01` established normal lifecycle/runtime handling. `f27-final-baseline`/`f27-enhancement` retained catalog StopIteration failures; `f27-focused-final`/`f27-authoritative` retained stalls. `f27-navigation-diagnostic[-02/-03]` bounded the missing distant-door interaction and verified the correction. The first baseline was interrupted after its repeated host-lifecycle failures (exit 130); its completed receipts remain diagnostic. No production assertions/skips/budgets/goldens changed; failed outcomes were not overwritten or relabeled combat success.

Measurement window including retained infrastructure trials, overlapping batches and analysis: approximately **1021s** from first disposable smoke directory to this report. Successful batch elapsed times are listed separately; summed worker time is CPU-process wall time, not elapsed time. Historical interrupted trials have no complete batch-timing receipt, so no invented exact total is reported.

Reproduce with `.venv/bin/python -m tools.f27_measurements --output <new-directory> --workers 3 --max-ticks 180000 --require-endgame`; output must not exist. Secondary enhancement adds `--classes warrior mage barbarian --arms mechanic --enhance`; fixed seed samples add `--classes warrior --arms mechanic --seed 27101` (also 27201/27301). Dedicated tooling remains outside runtime packaging.

## 10. Owner playtest checklist

- Fresh early game: starter readability, first tier, movement/door/loot friction, Potion recovery and sense of threat; explicitly compare Ranger spacing/technique at tiers 2–3.
- First build: choose skills instead of following automation; compare mixed Attributes, learn a passive, check rank/slot/point tradeoffs and a preset while referenced gear is still owned.
- First Legendary/Set: judge excitement and clarity; test a class without a dedicated power; distinguish acquired pieces from actually active thresholds.
- Midgame: assess XP acceleration, when to replace/enhance/sell/salvage/reroll, fixed Merchant stock usefulness and whether Gold has meaningful choices.
- Level 40: judge capstone/build payoff, initial Paragon rate and eligibility clarity, high-tier/early Trial plus zero/nonzero mutators; deliberately fail/recover and preview a preset whose gear was sold.

Human/native/frozen acceptance remains pending. No F28 work, staging, commit, tag, push, publishing, candidate overwrite or automatic release/version operation was performed.
