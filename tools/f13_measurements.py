"""Deterministic loot-QoL receipts; disposable in-memory fixtures only."""
from dataclasses import replace
from random import Random
from pathlib import Path
from time import perf_counter
import json
from scriptfall.game.simulation import Simulation
from scriptfall.game.items.currency import Gold
from scriptfall.game.items.materials import MaterialDrop
from scriptfall.game.items.generation import generate_item
from scriptfall.game.items.models import Rarity
from scriptfall.persistence.mappers import Preferences


def run(name, preferences, full=False, count=4, scans=1):
    g = Simulation(start='town', seed=1300)
    g.configure_loot(preferences)
    if full:
        for n in range(g.items.inventory.capacity):
            g.items.inventory.add(generate_item('iron_sword', Rarity.COMMON, 10, Random(n)))
    initial = len(g.items.inventory.items())
    for n in range(count):
        value = (Gold(str(n), 7) if n % 4 == 0 else MaterialDrop(str(n), 'scrap', 3) if n % 4 == 1
                 else generate_item('iron_sword', Rarity.RARE if n % 4 == 2 else Rarity.COMMON, 10, Random(n+1300)))
        g.items.place(value, (g.player.x, g.player.y))
    generated = tuple(g.items.ground)
    rng = g.rng.getstate()
    displayed = sum(g.loot_filter.allows(v) for v in g.snapshot().ground_items)
    begin = perf_counter()
    for _ in range(scans):
        g._auto_loot_elapsed = .25
        g.auto_loot_scan()
    elapsed = perf_counter() - begin
    picked = [identity for identity in generated if identity not in g.items.ground]
    assert rng == g.rng.getstate()
    rewards = g.events.count('gold_gained') + g.events.count('materials_gained') + g.events.count('item_picked_up')
    assert rewards == len(picked)
    return dict(name=name, generated=generated, displayed=displayed, picked=picked,
                rejected_status=g.auto_loot_status, remaining=len(g.items.ground),
                carried=len(g.items.inventory.items()), initial_carried=initial,
                gold=g.economy.wallet.gold, scrap=g.crafting.balances['scrap'],
                duplicate_rewards=rewards-len(picked), scans=scans,
                scan_seconds=elapsed, mean_scan_ms=elapsed/scans*1000)


def main():
    defaults = Preferences()
    arms = [run('A defaults', defaults),
            run('B hide common', replace(defaults, loot_show_common=False)),
            run('C currency/material', replace(defaults, auto_loot=True)),
            run('D equipment capacity', replace(defaults, auto_loot=True, loot_auto_common=True, loot_auto_rare=True)),
            run('E inventory full', replace(defaults, auto_loot=True, loot_auto_common=True, loot_auto_rare=True), True),
            run('dense 1000', replace(defaults, auto_loot=True, loot_auto_common=True, loot_auto_rare=True), count=1000, scans=100),
            run('full repeated', replace(defaults, auto_loot=True, loot_auto_common=True, loot_auto_rare=True), True, count=1000, scans=100)]
    assert all(a['generated'] == arms[0]['generated'] for a in arms[:5])
    assert [len(a['picked']) for a in arms[:5]] == [0, 0, 2, 4, 2]
    target=Path('build/validation/batch-f13/measurements.json')
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(arms, indent=2)+'\n')
    for a in arms:
        print(a['name'], a['displayed'], len(a['picked']), a['remaining'], round(a['mean_scan_ms'], 4))

if __name__ == '__main__':
    main()
