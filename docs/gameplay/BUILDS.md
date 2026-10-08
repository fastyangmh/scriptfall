# Current class builds and rank milestones

All nine playable classes retain their resources, level caps and exactly four equipped active/passive slots. Existing starter IDs are free rank-one grants; new actives and passives cost one point to learn. Ranks 2–5 cost one point; ranks 6–10 cost 2/2/3/3/4 points at levels 21/25/30/35/40. Respec in town is free and restores the historical starter build. Static definitions remain Python data; current save schema is 16. [Equipment Sets](SETS.md) add class-specific equipped thresholds.

## Active roster

`ClassDefinition.skills` remains the historical free starter tuple for point-budget and save compatibility. `active_skills` is the complete active roster; the skill-book catalog additionally contains passives. New skills are listed as unlearned, never auto-equipped.

| Class | Active skill | Grant | Rank-one behavior |
| --- | --- | --- | --- |
| Warrior | Slash (`slash`) | free starter | single / range 18, area 0, 1x attack; cost 0, cooldown 0.6s. |
| Warrior | Whirlwind (`whirlwind`) | free starter | around_player / range 0, area 45, 1.5x attack; cost 20, cooldown 3s. |
| Warrior | Charge (`charge`) | free starter | single / range 80, area 0, 1.8x attack; cost 15, cooldown 5s. |
| Warrior | War Cry (`war_cry`) | free starter | self / range 0, area 0, 0x attack; cost 20, cooldown 10s. |
| Warrior | Cleave (`cleave`) | learn 1 point | Wide melee sweep; successful casts generate Rage once, regardless of victim count. |
| Warrior | Heavy Strike (`heavy_strike`) | learn 1 point | 35% more direct damage while a skill buff is active. Rank 3/5 gain splash radius. |
| Warrior | Bulwark (`bulwark`) | learn 1 point | Armor window; Retaliatory Guard punishes incoming visible attackers. |
| Warrior | Rally (`rally`) | learn 1 point | Restore capped Rage and open a short attack-speed window. |
| Ranger | Basic Shot (`basic_shot`) | free starter | single / range 160, area 0, 1x attack; cost 0, cooldown 0.6s. |
| Ranger | Multishot (`multishot`) | free starter | direction / range 160, area 0, 0.8x attack; cost 20, cooldown 2s. |
| Ranger | Dash (`dash`) | free starter | position / range 70, area 0, 0x attack; cost 10, cooldown 4s. |
| Ranger | Rain of Arrows (`rain_of_arrows`) | free starter | position / range 160, area 48, 1.8x attack; cost 25, cooldown 6s. |
| Ranger | Aimed Shot (`aimed_shot`) | learn 1 point | Long-range burst rewards isolated targets through Lone Marksman. |
| Ranger | Piercing Shot (`piercing_shot`) | learn 1 point | Narrow corridor volley; rank 3/5 add a hit per victim. |
| Ranger | Binding Arrow (`binding_arrow`) | learn 1 point | Small slowing splash; rank 3/5 widen the control area. |
| Ranger | Reposition (`reposition`) | learn 1 point | Move to clear discovered floor and open a brief firing window. |
| Mage | Fireball (`fireball`) | free starter | single / range 160, area 12, 1x attack; cost 5, cooldown 0.6s. |
| Mage | Frost Nova (`frost_nova`) | free starter | around_player / range 0, area 55, 0.8x attack; cost 25, cooldown 4s. |
| Mage | Teleport (`teleport`) | free starter | position / range 80, area 0, 0x attack; cost 15, cooldown 5s. |
| Mage | Chain Lightning (`chain_lightning`) | free starter | single / range 160, area 0, 1.5x attack; cost 20, cooldown 5s. |
| Mage | Flame Wave (`flame_wave`) | learn 1 point | Cone ignition; one refreshable burn ticks each second without critical strikes. |
| Mage | Ice Lance (`ice_lance`) | learn 1 point | 60% more direct damage against already slowed targets. |
| Mage | Lightning Orb (`lightning_orb`) | learn 1 point | Repeated hits along a short chain; rank 3 adds a hit, rank 5 a bounce. |
| Mage | Arcane Pulse (`arcane_pulse`) | learn 1 point | Close-range Mana generation requires a hit; rank 3/5 widen its area. |
| Rogue | Quick Strike (`quick_strike`) | free starter | Successful hit generates one Combo Point (cap 3). |
| Rogue | Fan of Knives (`fan_of_knives`) | free starter | Physical damage around the player. |
| Rogue | Shadowstep (`shadowstep`) | free starter | Approach a visible target along clear discovered geometry. |
| Rogue | Finisher (`finisher`) | free starter | Requires and spends all Combo Points; +75% damage per point. |
| Rogue | Poison Blade (`poison_blade`) | free starter | Single poison effect; ticks each second, refreshes duration without stacking. |
| Rogue | Poison Trap (`poison_trap`) | free starter | Place on visible discovered floor; arms in 0.5s; finite ranked lifetime; maximum two traps. |
| Rogue | Crippling Cut (`crippling_cut`) | learn 1 point | Slow a target and generate Combo; rank 3 generates two points. |
| Rogue | Venom Burst (`venom_burst`) | learn 1 point | Spend Combo Points on nearby targets and refresh poison; rank 3/5 widen the burst. |
| Martial Artist | Jab (`jab`) | free starter | Successful hit generates Spirit; alternate techniques to gain Flow. |
| Martial Artist | Roundhouse Kick (`roundhouse`) | free starter | Nearby enemies take physical damage; alternating hits build Flow. |
| Martial Artist | Dash Strike (`dash_strike`) | free starter | Validated approach followed by a strike. |
| Martial Artist | Counter (`counter`) | free starter | Next incoming hit within the window deals 35% damage; retaliate against a visible attacker. |
| Martial Artist | Flurry (`flurry`) | free starter | Three resolved hits; Flow adds 8% damage per point. |
| Martial Artist | Spirit Burst (`spirit_burst`) | free starter | Requires Flow; consumes all Flow for +35% damage per point. |
| Martial Artist | Palm Strike (`palm_strike`) | learn 1 point | Control and Spirit generation; alternate with Jab to maintain Flow. |
| Martial Artist | Centering (`centering`) | learn 1 point | Capped Spirit restoration and a short defensive window; generates no Flow. |

## Passive roster

Only equipped, unlocked passives apply. Hook magnitudes scale by learned rank. Shared Endurance counts once in each class catalog.

| Class | Passive | Factual effect per rank |
| --- | --- | --- |
| Warrior | Battle Training (`battle_training`) | physical_damage: +0.05 flat, +0 proportional |
| Warrior | Iron Skin (`iron_skin`) | armor: +3 flat, +0 proportional |
| Warrior | Rage Flow (`rage_flow`) | resource_regeneration: +1 flat, +0 proportional |
| Warrior | Endurance (`endurance`) | max_health: +5 flat, +0 proportional |
| Warrior | Retaliatory Guard (`retaliatory_guard`) | Per rank: retaliate for 15% attack damage during a defensive skill buff; visible attackers only. |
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
| Martial Artist | Spirit Discipline (`spirit_discipline`) | Per rank: Jab generates +1 Spirit; Spirit Burst costs 1 less. |
| Martial Artist | Measured Sequence (`measured_sequence`) | Per rank: direct techniques deal +2% damage per current Flow. |
| Martial Artist | Iron Counter (`iron_counter`) | Per rank: Counter lasts +0.1s and retaliates for +8% damage. |
| Martial Artist | Thousand Hands (`thousand_hands`) | Multihit techniques refund 0.5 Spirit per rank per resolved hit. |
| Martial Artist | Fleet Stance (`fleet_stance`) | Mobility grants +4% speed per rank for 2 seconds. |
| Martial Artist | Endurance (`endurance`) | max_health: +5 flat, +0 proportional |
| Martial Artist | Patient Guard (`patient_guard`) | Per rank: a successful Counter restores 1 extra capped Spirit. |
| Martial Artist | Burst Discipline (`burst_discipline`) | Per rank: Spirit techniques cost 4% less resource; reduction capped at 50%. |

## Rank milestones

Dash, Teleport and Shadowstep have distinct cooldown steps at every rank. Their cooldown factors are `(1, .975, .95, .9, .85)`; costs and movement behavior retain their prior tables. These are base ranked values before the existing cooldown-reduction and attack-speed modifiers.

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

## Fixture inventory

All fixtures explicitly declare four slots, rank targets, generated equipment, one deduplicated power, a standalone public Python script and expected mechanic use. They begin at level 20 with level-37 equipment generated using per-slot seeds 100–108. Equipment and every affix roll are recorded in the measurement JSON (generated evidence removed; see reproduction commands). These are benchmark fixtures, not fresh-character progression or build rankings.

| Fixture | Four slots (rank targets in order) | Power | Strategy/mechanic | Scenario |
| --- | --- | --- | --- | --- |
| [warrior_whirlwind](../../scripts/examples/warrior_whirlwind.py) | cleave R3, whirlwind R5, battle_reserves R3, sweeping_discipline R3 | whirlwind_echo | Rage generation and area spending | group |
| [warrior_burst](../../scripts/examples/warrior_burst.py) | cleave R3, heavy_strike R5, rally R3, battle_reserves R3 | rallied_impact | Rally window before heavy impact | group |
| [warrior_defensive](../../scripts/examples/warrior_defensive.py) | slash R3, bulwark R5, retaliatory_guard R3, iron_skin R3 | iron_fortress | Armor window and visible-attacker retaliation | reactive |
| [ranger_crit](../../scripts/examples/ranger_crit.py) | basic_shot R3, aimed_shot R5, keen_eye R3, lone_marksman R3 | splitting_arrows | Isolated priority targets and burst | single |
| [ranger_aoe](../../scripts/examples/ranger_aoe.py) | basic_shot R3, multishot R5, piercing_shot R3, efficient_volley R3 | endless_volley | Narrow corridor multihit versus wide volley | group |
| [ranger_mobility](../../scripts/examples/ranger_mobility.py) | basic_shot R3, binding_arrow R5, reposition R3, skirmisher R3 | moving_sights | Slow, reposition, then attack in a primed window | group |
| [mage_fire](../../scripts/examples/mage_fire.py) | fireball R3, flame_wave R5, burning_soul R3, elemental_exposure R3 | lasting_embers | Maintain burn on visible groups | group |
| [mage_frost](../../scripts/examples/mage_frost.py) | fireball R3, frost_nova R5, ice_lance R3, elemental_exposure R3 | frozen_heart | Establish slow before Ice Lance payoff | group |
| [mage_lightning](../../scripts/examples/mage_lightning.py) | arcane_pulse R3, lightning_orb R5, chain_lightning R3, storm_discipline R3 | chain_reaction | Close-range Mana generation and multi-target chains | group |
| [rogue_crit](../../scripts/examples/rogue_crit.py) | crippling_cut R3, finisher R5, shadowstep R3, deadly_precision R3 | assassins_edge | Generate Combo, approach priority victim, spend | single |
| [rogue_poison](../../scripts/examples/rogue_poison.py) | poison_blade R3, venom_burst R5, venom_mastery R3, toxic_momentum R3 | lingering_venom | Maintain poison and spend Combo to spread it | group |
| [rogue_trap](../../scripts/examples/rogue_trap.py) | poison_trap R3, crippling_cut R5, venom_burst R3, prepared_traps R3 | prepared_ambush | Prepare a trap, control approach, spread poison | group |
| [martial_flurry](../../scripts/examples/martial_flurry.py) | jab R3, palm_strike R5, flurry R3, thousand_hands R3 | flowing_fists | Alternate generators, sustain Flow, spend multihits | single |
| [martial_counter](../../scripts/examples/martial_counter.py) | jab R3, counter R5, palm_strike R3, patient_guard R3 | counter_rhythm | Watch nearby threats, arm Counter, restore Spirit on success | reactive |
| [martial_spirit](../../scripts/examples/martial_spirit.py) | jab R3, palm_strike R5, spirit_burst R3, centering R3 | centered_force | Build Flow, center for Spirit, consume Flow burst | group |

The lightning fixture uses five dummies to exercise the added chain bounce; other group fixtures use three. Reactive fixtures add an ordinary, visible sparring attacker. Ordinary attack remains available even when its starter skill is unequipped, including four-passive loadouts.

## Equipment and powers

The original twenty base items remain usable across classes. Generic attack, primary stats, speed, crit, cooldown, resources and defenses continue to support these builds. Venomous adds poison damage on offensive items; Charged adds lightning damage on the existing intelligence-compatible pool. Both use the existing three-tier affix generation and reroll system. Periodic damage snapshots attack-derived potency; the current elemental damage bonus resolves through the shared damage pipeline, once.

Additional powers: Rallied Impact primes a damaging cast after Rally; Moving Sights primes after Reposition; Lasting Embers extends burn; Shadow Opportunity primes after Shadowstep; Centered Force primes after Centering. Priming is consumed by the next damaging cast, including ordinary attack. Strategies can stop automatic pursuit before setup to preserve that window for a chosen spender. Existing extraction/library/application/crafting and persistence own all powers.

## Timing and metrics

Poison and burn each retain one refreshable stack, replacing potency/duration and preserving the tick phase. Effects expire on simulation time with a final boundary tick; periodic ticks cannot crit and consume no RNG. Slow refreshes. Traps remain bounded at two, with existing geometry, arming and fog rules. Flow and Combo caps remain three. Retaliation uses direct damage requests rather than recursively entering the incoming-hit hook and never responds to hidden attackers.

`resource_spent` is gross paid cast cost; `resource_generated` is capped explicit restoration from casts/class mechanics, excluding passive continuous regeneration. `resource_used` remains net cast depletion. Status uptime counts at least one affected dummy, not victim-seconds. Explicit conditional passive hooks count as `passive_triggers`; continuous modifiers use `passive_casts`. Legendary activation counts are per distinct resolved cast modification; continuous proximity armor is excluded. Values are factual and are not normalized across different scenarios.

Visible enemy views expose attack range (`reach`) and remaining attack cooldown, without prediction or hidden observations. Skill definitions/next-rank views expose rank-resolved fields before powers; readiness shares authoritative passive cost resolution. The detached Programming Window architecture is unchanged.

## Reproduce

```sh
.venv/bin/python -m tools.strategy_measurements
.venv/bin/python -m tools.campaigns
.venv/bin/python -m tools.save_audit /path/to/copied-save.db
.venv/bin/python -m tools.run_tests
.venv/bin/python tools/programming_acceptance.py --controller tools/native_content_controller.py
```

## Attribute allocation (F1)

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

Coefficients multiply allocated quantity as flat modifiers before existing
percent modifiers and caps. +0.002 crit chance means +0.2 percentage points
before modifiers, not 0.2% more damage. A +0.005 critical multiplier adds 0.005
to the multiplier (for example 1.5 → 1.505). Crit chance caps at 1; the existing
stat pipeline still caps cooldown reduction at 0.75. F1 adds no resource-spending,
proc or target-dependent damage formula. Tuning is provisional; initialized
same-build training comparisons do not establish natural progression balance.

Open **B Build**, then **Tab Attributes**. Up/Down inspects an attribute. Enter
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
Native and frozen Attributes/Programming Window interaction acceptance is
pending because this development environment has no usable display.

Schema 12 persists stable attribute-ID allocations per character. Supported old
saves initialize all three allocations to zero and derive their level budget;
there is no redundant persisted unspent counter or repeated grant. Zero
allocation preserves prior gameplay values. Corrupt, malformed, duplicate-ID
and over-budget saved allocations are rejected. Allocation/reset reports success
only after the required transactional save succeeds; failed saves roll back
allocations, stats and vitals, while unrelated pending valid state remains
eligible for the usual autosave retry. Commands and observation snapshots retain
the existing deferred tick/callback boundaries.

## Saved build presets (F1.1)

Each character can save at most **three** presets. A preset is a versioned build
recipe with a stable UUID, name, owning character/class, all three attribute
allocations, **every learned skill and rank** (including unequipped investments),
and four ordered active/passive slots. F24 optionally adds exact equipped item IDs
for the existing nine slots; empty slots are captured too. Available point counters are recalculated.
Names are NFC-normalized and trimmed, 1–24 Unicode characters; controls/format
characters are rejected. Names must be unique per character ignoring case after
normalization. Names are never paths; all management targets stable IDs.

Build-only presets keep current equipment. Full equipment presets move the exact
currently owned items; they never restore old rolls or recreate missing items.
Presets never restore level/XP, currencies, consumables, HP,
resource, cooldowns, buffs, run/Trial history, Python code or runtime state.
They are not automatically applied on load or character selection. The panel
labels a recipe **matches current** only while its actual allocations, complete
learned ranks and slots match the character's build, plus exact equipment slot IDs
when equipment was captured.

**B Build → Tab Attributes → Tab Presets** opens the panel; the next Tab returns
to Skills. Up/Down selects. **N** enters a new name and saves the current build;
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
rank limits, free starter grants, the full attribute/skill investments, four slots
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
to the new maxima. Cooldowns remain; dependent temporary Set/Legendary/F19/class
state follows the existing successful build-change lifecycle, after persistence.
No equip proc, duration refresh, duplicate power activation or free healing occurs. Existing
manual skill changes/respec reset class-mechanic state and certain temporary
mechanic effects; presets do not add a cooldown reset or repeat that reset.
Existing deliberate load/town restoration is unchanged.

F24 full application searches only this character's equipped, carried and stashed
items by canonical ID. Displaced gear uses carried inventory first, then stash,
in equipment-slot order and lowest free storage position. Incoming items are
reserved before placement; full inventory/stash swaps and ring cycles need no
temporary free slot. If the complete final arrangement cannot fit, reject before
mutation. Protection remains unchanged and does not lock equipment. Enhancing or
rerolling the same canonical item changes its current preview/application state.
Sale/salvage/deletion leaves an explanatory missing reference; no replacement is
chosen. Rename leaves item IDs intact; deletion removes only the recipe.

Schema **16** remains current. The schema-13 table already has generic JSON:
F24 adds an optional `equipment` list of `(slot, canonical ID, display name)`
entries to the version-1 payload. An absent field means Build only; an empty list
means captured equipment with all slots empty. Old payloads remain exact and need
no migration, resave or retroactive capture. No ORM column, foreign key or SQL
layout changed; missing references intentionally outlive owned items.

Schema **13** adds a dedicated per-character preset table; older saves initialize
with no presets and preserve their active build. Structurally corrupt records
are rejected under normal save corruption handling. Well-formed recipes with
unknown/removed skills, unsupported payload versions or currently invalid
allocations/ranks remain stored with specific invalid reasons; application is
blocked without dropping content or partially altering the build. Rename/delete
and explicit overwrite can manage these recipes. This is not a promise to read
arbitrary future database schemas. Native/frozen naming, focus and Continue
acceptance remains pending where no usable desktop display is available.

Unicode labels use an installed broad-coverage font when available. Glyph
coverage depends on the host's installed fonts; Chinese/Latin name rendering
has offscreen coverage, while native IME/focus acceptance remains pending.

## F2 targeted Legendary additions

| ID / class | Gap and tags | Trigger and effect | Tactical choice |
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
transaction rules are unchanged. Owned IDs/rolls remain exact on load; adding two
eligible entries intentionally changes future random power selection while
retaining RNG ownership, deterministic identical inputs and rarity probabilities.

## Summoner builds and attributes (F4)

The foundational [Summoner core](CLASS_MECHANICS.md#summoner-core-f4) has four
actives and three passives; F19 brings the current roster to five and four. Spirit Bolt and Summon Guard are free level-one grants; the other skills
use ordinary point costs and four shared slots. An example guard build equips
Spirit Bolt, Summon Guard, Bound Vigor and Spirit Ward. A mixed build equips
Spirit Bolt, Summon Guard, Summon Spirit and Spirit Training. These are legal
examples, not optimal-build recommendations or human balance certification.

Each allocated point adds its common +1 attribute. Allocated Strength additionally
adds +2 maximum HP and +0.25 armor; Dexterity adds +0.2 percentage points critical
chance; Intelligence adds +1 maximum Mana and +0.1 Mana/second. Intelligence also
gets the common primary conversion of +0.5 attack power. Only allocated points
receive these extra class contributions. The five previous profiles are unchanged.
Minions inherit the documented permanent HP/attack/armor consequences once.

Source skills must remain equipped and valid. Successful removal/reset/preset
application dismisses dependent minions; applying a preset never summons anything.
Presets preserve earned/current Paragon, and failed saves restore the previous
build and minions. Rank scaling, spawn rejection, resource costs and cooldowns
remain authoritative. Summoner uses generic class/build storage introduced before
current schema 16; the class addition required no migration;
active minion runtime is transient.

For an early build keep the free rank-one Bolt/Guard slots: the
[guard starter](../../scripts/examples/summoner_guard_starter.py) needs nothing
else. At level three, the [mixed tactical policy](../../scripts/examples/summoner_mixed_tactical.py)
uses Bolt/Guard/Spirit/Training, with two ordinary learn purchases. Both examples
require you to configure the declared slots; neither changes your build. Ordinary
HP/attack/armor gear can affect summons through permanent owner stats, while
owner combat powers and elemental/critical/speed bonuses do not transfer. Generic
equipment compatibility does not grant off-class combat powers. F11 adds two
dedicated Summoner powers, described in the [Legendary mechanics](CLASS_MECHANICS.md#f11-dedicated-legendary-mechanics).


## Equipment stash (F6.1)

Character Stash stores 60 equipment instances per character, separate from the
30 carried slots. Town chest transfers preserve stable IDs and every roll,
enhancement, Legendary power and Set membership. Stashed items do not contribute
stats, Set counts or powers. Withdraw before equipping or using carried-item
services; deposit never unequips and withdrawal never switches equipment. Build
presets retain their allocations/skills behavior and support opt-in exact gear capture (F24).
See [organization, access and Python rules](../../SCRIPTING.md#inventory-organization-and-character-stash).

## Knight (F8)

Knight started with four actives and three passives; F19 brings the current roster
to five actives and four passives. Two starter rank-one grants remain free. It uses the
existing rank 1–10 gates, four shared slots, allocation/Paragon rules and three
character-owned presets. See [the complete Knight contracts](CLASS_MECHANICS.md#knight-core-f8)
for exact rank values, directional eligibility, attribute benefits and lifecycle.

## Barbarian (F9)

The original four actives and three passives, plus the F19 active/passive additions,
share four slots, ranks 1–10,
attributes, three atomic presets and bounded Paragon. Controlled spending:
Fury Strike / Heavy Swing / Measured Fury / Thick Hide. Berserk offense (level
five): Fury Strike / Heavy Swing / Berserk / Reckless Power. See the
[complete Fury, rank, attribute and lifecycle contracts](CLASS_MECHANICS.md#barbarian-core-f9).
F11 adds Berserk Economy for burst-window Fury spending and Measured Slam for
controlled spending outside Berserk. Tempered Fury and the F26 alternative Set
are available through current class-matched Set drops.

## Assassin (F10)

Foundational actives: Assassin Cut, Patient Mark, Precision Strike, Measured Step.
Foundational passives: Patient Focus, Energy Reserve, Light Footwork. F19 adds
Prepared Dart and one passive, bringing the current roster to five/four. Two legal free starter
grants; normal four shared slots, ranks 1–10, attributes, presets and Paragon.
See [the complete Energy/mark/build contract](CLASS_MECHANICS.md#assassin-core-f10).
Prepared marks are transient and cancel only after successful build persistence.
F11 adds Patient Followthrough for ready-Mark followups and Measured Reserves
for Measured Step Energy recovery. Wayfarer and its F26 alternative are current
class Sets; native/frozen owner acceptance remains pending.

## F11 Legendary build directions

Each later class has two dedicated catalog powers and can now obtain eligible
class/type/level Legendary drops through the ordinary loot pipeline. Extraction
uses the existing town service/library rules. Unsupported restricted tables retain
an ordinary Rare fallback. The prior acquisition gap is preserved as a baseline
finding in [the review](../reviews/2026-10-07/REPORT.md); see the
[maintenance record](../reviews/2026-10-07/MAINTENANCE.md) for the correction.

Summoner can coordinate Guard then Spirit hits for a bounded Mana window or
use Regroup for a short minion repositioning burst. Knight can save a spender for
a successful frontal Guard opportunity or prepare offense with Sanctuary.
Barbarian can concentrate Heavy Swing spending during Berserk or favor Ground
Slam outside it. Assassin can time a second attack after consuming a ready Mark
or trade Step's cost for movement and a short Energy recovery window. All four
remain playable without dedicated powers. See the [exact class rules](CLASS_MECHANICS.md#f11-dedicated-legendary-mechanics)
and [generated catalog](../../API_REFERENCE.md#legendary-power-catalog).

The maintained controlled measurements use identical rank-one level-40 builds,
zero attributes/Paragon, the same ring rolls, seed seven and a twelve-second
immortal-dummy encounter across baseline/Power 1/Power 2. They measure the
intended mechanic, damage, incoming damage, deaths, potions and duration; they do
not establish natural progression balance or human/frozen acceptance.


F12 adds one dedicated [Equipment Set](SETS.md) for each later class. Concordant
Host rewards commanding a mixed Guard/Spirit group; Vigilant Bastion rewards
casting Sanctuary soon after a frontal guarded hit; Tempered Fury rewards spending
Fury before committing to Berserk; Wayfarer's Measure rewards ready-Mark consumption
while Measured Step is recovering. All use cumulative 2/3/4 armor-piece thresholds.
The classes retain their ordinary mechanics with no Set equipped. Presets
support optional exact equipment capture (F24). Initialized comparisons establish deterministic timing and
resource differences, not natural progression balance or mandatory builds.

## F19 skill expansion and synergy

Exactly one new active and passive per class. Actives unlock at level 8; all additions
use normal ranks 1–10, learning/upgrade costs and four shared slots. Costs, damage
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

Controlled old/new mixes and their budgets are recorded in the [single F19 report](../releases/v0.4.0/FEATURE_F19_REPORT.md).
Each passive affects an existing skill; old/new mixing is supported independently
of owning any Legendary power or Set. Ordinary Attack remains the existing
rank-one fallback when its starter is unequipped; explicit casts need a slot.

| Class | Additional build direction / slot tradeoff |
| --- | --- |
| Warrior | Short advancing multi-hit pressure under Bulwark versus stationary Heavy Strike burst; cost relief occupies a damage/utility slot. |
| Ranger | Maintain 75-unit shot spacing through Binding Arrow and Reposition versus Aimed Shot burst; efficiency replaces a second damaging skill. |
| Mage | Ignite with Flame Wave, then cold conversion with Thermal Exchange versus repeated Ice Lance; refund investment replaces a direct spell slot. |
| Rogue | Prepare owned poison and spend Combo at range versus melee finishers/area poison; extension replaces another generator/finisher. |
| Martial Artist | Counter readiness followed by a forward Flow spender versus multihit Flurry; reserve Spirit for timing and trade a generator slot for efficiency. |
| Summoner | Temporarily accelerate an existing mixed Guard/Spirit group versus owner Bolt/Ward; Paired Binding requires both summon slots and gives up equipped owner offense. |
| Knight | Positional Sanctuary then forward Resolve spending versus direct Judgment/frontal Guard; cost relief uses the free strike slot. |
| Barbarian | Alternate Fury Strike and paid attacks/speed spending outside Berserk versus vulnerable attack-power windows; Calm Cycle gives up an area/burst slot. |
| Assassin | Spend Energy on the preparing target at range after Measured Step versus save Energy for ready-Mark Precision; the passive displaces an equipped strike, with ordinary Cut still available. |

### F26 build directions

The second [equipment Set wave](SETS.md#f26-second-equipment-wave) adds nine optional sequencing builds. All bonuses function at zero Talents; Path A, Path B and legal mixed allocations modify underlying skills normally. Armor slots allow two mixed 2-piece bonuses, but cannot accommodate two 4-piece Sets. Four shared skill slots still require choosing the primer, follow-up and complementary generation/defense.
