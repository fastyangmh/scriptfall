"""Small idle/chase/attack/return/reposition AI; boss summons on tick time."""
from dataclasses import dataclass
from typing import TYPE_CHECKING
from scriptfall.game.dungeon.generation import MonsterPlacement
from scriptfall.game.monsters.definitions import MONSTERS
from scriptfall.game.monsters.definitions import ELITE_DEFINITIONS
from scriptfall.game.monsters.spawning import spawn_monster
from scriptfall.game.models import Entity, HazardView
from scriptfall.game.skills import DamageType
from math import dist
from scriptfall.game.combat.effects import StatusEffect
from scriptfall.game.monsters.elite import on_hit

SLAM_WARNING = 1.2
SUPPORT_WARNING = 1.0
SUPPORT_RANGE = 64
SUPPORT_DURATION = 3

if TYPE_CHECKING:
    from scriptfall.game.simulation import Simulation


@dataclass
class Brain:
    home: tuple[float, float]
    state: str = 'idle'
    summon_timer: float = 2
    summons: int = 0
    reposition_timer: float = 4
    ground_timer: float = 3
    blast_position: tuple[float, float] | None = None
    blast_remaining: float = 0
    special_position: tuple[float, float] | None = None
    special_remaining: float = 0
    special_cooldown: float = 0
    warden_timer: float = 3
    pursuer_timer: float = 3
    zone_timer: float = 3
    tactical_goal: tuple[float, float] | None = None
    tactical_remaining: float = 0
    tactical_cooldown: float = 0
    tactical_ready: bool = False
    support_timer: float = 0
    phase: int = 1
    phase_remaining: float = 0
    phase_strike_timer: float = 0
    phase_strike_position: tuple[float, float] | None = None
    phase_strike_remaining: float = 0


@dataclass
class GroundEffect:
    source: Entity
    position: tuple[float, float]
    label: str
    warning: float = 1.2
    active: float = 0
    tick: float = 0
    radius: float = 20


class MonsterAI:
    def __init__(self) -> None:
        self.supported: dict[int, set[int]] = {}
        self.brains: dict[int, Brain] = {}
        self.ground_effects: dict[int, GroundEffect] = {}

    def reset(self, game):
        for enemy in game.enemies:
            self.clear_effects(enemy)
        from scriptfall.game.monsters.archetypes import clear_support
        clear_support(game)
        self.supported.clear()
        self.brains.clear()
        self.ground_effects.clear()

    @staticmethod
    def clear_effects(enemy):
        enemy.effects[:] = [e for e in enemy.effects
            if not e.id.startswith(('warden_', 'pursuer_', 'boss_phase', 'boss_transition'))]

    def enemy_died(self, game, enemy):
        from scriptfall.game.monsters.archetypes import clear_support
        clear_support(game, enemy.id)
        self.supported.pop(enemy.id, None)
        game.navigator.clear(enemy.id)
        self.clear_effects(enemy)
        brain = self.brains.pop(enemy.id, None)
        if brain is not None:
            brain.state = 'dead'
            brain.tactical_goal = None
            brain.tactical_remaining = 0
            brain.tactical_ready = False
            brain.special_position = brain.blast_position = brain.phase_strike_position = None
            brain.phase_remaining = brain.phase_strike_remaining = 0
        self.ground_effects.pop(enemy.id, None)
        if 'volatile' in enemy.elite_modifiers:
            from copy import deepcopy
            from dataclasses import replace
            # Capture outgoing damage facts without retaining the original corpse.
            source = replace(enemy, stats=deepcopy(enemy.stats), effects=[])
            self.ground_effects[enemy.id] = GroundEffect(source, (enemy.x, enemy.y), 'VOLATILE')

    @staticmethod
    def effect(enemy, id, duration, movement=1):
        enemy.effects.append(StatusEffect(id, duration, enemy.id, duration, movement))

    def advance_ground(self, game, dt, owned):
        if not self.ground_effects:
            return
        for id, zone in tuple(self.ground_effects.items()):
            if zone.label != 'VOLATILE' and (id not in owned or zone.source.hp <= 0):
                self.ground_effects.pop(id, None)
                continue
            if zone.warning > 1e-9:
                zone.warning = max(0, zone.warning - dt)
                if zone.warning > 1e-9:
                    continue
                # A new active interval begins at resolution, with no hidden pre-warning ticks.
                zone.tick = 0
            else:
                zone.active = max(0, zone.active - dt)
                zone.tick -= dt
            if zone.tick <= 1e-9:
                terrain = game.world.terrain
                for target in (game.player, *(m.actor for m in tuple(game.minions.owned))):
                    if zone.label != 'VOLATILE' and zone.source.hp <= 0:
                        break
                    if (target.hp > 0 and dist(zone.position, (target.x, target.y)) <= zone.radius
                            and terrain.line_clear(terrain.cell(*zone.position), terrain.cell(target.x, target.y), game.world.closed_doors)):
                        game.enemy_damage(zone.source, DamageType.FIRE, 1, target=target, direct=False)
                zone.tick = .5
            if zone.active <= 1e-9 and self.ground_effects.get(id) is zone:
                self.ground_effects.pop(id, None)

    @staticmethod
    def advance_blast(game, enemy, brain, definition, dt):
        """A committed aim keeps simulation time independently of perception."""
        if brain.blast_position is None:
            return False
        brain.blast_remaining = max(0, brain.blast_remaining - dt)
        if brain.blast_remaining <= 1e-9:
            blast = brain.blast_position
            brain.blast_position = None
            terrain = game.world.terrain
            if (game.player.hp > 0 and dist(blast, (game.player.x, game.player.y)) <= definition.ground_radius
                    and terrain.line_clear(terrain.cell(*blast), terrain.cell(game.player.x, game.player.y), game.world.closed_doors)):
                game.enemy_damage(enemy, DamageType.FIRE, 2, direct=False)
        return True

    def affixes(self, game, enemy, brain, dt, clear, distance, *, committed_only=False):
        perceived = clear and distance <= enemy.detection_range
        for id, timer, warning, duration, recovery in (
                ('warden', 'warden_timer', 1., 2., 5.),
                ('pursuer', 'pursuer_timer', 1., 3., 5.)):
            if id not in enemy.elite_modifiers:
                continue
            previous = getattr(brain, timer)
            # An acquired warning and its status share one simulation deadline,
            # even if returning home made the source idle before it resolved.
            # Fresh acquisition and recovery retain their engaged-AI clock.
            if committed_only and previous <= duration + recovery + 1e-9:
                continue
            remaining = previous - dt
            setattr(brain, timer, remaining)
            active = next((e for e in enemy.effects if e.id == id + '_warning'), None)
            if previous > duration + recovery + 1e-9 and remaining <= duration + recovery + 1e-9:
                if active is not None:
                    enemy.effects.remove(active)
                self.effect(enemy, id + '_active', duration, 1.6 if id == 'pursuer' else 1)
            if remaining <= 1e-9 and perceived:
                self.effect(enemy, id + '_warning', warning)
                setattr(brain, timer, warning + duration + recovery)
        if not committed_only and 'arcane_zone' in enemy.elite_modifiers:
            brain.zone_timer = max(0, brain.zone_timer - dt)
            if brain.zone_timer <= 1e-9 and perceived and enemy.id not in self.ground_effects:
                position = game.player.x, game.player.y
                terrain = game.world.terrain
                if (enemy.distance(game.player) <= enemy.detection_range
                        and game.world.visible((enemy.x, enemy.y), position)
                        and terrain.can_stand(*position, game.world.closed_doors)):
                    self.ground_effects[enemy.id] = GroundEffect(enemy, position, 'ARCANE WARNING', active=3)
                    brain.zone_timer = 6 if 'restless_ground' in game.world.mutator_ids else 8

    def boss_phase(self, game, enemy, brain, dt, clear, distance):
        if enemy.monster_id != 'grave_warden':
            return False
        if brain.phase == 1 and enemy.hp <= enemy.max_hp * .5:
            brain.phase = 2
            brain.phase_remaining = 1.2
            self.effect(enemy, 'boss_transition', 1.2)
            self.effect(enemy, 'boss_phase_2', float('inf'))
            if game._can_observe((enemy.x, enemy.y)):
                game.emit('boss_ability', enemy.id, ability='phase_2', position=(enemy.x, enemy.y))
            # Preparation stops movement; speed changes alone do not invalidate routes.
            game.navigator.clear(enemy.id)
            return True
        if brain.phase_remaining > 1e-9:
            brain.phase_remaining = max(0, brain.phase_remaining - dt)
            return True
        if brain.phase != 2:
            return False
        if brain.phase_strike_position is not None:
            brain.phase_strike_remaining = max(0, brain.phase_strike_remaining - dt)
            if brain.phase_strike_remaining <= 1e-9:
                origin = brain.phase_strike_position
                brain.phase_strike_position = None
                brain.phase_strike_timer = 6
                terrain = game.world.terrain
                for target in (game.player, *(m.actor for m in tuple(game.minions.owned))):
                    if enemy.hp <= 0:
                        break
                    if (target.hp > 0 and dist(origin, (target.x, target.y)) <= 36
                            and terrain.line_clear(terrain.cell(*origin), terrain.cell(target.x, target.y), game.world.closed_doors)):
                        game.enemy_damage(enemy, DamageType.PHYSICAL, 2, target=target)
            return True
        brain.phase_strike_timer = max(0, brain.phase_strike_timer - dt)
        if brain.phase_strike_timer <= 1e-9 and clear and distance <= enemy.detection_range:
            brain.phase_strike_position = enemy.x, enemy.y
            brain.phase_strike_remaining = 1.2
            game.navigator.clear(enemy.id)
            return True
        return False

    def hazards(self, game: 'Simulation') -> tuple[HazardView, ...]:
        blasts = tuple(HazardView(brain.blast_position, MONSTERS[enemy.monster_id].ground_radius,
            brain.blast_remaining, DamageType.FIRE) for enemy in game.enemies
            if enemy.hp > 0 and enemy.id in self.brains for brain in (self.brains[enemy.id],)
            if brain.blast_position is not None and game._can_observe(brain.blast_position))
        slams = tuple(HazardView(brain.special_position, enemy.reach, brain.special_remaining,
            enemy.damage_type, SLAM_WARNING, 'SLAM') for enemy in game.enemies if enemy.hp > 0 and enemy.id in self.brains
            for brain in (self.brains[enemy.id],) if (MONSTERS[enemy.monster_id].slam_period or MONSTERS[enemy.monster_id].archetype == 'brute')
            and brain.special_position is not None
            and game._can_observe(brain.special_position))
        ground = tuple(HazardView(z.position, z.radius,
            z.warning if z.warning > 1e-9 else z.active, DamageType.FIRE,
            1.2 if z.warning > 1e-9 else 3, z.label if z.warning > 1e-9 else ('HEX ACTIVE' if z.label == 'HEX WARNING' else 'ARCANE ACTIVE'))
            for z in self.ground_effects.values()
            if game._can_observe(z.position))
        strikes = tuple(HazardView(b.phase_strike_position, 36, b.phase_strike_remaining,
            DamageType.PHYSICAL, 1.2, 'WARDEN CLEAVE') for enemy in game.enemies
            if enemy.hp > 0 and enemy.id in self.brains for b in (self.brains[enemy.id],)
            if b.phase_strike_position is not None
            and game._can_observe(b.phase_strike_position))
        return blasts + slams + ground + strikes

    def special(self, game, enemy, brain, definition, dt, clear, distance):
        """Two bounded abilities; acquire only in perception, never chase a hidden aim."""
        brain.special_cooldown = max(0, brain.special_cooldown - dt)
        terrain = game.world.terrain
        if brain.special_position is not None:
            brain.special_remaining = max(0, brain.special_remaining - dt)
            if brain.special_remaining > 1e-9:
                return True
            origin = brain.special_position
            brain.special_position = None
            brain.state = 'recovery'
            brain.special_cooldown = definition.slam_period or definition.support_period
            if definition.slam_period:
                if (dist(origin, (game.player.x, game.player.y)) <= enemy.reach
                        and terrain.line_clear(terrain.cell(*origin), terrain.cell(game.player.x, game.player.y), game.world.closed_doors)
                        and terrain.line_clear(terrain.cell(enemy.x, enemy.y), terrain.cell(*origin), game.world.closed_doors)):
                    on_hit(game, enemy, game.enemy_damage(enemy, enemy.damage_type, 2))
            else:
                allies = sorted((e for e in game.enemies if e.hp > 0 and e.id != enemy.id
                    and not e.is_boss and not e.elite and not MONSTERS[e.monster_id].support_period
                    and dist(origin, (e.x, e.y)) <= SUPPORT_RANGE
                    and terrain.line_clear(terrain.cell(*origin), terrain.cell(e.x, e.y), game.world.closed_doors)),
                    key=lambda e: (dist(origin, (e.x, e.y)), e.id))[:2]
                for ally in allies:
                    # One shared effect ID: refreshing never stacks or mutates base stats.
                    ally.effects[:] = [e for e in ally.effects if e.id != 'ember_haste']
                    ally.effects.append(StatusEffect('ember_haste', SUPPORT_DURATION, 'ember_chant',
                                                    SUPPORT_DURATION, 1.25))
            return True
        if brain.special_cooldown <= 1e-9 and clear and distance <= enemy.detection_range:
            if definition.slam_period and distance > enemy.reach:
                return False
            brain.special_position = enemy.x, enemy.y
            brain.special_remaining = SLAM_WARNING if definition.slam_period else SUPPORT_WARNING
            brain.state = 'preparing'
            game.navigator.clear(enemy.id)
            # The preparation is an ordinary observable effect, shared with the UI.
            if definition.support_period:
                enemy.effects.append(StatusEffect('ember_chant', SUPPORT_WARNING, enemy.id,
                                                  SUPPORT_WARNING, 1))
            return True
        return False

    @staticmethod
    def reposition(game, enemy) -> bool:
        terrain = game.world.terrain
        origin = terrain.cell(enemy.x, enemy.y)
        occupied = {terrain.cell(e.x, e.y) for e in (game.player, *game.enemies) if e.hp > 0}
        candidates = []
        for dx, dy in ((-2, 0), (0, -2), (0, 2), (2, 0), (-1, -1), (1, 1)):
            cell = origin[0] + dx, origin[1] + dy
            x, y = terrain.center(cell)
            if (cell not in occupied and terrain.can_stand(x, y, game.world.closed_doors)
                    and terrain.line_clear(origin, cell, game.world.closed_doors)):
                candidates.append((x, y))
        if not candidates:
            return False
        destination = max(candidates, key=lambda p: (dist(p, (game.player.x, game.player.y)), p))
        enemy.x, enemy.y = destination
        game.navigator.clear(enemy.id)
        return True

    def update(self, game: 'Simulation', dt: float) -> None:
        terrain = game.world.terrain
        assert terrain is not None
        owned = {enemy.id: enemy for enemy in game.enemies}
        from scriptfall.game.monsters.archetypes import prune_support, update_archetype
        prune_support(self, game, owned)
        self.advance_ground(game, dt, owned)
        for entity_id in tuple(self.brains):
            if entity_id not in owned:
                self.brains.pop(entity_id)
                game.navigator.clear(entity_id)
        for enemy in tuple(game.enemies):
            if enemy.hp <= 0 and MONSTERS[enemy.monster_id].archetype:
                self.brains.pop(enemy.id, None)
                game.navigator.clear(enemy.id)
                continue
            brain = self.brains.get(enemy.id)
            if brain is None:
                brain = self.brains[enemy.id] = Brain((enemy.x, enemy.y))
            if enemy.hp <= 0:
                game.navigator.clear(enemy.id)
                self.clear_effects(enemy)
                brain.phase_strike_position = None
                brain.phase_remaining = 0
                brain.state = 'dead'
                brain.special_position = None
                brain.blast_position = None
                continue
            if game.player.hp <= 0:
                break
            definition = MONSTERS[enemy.monster_id]
            had_blast = self.advance_blast(game, enemy, brain, definition, dt)
            # Counter/retaliation can synchronously kill the committed source.
            # Death cleanup owns the rest of this actor's update.
            if enemy.hp <= 0 or game.player.hp <= 0:
                continue
            target = game.player if definition.slam_period or definition.support_period or definition.ground_period else game.enemy_target(enemy)
            distance = enemy.distance(target)
            if (not (definition.slam_period or definition.support_period)
                    and distance > enemy.detection_range and brain.state == 'idle'
                    and brain.phase_remaining <= 1e-9 and brain.phase_strike_position is None):
                if enemy.elite_modifiers:
                    self.affixes(game, enemy, brain, dt, False, distance, committed_only=True)
                continue
            # A phase can commit before ordinary behavior leaves idle. Keep
            # its clock running after escape; boss_phase still gates new aims.
            clear = terrain.line_clear(terrain.cell(enemy.x, enemy.y), terrain.cell(target.x, target.y), game.world.closed_doors)
            if enemy.elite_modifiers:
                self.affixes(game, enemy, brain, dt, clear, distance)
            if definition.archetype:
                update_archetype(self, game, enemy, brain, definition, target, dt, clear, distance)
                continue
            if self.boss_phase(game, enemy, brain, dt, clear, distance):
                continue
            if definition.slam_period or definition.support_period:
                if self.special(game, enemy, brain, definition, dt, clear, distance):
                    continue
                # New roles do not receive the legacy AI's live hidden-player pursuit.
                if not clear or distance > enemy.detection_range:
                    brain.state = 'return'
                    game.navigator.advance(enemy, brain.home, dt, game.world, game._move)
                    continue
            if distance > 240:
                brain.state = 'return'
                game.navigator.advance(enemy, brain.home, dt, game.world, game._move)
                if terrain.cell(enemy.x, enemy.y) == terrain.cell(*brain.home):
                    brain.state = 'idle'
                continue
            if brain.state == 'idle' and not clear:
                continue
            periods = [definition.reposition_period] + [ELITE_DEFINITIONS[id].reposition_period for id in enemy.elite_modifiers]
            period = min((p for p in periods if p), default=0)
            if period:
                brain.reposition_timer -= dt
                if brain.reposition_timer <= 1e-9:
                    self.reposition(game, enemy)
                    brain.reposition_timer = period
                    distance = enemy.distance(target)
                    clear = terrain.line_clear(terrain.cell(enemy.x, enemy.y), terrain.cell(target.x, target.y), game.world.closed_doors)
            if definition.ground_period and not had_blast:
                brain.ground_timer -= dt
                # Existing pursuit may outlast detection; only a perceived
                # player can start a fresh aim. Committed blasts advance above.
                if brain.ground_timer <= 1e-9 and clear and distance <= enemy.detection_range:
                    brain.blast_position = game.player.x, game.player.y
                    brain.blast_remaining = 1
                    if game._can_observe((enemy.x, enemy.y)):
                        game.emit('boss_ability', enemy.id, ability='ground_blast',
                                  position=(enemy.x, enemy.y), aim=brain.blast_position)
                    brain.ground_timer = definition.ground_period
            if definition.ranged and clear and distance < definition.preferred_distance:
                brain.state = 'reposition'
                game.navigator.clear(enemy.id)
                game._move(enemy, enemy.x - target.x, enemy.y - target.y, dt)
            elif not clear or distance > enemy.reach:
                brain.state = 'chase'
                game.navigator.advance(enemy, (target.x, target.y), dt, game.world, game._move, chase=True)
            else:
                brain.state = 'attack'
            if clear and enemy.distance(target) <= enemy.reach and not definition.slam_period:
                game._enemy_attack(enemy, target)
            # The ordinary hit can also kill its own source through a reaction.
            # Death cleanup owns all subsequent abilities, including summons.
            if enemy.hp <= 0 or game.player.hp <= 0:
                continue
            if definition.summon_id:
                brain.summon_timer -= dt
                if brain.summon_timer <= 1e-9 and brain.summons < 6:
                    brain.summon_timer = 5
                    center = terrain.cell(enemy.x, enemy.y)
                    before = brain.summons
                    for dx, dy in ((-1, 0), (1, 0)):
                        if brain.summons >= 6:
                            break
                        cell = center[0] + dx, center[1] + dy
                        if terrain.walkable(cell, game.world.closed_doors):
                            summoned = spawn_monster(game.next_enemy_id(), MonsterPlacement(definition.summon_id, cell, -1, level=enemy.level, tier=enemy.dungeon_tier, challenge=game.world.layout.challenge if game.world.layout else 0), terrain)
                            from scriptfall.game.dungeon.mutators import apply_enemy
                            apply_enemy(summoned, game.world.mutator_ids)
                            game.enemies.append(summoned)
                            brain.summons += 1
                    if brain.summons > before:
                        if game._can_observe((enemy.x, enemy.y)):
                            game.emit('boss_ability', enemy.id, ability='summon', position=(enemy.x, enemy.y))
                            game.logs.append(f'[Boss] {definition.name} summons {MONSTERS[definition.summon_id].name}s')
