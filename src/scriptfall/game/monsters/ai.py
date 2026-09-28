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


class MonsterAI:
    def __init__(self) -> None:
        self.brains: dict[int, Brain] = {}

    def hazards(self, game: 'Simulation') -> tuple[HazardView, ...]:
        return tuple(HazardView(brain.blast_position, MONSTERS[enemy.monster_id].ground_radius,
            brain.blast_remaining, DamageType.FIRE) for enemy in game.enemies
            if enemy.hp > 0 and enemy.id in self.brains for brain in (self.brains[enemy.id],)
            if brain.blast_position is not None and game.world.visible((game.player.x, game.player.y), brain.blast_position))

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
        for enemy in tuple(game.enemies):
            brain = self.brains.setdefault(enemy.id, Brain((enemy.x, enemy.y)))
            if enemy.hp <= 0:
                brain.state = 'dead'
                continue
            if game.player.hp <= 0:
                break
            definition = MONSTERS[enemy.monster_id]
            distance = enemy.distance(game.player)
            clear = terrain.line_clear(terrain.cell(enemy.x, enemy.y), terrain.cell(game.player.x, game.player.y), game.world.closed_doors)
            if distance > enemy.detection_range and brain.state == 'idle':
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
                    distance = enemy.distance(game.player)
                    clear = terrain.line_clear(terrain.cell(enemy.x, enemy.y), terrain.cell(game.player.x, game.player.y), game.world.closed_doors)
            if definition.ground_period:
                if brain.blast_position is not None:
                    brain.blast_remaining -= dt
                    if brain.blast_remaining <= 1e-9:
                        blast = brain.blast_position
                        if (dist(blast, (game.player.x, game.player.y)) <= definition.ground_radius
                                and terrain.line_clear(terrain.cell(*blast), terrain.cell(game.player.x, game.player.y), game.world.closed_doors)):
                            game.enemy_damage(enemy, DamageType.FIRE, 2)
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
                game._move(enemy, enemy.x - game.player.x, enemy.y - game.player.y, dt)
            elif not clear or distance > enemy.reach:
                brain.state = 'chase'
                game.navigator.advance(enemy, (game.player.x, game.player.y), dt, game.world, game._move, chase=True)
            else:
                brain.state = 'attack'
            if clear and enemy.distance(game.player) <= enemy.reach:
                game._enemy_attack(enemy)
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
