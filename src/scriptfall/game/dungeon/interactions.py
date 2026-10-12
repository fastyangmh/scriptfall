"""Authoritative world command validation and explicit interaction handlers."""
from math import dist
from random import Random
from typing import TYPE_CHECKING

from scriptfall.game.commands import (
    ChooseDungeonEvent, EnterDungeon, ExitDungeon, Explore, Interact, ReturnToTown, StartTraining,
)
from scriptfall.game.combat.effects import StatusEffect
from scriptfall.game.difficulty import DUNGEON_TIERS, available_tiers, progression_loot
from scriptfall.game.dungeon.mutators import apply_enemy, reward_bonus, reward_percent, views
from scriptfall.game.dungeon.navigation import exploration_goal
from scriptfall.game.dungeon.themes import DEFAULT_THEME, available_themes
from scriptfall.game.dungeon.world import INTERACTION_RANGE, WorldObject
from scriptfall.game.monsters.spawning import spawn_monster
from scriptfall.game.seeds import checked_seed, seed_for_run
from scriptfall.game.stats import StatModifier

if TYPE_CHECKING:
    from scriptfall.game.simulation import Simulation


class WorldActions:
    def __init__(self, game: 'Simulation') -> None:
        self.game = game

    def execute(self, command: ChooseDungeonEvent | Interact | EnterDungeon | ExitDungeon
                | ReturnToTown | Explore | StartTraining) -> None:
        """Resolve and validate once, retaining the target for rejection cleanup."""
        game, world = self.game, self.game.world
        obj = None
        try:
            if game.player.hp <= 0:
                raise ValueError('player is dead')
            if isinstance(command, ReturnToTown):
                self._abandon_dungeon()
                return
            if isinstance(command, StartTraining):
                from scriptfall.game.town import require_service
                require_service(game, "training")
                game.start_training()
                return
            if isinstance(command, Explore):
                self._explore()
                return
            if isinstance(command, EnterDungeon):
                self._validate_entry(command)
                obj = next(o for o in world.objects.values() if o.kind == 'entrance')
                seed = seed_for_run(game.seed, world.run) if command.seed is None else command.seed
            elif isinstance(command, ExitDungeon):
                if world.kind != 'dungeon':
                    raise ValueError('not in dungeon')
                obj = next(o for o in world.objects.values() if o.kind == 'exit')
                seed = game.seed + world.run
            else:
                obj = world.objects.get(command.entity_id)
                if obj is None or obj.cell not in world.discovered:
                    raise ValueError('unknown or undiscovered object')
                seed = seed_for_run(game.seed, world.run) if obj.kind == 'entrance' else game.seed + world.run
            self._validate_interaction(obj)
            self._interact(command, obj, seed)
        except ValueError as error:
            if (isinstance(command, (EnterDungeon, ExitDungeon))
                    or (obj is not None and obj.kind in ('entrance', 'exit'))):
                game.evade.clear_window()
            game.logs.append(f'[World] {type(command).__name__} rejected: {error}')

    def _validate_entry(self, command: EnterDungeon) -> None:
        game, world = self.game, self.game.world
        if world.kind != 'town':
            raise ValueError('dungeon entry requires town')
        from scriptfall.game.challenges import available_challenges
        if type(command.challenge) is not int or command.challenge < 0:
            raise ValueError('invalid challenge level')
        if command.challenge and (command.tier != 7 or command.challenge not in available_challenges(
                game.progression.level, world.normal_completed, world.challenges_completed)):
            raise ValueError('challenge is unknown or locked')
        if command.seed is not None:
            checked_seed(command.seed)
        if type(command.tier) is not int or command.tier not in available_tiers(game.progression.level):
            raise ValueError('dungeon tier is unknown or locked')
        if command.theme not in available_themes(game.progression.level):
            raise ValueError('dungeon theme is unknown or locked')

    def _validate_interaction(self, obj: WorldObject) -> None:
        game, world = self.game, self.game.world
        terrain = world.terrain
        assert terrain is not None
        if dist((game.player.x, game.player.y), terrain.center(obj.cell)) > INTERACTION_RANGE:
            raise ValueError('object out of interaction range')
        closed = world.closed_doors - {obj.cell} if obj.kind == 'door' else world.closed_doors
        if not terrain.line_clear(terrain.cell(game.player.x, game.player.y), obj.cell, frozenset(closed)):
            raise ValueError('interaction blocked by geometry')

    def _interact(self, command: ChooseDungeonEvent | Interact | EnterDungeon | ExitDungeon,
                  obj: WorldObject, seed: int) -> None:
        game = self.game
        if isinstance(command, ChooseDungeonEvent):
            from scriptfall.game.dungeon.events import choose_event
            choose_event(game, obj, command.choice)
        elif obj.kind == 'event':
            from scriptfall.game.dungeon.events import DUNGEON_EVENTS
            definition = DUNGEON_EVENTS[obj.effect]
            game.logs.append(f'[Event] {obj.name}: {definition.description} Choose accept or leave.')
        elif obj.kind == 'seal':
            from scriptfall.game.dungeon.objectives import activate_seal
            activate_seal(game, obj)
        elif obj.kind == 'npc':
            self._open_service(obj)
        elif obj.kind == 'entrance':
            self._enter_dungeon(obj, command, seed)
        elif obj.kind == 'exit':
            self._complete_dungeon(obj)
        elif obj.kind == 'door':
            self._open_door(obj)
        elif obj.kind == 'chest':
            self._open_chest(obj)
        elif obj.kind == 'shrine':
            self._activate_shrine(obj)

    def _explore(self) -> None:
        game, world = self.game, self.game.world
        if world.kind != 'dungeon':
            return
        if any(e.hp > 0 and world.visible((game.player.x, game.player.y), (e.x, e.y)) for e in game.enemies):
            game._exploring = False
            return
        if game._exploring and game._destination is not None:
            return
        destination = exploration_goal(world, (game.player.x, game.player.y))
        if destination:
            game._destination, game._direction, game._target = destination, (0, 0), None
            game._exploring = True

    def _enter_dungeon(self, obj: WorldObject, command: Interact | EnterDungeon | ExitDungeon, seed: int) -> None:
        game, world = self.game, self.game.world
        checked_seed(seed)
        tier = command.tier if isinstance(command, EnterDungeon) else 1
        theme = command.theme if isinstance(command, EnterDungeon) else DEFAULT_THEME
        position = world.enter(seed, game.dungeon_config, tier, theme=theme,
            challenge=command.challenge if isinstance(command, EnterDungeon) else 0)
        game.training.view = type(game.training.view)()
        game.player.x, game.player.y = position
        game.width, game.height = (world.terrain.width * world.terrain.tile_size,
                                   world.terrain.height * world.terrain.tile_size)
        game.enemies = [
            apply_enemy(spawn_monster(game.next_enemy_id(), placement, world.terrain), world.mutator_ids)
            for placement in world.layout.monsters
        ]
        if world.objective and world.objective.kind == 'purge':
            world.objective.remaining = {enemy.id for enemy in game.enemies}
        if world.objective:
            world.objective.boss_id = next(enemy.id for enemy in game.enemies if enemy.is_boss)
        game.prune_enemy_bookkeeping()
        game.items.ground.clear()
        game.items.pickup_schedule.clear()
        game.active_service = None
        game.items.gold_seed = seed ^ (world.run << 32) ^ game.loot_namespace
        game.items.rng = Random(seed ^ 0x5C71FA11 ^ (world.run << 32) ^ game.loot_namespace)
        game.rng = Random(seed ^ 0xC0B47)
        game.clear_navigation()
        game.evade.clear_window()
        game.reset_mechanics()
        game.sync_effect_stats()
        for mutator in views(world.mutator_ids):
            game.logs.append(f'[Mutator] {mutator.name} ({mutator.challenge}): {mutator.description}')
        if world.mutator_ids:
            game.logs.append(f'[Mutator] Completion combat XP x{reward_percent(world.mutator_ids) / 100:.2f}')
        world.discover(position)
        game.logs.append(f'[World] Entered {world.name} seed={seed} tier={tier}')
        game.emit('dungeon_entered', 0, obj.id, seed=seed, tier=tier,
                  map_name=world.name, theme=theme, challenge=world.layout.challenge)

    def _complete_dungeon(self, obj: WorldObject) -> None:
        """Record completion and rewards before clearing the departing layout."""
        game, world = self.game, self.game.world
        if obj.state != 'active':
            raise ValueError('exit locked until dungeon objective complete')
        from scriptfall.game.dungeon.events import expire_encounters
        expire_encounters(game, 'returned to town')
        bonus = reward_bonus(world.mutator_base_xp, world.mutator_ids)
        if world.mutator_ids:
            game.grant_xp(bonus, 'Dungeon Mutators')
            game.emit('mutator_reward', 0, base=world.mutator_base_xp, bonus=bonus,
                      reward_percent=reward_percent(world.mutator_ids))
            game.logs.append(f'[Mutator] Completion XP bonus +{bonus}')
        world.completed_runs += 1
        if world.layout and world.layout.challenge:
            world.challenges_completed.add(world.layout.challenge)
            game.emit('challenge_completed', 0, obj.id, level=world.layout.challenge, theme=world.layout.theme)
        else:
            world.normal_completed.add(world.layout.tier if world.layout else 1)
        game.emit('dungeon_completed', 0, obj.id, completed_runs=world.completed_runs,
                  tier=world.layout.tier if world.layout else None,
                  theme=world.layout.theme if world.layout else None)
        healed = game._return_to_town()
        if healed:
            game.emit('player_healed', obj.id, 0, amount=healed)
        game.logs.append('[World] Returned to Town; dungeon complete')

    def _abandon_dungeon(self) -> None:
        """Record a failed run and discard queued commands before control resumes."""
        game, world = self.game, self.game.world
        if world.kind != 'dungeon':
            raise ValueError('not in dungeon')
        layout = world.layout
        context = dict(run=world.run, map_kind=world.kind,
                       position=(game.player.x, game.player.y), reason='returned_to_town')
        if layout:
            context.update(seed=layout.seed, tier=layout.tier, theme=layout.theme,
                           challenge=layout.challenge)
        from scriptfall.game.dungeon.events import expire_encounters
        expire_encounters(game, 'returned to town')
        world.failed_run_number = world.run
        game.emit('run_failed', game.player.id, **context)
        healed = game._return_to_town()
        if healed:
            game.emit('player_healed', game.player.id, game.player.id, amount=healed)
        game.commands.drain()
        game.logs.append('[World] Returned to Town; dungeon abandoned with XP and items retained')

    def _open_service(self, obj: WorldObject) -> None:
        game = self.game
        from scriptfall.game.town import NPCS, require_service
        npc = NPCS[obj.id]
        require_service(game, npc.services[0])
        game.active_service = npc.services[0]
        if npc.role == 'training':
            game.start_training(permanent=True)
        game.emit('service_opened', 0, npc.id, service=npc.services[0])

    def _open_door(self, obj: WorldObject) -> None:
        game, world = self.game, self.game.world
        if obj.state == 'open':
            raise ValueError('door already open')
        obj.state = 'open'
        world.changed()
        world.discover((game.player.x, game.player.y))
        game.logs.append('[World] Opened door')
        game.emit('door_opened', 0, obj.id)

    def _open_chest(self, obj: WorldObject) -> None:
        game, world = self.game, self.game.world
        terrain = world.terrain
        if obj.state == 'used':
            raise ValueError('chest already opened')
        obj.state = 'used'
        table, count = game.loot_profiles['chest']
        tier = world.layout.tier if world.layout else 1
        game.items.drop_from_table(
            progression_loot(table, DUNGEON_TIERS[tier].monster_levels[1]
                             + 2 * (world.layout.challenge if world.layout else 0)),
            count, terrain.center(obj.cell), 'Chest')
        game.logs.append('[World] Opened chest')
        game.emit('chest_opened', 0, obj.id)

    def _activate_shrine(self, obj: WorldObject) -> None:
        game = self.game
        if obj.state == 'used':
            raise ValueError('shrine already used')
        obj.state = 'used'
        if obj.effect == 'healing':
            healed = game.player.max_hp - game.player.hp
            game.player.hp = game.player.max_hp
            if healed:
                game.emit('player_healed', obj.id, 0, amount=healed)
        else:
            game.player.effects[:] = [e for e in game.player.effects if e.id != 'shrine_power']
            game.player.effects.append(StatusEffect('shrine_power', 12, obj.id, 12, 1,
                                                    (StatModifier('attack_power', flat=10),)))
            game.sync_effect_stats()
        game.logs.append(f'[World] Activated {obj.effect} shrine')
        game.emit('shrine_activated', 0, obj.id, effect=obj.effect)
