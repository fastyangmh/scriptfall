"""Copyable class strategies must advance objectives and recover without deadlocks."""
import json
from pathlib import Path

import pytest
import scriptfall

from scriptfall.game.commands import EnterDungeon, EquipSkill, Interact, LearnSkill
from scriptfall.game.dungeon.generation import DungeonConfig
from scriptfall.game.progression import Progression
from scriptfall.game.simulation import Simulation
from scriptfall.scripting.runtime import ScriptRuntime

EXAMPLES = Path(__file__).resolve().parents[1] / 'scripts' / 'examples'
CATALOG = json.loads((EXAMPLES / 'catalog.json').read_text())
STRATEGIES = [row for row in CATALOG if row['kind'] == 'standalone' and row['skills']]


def configure(row, level):
    game = Simulation(row['classes'][0], 123, start='town', progression=Progression(level),
                      dungeon_config=DungeonConfig(objective='seal_breaker'))
    for slot, skill in enumerate(row['skills']):
        if skill not in game.skills.ranks:
            game._command(LearnSkill(skill))
        game._command(EquipSkill(skill, slot))
    return game


def cleared_dungeon(game):
    # Explicit terminal objective fixture, not a natural combat campaign.
    game._command(EnterDungeon(seed=123))
    game.enemies.clear(); game.items.ground.clear(); game.items.pickup_schedule.clear()
    for obj in game.world.objects.values():
        if obj.kind == 'door':
            obj.state = 'open'
        elif obj.kind in ('chest', 'shrine'):
            obj.state = 'used'
    game.world.discovered = {(x, y) for x in range(game.world.terrain.width)
                             for y in range(game.world.terrain.height)}
    game.world.objective.boss_defeated = True
    game.world.changed()


def runtime_for(game, row):
    scriptfall.bind(game)
    return ScriptRuntime(EXAMPLES / row['resource'], game.logs.append)


@pytest.mark.parametrize('row', STRATEGIES, ids=lambda row: row['id'])
def test_full_build_can_be_legally_configured_at_advertised_level(row):
    game = configure(row, row['intended_build_level'])
    expected_slots = row['skills'] + [None] * (4 - len(row['skills']))
    assert game.skills.slots == expected_slots, game.logs
    assert all(game.skills.ranks.get(s) == 1 for s in row['skills'])
    game.skills.validate_build()
    if row['intended_build_level'] > 1:
        earlier = configure(row, row['intended_build_level'] - 1)
        assert (earlier.skills.slots != expected_slots or
                any(earlier.skills.level < earlier.skills.definition(s).unlock_level for s in row['skills']))


@pytest.mark.parametrize('row', STRATEGIES, ids=lambda row: row['id'])
def test_class_strategy_completes_all_required_seals(row):
    game = configure(row, 20)
    assert game.skills.slots == row['skills'] + [None] * (4 - len(row['skills']))
    cleared_dungeon(game)
    runtime = runtime_for(game, row)
    seals = [obj for obj in game.world.objects.values() if obj.kind == 'seal']
    assert len(seals) == 3
    for index, seal in enumerate(seals):
        game.player.x, game.player.y = game.world.terrain.center(seal.cell)
        runtime.update(index * 6)
        assert not runtime.last_error
        game.tick()
        assert seal.state == 'used'
        assert game.world.objective.progress == index + 1
    assert next(obj for obj in game.world.objects.values() if obj.kind == 'exit').state == 'active'


@pytest.mark.parametrize('recovery', ['none', 'cooldown_potion', 'ready_potion', 'shrine', 'exit'])
def test_mixed_summoner_low_health_has_a_reachable_next_action(recovery):
    row = next(row for row in STRATEGIES if row['id'] == 'summoner_mixed_tactical')
    game = configure(row, 3)
    cleared_dungeon(game)
    seal = next(obj for obj in game.world.objects.values() if obj.kind == 'seal')
    game.player.x, game.player.y = game.world.terrain.center(seal.cell)
    game.player.hp = game.player.max_hp * .3
    if recovery in ('ready_potion', 'cooldown_potion'):
        game.consumables.quantities['health_potion'] = 1
        game.consumables.cooldowns['health_potion'] = 10 if recovery == 'cooldown_potion' else 0
    elif recovery == 'shrine':
        shrine = next(obj for obj in game.world.objects.values() if obj.kind == 'shrine')
        shrine.effect = 'healing'; shrine.state = 'unused'
        game.player.x, game.player.y = game.world.terrain.center(shrine.cell)
    elif recovery == 'exit':
        for obj in game.world.objects.values():
            if obj.kind == 'seal':
                game.player.x, game.player.y = game.world.terrain.center(obj.cell)
                game._command(Interact(obj.id))
                assert obj.state == 'used'
        exit = next(obj for obj in game.world.objects.values() if obj.kind == 'exit')
        game.player.x, game.player.y = game.world.terrain.center(exit.cell)
    runtime = runtime_for(game, row)
    runtime.update(0)
    assert not runtime.last_error
    game.tick()
    if recovery in ('none', 'cooldown_potion'):
        assert seal.state == 'used'
    elif recovery in ('ready_potion', 'shrine'):
        assert game.player.hp >= game.player.max_hp * .6
    else:
        assert game.world.kind == 'town'
