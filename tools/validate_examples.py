"""Execute all user examples on matching classes through the public runtime."""
import json
from pathlib import Path
import scriptfall
from scriptfall.persistence.mappers import restore
from scriptfall.scripting.runtime import ScriptRuntime
from tools.balance_report import benchmark_state


def main():
    Path('build/validation').mkdir(parents=True, exist_ok=True)
    results = []
    numbered = {'09':'warrior', '10':'ranger', '11':'mage', '12':'mage', '13':'mage'}
    for path in sorted(Path('scripts/examples').glob('*.py')):
        prefix = path.stem.split('_')[0]
        cls = 'martial_artist' if prefix == 'martial' else prefix if prefix in ('warrior','ranger','mage','rogue') else numbered.get(prefix, 'warrior')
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
