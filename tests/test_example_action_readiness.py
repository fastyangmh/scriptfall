"""Teaching policies act only on current consumable and movement facts."""
import json
from pathlib import Path

import pytest
import scriptfall

from scriptfall.game.commands import Attack, CastSkill, EquipSkill, LearnSkill, MoveTo, UseConsumable
from scriptfall.game.dungeon.maps import Tile, TileMap
from scriptfall.game.dungeon.world import WorldObject
from scriptfall.game.progression import Progression
from scriptfall.game.simulation import Simulation
from scriptfall.scripting.runtime import ScriptRuntime


EXAMPLES = Path(__file__).resolve().parents[1] / 'scripts/examples'
CATALOG = {row['id']: row for row in json.loads((EXAMPLES / 'catalog.json').read_text())}
POTION_EXAMPLES = ('knight_starter', 'knight_resolve', 'barbarian_starter',
                   'barbarian_berserk', 'assassin_starter', 'assassin_mobile')


def configured_game(name):
    row = CATALOG[name]
    game = Simulation(row['classes'][0], progression=Progression(row['intended_build_level']))
    for slot, skill in enumerate(row['skills']):
        if skill not in game.skills.ranks:
            game.skills.execute(LearnSkill(skill), in_town=True)
        game.skills.execute(EquipSkill(skill, slot), in_town=True)
    game.enemies[:] = game.enemies[:1]
    game.enemies[0].x, game.enemies[0].y = game.player.x + 50, game.player.y
    return game


def run_once(game, name):
    scriptfall.bind(game)
    runtime = ScriptRuntime(EXAMPLES / (name + '.py'), game.logs.append)
    runtime.update(0)
    assert not runtime.last_error, runtime.last_error
    return runtime


@pytest.mark.parametrize('name', POTION_EXAMPLES)
@pytest.mark.parametrize('cooldown', (0, 10))
def test_class_example_uses_a_low_health_potion_only_when_ready(name, cooldown):
    game = configured_game(name)
    game.player.hp = game.player.max_hp * .3
    game.consumables.quantities['health_potion'] = 2
    game.consumables.cooldowns['health_potion'] = cooldown
    run_once(game, name)
    requests = [command for command in game.commands.pending() if isinstance(command, UseConsumable)]
    assert len(requests) == (0 if cooldown else 1)
    game.tick()
    assert not any(event.type == 'consumable_rejected' for event in game.events.views())
    assert game.consumables.quantities['health_potion'] == (2 if cooldown else 1)
    if not cooldown:
        assert game.player.hp == pytest.approx(game.player.max_hp * .6)


def map_fixture(game, width, height, walls):
    game.width, game.height = width * 8, height * 8
    game.world.terrain = TileMap(width, height, 8, tuple(tuple(
        Tile.WALL if x in (0, width - 1) or y in (0, height - 1) or (x, y) in walls else Tile.FLOOR
        for x in range(width)) for y in range(height)))
    game.world.objects.clear()
    game.world.discovered = {(x, y) for x in range(width) for y in range(height)}
    game.world.changed()


@pytest.mark.parametrize('blocked', (False, True))
def test_assassin_step_needs_clear_straight_geometry_not_a_route_around_walls(blocked):
    game = configured_game('assassin_mobile')
    map_fixture(game, 14, 10, {(5, 4)} if blocked else set())
    game.player.x, game.player.y = game.world.terrain.center((7, 4))
    game.enemies[0].x, game.enemies[0].y = game.world.terrain.center((8, 4))
    game._cast(CastSkill('patient_mark', target_id=game.enemies[0].id))
    assert game.skills.mechanics.mark is not None
    destination = (30, 36)
    scriptfall.bind(game)
    assert scriptfall.world.path_to(*destination)
    assert scriptfall.world.is_visible(*destination) is not blocked
    run_once(game, 'assassin_mobile')
    expected = Attack(game.enemies[0].id) if blocked else CastSkill('measured_step', position=destination)
    assert game.commands.pending() == (expected,)
    game.tick()
    assert not any(event.type == 'skill_rejected' for event in game.events.views())
    if not blocked:
        assert (game.player.x, game.player.y) == destination


@pytest.mark.parametrize('reachable', (False, True))
def test_health_lesson_skips_blocked_shrines_and_retains_a_legal_action(reachable):
    game = Simulation()
    map_fixture(game, 9, 7, {(4, y) for y in range(7)})
    game.player.x, game.player.y = game.world.terrain.center((3, 2))
    game.player.hp = game.player.max_hp * .25
    blocked = WorldObject('blocked', 'shrine', 'Healing Shrine', (5, 2), 'unused', 'healing')
    game.world.objects[blocked.id] = blocked
    if reachable:
        game.enemies.clear()
        shrine = WorldObject('reachable', 'shrine', 'Healing Shrine', (1, 5), 'unused', 'healing')
        game.world.objects[shrine.id] = shrine
        expected = MoveTo(*game.world.terrain.center(shrine.cell))
    else:
        game.enemies[:] = game.enemies[:1]
        game.enemies[0].x, game.enemies[0].y = game.world.terrain.center((2, 2))
        expected = Attack(game.enemies[0].id)
    game.world.changed()
    runtime = run_once(game, '02_health_and_survival')
    assert game.commands.pending() == (expected,)
    if reachable:
        for tick in range(90):
            game.tick()
            if tick % 6 == 5:
                runtime.update(game.ticks)
                assert not runtime.last_error, runtime.last_error
        assert shrine.state == 'used'
        assert game.player.hp > game.player.max_hp * .25
    else:
        hp = game.enemies[0].hp
        game.tick()
        assert game.enemies[0].hp < hp
    assert blocked.state == 'unused'
