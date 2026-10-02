"""Bounded C3 definition/distribution audit; never opens player data."""
import argparse
from dataclasses import asdict, replace
import json
from pathlib import Path
from random import Random

from scriptfall.game.enhancement import enhancement_cost, enhanced_item
from scriptfall.game.items.definitions import BASE_ITEMS
from scriptfall.game.items.generation import eligible_affixes, generate_item
from scriptfall.game.items.models import Rarity
from scriptfall.game.items.powers import LEGENDARY_POWERS
from scriptfall.game.items.sets import EQUIPMENT_SETS, generate_set_piece
from scriptfall.game.items.views import item_view
from scriptfall.game.simulation import Simulation
from scriptfall.game.crafting import salvage_yield
from scriptfall.game.economy import sell_price

LEVELS = (1, 9, 10, 19, 20, 29, 30, 39, 40, 41, 66, 67)
SEEDS = (7, 42, 123)


def distribution(base_id, rarity, level):
    base = BASE_ITEMS[base_id]
    affixes = () if rarity == Rarity.COMMON else tuple(
        (a.id, a.family, a.weight, a.eligible_tier(level))
        for a in eligible_affixes(base.item_type, level))
    powers = tuple(p.id for p in LEGENDARY_POWERS.values()
                   if p.eligible(base.item_type, level)) if rarity == Rarity.LEGENDARY else ()
    return base.base_stats, affixes, powers


def semantic(item):
    return item.affixes, item.modifiers, item.legendary_power_id, item.set_id, item.set_piece_id


def effects(item):
    game = Simulation(start='town', seed=123)
    game.items.inventory.add(item)
    slot = game.items.equipment.equip(game.items.inventory, item.id)
    steps, checkpoints = [], []
    original = item
    for level in range(6):
        game.items.equipment._slots[slot] = item
        game.items.equipment.revision += 1
        game.player.stats.set_equipment_modifiers(game.items.equipment.modifiers())
        if level in (0, 1, 3, 5):
            checkpoints.append(dict(level=level, item=asdict(item),
                base=tuple(asdict(m) for m in item_view(item).base_stats),
                character=asdict(game.player.stats.derived)))
        assert item.affixes == original.affixes
        assert (item.set_id, item.set_piece_id, item.legendary_power_id) == (
            original.set_id, original.set_piece_id, original.legendary_power_id)
        if level < 5:
            steps.append(asdict(enhancement_cost(item)))
            item = enhanced_item(item)
    return dict(base_id=item.base_id, rarity=item.rarity, item_level=item.item_level,
        set_id=item.set_id, checkpoints=checkpoints, steps=steps,
        cumulative_gold=sum(s['gold'] for s in steps),
        cumulative_materials={m: sum(dict(s['materials'])[m] for s in steps)
                              for m in ('scrap', 'arcane_dust')},
        sell=sell_price(item), salvage=dict(salvage_yield(item)))


def measure():
    categories, samples = [], []
    for base in BASE_ITEMS.values():
        for rarity in Rarity:
            assert distribution(base.id, rarity, 40) == distribution(base.id, rarity, 67)
            boundaries = [level for level in LEVELS if level == 1 or
                distribution(base.id, rarity, level) != distribution(base.id, rarity, level - 1)]
            categories.append(dict(base=base.id, rarity=rarity, boundaries=boundaries,
                affix_thresholds=sorted({t.min_item_level for a in eligible_affixes(base.item_type, 67)
                    for t in a.tiers}) if rarity != Rarity.COMMON else [],
                power_thresholds=sorted({p.min_item_level for p in LEGENDARY_POWERS.values()
                    if p.eligible(base.item_type, 67)}) if rarity == Rarity.LEGENDARY else []))
            for seed in SEEDS:
                pair = [generate_item(base.id, rarity, level, Random(seed)) for level in (40, 67)]
                assert semantic(pair[0]) == semantic(pair[1])
                samples.append(dict(base=base.id, rarity=rarity, seed=seed,
                    pair=[asdict(i) for i in pair]))
    sets = []
    for definition in EQUIPMENT_SETS.values():
        for piece in definition.pieces:
            for seed in SEEDS:
                pair = [generate_set_piece(definition.id, piece.id, level, Random(seed)) for level in (40, 67)]
                assert semantic(pair[0]) == semantic(pair[1])
                sets.append(dict(set=definition.id, piece=piece.id, seed=seed,
                    pair=[asdict(i) for i in pair]))
    representatives = [generate_item(base, rarity, level, Random(42))
        for base in ('iron_sword', 'plate_chest', 'leather_gloves', 'copper_ring', 'silver_amulet')
        for rarity in Rarity for level in (1, 10, 20, 40, 67)]
    representatives += [generate_set_piece(s.id, s.pieces[0].id, level, Random(42))
        for s in EQUIPMENT_SETS.values() for level in (40, 67)]
    return dict(categories=categories, pairs=samples, set_pairs=sets,
                enhancements=[effects(i) for i in representatives])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = measure()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open('x') as output:
        json.dump(result, output, indent=2)
        output.write('\n')
    print(f"{len(result['categories'])} categories, {len(result['pairs'])} ordinary pairs, "
          f"{len(result['set_pairs'])} Set pairs, {len(result['enhancements'])} enhancement traces")


if __name__ == '__main__':
    main()
