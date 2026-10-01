"""Paired Training Dummy effects of one unchanged weapon at +0/+3/+5."""
import json
from pathlib import Path

from scriptfall.game.enhancement import enhanced_item
from tools.strategy_measurements import measure


def setup_weapon(game, target):
    weapon = game.items.equipment._slots['weapon']
    for _ in range(target):
        weapon = enhanced_item(weapon)
    game.items.equipment._slots['weapon'] = weapon
    game.items.equipment.revision += 1
    game.player.stats.set_equipment_modifiers(game.items.equipment.modifiers())


def main():
    results = []
    for level in (0, 3, 5):
        result = measure('warrior_whirlwind', setup=lambda game: setup_weapon(game, level))
        results.append(dict(level=level, damage=result['damage'], dps=result['dps'],
            hits=result['hits'], resource_spent=result['resource_spent'],
            equipment_items=result['equipment_items']))
    assert results[0]['equipment_items'] == results[1]['equipment_items'] == results[2]['equipment_items']
    assert results[0]['damage'] < results[1]['damage'] < results[2]['damage']
    output = Path('build/validation/economy/enhancement-dummy.json')
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(results, indent=2)+'\n')
    print([(r['level'], r['damage'], r['dps']) for r in results])


if __name__ == '__main__':
    main()
