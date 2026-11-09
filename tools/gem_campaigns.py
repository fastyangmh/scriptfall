"""Earned expansion-gem builds for the ordinary progression campaign driver.

Use ``python -m tools.natural_progression --arms gems ...``. This policy learns
and places owned gems through the public command API; it grants no items, levels,
resources, map discovery or combat authority.
"""
from math import dist

from scriptfall import player, world
from scriptfall.game.geometry import ring_aim_points
from scriptfall.game.skills import EXPANSION_ACTIVES
from tools.natural_progression import Policy


class GemPolicy(Policy):
    """Keep the starter build, add its expansion skill and compatible supports."""

    def __init__(self, cls, arm, enhance=False, journey=False):
        super().__init__(cls, 'general', enhance, journey)
        self.expansion = EXPANSION_ACTIVES[cls]
        self._placement_key = None
        self._candidates = iter(())
        self._exhausted = set()

    def _fit(self, gem_id, *, linked_to=None):
        board = player.gem_board()
        if any(p.gem_id == gem_id for p in board.placements):
            return False
        key = (board, gem_id, linked_to)
        if key in self._exhausted:
            return False
        if key != self._placement_key:
            self._placement_key = key
            self._candidates = iter((x, y, rotation) for y in range(5)
                                    for x in range(5) for rotation in range(4))
        # Keep the same strict callback/line budgets as normal player scripts.
        for _ in range(4):
            position = next(self._candidates, None)
            if position is None:
                self._exhausted.add(key)
                return False
            try:
                candidate = player.preview_gem(gem_id, *position)
            except ValueError:
                continue
            if linked_to is not None and gem_id not in candidate.links(linked_to):
                continue
            player.place_gem(gem_id, *position)
            return True
        return True

    def _arrange(self):
        skill = next(s for s in player.available_skills() if s.id == self.expansion)
        if player.level < skill.unlock_level:
            return False
        if not skill.learned and player.skill_points:
            player.learn_skill(skill.id)
            return True
        board = player.gem_board()
        if not skill.learned and not dict(board.stock).get(skill.id):
            return False
        if self._fit(skill.id):
            return True
        if skill.id not in board.placed_skills:
            return False
        for support in ('swift_link', 'wide_link'):
            if not dict(board.stock).get(support):
                continue
            if support == 'wide_link' and 'area' not in skill.definition.tags:
                continue
            if self._fit(support, linked_to=skill.id):
                return True
        return False

    def _cast_expansion(self, enemy):
        if self.cls == 'summoner' and not player.minions():
            if player.skill_ready('summon_guard'):
                player.cast('summon_guard')
                return True
            return False
        if not player.skill_ready(self.expansion):
            return False
        skill = next(s for s in player.equipped_skills() if s.id == self.expansion)
        definition = skill.effective_definition or skill.definition
        distance = dist(player.position, enemy.position)
        if self.cls == 'summoner':
            if not any(m.position is not None and dist(m.position, enemy.position) <= definition.area_of_effect
                       for m in player.minions()):
                return False
            player.cast(skill.id)
        elif definition.targeting == 'around_player':
            if not definition.area_of_effect * definition.inner_radius_ratio <= distance <= definition.area_of_effect:
                return False
            player.cast(skill.id)
        elif definition.targeting == 'position':
            if definition.inner_radius_ratio:
                aim = next((p for p in ring_aim_points(player.position, enemy.position,
                    definition.range, definition.area_of_effect, definition.inner_radius_ratio)
                    if world.is_walkable(*p) and world.is_visible(*p)), None)
            else:
                aim = enemy.position if distance <= definition.range else None
            if aim is None:
                return False
            player.cast(skill.id, position=aim)
        else:
            if distance > definition.range:
                return False
            player.cast(skill.id, target=enemy)
        return True

    def update(self, game):
        if player.hp > 0:
            if world.in_town():
                if self._arrange():
                    return
            elif player.hp_percent >= 45:
                enemy = world.nearest_enemy()
                if enemy is not None and self._cast_expansion(enemy):
                    return
        super().update(game)
