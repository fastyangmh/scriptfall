"""Paired, same-base Set measurements and deterministic loot/economy facts."""
from collections import Counter
from dataclasses import replace
import json
from pathlib import Path
from random import Random
from scriptfall.game.commands import EquipItem
from scriptfall.game.items.sets import EQUIPMENT_SETS, generate_set_piece
from scriptfall.game.items.loot import LOOT_PROFILES, roll_loot
from scriptfall.game.economy import sell_price
from scriptfall.game.crafting import salvage_yield
from scriptfall.game.enhancement import enhancement_cost
from tools.strategy_measurements import measure

SET_BUILDS = {
    'stormforged': 'warrior_whirlwind', 'volleyguard': 'ranger_aoe',
    'ashwalker': 'mage_fire', 'venomknife': 'rogue_poison', 'flowweaver': 'martial_flurry',
}


def setup_set(game, set_id, count):
    """All four bases/rolls stay identical; only membership reaches thresholds."""
    for index, piece in enumerate(EQUIPMENT_SETS[set_id].pieces):
        item = generate_set_piece(set_id, piece.id, 37, Random(300 + index))
        if index >= count:
            item = replace(item, set_id=None, set_piece_id=None)
        game.items.inventory.add(item)
        game.commands.submit(EquipItem(item.id))
        game.tick()


def main():
    target = Path('build/validation'); target.mkdir(parents=True, exist_ok=True)
    builds = []
    for set_id, name in SET_BUILDS.items():
        samples = []
        for count in (0, 2, 3, 4):
            setup = lambda game: setup_set(game, set_id, count)
            events = Counter()
            last = [0]
            def observe(game, tick):
                for event in game.events.views():
                    if event.id <= last[0]:
                        continue
                    last[0] = event.id
                    if event.type == 'set_bonus_triggered':
                        events[event.data['bonus_id']] += 1
            first = measure(name, observe, setup)
            assert first == measure(name, setup=setup), (set_id, count)
            samples.append(dict(pieces=count, result=first, set_events=dict(events)))
        assert all(samples[0]['result']['equipment_items'] == s['result']['equipment_items'] for s in samples)
        builds.append(dict(set_id=set_id, build=name, same_base_rolls_seed=True,
            gear_setup='Four Rare Set-compatible armor bases, level 37, seeds 300..303; other slots retain the original benchmark gear.',
            samples=samples))
        print(set_id, [(s['pieces'], round(s['result']['damage'], 2), s['result']['resource_spent']) for s in samples], flush=True)
    (target/'phase3-builds.json').write_text(json.dumps(builds, indent=2)+'\n')
    loot = []
    loot_values = []
    trials = 20000
    for profile, (table, rolls) in LOOT_PROFILES.items():
        counts = Counter(); pieces = Counter(); rng = Random(123)
        old_values, new_values = Counter(), Counter()
        ordinary_rng = Random(123)
        for _ in range(trials):
            item = roll_loot(table, rng, class_id='warrior')
            original = roll_loot(replace(table, set_weight=0), ordinary_rng, class_id='warrior')
            for gear, values in ((item, new_values), (original, old_values)):
                if gear:
                    values['sell_gold'] += sell_price(gear)
                    values.update(salvage_yield(gear))
            assert (item is None) == (original is None)
            if item:
                counts['equipment'] += 1
                counts['set' if item.set_id else str(item.rarity)] += 1
                if item.set_id: pieces[item.set_piece_id] += 1
                if original.rarity == 'Legendary': assert item == original
        assert rng.getstate() == ordinary_rng.getstate()
        loot_values.append(dict(profile=profile, trials=trials, ordinary_totals=dict(old_values),
            set_enabled_totals=dict(new_values), sell_gold_delta=new_values['sell_gold']-old_values['sell_gold']))
        loot.append(dict(profile=profile, seed=123, attempted_rolls=trials, rolls_per_source=rolls,
            counts=dict(counts), piece_counts=dict(pieces),
            set_frequency_per_roll=counts['set']/trials,
            expected_set_items_per_source=rolls*counts['set']/trials,
            unchanged_volume_and_legendary_stream=True))
    economies = []
    for level in (1, 10, 20, 37):
        item = generate_set_piece('stormforged', 'stormforged:helmet', level, Random(1))
        costs = [enhancement_cost(replace(item, enhancement_level=n)) for n in range(5)]
        economies.append(dict(item_level=level, sell_gold=sell_price(item), salvage=dict(salvage_yield(item)),
            full_enhancement_gold=sum(c.gold for c in costs), full_enhancement_scrap=30, full_enhancement_dust=3,
            enhanced_sell_gold=sell_price(replace(item, enhancement_level=5)),
            enhanced_salvage=dict(salvage_yield(replace(item, enhancement_level=5)))))
    (target/'phase3-economy.json').write_text(json.dumps(dict(loot=loot, enhancement=economies), indent=2)+'\n')
    (target/'phase3-loot-value.json').write_text(json.dumps(loot_values, indent=2)+'\n')
    print(json.dumps(loot, indent=2))


if __name__ == '__main__': main()
