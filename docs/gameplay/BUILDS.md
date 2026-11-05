# Builds, attributes and saved presets

All nine classes build on a 5×5 gem board, earn mastery ranks 1–10 and share
the same Skill Point budget. Press **B** to open Skills or **I** to open Inventory in the
Character workspace. Its seven direct sections are Overview, Inventory, Skills,
Attributes, Presets, Paragon and Talents. Click a header or use [ / ]; Tab/Shift+Tab
moves focus inside the current section. Overview shows nine gear slots, all final
stat groups and four quick bindings together, with full descriptions in one scrolling
detail area. Management pauses simulation and Python. Finish or cancel a search,
name entry or confirmation before switching sections.

Starter rank-one grants are free; learning other skills costs one point. Ranks
2–5 cost one point each; ranks 6–10 cost 2/2/3/3/4 at levels 21/25/30/35/40.
Learned but unequipped skills still consume points. Free town respec restores the
starter build. See [skill rules](SKILL_SYSTEM.md), [class mechanics](CLASS_MECHANICS.md)
and [progression](PROGRESSION.md) for targeting, resource and level requirements.

The core tables below cover Warrior, Ranger, Mage, Rogue and Martial Artist.
Summoner, Knight, Barbarian and Assassin have their own [class mechanics](CLASS_MECHANICS.md).
The [bilingual skill index](SKILL_CATALOG.zh-TW.md) includes every class's core skills,
[sequencing choices](#sequencing-and-positioning) and level-ten active. The Skills
workspace shows the learned rank and effective cast facts for each selected gem.

## Core active choices

Free starter grants are already learned, but the listed usable level still
applies. Entries without a later level are usable from level one.

| Class | Active skill | Grant / usable level | Rank-one behavior |
| --- | --- | --- | --- |
| Warrior | Slash (`slash`) | free starter | single / range 18, area 0, 1x attack; cost 0, cooldown 0.6s. |
| Warrior | Whirlwind (`whirlwind`) | free starter | around_player / range 0, area 45, 1.5x attack; cost 20, cooldown 3s. |
| Warrior | Charge (`charge`) | free starter; level 6 | single / range 80, area 0, 1.8x attack; cost 15, cooldown 5s. |
| Warrior | War Cry (`war_cry`) | free starter; level 10 | self / range 0, area 0, 0x attack; cost 20, cooldown 10s. |
| Warrior | Cleave (`cleave`) | learn 1 point | Wide melee sweep; successful casts generate Rage once, regardless of victim count. |
| Warrior | Heavy Strike (`heavy_strike`) | learn 1 point | 35% more direct damage with a skill or environmental stat buff. Triggered legendary, mobility and passive effects are excluded. Rank 3/5 gain splash radius. |
| Warrior | Bulwark (`bulwark`) | learn 1 point | Armor window; Retaliatory Guard responds to living attackers within physical sight and range. |
| Warrior | Rally (`rally`) | learn 1 point | Restore capped Rage and open a short attack-speed window. |
| Ranger | Basic Shot (`basic_shot`) | free starter | single / range 160, area 0, 1x attack; cost 0, cooldown 0.6s. |
| Ranger | Multishot (`multishot`) | free starter | direction / range 160, area 0, 0.8x attack; cost 20, cooldown 2s. |
| Ranger | Dash (`dash`) | free starter; level 6 | position / range 70, area 0, 0x attack; cost 10, cooldown 4s. |
| Ranger | Rain of Arrows (`rain_of_arrows`) | free starter; level 10 | position / range 160, area 48, 1.8x attack; cost 25, cooldown 6s. |
| Ranger | Aimed Shot (`aimed_shot`) | learn 1 point | Long-range burst rewards isolated targets through Lone Marksman. |
| Ranger | Piercing Shot (`piercing_shot`) | learn 1 point | Narrow corridor volley; rank 3/5 add a hit per victim. |
| Ranger | Binding Arrow (`binding_arrow`) | learn 1 point | Small slowing splash; rank 3/5 widen the control area. |
| Ranger | Reposition (`reposition`) | learn 1 point | Move to clear discovered floor and open a brief firing window. |
| Mage | Fireball (`fireball`) | free starter | single / range 160, area 12, 1x attack; cost 5, cooldown 0.6s. |
| Mage | Frost Nova (`frost_nova`) | free starter | around_player / range 0, area 55, 0.8x attack; cost 25, cooldown 4s. |
| Mage | Teleport (`teleport`) | free starter; level 6 | position / range 80, area 0, 0x attack; cost 15, cooldown 5s. |
| Mage | Chain Lightning (`chain_lightning`) | free starter; level 10 | single / range 160, area 0, 1.5x attack; cost 20, cooldown 5s. |
| Mage | Flame Wave (`flame_wave`) | learn 1 point | Cone ignition; one refreshable burn ticks each second without critical strikes. |
| Mage | Ice Lance (`ice_lance`) | learn 1 point | 60% more direct damage against already slowed targets. |
| Mage | Lightning Orb (`lightning_orb`) | learn 1 point | Repeated hits along a short chain; rank 3 adds a hit, rank 5 a bounce. |
| Mage | Arcane Pulse (`arcane_pulse`) | learn 1 point | Close-range Mana generation requires a hit; rank 3/5 widen its area. |
| Rogue | Quick Strike (`quick_strike`) | free starter | Successful hit generates one Combo Point (cap 3). |
| Rogue | Fan of Knives (`fan_of_knives`) | free starter | Physical damage around the player. |
| Rogue | Shadowstep (`shadowstep`) | free starter; level 6 | Approach a visible target along clear discovered geometry. |
| Rogue | Finisher (`finisher`) | free starter | Requires and spends all Combo Points; +75% damage per point. |
| Rogue | Poison Blade (`poison_blade`) | free starter | Single poison effect; ticks each second, refreshes duration without stacking. |
| Rogue | Poison Trap (`poison_trap`) | free starter; level 6 | Place on visible discovered floor; arms in 0.5s; finite ranked lifetime; maximum two traps. |
| Rogue | Crippling Cut (`crippling_cut`) | learn 1 point | Slow a target and generate Combo; rank 3 generates two points. |
| Rogue | Venom Burst (`venom_burst`) | learn 1 point | Spend Combo Points on nearby targets and refresh poison; rank 3/5 widen the burst. |
| Martial Artist | Jab (`jab`) | free starter | Successful hit generates Spirit; alternate techniques to gain Flow. |
| Martial Artist | Roundhouse Kick (`roundhouse`) | free starter | Nearby enemies take physical damage; alternating hits build Flow. |
| Martial Artist | Dash Strike (`dash_strike`) | free starter; level 6 | Validated approach followed by a strike. |
| Martial Artist | Counter (`counter`) | free starter | Next incoming hit within the window deals 35% damage; surviving players retaliate against living attackers within physical sight and range. |
| Martial Artist | Flurry (`flurry`) | free starter | Three resolved hits; Flow adds 8% damage per point. |
| Martial Artist | Spirit Burst (`spirit_burst`) | free starter | Requires Flow; consumes all Flow for +35% damage per point. |
| Martial Artist | Palm Strike (`palm_strike`) | learn 1 point | Control and Spirit generation; alternate with Jab to maintain Flow. |
| Martial Artist | Centering (`centering`) | learn 1 point | Capped Spirit restoration and a short defensive window; generates no Flow. |

## Core passive choices

Only socketed, unlocked passives apply. A manual binding is optional. The per-rank values below apply through
rank five; each rank from six through ten adds half of that increment. Shared
Endurance counts once in each class catalog. See [rank progression](SKILL_SYSTEM.md#rank-progression).

| Class | Passive | Effect per rank through five |
| --- | --- | --- |
| Warrior | Battle Training (`battle_training`) | physical_damage: +0.05 flat, +0 proportional |
| Warrior | Iron Skin (`iron_skin`) | armor: +3 flat, +0 proportional |
| Warrior | Rage Flow (`rage_flow`) | resource_regeneration: +1 flat, +0 proportional |
| Warrior | Endurance (`endurance`) | max_health: +5 flat, +0 proportional |
| Warrior | Retaliatory Guard (`retaliatory_guard`) | Per rank: retaliate for 15% attack damage during Bulwark or War Cry; living attackers within physical sight and range only. |
| Warrior | Battle Reserves (`battle_reserves`) | Per rank: hit generators restore 1 extra resource once per cast. |
| Warrior | Sweeping Discipline (`sweeping_discipline`) | Per rank: area skills cost 4% less resource; total reduction capped at 50%. |
| Warrior | Cry Discipline (`cry_discipline`) | Per rank: successful skill buffs refund 1 resource, capped at half paid cost. |
| Ranger | Keen Eye (`keen_eye`) | critical_chance: +0.025 flat, +0 proportional |
| Ranger | Volley Training (`volley_training`) | physical_damage: +0.05 flat, +0 proportional |
| Ranger | Fleet Foot (`fleet_foot`) | movement_speed: +0 flat, +0.03 proportional |
| Ranger | Endurance (`endurance`) | max_health: +5 flat, +0 proportional |
| Ranger | Lone Marksman (`lone_marksman`) | Per rank: +5% direct damage when no other visible enemy is within 45 units of the target. |
| Ranger | Efficient Volley (`efficient_volley`) | Per rank: area volleys cost 4% less resource; reduction capped at 50%. |
| Ranger | Skirmisher (`skirmisher`) | Per rank: mobility grants 4% movement speed for two seconds. |
| Ranger | Binding Focus (`binding_focus`) | Per rank: +6% direct damage against targets already poisoned, burning or slowed. |
| Mage | Burning Soul (`burning_soul`) | fire_damage: +0.06 flat, +0 proportional |
| Mage | Frozen Heart (`frozen_heart`) | cold_damage: +0.06 flat, +0 proportional |
| Mage | Arcane Flow (`arcane_flow`) | resource_regeneration: +1 flat, +0 proportional, cooldown_reduction: +0.01 flat, +0 proportional |
| Mage | Endurance (`endurance`) | max_health: +5 flat, +0 proportional |
| Mage | Elemental Exposure (`elemental_exposure`) | Per rank: +6% direct damage against targets already poisoned, burning or slowed. |
| Mage | Storm Discipline (`storm_discipline`) | Per rank: lightning skills cost 4% less Mana; reduction capped at 50%. |
| Mage | Mana Recovery (`mana_recovery`) | Per rank: hit generators restore 1 extra Mana once per cast. |
| Mage | Blink Guard (`blink_guard`) | Per rank: mobility grants 4 armor for two seconds. |
| Rogue | Deadly Precision (`deadly_precision`) | critical_chance: +0.025 flat, +0 proportional, critical_damage: +0.04 flat, +0 proportional |
| Rogue | Venom Mastery (`venom_mastery`) | Per rank: +8% poison tick damage and +0.4s duration. |
| Rogue | Toxic Momentum (`toxic_momentum`) | Refund 1 Energy per rank when hitting poison; capped at half the paid cost. |
| Rogue | Energy Discipline (`energy_discipline`) | resource_regeneration: +0.8 flat, +0 proportional |
| Rogue | Opportunist (`opportunist`) | Per rank: +6% direct damage against a target with no other visible enemy within 45 units. |
| Rogue | Prepared Traps (`prepared_traps`) | Per rank: +10% trap damage, +3 radius and +0.5s lifetime. |
| Rogue | Elusive Steps (`elusive_steps`) | Mobility grants 4 armor per rank for 2 seconds. |
| Rogue | Endurance (`endurance`) | max_health: +5 flat, +0 proportional |
| Rogue | Control Exploit (`control_exploit`) | Per rank: +6% direct damage against targets already poisoned, burning or slowed. |
| Rogue | Finisher Discipline (`finisher_discipline`) | Per rank: Combo finishers cost 4% less Energy; reduction capped at 50%. |
| Martial Artist | Swift Hands (`swift_hands`) | attack_speed: +0 flat, +0.035 proportional |
| Martial Artist | Flowing Form (`flowing_form`) | Per rank: Flow lasts 0.3s longer. |
| Martial Artist | Spirit Discipline (`spirit_discipline`) | Jab / Palm Strike gain extra Spirit on positive hits; Spirit Burst / Turning Sweep cost less (minimum 1 before other discounts). Bonus: 1 per rank through five, +0.5 per later rank. |
| Martial Artist | Measured Sequence (`measured_sequence`) | Per rank: direct techniques deal +2% damage per current Flow. |
| Martial Artist | Iron Counter (`iron_counter`) | Per rank: Counter lasts +0.1s and retaliates for +8% damage. |
| Martial Artist | Thousand Hands (`thousand_hands`) | Multihit techniques refund 0.5 Spirit per rank per resolved hit. |
| Martial Artist | Fleet Stance (`fleet_stance`) | Mobility grants +4% speed per rank for 2 seconds. |
| Martial Artist | Endurance (`endurance`) | max_health: +5 flat, +0 proportional |
| Martial Artist | Patient Guard (`patient_guard`) | Per rank: a successful Counter restores 1 extra capped Spirit. |
| Martial Artist | Burst Discipline (`burst_discipline`) | Per rank: Spirit techniques cost 4% less resource; reduction capped at 50%. |

## Rank milestones

Dash, Teleport and Shadowstep have distinct cooldown steps at every rank. Their rank 1–5 cooldown factors are `(1, .975, .95, .9, .85)`. These are base ranked values before the existing cooldown-reduction and attack-speed modifiers.

| Skill | Rank 1 | Rank 2 | Rank 3 | Rank 4 | Rank 5 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Dash cooldown | 4s | 3.9s | 3.8s | 3.6s | 3.4s |
| Teleport cooldown | 5s | 4.875s | 4.75s | 4.5s | 4.25s |
| Shadowstep cooldown | 5s | 4.875s | 4.75s | 4.5s | 4.25s |

Ranks retain the existing nonlinear damage, cost, cooldown and duration tables, including the movement cooldowns above. Selected skills add mechanical breakpoints through data resolved by `at_rank()`, using the existing target selection and cast hooks.

| Skill | Fact | Rank 1 | Rank 3 | Rank 5 |
| --- | --- | ---: | ---: | ---: |
| Heavy Strike | area_of_effect | 0 | 12 | 20 |
| Piercing Shot | hits | 2 | 3 | 4 |
| Binding Arrow | area_of_effect | 14 | 21 | 28 |
| Lightning Orb | hits | 2 | 3 | 3 |
| Lightning Orb | chain_jumps | 1 | 1 | 2 |
| Arcane Pulse | area_of_effect | 38 | 47.5 | 57 |
| Crippling Cut | combo_gain | 1 | 2 | 2 |
| Venom Burst | area_of_effect | 35 | 42 | 52.5 |

## Attribute allocation

Attribute Points are separate from Skill Points. Level 1 earns zero; every later
level earns one. Earned = `max(level - 1, 0)`; available = earned minus allocated
Strength, Dexterity and Intelligence points. The current supported level range
is 1–40. Multi-level gains use the same derived budget; loading, dying and
returning to town do not grant points again.

Each allocated point adds **+1 of the selected attribute** through the existing
stat pipeline. Primary attributes retain their existing +0.5 base attack-power
conversion, including normal attribute and attack-power modifiers. Non-primary
attributes have no common attack-power conversion. Existing automatic growth,
equipment attributes, passives, Sets and Legendary effects keep their rules.
The following **additional allocation benefits** apply only to allocated points:

| Class | Strength | Dexterity | Intelligence |
| --- | --- | --- | --- |
| Warrior | +2 max HP, +0.25 armor | +0.002 crit chance | +1 max Rage |
| Ranger | +2 max HP | +0.002 crit chance | +0.1 Energy regeneration/sec |
| Mage | +2 max HP | +0.25 armor | +1 max Mana, +0.1 Mana regeneration/sec |
| Rogue | +2 max HP | +0.005 critical-damage multiplier | +0.1 Energy regeneration/sec |
| Martial Artist | +2 max HP, +0.25 armor | +0.002 attacks/sec | +1 max Spirit |
| Summoner | +2 max HP, +0.25 armor | +0.002 crit chance | +1 max Mana, +0.1 Mana regeneration/sec |
| Knight | +2 max HP, +0.25 armor | +0.002 crit chance | +1 max Resolve, +0.1 Resolve regeneration/sec |
| Barbarian | +2 max HP, +0.25 armor | +0.002 crit chance | +1 max Fury, +0.1 Fury regeneration/sec |
| Assassin | +2 max HP, +0.25 armor | +0.005 critical-damage multiplier | +1 max Energy, +0.1 Energy regeneration/sec |

Coefficients multiply allocated quantity as flat modifiers before existing
percent modifiers and caps. +0.002 crit chance means +0.2 percentage points
before modifiers, not 0.2% more damage. A +0.005 critical multiplier adds 0.005
to the multiplier (for example 1.5 → 1.505). Crit chance caps at 1; the existing
stat pipeline caps cooldown reduction at 0.75. These allocation bonuses do not
add resource-spending, proc or target-dependent damage formulas.

Open **B**, then select **Attributes** directly or press **]** once. Up/Down inspects an attribute. Enter
opens a pending one-point preview; Enter again confirms, Esc cancels. The preview
shows current allocations, cost, remaining budget and affected final before/after
stats. Common attribute and additional allocation contributions are labeled
separately. Capped/no-gain fields and values hidden by display rounding are
identified. Previewing does not spend points, consume RNG, emit events or save.
Confirmation rechecks live state, including budget and eligibility.

**R** opens free attribute-reset confirmation; Enter confirms, Esc cancels.
Reset affects allocations alone: Skill Points, learned ranks, skill slots,
equipment and currencies remain. Allocation/reset requires a living character
in town, equally for manual and Python commands. HP and resource keep their
current absolute amounts, clamped to the new maxima; these changes never heal
or refill. Existing town-return and load restoration still refill deliberately.

Allocations persist per character, with the unspent budget derived from level.
Malformed, duplicate and over-budget allocations are rejected. A required save
must succeed before success is reported; failure restores allocations, stats and
vitals. Unrelated valid changes remain eligible for normal autosave retry.

## Saved build presets

Each character can save at most **three** presets. A preset is a versioned build
recipe with a stable UUID, name, owning character/class, all three attribute
allocations, **every learned skill and rank** (including unequipped investments),
gem placements, rotations, four ordered quick bindings and current Talent allocations.
The recipe applies to the gems the character currently owns. Reapplying a preset
cannot duplicate gems, restore spent Ash or rewind a shape reroll. Optional equipment
capture records exact item IDs for nine slots, including empty slots. Available
point counters are recalculated.
Names are NFC-normalized and trimmed, 1–24 Unicode characters; controls/format
characters are rejected. Names must be unique per character ignoring case after
normalization. Names are never paths; all management targets stable IDs.

Build-only presets keep current equipment. Full equipment presets move the exact
currently owned items; they never restore old rolls or recreate missing items.
Presets never restore level/XP, currencies, consumables, HP,
resource, cooldowns, buffs, run/Trial history, Python code or runtime state.
They are not automatically applied on load or character selection. The panel
labels a recipe **matches current** when its attributes, complete learned ranks,
skill slots and captured Talents match, along with exact equipment slot IDs when
equipment was captured. Paragon is never captured or replaced.

**B → Presets** opens the directly selectable Presets section; **B → ] → ]**
is the keyboard equivalent. [ / ] cycles all seven Character sections: Overview,
Inventory, Skills, Attributes, Presets, Paragon and Talents.
Tab / Shift+Tab moves between focus areas. Up/Down selects. **N** enters a new name and saves the current build;
**F2** renames the selected recipe. Text input supports Unicode; Backspace removes
a character, Enter submits, Esc cancels. Saving/renaming does not change the active
build. **Enter** previews application, Enter again confirms, Esc cancels. **O**
previews overwrite with the current build; **Delete** previews deletion. Both
require a second Enter; Esc cancels. Up/Down scrolls complete pending differences,
including unequipped ranks and every affected final stat. During new-name entry
or overwrite confirmation, **F3** switches **Build only / Build + Equipment**
(default Build only). The apply preview uses **F4** to switch **Full preset /
Build only** (default Full). Full application never silently skips missing gear.

All management mutations and application require a living character in town.
Read-only inspection and application preview are available elsewhere. Preview
uses current canonical item state, existing persistent modifiers and the normal
committed-build transient policy. Build only uses current gear; Full uses captured
exact equipment when present. It shows attribute/rank/skill-slot changes, remaining
budgets, final before/after stats, equipment slots/current targets/source and final
locations, items to unequip, item comparisons, Set thresholds and exact rejection
reasons. Python scripts stay current. Preview
does not mutate, use RNG, emit events, save or alter pending-save revisions.
Stat changes are factual values, not equivalent DPS percentages or build scores.

Application validates ownership/class, stable content IDs, current level/unlocks,
rank limits, free starter grants, the full attribute/skill investments, board layout and four quick bindings
and duplicate-skill restrictions before changing anything. Current skill costs
are reused from SkillBook: free starters begin at rank one, other learning and
ranks 2–5 cost one point and ranks 6–10 cost 2/2/3/3/4 points, with two Skill Points earned per
level including level one. Reallocation uses the whole earned budget, so spare
unspent points are unnecessary. Free rank-one starter grants remain legal below
their unlock level in their original default slots; learning/upgrading or moving
locked skills does not bypass unlock rules. Casting retains normal level locks.

Apply constructs one complete build and calculates final stats once, then saves
transactionally before reporting success. Failure restores the previous recipes,
active allocations/ranks/slots, equipment, inventory and stash positions, equipment
revision, derived stats and exact current vitals. Rejected
operations are not replayed by autosave; unrelated valid pending changes can
still retry. HP/resource retain their current absolute amounts and clamp once
to the new maxima. Cooldowns remain; dependent temporary Set/Legendary/sequencing/class
state follows the existing successful build-change lifecycle, after persistence.
No equip proc, duration refresh, duplicate power activation or free healing occurs. Existing
manual skill changes/respec reset class-mechanic state and certain temporary
mechanic effects; presets do not add a cooldown reset or repeat that reset.
Existing deliberate load/town restoration is unchanged.

Full application searches only this character's equipped, carried and stashed
items by canonical ID. Displaced gear uses carried inventory first, then stash,
in equipment-slot order and lowest free storage position. Incoming items are
reserved before placement; full inventory/stash swaps and ring cycles need no
temporary free slot. If the complete final arrangement cannot fit, reject before
mutation. Protection remains unchanged and does not lock equipment. Enhancing or
rerolling the same canonical item changes its current preview/application state.
Sale/salvage/deletion leaves an explanatory missing reference; no replacement is
chosen. Rename leaves item IDs intact; deletion removes only the recipe.

Recipes without captured equipment apply builds only; explicitly capturing all
empty slots instead records an empty equipment arrangement. Older recipes without
Talent data preserve current Talents. Explicitly captured empty Talents clears
them. Saving and applying never duplicate items or restore old rolls.

Structurally corrupt recipes are rejected. Well-formed recipes with unsupported
versions, unknown skills or invalid investments stay inspectable with specific
reasons and cannot partially apply. Rename, delete or explicit overwrite can
manage them. Unicode font coverage and IME behavior depend on the host.

## Equipment and Legendary choices

| ID / class | Skill and tags | Trigger and effect | Tactical choice |
| --- | --- | --- | --- |
| `binding_cover` / Ranger | Binding Arrow group control; projectile/status/area | Binding Arrow selects at least two visible victims: +25 armor for 2 seconds | Group targets before retreating or spending the protection window |
| `pulse_reserves` / Mage | Arcane Pulse close-range generation; generator/arcane/area | Arcane Pulse selects at least two visible victims: +5 Mana regeneration/second for 3 seconds | Enter range for group generation, then spend or retreat during regeneration |

Both use existing MULTI_BUFF after-cast hooks, work at rank one, and retain the
class's existing armor/accessory/weapon eligibility. Higher rank area/control or
cooldown affects opportunities; the power magnitude and duration stay fixed.
Each power ID contributes once even across duplicate equipped items. Recasts
replace/refresh the one named effect; distinct ordinary modifiers add through the
existing stat system. These buffs emit no damage requests or recursive casts,
and only authoritative direct casts activate them. Existing fog-filtered victim
selection is retained. Unequipping removes the power effect through normal sync.
Neither power grants ranks, points or slots. Extraction, library application and
transaction rules are unchanged. Owned IDs and rolls remain exact on load.


All classes can use eligible equipment and class-compatible powers from the
[Legendary catalog](../../API_REFERENCE.md#legendary-power-catalog). Duplicate
power IDs activate once. [Equipment Sets](SETS.md) add cumulative equipped-piece
thresholds; stashed items contribute no stats, Set counts or powers. The 60-slot
character stash is separate from 30 carried slots. Withdraw before manual equip;
Full presets can resolve exact items across equipment, carried inventory and stash.

## Sequencing and positioning

Each class has an optional sequencing active/passive pair. These actives unlock
at level 8 and use normal ranks 1–10, mastery costs and the shared gem board. Costs, damage
and windows below are rank-one nominal values; Build/API views show current ranked
and effective values. These are optional choices, with no additional grants or
Skill Point income.

| Class | Active: ID / name | Target; cost; CD; reach / effect | Passive: ID / name and exact contract |
| --- | --- | --- | --- |
| Warrior | `pressing_advance` / Pressing Advance | single; 18 resource; 5s; range 35, radius 0; 0.65× physical, 2 hit(s). Validated short approach and two physical hits. Bulwark or War Cry enables Tempered Rhythm cost relief. | `tempered_rhythm` / Tempered Rhythm: Heavy Strike / Pressing Advance cost 4% less per rank through five, 2% thereafter while owned Bulwark or War Cry is active. Shared discount cap 50%; other buffs/actions excluded. |
| Ranger | `spacing_shot` / Spacing Shot | single; 16 resource; 2.5s; range 150, radius 0; 1.1× physical, 1 hit(s). One physical shot; +50% direct damage at least 75 units away. Reposition enables Ranging Discipline. | `ranging_discipline` / Ranging Discipline: Aimed Shot / Spacing Shot cost 4% less per rank through five, 2% thereafter during owned Reposition firing window. Shared discount cap 50%; Dash, walking and Evade excluded. |
| Mage | `thermal_exchange` / Thermal Exchange | single; 20 resource; 4s; range 130, radius 0; 0.8× cold, 1 hit(s). Cold hit: +80% direct damage against an existing burn, then 40% slow. Sequence after Flame Wave. | `spell_conservation` / Spell Conservation: Positive primary Ice Lance / Thermal Exchange hit on pre-existing burn refunds 1 Mana per rank through five, 0.5 thereafter, once per authoritative cast; cap half paid cost. No burn ticks, secondary procs or empty casts. |
| Rogue | `venom_throw` / Venom Throw | single; 22 resource; 4.5s; range 80, radius 0; 0.8× poison, 1 hit(s). Ranged Combo finisher; spends all points for +75% damage per point. Applies no poison; Poison Blade prepares it. | `poison_extension` / Poison Extension: Positive primary Finisher / Venom Burst / Venom Throw hit extends pre-existing owned poison by 0.2s per rank through five, 0.1s thereafter; only toward 6s remaining; longer poison is unchanged. Once per victim/cast. No new poison, ticks or secondary procs. |
| Martial Artist | `turning_sweep` / Turning Sweep | direction; 16 resource; 4s; range 40, radius 0; 0.9× physical, 1 hit(s). Forward physical cone; consumes Flow for +35% damage per point. Counter Cadence reduces cost during Counter readiness. | `counter_cadence` / Counter Cadence: Flurry / Turning Sweep cost 4% less per rank through five, 2% thereafter while owned Counter is ready. Shared discount cap 50%; no Counter refresh, retaliation or Evade trigger. |
| Summoner | `directed_ward` / Directed Ward | self; 20 resource; 9s; range 0, radius 0; 2s: attack_speed +25%, movement_speed +20%. Existing living owned Guard/Spirit gain +25% attack speed and +20% movement speed for ranked duration; no owner buff, heal, summon or order change. | `paired_binding` / Paired Binding: Spirit Ward / Directed Ward cost 4% less per rank through five, 2% thereafter only with both learned Summon Guard and Summon Spirit equipped. Shared discount cap 50%; no summon discount or minion proc. |
| Knight | `resolve_wave` / Resolve Wave | direction; 20 resource; 5s; range 40, radius 0; 1.1× physical, 1 hit(s). Forward Resolve-funded physical cone and 30% slow; no Guard or zone. Sanctuary Momentum rewards staying inside Sanctuary. | `sanctuary_momentum` / Sanctuary Momentum: Judgment / Resolve Wave cost 4% less per rank through five, 2% thereafter inside owned active Sanctuary with Sanctuary equipped. Shared discount cap 50%; outside zone, Guard and hazards excluded. |
| Barbarian | `fury_surge` / Fury Surge | self; 20 resource; 8s; range 0, radius 0; 2s: attack_speed +20%, movement_speed +20%. Spend Fury for a short +20% attack/movement speed window; no attack-power or mitigation bonus. Can consume Calm Cycle. | `calm_cycle` / Calm Cycle: Positive Fury Strike outside Berserk readies one 2s token. Next paid Heavy Swing / Ground Slam / Fury Surge outside Berserk consumes it, refunding 0.8 Fury per rank through five, 0.4 thereafter; cap half paid cost. Refresh replaces token; no secondary hit or Evade trigger. |
| Assassin | `prepared_dart` / Prepared Dart | single; 14 resource; 3s; range 90, radius 0; 0.9× physical, 1 hit(s). Physical ranged preparation hit: requires the owned Mark target still preparing. Never consumes or extends Mark; Measured Step enables Mobile Preparation. | `mobile_preparation` / Mobile Preparation: Successful Measured Step opens one refreshable 2s window: Patient Mark / Prepared Dart cost 4% less per rank through five, 2% thereafter. Shared discount cap 50%; no Mark duration change; walking and Evade excluded. |

Each passive affects an existing skill; mixing with core skills is supported independently
of owning any Legendary power or Set. Ordinary Attack remains the existing
rank-one fallback when its starter is unequipped; explicit casts need a socketed active gem.

| Class | Build direction / board-space tradeoff |
| --- | --- |
| Warrior | Short advancing multi-hit pressure under Bulwark versus stationary Heavy Strike burst; the cost-relief passive occupies a cell that could support another attack. |
| Ranger | Maintain 75-unit shot spacing through Binding Arrow and Reposition versus Aimed Shot burst; efficiency replaces a second damaging skill. |
| Mage | Ignite with Flame Wave, then cold conversion with Thermal Exchange versus repeated Ice Lance; the refund passive competes for space with another direct spell or support. |
| Rogue | Prepare owned poison and spend Combo at range versus melee finishers/area poison; extension replaces another generator/finisher. |
| Martial Artist | Counter readiness followed by a forward Flow spender versus multihit Flurry; reserve Spirit for timing and compare generator and efficiency footprints. |
| Summoner | Temporarily accelerate an existing mixed Guard/Spirit group versus owner Bolt/Ward; Paired Binding requires both summon gems and competes for space with owner offense. |
| Knight | Positional Sanctuary then forward Resolve spending versus direct Judgment/frontal Guard; cost relief occupies a passive gem cell. |
| Barbarian | Alternate Fury Strike and paid attacks/speed spending outside Berserk versus vulnerable attack-power windows; Calm Cycle takes board space that could strengthen an area attack. |
| Assassin | Spend Energy on the preparing target at range after Measured Step versus save Energy for ready-Mark Precision; the passive displaces an equipped strike, with ordinary Cut still available. |

## Talents and Paragon

Talents add class-specific conditions to existing skills without occupying a
board cell. Points arrive at levels 20/24/28/32/36/40; each class has two three-node
paths costing 1/1/2 points. Six points cannot complete both paths. Preview before
allocation or a free town reset. New presets capture Talents in both capture
modes. See [Talent rules and observations](../../SCRIPTING.md#class-talents).

Paragon unlocks at character level 40. Eligible XP then earns one point per
Paragon level, up to 20 points across four bounded stat nodes; unlocking the
system itself grants no points. It is separate from the 39-point attribute
budget and 80-point Skill budget. Presets preserve current Paragon.
See [Paragon progression](PROGRESSION.md#paragon).
