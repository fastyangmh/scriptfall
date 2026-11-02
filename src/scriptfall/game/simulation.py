"""Fixed-step room combat; all state mutations occur on the simulation thread."""
from collections import deque
from math import ceil, hypot, isfinite
from random import Random
from scriptfall.game.crafting import Crafting
from scriptfall.game.stats import StatModifier
from scriptfall.game.dungeon.mutators import recovery, views as mutator_views, challenge_value, reward_percent
from scriptfall.game.challenges import available_challenges, ChallengeView, modifier_labels, MAX_CHALLENGE
from scriptfall.game.training import TrainingMeasurement
from scriptfall.game.commands import CRAFT_COMMAND_TYPES, BUILD_COMMAND_TYPES
from scriptfall.game.items.powers import LEGENDARY_POWERS
from scriptfall.game.classes import CLASSES
from scriptfall.game.commands import Attack, CastSkill, Command, CommandQueue, ITEM_COMMAND_TYPES, WORLD_COMMAND_TYPES, Move, MoveTo, Evade, PickupItem, ReturnToTown, Stop
from scriptfall.game.combat.actions import SkillBook, apply_damage, cast_skill
from scriptfall.game.combat.effects import advance_effects
from scriptfall.game.combat.damage import DamageEvent, DamageRequest
from scriptfall.game.combat.targeting import CastRejected
from scriptfall.game.models import Entity, Snapshot
from scriptfall.game.items.system import ItemSystem, PICKUP_RANGE
from scriptfall.game.skills import SKILLS, DamageType
from scriptfall.game.dungeon.generation import DungeonConfig
from scriptfall.game.dungeon.interactions import WorldActions
from scriptfall.game.dungeon.navigation import Navigator, exploration_goal
from scriptfall.game.dungeon.world import INTERACTION_RANGE, WorldState
from scriptfall.game.monsters.ai import MonsterAI
from scriptfall.game.monsters.definitions import MONSTERS
from scriptfall.game.items.loot import LOOT_PROFILES
from scriptfall.game.stats import CharacterStats, Stats
from scriptfall.game.progression import LEVEL_CAP, Progression, SKILL_POINTS_PER_LEVEL
from scriptfall.game.difficulty import available_tiers, progression_loot, xp_reward
from scriptfall.game.events import EventBuffer
from scriptfall.game.seeds import checked_seed
from scriptfall.game.items.views import item_view
from scriptfall.game.combat.legendary import LegendaryEffects
from scriptfall.game.items.powers import PowerHook
from scriptfall.game.monsters.elite import on_hit
from scriptfall.game.dungeon.themes import available_themes

STEP = 1 / 60


class Simulation:
    def __init__(self, class_id: str = 'warrior', seed: int = 0, *, start: str = 'training',
                 dungeon_config: DungeonConfig = DungeonConfig(), loot_namespace: int = 0,
                 progression: Progression | None = None, loot_profiles=None) -> None:
        if start not in ('training', 'town'):
            raise ValueError('Start must be training or town')
        self.seed, self.dungeon_config = checked_seed(seed), dungeon_config
        self._halted = False
        self.loot_namespace = loot_namespace
        self.crafting = Crafting(loot_namespace)
        from scriptfall.game.attributes import Attributes
        self.attributes = Attributes()
        from scriptfall.game.talents import Talents
        self.talents = Talents()
        from scriptfall.game.paragon import Paragon
        self.paragon = Paragon()
        from uuid import UUID
        from scriptfall.game.presets import BuildPresets
        self.character_id, self.character_name = str(UUID(int=loot_namespace)), "Player"
        self.presets = BuildPresets()
        from scriptfall.game.evade import EvadeState
        self.evade = EvadeState()
        self.training = TrainingMeasurement()
        from scriptfall.game.economy import Economy
        self.economy = Economy()
        self.active_service = None
        self.loot_profiles = LOOT_PROFILES if loot_profiles is None else loot_profiles
        self.world = WorldState(start)
        self.navigator, self.ai = Navigator(), MonsterAI()
        from scriptfall.game.minions import Minions
        self.minions = Minions()
        self.world_actions = WorldActions(self)
        self._enemy_id = 100
        self._exploring = False
        self.class_definition = CLASSES[class_id]
        self.progression = progression or Progression()
        self._rewarded_monsters: set[int] = set()
        self._processed_deaths: set[int] = set()
        self._player_death_recorded = False
        self.level_notice, self._notice_remaining = '', 0.0
        self.rng = Random(seed)
        self.width, self.height = 360, 210
        self.player = Entity(0, 'Player', 65, 105,
                             CharacterStats(self.class_definition.base_stats,
                                            self.class_definition.primary_stat))
        self.player.level = self.progression.level
        self.skills = SkillBook(self.class_definition.skills[:2] if start == 'training' and progression is None else self.class_definition.skills,
                                level=self.progression.level, class_id=class_id)
        self.player.stats.set_level_modifiers(self.progression.growth(class_id))
        self.player.hp = self.player.max_hp
        self.player.stats.resource = self.player.stats.derived.max_resource
        self.enemies = [Entity(i, 'Skeleton', x, y, CharacterStats(Stats()))
                        for i, (x, y) in enumerate(((200, 55), (260, 105), (210, 155)), 1)]
        self.commands = CommandQueue()
        self.logs: deque[str] = deque(maxlen=100)
        self.items = ItemSystem(Random(seed ^ 0x5C71FA11 ^ loot_namespace), self.logs.append, class_id=class_id)
        self.powers = LegendaryEffects(class_id)
        from scriptfall.game.combat.sets import SetEffects
        self.sets = SetEffects(self.items.equipment, class_id)
        self.damage_events: deque[DamageEvent] = deque(maxlen=100)
        self._destination: tuple[float, float] | None = None
        self._direction = (0.0, 0.0)
        self._target: int | None = None
        self.ticks = 0
        from scriptfall.game.loot_policy import LootPolicy
        self.loot_filter = LootPolicy()
        self.auto_loot_policy = LootPolicy(False, False, False, False, False)
        self.auto_loot_enabled = False
        self.auto_loot_status = ''
        self._auto_loot_elapsed = 0
        self.events = EventBuffer()
        self.skills.mechanics.emit = self.emit
        self.skills.mechanics.measure = self.training.mechanic
        self._spotted: set[int] = set()
        self._observed_items: set[str] = set()
        self.items.emit = self.emit
        self.items.wallet = self.economy.wallet
        from scriptfall.game.consumables import Consumables
        self.consumables = Consumables()
        self.items.materials = self.crafting.balances
        self.items.gold_seed = seed ^ loot_namespace
        if start == 'town':
            self.enemies.clear()
            self.width, self.height = 384, 256
            self.player.x, self.player.y = self.world.terrain.center((11, 8))
            self.ensure_town_dummy()

    def configure_loot(self, preferences):
        if preferences == getattr(self, "_loot_preferences", None):
            return
        self._loot_preferences = preferences
        from scriptfall.game.loot_policy import LootPolicy
        self.loot_filter = LootPolicy.from_preferences(preferences, 'loot_show_')
        self.auto_loot_policy = LootPolicy.from_preferences(preferences, 'loot_auto_')
        self.auto_loot_enabled = preferences.auto_loot
        self.auto_loot_status = ''

    def auto_loot_scan(self):
        if not self.auto_loot_enabled or self.player.hp <= 0 or self._auto_loot_elapsed < .25:
            return
        self._auto_loot_elapsed = 0
        self.auto_loot_status = 'Auto-Loot enabled'
        # Fair bounded scheduling index stores only live stable IDs, no ownership.
        from scriptfall.game.items.views import item_view
        from math import dist
        for _ in range(min(64, len(self.items.pickup_schedule))):
            identity, _ = self.items.pickup_schedule.popitem(last=False)
            if identity in self.items.ground:
                self.items.pickup_schedule[identity] = None
            ground = self.items.ground.get(identity)
            if ground is None or dist((self.player.x, self.player.y), ground.position) > PICKUP_RANGE:
                continue
            if not self.world.known(ground.position) or not self.world.visible((self.player.x, self.player.y), ground.position):
                continue
            view = item_view(ground.item, ground.position, ground.id)
            if not self.auto_loot_policy.allows(view):
                continue
            from scriptfall.game.items.models import ItemView
            if isinstance(view, ItemView) and self.items.inventory.full:
                self.auto_loot_status = 'Auto-Loot: inventory full'
                continue
            from scriptfall.game.items.currency import GoldView
            from scriptfall.game.items.materials import MaterialView, MAX_MATERIAL
            from scriptfall.game.economy import MAX_GOLD
            if isinstance(view, GoldView) and self.economy.wallet.gold + view.amount > MAX_GOLD:
                self.auto_loot_status = 'Auto-Loot: gold balance full'
                continue
            if isinstance(view, MaterialView) and self.crafting.balances[view.material_id] + view.quantity > MAX_MATERIAL:
                self.auto_loot_status = 'Auto-Loot: material balance full'
                continue
            self._command(PickupItem(identity))

    def next_enemy_id(self) -> int:
        self._enemy_id += 1
        return self._enemy_id

    def emit(self, type: str, source_id=None, target_id=None, **data) -> None:
        self.events.emit(type, self.ticks, source_id, target_id, **data)

    def _entity_view(self, entity: Entity, visible_enemy_ids=None):
        """Detach current facts without publishing hidden effect-owner IDs."""
        if not entity.effects:
            return entity.view()
        if visible_enemy_ids is None:
            visible_enemy_ids = {enemy.id for enemy in self._visible_enemies()}
        sources = visible_enemy_ids | {self.player.id, *(m.actor.id for m in self.minions.owned)}
        return entity.view(visible_source_ids=sources)

    def observe(self) -> None:
        """Publish discoveries only when the public observation rules allow them."""
        self.prune_enemy_bookkeeping()
        self._spotted.intersection_update(enemy.id for enemy in self.enemies)
        for enemy in self.enemies:
            if enemy.id not in self._spotted and enemy.hp > 0 and self._can_observe((enemy.x, enemy.y)):
                self._spotted.add(enemy.id)
                view = self._entity_view(enemy)
                self.emit('enemy_spotted', target_id=enemy.id, enemy=view)
                if enemy.is_boss:
                    self.emit('boss_spawned', target_id=enemy.id, enemy=view)
        for ground in self.items.ground.values():
            if ground.item.id not in self._observed_items and self.world.known(ground.position):
                self._observed_items.add(ground.item.id)
                from scriptfall.game.items.currency import Gold
                from scriptfall.game.items.materials import MaterialDrop
                self.emit('gold_dropped' if isinstance(ground.item, Gold) else 'material_dropped' if isinstance(ground.item, MaterialDrop) else 'item_dropped', target_id=ground.item.id, item=item_view(ground.item, ground.position, ground.id))
        self._observed_items.intersection_update(self.items.ground)

    def prune_enemy_bookkeeping(self) -> None:
        """Deduplicate deaths only while the corresponding roster is owned.

        Damage, effects and summons are processed synchronously against this
        roster; historical events contain detached views, not delayed damage.
        Enemy IDs remain monotonic for the lifetime of the simulation.
        """
        owned = {enemy.id for enemy in self.enemies}
        self._processed_deaths.intersection_update(owned)
        self._rewarded_monsters.intersection_update(owned)
        self.items._looted_monsters.intersection_update(owned)

    @property
    def halted(self) -> bool:
        return self._halted

    def halt(self) -> None:
        """End this session's command and clock authority, retaining its last view."""
        self._halted = True
        self.commands.drain()
        self._destination, self._direction, self._target, self._exploring = None, (0, 0), None, False
        self.navigator.reset()
        self.items.pickup_schedule.clear()

    def clear_navigation(self) -> None:
        self.minions.clear(self)
        self._destination, self._direction, self._target, self._exploring = None, (0, 0), None, False
        self.navigator.reset()
        self.ai.reset(self)

    def clear_legendary_transients(self):
        had_set = any(e.id.startswith('set:') for e in self.player.effects)
        self.sets.clear(self)
        changed = self.powers.clear_transients(self.player) or had_set
        for minion in self.minions.owned:
            minion.actor.effects[:] = [e for e in minion.actor.effects if not e.id.startswith('power:') and e.id != 'directed_ward']
            modifiers = tuple(m for e in minion.actor.effects for m in e.stat_modifiers)
            if modifiers != minion.actor.stats.effect_modifiers:
                minion.actor.stats.set_effect_modifiers(modifiers)
        for enemy in self.enemies:
            enemy.effects[:] = [e for e in enemy.effects if e.id != 'concord_guard']
        if changed:
            self.sync_effect_stats()

    def reset_mechanics(self) -> None:
        self.clear_legendary_transients()
        self.skills.mechanics.reset()
        self.player.effects[:] = [e for e in self.player.effects if e.id not in ('counter_ready', 'mobility_passive', 'shield_guard', 'sanctuary', 'berserk')]
        self.clear_expansion_transients()

    def clear_expansion_transients(self):
        """Committed build/lifecycle changes discard F19 windows, never restore vitals."""
        changed = False
        for actor in (self.player, *(m.actor for m in self.minions.owned)):
            before = len(actor.effects)
            actor.effects[:] = [e for e in actor.effects if e.id not in
                ('fury_surge', 'directed_ward', 'passive:calm_cycle', 'passive:mobile_preparation')]
            changed |= before != len(actor.effects)
            if actor is not self.player and before != len(actor.effects):
                actor.stats.set_effect_modifiers(tuple(m for e in actor.effects for m in e.stat_modifiers))
        if changed:
            self.sync_effect_stats()

    def reconcile_knight(self):
        self.clear_legendary_transients()
        self.clear_expansion_transients()
        self.skills.mechanics.reconcile_mark(self)
        self.player.effects[:] = [e for e in self.player.effects
            if e.id not in ('shield_guard', 'sanctuary', 'berserk') or
            (self.player.hp > 0 and e.id in self.skills.slots)]
        self.sync_effect_stats()

    def sync_effect_stats(self) -> None:
        from scriptfall.game.combat.effects import knight_position_modifiers
        position_modifiers = knight_position_modifiers(self.player.effects,
            (self.player.x, self.player.y), self.skills.slots, self.skills.ranks)
        modifiers = position_modifiers + self.skills.passive_modifiers() + tuple(m for e in self.player.effects if e.id != 'berserk' or e.id in self.skills.slots for m in e.stat_modifiers)
        if 'drought' in self.world.mutator_ids:
            stats = self.player.stats
            ordinary = (stats.modifiers + stats.level_modifiers + stats.equipment_modifiers +
                        stats.allocation_modifiers + stats.paragon_modifiers + modifiers)
            percent = sum(m.percent for m in ordinary if m.stat == 'resource_regeneration')
            modifiers += (StatModifier('resource_regeneration', percent=-.2 * max(0, 1 + percent)),)
        if self.talents.allocations:
            from scriptfall.game.talents import modifiers as talent_modifiers
            modifiers += talent_modifiers(self.talents.allocations)
        if modifiers != self.player.stats.effect_modifiers:
            self.player.stats.set_effect_modifiers(modifiers)

    def sync_powers(self, *, refresh_proximity=True) -> None:
        self.sets.sync(self)
        needs_enemies = (self.powers.revision != self.items.equipment.revision or
                         any(p.hook == PowerHook.NEARBY_ARMOR for p in self.powers.active))
        self.powers.sync(self.items.equipment, self.player, self._visible_enemies() if needs_enemies else [],
                         refresh_proximity=refresh_proximity)
        active_ids = {'power:' + p.id for p in self.powers.active}
        for minion in self.minions.owned:
            minion.actor.effects[:] = [e for e in minion.actor.effects
                                      if not e.id.startswith('power:') or e.id in active_ids]
            modifiers = tuple(m for e in minion.actor.effects for m in e.stat_modifiers)
            if modifiers != minion.actor.stats.effect_modifiers:
                minion.actor.stats.set_effect_modifiers(modifiers)
        if 'power:bound_concord' not in active_ids:
            for enemy in self.enemies:
                enemy.effects[:] = [e for e in enemy.effects if e.id != 'concord_guard']
        self.sync_effect_stats()

    def _can_observe(self, position: tuple[float, float]) -> bool:
        """Player disclosure needs discovered terrain as well as current sight.

        Physical sight remains independent for AI and damage resolution.
        """
        return self.world.known(position) and self.world.visible((self.player.x, self.player.y), position)

    def _visible_enemies(self) -> list[Entity]:
        return [e for e in self.enemies if e.hp > 0 and self._can_observe((e.x, e.y))]

    def _challenge_views(self):
        signature = (self.progression.level, frozenset(self.world.normal_completed), frozenset(self.world.challenges_completed))
        if signature != getattr(self, '_challenge_signature', None):
            available = available_challenges(*signature)
            self._challenge_cache = tuple(ChallengeView(i, i in signature[2], i in available) for i in range(1, MAX_CHALLENGE + 1))
            self._challenge_signature = signature
        return self._challenge_cache

    def snapshot(self) -> Snapshot:
        visible_enemies = self._visible_enemies()
        visible_enemy_ids = {enemy.id for enemy in visible_enemies}
        catalog = self.skills.catalog_views(self.player, self.powers, self.sets)
        equipped = tuple(v for slot in self.skills.slots if slot is not None
                         for v in catalog if v.id == slot)
        from scriptfall.game.presets import preset_views
        presets = preset_views(self.presets.records, self.character_id, self.class_definition.id,
                               self.progression.level, self.attributes.allocations,
                               tuple(self.skills.ranks.items()), tuple(self.skills.slots), self.items.equipment.items(), self.talents.allocations)
        from scriptfall.game.talents import modifiers as talent_modifiers
        talent_effects = list(self.player.stats.effect_modifiers)
        for modifier in talent_modifiers(self.talents.allocations):
            talent_effects.remove(modifier)
        talent_preview_modifiers = (self.player.stats.modifiers + self.player.stats.level_modifiers +
            self.player.stats.equipment_modifiers + tuple(talent_effects) +
            self.player.stats.allocation_modifiers + self.player.stats.paragon_modifiers)
        from scriptfall.game.item_safety import available_services
        from scriptfall.game.journey import journey_view
        return Snapshot(self._entity_view(self.player, visible_enemy_ids),
                        tuple(self._entity_view(e, visible_enemy_ids) for e in visible_enemies),
                        self.width, self.height, self.class_definition.name,
                        self.class_definition.resource_name, self.player.stats.resource,
                        self.player.stats.derived.max_resource, self.player.stats.derived,
                        equipped, tuple(i for i in self.items.ground_views() if i.position and self.world.known(i.position)),
                        self.items.inventory_views(), self.items.equipment.views(),
                        self.items.inventory.capacity, self.player.stats.base,
                        self.player.stats.primary, self.player.stats.modifiers + self.player.stats.level_modifiers + self.player.stats.effect_modifiers + self.player.stats.allocation_modifiers + self.player.stats.paragon_modifiers, PICKUP_RANGE,
                        self.world.kind, self.world.name, self.world.map_view(), self.world.object_views(),
                        self.world.completed_runs, INTERACTION_RANGE,
                        exploration_goal(self.world, (self.player.x, self.player.y)) if self.world.kind == 'dungeon' else None,
                        self.progression.view(), available_tiers(self.progression.level),
                        self.world.layout.tier if self.world.layout else None, self.level_notice,
                        self.ticks, self.events.views(),
                        self.world.layout.theme if self.world.layout else None,
                        available_themes(self.progression.level), self.ai.hazards(self) if self.world.kind == 'dungeon' else (),
                        tuple(self.crafting.balances.items()), tuple(LEGENDARY_POWERS[id].view() for id in sorted(self.crafting.unlocked)),
                        self.crafting.sequence, self.crafting.identity,
                        self._challenge_views(),
                        self.world.layout.challenge if self.world.layout else 0,
                        modifier_labels(self.world.layout.challenge if self.world.layout else 0), self.training.view,
                        self.skills.skill_points, catalog, tuple(self.skills.slots),
                        self.skills.mechanics.combo_points, self.skills.mechanics.max_combo_points,
                        self.skills.mechanics.flow, self.skills.mechanics.max_flow,
                        self.skills.mechanics.flow_remaining,
                        tuple(t.view() for t in self.skills.mechanics.traps if self.world.known(t.position)),
                        self.economy.wallet.gold, self.economy.sequence, self.consumables.views(self.player), self.class_definition.id,
                        self.attributes.allocations, self.player.stats.modifiers + self.player.stats.level_modifiers +
                        self.player.stats.equipment_modifiers + self.player.stats.effect_modifiers + self.player.stats.paragon_modifiers,
                        self.character_id, self.character_name, presets,
                        self.player.stats.modifiers + self.player.stats.level_modifiers + self.player.stats.equipment_modifiers + self.player.stats.paragon_modifiers,
                        tuple(m for e in self.player.effects if e.id != 'berserk' or e.id in self.skills.slots for m in e.stat_modifiers), self.paragon.view(),
                        self.player.stats.modifiers + self.player.stats.level_modifiers + self.player.stats.equipment_modifiers +
                        self.player.stats.effect_modifiers + self.player.stats.allocation_modifiers,
                        talent_allocations=self.talents.allocations, talent_preview_modifiers=talent_preview_modifiers,
                        journey=journey_view(self.progression.level, frozenset(self.world.normal_completed),
                                             frozenset(self.world.challenges_completed)),
                        scene_id=(self.character_id, self.world.kind, self.world.run),
                        mark=self.skills.mechanics.mark.view(visible_enemy_ids) if self.skills.mechanics.mark else None,
                        minions=self.minions.views(self, visible_enemy_ids=visible_enemy_ids), minion_order=self.minions.order,
                        minion_focus=self.minions.focus if self.minions.focus in visible_enemy_ids else None,
                        objective=self.world.objective.view() if self.world.objective else None,
                        evade=self.evade.view(), loot_filter=self.loot_filter, auto_loot_policy=self.auto_loot_policy,
                        auto_loot_enabled=self.auto_loot_enabled, auto_loot_status=self.auto_loot_status,
                        stash=self.items.stash_views(), stash_capacity=self.items.stash.capacity, destructive_services=available_services(self),
                        inventory_slots=self.items.storage_slot_views("inventory"),
                        stash_slots=self.items.storage_slot_views("stash"),
                        preset_intrinsic_modifiers=self.player.stats.modifiers + self.player.stats.level_modifiers + self.player.stats.paragon_modifiers,
                        mutators=mutator_views(self.world.mutator_ids),
                        mutator_challenge=challenge_value(self.world.mutator_ids),
                        mutator_reward_percent=reward_percent(self.world.mutator_ids))

    def grant_xp(self, amount: int, source: str) -> None:
        old_level = self.progression.level
        if type(amount) is not int or amount < 0:
            raise ValueError('XP reward must be a nonnegative integer')
        from scriptfall.game.progression import XP_TABLE
        needed = sum(XP_TABLE[old_level - 1:]) - self.progression.xp
        normal_amount = min(amount, needed)
        levels = self.progression.grant(normal_amount)
        overflow = amount - normal_amount
        if overflow and self.progression.level == LEVEL_CAP:
            gained = self.paragon.grant(overflow)
            self.emit('paragon_xp_gained', 0, amount=overflow, source=source, capped=self.paragon.view().capped)
            if gained:
                self.emit('paragon_level_up', 0, level=self.paragon.level, gained=gained)
                self.logs.append(f'[Paragon] Level {self.paragon.level} (+{gained})')
                self.level_notice, self._notice_remaining = f'PARAGON {self.paragon.level}', 5
        if old_level < LEVEL_CAP:
            self.logs.append(f'[XP] +{normal_amount} XP from {source}')
            self.emit('xp_gained', target_id=0, amount=normal_amount, source=source)
        if not levels:
            return
        self.player.stats.set_level_modifiers(self.progression.growth(self.class_definition.id))
        self.skills.skill_points += SKILL_POINTS_PER_LEVEL * len(levels)
        self.skills.level = self.progression.level
        self.player.level = self.progression.level
        unlocked, learnable = [], []
        for level in levels:
            self.logs.append(f'[Level] Level {level - 1} → {level}')
            self.emit('level_up', target_id=0, level=level)
            for skill_id in self.skills.catalog:
                if SKILLS[skill_id].unlock_level == level:
                    learned = skill_id in self.skills.ranks
                    (unlocked if learned else learnable).append(SKILLS[skill_id].name)
                    label = 'Unlocked' if learned else 'Available to learn:'
                    self.logs.append(f'[Skill] {label} {SKILLS[skill_id].name}')
                    self.emit('skill_unlocked', target_id=0, skill_id=skill_id, learned=learned)
            for tier in available_tiers(level):
                if tier not in available_tiers(level - 1):
                    self.logs.append(f'[Dungeon] Tier {tier} unlocked')
                    self.emit('dungeon_tier_unlocked', target_id=0, tier=tier)
        self.level_notice = (f'LEVEL UP! Level {self.progression.level}'
            + (f' / Usable: {", ".join(unlocked)}' if unlocked else '')
            + (f' / Learn: {", ".join(learnable)}' if learnable else ''))
        self._notice_remaining = 5

    def _validate_skill_placement(self, position):
        if position is None:
            raise CastRejected('placement position required')
        x, y = position
        terrain = self.world.terrain
        if terrain is not None:
            cell = terrain.cell(x, y)
            if (cell not in self.world.discovered or not self.world.visible((self.player.x, self.player.y), position)
                    or not terrain.can_stand(x, y, self.world.closed_doors)
                    or not terrain.line_clear(terrain.cell(self.player.x, self.player.y), cell, self.world.closed_doors)):
                raise CastRejected('placement blocked or undiscovered')
        elif not (8 <= x <= self.width - 8 and 8 <= y <= self.height - 8):
            raise CastRejected('placement outside map')

    def _prepare_skill_movement(self, skill, command, targets):
        destination = command.position
        # A position cast can select an actor exactly on its zero-radius aim.
        # Only an explicit entity selector turns movement into an approach.
        if command.target_id is not None and targets:
            target = targets[0]
            distance = self.player.distance(target)
            remaining = max(0, distance - 12)
            destination = (self.player.x + (target.x - self.player.x) * remaining / max(distance, 1),
                           self.player.y + (target.y - self.player.y) * remaining / max(distance, 1))
        if destination is None:
            raise CastRejected('movement destination required')
        x, y = destination
        if hypot(x - self.player.x, y - self.player.y) > skill.movement_distance:
            raise CastRejected('movement distance exceeded')
        terrain = self.world.terrain
        if terrain is not None:
            cell = terrain.cell(x, y)
            if (cell not in self.world.discovered or not terrain.can_stand(x, y, self.world.closed_doors)
                    or not terrain.line_clear(terrain.cell(self.player.x, self.player.y), cell, self.world.closed_doors)):
                raise CastRejected('movement blocked or undiscovered')
        elif not (8 <= x <= self.width - 8 and 8 <= y <= self.height - 8):
            raise CastRejected('movement destination outside map')
        def move():
            distance = hypot(x - self.player.x, y - self.player.y)
            # Committed skill displacement is not a period of ordinary walking.
            # Keep the terrain sweep without scaling the validated aim by slows.
            self._move(self.player, x - self.player.x, y - self.player.y, 0, distance_limit=distance)
            self._destination, self._direction, self._target, self._exploring = None, (0, 0), None, False
            self.navigator.clear(self.player.id)
            self.world.discover((self.player.x, self.player.y))
        return move

    def _record_player_death(self, damage=None) -> None:
        if self.player.hp > 0 or self._player_death_recorded:
            return
        self.evade.clear_window()
        self._player_death_recorded = True
        if self.class_definition.id in ("knight", "barbarian", "assassin"):
            self.reset_mechanics()
            self.sync_effect_stats()
        self.minions.clear(self)
        layout = self.world.layout
        context = dict(run=self.world.run, map_kind=self.world.kind,
                       position=(self.player.x, self.player.y))
        if layout:
            context.update(seed=layout.seed, tier=layout.tier, theme=layout.theme,
                           challenge=layout.challenge)
        if damage is not None:
            context['damage_type'] = str(damage.damage_type)
        source = None
        if damage is not None:
            attacker = next((e for e in self.enemies if e.id == damage.source_id), None)
            if damage.source_id == self.player.id or (attacker and self._can_observe((attacker.x, attacker.y))):
                source = damage.source_id
        if damage is not None:
            self.logs.append(f'[Combat] {self.player.name} #{self.player.id} died')
        self.emit('player_died', source, self.player.id, **context)
        if self.world.kind == 'dungeon':
            self.emit('run_failed', self.player.id, **context)
            self.world.objective = None

    def _return_to_town(self) -> float:
        """Discard the encounter and restore vitals; the caller owns its outcome."""
        self.player.x, self.player.y = self.world.town()
        self.width, self.height = 384, 256
        self.enemies.clear()
        self.prune_enemy_bookkeeping()
        self.items.ground.clear()
        self.items.pickup_schedule.clear()
        self.clear_navigation()
        self.evade.clear_window()
        self.reset_mechanics()
        self.player.effects.clear()
        self.sync_effect_stats()
        healed = self.player.max_hp - self.player.hp
        self.player.hp = self.player.max_hp
        self._player_death_recorded = False
        self.player.stats.resource = self.player.stats.derived.max_resource
        return healed

    def recover_from_death(self) -> None:
        if self.world.kind != 'dungeon' or self.player.hp > 0:
            return
        self._record_player_death()
        from scriptfall.game.dungeon.events import expire_encounters
        expire_encounters(self, 'player died')
        self.world.failed_run_number = self.world.run
        self._return_to_town()
        self.commands.drain()
        self.logs.append('[Death] Dungeon failed; returned to town with XP and items retained')

    def _move(self, entity: Entity, dx: float, dy: float, dt: float, *, distance_limit=None, known_only=False) -> None:
        length = hypot(dx, dy)
        if length:
            # Neutral statuses (poison, burn, chants) must not cancel haste.
            # The minimum non-neutral multiplier still gives slows precedence.
            slow = min((e.movement_multiplier for e in entity.effects
                        if e.movement_multiplier != 1), default=1)
            distance = min(length, entity.speed * slow * dt if distance_limit is None else distance_limit)
            terrain = self.world.terrain
            if terrain is None:
                entity.x = max(8, min(self.width - 8, entity.x + dx / length * distance))
                entity.y = max(8, min(self.height - 8, entity.y + dy / length * distance))
                return
            # Small axis sweeps avoid tunneling and allow sliding along walls.
            steps = max(1, ceil(distance / 2))
            sx, sy = dx / length * distance / steps, dy / length * distance / steps
            closed = self.world.closed_doors
            for _ in range(steps):
                if terrain.can_stand(entity.x + sx, entity.y, closed) and (not known_only or terrain.cell(entity.x + sx, entity.y) in self.world.discovered):
                    entity.x += sx
                if terrain.can_stand(entity.x, entity.y + sy, closed) and (not known_only or terrain.cell(entity.x, entity.y + sy) in self.world.discovered):
                    entity.y += sy

    def _record_damage(self, event: DamageEvent) -> None:
        self.skills.mechanics.reconcile_mark(self)
        self.damage_events.append(event)
        dummy = next((e for e in self.enemies if e.id == event.target_id and e.monster_id == 'training_dummy'), None)
        if dummy is not None:
            if not self.training.view.active and (dummy.id == -1 or not self.training.view.duration):
                self.training.start(permanent=True, include_action=True)
            self.training.hit(event)
            self.emit('training_hit', event.source_id, dummy.id, amount=event.amount, critical=event.critical,
                      damage_type=str(event.damage_type), position=(dummy.x, dummy.y), legendary_power_id=event.legendary_power_id)
            dummy.hp = dummy.max_hp
            return
        minion = next((m for m in self.minions.owned if m.actor.id == event.target_id), None)
        if minion is not None:
            visible = self._can_observe((minion.actor.x, minion.actor.y))
            if visible:
                attacker = next((e for e in self._visible_enemies() if e.id == event.source_id), None)
                self.emit('minion_damaged', attacker.id if attacker else None, minion.actor.id, amount=event.amount)
                if minion.actor.hp <= 0:
                    self.emit('minion_died', target_id=minion.actor.id)
            self.minions.reconcile(self)
            return
        target = self.player if event.target_id == 0 else next((e for e in self.enemies if e.id == event.target_id), None)
        if target is None:
            return
        critical = ' CRITICAL' if event.critical else ''
        visible = target.id == 0 or self._can_observe((target.x, target.y))
        target_label = f'{target.name} #{target.id}' if visible else 'Unseen enemy'
        self.logs.append(f'[Combat] {target_label} takes {event.amount:.1f} {event.damage_type}{critical}')
        if visible:
            # Incoming damage may originate outside sight. Do not reveal its ID.
            attacker = next((enemy for enemy in self.enemies if enemy.id == event.source_id), None)
            source = event.source_id if event.source_id == 0 or any(m.actor.id == event.source_id for m in self.minions.owned) or (attacker is not None and
                self._can_observe((attacker.x, attacker.y))) else None
            self.emit('player_damaged' if target.id == 0 else 'enemy_damaged', source, target.id,
                      amount=event.amount, critical=event.critical, damage_type=str(event.damage_type), position=(target.x, target.y),
                      legendary_power_id=event.legendary_power_id)
        if target.id == self.player.id and target.hp == 0:
            self._record_player_death(event)
        if target.hp == 0:
            self.navigator.clear(target.id)
        if target.hp == 0 and target.id != self.player.id and target.id not in self._processed_deaths:
            if target.id != self.player.id:
                self._processed_deaths.add(target.id)
            self.ai.enemy_died(self, target)
            self.logs.append(f'[Combat] {target_label} died')
            if target.id != self.player.id:
                if visible:
                    self.emit('enemy_died', source, target.id, enemy=self._entity_view(target))
                reward_source = target.name if visible else 'Unseen enemy'
                if self.world.kind == 'dungeon':
                    profile = 'elite' if target.elite else MONSTERS[target.monster_id].loot_profile
                    table, rolls = self.loot_profiles[profile]
                    self.items.monster_died(target, progression_loot(table, target.level), rolls, source=reward_source)
                    if target.id not in self._rewarded_monsters:
                        self._rewarded_monsters.add(target.id)
                        amount = xp_reward(MONSTERS[target.monster_id].xp, target.level, target.dungeon_tier, bool(target.elite))
                        self.world.mutator_base_xp += amount
                        self.grant_xp(amount, reward_source)
                    if target.is_boss:
                        self.world.boss_defeated_run = self.world.run
                        portal = next(o for o in self.world.objects.values() if o.kind == 'exit')
                        if self.world.objective is None:
                            portal.state = 'active'
                        suffix = '; exit unlocked' if self.world.objective is None or self.world.objective.kind == 'boss_hunt' else ''
                        boss_label = MONSTERS[target.monster_id].name if visible else 'Unseen boss'
                        self.logs.append(f'[Boss] {boss_label} defeated{suffix}')
                        if visible:
                            self.emit('boss_killed', source, target.id, enemy=self._entity_view(target))
                    from scriptfall.game.dungeon.objectives import enemy_died
                    enemy_died(self, target)
                else:
                    self.items.monster_died(target, source=reward_source)

    def _cast(self, command: CastSkill, report_failure: bool = True, basic_attack: bool = False) -> None:
        # Damage recording confirms dummy contact after resource/mechanic hooks.
        # Keep only this cast's facts; rejected or non-contact casts discard them.
        with self.training.action():
            self._cast_action(command, report_failure, basic_attack)

    def _cast_action(self, command: CastSkill, report_failure: bool, basic_attack: bool) -> None:
        try:
            self.skills.mechanics.reconcile_mark(self)
            self.sync_powers()
            before_effects = {effect.id: effect.remaining for effect in self.player.effects}
            origin = (self.player.x, self.player.y)
            visible_enemies = self._visible_enemies()
            target = next((e for e in visible_enemies if e.id == command.target_id), None)
            aim = command.position or ((target.x, target.y) if target else origin)
            before_resource = self.player.stats.resource
            events = cast_skill(command, self.player, visible_enemies, self.skills, self.rng, self._prepare_skill_movement, self.powers, basic_attack=basic_attack, prepare_placement=self._validate_skill_placement, sets=self.sets, prepare_summon=lambda skill: self.minions.prepare(self, skill))
            if self.skills.mechanics.mark is not None:
                self.skills.mechanics.mark.run = self.world.run
            self.sync_effect_stats()
            self.training.cast(max(0, before_resource - self.player.stats.resource), self.skills.passive_modifiers())
            self.logs.append(f'[Skill] Casting {SKILLS[command.skill_id].name}')
            enemy_by_id = {enemy.id: enemy for enemy in self.enemies}
            refreshed_effects = {effect.id for effect in self.player.effects
                                 if effect.remaining > before_effects.get(effect.id, -1)}
            extra_hits = {event.legendary_power_id for event in events if event.legendary_power_id}
            killed = any(enemy_by_id[event.target_id].hp == 0 for event in events)
            triggered = tuple(p.id for p in self.powers.active if p.skill_id == command.skill_id
                and (p.id in extra_hits or 'power:' + p.id in refreshed_effects
                     or (p.hook == PowerHook.CHAIN and len({e.target_id for e in events}) > self.skills.definition(command.skill_id).chain_jumps + 1)
                     or (p.hook == PowerHook.KILL_REFUND and killed)))
            definition = self.skills.definition(command.skill_id)
            prepared_triggers = self.powers.prepared_activations(definition, self.player, events, visible_enemies, before_effects)
            triggered = tuple(dict.fromkeys(triggered + prepared_triggers))
            if triggered:
                self.training.mechanic('legendary_activations', len(triggered))
            self.emit('skill_cast', 0, command.target_id if target else None,
                      skill_id=command.skill_id, origin=origin, position=(self.player.x, self.player.y),
                      aim=aim, direction=command.direction,
                      hits=tuple((event.target_id, (enemy_by_id[event.target_id].x, enemy_by_id[event.target_id].y))
                                 for event in events),
                      powers=triggered)
            for event in events:
                self._record_damage(event)
        except CastRejected as error:
            if report_failure:
                self.emit("skill_rejected", 0, skill_id=command.skill_id, message=str(error))
            # Waiting on the repeating basic action is normal, not a new command
            # failure. Resource failures remain visible without flooding the log.
            if report_failure or str(error) != 'skill on cooldown':
                message = f'[Skill] {command.skill_id} rejected: {error}'
                if report_failure or not self.logs or self.logs[-1] != message:
                    self.logs.append(message)

    def enemy_damage(self, enemy: Entity, damage_type, multiplier: float = 1, target=None, *, direct=True) -> DamageEvent:
        if target is not None and target is not self.player:
            event = apply_damage(DamageRequest(enemy.id, target.id, damage_type, 0, multiplier), enemy, target, self.rng)
            self._record_damage(event)
            return event
        # Resolve avoidance before RNG, Counter, Guard, damage and successful-hit procs.
        # Membership identifies an authoritative hostile source; visibility only redacts feedback.
        if (direct and self.player.hp > 0 and self.evade.active and enemy.hp > 0
                and enemy.id != self.player.id and any(e is enemy for e in self.enemies)):
            visible = self._can_observe((enemy.x, enemy.y))
            event = DamageEvent(enemy.id, self.player.id, damage_type, 0.0, False, dodged=True)
            self.emit('evade_dodged', enemy.id if visible else None, self.player.id,
                      damage_type=str(damage_type))
            return event
        counter = next((e for e in self.player.effects if e.id == 'counter_ready' and e.remaining > 1e-9), None)
        if counter:
            self.player.effects.remove(counter)
            multiplier *= .35
        from dataclasses import replace
        from scriptfall.game.combat.damage import calculate_damage
        from math import dist
        self.sync_effect_stats()
        event = calculate_damage(DamageRequest(enemy.id, 0, damage_type, 0, multiplier),
                                 enemy.stats.derived, self.player.stats.derived, self.rng)
        guard = next((e for e in self.player.effects if e.id == 'shield_guard' and e.remaining > 1e-9), None)
        eligible = (direct and enemy.hp > 0 and any(e is enemy for e in self.enemies) and enemy.id != self.player.id
                    and self.world.visible((self.player.x, self.player.y), (enemy.x, enemy.y)))
        guarded = False
        if eligible and guard and damage_type == DamageType.PHYSICAL:
            dx, dy = enemy.x-self.player.x, enemy.y-self.player.y
            length = hypot(dx, dy)
            guarded = length > 0 and (dx*guard.direction[0]+dy*guard.direction[1])/length >= guard.cone_cosine-1e-12
        zone = next((e for e in self.player.effects if e.id == 'sanctuary' and e.remaining > 1e-9
                     and dist(e.position, (self.player.x, self.player.y)) <= e.radius), None)
        reduction = min(.6, (.5 if guarded else 0) + (.2 if eligible and zone else 0))
        prevented = event.amount * reduction
        amount = event.amount - prevented
        if eligible and any(e.id == 'berserk' and e.remaining > 1e-9 for e in self.player.effects):
            from scriptfall.game.combat.barbarian import BERSERK_INCOMING_MULTIPLIER
            amount *= BERSERK_INCOMING_MULTIPLIER
        event = replace(event, amount=amount)
        self.player.hp -= event.amount
        if guarded and prevented > 0:
            gain = min(6, prevented, 18-guard.resolve_generated)
            if guard.resolve_generated == 0 and self.player.hp > 0:
                self.sets.guarded(self)
                self.powers.trigger(PowerHook.GUARD_PRIME, self.player)
                for power in self.powers.active:
                    if power.hook == PowerHook.GUARD_PRIME:
                        self.emit('legendary_triggered', 0, power_id=power.id)
                        self.training.mechanic('legendary_activations', 1)
            guard.resolve_generated += gain
            self.skills.mechanics.restore_resource(self.player, gain)
            self.emit('knight_guarded', 0, prevented=prevented, resolve_gain=gain)
        if self.player.hp <= 0:
            self.clear_legendary_transients()
            self.player.effects[:] = [e for e in self.player.effects if e.id not in ('shield_guard', 'sanctuary', 'berserk')]

        self._record_damage(event)
        self.training.mechanic('damage_taken', event.amount)
        if counter and self.player.hp > 0:
            if 'martial_artist.retaliation.counter_followthrough' in dict(self.talents.allocations):
                self.skills.mechanics.talent_counter_remaining = 3
            visible = self.world.visible((self.player.x, self.player.y), (enemy.x, enemy.y))
            self.skills.mechanics.fact('counter_triggered', 'counters_triggered',
                target_id=enemy.id if self._can_observe((enemy.x, enemy.y)) else None,
                position=(self.player.x, self.player.y))
            if visible and enemy.hp > 0:
                rank = self.skills.ranks.get('counter', 1)
                factor = (1 + .1 * (rank - 1)) * (1 + .25 * self.skills.mechanics.flow +
                    self.skills.mechanics.value(self.skills, 'counter_mastery'))
                retaliation = apply_damage(DamageRequest(0, enemy.id, DamageType.PHYSICAL, 0, factor),
                    self.player, enemy, self.rng)
                self._record_damage(retaliation)
                extra = self.skills.mechanics.value(self.skills, 'counter_resource')
                self.skills.mechanics.restore_resource(self.player, 6 + extra)
                if extra:
                    self.skills.mechanics.fact('passive_triggered', 'passive_triggers', hook='counter_resource')
        retaliation = self.skills.mechanics.value(self.skills, 'retaliation')
        guarded = any(e.id in ('bulwark', 'war_cry') and e.remaining > 1e-9 for e in self.player.effects)
        if retaliation and guarded and self.player.hp > 0 and enemy.hp > 0 and self.world.visible(
                (self.player.x, self.player.y), (enemy.x, enemy.y)):
            response = apply_damage(DamageRequest(0, enemy.id, DamageType.PHYSICAL, 0, retaliation),
                                    self.player, enemy, self.rng)
            self._record_damage(response)
            self.skills.mechanics.fact('retaliation_triggered', 'retaliations',
                target_id=enemy.id if self._can_observe((enemy.x, enemy.y)) else None)
            self.training.mechanic('passive_triggers')
        return event

    def enemy_target(self, enemy):
        if not self.minions.owned:
            return self.player
        candidates = [self.player]
        terrain = self.world.terrain
        candidates += [m.actor for m in self.minions.owned if m.actor.hp > 0
            and enemy.distance(m.actor) <= enemy.detection_range]
        # An occluded owner cannot displace a visible summon. Retain the
        # ordinary player-pursuit fallback when nobody has clear geometry.
        return min((actor for actor in candidates if actor.hp > 0 and
                    (terrain is None or terrain.line_clear(terrain.cell(enemy.x, enemy.y),
                        terrain.cell(actor.x, actor.y), self.world.closed_doors))),
                   key=lambda a: (enemy.distance(a), a.id == 0, a.id), default=self.player)

    def _enemy_attack(self, enemy: Entity, target=None) -> None:
        target = target or self.enemy_target(enemy)
        if (enemy.hp <= 0 or target.hp <= 0 or enemy.cooldown > 1e-9
                or enemy.distance(target) > enemy.reach):
            return
        terrain = self.world.terrain
        # AI perception precedes movement. Resolve against current geometry so
        # retreating or pursuing actors cannot hit through a newly blocked ray.
        if terrain is not None and not terrain.line_clear(
                terrain.cell(enemy.x, enemy.y), terrain.cell(target.x, target.y), self.world.closed_doors):
            return
        if target is self.player:
            event = self.enemy_damage(enemy, enemy.damage_type)
        else:
            event = self.enemy_damage(enemy, enemy.damage_type, target=target)
        enemy.cooldown = recovery(1 / enemy.stats.derived.attack_speed, self.world.mutator_ids)
        on_hit(self, enemy, event, target)

    def ensure_town_dummy(self):
        if self.world.kind == 'town' and not any(e.monster_id == 'training_dummy' for e in self.enemies):
            from scriptfall.game.town import NPCS
            x, y = self.world.terrain.center(NPCS['town:dummy'].cell)
            self.enemies.append(Entity(-1, 'Training Dummy', x, y,
                CharacterStats(Stats(max_health=1e9, attack_power=0, movement_speed=0, armor=0)), monster_id='training_dummy'))

    def start_training(self, *, permanent=False):
        if self.world.kind != 'town':
            raise ValueError('training requires town')
        self.evade.clear_window()
        self.clear_navigation()
        self.skills.cooldowns.clear()
        self.player.effects.clear()
        self.reset_mechanics()
        self.sync_effect_stats()
        self.player.hp = self.player.max_hp
        self.player.stats.resource = self.player.stats.derived.max_resource
        self.rng = Random(self.seed ^ 0xD00D)
        self.training.start(permanent=permanent)
        self.enemies = [Entity(-1 if permanent else self.next_enemy_id(), 'Training Dummy', self.player.x + 16, self.player.y,
            CharacterStats(Stats(max_health=1e9, attack_power=0, movement_speed=0, armor=0)), monster_id='training_dummy')]
        self.prune_enemy_bookkeeping()
        if permanent:
            from scriptfall.game.town import NPCS
            self.enemies[0].x, self.enemies[0].y = self.world.terrain.center(NPCS['town:dummy'].cell)
        self.emit('training_started', 0)

    def _evade(self, command):
        from scriptfall.game.evade import DISTANCE
        reason = ''
        if self.player.hp <= 0:
            reason = 'player is dead'
        elif not all(isfinite(v) for v in (command.dx, command.dy)) or not hypot(command.dx, command.dy):
            reason = 'explicit nonzero finite direction required'
        elif self.evade.active:
            reason = 'Evade already active'
        elif not self.evade.charges:
            reason = 'no charges'
        if not reason:
            scale = max(abs(command.dx), abs(command.dy))
            ux, uy = command.dx / scale, command.dy / scale
            length = hypot(ux, uy)
            dx, dy = ux / length * DISTANCE, uy / length * DISTANCE
            before = (self.player.x, self.player.y)
            self._move(self.player, dx, dy, 0, distance_limit=DISTANCE, known_only=True)
            if before == (self.player.x, self.player.y):
                reason = 'movement blocked or undiscovered'
            else:
                self.evade.consume()
                self._destination, self._direction, self._target, self._exploring = None, (0, 0), None, False
                self.navigator.clear(self.player.id)
                self.world.discover((self.player.x, self.player.y))
                self.emit('evade_started', self.player.id, position=(self.player.x, self.player.y),
                          distance=hypot(self.player.x-before[0], self.player.y-before[1]),
                          charges=self.evade.charges)
                return
        # Repeated unavailable input updates one bounded status; no log/notification flood.
        if self.evade.status != reason:
            self.emit('evade_rejected', self.player.id, message=reason)
        self.evade.status = reason

    def _command(self, command: Command) -> None:
        if self.halted:
            return
        if isinstance(command, Evade):
            self._evade(command)
            return
        from scriptfall.game.commands import SAFETY_COMMAND_TYPES, SetItemProtected
        if isinstance(command, SAFETY_COMMAND_TYPES):
            from scriptfall.game.item_safety import set_protected, execute_batch
            return set_protected(self, command) if isinstance(command, SetItemProtected) else execute_batch(self, command)
        from scriptfall.game.commands import STASH_COMMAND_TYPES
        if isinstance(command, STASH_COMMAND_TYPES):
            self.items.transfer(self, command)
            return
        from scriptfall.game.commands import MINION_COMMAND_TYPES
        if isinstance(command, MINION_COMMAND_TYPES):
            self.minions.directive(self, command)
            return
        from scriptfall.game.commands import ECONOMY_COMMAND_TYPES
        from scriptfall.game.commands import UseConsumable
        if isinstance(command, UseConsumable):
            self.consumables.execute(self, command)
            return
        if isinstance(command, ECONOMY_COMMAND_TYPES):
            self.economy.execute(self, command)
            return
        from scriptfall.game.commands import TALENT_COMMAND_TYPES
        if isinstance(command, TALENT_COMMAND_TYPES):
            self.talents.execute(self, command)
            return
        from scriptfall.game.commands import PRESET_COMMAND_TYPES
        if isinstance(command, PRESET_COMMAND_TYPES):
            self.presets.execute(self, command)
            return
        from scriptfall.game.commands import PARAGON_COMMAND_TYPES
        if isinstance(command, PARAGON_COMMAND_TYPES):
            self.paragon.execute(self, command)
            return
        from scriptfall.game.commands import ATTRIBUTE_COMMAND_TYPES
        if isinstance(command, ATTRIBUTE_COMMAND_TYPES):
            self.attributes.execute(self, command)
            return
        if isinstance(command, BUILD_COMMAND_TYPES):
            old = (dict(self.skills.ranks), list(self.skills.slots), self.skills.skill_points,
                   self.player.stats.effect_modifiers, self.player.stats.derived,
                   self.player.stats.health, self.player.stats.resource)
            try:
                self.skills.execute(command, in_town=self.world.kind == 'town' and self.player.hp > 0)
                self.sync_effect_stats()
                if not self.skills.persist():
                    raise ValueError('Build save failed')
                if self.class_definition.id == "assassin":
                    self.skills.mechanics.cancel_mark("successful skill build change")
                if self.class_definition.id in ("knight", "barbarian", "assassin"):
                    self.reconcile_knight()
                else:
                    self.reset_mechanics()
                self.minions.reconcile(self)
                self.emit('build_changed', 0, action=type(command).__name__)
                self.logs.append('[Build] ' + type(command).__name__)
            except Exception as error:
                (self.skills.ranks, self.skills.slots, self.skills.skill_points,
                 self.player.stats.effect_modifiers, self.player.stats.derived,
                 self.player.stats.health, self.player.stats.resource) = old
                self.logs.append(f'[Build] rejected: {error}')
                self.emit('build_rejected', 0, message=str(error))
            return
        if isinstance(command, CRAFT_COMMAND_TYPES):
            self.crafting.execute(self, command)
            return
        if isinstance(command, WORLD_COMMAND_TYPES):
            self.world_actions.execute(command)
            return
        if isinstance(command, ITEM_COMMAND_TYPES):
            if isinstance(command, PickupItem) and command.item_id in self.items.ground:
                item = self.items.ground[command.item_id]
                if not self.world.visible((self.player.x, self.player.y), item.position):
                    self.logs.append('[Item] PickupItem rejected: loot blocked or undiscovered')
                    self.emit('pickup_rejected', self.player.id, command.item_id,
                              message='loot blocked or undiscovered')
                    return
            self.items.execute(command, self.player)
            self.sync_powers()
            return
        if isinstance(command, CastSkill):
            self._cast(command)
            return
        if self.player.hp <= 0:
            self.logs.append('[Command] rejected: player is dead')
            return
        if isinstance(command, (Move, MoveTo)):
            values = (command.dx, command.dy) if isinstance(command, Move) else (command.x, command.y)
            if not all(isfinite(v) for v in values):
                self.logs.append('[Command] rejected: invalid position/direction')
                return
            self._target, self._exploring = None, False
            if isinstance(command, Move):
                self.navigator.clear(self.player.id)
            if isinstance(command, MoveTo):
                self._destination = (max(8, min(self.width - 8, command.x)),
                                     max(8, min(self.height - 8, command.y)))
                self._direction = (0, 0)
            else:
                length = hypot(*values)
                self._direction = (command.dx / length, command.dy / length) if length else (0, 0)
                self._destination = None
        elif isinstance(command, Stop):
            self._direction, self._destination, self._target, self._exploring = (0, 0), None, None, False
            self.navigator.clear(self.player.id)
        elif isinstance(command, Attack):
            if any(e.id == command.target_id for e in self._visible_enemies()):
                if command.pursue:
                    self._target, self._exploring = command.target_id, False
                    self._direction, self._destination = (0, 0), None
                else:
                    # Manual combat may interrupt script pursuit, but must not
                    # overwrite the independently held arrow direction. Resolve
                    # this press now so a following Move cannot cancel its cast.
                    self._target, self._destination, self._exploring = None, None, False
                    self.navigator.clear(self.player.id)
                    primary = SKILLS[self.skills.skill_ids[0]]
                    self._cast(CastSkill(primary.id, target_id=command.target_id), basic_attack=True)
            else:
                self.logs.append('[Command] attack rejected: invalid target')
                self.emit('skill_rejected', 0, skill_id=self.skills.skill_ids[0], message='invalid target')

    def flush_management(self) -> None:
        """Apply overlay operations, retaining combat intentions for the next tick."""
        if self.halted:
            self.commands.drain()
            return
        from scriptfall.game.commands import MANAGEMENT_COMMAND_TYPES
        pending = self.commands.drain()
        deferred = []
        index = -1
        try:
            for index, command in enumerate(pending):
                if self.halted:
                    break
                if isinstance(command, MANAGEMENT_COMMAND_TYPES):
                    self._command(command)
                else:
                    deferred.append(command)
        finally:
            # Preserve unprocessed intentions even if an unexpected domain error
            # interrupts the management pass. The failed operation is not replayed.
            if not self.halted:
                for command in (*deferred, *pending[index + 1:]):
                    self.commands.submit(command)
        if self.halted:
            self.commands.drain()
            return
        self.observe()

    def tick(self, dt: float = STEP) -> None:
        if not isfinite(dt) or dt <= 0 or dt > 0.1:
            raise ValueError('Tick duration must be in (0, 0.1]')
        if self.halted:
            self.commands.drain()
            return
        self.ticks += 1
        self._auto_loot_elapsed = getattr(self, "_auto_loot_elapsed", 0) + dt
        if self.world.kind == 'town' and self.training.view.duration and not self.training.view.active and any(e.id != -1 for e in self.enemies):
            self.enemies.clear()
            self.clear_navigation()
        self.ensure_town_dummy()
        self.observe()
        self._notice_remaining = max(0, self._notice_remaining - dt)
        if not self._notice_remaining:
            self.level_notice = ''
        self.evade.advance(dt)
        self.skills.advance(dt)
        self.consumables.advance(dt)
        if self.training.view.active:
            for status, metric in (('poison', 'poison_seconds'), ('burn', 'burn_seconds'), ('frost_slow', 'slow_seconds')):
                remaining = max((effect.remaining for e in self.enemies if e.monster_id == 'training_dummy'
                    for effect in e.effects if effect.id == status), default=0)
                if remaining:
                    self.training.mechanic(metric, (min(dt, remaining) if self.training.permanent else min(dt, remaining, 10 - self.training.view.duration)))
        for entity in [self.player, *self.enemies]:
            entity.cooldown = max(0, entity.cooldown - dt)
            for request in advance_effects(entity, dt):
                if entity.hp > 0:
                    event = apply_damage(request, self.player, entity, self.rng)
                    self._record_damage(event)
        self.skills.mechanics.advance(dt, self)
        self.sync_powers()
        if self.player.hp > 0:
            self.player.stats.resource = min(self.player.stats.derived.max_resource,
                self.player.stats.resource + self.player.stats.derived.resource_regeneration * dt)
        pending = self.commands.pending()
        batch_start_run = self.world.run
        for command in pending:
            if isinstance(command, ReturnToTown) and self.world.kind == 'dungeon' and self.world.run != batch_start_run:
                # Keep entry and retreat on separate tick boundaries so run
                # history can observe both, even when one script queues them together.
                break
            # Keep unprocessed intentions in the bounded FIFO. Commands submitted
            # while an action executes follow them and wait for the next tick.
            self.commands.pop()
            previous_map = self.world.kind
            self._command(command)
            if self.halted:
                return
            if previous_map == 'dungeon' and self.world.kind == 'town':
                # Application must record this run's outcome before another entry.
                # Completion retains pending intentions; retreat already discarded
                # them through the authoritative abandonment handler.
                self.observe()
                return
        self.auto_loot_scan()
        if self.player.hp <= 0:
            self._record_player_death()
            self.recover_from_death()
            self.observe()
            return
        if self._exploring and self._visible_enemies():
            self._destination, self._exploring = None, False
            self.navigator.clear(self.player.id)
        target = next((e for e in self._visible_enemies() if e.id == self._target), None) if self._target is not None else None
        if (self._target is not None and target is None
                and not any(e.id == self._target and e.hp > 0 for e in self.enemies)):
            self._target = None
            self.navigator.clear(self.player.id)
        if target:
            primary = SKILLS[self.skills.skill_ids[0]]
            if self.player.distance(target) > primary.range:
                self.navigator.advance(self.player, (target.x, target.y), dt, self.world, self._move, player=True, chase=True)
            if self.player.distance(target) <= primary.range:
                self._cast(CastSkill(primary.id, target_id=target.id), report_failure=False, basic_attack=True)
        elif self._destination:
            x, y = self._destination
            if not self.navigator.advance(self.player, (x, y), dt, self.world, self._move, player=True):
                self.logs.append('[Navigation] destination unreachable or undiscovered')
                self._destination, self._exploring = None, False
            if hypot(x - self.player.x, y - self.player.y) < 0.01:
                self._destination = None
        else:
            self._move(self.player, self._direction[0] * self.player.speed * dt,
                       self._direction[1] * self.player.speed * dt, dt)
        if self.class_definition.id == "knight":
            self.sync_effect_stats()
        self.world.discover((self.player.x, self.player.y))
        self.minions.update(self, dt)
        if self.world.kind == 'dungeon':
            self.ai.update(self, dt)
            from scriptfall.game.dungeon.events import update_events
            update_events(self)
            self.recover_from_death()
            self.observe()
            return
        was_training = self.training.view.active
        self.training.status(dt, any(e.effects for e in self.enemies if e.monster_id == "training_dummy"))
        self.training.advance(dt)
        if was_training and not self.training.view.active:
            self.emit('training_completed', 0, measurement=self.training.view)
        for enemy in self.enemies:
            if enemy.monster_id == 'training_dummy':
                continue
            if enemy.hp <= 0 or self.player.hp <= 0:
                continue
            if enemy.distance(self.player) <= 150:
                if enemy.distance(self.player) > enemy.reach:
                    self._move(enemy, self.player.x - enemy.x, self.player.y - enemy.y, dt)
                self._enemy_attack(enemy)
        self.observe()
