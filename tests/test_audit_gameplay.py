"""Gameplay audit regressions for resolved combat facts and encounter rules."""
import pytest

from scriptfall.game.commands import CastSkill, EquipSkill, LearnSkill
from scriptfall.game.combat.effects import StatusEffect
from scriptfall.game.dungeon.generation import MonsterPlacement
from scriptfall.game.dungeon.maps import Tile, TileMap
from scriptfall.game.dungeon.world import WorldObject
from scriptfall.game.models import Entity
from scriptfall.game.monsters.spawning import spawn_monster
from scriptfall.game.progression import Progression
from scriptfall.game.simulation import Simulation
from scriptfall.game.stats import CharacterStats, StatModifier, Stats


def marked_target_game(skill, protection, critical, *, marked):
    game = Simulation('assassin', seed=7, start='town', progression=Progression(40))
    game.player.stats.recalculate((StatModifier('critical_chance', flat=1) if critical
                                   else StatModifier('critical_chance', percent=-1),))
    if skill == 'precision_strike':
        game._command(LearnSkill(skill))
        game._command(EquipSkill(skill, 2))
    target = Entity(101, 'Protected target', game.player.x + 16, game.player.y,
                    CharacterStats(Stats(max_health=10000, armor=20)))
    target.effects = [StatusEffect(effect, 2, target.id, 2, 1) for effect in protection]
    game.enemies = [target]
    if marked:
        game._cast(CastSkill('patient_mark', target_id=target.id))
        game.skills.mechanics.advance(1, game)
        assert game.skills.mechanics.mark is not None
        assert game.skills.mechanics.mark.preparation_remaining == 0
    game._cast(CastSkill(skill, target_id=target.id))
    return game, target


@pytest.mark.parametrize('skill', ['assassin_cut', 'precision_strike'])
@pytest.mark.parametrize('protection', [(), ('warden_active',), ('keeper_cover',),
                                       ('warden_active', 'keeper_cover')])
@pytest.mark.parametrize('critical', [False, True])
def test_patient_mark_reports_bonus_after_all_target_defenses(skill, protection, critical):
    ordinary, ordinary_target = marked_target_game(skill, protection, critical, marked=False)
    marked, marked_target = marked_target_game(skill, protection, critical, marked=True)

    base_hit = ordinary.damage_events[-1]
    marked_hit = marked.damage_events[-1]
    consumption, = (event for event in marked.events.views() if event.type == 'mark_consumed')
    assert base_hit.critical is critical and marked_hit.critical is critical
    assert marked_hit.amount == pytest.approx(base_hit.amount * 1.75)
    assert consumption.data['bonus_damage'] == pytest.approx(base_hit.amount * .75)
    assert consumption.data['bonus_damage'] == pytest.approx(ordinary_target.hp - marked_target.hp)
    assert marked.skills.mechanics.mark is None
    assert marked.rng.getstate() == ordinary.rng.getstate()


def corner_map(blocker, tile):
    return TileMap(7, 7, 16, tuple(tuple(
        Tile.WALL if x in (0, 6) or y in (0, 6) else tile if (x, y) == blocker else Tile.FLOOR
        for x in range(7)) for y in range(7)))


@pytest.mark.parametrize('offset', [(2, 1), (2, -1), (-2, 1), (-2, -1),
                                   (1, 2), (1, -2), (-1, 2), (-1, -2)])
@pytest.mark.parametrize('blocker_tile', [Tile.WALL, Tile.DOOR])
def test_corner_sight_is_symmetric_in_every_orientation(offset, blocker_tile):
    start = (3, 3)
    dx, dy = offset
    goal = (start[0] + dx, start[1] + dy)
    blocker = (start[0], start[1] + dy) if abs(dx) == 2 else (start[0] + dx, start[1])
    terrain = corner_map(blocker, blocker_tile)
    closed = frozenset({blocker}) if blocker_tile == Tile.DOOR else frozenset()
    assert not terrain.line_clear(start, goal, closed)
    assert not terrain.line_clear(goal, start, closed)
    if blocker_tile == Tile.DOOR:
        assert terrain.line_clear(start, goal, frozenset())
        assert terrain.line_clear(goal, start, frozenset())
        assert not terrain.line_clear(goal, start, closed)


@pytest.mark.parametrize('blocker_tile', [Tile.WALL, Tile.DOOR])
def test_ranged_enemy_cannot_hit_through_one_way_corner_sight(blocker_tile):
    game = Simulation(start='town')
    game.world.kind = 'dungeon'
    blocker = (3, 4)
    game.world.terrain = corner_map(blocker, blocker_tile)
    game.world.objects = ({'audit:door': WorldObject('audit:door', 'door', 'Door', blocker, 'closed')}
                          if blocker_tile == Tile.DOOR else {})
    game.world.discovered = {(x, y) for x in range(7) for y in range(7)}
    game.player.x, game.player.y = game.world.terrain.center((3, 3))
    enemy = spawn_monster(101, MonsterPlacement('cultist', (5, 4), 0), game.world.terrain)
    game.enemies = [enemy]

    assert not game._visible_enemies()
    health, random_state = game.player.hp, game.rng.getstate()
    game.ai.update(game, .1)
    assert game.player.hp == health
    assert game.rng.getstate() == random_state
    assert not game.events.count('player_damaged')

    if blocker_tile == Tile.DOOR:
        game.world.objects['audit:door'].state = 'open'
    else:
        game.world.terrain = corner_map(blocker, Tile.FLOOR)
    game.world.changed()
    assert game._visible_enemies() == [enemy]
    game.ai.update(game, .1)
    assert game.player.hp < health
    hit, = (event for event in game.events.views() if event.type == 'player_damaged')
    assert hit.source_id == enemy.id
