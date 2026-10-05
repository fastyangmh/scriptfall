"""Small idle/chase/attack/return/reposition AI; boss summons on tick time."""
from dataclasses import dataclass
from typing import TYPE_CHECKING
from scriptfall.game.dungeon.generation import MonsterPlacement
from scriptfall.game.monsters.definitions import MONSTERS
from scriptfall.game.monsters.definitions import ELITE_DEFINITIONS
from scriptfall.game.monsters.spawning import spawn_monster
from scriptfall.game.models import HazardView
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


class MonsterAI:
    def __init__(self) -> None:
        self.brains: dict[int, Brain] = {}

    def hazards(self, game: 'Simulation') -> tuple[HazardView, ...]:
        blasts = tuple(HazardView(brain.blast_position, MONSTERS[enemy.monster_id].ground_radius,
            brain.blast_remaining, DamageType.FIRE) for enemy in game.enemies
            if enemy.hp > 0 and enemy.id in self.brains for brain in (self.brains[enemy.id],)
            if brain.blast_position is not None and game.world.visible((game.player.x, game.player.y), brain.blast_position))
        slams = tuple(HazardView(brain.special_position, enemy.reach, brain.special_remaining,
            enemy.damage_type, SLAM_WARNING, 'SLAM') for enemy in game.enemies if enemy.hp > 0 and enemy.id in self.brains
            for brain in (self.brains[enemy.id],) if MONSTERS[enemy.monster_id].slam_period
            and brain.special_position is not None
            and game.world.visible((game.player.x, game.player.y), brain.special_position))
        return blasts + slams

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
        owned = {enemy.id for enemy in game.enemies}
        for entity_id in tuple(self.brains):
            if entity_id not in owned:
                self.brains.pop(entity_id)
                game.navigator.clear(entity_id)
        for enemy in tuple(game.enemies):
            brain = self.brains.get(enemy.id)
            if brain is None:
                brain = self.brains[enemy.id] = Brain((enemy.x, enemy.y))
            if enemy.hp <= 0:
                game.navigator.clear(enemy.id)
                brain.state = 'dead'
                brain.special_position = None
                brain.blast_position = None
                continue
            if game.player.hp <= 0:
                break
            definition = MONSTERS[enemy.monster_id]
            target = game.player if definition.slam_period or definition.support_period or definition.ground_period else game.enemy_target(enemy)
            distance = enemy.distance(target)
            if (not (definition.slam_period or definition.support_period)
                    and distance > enemy.detection_range and brain.state == 'idle'):
                continue
            clear = terrain.line_clear(terrain.cell(enemy.x, enemy.y), terrain.cell(target.x, target.y), game.world.closed_doors)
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
            if definition.ground_period:
                if brain.blast_position is not None:
                    brain.blast_remaining -= dt
                    if brain.blast_remaining <= 1e-9:
                        blast = brain.blast_position
                        if (dist(blast, (game.player.x, game.player.y)) <= definition.ground_radius
                                and terrain.line_clear(terrain.cell(*blast), terrain.cell(game.player.x, game.player.y), game.world.closed_doors)):
                            game.enemy_damage(enemy, DamageType.FIRE, 2, direct=False)
                        brain.blast_position = None
                else:
                    brain.ground_timer -= dt
                    if brain.ground_timer <= 1e-9 and clear:
                        brain.blast_position = game.player.x, game.player.y
                        brain.blast_remaining = 1
                        if game.world.visible((game.player.x, game.player.y), (enemy.x, enemy.y)):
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
                            game.enemies.append(summoned)
                            brain.summons += 1
                    if brain.summons > before:
                        if game.world.visible((game.player.x, game.player.y), (enemy.x, enemy.y)):
                            game.emit('boss_ability', enemy.id, ability='summon', position=(enemy.x, enemy.y))
                        game.logs.append(f'[Boss] {definition.name} summons {MONSTERS[definition.summon_id].name}s')
