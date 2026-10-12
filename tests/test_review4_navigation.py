"""Player observations and exploration agree at the discovered-map boundary."""
from dataclasses import asdict

import pytest

from scriptfall.game.combat.effects import StatusEffect
from scriptfall.game.commands import CastSkill, EnterDungeon
from scriptfall.game.dungeon.generation import MonsterPlacement
from scriptfall.game.dungeon.maps import Tile, TileMap, line_cells
from scriptfall.game.dungeon.world import WorldObject
from scriptfall.game.monsters.ai import Brain, GroundEffect
from scriptfall.game.monsters.elite import on_hit
from scriptfall.game.monsters.spawning import spawn_monster
from scriptfall.game.progression import Progression
from scriptfall.game.simulation import Simulation
from scriptfall.game.skills import DamageType
from scriptfall.game.stats import StatModifier
from scriptfall.scripting.api import PlayerAPI, WorldAPI


def edge_arena(kind='crypt_keeper', *, class_id='warrior', known=False):
    game = Simulation(class_id, seed=41, start='town', progression=Progression(6))
    world = game.world
    world.kind = 'dungeon'
    world.terrain = TileMap(18, 8, 16, tuple(tuple(
        Tile.WALL if x in (0, 17) or y in (0, 7) else Tile.FLOOR
        for x in range(18)) for y in range(8)))
    world.objects = {'exit': WorldObject('exit', 'exit', 'Exit', (16, 6), 'locked')}
    world.discovered.clear()
    game.player.x, game.player.y = 25.8, 40
    enemy = spawn_monster(101, MonsterPlacement(kind, (8, 3), 0), world.terrain)
    game.enemies = [enemy]
    game._enemy_id = enemy.id
    world.discover((game.player.x, game.player.y))
    assert world.visible((game.player.x, game.player.y), (enemy.x, enemy.y))
    assert not world.known((enemy.x, enemy.y))
    if known:
        world.discovered.update((x, y) for x in range(18) for y in range(8))
    world.changed()
    return game, enemy


def campaign_frontier():
    """Retain the generated room, open doors and visited route from seed 27009.

    This is the fifth run of the Warrior campaign beginning with seed 27005.
    The earlier rooms' fights are omitted; their visited cells seed discovery.
    The off-center player and oscillating Keeper positions are the failed run's
    exact callback-phase coordinates, with the ordinary 108/33 movement speeds.
    """
    game = Simulation(seed=27005, start='town', progression=Progression(17))
    game._command(EnterDungeon(27009, 4))
    world, terrain = game.world, game.world.terrain
    for index in (0, 2, 3, 5, 7, 8):
        world.objects[f'run1:door:{index}'].state = 'open'
    world.changed()
    world.discovered.clear()
    visited = ((7, 24), (18, 24), (18, 29), (16, 29), (16, 32), (19, 32),
        (19, 30), (16, 30), (16, 28), (20, 28), (20, 30), (45, 30),
        (45, 36), (44, 36), (44, 40), (43, 40), (43, 39), (42, 39),
        (42, 35), (45, 35), (45, 24), (41, 24), (41, 23), (42, 23),
        (42, 18), (38, 18), (38, 21), (51, 21))
    for first, last in zip(visited, visited[1:]):
        for cell in line_cells(first, last):
            world.discover(terrain.center(cell))
    game.player.x, game.player.y = 825.8, 344
    game.player.stats.recalculate((StatModifier('movement_speed', flat=108-game.player.speed),))
    keeper = next(enemy for enemy in game.enemies if enemy.monster_id == 'crypt_keeper'
        and terrain.cell(enemy.x, enemy.y) == (58, 22))
    game.enemies = [keeper]
    keeper.x, keeper.y = 928.3, 360
    game.ai.brains[keeper.id] = Brain((936, 360), state='return')
    assert world.layout.seed == 27009 and game.player.speed == 108 and keeper.speed == 33
    assert world.visible((game.player.x, game.player.y), (keeper.x, keeper.y))
    assert not world.known((keeper.x, keeper.y))
    return game, keeper


def test_real_generated_frontier_can_advance_then_pauses_for_the_discovered_enemy():
    game, keeper = campaign_frontier()
    player, world = PlayerAPI(game.snapshot, game.commands.submit), WorldAPI(game.snapshot)
    origin = player.position
    assert not world.path_to(keeper.x, keeper.y)
    assert not world.is_visible(keeper.x, keeper.y)
    for tick in range(120):
        if tick % 6 == 0:
            player.explore()
        game.tick()
    # Explore must reach the next frontier using ordinary navigation, then
    # still stop when an enemy is actually part of the public observation.
    assert player.position[0] > origin[0] + 6
    assert game.world.known((keeper.x, keeper.y))
    assert not game._exploring and game._destination is None
    assert any(event.type == 'enemy_spotted' and event.target_id == keeper.id
        for event in game.events.views())
    assert not any('destination unreachable' in message for message in game.logs)


@pytest.mark.parametrize('kind', ['crypt_keeper', 'grave_warden'])
def test_enemy_observation_waits_for_known_floor_and_keeps_detached_history(kind):
    game, enemy = edge_arena(kind)
    world = WorldAPI(game.snapshot)
    discovery, random_state = set(game.world.discovered), game.rng.getstate()
    for _ in range(3):
        assert world.nearest_enemy() is None
        assert not world.is_visible(enemy.x, enemy.y)
        assert not world.path_to(enemy.x, enemy.y)
        game.observe()
    assert not game.events.count('enemy_spotted') and not game.events.count('boss_spawned')
    assert game.world.discovered == discovery and game.rng.getstate() == random_state

    game.player.x = 40
    game.world.discover((game.player.x, game.player.y))
    game.observe()
    retained = game.snapshot()
    assert [view.id for view in retained.enemies] == [enemy.id]
    assert world.is_visible(enemy.x, enemy.y) and world.path_to(enemy.x, enemy.y)
    assert game.events.count('enemy_spotted') == 1
    assert game.events.count('boss_spawned') == int(enemy.is_boss)
    game.player.x, game.player.y = 256, 88
    game.world.discover((game.player.x, game.player.y))
    game.observe()
    assert not world.enemies()  # A known tile does not promise current sight.
    assert retained.enemies[0].position == (enemy.x, enemy.y)
    assert game.events.count('enemy_spotted') == 1
    assert any(event.type == 'enemy_spotted' and event.target_id == enemy.id
        for event in game.snapshot().events)


@pytest.mark.parametrize('closed', [False, True])
def test_known_floor_does_not_override_physical_door_visibility_or_ai(closed):
    game, enemy = edge_arena(known=True)
    door = WorldObject('door', 'door', 'Door', (4, 2), 'closed' if closed else 'open')
    game.world.objects['door'] = door
    enemy.x, enemy.y = 136, 40
    game.world.changed()
    before = (enemy.x, enemy.y)
    game.ai.update(game, 1/60)
    assert bool(game.snapshot().enemies) is not closed
    assert WorldAPI(game.snapshot).is_visible(enemy.x, enemy.y) is not closed
    assert ((enemy.x, enemy.y) != before) is not closed


def test_unknown_floor_does_not_disable_enemy_perception():
    game, enemy = edge_arena()
    before = (enemy.x, enemy.y)
    game.ai.update(game, 1/60)
    assert (enemy.x, enemy.y) != before
    assert game.ai.brains[enemy.id].state == 'chase'
    assert not game.snapshot().enemies


@pytest.mark.parametrize('kind', ['blast', 'slam', 'hex', 'cleave'])
def test_warning_positions_use_player_observation_independently_of_the_source(kind):
    monster = {'blast': 'ash_tyrant', 'slam': 'ossuary_brute',
        'hex': 'crypt_keeper', 'cleave': 'grave_warden'}[kind]
    game, enemy = edge_arena(monster)
    brain = Brain((enemy.x, enemy.y))
    game.ai.brains[enemy.id] = brain

    def aim(position):
        if kind == 'blast':
            brain.blast_position, brain.blast_remaining = position, .5
        elif kind == 'slam':
            brain.special_position, brain.special_remaining = position, .5
        elif kind == 'hex':
            game.ai.ground_effects[enemy.id] = GroundEffect(enemy, position, 'HEX WARNING')
        else:
            brain.phase_strike_position, brain.phase_strike_remaining = position, .5

    aim((enemy.x, enemy.y))
    assert game.snapshot().hazards == ()
    aim((game.player.x, game.player.y))
    # A real danger on known floor remains visible even with a hidden caster.
    hazards = game.snapshot().hazards
    assert len(hazards) == 1 and hazards[0].position == (game.player.x, game.player.y)
    assert game.snapshot().hazards == hazards


@pytest.mark.parametrize('ability', ['phase_2', 'ground_blast', 'summon'])
def test_boss_abilities_keep_physical_authority_but_redact_unknown_sources(ability):
    games = []
    for known in (False, True):
        kind = 'ash_tyrant' if ability == 'ground_blast' else 'grave_warden'
        game, enemy = edge_arena(kind, known=known)
        brain = Brain((enemy.x, enemy.y), ground_timer=0)
        game.ai.brains[enemy.id] = brain
        if ability == 'phase_2':
            enemy.hp = enemy.max_hp/2
        elif ability == 'summon':
            brain.phase, brain.phase_strike_timer, brain.summon_timer = 2, 100, 0
        game.ai.update(game, 1/60)
        events = [event for event in game.events.views() if event.type == 'boss_ability']
        assert [event.data['ability'] for event in events] == ([ability] if known else [])
        if not known:
            assert not any(enemy.name in message for message in game.logs)
        games.append((game, brain))
    hidden, seen = games
    assert asdict(hidden[1]) == asdict(seen[1])
    assert hidden[0].rng.getstate() == seen[0].rng.getstate()
    assert len(hidden[0].enemies) == len(seen[0].enemies)


def test_counter_damage_and_rewards_keep_rng_but_redact_unknown_enemy_identity():
    results = []
    for known in (False, True):
        game, enemy = edge_arena('grave_warden', class_id='martial_artist', known=known)
        enemy.hp = 1
        game.player.effects.append(StatusEffect('counter_ready', 2, 0, 2, 1))
        incoming = game.enemy_damage(enemy, DamageType.PHYSICAL)
        assert incoming.amount > 0 and enemy.hp == 0
        events = game.events.views()
        damaged = next(event for event in events if event.type == 'player_damaged')
        counter = next(event for event in events if event.type == 'counter_triggered')
        assert damaged.source_id == (enemy.id if known else None)
        assert counter.target_id == (enemy.id if known else None)
        assert game.events.count('enemy_died') == game.events.count('boss_killed') == int(known)
        xp = next(event for event in events if event.type == 'xp_gained')
        assert xp.data['source'] == (enemy.name if known else 'Unseen enemy')
        if not known:
            assert not any(enemy.name in message or f'#{enemy.id}' in message for message in game.logs)
        results.append((incoming, game.player.hp, game.progression.level, game.progression.xp,
            game.rng.getstate(), game.items.rng.getstate(), tuple(game.items.ground)))
    assert results[0] == results[1]


@pytest.mark.parametrize('response', ['evade', 'death'])
def test_incoming_damage_feedback_does_not_identify_an_unknown_source(response):
    game, enemy = edge_arena()
    if response == 'evade':
        game.evade.consume()
        event = game.enemy_damage(enemy, DamageType.PHYSICAL)
        assert event.dodged
        public = next(event for event in game.events.views() if event.type == 'evade_dodged')
    else:
        game.player.hp = .01
        event = game.enemy_damage(enemy, DamageType.PHYSICAL)
        assert game.player.hp == 0 and event.amount > 0
        public = next(event for event in game.events.views() if event.type == 'player_died')
    assert public.source_id is None


def test_owned_minion_keeps_health_but_unknown_position_and_damage_source_are_private():
    game, enemy = edge_arena(class_id='summoner')
    game._command(CastSkill('summon_guard'))
    minion = game.minions.owned[0]
    minion.actor.x, minion.actor.y = enemy.x, enemy.y
    minion.target_id = enemy.id
    before = minion.actor.hp
    game.enemy_damage(enemy, DamageType.PHYSICAL, target=minion.actor)
    assert minion.actor.hp < before
    view = game.snapshot().minions[0]
    assert view.hp == minion.actor.hp and view.position is None and view.target_id is None
    assert not game.events.count('minion_damaged')


def test_effect_views_redact_unknown_sources_without_changing_status_ownership():
    game, enemy = edge_arena()
    enemy.elite_modifiers = ('frozen',)
    damage = game.enemy_damage(enemy, DamageType.PHYSICAL)
    on_hit(game, enemy, damage)
    effect = next(effect for effect in game.player.effects if effect.id == 'elite_frozen')
    assert effect.source == enemy.id
    hidden = game.snapshot().player.effects
    assert hidden[0].source == 'unseen'
    game.player.x = 40
    game.world.discover((game.player.x, game.player.y))
    assert game.snapshot().player.effects[0].source == enemy.id
    assert effect.source == enemy.id and hidden[0].source == 'unseen'


def test_training_without_terrain_keeps_enemy_observations():
    game = Simulation()
    assert game.world.terrain is None
    assert len(game.snapshot().enemies) == len(game.enemies)
    game.observe()
    assert game.events.count('enemy_spotted') == len(game.enemies)
