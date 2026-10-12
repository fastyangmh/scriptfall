"""Third gameplay review: explicit mobility aim and shared threat eligibility."""
import pytest

from scriptfall.game.commands import CastSkill, EquipSkill, LearnSkill
from scriptfall.game.dungeon.generation import MonsterPlacement
from scriptfall.game.dungeon.maps import Tile, TileMap
from scriptfall.game.dungeon.world import WorldObject
from scriptfall.game.models import Entity
from scriptfall.game.monsters.spawning import spawn_monster
from scriptfall.game.progression import Progression
from scriptfall.game.simulation import Simulation
from scriptfall.game.stats import CharacterStats, Stats
from scriptfall.scripting.api import PlayerAPI
from scriptfall.ui.input import ManualCombat


POSITION_MOBILITY = [('ranger', 'dash'), ('ranger', 'reposition'),
                     ('mage', 'teleport'), ('assassin', 'measured_step')]
TARGET_MOBILITY = [('warrior', 'charge'), ('warrior', 'pressing_advance'),
                   ('rogue', 'shadowstep'), ('martial_artist', 'dash_strike')]


def mobility_arena(class_id, skill_id, distance=32):
    game = Simulation(class_id, seed=17, start='town', progression=Progression(20))
    if skill_id not in game.skills.ranks:
        game._command(LearnSkill(skill_id))
    game._command(EquipSkill(skill_id, 3))
    target = Entity(-1, 'Training Dummy', game.player.x + distance, game.player.y,
                    CharacterStats(Stats(max_health=10000, movement_speed=0)),
                    monster_id='training_dummy')
    game.enemies = [target]
    return game, target


@pytest.mark.parametrize('class_id,skill_id', POSITION_MOBILITY)
@pytest.mark.parametrize('control', ['python', 'pointer', 'keyboard'])
def test_position_mobility_keeps_requested_occupied_destination(class_id, skill_id, control):
    game, target = mobility_arena(class_id, skill_id)
    destination = target.x, target.y
    original = game.snapshot()
    random_state = game.rng.getstate()
    resource = game.player.stats.resource
    if control == 'python':
        PlayerAPI(game.snapshot, game.commands.submit).cast(skill_id, position=destination)
    else:
        manual = ManualCombat()
        manual.select(original, target.id)
        command = manual.skill(original, 3, pointer=destination if control == 'pointer' else None)
        assert command == CastSkill(skill_id, position=destination)
        game.commands.submit(command)

    game.tick()

    assert game.player.view().position == pytest.approx(destination)
    assert game.player.stats.resource == pytest.approx(resource - game.skills.definition(skill_id).resource_cost)
    assert game.skills.cooldowns[skill_id] > 0
    assert game.rng.getstate() == random_state
    assert original.player.position != destination
    assert not game.damage_events
    event, = (event for event in game.events.views() if event.type == 'skill_cast')
    assert event.target_id is None
    assert event.data['aim'] == destination
    assert event.data['position'] == pytest.approx(destination)
    assert event.data['hits'] == ()


@pytest.mark.parametrize('class_id,skill_id', POSITION_MOBILITY)
def test_close_occupied_position_is_still_a_position_cast(class_id, skill_id):
    game, target = mobility_arena(class_id, skill_id, distance=8)
    destination = target.x, target.y
    game._command(CastSkill(skill_id, position=destination))
    assert game.player.view().position == pytest.approx(destination)


@pytest.mark.parametrize('class_id,skill_id', TARGET_MOBILITY)
@pytest.mark.parametrize('distance', [8, 32])
def test_entity_mobility_keeps_approach_standoff(class_id, skill_id, distance):
    game, target = mobility_arena(class_id, skill_id, distance)
    origin = game.player.x, game.player.y
    game._command(CastSkill(skill_id, target_id=target.id))

    assert game.player.view().position == pytest.approx((origin[0] + max(0, distance - 12), origin[1]))
    event, = (event for event in game.events.views() if event.type == 'skill_cast')
    assert event.target_id == target.id
    assert event.data['aim'] == (target.x, target.y)
    expected_hits = 0 if skill_id == 'shadowstep' else game.skills.definition(skill_id).hits
    assert len(event.data['hits']) == expected_hits


@pytest.mark.parametrize('class_id,skill_id', POSITION_MOBILITY)
@pytest.mark.parametrize('blocker', ['closed_door', 'undiscovered'])
def test_position_mobility_still_validates_its_exact_destination_atomically(class_id, skill_id, blocker):
    game, target = mobility_arena(class_id, skill_id)
    destination = target.x, target.y
    cell = game.world.terrain.cell(*destination)
    if blocker == 'closed_door':
        game.world.objects['review:door'] = WorldObject('review:door', 'door', 'Door', cell, 'closed')
        game.world.changed()
    else:
        game.world.discovered.remove(cell)
    before = game.player.view().position, game.player.stats.resource, dict(game.skills.cooldowns), game.rng.getstate()

    game._command(CastSkill(skill_id, position=destination))

    assert (game.player.view().position, game.player.stats.resource, dict(game.skills.cooldowns), game.rng.getstate()) == before
    assert not game.damage_events
    assert not game.events.count('skill_cast')
    assert game.events.count('skill_rejected') == 1


def threat_arena(blocker=Tile.WALL):
    game = Simulation('summoner', seed=17, start='town')
    game.world.kind = 'dungeon'
    game.world.terrain = TileMap(10, 7, 16, tuple(tuple(
        Tile.WALL if x in (0, 9) or y in (0, 6) else blocker if (x, y) == (3, 3) else Tile.FLOOR
        for x in range(10)) for y in range(7)))
    game.world.objects = ({'review:door': WorldObject('review:door', 'door', 'Door', (3, 3), 'closed')}
                          if blocker == Tile.DOOR else {})
    game.world.discovered = {(x, y) for x in range(10) for y in range(7)}
    game.player.x, game.player.y = game.world.terrain.center((3, 1))
    game.enemies = []
    game._command(CastSkill('summon_guard'))
    minion, = game.minions.owned
    minion.actor.x, minion.actor.y = game.world.terrain.center((7, 3))
    enemy = spawn_monster(101, MonsterPlacement('cultist', (3, 4), 0), game.world.terrain)
    game.enemies = [enemy]
    return game, enemy, minion.actor


@pytest.mark.parametrize('blocker', [Tile.WALL, Tile.DOOR])
@pytest.mark.parametrize('fixed_tick', [False, True])
def test_enemy_attacks_visible_minion_when_nearer_player_is_occluded(blocker, fixed_tick):
    game, enemy, minion = threat_arena(blocker)
    terrain = game.world.terrain
    assert enemy.distance(game.player) < enemy.distance(minion) < enemy.reach
    assert not terrain.line_clear(terrain.cell(enemy.x, enemy.y), terrain.cell(game.player.x, game.player.y), game.world.closed_doors)
    assert terrain.line_clear(terrain.cell(enemy.x, enemy.y), terrain.cell(minion.x, minion.y), game.world.closed_doors)
    player_health, minion_health = game.player.hp, minion.hp

    if fixed_tick:
        game.tick()
    else:
        game.ai.update(game, .1)

    assert game.enemy_target(enemy) is minion
    assert minion.hp < minion_health
    assert game.player.hp == player_health
    assert enemy.cooldown > 0
    hit, = (event for event in game.events.views() if event.type == 'minion_damaged')
    assert hit.target_id == minion.id
    assert not game.events.count('player_damaged')


def test_opening_door_reselects_the_nearer_player():
    game, enemy, minion = threat_arena(Tile.DOOR)
    assert game.enemy_target(enemy) is minion
    game.world.objects['review:door'].state = 'open'
    game.world.changed()
    assert game.enemy_target(enemy) is game.player
    health = game.player.hp
    game.ai.update(game, .1)
    assert game.player.hp < health


@pytest.mark.parametrize('minion_state', ['dead', 'hidden', 'absent'])
def test_ineligible_minions_keep_legacy_player_pursuit_fallback(minion_state):
    game, enemy, minion = threat_arena()
    if minion_state == 'dead':
        minion.hp = 0
    elif minion_state == 'hidden':
        minion.x, minion.y = game.player.x, game.player.y
    else:
        game.minions.clear(game)
    health, random_state = game.player.hp, game.rng.getstate()

    assert game.enemy_target(enemy) is game.player
    game.ai.update(game, .1)

    assert game.player.hp == health
    assert game.rng.getstate() == random_state
    assert enemy.cooldown == 0


def test_visible_player_and_minion_tie_break_remains_stable():
    game, enemy, minion = threat_arena(Tile.DOOR)
    game.world.objects['review:door'].state = 'open'
    game.world.changed()
    minion.x, minion.y = game.world.terrain.center((6, 4))
    assert enemy.distance(game.player) == enemy.distance(minion)
    assert game.enemy_target(enemy) is minion
