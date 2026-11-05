# Public scripting API 1.0

Canonical source: `src/scriptfall/scripting/reference.py` and live Python signatures. Both Markdown copies are generated.
Regenerate each copy from the repository root:

```sh
.venv/bin/python -m scriptfall.scripting.reference --write API_REFERENCE.md
.venv/bin/python -m scriptfall.scripting.reference --write src/scriptfall/resources/API_REFERENCE.md
```

## player

### `player.gold`

Owned integer Gold; read-only, persisted per character.

Returns: `int`.

```python
print(player.gold)
```

### `player.hp`

Current health.

Returns: `float`.

```python
print(player.hp)
```

### `player.max_hp`

Maximum health after all modifiers.

Returns: `float`.

```python
print(player.max_hp)
```

### `player.hp_percent`

Health percentage from 0 to 100.

Returns: `float`.

```python
if player.hp_percent < 30: player.stop()
```

### `player.position`

Current world coordinates.

Returns: `tuple[float, float]`.

```python
x, y = player.position
```

### `player.evade_state`

Frozen charges, max_charges, next_charge_seconds, active, distance, window_seconds, recharge_seconds and status. No incoming-hit prediction. Charges survive map changes; active windows do not. Fresh process starts full.

Returns: `inspect._empty`.

```python
print(player.evade_state)
```

### `player.evade(direction: str | tuple[float, float])`

Queue universal Evade: explicit cardinal name or (dx, dy), normalized in world space. Up to 40 units, 0.20s direct-enemy-hit window, two charges, sequential fixed 4s recharge. Geometry/known terrain may shorten movement; fully blocked intents consume nothing.

Returns: `None`.

```python
player.evade((1, -1))
```

### `player.minions()`

Immutable owned minion ID/type, owner identity, source skill, health, state and order. Position requires a discovered tile and current owner sight; target IDs must also occur in world.enemies(). Owned health and identity remain readable when position is hidden. Three total, two per type; transient and never restored from saves.

Returns: `tuple`.

```python
print(player.minions())
```

### `player.focus_minions(target: scriptfall.game.models.EntityView | int)`

Queue focus on an explicitly supplied visible enemy. Requires a living Summoner with active minions and revalidates visibility at execution. No immediate damage, healing or skill-cooldown reset. Accepted Focus can activate the equipped Concordant Host four-piece attack-speed window when both minion types are alive, and the allocated Command Window Talent; rejected orders activate neither.

Returns: `None`.

```python
target = world.nearest_enemy()
if target: player.focus_minions(target)
```

### `player.regroup_minions()`

Queue legal regroup movement toward the owner. Requires a living Summoner with active minions. Does not teleport, heal, reset skill cooldowns or attack while regrouping; Focus resumes engagement. Accepted Regroup can activate equipped Regrouping Stride movement speed and the allocated Command Window Talent, subject to their finite gates.

Returns: `None`.

```python
player.regroup_minions()
```

### `player.attack(target: scriptfall.game.models.EntityView | int)`

Pursue a visible enemy and repeat the basic skill.

Returns: `None`.

```python
player.attack(world.nearest_enemy()) # guard against None
```

### `player.class_name`

Character class display name.

Returns: `str`.

```python
print(player.class_name)
```

### `player.resource_name`

Class resource display name.

Returns: `str`.

```python
print(player.resource_name)
```

### `player.resource`

Current resource.

Returns: `float`.

```python
print(player.resource)
```

### `player.max_resource`

Maximum resource.

Returns: `float`.

```python
print(player.max_resource)
```

### `player.mark`

Owned immutable mark timer or None. Target ID is hidden outside current visibility. ready reports factual simulation readiness; no automatic strike.

Returns: `scriptfall.game.combat.assassin.MarkView | None`.

```python
print(player.mark)
```

### `player.combo_points`

Current factual Combo Points; zero for other mechanics.

Returns: `int`.

```python
print(player.combo_points)
```

### `player.max_combo_points`

Combo Point cap; zero for other mechanics.

Returns: `int`.

```python
print(player.max_combo_points)
```

### `player.flow`

Current factual Flow; zero for other mechanics.

Returns: `int`.

```python
print(player.flow)
```

### `player.max_flow`

Flow cap; zero for other mechanics.

Returns: `int`.

```python
print(player.max_flow)
```

### `player.flow_remaining`

Seconds until current Flow expires.

Returns: `float`.

```python
print(player.flow_remaining)
```

### `player.effects()`

Immutable active status views, including Counter and Knight defenses. Shield Guard exposes committed unit direction, cone_cosine (0.5), remaining time and resolve_generated (window budget). Sanctuary exposes fixed position, radius and remaining time. Reads never generate Resolve or reveal hidden intentions.

Returns: `tuple`.

```python
for effect in player.effects(): print(effect.id, effect.remaining)
```

### `player.traps()`

Immutable views of your placed traps on known terrain.

Returns: `tuple`.

```python
for trap in player.traps(): print(trap.position, trap.armed, trap.remaining)
```

### `player.attribute_points`

Unspent level-derived attribute points, separate from Skill Points.

Returns: `int`.

```python
print(player.attribute_points)
```

### `player.attributes()`

Immutable Strength/Dexterity/Intelligence allocation views with per-point common and additional class modifiers.

Returns: `tuple[scriptfall.game.attributes.AttributeView, ...]`.

```python
print(player.attributes())
```

### `player.preview_attribute(attribute: str, quantity: int = 1)`

Pure current-observation preview: cost, remaining budget, common/additional modifiers, before/after Stats, changes and capped/no-gain fields. Raises ValueError for invalid requests; does not spend or save.

Returns: `scriptfall.game.attributes.AttributePreview`.

```python
print(player.preview_attribute("strength", 1))
```

### `player.allocate_attribute(attribute: str, quantity: int = 1)`

Queue a positive integer allocation; execution rechecks live town eligibility and budget. Saves transactionally before success; failure rolls back.

Returns: `None`.

```python
player.allocate_attribute("strength", 1)
```

### `player.reset_attributes()`

Queue free town attribute reset; skills/equipment/currencies unchanged. HP/resource amounts clamp without healing.

Returns: `None`.

```python
player.reset_attributes()
```

### `player.level`

Current level, capped at 40.

Returns: `int`.

```python
print(player.level)
```

### `player.xp`

XP accumulated toward the next level.

Returns: `int`.

```python
print(player.xp)
```

### `player.xp_to_next_level`

XP still needed; zero at cap.

Returns: `int`.

```python
print(player.xp_to_next_level)
```

### `player.progress_to_next_level`

Next-level progress as a fraction.

Returns: `float`.

```python
print(player.progress_to_next_level)
```

### `player.stats`

Frozen final character stats, without subjective scores.

Returns: `scriptfall.game.stats.Stats`.

```python
print(player.stats.attack_power)
```

### `player.consumables()`

Frozen definitions, owned stack quantities, remaining cooldown seconds, ready and rejection_reason. Readiness describes this observation; use revalidates on execution.

Returns: `tuple[scriptfall.game.consumables.ConsumableView, ...]`.

```python
print(player.consumables())
```

### `player.potion_count(consumable_id: str = 'health_potion')`

Owned quantity for the explicit consumable ID.

Returns: `int`.

```python
print(player.potion_count())
```

### `player.use_consumable(consumable_id: str = 'health_potion')`

Queue potion use through shared rules: living, owned, injured, cooldown ready. Town/dungeon/combat allowed.

Returns: `None`.

```python
player.use_consumable("health_potion")
```

### `player.enhancement_cost(item: scriptfall.game.items.models.ItemView | str)`

Pure next-step Gold/material quote for owned equipment; pricing level stops at the base/rarity's last definition threshold (Common 1, others 40). Stored item level is unchanged; +5 cap raises an error. Enhancement scales original base modifiers only, leaving affixes/Set/Legendary power unchanged. Enhancement itself is manual Blacksmith service.

Returns: `scriptfall.game.enhancement.EnhancementCost`.

```python
print(player.enhancement_cost(player.inventory()[0]))
```

### `player.materials()`

Read-only material quantities.

Returns: `collections.abc.Mapping[str, int]`.

```python
print(player.materials())
```

### `player.legendary_powers()`

Frozen unlocked power views. class_id states eligibility; possessing a power never grants another class mechanic. Equipped duplicate IDs activate once.

Returns: `tuple[scriptfall.game.items.powers.LegendaryPowerView, ...]`.

```python
print(player.legendary_powers())
```

### `player.salvage_yield(item: scriptfall.game.items.models.ItemView | str)`

Deterministic material preview for a carried item.

Returns: `collections.abc.Mapping[str, int]`.

```python
print(player.salvage_yield(player.inventory()[0]))
```

### `player.salvage(item: scriptfall.game.items.models.ItemView | str)`

Destroy a carried item in town, grant materials and extract its power.

Returns: `None`.

```python
if world.in_town(): player.salvage(player.inventory()[0])
```

### `player.reroll_cost(item: scriptfall.game.items.models.ItemView | str)`

Next reroll material cost; increases with item reroll count.

Returns: `collections.abc.Mapping[str, int]`.

```python
print(player.reroll_cost(player.inventory()[0]))
```

### `player.reroll_options(item: scriptfall.game.items.models.ItemView | str, affix_index: int)`

Up to three deterministic, immutable choices, preserving affix kind and legal families.

Returns: `tuple[scriptfall.game.crafting.RerollOption, ...]`.

```python
print(player.reroll_options(player.inventory()[0], 0))
```

### `player.reroll(item: scriptfall.game.items.models.ItemView | str, affix_index: int, choice: int, *, sequence: int | None = None)`

Commit a zero-based choice in town; first reroll locks this slot. Optional sequence rejects stale previews.

Returns: `None`.

```python
options = player.reroll_options(player.inventory()[0], 0)
if options: player.reroll(player.inventory()[0], 0, 0, sequence=options[0].sequence)
```

### `player.apply_legendary_power(item: scriptfall.game.items.models.ItemView | str, power_id: str)`

Replace a carried Legendary power with an unlocked eligible power; costs one essence.

Returns: `None`.

```python
player.apply_legendary_power(player.inventory()[0], "twin_flame")
```

### `player.set_protected(item_id: str, protected: bool)`

Set sale/salvage protection explicitly by owned stable ID. Living town character required; stashed items also require chest proximity. Persists before item_protection_changed; failure emits item_protection_rejected. ItemView.protected is immutable. Does not protect dropping, modification or other item loss.

Returns: `None`.

```python
player.set_protected(player.inventory()[0].id, True)
```

### `player.preview_sell(item_ids: tuple[str, ...])`

Pure immutable explicit-ID Merchant quote (1–30 unique carried IDs). Exact item views, rejection reasons, Legendary/Set/enhancement warnings and aggregate Gold. No mutation/save/RNG/events. executable is false if any item or service is invalid.

Returns: `scriptfall.game.item_safety.BatchPreview`.

```python
print(player.preview_sell((player.inventory()[0].id,)))
```

### `player.preview_salvage(item_ids: tuple[str, ...])`

Pure immutable explicit-ID Blacksmith quote (1–30 unique carried IDs). Exact views, per-item materials/rejections, warnings and totals. Protection, ownership/location, living town service proximity and balance limits apply.

Returns: `scriptfall.game.item_safety.BatchPreview`.

```python
print(player.preview_salvage((player.inventory()[0].id,)))
```

### `player.sell_batch(preview: scriptfall.game.item_safety.BatchPreview)`

Explicitly confirm a sell preview. Shared manual/Python authority revalidates exact character, IDs, item facts and transaction sequences. Stale or invalid quotes reject the whole batch; repreview. One save, all-or-nothing rollback. item_batch_completed/rejected carries immutable factual receipt (success, action, ids, Gold, materials, unlocked powers, message). Replay cannot reward twice.

Returns: `None`.

```python
quote = player.preview_sell((player.inventory()[0].id,))
if quote.executable: player.sell_batch(quote)
```

### `player.salvage_batch(preview: scriptfall.game.item_safety.BatchPreview)`

Explicitly confirm a salvage preview under the same exact-intent, carried-only, protection, service, stale rejection and atomic save contract. Receipt reports exact aggregate materials and newly unlocked powers only after persistence succeeds.

Returns: `None`.

```python
quote = player.preview_salvage((player.inventory()[0].id,))
if quote.executable: player.salvage_batch(quote)
```

### `player.interaction_range`

Maximum object interaction distance.

Returns: `float`.

```python
print(player.interaction_range)
```

### `player.interact(entity: scriptfall.game.dungeon.world.ObjectView | str)`

Queue normal door/chest/shrine/entrance/exit interaction.

Returns: `None`.

```python
door = world.nearest_door()
if door and world.can_interact(door): player.interact(door)
```

### `player.choose_event(entity: scriptfall.game.dungeon.world.ObjectView | str, choice: str)`

Choose accept or leave at a discovered nearby dungeon event; validates costs and single use.

Returns: `None`.

```python
player.choose_event("run1:event:20", "leave")
```

## world

### `world.journey`

Immutable seven-chapter journey derived from level and successfully exited normal tiers/Trials. Fields: chapters, current_chapter (ID or None), completed, next_action, completed_chapters. Chapter fields: id, name, story, aftermath, completed, progress, required, remaining_tiers, remaining_trials, required_level, level_reached. Each required tier/Trial counts once; level 40 is the final extra goal. Repeats, deaths, retreats and unexited objectives do not complete goals. No rewards, unlock changes, RNG, commands or save writes; existing saves retain earned recognition. Guidance is advisory, not a difficulty guarantee.

Returns: `scriptfall.game.journey.JourneyView`.

```python
print(world.journey.next_action)
```

### `world.enemies()`

Living enemies on discovered tiles within 112 world units and unobstructed current sight in dungeons. Town retains open visibility. Reading does not discover terrain. The same roster controls Explore interruption and first-discovery events.

Returns: `tuple[scriptfall.game.models.EntityView, ...]`.

```python
for enemy in world.enemies(): print(enemy.name)
```

### `world.nearest_enemy()`

Nearest enemy from world.enemies(), or None.

Returns: `scriptfall.game.models.EntityView | None`.

```python
enemy = world.nearest_enemy()
```

### `world.enemies_in_range(radius: float)`

Enemies from world.enemies() within a Euclidean radius.

Returns: `tuple[scriptfall.game.models.EntityView, ...]`.

```python
nearby = world.enemies_in_range(40)
```

### `world.gold_drops()`

Known Gold drops; currency is separate from equipment filtering. Pickup uses the ordinary command.

Returns: `tuple[scriptfall.game.items.currency.GoldView, ...]`.

```python
for drop in world.gold_drops(): player.pickup(drop)
```

### `world.material_drops()`

Known material drops, separate from equipment filters; ordinary pickup command.

Returns: `tuple[scriptfall.game.items.materials.MaterialView, ...]`.

```python
for drop in world.material_drops(): player.pickup(drop)
```

### `world.town_npcs()`

Frozen NPC definitions in town, including positions, ranges and services.

Returns: `tuple[scriptfall.game.town.TownNPC, ...]`.

```python
print(world.town_npcs())
```

### `world.merchant_offers()`

Fixed merchant equipment and consumable offers and integer prices in town; purchases use the manual service panel.

Returns: `tuple[scriptfall.game.economy.MerchantOffer, ...]`.

```python
print(world.merchant_offers())
```

### `world.nearest_material()`

Nearest discovered ground material or None.

Returns: `scriptfall.game.items.materials.MaterialView | None`.

```python
material = world.nearest_material()
```

### `world.nearest_gold()`

Nearest discovered ground gold or None.

Returns: `scriptfall.game.items.currency.GoldView | None`.

```python
gold = world.nearest_gold()
```

### `world.nearest_chest()`

Nearest discovered chest, including used ones.

Returns: `scriptfall.game.dungeon.world.ObjectView | None`.

```python
chest = world.nearest_chest()
```

### `world.nearest_shrine()`

Nearest discovered shrine, including used ones.

Returns: `scriptfall.game.dungeon.world.ObjectView | None`.

```python
shrine = world.nearest_shrine()
```

### `world.nearest_door()`

Nearest discovered door, including open ones.

Returns: `scriptfall.game.dungeon.world.ObjectView | None`.

```python
door = world.nearest_door()
```

### `world.current_map()`

Map display name.

Returns: `str`.

```python
print(world.current_map())
```

### `world.in_town()`

Whether the player is in town.

Returns: `bool`.

```python
if world.in_town(): print("town")
```

### `world.in_dungeon()`

Whether the player is in a dungeon.

Returns: `bool`.

```python
if world.in_dungeon(): player.explore()
```

### `world.completed_runs`

Number of completed dungeon runs.

Returns: `int`.

```python
print(world.completed_runs)
```

### `world.doors()`

Discovered immutable door views.

Returns: `tuple[scriptfall.game.dungeon.world.ObjectView, ...]`.

```python
closed = [d for d in world.doors() if d.state == "closed"]
```

### `world.chests()`

Discovered immutable chest views.

Returns: `tuple[scriptfall.game.dungeon.world.ObjectView, ...]`.

```python
unused = [c for c in world.chests() if c.state == "unused"]
```

### `world.dungeon_events()`

Discovered immutable optional events: state, wave, public requirements and accept/leave choices.

Returns: `tuple[scriptfall.game.dungeon.world.ObjectView, ...]`.

```python
optional = [e for e in world.dungeon_events() if e.state in ("unused", "available")]
```

### `world.objective()`

Immutable objective type, name, requirement, progress/required, completed, boss_defeated and next_action. None outside normal dungeons. Purge counts initial hostiles including the boss; Seal Breaker requires all seals plus the boss. No hidden target data.

Returns: `'ObjectiveView | None'`.

```python
print(world.objective())
```

### `world.seals()`

Only discovered objective seals, using ordinary ObjectView facts. Activate once with player.interact through shared manual/Python authority.

Returns: `tuple[scriptfall.game.dungeon.world.ObjectView, ...]`.

```python
for seal in world.seals(): print(seal.name, seal.state)
```

### `world.shrines()`

Discovered immutable shrine views.

Returns: `tuple[scriptfall.game.dungeon.world.ObjectView, ...]`.

```python
unused = [s for s in world.shrines() if s.state == "unused"]
```

### `world.entrance()`

Discovered dungeon entrance or None.

Returns: `scriptfall.game.dungeon.world.ObjectView | None`.

```python
entrance = world.entrance()
```

### `world.exit()`

Discovered exit or None; never reveals a hidden exit.

Returns: `scriptfall.game.dungeon.world.ObjectView | None`.

```python
portal = world.exit()
```

### `world.exit_available()`

Whether a discovered exit is active.

Returns: `bool`.

```python
if world.exit_available(): print("exit unlocked")
```

### `world.can_interact(entity: scriptfall.game.dungeon.world.ObjectView | str)`

Whether a discovered object is in range and unobstructed; also inspect its state.

Returns: `bool`.

```python
door = world.nearest_door()
if door: print(world.can_interact(door))
```

### `world.available_dungeon_tiers()`

Unlocked tier numbers.

Returns: `tuple[int, ...]`.

```python
tiers = world.available_dungeon_tiers()
```

### `world.current_dungeon_tier()`

Current tier or None in town.

Returns: `int | None`.

```python
print(world.current_dungeon_tier())
```

### `world.available_dungeon_themes()`

Unlocked theme IDs, derived from level: ashen_catacombs at level 1; infernal_crypt, winding_ossuary and ember_halls at level 10.

Returns: `tuple[str, ...]`.

```python
print(world.available_dungeon_themes())
```

### `world.hazards()`

Warnings and active ground hazards whose own position is on a discovered tile within 112 world units and current sight in dungeons; the caster may be hidden. Frozen position, radius, remaining simulation seconds, damage type, duration and label (BLAST/SLAM/VOLATILE/ARCANE WARNING/ARCANE ACTIVE/HEX WARNING/HEX ACTIVE/WARDEN CLEAVE). Warning expiry resolves a mechanic; an active zone remains hazardous. No hidden enemy state.

Returns: `tuple[scriptfall.game.models.HazardView, ...]`.

```python
for hazard in world.hazards(): print(hazard.position, hazard.radius, hazard.remaining)
```

### `world.current_dungeon_theme()`

Current theme ID or None outside a dungeon.

Returns: `str | None`.

```python
print(world.current_dungeon_theme())
```

### `world.enter_dungeon(seed: int | None = None, *, tier: int = 1, theme: str = 'ashen_catacombs')`

Queue tier-selected entry. Town, entrance range and level locks apply. Explicit seed must be a non-bool integer from -9223372036854775808 to 9223372036854775807; invalid seeds reject entry without changing run history. None uses character seed plus entered-run count with signed 64-bit wrap.

Returns: `None`.

```python
world.enter_dungeon(tier=max(world.available_dungeon_tiers()))
```

### `world.available_challenges()`

Unlocked levels 1–15; requires level 20 and completed normal Tier 7.

Returns: `tuple[int, ...]`.

```python
print(world.available_challenges())
```

### `world.highest_completed_challenge()`

Highest successfully returned challenge; zero if none.

Returns: `int`.

```python
print(world.highest_completed_challenge())
```

### `world.challenge_progress()`

Frozen completion/access facts for all fifteen challenges.

Returns: `tuple`.

```python
print(world.challenge_progress())
```

### `world.mutators()`

Immutable active mutator records: id, name, description, challenge.

Returns: `tuple`.

```python
print(world.mutators())
```

### `world.mutator_challenge()`

Total active mutator challenge value (0–6).

Returns: `int`.

```python
print(world.mutator_challenge())
```

### `world.mutator_reward_percent()`

Completion combat XP percentage (100–130), with integer-floor bonus.

Returns: `int`.

```python
print(world.mutator_reward_percent())
```

### `world.current_challenge()`

Current challenge level; zero outside challenge mode.

Returns: `int`.

```python
print(world.current_challenge())
```

### `world.challenge_modifiers()`

Factual current challenge modifier labels.

Returns: `tuple[str, ...]`.

```python
print(world.challenge_modifiers())
```

### `world.enter_challenge(level: int, theme: str = 'ashen_catacombs', seed: int | None = None)`

Queue shared Tier 7 entrance command with finite challenge/access validation. Seeds follow enter_dungeon: non-bool signed 64-bit integers, or None for the wrapped character seed plus entered-run count.

Returns: `None`.

```python
if 1 in world.available_challenges(): world.enter_challenge(1)
```

### `world.start_training()`

Start/reset a fixed ten-simulation-second test near the town dummy.

Returns: `None`.

```python
if world.in_town(): world.start_training()
```

### `world.training_dummy()`

Visible permanent town dummy or test target; inspect training_results().active before selecting a training policy.

Returns: `scriptfall.game.models.EntityView | None`.

```python
dummy = world.training_dummy()
if dummy and world.training_results().active: player.attack(dummy)
```

### `world.training_results()`

Frozen damage, hits, criticals, duration, active and measured DPS.

Returns: `scriptfall.game.training.TrainingView`.

```python
print(world.training_results())
```

### `world.exit_dungeon()`

Queue exit. Requires active discovered portal in interaction range.

Returns: `None`.

```python
world.exit_dungeon()
```

### `world.return_to_town()`

Queue retreat from anywhere in a dungeon while alive, through the same command as the Return to town key. Abandons the run even if its exit is active: no completion XP, rewards or unlocks. Keeps earned XP, owned items, Gold and materials; clears transient encounters and uncollected ground loot, then restores HP and resource. Emits run_failed with reason='returned_to_town', without player_died. Rejected outside a living dungeon. Entry and retreat queued together take separate ticks so both run-history transitions are recorded.

Returns: `None`.

```python
if world.in_dungeon() and player.hp > 0: world.return_to_town()
```

### `enemy.reach`

Attack range of a currently visible enemy; frozen with its observation.

Returns: `float`.

```python
for enemy in world.enemies(): print(enemy.reach)
```

### `enemy.attack_cooldown`

F18 visible monster IDs are bone_skirmisher, ossuary_brute, cinder_hexer and crypt_keeper. Remaining simulation seconds until a visible enemy ordinary attack can be ready. Does not predict its next action or reveal hidden attackers.

Returns: `float`.

```python
for enemy in world.enemies(): print(enemy.attack_cooldown)
```

## events

### `events.tick`

Current simulation tick.

Returns: `int`.

```python
print(events.tick)
```

### `events.recent(limit: int = 50)`

Newest retained events in chronological order; default 50, maximum history 512. Enemy identities follow discovered-tile/current-sight disclosure when published; frozen history remains after an observed actor leaves sight.

Returns: `tuple[scriptfall.game.events.EventView, ...]`.

```python
for event in events.recent(): print(event.type)
```

### `events.since(tick: int)`

Retained events with ticks strictly greater than the argument.

Returns: `tuple[scriptfall.game.events.EventView, ...]`.

```python
for event in events.since(last_tick): print(event.type)
```

### `events.after(event_id: int)`

Retained events with IDs strictly greater than the argument; no same-tick duplicates.

Returns: `tuple[scriptfall.game.events.EventView, ...]`.

```python
for event in events.after(last_id): print(event.type)
```

## items

### `player.loot_filter`

Immutable ground presentation booleans: common, magic, rare, legendary, set, gold, materials. Sets use their separate rule. World queries remain independent.

Returns: `inspect._empty`.

```python
print(player.loot_filter)
```

### `player.auto_loot_policy`

Immutable independent pickup category booleans; no equipment scoring or automatic equipment actions.

Returns: `inspect._empty`.

```python
print(player.auto_loot_policy)
```

### `player.auto_loot_enabled`

Opt-in nearby pickup; disabled by default. Existing pickup radius and sight rules apply.

Returns: `bool`.

```python
print(player.auto_loot_enabled)
```

### `player.auto_loot_status`

Factual last scan status; inventory-full drops remain in world. Pickup uses the normal deferred application save lifecycle.

Returns: `str`.

```python
print(player.auto_loot_status)
```

### `player.pickup_range`

Maximum pickup distance.

Returns: `float`.

```python
print(player.pickup_range)
```

### `player.inventory_capacity`

Maximum carried item count.

Returns: `int`.

```python
print(player.inventory_capacity)
```

### `player.stash_capacity`

Current character equipment stash limit: 60, separate from the unchanged 30 carried slots.

Returns: `int`.

```python
print(len(player.stash()), player.stash_capacity)
```

### `player.stash()`

Immutable equipment observations owned by the current character, in stable stash slot order. Inspection is available outside town; stash never contributes stats or carried services.

Returns: `tuple[scriptfall.game.items.models.ItemView, ...]`.

```python
for item in player.stash(): print(item.id, item.name)
```

### `player.deposit(item_id: str)`

Queue one carried equipment ID into this character's stash. Revalidates living/town/proximity, ownership, location and capacity at execution. Equipped items cannot be deposited; rejection emits stash_rejected, success item_deposited only after persistence.

Returns: `None`.

```python
if player.inventory(): player.deposit(player.inventory()[0].id)
```

### `player.withdraw(item_id: str)`

Queue one stashed ID into carried inventory through the same town authority and atomic persistence. Rejection emits stash_rejected; success item_withdrawn. No automatic equip or bulk transfer.

Returns: `None`.

```python
if player.stash(): player.withdraw(player.stash()[0].id)
```

### `player.inventory()`

Frozen carried item views.

Returns: `tuple[scriptfall.game.items.models.ItemView, ...]`.

```python
rare = [i for i in player.inventory() if i.rarity in {"Rare", "Legendary"}]
```

### `player.equipment()`

Read-only mapping from equipment slots to item views or None.

Returns: `collections.abc.Mapping[scriptfall.game.items.slots.EquipmentSlot, scriptfall.game.items.models.ItemView | None]`.

```python
print(player.equipment()["weapon"])
```

### `player.equipment_sets()`

Frozen worn Set facts: IDs, class requirement, distinct equipped pieces and cumulative active/locked thresholds. Inventory pieces do not count.

Returns: `tuple[scriptfall.game.items.sets.EquipmentSetView, ...]`.

```python
for s in player.equipment_sets(): print(s.name, s.equipped_pieces, s.bonuses)
```

### `player.active_set_bonuses()`

Frozen active equipped Set thresholds; removal takes effect immediately. No strategy recommendations.

Returns: `tuple[scriptfall.game.items.sets.SetBonusView, ...]`.

```python
for b in player.active_set_bonuses(): print(b.set_id, b.pieces, b.description)
```

### `player.pickup(item: scriptfall.game.items.models.ItemView | scriptfall.game.items.currency.GoldView | scriptfall.game.items.materials.MaterialView | str)`

Queue pickup; range, sight and capacity are validated.

Returns: `None`.

```python
player.pickup(world.nearest_item()) # guard against None
```

### `player.drop(item: scriptfall.game.items.models.ItemView | str)`

Queue dropping a carried item.

Returns: `None`.

```python
player.drop(player.inventory()[0]) # require a carried item
```

### `player.equip(item: scriptfall.game.items.models.ItemView | str, slot: scriptfall.game.items.slots.EquipmentSlot | str | None = None)`

Queue equipment change; specify ring_1/ring_2 when desired.

Returns: `None`.

```python
player.equip(player.inventory()[0]) # require a carried item
```

### `player.unequip(slot: scriptfall.game.items.slots.EquipmentSlot | str)`

Queue removal of an equipped item to inventory.

Returns: `None`.

```python
player.unequip("weapon")
```

### `player.compare(item: scriptfall.game.items.models.ItemView | str, slot: scriptfall.game.items.slots.EquipmentSlot | str | None = None)`

Read-only final stat deltas for a known candidate; strategy decides trade-offs.

Returns: `collections.abc.Mapping[str, float]`.

```python
changes = player.compare(player.inventory()[0])
```

### `world.items()`

Loot on discovered tiles; pickup still requires current sight/range.

Returns: `tuple[scriptfall.game.items.models.ItemView, ...]`.

```python
for item in world.items(): print(item.rarity, item.item_level)
```

### `world.nearest_item()`

Nearest discovered ground item or None.

Returns: `scriptfall.game.items.models.ItemView | None`.

```python
item = world.nearest_item()
```

### `item.protected`

Protected from single/bulk sale and salvage only. Persistent canonical metadata; dropping, enhancement and reroll remain allowed. Old items default false.

Returns: `bool`.

```python
for item in player.inventory(): print(item.id, item.protected)
```

### `item.set_id / item.set_piece_id / item.set_name / item.set_piece_name`

Frozen explicit Set and piece identity, or None for ordinary items. Set pieces use Rare affixes and cannot receive Legendary powers.

Returns: `str | None`.

```python
for item in player.inventory(): print(item.set_id, item.set_piece_id, item.set_name)
```

### `item.enhancement_level`

Enhancement +0 through +5. Item name includes +N; base_stats and modifiers expose enhanced factual values. Affixes and Legendary power are unchanged.

Returns: `int`.

```python
for item in player.inventory(): print(item.name, item.enhancement_level, item.base_stats)
```

### `item.legendary_power`

Frozen power ID, name, description and class_id. Only the matching class activates it; equipped duplicate IDs apply once. Inspect equipped items through player.equipment(). Old Legendaries may have no power. No item score.

Returns: `LegendaryPowerView | None`.

```python
for item in player.inventory():
    if item.legendary_power: print(item.legendary_power.id, item.legendary_power.description)
```

## skills

### `player.skills()`

Frozen views of all skill gems placed on the board, including locked starter gems. The tuple can be empty. slot is the optional manual quick binding; an unbound gem still works. definition, resource_cost and cooldown reflect rank and linked supports. effective_definition, effective_resource_cost and effective_cooldown describe current pre-target cast preparation; None with preview_reason means a mechanic requirement is inactive, or a passive has no cast preview. remaining_cooldown is the existing countdown. Berserk exposes active_remaining and recovery_remaining (countdown minus active window); its paired effect grants +25% attack power and +20% eligible incoming combat damage. Fury Strike generates ranked Fury on positive owner hits once per action, capped at 15. Effective values do not promise cast eligibility, target damage, refunds or future procs.

Returns: `tuple[scriptfall.game.skills.SkillView, ...]`.

```python
for skill in player.skills(): print(skill.id, skill.unlocked)
```

### `player.skill_points`

Unspent points: two per character level.

Returns: `int`.

```python
print(player.skill_points)
```

### `player.learned_skills()`

Learned rank-one-or-higher skills, including level-gated starter skills.

Returns: `tuple[scriptfall.game.skills.SkillView, ...]`.

```python
print(player.learned_skills())
```

### `player.equipped_skills()`

All skill gems on the board, including passives and active gems without a quick binding.

Returns: `tuple[scriptfall.game.skills.SkillView, ...]`.

```python
print(player.equipped_skills())
```

### `player.skill_slots()`

The four manual quick bindings (indices 0–3). A bound socketed skill ID or None occupies each position. The board can hold more than four skill gems.

Returns: `tuple[str | None, ...]`.

```python
print(player.skill_slots())
```

### `player.gem_board()`

Immutable 5×5 skill board. placements exposes gem_id, x, y and rotation; bindings exposes four optional shortcuts. placed_skills includes unbound socketed skills. links(skill_id) reports compatible edge-adjacent support IDs once per support. stock (physical copies), variants, ash and auto_cast describe this character's configuration.

Returns: `scriptfall.game.gems.GemBoard`.

```python
board = player.gem_board()
print(board.placements, board.links("fireball"))
```

### `player.preview_gem(gem_id: str, x: int, y: int, rotation: int = 0)`

Return a detached proposed board using the actual placement and link rules. An invalid proposal raises ValueError. No materials are spent, commands submitted or game state changed. place_gem revalidates when its command runs.

Returns: `scriptfall.game.gems.GemBoard`.

```python
try:
    proposed = player.preview_gem("wide_link", 2, 2)
    print(proposed.links("fireball"))
except ValueError as reason:
    print(reason)
```

### `player.gem_shapes(gem_id: str)`

Shape IDs currently owned for this gem type, including base when available. The selected shape is independent of the other owned copies.

Returns: `tuple[str, ...]`.

```python
print(player.gem_shapes("wide_link"))
```

### `player.select_gem_shape(gem_id: str, variant: str)`

Queue selection of an owned shape in town. A placed gem keeps its anchor, rotation and shortcut when the selected footprint fits. Invalid selections leave the layout intact; remove the gem before switching if its new shape needs more room.

Returns: `None`.

```python
if "compact" in player.gem_shapes("wide_link"):
    player.select_gem_shape("wide_link", "compact")
```

### `player.place_gem(gem_id: str, x: int, y: int, rotation: int = 0)`

Queue placement or movement of an owned gem on the board. Coordinates are zero-based from the top left, rotation is 0–3 quarter turns. Placement requires a living character in town and an eligible owned gem. A new skill fills a free shortcut when available. Moving a placed gem preserves its binding. Illegal overlaps and out-of-bounds footprints reject the change.

Returns: `None`.

```python
player.place_gem("wide_link", 2, 2)
```

### `player.remove_gem(gem_id: str)`

Queue removal of a placed gem in town. The gem can be placed again. Removing a skill gem also clears its quick binding.

Returns: `None`.

```python
player.remove_gem("wide_link")
```

### `player.bind_gem(gem_id: str | None, slot: int)`

Assign a placed skill to one of four manual quick bindings (0–3) in town. Replacing a binding keeps both gems on the board; pass None to clear just that shortcut.

Returns: `None`.

```python
player.bind_gem("fireball", 0)
```

### `player.reroll_gem(gem_id: str)`

Queue a shape reforge in town. The recipe consumes three copies of the same eligible gem and 1,000 ash, and returns one gem with the new footprint to storage. Insufficient materials reject the change.

Returns: `None`.

```python
player.reroll_gem("wide_link")
```

### `player.set_gem_autocast(enabled: bool)`

Queue enabling or disabling native casting for placed active gems. An active Python policy owns combat while it is running. Pausing the policy allows native casting to resume if enabled. Explicit combat actions take priority.

Returns: `None`.

```python
player.set_gem_autocast(True)
```

### `player.available_skills()`

Frozen class skill catalog with ranks, category, slot, next_rank, next_rank_level, next_rank_cost and upgrade_reason. next_effective_definition and next_effective_cooldown show current-context next-rank cast values; unavailable mechanics yield None. next_effective_stats shows equipped passive stat changes with capped_stat_fields for no effective gain. skill_points is the remaining shared budget.

Returns: `tuple[scriptfall.game.skills.SkillView, ...]`.

```python
for s in player.available_skills(): print(s.id, s.rank, s.next_rank)
```

### `player.skill_rank(skill_id: str)`

Paid mastery rank (zero when unknown or unlearned). A level-eligible physical skill gem can be placed and cast at base power without buying rank one.

Returns: `int`.

```python
print(player.skill_rank("fireball"))
```

### `player.learn_skill(skill_id: str)`

Learn a class skill gem for one point in town, respecting class and level. Place it on the board to use it.

Returns: `None`.

```python
player.learn_skill("burning_soul")
```

### `player.upgrade_skill(skill_id: str)`

Queue the next rank in town through live level and point checks; maximum rank 10. Ranks 6–10 require levels 21/25/30/35/40 and cost 2/2/3/3/4 points.

Returns: `None`.

```python
player.upgrade_skill("fireball")
```

### `player.equip_skill(skill_id: str, slot: int)`

Compatibility command to equip a learned gem at quick binding 0–3, replacing its previous occupant. Use place_gem and bind_gem for explicit board layouts.

Returns: `None`.

```python
player.equip_skill("burning_soul", 3)
```

### `player.unequip_skill(slot: int)`

Compatibility command that removes the bound gem from the board in town. Learned mastery remains. To clear only the shortcut, use bind_gem(None, slot).

Returns: `None`.

```python
player.unequip_skill(3)
```

### `player.paragon`

Immutable character-specific level 0–20, XP, xp_required (zero at cap), capped, allocations and available_points. Unlocks at normal level 40; no Skill or attribute Points.

Returns: `scriptfall.game.paragon.ParagonView`.

```python
print(player.paragon.level, player.paragon.xp, player.paragon.available_points)
```

### `player.preview_paragon(node: str, quantity: int = 1)`

Pure before/after final Stats, current investment, cost, remaining budget, nominal flat effect, node_cap and limited flag. IDs: max_health (+10), armor (+1), max_resource (+2), resource_regeneration (+0.2/second) per point; normal stat resolver/caps apply. Does not spend/save/emit or consume RNG.

Returns: `scriptfall.game.paragon.ParagonPreview`.

```python
print(player.preview_paragon("armor"))
```

### `player.allocate_paragon(node: str, quantity: int = 1)`

Queue shared living-character, level-40, town-only investment. Positive integer quantity, node cap 10 and earned budget revalidated at execution. Vitals only clamp; no free healing or cooldown reset.

Returns: `None`.

```python
player.allocate_paragon("armor", 1)
```

### `player.reset_paragon()`

Queue free town-only reset of Paragon allocations. Preserves earned level/XP, skills, attributes, gear, currencies and scripts; presets also preserve Paragon.

Returns: `None`.

```python
player.reset_paragon()
```

### `player.talent_points`

Available Talent Points: earned milestone points minus weighted 1/1/2 node costs. One point granted at each of levels 20,24,28,32,36,40; maximum six earned points.

Returns: `int`.

```python
print(player.talent_points)
```

### `player.talents()`

Six immutable class nodes: stable IDs, paths, tiers, costs, prerequisites, exact effects/magnitudes/caps and allocated/available/locked state. Separate from Skill, Attribute and Paragon Points.

Returns: `tuple[scriptfall.game.talents.TalentView, ...]`.

```python
print(player.talents())
```

### `player.preview_talent(node_id: str)`

Pure allocation preview: proposed recipe, weighted cost/spent/available Talent Points, active effect contracts and combined final Stats. Conditional effects remain factual contracts; no RNG or mutation.

Returns: `scriptfall.game.talents.TalentPreview`.

```python
print(player.preview_talent(player.talents()[0].id))
```

### `player.allocate_talent(node_id: str)`

Queue one allocation through the same living-town command as manual input. Prerequisites and weighted budget are revalidated. One save; failure restores allocation, stats/vitals and tokens.

Returns: `None`.

```python
player.allocate_talent(player.talents()[0].id)
```

### `player.reset_talents()`

Queue free town reset and refund all weighted Talent costs. Preserve skills, attributes, Paragon, gear and cooldowns; absolute vitals clamp without refill. Invalid boosted class windows reconcile only after successful persistence.

Returns: `None`.

```python
player.reset_talents()
```

### `player.build_presets()`

Immutable owned recipes with valid/reason and matches_current; at most three per character. Recipes include ID/name/owner/class, allocations, all mastery ranks, gem layout, four quick bindings, format_version and optional exact equipment identities; equipment_captured is factual. Valid/reason covers the build; preview checks equipment availability.

Returns: `tuple[scriptfall.game.presets.BuildPresetView, ...]`.

```python
print(player.build_presets())
```

### `player.save_build_preset(name: str, capture_equipment: bool = False)`

Queue saving the current complete build under a unique NFC/casefold name (1–24 characters, no controls). Living town only; active build unchanged. Talents are captured, including an explicit empty recipe. capture_equipment=False defaults to Build only; True captures all nine slots including empties by exact item ID, never Paragon.

Returns: `None`.

```python
player.save_build_preset("Durable", capture_equipment=True)
```

### `player.rename_build_preset(preset_id: str, name: str)`

Queue renaming by stable owned preset ID in town; does not change active build.

Returns: `None`.

```python
player.rename_build_preset(player.build_presets()[0].id, "防禦")
```

### `player.overwrite_build_preset(preset_id: str, capture_equipment: bool = False)`

Explicitly queue replacing the selected owned recipe with the current complete build; name and ID stay. capture_equipment=False selects Build only; True captures exact current equipment. Living town only.

Returns: `None`.

```python
player.overwrite_build_preset(player.build_presets()[0].id)
```

### `player.preview_build_preset(preset_id: str, mode: str = 'full')`

Pure preview: mode='full' checks captured exact equipment across this character's equipped/inventory/stash locations; mode='build_only' intentionally keeps current gear. Returns equipment_captured, equipment_changes, equipment_reasons, resulting_sets, Talent changes/effects/available points, gem_layout_before and gem_layout_after, build differences and before/after Stats. Missing/invalid/capacity failures reject full application; no mutation/save/RNG.

Returns: `scriptfall.game.presets.BuildPresetPreview`.

```python
print(player.preview_build_preset(player.build_presets()[0].id))
```

### `player.apply_build_preset(preset_id: str, mode: str = 'full')`

Queue validated atomic free reallocation in town; includes unequipped investments. mode='full' applies build plus equipment if captured; mode='build_only' intentionally ignores equipment. Final location planning prefers inventory then stash for displaced gear. Preserve Paragon/cooldowns, clamp current absolute vitals and reconcile dependent effects after success. Talents apply atomically in both modes; historical recipes without Talents preserve the current allocation. One required save before preset_changed; failures restore build, Talents, equipment, inventory, stash and vitals.

Returns: `None`.

```python
player.apply_build_preset(player.build_presets()[0].id)
```

### `player.delete_build_preset(preset_id: str)`

Explicitly queue deleting an owned recipe by ID in living town; active build unchanged.

Returns: `None`.

```python
player.delete_build_preset(player.build_presets()[0].id)
```

### `player.respec_skills()`

Free town reset: starter ranks/loadout and all earned points restored.

Returns: `None`.

```python
player.respec_skills()
```

### `player.unlocked_skills()`

Currently unlocked skill views.

Returns: `tuple[scriptfall.game.skills.SkillView, ...]`.

```python
for skill in player.unlocked_skills(): print(skill.id)
```

### `player.cooldown(skill_id: str)`

Remaining simulation seconds for an owned skill gem, including stored or unmastered drops. Reading preserves the cooldown; unavailable skills raise ValueError.

Returns: `float`.

```python
for skill in player.learned_skills(): print(skill.id, player.cooldown(skill.id))
```

### `player.skill_ready(skill_id: str)`

Equipped active skill: alive, unlocked, enough resource and off cooldown, using the authoritative effective cost and current mechanic rejection reason for every loadout. Includes Talent, Legendary and conditional Set cost changes. Does not check target range, visibility, placement or future refunds; Directed Ward still requires living eligible summons and Prepared Dart casting validates the preparing Mark target.

Returns: `bool`.

```python
if player.skill_ready("fireball"): print("ready")
```

### `player.cast(skill_id: str, target: scriptfall.game.models.EntityView | int | None = None, *, position: tuple[float, float] | None = None, direction: tuple[float, float] | None = None, target_self: bool = False)`

Queue a cast. Targeting, cooldown, resource and unlock rules apply.

Returns: `None`.

```python
player.cast("fireball", world.nearest_enemy())
```

### `skill.damage_type`

Actual physical/fire/cold/lightning/poison damage metadata.

Returns: `DamageType`.

```python
for skill in player.skills(): print(skill.id, skill.damage_type)
```

### `skill.tags`

Immutable factual damage, melee/ranged, area and movement tags.

Returns: `tuple[str, ...]`.

```python
for skill in player.skills(): print(skill.id, skill.tags)
```

### `skill.definition`

Frozen rank-resolved facts: hits, radius, chain_jumps, combo_gain, costs, buff/slow/poison/burn durations, resource generation and conditional status bonus. next_rank exposes the next breakpoint; definitions do not include equipment power modifications.

Returns: `SkillDefinition`.

```python
for skill in player.available_skills(): print(skill.id, skill.definition.hits, skill.next_rank)
```

## navigation

### `player.move_to(x: float, y: float)`

Queue navigation to known coordinates; no teleport.

Returns: `None`.

```python
player.move_to(100, 105)
```

### `player.move(direction: str)`

Queue movement in north/south/east/west direction.

Returns: `None`.

```python
player.move("east")
```

### `player.stop()`

Cancel movement and automatic attack pursuit.

Returns: `None`.

```python
player.stop()
```

### `player.explore()`

Queue exploration of discovered frontiers. Enemies observable through world.enemies() interrupt it; a physically visible enemy on an undiscovered tile does not block exploration.

Returns: `None`.

```python
player.explore()
```

### `world.distance(a: scriptfall.game.models.EntityView | scriptfall.game.items.models.ItemView | scriptfall.game.dungeon.world.ObjectView | tuple[float, float], b: scriptfall.game.models.EntityView | scriptfall.game.items.models.ItemView | scriptfall.game.dungeon.world.ObjectView | tuple[float, float])`

Euclidean distance between coordinate pairs or known views.

Returns: `float`.

```python
print(world.distance(player.position, (100, 105)))
```

### `world.exploration_complete()`

Whether there is no reachable known exploration frontier.

Returns: `bool`.

```python
print(world.exploration_complete())
```

### `world.is_walkable(x: float, y: float)`

Whether coordinates are known and walkable.

Returns: `bool`.

```python
print(world.is_walkable(100, 105))
```

### `world.is_visible(x: float, y: float)`

Whether known geometry permits current sight within 112 world units. Unknown tiles block this read-only query; it does not discover terrain. Town returns True.

Returns: `bool`.

```python
print(world.is_visible(100, 105))
```

### `world.path_to(x: float, y: float)`

Path through known terrain only; closed-door goal approaches a neighboring tile. Discovery or current sight does not guarantee reachability. Routes may bend around walls; movement casts require their own direct geometry and range checks.

Returns: `tuple[tuple[float, float], ...]`.

```python
path = world.path_to(100, 105)
```

## Support and special gem catalog

A support must touch a compatible skill horizontally or vertically. A class-specific support from another class activates when it also touches Prism. Effects apply once per support/skill pair.

| ID | Name | Required skill tag | Native class | Effect |
| --- | --- | --- | --- | --- |
| `swift_link` | Haste | active | Any | Active skill cooldown ×0.80. |
| `wide_link` | Spread | area | Any | Area radius or cone angle ×1.40; direct hit damage ×0.85. |
| `focus_link` | Concentrate | area | Any | Area radius or cone angle ×0.70; direct hit damage ×1.25. |
| `fork_link` | Fork | projectile | ranger | One additional projectile target; direct hit damage ×0.70. |
| `vigor_link` | Might | melee | barbarian | Melee hit damage ×1.20; resource cost ×1.15. |
| `thrift_link` | Conserve | spender | mage | Resource cost ×0.75 for spenders. |
| `prism_link` | Prism | — | Any | Enables adjacent supports belonging to other classes. |

## Legendary power catalog

Static power IDs persist without reroll on load. Power eligibility uses class, equipment type and minimum item level. Different powers follow their explicit mechanics; identical equipped IDs activate once. Set pieces cannot carry powers.

| ID | Class | Eligible equipment types | Minimum item level | Effect |
| --- | --- | --- | --- | --- |
| `bound_concord` | summoner | amulet, boots, chest, focus, gloves, helmet, ring, staff, wand | 1 | Summoner: positive Spirit hit within 2s of an owned Guard hit on the same enemy grants +4 Mana regen/s for 2s. Once per 4s; no stacking. |
| `regrouping_stride` | summoner | amulet, boots, chest, focus, gloves, helmet, ring, staff, wand | 1 | Summoner: accepted Regroup grants existing owned minions +50% movement speed for 2s. Once per 6s; no stacking or new summons. |
| `guarded_rebuke` | knight | amulet, axe, boots, chest, gloves, helmet, ring, shield, sword | 1 | Knight: first positive frontal Shield Guard prevention per guard primes the next damaging cast: +35% damage within 2s. One opportunity; no stacking. |
| `sanctified_advance` | knight | amulet, axe, boots, chest, gloves, helmet, ring, shield, sword | 1 | Knight: Sanctuary primes the next damaging cast: +30% damage within 3s. One opportunity per cast; no stacking. |
| `berserk_economy` | barbarian | amulet, axe, boots, chest, gloves, helmet, ring, shield, sword | 1 | Barbarian: each accepted Heavy Swing costs 50% less Fury during Berserk. No stacking. Berserk duration, recovery and +20% incoming damage remain. |
| `measured_slam` | barbarian | amulet, axe, boots, chest, gloves, helmet, ring, shield, sword | 1 | Barbarian: each accepted Ground Slam costs 25% less Fury outside Berserk. No stacking; normal cooldown. |
| `patient_followthrough` | assassin | amulet, axe, boots, chest, gloves, helmet, ring, shield, sword | 1 | Assassin: positive primary consumption of a ready owned Mark primes the next damaging cast: +25% damage within 2s. One opportunity; no stacking or secondary triggers. |
| `measured_reserves` | assassin | amulet, axe, boots, chest, gloves, helmet, ring, shield, sword | 1 | Assassin: accepted Measured Step grants +4 Energy regen/s for 2s. One refreshable effect per cast; normal Step cost and cooldown; no stacking. |
| `binding_cover` | ranger | amulet, boots, bow, chest, gloves, helmet, ring | 1 | Binding Arrow hitting at least two visible enemies grants 25 armor for two seconds. |
| `pulse_reserves` | mage | amulet, boots, chest, focus, gloves, helmet, ring, staff, wand | 1 | Arcane Pulse hitting at least two visible enemies grants 5 Mana regeneration per second for three seconds. |
| `rallied_impact` | warrior | amulet, axe, boots, chest, gloves, helmet, ring, shield, sword | 1 | Rally primes the next damaging cast within three seconds for 40% more damage. |
| `moving_sights` | ranger | amulet, boots, bow, chest, gloves, helmet, ring | 1 | Reposition primes the next damaging cast within three seconds for 35% more damage. |
| `lasting_embers` | mage | amulet, boots, chest, focus, gloves, helmet, ring, staff, wand | 1 | Burn applications last two additional seconds. |
| `shadow_opportunity` | rogue | amulet, axe, boots, chest, gloves, helmet, ring, shield, sword | 1 | Shadowstep primes the next damaging cast within three seconds for 35% more damage. |
| `centered_force` | martial_artist | amulet, axe, boots, chest, gloves, helmet, ring, shield, sword | 1 | Centering primes the next damaging cast within three seconds for 40% more damage. |
| `assassins_edge` | rogue | amulet, axe, boots, chest, gloves, helmet, ring, shield, sword | 1 | Combo finishers deal 25% more damage. |
| `lingering_venom` | rogue | amulet, axe, boots, chest, gloves, helmet, ring, shield, sword | 1 | Poison applications last two additional seconds. |
| `prepared_ambush` | rogue | amulet, axe, boots, chest, gloves, helmet, ring, shield, sword | 1 | Traps gain 12 radius and two seconds of lifetime. |
| `flowing_fists` | martial_artist | amulet, axe, boots, chest, gloves, helmet, ring, shield, sword | 1 | Multihit techniques resolve one additional hit. |
| `counter_rhythm` | martial_artist | amulet, axe, boots, chest, gloves, helmet, ring, shield, sword | 1 | Counter grants 20 armor for one second. |
| `spirit_crescendo` | martial_artist | amulet, axe, boots, chest, gloves, helmet, ring, shield, sword | 1 | Spirit techniques deal 20% more damage. |
| `whirlwind_echo` | warrior | amulet, axe, boots, chest, gloves, helmet, ring, shield, sword | 1 | Whirlwind immediately echoes each surviving victim for 50% skill damage. |
| `blood_rush` | warrior | amulet, axe, boots, chest, gloves, helmet, ring, shield, sword | 10 | A Charge kill refunds 75% of its remaining cooldown. |
| `iron_fortress` | warrior | amulet, axe, boots, chest, gloves, helmet, ring, shield, sword | 1 | Gain 35 armor while at least two visible enemies are within 60 units. |
| `battle_cry` | warrior | amulet, axe, boots, chest, gloves, helmet, ring, shield, sword | 10 | War Cry also grants 40% attack speed for six seconds. |
| `splitting_arrows` | ranger | amulet, boots, bow, chest, gloves, helmet, ring | 1 | Basic Shot hits one additional visible enemy within 40 units of its target for 60% damage. |
| `endless_volley` | ranger | amulet, boots, bow, chest, gloves, helmet, ring | 1 | Multishot hitting two enemies grants 35% attack speed for three seconds. |
| `shadow_step` | ranger | amulet, boots, bow, chest, gloves, helmet, ring | 10 | Dash grants 30 percentage points of critical chance for three seconds. |
| `storm_of_arrows` | ranger | amulet, boots, bow, chest, gloves, helmet, ring | 10 | Rain of Arrows immediately strikes surviving victims again for 50% skill damage. |
| `twin_flame` | mage | amulet, boots, chest, focus, gloves, helmet, ring, staff, wand | 1 | Fireball creates a second explosion of radius 24 for 40% skill damage, centered on its aim. |
| `frozen_heart` | mage | amulet, boots, chest, focus, gloves, helmet, ring, staff, wand | 1 | Frost Nova slows to 25% speed for 3.5 seconds and grants 20 armor and 25 cold resistance for four seconds. |
| `arcane_momentum` | mage | amulet, boots, chest, focus, gloves, helmet, ring, staff, wand | 10 | Teleport primes the next damaging cast within five seconds for 50% more skill damage. |
| `chain_reaction` | mage | amulet, boots, chest, focus, gloves, helmet, ring, staff, wand | 10 | Chain Lightning can bounce to one additional visible enemy. |

## Equipment Set catalog

Rare helmet/chest/gloves/boots; cumulative 2/3/4-piece thresholds require valid equipped pieces and the matching class. Inventory and stash do not count. Set IDs are preserved in supported saved builds.

| ID | Name | Class | 2 pieces | 3 pieces | 4 pieces |
| --- | --- | --- | --- | --- | --- |
| `stormforged` | Stormforged | warrior | Cleave generates 3 additional Rage on a hit. | Whirlwind radius increases by 12. | Whirlwind restores 4 Rage per hit target, up to 8 per cast. |
| `volleyguard` | Volleyguard | ranger | Damaging ranged skills cost 10% less Energy. | Multishot widens its cone: targeting cosine decreases by 0.15. | Multishot restores 2 Energy per hit target, up to 6 per cast. |
| `ashwalker` | Ashwalker | mage | Fire skills extend their burn by 2 seconds. | Maximum Mana increases by 15. | A fire cast hitting an already burning target restores 5 Mana once. |
| `venomknife` | Venomknife | rogue | Combo generators gain one additional point, respecting the cap. | Poison skills extend their poison by 2 seconds. | Finishers cast at 3 Combo Points cost 50% less Energy. |
| `flowweaver` | Flowweaver | martial_artist | Spirit generators restore 2 additional Spirit on a hit. | Successful Flow techniques retain Flow for one additional second. | Multihit techniques gain one hit when cast at 3 Flow. |
| `concordant` | Concordant Host | summoner | Summon Guard and Summon Spirit cost 10% less Mana. | Guard/Spirit max health +15%; refresh never heals. | Focus, live Guard+Spirit: minions +20% attack speed, 2s; once/6s. |
| `vigilant` | Vigilant Bastion | knight | Judgment costs 10% less Resolve. | Sanctuary radius increases by 8. | First frontal block: Sanctuary within 2s +1s (max 4s/60% cooldown). |
| `tempered` | Tempered Fury | barbarian | Heavy Swing costs 10% less Fury. | Ground Slam radius increases by 6. | Paid calm hit: Berserk in 3s +1s; recovery >=4s; once/8s. |
| `wayfarer` | Wayfarer's Measure | assassin | Measured Step costs 20% less Energy. | Precision Strike range increases by 6. | Ready Mark consumed: equipped Step cooldown -2s once (min 0). |
| `ironpromise` | Iron Promise | warrior | Heavy Strike costs 10% less resource. | Bulwark duration +0.5s. | Bulwark: next Heavy Strike costs 30% less, within 3s; once/8s. |
| `trailbinding` | Trailbinding | ranger | Spacing Shot costs 10% less resource. | Binding Arrow slow duration +0.5s. | Binding Arrow: next Spacing Shot costs 30% less, within 3s; once/8s. |
| `pulsekeeper` | Pulsekeeper | mage | Ice Lance costs 10% less resource. | Arcane Pulse radius +6. | Arcane Pulse: next Ice Lance costs 30% less, within 3s; once/8s. |
| `duelistweave` | Duelist Weave | rogue | Finisher costs 10% less resource. | Quick Strike range +4. | Quick Strike: next Finisher costs 30% less, within 3s; once/8s. |
| `returninghand` | Returning Hand | martial_artist | Turning Sweep costs 10% less resource. | Counter readiness window +0.2s. | Counter: next Turning Sweep costs 30% less, within 3s; once/8s. |
| `wardcaller` | Wardcaller | summoner | Directed Ward costs 10% less resource. | Directed Ward duration +0.5s. | Summon Guard: next Directed Ward costs 30% less, in 3s; once/8s. |
| `oathbreaker` | Oathbreaker | knight | Resolve Wave costs 10% less resource. | Judgment range +6. | Judgment: next Resolve Wave costs 30% less, within 3s; once/8s. |
| `stillfury` | Still Fury | barbarian | Fury Surge costs 10% less resource. | Heavy Swing range +4. | Heavy Swing: next Fury Surge costs 30% less, within 3s; once/8s. |
| `patientedge` | Patient Edge | assassin | Precision Strike costs 10% less resource. | Prepared Dart range +6. | Prepared Dart: next Precision Strike costs 30% less, in 3s; once/8s. |

## F19 skill additions

One optional active/passive per class. Placed gems of ranks 1–10 can be used independently of the four manual quick bindings. Values below are rank-one nominal facts; effective_definition/effective_resource_cost and next-rank views remain authoritative for the current build. Old characters receive no new grants. Use the generic player.cast(id, ...) API for equipped actives.

| Class | ID / name | Type / level gate | Target; resource cost; cooldown; range / radius | Contract |
| --- | --- | --- | --- | --- |
| warrior | `pressing_advance` / Pressing Advance | active / 8 | single; 18; 5s; 35 / 0 | Validated short approach and two physical hits. Bulwark or War Cry enables Tempered Rhythm cost relief. |
| warrior | `tempered_rhythm` / Tempered Rhythm | passive / 1 | self; 0; 0s; 0 / 0 | Heavy Strike / Pressing Advance cost 4% less per rank through five, 2% thereafter while owned Bulwark or War Cry is active. Shared discount cap 50%; other buffs/actions excluded. |
| ranger | `spacing_shot` / Spacing Shot | active / 8 | single; 16; 2.5s; 150 / 0 | One physical shot; +50% direct damage at least 75 units away. Reposition enables Ranging Discipline. |
| ranger | `ranging_discipline` / Ranging Discipline | passive / 1 | self; 0; 0s; 0 / 0 | Aimed Shot / Spacing Shot cost 4% less per rank through five, 2% thereafter during owned Reposition firing window. Shared discount cap 50%; Dash, walking and Evade excluded. |
| mage | `thermal_exchange` / Thermal Exchange | active / 8 | single; 20; 4s; 130 / 0 | Cold hit: +80% direct damage against an existing burn, then 40% slow. Sequence after Flame Wave. |
| mage | `spell_conservation` / Spell Conservation | passive / 1 | self; 0; 0s; 0 / 0 | Positive primary Ice Lance / Thermal Exchange hit on pre-existing burn refunds 1 Mana per rank through five, 0.5 thereafter, once per authoritative cast; cap half paid cost. No burn ticks, secondary procs or empty casts. |
| rogue | `venom_throw` / Venom Throw | active / 8 | single; 22; 4.5s; 80 / 0 | Ranged Combo finisher; spends all points for +75% damage per point. Applies no poison; Poison Blade prepares it. |
| rogue | `poison_extension` / Poison Extension | passive / 1 | self; 0; 0s; 0 / 0 | Positive primary Finisher / Venom Burst / Venom Throw hit extends pre-existing owned poison by 0.2s per rank through five, 0.1s thereafter, only toward 6s remaining; longer poison is unchanged. Once per victim/cast. No new poison, ticks or secondary procs. |
| martial_artist | `turning_sweep` / Turning Sweep | active / 8 | direction; 16; 4s; 40 / 0 | Forward physical cone; consumes Flow for +35% damage per point. Counter Cadence reduces cost during Counter readiness. |
| martial_artist | `counter_cadence` / Counter Cadence | passive / 1 | self; 0; 0s; 0 / 0 | Flurry / Turning Sweep cost 4% less per rank through five, 2% thereafter while owned Counter is ready. Shared discount cap 50%; no Counter refresh, retaliation or Evade trigger. |
| summoner | `directed_ward` / Directed Ward | active / 8 | self; 20; 9s; 0 / 0 | Existing living owned Guard/Spirit gain +25% attack speed and +20% movement speed for ranked duration; no owner buff, heal, summon or order change. |
| summoner | `paired_binding` / Paired Binding | passive / 1 | self; 0; 0s; 0 / 0 | Spirit Ward / Directed Ward cost 4% less per rank through five, 2% thereafter only with both learned Summon Guard and Summon Spirit equipped. Shared discount cap 50%; no summon discount or minion proc. |
| knight | `resolve_wave` / Resolve Wave | active / 8 | direction; 20; 5s; 40 / 0 | Forward Resolve-funded physical cone and 30% slow; no Guard or zone. Sanctuary Momentum rewards staying inside Sanctuary. |
| knight | `sanctuary_momentum` / Sanctuary Momentum | passive / 1 | self; 0; 0s; 0 / 0 | Judgment / Resolve Wave cost 4% less per rank through five, 2% thereafter inside owned active Sanctuary with Sanctuary equipped. Shared discount cap 50%; outside zone, Guard and hazards excluded. |
| barbarian | `fury_surge` / Fury Surge | active / 8 | self; 20; 8s; 0 / 0 | Spend Fury for a short +20% attack/movement speed window; no attack-power or mitigation bonus. Can consume Calm Cycle. |
| barbarian | `calm_cycle` / Calm Cycle | passive / 1 | self; 0; 0s; 0 / 0 | Positive Fury Strike outside Berserk readies one 2s token. Next paid Heavy Swing / Ground Slam / Fury Surge outside Berserk consumes it, refunding 0.8 Fury per rank through five, 0.4 thereafter; cap half paid cost. Refresh replaces token; no secondary hit or Evade trigger. |
| assassin | `prepared_dart` / Prepared Dart | active / 8 | single; 14; 3s; 90 / 0 | Physical ranged preparation hit: requires the owned Mark target still preparing. Never consumes or extends Mark; Measured Step enables Mobile Preparation. |
| assassin | `mobile_preparation` / Mobile Preparation | passive / 1 | self; 0; 0s; 0 / 0 | Successful Measured Step opens one refreshable 2s window: Patient Mark / Prepared Dart cost 4% less per rank through five, 2% thereafter. Shared discount cap 50%; no Mark duration change; walking and Evade excluded. |
