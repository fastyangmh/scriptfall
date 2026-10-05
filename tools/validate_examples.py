"""Execute all user examples on matching classes through the public runtime."""
import json
from pathlib import Path
import scriptfall
from scriptfall.persistence.mappers import restore
from scriptfall.scripting.runtime import ScriptRuntime
from tools.balance_report import benchmark_state
from scriptfall.game.simulation import Simulation
from scriptfall.game.progression import Progression
from tools.f4_measurements import configure
from scriptfall.game.commands import EnterDungeon


def main():
    Path('build/validation').mkdir(parents=True, exist_ok=True)
    results = []
    from scriptfall.scripting.examples import ExampleCatalog
    from tools.sync_examples import sync
    sync(check=True)
    catalog = ExampleCatalog(Path('scripts/examples'))
    numbered = {'09':'warrior', '10':'ranger', '11':'mage', '12':'mage', '13':'mage'}
    for example in catalog.entries:
        path = Path('scripts/examples') / example.resource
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
    target = Path('build/validation/examples.json')
    target.write_text(json.dumps(results, indent=2)+'\n')
    print(f'{len(results)} matching-class public-runtime examples passed')


if __name__ == '__main__':
    main()
