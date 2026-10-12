"""World command validation must finish before interactions mutate the run."""
import pytest

from scriptfall.game.commands import ChooseDungeonEvent, EnterDungeon, ExitDungeon, Interact, ReturnToTown
from scriptfall.game.dungeon.maps import Tile, TileMap
from scriptfall.game.dungeon.world import INTERACTION_RANGE, WorldObject
from scriptfall.game.simulation import Simulation


def interaction_game(kind):
    game = Simulation(start='town', seed=123)
    game.enemies.clear()
    game.world.kind = 'town' if kind == 'entrance' else 'dungeon'
    game.world.terrain = TileMap(12, 5, 16, tuple(tuple(
        Tile.FLOOR if 0 < x < 11 and 0 < y < 4 else Tile.WALL
        for x in range(12)) for y in range(5)))
    state = 'active' if kind in ('entrance', 'exit') else 'closed' if kind == 'door' else 'unused'
    obj = WorldObject('target', kind, kind.title(), (6, 2), state)
    game.world.objects = {obj.id: obj}
    game.world.discovered = {(x, y) for x in range(12) for y in range(5)}
    game.player.x, game.player.y = game.world.terrain.center(obj.cell)
    game.world.changed()
    return game, obj


@pytest.mark.parametrize('kind,event_type', [
    ('entrance', 'dungeon_entered'), ('exit', 'dungeon_completed'),
    ('door', 'door_opened'), ('chest', 'chest_opened'),
])
@pytest.mark.parametrize('offset,accepted', [(0, True), (0.001, False)])
def test_interaction_range_is_inclusive_before_any_object_mutation(kind, event_type, offset, accepted):
    game, obj = interaction_game(kind)
    game.player.x -= INTERACTION_RANGE + offset
    command = EnterDungeon() if kind == 'entrance' else ExitDungeon() if kind == 'exit' else Interact(obj.id)
    initial = (obj.state, game.world.kind, game.world.run, game.rng.getstate(), game.items.rng.getstate())

    game.world_actions.execute(command)

    assert game.events.count(event_type) == int(accepted)
    if not accepted:
        assert (obj.state, game.world.kind, game.world.run, game.rng.getstate(), game.items.rng.getstate()) == initial
        assert not game.items.ground
        assert game.logs[-1] == f'[World] {type(command).__name__} rejected: object out of interaction range'


@pytest.mark.parametrize('blocker', ['wall', 'door'])
def test_closed_target_door_does_not_bypass_other_geometry(blocker):
    game, obj = interaction_game('door')
    middle = Tile.WALL if blocker == 'wall' else Tile.DOOR
    game.world.terrain = TileMap(6, 3, 8, (
        (Tile.WALL,) * 6,
        (Tile.WALL, Tile.FLOOR, Tile.FLOOR, middle, Tile.DOOR, Tile.WALL),
        (Tile.WALL,) * 6,
    ))
    obj.cell = (4, 1)
    if blocker == 'door':
        game.world.objects['blocker'] = WorldObject('blocker', 'door', 'Blocking Door', (3, 1), 'closed')
    game.player.x, game.player.y = game.world.terrain.center((2, 1))
    game.world.changed()

    game.world_actions.execute(Interact(obj.id))

    assert obj.state == 'closed' and game.events.count('door_opened') == 0
    assert game.logs[-1] == '[World] Interact rejected: interaction blocked by geometry'
    if blocker == 'door':
        game.world.objects['blocker'].state = 'open'
        game.world.changed()
        game.world_actions.execute(Interact(obj.id))
        assert obj.state == 'open' and game.events.count('door_opened') == 1


@pytest.mark.parametrize('command,reason', [
    (EnterDungeon(seed='bad', tier=7, theme='unknown', challenge=-1), 'invalid challenge level'),
    (EnterDungeon(seed='bad', tier=7, theme='unknown'), 'dungeon seed must be an integer'),
    (EnterDungeon(tier=7, theme='unknown'), 'dungeon tier is unknown or locked'),
    (EnterDungeon(theme='unknown'), 'dungeon theme is unknown or locked'),
])
def test_entry_validation_precedence_keeps_the_run_and_random_streams_untouched(command, reason):
    game = Simulation(start='town', seed=123)
    game.player.x, game.player.y = 40, 40  # Invalid parameters are rejected before the range check.
    original = (game.world.terrain, game.world.run, game.world.revision,
                game.rng.getstate(), game.items.rng.getstate(), game.items.gold_seed)
    game.evade.consume()
    recharge = (game.evade.charges, game.evade.recharge)

    game.world_actions.execute(command)

    assert game.logs[-1] == f'[World] EnterDungeon rejected: {reason}'
    assert game.world.kind == 'town' and game.world.layout is None
    assert (game.world.terrain, game.world.run, game.world.revision,
            game.rng.getstate(), game.items.rng.getstate(), game.items.gold_seed) == original
    assert not game.evade.active and (game.evade.charges, game.evade.recharge) == recharge
    assert game.events.count('dungeon_entered') == 0


@pytest.mark.parametrize('kind', ['entrance', 'exit'])
def test_event_choice_on_a_portal_is_rejected_without_starting_or_completing_a_run(kind):
    game, obj = interaction_game(kind)
    game.evade.consume()
    recharge = (game.evade.charges, game.evade.recharge)

    game.world_actions.execute(ChooseDungeonEvent(obj.id, 'accept'))

    assert game.logs[-1] == '[World] ChooseDungeonEvent rejected: not a dungeon event'
    assert game.world.kind == ('town' if kind == 'entrance' else 'dungeon')
    assert game.world.run == game.world.completed_runs == 0
    assert game.events.count('dungeon_entered') == game.events.count('dungeon_completed') == 0
    assert not game.evade.active and (game.evade.charges, game.evade.recharge) == recharge


@pytest.mark.parametrize('failure,window_remains,reason', [
    ('undiscovered', False, 'unknown or undiscovered object'),
    ('unknown', True, 'unknown or undiscovered object'),
    ('dead', True, 'player is dead'),
])
def test_portal_rejection_only_clears_evade_after_resolving_the_object(failure, window_remains, reason):
    game, obj = interaction_game('entrance')
    if failure == 'undiscovered':
        game.world.discovered.remove(obj.cell)
    elif failure == 'unknown':
        game.world.objects.clear()
    else:
        game.player.hp = 0
    game.evade.consume()
    recharge = (game.evade.charges, game.evade.recharge)

    game.world_actions.execute(Interact(obj.id))

    assert game.logs[-1] == f'[World] Interact rejected: {reason}'
    assert game.world.kind == 'town' and game.world.run == 0
    assert game.evade.active is window_remains
    assert (game.evade.charges, game.evade.recharge) == recharge


def test_portal_interaction_and_default_entry_preserve_seeded_replay_across_runs():
    manual, explicit = (Simulation(start='town', seed=123) for _ in range(2))
    for run in (1, 2):
        manual.world_actions.execute(Interact('town:entrance'))
        explicit.world_actions.execute(EnterDungeon(seed=123 + run - 1))

        assert manual.world.run == explicit.world.run == run
        assert manual.world.layout == explicit.world.layout
        assert manual.world.layout.seed == 123 + run - 1
        assert tuple(enemy.view() for enemy in manual.enemies) == tuple(enemy.view() for enemy in explicit.enemies)
        assert manual.rng.getstate() == explicit.rng.getstate()
        assert manual.items.rng.getstate() == explicit.items.rng.getstate()
        assert manual.items.gold_seed == explicit.items.gold_seed
        assert manual.events.views() == explicit.events.views()

        manual.world_actions.execute(ReturnToTown())
        explicit.world_actions.execute(ReturnToTown())
