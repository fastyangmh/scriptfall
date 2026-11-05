"""One API catalog shared by the game browser and generated Markdown reference."""

import argparse
import inspect
from dataclasses import dataclass
from pathlib import Path

from scriptfall.scripting.api import EventsAPI, PlayerAPI, WorldAPI

# Descriptions/examples belong here; signatures and return types come from Python.
DETAILS = {
    "world.journey": (
        "Immutable seven-chapter journey derived from level and successfully exited normal tiers/Trials. Fields: chapters, current_chapter (ID or None), completed, next_action, completed_chapters. Chapter fields: id, name, story, aftermath, completed, progress, required, remaining_tiers, remaining_trials, required_level, level_reached. Each required tier/Trial counts once; level 40 is the final extra goal. Repeats, deaths, retreats and unexited objectives do not complete goals. No rewards, unlock changes, RNG, commands or save writes; existing saves retain earned recognition. Guidance is advisory, not a difficulty guarantee.",
        "print(world.journey.next_action)",
    ),
    "player.talent_points": ("Available Talent Points: earned milestone points minus weighted 1/1/2 node costs. One point granted at each of levels 20,24,28,32,36,40; maximum six earned points.", "print(player.talent_points)"),
    "player.talents": ("Six immutable class nodes: stable IDs, paths, tiers, costs, prerequisites, exact effects/magnitudes/caps and allocated/available/locked state. Separate from Skill, Attribute and Paragon Points.", "print(player.talents())"),
    "player.preview_talent": ("Pure allocation preview: proposed recipe, weighted cost/spent/available Talent Points, active effect contracts and combined final Stats. Conditional effects remain factual contracts; no RNG or mutation.", "print(player.preview_talent(player.talents()[0].id))"),
    "player.allocate_talent": ("Queue one allocation through the same living-town command as manual input. Prerequisites and weighted budget are revalidated. One save; failure restores allocation, stats/vitals and tokens.", "player.allocate_talent(player.talents()[0].id)"),
    "player.reset_talents": ("Queue free town reset and refund all weighted Talent costs. Preserve skills, attributes, Paragon, gear and cooldowns; absolute vitals clamp without refill. Invalid boosted class windows reconcile only after successful persistence.", "player.reset_talents()"),
    "player.set_protected": (
        "Set sale/salvage protection explicitly by owned stable ID. Living town character required; stashed items also require chest proximity. Persists before item_protection_changed; failure emits item_protection_rejected. ItemView.protected is immutable. Does not protect dropping, modification or other item loss.",
        "player.set_protected(player.inventory()[0].id, True)",
    ),
    "player.preview_sell": (
        "Pure immutable explicit-ID Merchant quote (1–30 unique carried IDs). Exact item views, rejection reasons, Legendary/Set/enhancement warnings and aggregate Gold. No mutation/save/RNG/events. executable is false if any item or service is invalid.",
        "print(player.preview_sell((player.inventory()[0].id,)))",
    ),
    "player.preview_salvage": (
        "Pure immutable explicit-ID Blacksmith quote (1–30 unique carried IDs). Exact views, per-item materials/rejections, warnings and totals. Protection, ownership/location, living town service proximity and balance limits apply.",
        "print(player.preview_salvage((player.inventory()[0].id,)))",
    ),
    "player.sell_batch": (
        "Explicitly confirm a sell preview. Shared manual/Python authority revalidates exact character, IDs, item facts and transaction sequences. Stale or invalid quotes reject the whole batch; repreview. One save, all-or-nothing rollback. item_batch_completed/rejected carries immutable factual receipt (success, action, ids, Gold, materials, unlocked powers, message). Replay cannot reward twice.",
        "quote = player.preview_sell((player.inventory()[0].id,))\nif quote.executable: player.sell_batch(quote)",
    ),
    "player.salvage_batch": (
        "Explicitly confirm a salvage preview under the same exact-intent, carried-only, protection, service, stale rejection and atomic save contract. Receipt reports exact aggregate materials and newly unlocked powers only after persistence succeeds.",
        "quote = player.preview_salvage((player.inventory()[0].id,))\nif quote.executable: player.salvage_batch(quote)",
    ),
    "player.stash_capacity": (
        "Current character equipment stash limit: 60, separate from the unchanged 30 carried slots.",
        "print(len(player.stash()), player.stash_capacity)",
    ),
    "player.stash": (
        "Immutable equipment observations owned by the current character, in stable stash slot order. Inspection is available outside town; stash never contributes stats or carried services.",
        "for item in player.stash(): print(item.id, item.name)",
    ),
    "player.deposit": (
        "Queue one carried equipment ID into this character's stash. Revalidates living/town/proximity, ownership, location and capacity at execution. Equipped items cannot be deposited; rejection emits stash_rejected, success item_deposited only after persistence.",
        "if player.inventory(): player.deposit(player.inventory()[0].id)",
    ),
    "player.withdraw": (
        "Queue one stashed ID into carried inventory through the same town authority and atomic persistence. Rejection emits stash_rejected; success item_withdrawn. No automatic equip or bulk transfer.",
        "if player.stash(): player.withdraw(player.stash()[0].id)",
    ),
    "player.minions": (
        "Immutable owned minion ID/type, owner identity, source skill, health, state and order. Position requires a discovered tile and current owner sight; target IDs must also occur in world.enemies(). Owned health and identity remain readable when position is hidden. Three total, two per type; transient and never restored from saves.",
        "print(player.minions())",
    ),
    "player.focus_minions": (
        "Queue focus on an explicitly supplied visible enemy. Requires a living Summoner with active minions and revalidates visibility at execution. No immediate damage, healing or skill-cooldown reset. Accepted Focus can activate the equipped Concordant Host four-piece attack-speed window when both minion types are alive, and the allocated Command Window Talent; rejected orders activate neither.",
        "target = world.nearest_enemy()\nif target: player.focus_minions(target)",
    ),
    "player.regroup_minions": (
        "Queue legal regroup movement toward the owner. Requires a living Summoner with active minions. Does not teleport, heal, reset skill cooldowns or attack while regrouping; Focus resumes engagement. Accepted Regroup can activate equipped Regrouping Stride movement speed and the allocated Command Window Talent, subject to their finite gates.",
        "player.regroup_minions()",
    ),
    "player.paragon": (
        "Immutable character-specific level 0–20, XP, xp_required (zero at cap), capped, allocations and available_points. Unlocks at normal level 40; no Skill or attribute Points.",
        "print(player.paragon.level, player.paragon.xp, player.paragon.available_points)",
    ),
    "player.preview_paragon": (
        "Pure before/after final Stats, current investment, cost, remaining budget, nominal flat effect, node_cap and limited flag. IDs: max_health (+10), armor (+1), max_resource (+2), resource_regeneration (+0.2/second) per point; normal stat resolver/caps apply. Does not spend/save/emit or consume RNG.",
        'print(player.preview_paragon("armor"))',
    ),
    "player.allocate_paragon": (
        "Queue shared living-character, level-40, town-only investment. Positive integer quantity, node cap 10 and earned budget revalidated at execution. Vitals only clamp; no free healing or cooldown reset.",
        'player.allocate_paragon("armor", 1)',
    ),
    "player.reset_paragon": (
        "Queue free town-only reset of Paragon allocations. Preserves earned level/XP, skills, attributes, gear, currencies and scripts; presets also preserve Paragon.",
        "player.reset_paragon()",
    ),
    "player.equipment_sets": (
        "Frozen worn Set facts: IDs, class requirement, distinct equipped pieces and cumulative active/locked thresholds. Inventory pieces do not count.",
        "for s in player.equipment_sets(): print(s.name, s.equipped_pieces, s.bonuses)",
    ),
    "player.active_set_bonuses": (
        "Frozen active equipped Set thresholds; removal takes effect immediately. No strategy recommendations.",
        "for b in player.active_set_bonuses(): print(b.set_id, b.pieces, b.description)",
    ),
    "world.material_drops": (
        "Known material drops, separate from equipment filters; ordinary pickup command.",
        "for drop in world.material_drops(): player.pickup(drop)",
    ),
    "player.consumables": (
        "Frozen definitions, owned stack quantities, remaining cooldown seconds, ready and rejection_reason. Readiness describes this observation; use revalidates on execution.",
        "print(player.consumables())",
    ),
    "player.potion_count": (
        "Owned quantity for the explicit consumable ID.",
        "print(player.potion_count())",
    ),
    "player.use_consumable": (
        "Queue potion use through shared rules: living, owned, injured, cooldown ready. Town/dungeon/combat allowed.",
        'player.use_consumable("health_potion")',
    ),
    "player.enhancement_cost": (
        "Pure next-step Gold/material quote for owned equipment; pricing level stops at the base/rarity's last definition threshold (Common 1, others 40). Stored item level is unchanged; +5 cap raises an error. Enhancement scales original base modifiers only, leaving affixes/Set/Legendary power unchanged. Enhancement itself is manual Blacksmith service.",
        "print(player.enhancement_cost(player.inventory()[0]))",
    ),
    "player.gold": (
        "Owned integer Gold; read-only, persisted per character.",
        "print(player.gold)",
    ),
    "world.gold_drops": (
        "Known Gold drops; currency is separate from equipment filtering. Pickup uses the ordinary command.",
        "for drop in world.gold_drops(): player.pickup(drop)",
    ),
    "world.town_npcs": (
        "Frozen NPC definitions in town, including positions, ranges and services.",
        "print(world.town_npcs())",
    ),
    "world.merchant_offers": (
        "Fixed merchant equipment and consumable offers and integer prices in town; purchases use the manual service panel.",
        "print(world.merchant_offers())",
    ),
    "player.skill_points": (
        "Unspent points: two per character level.",
        "print(player.skill_points)",
    ),
    "player.available_skills": (
        "Frozen class skill catalog with ranks, category, slot, next_rank, next_rank_level, next_rank_cost and upgrade_reason. next_effective_definition and next_effective_cooldown show current-context next-rank cast values; unavailable mechanics yield None. next_effective_stats shows equipped passive stat changes with capped_stat_fields for no effective gain. skill_points is the remaining shared budget.",
        "for s in player.available_skills(): print(s.id, s.rank, s.next_rank)",
    ),
    "player.learned_skills": (
        "Learned rank-one-or-higher skills, including level-gated starter skills.",
        "print(player.learned_skills())",
    ),
    "player.equipped_skills": (
        "All skill gems on the board, including passives and active gems without a quick binding.",
        "print(player.equipped_skills())",
    ),
    "player.skill_slots": (
        "The four manual quick bindings (indices 0–3). A bound socketed skill ID or None occupies each position. The board can hold more than four skill gems.",
        "print(player.skill_slots())",
    ),
    "player.gem_board": (
        "Immutable 5×5 skill board. placements exposes gem_id, x, y and rotation; bindings exposes four optional shortcuts. placed_skills includes unbound socketed skills. links(skill_id) reports compatible edge-adjacent support IDs once per support. stock (physical copies), variants, ash and auto_cast describe this character's configuration.",
        'board = player.gem_board()\nprint(board.placements, board.links("fireball"))',
    ),
    "player.place_gem": (
        "Queue placement or movement of an owned gem on the board. Coordinates are zero-based from the top left, rotation is 0–3 quarter turns. Placement requires a living character in town and an eligible owned gem. A new skill fills a free shortcut when available. Moving a placed gem preserves its binding. Illegal overlaps and out-of-bounds footprints reject the change.",
        'player.place_gem("wide_link", 2, 2)',
    ),
    "player.preview_gem": (
        "Return a detached proposed board using the actual placement and link rules. An invalid proposal raises ValueError. No materials are spent, commands submitted or game state changed. place_gem revalidates when its command runs.",
        'try:\n    proposed = player.preview_gem("wide_link", 2, 2)\n    print(proposed.links("fireball"))\nexcept ValueError as reason:\n    print(reason)',
    ),
    "player.remove_gem": (
        "Queue removal of a placed gem in town. The gem can be placed again. Removing a skill gem also clears its quick binding.",
        'player.remove_gem("wide_link")',
    ),
    "player.gem_shapes": (
        "Shape IDs currently owned for this gem type, including base when available. The selected shape is independent of the other owned copies.",
        'print(player.gem_shapes("wide_link"))',
    ),
    "player.select_gem_shape": (
        "Queue selection of an owned shape in town. A placed gem keeps its anchor, rotation and shortcut when the selected footprint fits. Invalid selections leave the layout intact; remove the gem before switching if its new shape needs more room.",
        'if "compact" in player.gem_shapes("wide_link"):\n    player.select_gem_shape("wide_link", "compact")',
    ),
    "player.bind_gem": (
        "Assign a placed skill to one of four manual quick bindings (0–3) in town. Replacing a binding keeps both gems on the board; pass None to clear just that shortcut.",
        'player.bind_gem("fireball", 0)',
    ),
    "player.reroll_gem": (
        "Queue a shape reforge in town. The recipe consumes three copies of the same eligible gem and 1,000 ash, and returns one gem with the new footprint to storage. Insufficient materials reject the change.",
        'player.reroll_gem("wide_link")',
    ),
    "player.set_gem_autocast": (
        "Queue enabling or disabling native casting for placed active gems. An active Python policy owns combat while it is running. Pausing the policy allows native casting to resume if enabled. Explicit combat actions take priority.",
        'player.set_gem_autocast(True)',
    ),
    "player.skill_rank": (
        "Paid mastery rank (zero when unknown or unlearned). A level-eligible physical skill gem can be placed and cast at base power without buying rank one.",
        'print(player.skill_rank("fireball"))',
    ),
    "player.learn_skill": (
        "Learn a class skill gem for one point in town, respecting class and level. Place it on the board to use it.",
        'player.learn_skill("burning_soul")',
    ),
    "player.upgrade_skill": (
        "Queue the next rank in town through live level and point checks; maximum rank 10. Ranks 6–10 require levels 21/25/30/35/40 and cost 2/2/3/3/4 points.",
        'player.upgrade_skill("fireball")',
    ),
    "player.equip_skill": (
        "Compatibility command to equip a learned gem at quick binding 0–3, replacing its previous occupant. Use place_gem and bind_gem for explicit board layouts.",
        'player.equip_skill("burning_soul", 3)',
    ),
    "player.unequip_skill": (
        "Compatibility command that removes the bound gem from the board in town. Learned mastery remains. To clear only the shortcut, use bind_gem(None, slot).",
        "player.unequip_skill(3)",
    ),
    "player.build_presets": (
        "Immutable owned recipes with valid/reason and matches_current; at most three per character. Recipes include ID/name/owner/class, allocations, all mastery ranks, gem layout, four quick bindings, format_version and optional exact equipment identities; equipment_captured is factual. Valid/reason covers the build; preview checks equipment availability.",
        "print(player.build_presets())",
    ),
    "player.save_build_preset": (
        "Queue saving the current complete build under a unique NFC/casefold name (1–24 characters, no controls). Living town only; active build unchanged. Talents are captured, including an explicit empty recipe. capture_equipment=False defaults to Build only; True captures all nine slots including empties by exact item ID, never Paragon.",
        'player.save_build_preset("Durable", capture_equipment=True)',
    ),
    "player.rename_build_preset": (
        "Queue renaming by stable owned preset ID in town; does not change active build.",
        'player.rename_build_preset(player.build_presets()[0].id, "防禦")',
    ),
    "player.overwrite_build_preset": (
        "Explicitly queue replacing the selected owned recipe with the current complete build; name and ID stay. capture_equipment=False selects Build only; True captures exact current equipment. Living town only.",
        "player.overwrite_build_preset(player.build_presets()[0].id)",
    ),
    "player.preview_build_preset": (
        "Pure preview: mode='full' checks captured exact equipment across this character's equipped/inventory/stash locations; mode='build_only' intentionally keeps current gear. Returns equipment_captured, equipment_changes, equipment_reasons, resulting_sets, Talent changes/effects/available points, gem_layout_before and gem_layout_after, build differences and before/after Stats. Missing/invalid/capacity failures reject full application; no mutation/save/RNG.",
        "print(player.preview_build_preset(player.build_presets()[0].id))",
    ),
    "player.apply_build_preset": (
        "Queue validated atomic free reallocation in town; includes unequipped investments. mode='full' applies build plus equipment if captured; mode='build_only' intentionally ignores equipment. Final location planning prefers inventory then stash for displaced gear. Preserve Paragon/cooldowns, clamp current absolute vitals and reconcile dependent effects after success. Talents apply atomically in both modes; historical recipes without Talents preserve the current allocation. One required save before preset_changed; failures restore build, Talents, equipment, inventory, stash and vitals.",
        "player.apply_build_preset(player.build_presets()[0].id)",
    ),
    "player.delete_build_preset": (
        "Explicitly queue deleting an owned recipe by ID in living town; active build unchanged.",
        "player.delete_build_preset(player.build_presets()[0].id)",
    ),
    "player.attribute_points": (
        "Unspent level-derived attribute points, separate from Skill Points.",
        "print(player.attribute_points)",
    ),
    "player.attributes": (
        "Immutable Strength/Dexterity/Intelligence allocation views with per-point common and additional class modifiers.",
        "print(player.attributes())",
    ),
    "player.preview_attribute": (
        "Pure current-observation preview: cost, remaining budget, common/additional modifiers, before/after Stats, changes and capped/no-gain fields. Raises ValueError for invalid requests; does not spend or save.",
        'print(player.preview_attribute("strength", 1))',
    ),
    "player.allocate_attribute": (
        "Queue a positive integer allocation; execution rechecks live town eligibility and budget. Saves transactionally before success; failure rolls back.",
        'player.allocate_attribute("strength", 1)',
    ),
    "player.reset_attributes": (
        "Queue free town attribute reset; skills/equipment/currencies unchanged. HP/resource amounts clamp without healing.",
        "player.reset_attributes()",
    ),
    "player.respec_skills": (
        "Free town reset: starter ranks/loadout and all earned points restored.",
        "player.respec_skills()",
    ),
    "player.hp": ("Current health.", "print(player.hp)"),
    "player.max_hp": ("Maximum health after all modifiers.", "print(player.max_hp)"),
    "player.hp_percent": (
        "Health percentage from 0 to 100.",
        "if player.hp_percent < 30: player.stop()",
    ),
    "player.position": ("Current world coordinates.", "x, y = player.position"),
    "player.class_name": ("Character class display name.", "print(player.class_name)"),
    "player.resource_name": (
        "Class resource display name.",
        "print(player.resource_name)",
    ),
    "player.resource": ("Current resource.", "print(player.resource)"),
    "player.max_resource": ("Maximum resource.", "print(player.max_resource)"),
    "player.level": ("Current level, capped at 40.", "print(player.level)"),
    "player.xp": ("XP accumulated toward the next level.", "print(player.xp)"),
    "player.xp_to_next_level": (
        "XP still needed; zero at cap.",
        "print(player.xp_to_next_level)",
    ),
    "player.progress_to_next_level": (
        "Next-level progress as a fraction.",
        "print(player.progress_to_next_level)",
    ),
    "player.stats": (
        "Frozen final character stats, without subjective scores.",
        "print(player.stats.attack_power)",
    ),
    "player.loot_filter": ("Immutable ground presentation booleans: common, magic, rare, legendary, set, gold, materials. Sets use their separate rule. World queries remain independent.", "print(player.loot_filter)"),
    "player.auto_loot_policy": ("Immutable independent pickup category booleans; no equipment scoring or automatic equipment actions.", "print(player.auto_loot_policy)"),
    "player.auto_loot_enabled": ("Opt-in nearby pickup; disabled by default. Existing pickup radius and sight rules apply.", "print(player.auto_loot_enabled)"),
    "player.auto_loot_status": ("Factual last scan status; inventory-full drops remain in world. Pickup uses the normal deferred application save lifecycle.", "print(player.auto_loot_status)"),
    "player.pickup_range": ("Maximum pickup distance.", "print(player.pickup_range)"),
    "player.interaction_range": (
        "Maximum object interaction distance.",
        "print(player.interaction_range)",
    ),
    "player.inventory_capacity": (
        "Maximum carried item count.",
        "print(player.inventory_capacity)",
    ),
    "player.evade": (
        "Queue universal Evade: explicit cardinal name or (dx, dy), normalized in world space. Up to 40 units, 0.20s direct-enemy-hit window, two charges, sequential fixed 4s recharge. Geometry/known terrain may shorten movement; fully blocked intents consume nothing.",
        'player.evade((1, -1))',
    ),
    "player.evade_state": (
        "Frozen charges, max_charges, next_charge_seconds, active, distance, window_seconds, recharge_seconds and status. No incoming-hit prediction. Charges survive map changes; active windows do not. Fresh process starts full.",
        'print(player.evade_state)',
    ),
    "player.move": (
        "Queue movement in north/south/east/west direction.",
        'player.move("east")',
    ),
    "player.move_to": (
        "Queue navigation to known coordinates; no teleport.",
        "player.move_to(100, 105)",
    ),
    "player.stop": ("Cancel movement and automatic attack pursuit.", "player.stop()"),
    "player.attack": (
        "Pursue a visible enemy and repeat the basic skill.",
        "player.attack(world.nearest_enemy()) # guard against None",
    ),
    "player.cast": (
        "Queue a cast. Targeting, cooldown, resource and unlock rules apply.",
        'player.cast("fireball", world.nearest_enemy())',
    ),
    "player.skills": (
        "Frozen views of all skill gems placed on the board, including locked starter gems. The tuple can be empty. slot is the optional manual quick binding; an unbound gem still works. definition, resource_cost and cooldown reflect rank and linked supports. effective_definition, effective_resource_cost and effective_cooldown describe current pre-target cast preparation; None with preview_reason means a mechanic requirement is inactive, or a passive has no cast preview. remaining_cooldown is the existing countdown. Berserk exposes active_remaining and recovery_remaining (countdown minus active window); its paired effect grants +25% attack power and +20% eligible incoming combat damage. Fury Strike generates ranked Fury on positive owner hits once per action, capped at 15. Effective values do not promise cast eligibility, target damage, refunds or future procs.",
        "for skill in player.skills(): print(skill.id, skill.unlocked)",
    ),
    "player.unlocked_skills": (
        "Currently unlocked skill views.",
        "for skill in player.unlocked_skills(): print(skill.id)",
    ),
    "player.skill_ready": (
        "Equipped active skill: alive, unlocked, enough resource and off cooldown, using the authoritative effective cost and current mechanic rejection reason for every loadout. Includes Talent, Legendary and conditional Set cost changes. Does not check target range, visibility, placement or future refunds; Directed Ward still requires living eligible summons and Prepared Dart casting validates the preparing Mark target.",
        'if player.skill_ready("fireball"): print("ready")',
    ),
    "player.cooldown": (
        "Remaining simulation seconds for an owned skill gem, including stored or unmastered drops. Reading preserves the cooldown; unavailable skills raise ValueError.",
        "for skill in player.learned_skills(): print(skill.id, player.cooldown(skill.id))",
    ),
    "player.inventory": (
        "Frozen carried item views.",
        'rare = [i for i in player.inventory() if i.rarity in {"Rare", "Legendary"}]',
    ),
    "player.equipment": (
        "Read-only mapping from equipment slots to item views or None.",
        'print(player.equipment()["weapon"])',
    ),
    "player.pickup": (
        "Queue pickup; range, sight and capacity are validated.",
        "player.pickup(world.nearest_item()) # guard against None",
    ),
    "player.drop": (
        "Queue dropping a carried item.",
        "player.drop(player.inventory()[0]) # require a carried item",
    ),
    "player.equip": (
        "Queue equipment change; specify ring_1/ring_2 when desired.",
        "player.equip(player.inventory()[0]) # require a carried item",
    ),
    "player.unequip": (
        "Queue removal of an equipped item to inventory.",
        'player.unequip("weapon")',
    ),
    "player.compare": (
        "Read-only final stat deltas for a known candidate; strategy decides trade-offs.",
        "changes = player.compare(player.inventory()[0])",
    ),
    "player.interact": (
        "Queue normal door/chest/shrine/entrance/exit interaction.",
        "door = world.nearest_door()\nif door and world.can_interact(door): player.interact(door)",
    ),
    "player.explore": (
        "Queue exploration of discovered frontiers. Enemies observable through world.enemies() interrupt it; a physically visible enemy on an undiscovered tile does not block exploration.",
        "player.explore()",
    ),
    "world.enemies": (
        "Living enemies on discovered tiles within 112 world units and unobstructed current sight in dungeons. Town retains open visibility. Reading does not discover terrain. The same roster controls Explore interruption and first-discovery events.",
        "for enemy in world.enemies(): print(enemy.name)",
    ),
    "world.nearest_enemy": (
        "Nearest enemy from world.enemies(), or None.",
        "enemy = world.nearest_enemy()",
    ),
    "world.nearest_material": (
        "Nearest discovered ground material or None.",
        "material = world.nearest_material()",
    ),
    "world.nearest_gold": (
        "Nearest discovered ground gold or None.",
        "gold = world.nearest_gold()",
    ),
    "world.enemies_in_range": (
        "Enemies from world.enemies() within a Euclidean radius.",
        "nearby = world.enemies_in_range(40)",
    ),
    "world.items": (
        "Loot on discovered tiles; pickup still requires current sight/range.",
        "for item in world.items(): print(item.rarity, item.item_level)",
    ),
    "world.nearest_item": (
        "Nearest discovered ground item or None.",
        "item = world.nearest_item()",
    ),
    "world.distance": (
        "Euclidean distance between coordinate pairs or known views.",
        "print(world.distance(player.position, (100, 105)))",
    ),
    "world.nearest_chest": (
        "Nearest discovered chest, including used ones.",
        "chest = world.nearest_chest()",
    ),
    "world.nearest_shrine": (
        "Nearest discovered shrine, including used ones.",
        "shrine = world.nearest_shrine()",
    ),
    "world.nearest_door": (
        "Nearest discovered door, including open ones.",
        "door = world.nearest_door()",
    ),
    "world.current_map": ("Map display name.", "print(world.current_map())"),
    "world.in_town": (
        "Whether the player is in town.",
        'if world.in_town(): print("town")',
    ),
    "world.in_dungeon": (
        "Whether the player is in a dungeon.",
        "if world.in_dungeon(): player.explore()",
    ),
    "world.completed_runs": (
        "Number of completed dungeon runs.",
        "print(world.completed_runs)",
    ),
    "world.doors": (
        "Discovered immutable door views.",
        'closed = [d for d in world.doors() if d.state == "closed"]',
    ),
    "world.chests": (
        "Discovered immutable chest views.",
        'unused = [c for c in world.chests() if c.state == "unused"]',
    ),
    "world.objective": (
        "Immutable objective type, name, requirement, progress/required, completed, boss_defeated and next_action. None outside normal dungeons. Purge counts initial hostiles including the boss; Seal Breaker requires all seals plus the boss. No hidden target data.",
        "print(world.objective())",
    ),
    "world.seals": (
        "Only discovered objective seals, using ordinary ObjectView facts. Activate once with player.interact through shared manual/Python authority.",
        "for seal in world.seals(): print(seal.name, seal.state)",
    ),
    "world.dungeon_events": (
        "Discovered immutable optional events: state, wave, public requirements and accept/leave choices.",
        'optional = [e for e in world.dungeon_events() if e.state in ("unused", "available")]',
    ),
    "player.choose_event": (
        "Choose accept or leave at a discovered nearby dungeon event; validates costs and single use.",
        'player.choose_event("run1:event:20", "leave")',
    ),
    "world.shrines": (
        "Discovered immutable shrine views.",
        'unused = [s for s in world.shrines() if s.state == "unused"]',
    ),
    "world.entrance": (
        "Discovered dungeon entrance or None.",
        "entrance = world.entrance()",
    ),
    "world.exit": (
        "Discovered exit or None; never reveals a hidden exit.",
        "portal = world.exit()",
    ),
    "world.exit_available": (
        "Whether a discovered exit is active.",
        'if world.exit_available(): print("exit unlocked")',
    ),
    "world.exploration_complete": (
        "Whether there is no reachable known exploration frontier.",
        "print(world.exploration_complete())",
    ),
    "world.is_walkable": (
        "Whether coordinates are known and walkable.",
        "print(world.is_walkable(100, 105))",
    ),
    "world.is_visible": (
        "Whether known geometry permits current sight within 112 world units. Unknown tiles block this read-only query; it does not discover terrain. Town returns True.",
        "print(world.is_visible(100, 105))",
    ),
    "world.can_interact": (
        "Whether a discovered object is in range and unobstructed; also inspect its state.",
        "door = world.nearest_door()\nif door: print(world.can_interact(door))",
    ),
    "world.path_to": (
        "Path through known terrain only; closed-door goal approaches a neighboring tile. Discovery or current sight does not guarantee reachability. Routes may bend around walls; movement casts require their own direct geometry and range checks.",
        "path = world.path_to(100, 105)",
    ),
    "world.available_dungeon_tiers": (
        "Unlocked tier numbers.",
        "tiers = world.available_dungeon_tiers()",
    ),
    "world.current_dungeon_tier": (
        "Current tier or None in town.",
        "print(world.current_dungeon_tier())",
    ),
    "world.available_dungeon_themes": (
        "Unlocked theme IDs, derived from level: ashen_catacombs at level 1; infernal_crypt, winding_ossuary and ember_halls at level 10.",
        "print(world.available_dungeon_themes())",
    ),
    "world.current_dungeon_theme": (
        "Current theme ID or None outside a dungeon.",
        "print(world.current_dungeon_theme())",
    ),
    "world.hazards": (
        "Warnings and active ground hazards whose own position is on a discovered tile within 112 world units and current sight in dungeons; the caster may be hidden. Frozen position, radius, remaining simulation seconds, damage type, duration and label (BLAST/SLAM/VOLATILE/ARCANE WARNING/ARCANE ACTIVE/HEX WARNING/HEX ACTIVE/WARDEN CLEAVE). Warning expiry resolves a mechanic; an active zone remains hazardous. No hidden enemy state.",
        "for hazard in world.hazards(): print(hazard.position, hazard.radius, hazard.remaining)",
    ),
    "world.enter_dungeon": (
        "Queue tier-selected entry. Town, entrance range and level locks apply. Explicit seed must be a non-bool integer from -9223372036854775808 to 9223372036854775807; invalid seeds reject entry without changing run history. None uses character seed plus entered-run count with signed 64-bit wrap.",
        "world.enter_dungeon(tier=max(world.available_dungeon_tiers()))",
    ),
    "world.exit_dungeon": (
        "Queue exit. Requires active discovered portal in interaction range.",
        "world.exit_dungeon()",
    ),
    "world.return_to_town": (
        "Queue retreat from anywhere in a dungeon while alive, through the same command as the Return to town key. Abandons the run even if its exit is active: no completion XP, rewards or unlocks. Keeps earned XP, owned items, Gold and materials; clears transient encounters and uncollected ground loot, then restores HP and resource. Emits run_failed with reason='returned_to_town', without player_died. Rejected outside a living dungeon. Entry and retreat queued together take separate ticks so both run-history transitions are recorded.",
        "if world.in_dungeon() and player.hp > 0: world.return_to_town()",
    ),
    "events.tick": ("Current simulation tick.", "print(events.tick)"),
    "events.recent": (
        "Newest retained events in chronological order; default 50, maximum history 512. Enemy identities follow discovered-tile/current-sight disclosure when published; frozen history remains after an observed actor leaves sight.",
        "for event in events.recent(): print(event.type)",
    ),
    "events.since": (
        "Retained events with ticks strictly greater than the argument.",
        "for event in events.since(last_tick): print(event.type)",
    ),
    "events.after": (
        "Retained events with IDs strictly greater than the argument; no same-tick duplicates.",
        "for event in events.after(last_id): print(event.type)",
    ),
}

DETAILS.update(
    {
        "player.materials": (
            "Read-only material quantities.",
            "print(player.materials())",
        ),
        "player.legendary_powers": (
            "Frozen unlocked power views. class_id states eligibility; possessing a power never grants another class mechanic. Equipped duplicate IDs activate once.",
            "print(player.legendary_powers())",
        ),
        "player.salvage_yield": (
            "Deterministic material preview for a carried item.",
            "print(player.salvage_yield(player.inventory()[0]))",
        ),
        "player.salvage": (
            "Destroy a carried item in town, grant materials and extract its power.",
            "if world.in_town(): player.salvage(player.inventory()[0])",
        ),
        "player.reroll_cost": (
            "Next reroll material cost; increases with item reroll count.",
            "print(player.reroll_cost(player.inventory()[0]))",
        ),
        "player.reroll_options": (
            (
                "Up to three deterministic, immutable choices, preserving affix kind and legal "
                "families."
            ),
            "print(player.reroll_options(player.inventory()[0], 0))",
        ),
        "player.reroll": (
            (
                "Commit a zero-based choice in town; first reroll locks this slot. Optional sequence "
                "rejects stale previews."
            ),
            (
                "options = player.reroll_options(player.inventory()[0], 0)\n"
                "if options: player.reroll(player.inventory()[0], 0, 0, sequence=options[0].sequence)"
            ),
        ),
        "player.apply_legendary_power": (
            (
                "Replace a carried Legendary power with an unlocked eligible power; costs "
                "one essence."
            ),
            'player.apply_legendary_power(player.inventory()[0], "twin_flame")',
        ),
        "world.available_challenges": (
            "Unlocked levels 1–15; requires level 20 and completed normal Tier 7.",
            "print(world.available_challenges())",
        ),
        "world.highest_completed_challenge": (
            "Highest successfully returned challenge; zero if none.",
            "print(world.highest_completed_challenge())",
        ),
        "world.challenge_progress": (
            "Frozen completion/access facts for all fifteen challenges.",
            "print(world.challenge_progress())",
        ),
        "world.mutators": (
            "Immutable active mutator records: id, name, description, challenge.",
            "print(world.mutators())",
        ),
        "world.mutator_challenge": (
            "Total active mutator challenge value (0–6).",
            "print(world.mutator_challenge())",
        ),
        "world.mutator_reward_percent": (
            "Completion combat XP percentage (100–130), with integer-floor bonus.",
            "print(world.mutator_reward_percent())",
        ),
        "world.current_challenge": (
            "Current challenge level; zero outside challenge mode.",
            "print(world.current_challenge())",
        ),
        "world.challenge_modifiers": (
            "Factual current challenge modifier labels.",
            "print(world.challenge_modifiers())",
        ),
        "world.enter_challenge": (
            "Queue shared Tier 7 entrance command with finite challenge/access validation. Seeds follow enter_dungeon: non-bool signed 64-bit integers, or None for the wrapped character seed plus entered-run count.",
            "if 1 in world.available_challenges(): world.enter_challenge(1)",
        ),
        "world.start_training": (
            "Start/reset a fixed ten-simulation-second test near the town dummy.",
            "if world.in_town(): world.start_training()",
        ),
        "world.training_dummy": (
            "Visible permanent town dummy or test target; inspect training_results().active before selecting a training policy.",
            "dummy = world.training_dummy()\nif dummy and world.training_results().active: player.attack(dummy)",
        ),
        "world.training_results": (
            "Frozen damage, hits, criticals, duration, active and measured DPS.",
            "print(world.training_results())",
        ),
    }
)

DETAILS.update(
    {
        "player.mark": (
            "Owned immutable mark timer or None. Target ID is hidden outside current visibility. ready reports factual simulation readiness; no automatic strike.",
            "print(player.mark)",
        ),
        "player.combo_points": (
            "Current factual Combo Points; zero for other mechanics.",
            "print(player.combo_points)",
        ),
        "player.max_combo_points": (
            "Combo Point cap; zero for other mechanics.",
            "print(player.max_combo_points)",
        ),
        "player.flow": (
            "Current factual Flow; zero for other mechanics.",
            "print(player.flow)",
        ),
        "player.max_flow": (
            "Flow cap; zero for other mechanics.",
            "print(player.max_flow)",
        ),
        "player.flow_remaining": (
            "Seconds until current Flow expires.",
            "print(player.flow_remaining)",
        ),
        "player.effects": (
            "Immutable active status views, including Counter and Knight defenses. Shield Guard exposes committed unit direction, cone_cosine (0.5), remaining time and resolve_generated (window budget). Sanctuary exposes fixed position, radius and remaining time. Reads never generate Resolve or reveal hidden intentions.",
            "for effect in player.effects(): print(effect.id, effect.remaining)",
        ),
        "player.traps": (
            "Immutable views of your placed traps on known terrain.",
            "for trap in player.traps(): print(trap.position, trap.armed, trap.remaining)",
        ),
    }
)

ITEMS = {
    "stash",
    "stash_capacity",
    "deposit",
    "withdraw",
    "equipment_sets",
    "active_set_bonuses",
    "inventory",
    "equipment",
    "pickup",
    "drop",
    "equip",
    "unequip",
    "compare",
    "items",
    "nearest_item",
    "inventory_capacity",
    "pickup_range",
    "loot_filter",
    "auto_loot_policy",
    "auto_loot_enabled",
    "auto_loot_status",
}
SKILLS = {
    "paragon",
    "preview_paragon",
    "allocate_paragon",
    "reset_paragon",
    "talent_points",
    "talents",
    "preview_talent",
    "allocate_talent",
    "reset_talents",
    "build_presets",
    "save_build_preset",
    "rename_build_preset",
    "overwrite_build_preset",
    "preview_build_preset",
    "apply_build_preset",
    "delete_build_preset",
    "skills",
    "unlocked_skills",
    "skill_ready",
    "cooldown",
    "cast",
    "skill_points",
    "available_skills",
    "learned_skills",
    "equipped_skills",
    "skill_slots",
    "gem_board",
    "preview_gem",
    "gem_shapes",
    "select_gem_shape",
    "place_gem",
    "remove_gem",
    "bind_gem",
    "reroll_gem",
    "set_gem_autocast",
    "skill_rank",
    "learn_skill",
    "upgrade_skill",
    "equip_skill",
    "unequip_skill",
    "respec_skills",
}
NAVIGATION = {
    "move",
    "move_to",
    "stop",
    "explore",
    "path_to",
    "distance",
    "is_walkable",
    "is_visible",
    "exploration_complete",
}
CATEGORIES = ("player", "world", "events", "items", "skills", "navigation")


@dataclass(frozen=True)
class APIEntry:
    category: str
    name: str
    signature: str
    returns: str
    description: str
    example: str


def entries() -> tuple[APIEntry, ...]:
    result = []
    for namespace, cls in (
        ("player", PlayerAPI),
        ("world", WorldAPI),
        ("events", EventsAPI),
    ):
        for name, member in vars(cls).items():
            if name.startswith("_"):
                continue
            function = member.fget if isinstance(member, property) else member
            if not callable(function):
                continue
            signature = inspect.signature(function)
            signature = signature.replace(
                parameters=[
                    p for p in signature.parameters.values() if p.name != "self"
                ]
            )
            key = f"{namespace}.{name}"
            description, example = DETAILS[key]
            category = (
                "items"
                if name in ITEMS
                else "skills"
                if name in SKILLS
                else "navigation"
                if name in NAVIGATION
                else namespace
            )
            result.append(
                APIEntry(
                    category,
                    key,
                    key
                    if isinstance(member, property)
                    else key + str(signature).split(" -> ")[0],
                    inspect.formatannotation(signature.return_annotation),
                    description,
                    example,
                )
            )
    result.extend(
        (
            APIEntry(
                "items",
                "item.protected",
                "item.protected",
                "bool",
                "Protected from single/bulk sale and salvage only. Persistent canonical metadata; dropping, enhancement and reroll remain allowed. Old items default false.",
                "for item in player.inventory(): print(item.id, item.protected)",
            ),
            APIEntry(
                "items",
                "item.set_id",
                "item.set_id / item.set_piece_id / item.set_name / item.set_piece_name",
                "str | None",
                "Frozen explicit Set and piece identity, or None for ordinary items. Set pieces use Rare affixes and cannot receive Legendary powers.",
                "for item in player.inventory(): print(item.set_id, item.set_piece_id, item.set_name)",
            ),
            APIEntry(
                "items",
                "item.enhancement_level",
                "item.enhancement_level",
                "int",
                "Enhancement +0 through +5. Item name includes +N; base_stats and modifiers expose enhanced factual values. Affixes and Legendary power are unchanged.",
                "for item in player.inventory(): print(item.name, item.enhancement_level, item.base_stats)",
            ),
            APIEntry(
                "items",
                "item.legendary_power",
                "item.legendary_power",
                "LegendaryPowerView | None",
                "Frozen power ID, name, description and class_id. Only the matching class activates it; equipped duplicate IDs apply once. Inspect equipped items through player.equipment(). Old Legendaries may have no power. No item score.",
                "for item in player.inventory():\n    if item.legendary_power: print(item.legendary_power.id, item.legendary_power.description)",
            ),
            APIEntry(
                "skills",
                "skill.damage_type",
                "skill.damage_type",
                "DamageType",
                "Actual physical/fire/cold/lightning/poison damage metadata.",
                "for skill in player.skills(): print(skill.id, skill.damage_type)",
            ),
            APIEntry(
                "skills",
                "skill.tags",
                "skill.tags",
                "tuple[str, ...]",
                "Immutable factual damage, melee/ranged, area and movement tags.",
                "for skill in player.skills(): print(skill.id, skill.tags)",
            ),
            APIEntry(
                "skills",
                "skill.definition",
                "skill.definition",
                "SkillDefinition",
                "Frozen rank-resolved facts: hits, radius, chain_jumps, combo_gain, costs, buff/slow/poison/burn durations, resource generation and conditional status bonus. next_rank exposes the next breakpoint; definitions do not include equipment power modifications.",
                "for skill in player.available_skills(): print(skill.id, skill.definition.hits, skill.next_rank)",
            ),
            APIEntry(
                "world",
                "enemy.reach",
                "enemy.reach",
                "float",
                "Attack range of a currently visible enemy; frozen with its observation.",
                "for enemy in world.enemies(): print(enemy.reach)",
            ),
            APIEntry(
                "world",
                "enemy.attack_cooldown",
                "enemy.attack_cooldown",
                "float",
                "F18 visible monster IDs are bone_skirmisher, ossuary_brute, cinder_hexer and crypt_keeper. Remaining simulation seconds until a visible enemy ordinary attack can be ready. Does not predict its next action or reveal hidden attackers.",
                "for enemy in world.enemies(): print(enemy.attack_cooldown)",
            ),
        )
    )
    return tuple(result)


def markdown() -> str:
    output = [
        "# Public scripting API 1.0",
        "",
        "Canonical source: `src/scriptfall/scripting/reference.py` and live Python signatures. Both Markdown copies are generated.",
        "Regenerate each copy from the repository root:",
        "",
        "```sh",
        ".venv/bin/python -m scriptfall.scripting.reference --write API_REFERENCE.md",
        ".venv/bin/python -m scriptfall.scripting.reference --write src/scriptfall/resources/API_REFERENCE.md",
        "```",
        "",
    ]
    catalog = entries()
    for category in CATEGORIES:
        output += [f"## {category}", ""]
        for entry in catalog:
            if entry.category == category:
                output += [
                    f"### `{entry.signature}`",
                    "",
                    entry.description,
                    "",
                    f"Returns: `{entry.returns}`.",
                    "",
                    "```python",
                    entry.example,
                    "```",
                    "",
                ]
    from scriptfall.game.gems import SUPPORTS
    output += ["## Support and special gem catalog", "",
               "A support must touch a compatible skill horizontally or vertically. A class-specific support from another class activates when it also touches Prism. Effects apply once per support/skill pair.", "",
               "| ID | Name | Required skill tag | Native class | Effect |",
               "| --- | --- | --- | --- | --- |"]
    for key, gem in SUPPORTS.items():
        output.append(f"| `{key}` | {gem.name} | {gem.required_tag or '—'} | {gem.class_id or 'Any'} | {gem.description} |")
    output.append("")
    from scriptfall.game.items.powers import LEGENDARY_POWERS
    output += ["## Legendary power catalog", "",
               "Static power IDs persist without reroll on load. Power eligibility uses class, equipment type and minimum item level. Different powers follow their explicit mechanics; identical equipped IDs activate once. Set pieces cannot carry powers.", "",
               "| ID | Class | Eligible equipment types | Minimum item level | Effect |",
               "| --- | --- | --- | --- | --- |"]
    for power in LEGENDARY_POWERS.values():
        types = ", ".join(sorted(str(t) for t in power.allowed_item_types))
        output.append(f"| `{power.id}` | {power.class_id} | {types} | {power.min_item_level} | {power.description} |")
    from scriptfall.game.items.sets import EQUIPMENT_SETS
    output += ["", "## Equipment Set catalog", "",
               "Rare helmet/chest/gloves/boots; cumulative 2/3/4-piece thresholds require valid equipped pieces and the matching class. Inventory and stash do not count. Set IDs are preserved in supported saved builds.", "",
               "| ID | Name | Class | 2 pieces | 3 pieces | 4 pieces |",
               "| --- | --- | --- | --- | --- | --- |"]
    for definition in EQUIPMENT_SETS.values():
        descriptions = " | ".join(b.description for b in definition.bonuses)
        output.append(f"| `{definition.id}` | {definition.name} | {definition.class_id} | {descriptions} |")
    from scriptfall.game.skills import F19_SKILLS, SKILLS
    output += ["", "## F19 skill additions", "",
               "One optional active/passive per class. Placed gems of ranks 1–10 can be used independently of the four manual quick bindings. Values below are rank-one nominal facts; effective_definition/effective_resource_cost and next-rank views remain authoritative for the current build. Old characters receive no new grants. Use the generic player.cast(id, ...) API for equipped actives.", "",
               "| Class | ID / name | Type / level gate | Target; resource cost; cooldown; range / radius | Contract |",
               "| --- | --- | --- | --- | --- |"]
    for class_id, ids in F19_SKILLS.items():
        for id in ids:
            skill = SKILLS[id]
            output.append(f"| {class_id} | `{id}` / {skill.name} | {skill.category} / {skill.unlock_level} | {skill.targeting}; {skill.resource_cost:g}; {skill.cooldown:g}s; {skill.range:g} / {skill.area_of_effect:g} | {skill.description} |")
    output.append("")
    return "\n".join(output)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", type=Path)
    args = parser.parse_args()
    content = markdown()
    if args.write:
        args.write.write_text(content, encoding="utf-8")
    else:
        print(content)


if __name__ == "__main__":
    main()
