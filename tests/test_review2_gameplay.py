"""Second gameplay review: resolve ordinary attacks against current geometry."""
import pytest

from scriptfall.game.commands import CastSkill
from scriptfall.game.combat.effects import StatusEffect
from scriptfall.game.dungeon.generation import MonsterPlacement
from scriptfall.game.dungeon.maps import Tile, TileMap
from scriptfall.game.dungeon.world import WorldObject
from scriptfall.game.monsters.ai import Brain
from scriptfall.game.monsters.spawning import spawn_monster
from scriptfall.game.progression import Progression
from scriptfall.game.simulation import Simulation
from scriptfall.scripting.api import PlayerAPI, WorldAPI


def reposition_arena(monster_id='cultist', blocker=Tile.WALL, class_id='warrior'):
    game = Simulation(class_id, start='town')
    game.world.kind = 'dungeon'
    game.world.terrain = TileMap(8, 7, 16, tuple(tuple(
        Tile.WALL if x in (0, 7) or y in (0, 6) else blocker if (x, y) == (4, 4) else Tile.FLOOR
        for x in range(8)) for y in range(7)))
    game.world.objects = ({'door': WorldObject('door', 'door', 'Door', (4, 4), 'closed')}
                          if blocker == Tile.DOOR else {})
    game.world.discovered = {(x, y) for x in range(8) for y in range(7)}
    game.player.x, game.player.y = game.world.terrain.center((5, 1))
    enemy = spawn_monster(101, MonsterPlacement(monster_id, (3, 3), 0), game.world.terrain)
    # A legal position reached between tile centers by continuous movement.
    enemy.x, enemy.y = 60.5, 62.7
    game.enemies = [enemy]
    game.ai.brains[enemy.id] = Brain((enemy.x, enemy.y), ground_timer=100, reposition_timer=100)
    assert game.world.terrain.can_stand(enemy.x, enemy.y, game.world.closed_doors)
    return game, enemy


@pytest.mark.parametrize('monster_id', ['cultist', 'skeleton_archer', 'pyromancer', 'ash_tyrant'])
@pytest.mark.parametrize('blocker', [Tile.WALL, Tile.DOOR])
def test_ranged_retreat_cannot_attack_through_newly_blocked_geometry(monster_id, blocker):
    game, enemy = reposition_arena(monster_id, blocker)
    world = WorldAPI(game.snapshot)
    assert world.nearest_enemy().id == enemy.id
    health, random_state = game.player.hp, game.rng.getstate()

    game.ai.update(game, .1)

    assert game.world.terrain.cell(enemy.x, enemy.y) == (3, 4)
    assert game.ai.brains[enemy.id].state == 'reposition'
    assert world.nearest_enemy() is None
    assert game.player.hp == health
    assert game.rng.getstate() == random_state
    assert enemy.cooldown == 0
    assert not game.events.count('player_damaged')


@pytest.mark.parametrize('monster_id', ['cultist', 'skeleton_archer', 'pyromancer', 'ash_tyrant'])
def test_opening_door_allows_attack_from_current_position_without_extra_delay(monster_id):
    game, enemy = reposition_arena(monster_id, Tile.DOOR)
    game.ai.update(game, .1)
    health = game.player.hp
    game.world.objects['door'].state = 'open'
    game.world.changed()

    game.ai.update(game, .1)

    assert game.player.hp < health
    assert enemy.cooldown > 0
    hit, = (event for event in game.events.views() if event.type == 'player_damaged')
    assert hit.source_id == enemy.id


def test_rejected_post_move_attack_preserves_counter_and_elite_hit_effects():
    game, enemy = reposition_arena(class_id='martial_artist')
    enemy.elite_modifiers = ('frozen', 'fire_enchanted')
    counter = StatusEffect('counter_ready', 1, game.player.id, 1, 1)
    game.player.effects.append(counter)
    health, random_state = game.player.hp, game.rng.getstate()

    game.ai.update(game, .1)

    assert game.player.effects == [counter]
    assert game.player.hp == health
    assert game.rng.getstate() == random_state
    assert enemy.cooldown == 0
    assert not game.events.count('counter_triggered')


def test_normal_fixed_tick_revalidates_attack_after_continuous_movement():
    game, enemy = reposition_arena()
    game.player.x = 86
    enemy.x, enemy.y = 60.5, 63.8
    assert game.world.terrain.can_stand(enemy.x, enemy.y, game.world.closed_doors)
    assert game._visible_enemies() == [enemy]
    health, random_state = game.player.hp, game.rng.getstate()

    game.tick()

    assert game.world.terrain.cell(enemy.x, enemy.y) == (3, 4)
    assert game._visible_enemies() == []
    assert game.player.hp == health
    assert game.rng.getstate() == random_state
    assert enemy.cooldown == 0


def test_shared_ordinary_attack_boundary_checks_minion_target_geometry():
    game, enemy = reposition_arena(class_id='summoner')
    game._command(CastSkill('summon_guard'))
    minion, = game.minions.owned
    target = minion.actor
    target.x, target.y = game.player.x, game.player.y
    enemy.x, enemy.y = game.world.terrain.center((3, 4))
    health, random_state = target.hp, game.rng.getstate()

    game._enemy_attack(enemy, target)

    assert target.hp == health
    assert game.rng.getstate() == random_state
    assert enemy.cooldown == 0
    assert not game.events.count('minion_damaged')


@pytest.mark.parametrize('dead_actor', ['source', 'target'])
def test_shared_ordinary_attack_boundary_rejects_dead_combatants(dead_actor):
    game, enemy = reposition_arena(blocker=Tile.FLOOR)
    if dead_actor == 'source':
        enemy.hp = 0
    else:
        game.player.hp = 0
    before = game.player.hp, enemy.hp, game.rng.getstate()

    game._enemy_attack(enemy, game.player)

    assert (game.player.hp, enemy.hp, game.rng.getstate()) == before
    assert enemy.cooldown == 0
    assert not game.events.count('player_damaged')


def blast_escape_arena(level=1, tier=1, challenge=0):
    game = Simulation('mage', start='town', progression=Progression(6))
    game.world.kind = 'dungeon'
    game.world.terrain = TileMap(32, 7, 16, tuple(tuple(
        Tile.WALL if x in (0, 31) or y in (0, 6) else Tile.FLOOR
        for x in range(32)) for y in range(7)))
    game.world.objects = {}
    game.world.discovered = {(x, y) for x in range(32) for y in range(7)}
    game.player.x, game.player.y = 120, 56
    boss = spawn_monster(101, MonsterPlacement('ash_tyrant', (1, 3), 0,
                         level=level, tier=tier, challenge=challenge), game.world.terrain)
    boss.cooldown = 100  # Isolate the normal committed warning from basic attacks.
    game.enemies = [boss]
    brain = Brain((boss.x, boss.y), ground_timer=0, reposition_timer=100)
    game.ai.brains[boss.id] = brain
    game.ai.update(game, .1)
    assert brain.blast_position == (120, 56)
    assert brain.blast_remaining == 1
    return game, boss, brain


@pytest.mark.parametrize('level,tier,challenge', [(1, 1, 0), (51, 10, 0), (66, 7, 15)])
def test_committed_blast_clock_continues_after_public_mobility_leaves_leash(level, tier, challenge):
    game, boss, brain = blast_escape_arena(level, tier, challenge)
    api = PlayerAPI(game.snapshot, game.commands.submit)
    api.cast('teleport', position=(200, 56))
    api.evade((1, 0))
    for _ in range(13):
        game.tick()
    api.evade((1, 0))
    game.tick()
    assert (game.player.x, game.player.y) == (280, 56)
    assert boss.distance(game.player) > 240
    health, random_state = game.player.hp, game.rng.getstate()

    for _ in range(45):
        game.tick()
    assert brain.blast_position == (120, 56)
    assert brain.blast_remaining == pytest.approx(1 / 60)
    game.tick()

    assert not any(event.type.endswith('rejected') for event in game.events.views())
    assert brain.blast_position is None
    assert game.player.hp == health
    assert game.rng.getstate() == random_state
    assert game.ai.hazards(game) == ()
    # Resolving a committed aim cannot acquire another attack against a distant
    # player. New warnings retain their existing perception and recovery gates.
    for _ in range(360):
        game.tick()
    assert brain.blast_position is None
    assert game.events.count('boss_ability') == 1
