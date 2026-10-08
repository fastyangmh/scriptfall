"""Deterministic single/group/reactive measurements; no build rankings."""
import argparse
from dataclasses import asdict, replace
import json
from pathlib import Path
from scriptfall.game.models import Entity
from scriptfall.game.stats import CharacterStats, Stats
from tools.build_fixtures import BUILDS, prepare


def measure(name, observe=None, setup=None):
    fixture = BUILDS[name]
    game, runtime, state = prepare(name)
    if setup is not None:
        setup(game)
        state = replace(state, equipment=game.items.equipment.items(), inventory=game.items.inventory.slots())
    game.start_training()
    if fixture.scenario == 'group':
        for offset in ((-20, -10, 10, 20) if name == 'mage_lightning' else (-10, 10)):
            game.enemies.append(Entity(game.next_enemy_id(), 'Training Dummy', game.player.x + 16,
                game.player.y + offset, CharacterStats(Stats(max_health=1e9, attack_power=0, movement_speed=0)),
                monster_id='training_dummy'))
    if fixture.scenario == 'reactive':
        game.enemies.append(Entity(game.next_enemy_id(), 'Sparring Partner', game.player.x + 12,
            game.player.y, CharacterStats(Stats(max_health=1e9, attack_power=10, movement_speed=0))))
    for tick in range(600):
        if tick % 6 == 0:
            runtime.update()
        game.tick()
        if observe is not None:
            observe(game, tick)
    assert not any('Traceback' in line for line in game.logs), tuple(game.logs)
    assert game.player.hp > 0
    return dict(build=name, **asdict(fixture), learned_ranks=dict(state.skill_ranks),
        equipment_items=[dict(slot=str(slot), base=item.base_id, item_level=item.item_level,
            affixes=[asdict(a) for a in item.affixes], power=item.legendary_power_id) for slot, item in state.equipment],
        **asdict(game.training.view), dps=game.training.view.dps)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=Path('build/validation/strategy-measurements.json'))
    args = parser.parse_args()
    if args.output.exists():
        raise ValueError('Refusing to overwrite evidence')
    args.output.parent.mkdir(parents=True, exist_ok=True)
    results = []
    for name in BUILDS:
        result = measure(name)
        assert result == measure(name), name
        assert result['damage'] > 0 and result['hits'] > 0
        results.append(result)
        print(name, round(result['damage'], 2), flush=True)
    args.output.write_text(json.dumps(results, indent=2) + '\n')


if __name__ == '__main__':
    main()
