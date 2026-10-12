"""Fresh Boss aims require perception; committed warnings retain their deadline."""
import pytest

from scriptfall.game.commands import CastSkill, Interact
from scriptfall.game.dungeon.generation import MonsterPlacement
from scriptfall.game.dungeon.maps import Tile, TileMap
from scriptfall.game.dungeon.world import WorldObject
from scriptfall.game.monsters.ai import Brain
from scriptfall.game.monsters.spawning import spawn_monster
from scriptfall.game.progression import Progression
from scriptfall.game.simulation import STEP, Simulation
from scriptfall.scripting.api import PlayerAPI, WorldAPI


DIFFICULTIES = [(1, 1, 0), (51, 10, 0), (66, 7, 15)]


def tyrant_arena(level=1, tier=1, challenge=0, *, class_id='mage', timer=.025):
    """A known open hall isolates real ticks and commands from room placement.

    Source scaling is a fixture, not earned Tier-10 or Trial-15 progression.
    Normal Boss movement, attack, perception and cooldown rules remain enabled.
    """
    game = Simulation(class_id, seed=5, start='town', progression=Progression(6))
    game.world.kind = 'dungeon'
    game.world.terrain = TileMap(40, 7, 16, tuple(tuple(
        Tile.WALL if x in (0, 39) or y in (0, 6) else Tile.FLOOR
        for x in range(40)) for y in range(7)))
    game.world.objects = {}
    game.world.discovered = {(x, y) for x in range(40) for y in range(7)}
    game.width, game.height = 640, 112
    game.player.x, game.player.y = 120, 56
    boss = spawn_monster(101, MonsterPlacement('ash_tyrant', (1, 3), 0,
                         level=level, tier=tier, challenge=challenge), game.world.terrain)
    game.enemies = [boss]
    brain = Brain((boss.x, boss.y), ground_timer=timer)
    game.ai.brains[boss.id] = brain
    return game, boss, brain


def blasts(game):
    return tuple(event for event in game.events.views()
                 if event.type == 'boss_ability' and event.data['ability'] == 'ground_blast')


@pytest.mark.parametrize('level,tier,challenge', DIFFICULTIES)
@pytest.mark.parametrize('escape', ['teleport', 'evade'])
def test_fresh_blast_waits_for_perception_after_public_escape_and_reentry(level, tier, challenge, escape):
    game, boss, brain = tyrant_arena(level, tier, challenge, timer=3)
    player = PlayerAPI(game.snapshot, game.commands.submit)
    world = WorldAPI(game.snapshot, game.commands.submit)
    # Let the real initial three-second acquisition clock run. Escape one tick
    # before its deadline, after ordinary pursuit and fire shots have engaged.
    for _ in range(179):
        game.tick()
    assert brain.state == 'attack' and brain.blast_position is None
    assert 0 < brain.ground_timer <= STEP + 1e-9
    before_x, health, random_state = boss.x, game.player.hp, game.rng.getstate()

    if escape == 'teleport':
        player.cast('teleport', position=(200, 56))
    else:
        player.evade('east')
    game.tick()

    assert boss.detection_range < boss.distance(game.player) < 240
    assert not game.world.visible((boss.x, boss.y), player.position)
    assert brain.blast_position is None, 'a fresh aim must not acquire an unperceived player'
    assert not blasts(game) and world.hazards() == ()
    assert brain.ground_timer <= 1e-9
    assert boss.x > before_x and brain.state == 'chase'  # Existing pursuit is preserved.
    assert (game.player.hp, game.rng.getstate()) == (health, random_state)

    player.move('west')
    for _ in range(60):
        game.tick()
        if brain.blast_position is not None:
            break
    assert brain.blast_position == player.position
    assert boss.distance(game.player) <= boss.detection_range
    assert brain.blast_remaining == 1
    assert brain.ground_timer == 5
    warning, = world.hazards()
    assert warning.position == player.position and warning.remaining == 1
    assert len(blasts(game)) == 1
    assert not any(event.type.endswith('rejected') for event in game.events.views())
    assert (game.player.hp, game.rng.getstate()) == (health, random_state)


@pytest.mark.parametrize('distance,acquired', [(111.99, True), (112, True),
                                             (112.01, False), (239.99, False)])
def test_fresh_blast_detection_boundary_is_inclusive_after_engagement(distance, acquired):
    game, boss, brain = tyrant_arena()
    game.tick()
    game.player.x, game.player.y = boss.x + distance, boss.y
    position = game.player.x, game.player.y
    random_state = game.rng.getstate()

    game.tick()

    assert (brain.blast_position == position) is acquired
    assert bool(blasts(game)) is acquired
    assert game.rng.getstate() == random_state


@pytest.mark.parametrize('blocker', ['wall', 'closed_door'])
def test_fresh_blast_requires_clear_geometry_and_open_door_restores_acquisition(blocker):
    game, boss, brain = tyrant_arena()
    game.tick()
    game.player.x, game.player.y = 72, 56
    if blocker == 'closed_door':
        game.world.objects['review:door'] = WorldObject('review:door', 'door', 'Door', (3, 3), 'closed')
    else:
        terrain = game.world.terrain
        game.world.terrain = TileMap(terrain.width, terrain.height, terrain.tile_size,
            tuple(tuple(Tile.WALL if x == 3 else tile for x, tile in enumerate(row))
                  for row in terrain.tiles))
    game.world.changed()
    health, random_state = game.player.hp, game.rng.getstate()

    game.tick()

    assert boss.distance(game.player) < boss.detection_range
    assert brain.blast_position is None and not blasts(game)
    assert (game.player.hp, game.rng.getstate()) == (health, random_state)
    if blocker == 'closed_door':
        # The actual interaction, followed by the same tick's AI acquisition.
        game.commands.submit(Interact('review:door'))
        game.tick()
        assert game.world.objects['review:door'].state == 'open'
        assert brain.blast_position == (72, 56) and brain.blast_remaining == 1
        assert len(blasts(game)) == 1


@pytest.mark.parametrize('level,tier,challenge', DIFFICULTIES)
def test_existing_blast_resolves_on_original_deadline_after_escape(level, tier, challenge):
    game, boss, brain = tyrant_arena(level, tier, challenge, timer=0)
    game.tick()
    player = PlayerAPI(game.snapshot, game.commands.submit)
    warning, = WorldAPI(game.snapshot).hazards()
    assert warning.position == (120, 56)
    player.cast('teleport', position=(200, 56))
    game.tick()
    health, random_state = game.player.hp, game.rng.getstate()
    for _ in range(58):
        game.tick()
    assert boss.detection_range < boss.distance(game.player) < 240
    assert brain.blast_position == warning.position
    assert brain.blast_remaining == pytest.approx(STEP)

    game.tick()

    assert brain.blast_position is None and brain.ground_timer == 5
    assert warning.remaining == 1  # Detached observation retains the original fact.
    assert len(blasts(game)) == 1
    assert (game.player.hp, game.rng.getstate()) == (health, random_state)


def test_visible_minion_does_not_authorize_new_owner_targeted_blast_outside_detection():
    game, boss, brain = tyrant_arena(class_id='summoner')
    game.commands.submit(CastSkill('summon_guard'))
    game.tick()
    minion, = game.minions.owned
    minion.actor.x, minion.actor.y = 48, 56
    PlayerAPI(game.snapshot, game.commands.submit).evade('east')

    game.tick()

    assert boss.distance(minion.actor) < boss.detection_range < boss.distance(game.player)
    assert game.enemy_target(boss) is minion.actor
    assert brain.blast_position is None and not blasts(game)


def test_unengaged_distant_tyrant_stays_idle_without_starting_its_acquisition_clock():
    game, boss, brain = tyrant_arena(timer=3)
    game.player.x = boss.x + 160
    origin, random_state = (boss.x, boss.y), game.rng.getstate()

    game.tick()

    assert brain.state == 'idle' and brain.ground_timer == 3
    assert (boss.x, boss.y) == origin
    assert brain.blast_position is None and not blasts(game)
    assert game.rng.getstate() == random_state
