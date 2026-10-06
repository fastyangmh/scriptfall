"""Room placements become entities with existing stats; no alternate damage path."""
from scriptfall.game.dungeon.generation import MonsterPlacement
from scriptfall.game.dungeon.maps import TileMap
from scriptfall.game.models import Entity
from scriptfall.game.monsters.definitions import ELITES, MONSTERS
from scriptfall.game.stats import CharacterStats
from scriptfall.game.difficulty import monster_modifiers


def spawn_monster(entity_id: int, placement: MonsterPlacement, terrain: TileMap) -> Entity:
    definition = MONSTERS[placement.monster_id]
    stats = CharacterStats(definition.stats)
    elites = placement.elite_modifiers or (tuple(placement.elite.split('+')) if placement.elite else ())
    if definition.archetype == 'skirmisher' and 'teleporting' in elites:
        raise ValueError('Invalid elite modifier: Skirmisher requires ordinary movement')
    if len(elites) > 2 or (definition.boss and elites) or len(set(elites)) != len(elites) or any(id not in ELITES for id in elites):
        raise ValueError('Invalid elite modifiers')
    stats.recalculate(monster_modifiers(placement.level, placement.tier) + tuple(m for id in elites for m in ELITES[id]))
    if placement.challenge:
        from scriptfall.game.challenges import challenge_modifiers
        stats.recalculate(stats.modifiers + challenge_modifiers(placement.challenge, definition.boss))
    stats.health = stats.derived.max_health
    elite = '+'.join(elites)
    name = (elite.replace('_', ' ').title() + ' ' if elite else '') + definition.name
    x, y = terrain.center(placement.cell)
    return Entity(entity_id, name, x, y, stats, reach=definition.attack_range,
                  monster_id=definition.id, elite=elite, is_boss=definition.boss,
                  detection_range=definition.detection_range, damage_type=definition.damage_type,
                  level=placement.level, dungeon_tier=placement.tier, elite_modifiers=elites)
