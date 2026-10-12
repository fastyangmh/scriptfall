"""Fourth gameplay review: committed Warden clocks outlive perception."""
import pytest

from scriptfall.game.commands import CastSkill
from scriptfall.game.dungeon.generation import MonsterPlacement
from scriptfall.game.dungeon.maps import Tile, TileMap
from scriptfall.game.dungeon.world import WorldObject
from scriptfall.game.monsters.ai import Brain
from scriptfall.game.monsters.spawning import spawn_monster
from scriptfall.game.progression import Progression
from scriptfall.game.simulation import Simulation
from scriptfall.scripting.api import PlayerAPI


def warden_arena(stage='cleave', *, level=3, tier=1, challenge=0, class_id='mage'):
    game = Simulation(class_id, seed=41, start='town', progression=Progression(6))
    game.world.kind = 'dungeon'
    game.world.terrain = TileMap(32, 8, 16, tuple(tuple(
        Tile.WALL if x in (0, 31) or y in (0, 7) else Tile.FLOOR
        for x in range(32)) for y in range(8)))
    game.world.discovered = {(x, y) for x in range(32) for y in range(8)}
    game.world.objects = {'exit': WorldObject('exit', 'exit', 'Exit', (30, 6), 'locked')}
    boss = spawn_monster(101, MonsterPlacement('grave_warden', (4, 3), 0,
        level=level, tier=tier, challenge=challenge), game.world.terrain)
    game._enemy_id = boss.id
    game.enemies = [boss]
    game.player.x, game.player.y = boss.x + 36, boss.y
    # Enter the real half-health transition before ordinary AI changes idle to
    # chase/attack. Suppress basic attacks only; phase and summon clocks are real.
    boss.hp = boss.max_hp / 2
    boss.cooldown = 100
    brain = Brain((boss.x, boss.y))
    game.ai.brains[boss.id] = brain
    game.tick()
    assert brain.phase == 2 and brain.phase_remaining == 1.2
    if stage == 'cleave':
        for _ in range(73):
            game.tick()
        assert brain.phase_strike_position == (boss.x, boss.y)
        assert brain.phase_strike_remaining == 1.2
    assert brain.state == 'idle'
    return game, boss, brain, PlayerAPI(game.snapshot, game.commands.submit)


def escape(game, boss, api):
    api.cast('teleport', position=(game.player.x + 80, game.player.y))
    game.tick()
    assert boss.distance(game.player) > boss.detection_range
    assert not any(event.type.endswith('rejected') for event in game.events.views())


@pytest.mark.parametrize('stage', ['transition', 'cleave'])
@pytest.mark.parametrize('level,tier,challenge', [(3, 1, 0), (51, 10, 0), (66, 7, 15)])
def test_committed_warden_phase_expires_after_public_escape(stage, level, tier, challenge):
    game, boss, brain, api = warden_arena(stage, level=level, tier=tier, challenge=challenge)
    origin, summon_timer = (boss.x, boss.y), brain.summon_timer
    health, random_state = game.player.hp, game.rng.getstate()
    escape(game, boss, api)
    for _ in range(70):
        game.tick()
    remaining = brain.phase_remaining if stage == 'transition' else brain.phase_strike_remaining
    assert remaining == pytest.approx(1 / 60)

    game.tick()

    assert brain.phase_remaining <= 1e-9
    assert brain.phase_strike_position is None
    assert game.ai.hazards(game) == ()
    assert (game.player.hp, game.rng.getstate()) == (health, random_state)
    assert (boss.x, boss.y) == origin
    assert brain.summon_timer == summon_timer and brain.summons == 0
    # Completing a commitment grants no perception, pursuit or fresh ability.
    for _ in range(90):
        game.tick()
    assert brain.state == 'idle' and (boss.x, boss.y) == origin
    assert brain.phase_strike_position is None and brain.summons == 0
    assert brain.summon_timer == summon_timer
    assert (game.player.hp, game.rng.getstate()) == (health, random_state)


def test_leaving_and_returning_to_cleave_keeps_original_deadline():
    game, boss, brain, api = warden_arena()
    health = game.player.hp
    origin = (boss.x, boss.y)
    escape(game, boss, api)
    for _ in range(29):
        game.tick()
    api.evade((-1, 0))
    game.tick()
    for _ in range(12):
        game.tick()
    api.evade((-1, 0))
    game.tick()
    assert boss.distance(game.player) == pytest.approx(36)
    assert brain.phase_strike_position == origin
    for _ in range(27):
        game.tick()
    assert not game.evade.active and game.player.hp == health
    assert brain.phase_strike_remaining == pytest.approx(1 / 60)

    game.tick()

    assert game.player.hp < health
    assert brain.phase_strike_position is None and brain.phase_strike_timer == 6
    assert game.events.count('player_damaged') == 1
    assert not any(event.type.endswith('rejected') for event in game.events.views())


@pytest.mark.parametrize('stage', ['transition', 'cleave'])
def test_boss_death_after_escape_cancels_commitment_and_keeps_one_reward(stage):
    game, boss, brain, api = warden_arena(stage)
    escape(game, boss, api)
    api.evade((-1, 0))
    game.tick()
    boss.hp = 1
    api.cast('fireball', target=boss.id)
    game.tick()
    assert boss.hp == 0
    health, xp, loot = game.player.hp, game.progression.xp, tuple(game.items.ground)
    for _ in range(90):
        game.tick()
    assert brain.phase_strike_position is None and brain.phase_remaining == 0
    assert game.ai.hazards(game) == ()
    assert (game.player.hp, game.progression.xp, tuple(game.items.ground)) == (health, xp, loot)
    assert game.events.count('boss_killed') == game.events.count('enemy_died') == 1
    assert brain.summons == 0


@pytest.mark.parametrize('door_state,hit', [('closed', False), ('open', True)])
def test_committed_cleave_retains_current_door_geometry(door_state, hit):
    game, boss, brain, _ = warden_arena()
    # Resolve the real warning with a changed geometry fixture; a commitment
    # cannot turn a blocked circle-to-target ray into damage.
    game.world.objects['door'] = WorldObject('door', 'door', 'Door', (5, 3), door_state)
    game.world.changed()
    health = game.player.hp
    for _ in range(72):
        game.tick()
    assert brain.phase_strike_position is None
    assert (game.player.hp < health) is hit
    assert game.events.count('player_damaged') == int(hit)


def test_committed_cleave_keeps_owned_minion_target_and_single_hit():
    game, boss, brain, _ = warden_arena(class_id='summoner')
    game._command(CastSkill('summon_guard'))
    minion, = game.minions.owned
    minion.actor.x, minion.actor.y = boss.x, boss.y + 32
    minion.actor.cooldown = 100
    game.player.x, game.player.y = boss.x + 160, boss.y
    health, minion_health = game.player.hp, minion.actor.hp
    # Observe real AI without minion follow movement moving this target fixture.
    for _ in range(72):
        game.ai.update(game, 1 / 60)
    assert brain.phase_strike_position is None
    assert minion.actor.hp < minion_health and game.player.hp == health
    hit, = game.damage_events
    assert hit.source_id == boss.id and hit.target_id == minion.actor.id
    assert not game.events.count('minion_damaged')  # The distant owner has no sight.
    assert not game.events.count('player_damaged')


def test_cleave_counter_kill_cancels_future_abilities_and_rewards_once():
    game, boss, brain, api = warden_arena(class_id='martial_artist')
    for _ in range(30):
        game.tick()
    api.cast('counter')
    game.tick()
    boss.hp = 1
    for _ in range(41):
        game.tick()
    assert boss.hp == 0 and game.events.count('counter_triggered') == 1
    health, xp, loot = game.player.hp, game.progression.xp, tuple(game.items.ground)
    for _ in range(90):
        game.tick()
    assert (game.player.hp, game.progression.xp, tuple(game.items.ground)) == (health, xp, loot)
    assert game.events.count('player_damaged') == 1
    assert game.events.count('boss_killed') == game.events.count('enemy_died') == 1
    assert brain.phase_strike_position is None and brain.summons == 0


def test_distant_unengaged_half_health_boss_does_not_start_a_phase():
    game, boss, brain, _ = warden_arena('transition')
    # A separate fresh brain has no commitment and remains behind detection.
    brain = game.ai.brains[boss.id] = Brain((boss.x, boss.y))
    boss.effects.clear()
    game.player.x = boss.x + 160
    before = len(game.events.views()), game.rng.getstate(), brain.summon_timer
    for _ in range(90):
        game.tick()
    assert brain.phase == 1 and brain.phase_remaining == 0
    assert brain.phase_strike_position is None and brain.state == 'idle'
    assert (len(game.events.views()), game.rng.getstate(), brain.summon_timer) == before
