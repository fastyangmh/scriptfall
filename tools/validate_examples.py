"""Execute all user examples on matching classes through the public runtime."""
import argparse
import json
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory
import scriptfall
from scriptfall.persistence.mappers import restore
from scriptfall.scripting.runtime import ScriptRuntime
from tools.balance_report import benchmark_state
from scriptfall.game.simulation import Simulation
from scriptfall.game.progression import Progression
from tools.f4_measurements import configure
from scriptfall.game.commands import EnterDungeon

ECONOMY_EXAMPLES = {'14_salvage.py', '15_reroll.py', '19_stash.py'}


def economy_example(path, directory, *, action='deposit'):
    """Exercise a tutorial's real transaction in a declared, disposable fixture."""
    from scriptfall.game.crafting import reroll_options, salvage_yield
    from scriptfall.game.items.generation import generate_item
    from scriptfall.game.items.models import Rarity
    from scriptfall.game.town import NPCS
    path, directory = Path(path), Path(directory)
    name = path.name
    game = Simulation('warrior', 123, start='town', progression=Progression(10))
    item = generate_item('iron_sword', Rarity.COMMON, 1, Random(14))
    selected = None
    fixture_seed = 14
    if name == '15_reroll.py':
        # Select a legal teaching fixture by the public preview's stated goal;
        # this is deterministic fixture preparation, not retrying a failed run.
        for seed in range(64):
            candidate = generate_item('iron_sword', Rarity.MAGIC, 1, Random(seed))
            selected = next((option for option in reroll_options(candidate, 0,
                game.crafting.identity, game.crafting.sequence)
                if option.affix.stat == 'critical_chance'), None)
            if selected is not None:
                item, fixture_seed = candidate, seed
                break
        if selected is None:
            raise ValueError('No legal critical-chance reroll teaching fixture')
        game.crafting.balances.update(scrap=50, arcane_dust=50)
    destination = game.items.stash if name == '19_stash.py' and action == 'withdraw' else game.items.inventory
    destination.add(item)
    role = 'stash' if name == '19_stash.py' else 'forge'
    npc = next(npc for npc in NPCS.values() if role in npc.services)
    game.player.x, game.player.y = npc.position
    initial_materials = dict(game.crafting.balances)
    initial_gold = game.economy.wallet.gold
    source = path.read_text()
    if name == '19_stash.py':
        source = source.replace('ITEM_ID = None', f'ITEM_ID = {item.id!r}')
        source = source.replace("ACTION = 'deposit'", f'ACTION = {action!r}')
    copy = directory / (path.stem + '-' + action + '.py')
    copy.write_text(source)
    scriptfall.bind(game)
    runtime = ScriptRuntime(copy, game.logs.append)
    for tick in range(600):
        if tick % 6 == 0:
            runtime.update()
            assert not runtime.last_error, (name, runtime.last_error)
        game.tick()
    events = game.events.views()
    assert not any('rejected' in event.type for event in events), game.logs
    assert not any('rejected' in line.lower() for line in game.logs), game.logs
    assert game.economy.wallet.gold == initial_gold
    expected = {'14_salvage.py': 'item_salvaged', '15_reroll.py': 'affix_rerolled',
        '19_stash.py': 'item_deposited' if action == 'deposit' else 'item_withdrawn'}[name]
    assert sum(event.type == expected and event.target_id == item.id for event in events) == 1, (name, expected, game.logs)
    if name == '14_salvage.py':
        assert not game.items.inventory.items() and not game.items.stash.items()
        assert game.crafting.balances == {key: initial_materials[key] + value for key, value in salvage_yield(item).items()}
    elif name == '15_reroll.py':
        changed = game.items.inventory.get(item.id)
        assert changed.reroll_count == 1 and changed.affixes[0].definition_id == selected.affix.id
        assert game.crafting.sequence == 1 and not game.items.stash.items()
        cost = dict(selected.cost)
        assert game.crafting.balances == {key: value - cost.get(key, 0) for key, value in initial_materials.items()}
    else:
        origin, target = ((game.items.inventory, game.items.stash) if action == 'deposit'
                          else (game.items.stash, game.items.inventory))
        assert not origin.items() and target.items() == (item,)
        assert game.crafting.balances == initial_materials
    return dict(action=expected, item_id=item.id, fixture_seed=fixture_seed,
        ticks=600, callbacks=runtime.executions, materials_before=initial_materials,
        materials_after=dict(game.crafting.balances), gold_unchanged=True, rejection_count=0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=Path('build/validation/examples.json'))
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    if args.output.exists():
        raise ValueError(f'Refusing to overwrite previous example receipt: {args.output}')
    results = []
    from scriptfall.scripting.examples import ExampleCatalog
    from tools.sync_examples import sync
    sync(check=True)
    catalog = ExampleCatalog(Path('scripts/examples'))
    numbered = {'09':'warrior', '10':'ranger', '11':'mage', '12':'mage', '13':'mage'}
    args.output.write_text(json.dumps(dict(status='running', results=results), indent=2)+'\n')
    try:
        for example in catalog.entries:
            path = Path('scripts/examples') / example.resource
            if path.name in ECONOMY_EXAMPLES:
                with TemporaryDirectory(prefix='scriptfall-example-') as directory:
                    actions = ('deposit', 'withdraw') if path.name == '19_stash.py' else ('deposit',)
                    checks = [economy_example(path, directory, action=action) for action in actions]
                results.append(dict(example=str(path), class_id='warrior', ticks=600,
                    script_error=None, transaction_checks=checks))
                args.output.write_text(json.dumps(dict(status='running', results=results), indent=2)+'\n')
                continue
            prefix = path.stem.split('_')[0]
            cls = 'martial_artist' if prefix == 'martial' else prefix if prefix in ('warrior','ranger','mage','rogue','summoner','knight','barbarian','assassin') else numbered.get(prefix, 'warrior')
            if cls in ('knight', 'barbarian', 'assassin'):
                game = Simulation(cls, 123, start='town', progression=Progression(example.minimum_level))
                configure(game, example.skills)
                entrance = next(o for o in game.world.object_views() if o.kind == 'entrance')
                game.player.x, game.player.y = entrance.position
                game._command(EnterDungeon(tier=1))
                assert game.world.kind == 'dungeon'
            elif cls == 'summoner':
                tactical = path.stem == 'summoner_mixed_tactical'
                game = Simulation(cls, 123, start='town', progression=Progression(3 if tactical else 1))
                if tactical:
                    configure(game, ('spirit_bolt', 'summon_guard', 'summon_spirit', 'spirit_training'))
                entrance = next(o for o in game.world.object_views() if o.kind == 'entrance')
                game.player.x, game.player.y = entrance.position
                game._command(EnterDungeon(tier=1))
                assert game.world.kind == 'dungeon'
            else:
                game = restore(benchmark_state(cls))
            scriptfall.bind(game)
            runtime = ScriptRuntime(path, game.logs.append)
            for tick in range(600):
                if tick % 6 == 0:
                    runtime.update()
                    assert not runtime.last_error, (path, runtime.last_error)
                game.tick()
            results.append(dict(example=str(path), class_id=cls, ticks=600, script_error=runtime.last_error))
            args.output.write_text(json.dumps(dict(status='running', results=results), indent=2)+'\n')
    except BaseException as error:
        args.output.write_text(json.dumps(dict(status='failed', error=f'{type(error).__name__}: {error}',
            results=results), indent=2)+'\n')
        raise
    args.output.write_text(json.dumps(dict(status='passed', results=results), indent=2)+'\n')
    print(f'{len(results)} matching-class public-runtime examples passed')


if __name__ == '__main__':
    main()
