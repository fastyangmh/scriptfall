# Dungeon Mutators

Mutators apply only to Abyss Trials 1–15: level 20 and a completed normal Tier 7
unlock Trial 1; completing each Trial unlocks the next. Normal tiers 1–10 retain
their existing rules, including Boss Hunt, Purge and Seal Breaker. Actual Trials
use their existing boss-only completion contract, not the normal objective roll.

A dedicated seeded stream rolls a uniform count from zero through three, shuffles
the ordered six-rule registry, and takes that many distinct rules. Inputs are the
actual dungeon seed, Tier 7 and Trial level. No manual selection, incompatibilities,
or reroll menu. Maximum total challenge is six. Changing theme alone keeps the
rule roll; geometry, objectives, combat and loot streams do not consume selection
draws. Elite composition uses another independent stream.

| ID / name | Challenge | Rule |
| --- | --- | --- |
| `relentless` / Relentless | 2 | Ordinary enemy attack recovery ×0.8, minimum 0.4 seconds. No special-ability cooldown or warning changes. |
| `drought` / Drought | 1 | Final effective ordinary resource regeneration ×0.8, through the normal stat modifier calculation. Zero stays zero; hit generation, refunds and class resources remain legal. |
| `thin_vials` / Thin Vials | 1 | Potion healing is 24% maximum HP instead of 30% while in the run. Quantity, 30-second cooldown, town purchases and saved cooldowns unchanged. |
| `elite_vanguard` / Elite Vanguard | 2 | Promote floor(15% of eligible ordinary nonboss placements) to Elites; upgrade one-affix Elites to two. Retain existing first affix; maximum two, duplicate-free, Skirmishers never gain Teleporting. Small optional waves may have zero promotions. |
| `restless_ground` / Restless Ground | 2 | Arcane Zone and Cinder Hexer activation recovery is six seconds instead of eight. Warning 1.2 seconds, active duration three seconds, radius and one-zone-per-source shared cap unchanged. |
| `ironclad` / Ironclad | 1 | Add 15 flat armor through existing enemy stat modifiers; existing armor percentages still apply. No HP change or immunity. |

Rules compose once on their respective paths; all pairs/triples are allowed.
Relentless includes ordinary attacks by Elites and bosses, but leaves Brute slams,
Grave Warden phase transitions and 1.2-second cleaves untouched. Elite affix
identities, finite Warden 50% mitigation, Keeper 15% cover, support caps and
navigation stay authoritative. Ironclad uses the existing `100/(100+armor)`
physical mitigation formula; Warden and Keeper are finite multiplicative windows,
never immunity. Restless Ground allocates no additional zones, changes no geometry
and does not affect Volatile, blasts or Evade.

Shared combat rules apply to optional guardians and boss summons. Elite composition
applies to placed and optional encounter enemies; boss summons retain their
existing ordinary composition. Blood Altar, Cursed Cache, Forgotten Wager, Elite
Hunt and Trial Chamber retain their choice costs, wave rules and explicit payouts.
Optional enemies remain separate from mandatory objective membership.

The displayed completion combat XP multiplier is `100 + 5 × challenge` percent,
maximum 130%. Ordinary kill XP is granted unchanged and accumulated at its existing
once-only kill authority. On a successful exit only, one extra XP grant is
`floor(accumulated combat XP × (percent − 100) / 100)`. Optional combat kills and
boss summons are included; explicit event payouts are excluded. The existing
normal-level → Paragon overflow and caps handle the bonus. Failed runs receive no
completion bonus. This completion multiplier changes XP only; it does not multiply
Gold, materials, equipment rolls or explicit event payouts. Enemies promoted by
Elite Vanguard still use the existing Elite XP, Gold, material and equipment
reward rules, so promotion can change a run's rewards. No completion bonus is
applied per kill, and repeat exit commands cannot pay.

The town Trial preview shows names, descriptions, challenge values and reward
multiplier for the default next dungeon seed. Entry logs expose the actual roll
for explicit script seeds. In-run sidebar scrolling and paused World details
show complete rule names, descriptions, challenge and reward.
`world.mutators()`, `world.mutator_challenge()` and
`world.mutator_reward_percent()` expose immutable current facts, never future rolls.

Active dungeons are not restored across process restart in the existing save
policy. Rule IDs, combat XP accumulator and penalties
are transient and cleared on town return/death recovery. They do not become permanent character modifiers.
