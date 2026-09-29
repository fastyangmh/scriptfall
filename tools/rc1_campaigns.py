"""Run every current campaign sequentially, preserving the ordinary script budget."""
import json
from pathlib import Path
from tools.phase4_builds import BUILDS
from tools.phase4_campaigns import campaign
from scriptfall.game.classes import CLASSES


def main():
    tasks = [(name, 'normal fixture') for name in BUILDS]
    tasks += [(name, 'fresh three-run') for name in CLASSES]
    tasks += [(name, 'Trial 1') for name in ('warrior_burst', 'ranger_mobility',
              'mage_lightning', 'rogue_trap', 'martial_spirit')]
    target = Path('docs/generated/rc1/campaigns.json')
    target.parent.mkdir(parents=True, exist_ok=True)
    results = []
    for task in tasks:
        result = campaign(task)
        results.append(result)
        target.write_text(json.dumps(results, indent=2)+'\n')
        print(task, result['completed'], result['ticks'], flush=True)
        assert result['completed'] and not result['script_error'], result
    print(f'{len(results)}/{len(tasks)} passed')


if __name__ == '__main__':
    main()
