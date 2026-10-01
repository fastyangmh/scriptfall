"""Current-code five-class natural reward, Merchant and Potion measurements."""
import json
from pathlib import Path

from tools.economy_scenarios import scenario as merchant
from tools.enhancement_scenarios import scenario as enhancement_potion


def main():
    results = []
    for class_id in ('warrior', 'ranger', 'mage', 'rogue', 'martial_artist'):
        economy = merchant(class_id=class_id)
        progression = enhancement_potion(class_id=class_id)
        assert economy['gold_picked_up'] == progression['rewards']['gold']
        results.append(dict(class_id=class_id, merchant=economy, progression=progression))
        print(class_id, progression['rewards'], economy['sold_price'], flush=True)
    output = Path('build/validation/economy/natural-five-class.json')
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(results, indent=2)+'\n')
    print(output)


if __name__ == '__main__':
    main()
