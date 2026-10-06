"""Bounded F20 natural-generation sample and initialized factual comparisons."""
import argparse
from collections import Counter
from dataclasses import asdict, replace
import json
from pathlib import Path
from random import Random
from statistics import median
from time import perf_counter

from scriptfall.game.commands import Attack, CastSkill, EquipItem
from scriptfall.game.difficulty import DUNGEON_TIERS, progression_loot
from scriptfall.game.dungeon.generation import DungeonGenerator
from scriptfall.game.items.definitions import BASE_ITEMS
from scriptfall.game.items.generation import generate_item, item_modifiers
from scriptfall.game.items.loot import LOOT_PROFILES, roll_loot
from scriptfall.game.items.models import ItemInstance, Rarity
from scriptfall.game.items.organization import organized_items
from scriptfall.game.equipment import compare_item
from scriptfall.ui.items import modifier_label
from scriptfall.game.items.system import ItemSystem
from scriptfall.game.items.views import item_view
from scriptfall.game.monsters.spawning import spawn_monster
from scriptfall.game.crafting import salvage_yield
from scriptfall.game.economy import OFFERS, sell_price
from scriptfall.game.enhancement import enhancement_cost, enhanced_item
from scriptfall.game.progression import Progression
from scriptfall.game.simulation import Simulation
from scriptfall.game.stats import CharacterStats, Stats
from scriptfall.game.models import Entity
from scriptfall.game.combat.damage import DamageRequest, calculate_damage
from scriptfall.game.skills import DamageType

PAIRS = {
    'balanced_sword': 'iron_sword', 'warding_focus': 'arcane_focus',
    'padded_chest': 'plate_chest', 'duelist_gloves': 'leather_gloves',
    'guard_ring': 'copper_ring', 'flow_amulet': 'silver_amulet',
}


def counts(items):
    equipment = [i for i in items if isinstance(i, ItemInstance)]
    return dict(total_equipment=len(equipment), bases=dict(Counter(i.base_id for i in equipment)),
        slots=dict(Counter(BASE_ITEMS[i.base_id].equipment_slot for i in equipment)),
        rarities=dict(Counter(i.rarity for i in equipment)),
        legendary=sum(i.legendary_power_id is not None for i in equipment),
        sets=sum(i.set_id is not None for i in equipment),
        new=sum(i.base_id in PAIRS for i in equipment),
        old=sum(i.base_id not in PAIRS for i in equipment))


def sample(legacy=False):
    rows, all_items, unrelated, layouts = [], [], [], []
    old_weights = tuple((id, 1) for id in tuple(BASE_ITEMS)[:20])
    for tier in (1, 4, 10):
        for theme in ('ashen_catacombs', 'infernal_crypt', 'winding_ossuary', 'ember_halls'):
            for seed in (7, 42, 123):
                layout = DungeonGenerator(seed, tier=tier, theme=theme).generate()
                system = ItemSystem(Random(seed ^ 0x5C71FA11), lambda _: None, class_id='mage')
                system.gold_seed = seed
                attempts = 0
                for n, placement in enumerate(layout.monsters, 1):
                    monster = spawn_monster(n, placement, layout.terrain)
                    profile = 'boss' if monster.is_boss else 'elite' if monster.elite else 'normal'
                    table, rolls = LOOT_PROFILES[profile]
                    if legacy: table = replace(table, base_item_weights=old_weights)
                    system.monster_died(monster, progression_loot(table, monster.level), rolls)
                    attempts += rolls
                for obj in layout.objects:
                    if obj.kind == 'chest':
                        table, rolls = LOOT_PROFILES['chest']
                        if legacy: table = replace(table, base_item_weights=old_weights)
                        system.drop_from_table(progression_loot(table, DUNGEON_TIERS[tier].monster_levels[1]),
                            rolls, layout.terrain.center(obj.cell), 'Chest')
                        attempts += rolls
                items = [g.item for g in system.ground.values()]
                all_items.extend(items)
                unrelated.append([asdict(i) for i in items if not isinstance(i, ItemInstance)])
                layouts.append(dict(seed=seed,tier=tier,theme=theme,rooms=[asdict(r) for r in layout.rooms],
                    tiles=layout.terrain.tiles,monsters=[asdict(m) for m in layout.monsters],objects=[asdict(o) for o in layout.objects]))
                rows.append(dict(tier=tier,theme=theme,seed=seed,roll_attempts=attempts,
                    item_levels=sorted({i.item_level for i in items if isinstance(i,ItemInstance)}),**counts(items)))
    return dict(cases=rows, total=counts(all_items), unrelated=unrelated, layouts=layouts)


def controlled(base, cls, enhancement):
    g = Simulation(cls, 2020, start='town', progression=Progression(20))
    item = generate_item(base, Rarity.RARE, 20, Random(20))
    item = replace(item, enhancement_level=enhancement, modifiers=item_modifiers(base,item.affixes,enhancement))
    g.items.inventory.add(item); g._command(EquipItem(item.id))
    stats = g.player.stats.derived
    g.start_training();g.training.start(permanent=True)
    g.world.visible = lambda *args: True
    g.enemies = [Entity(1, 'F20 immortal dummy', g.player.x+16, g.player.y,
        CharacterStats(Stats(max_health=1e9, attack_power=0, movement_speed=0)),monster_id='training_dummy')]
    g.player.stats.resource = stats.max_resource / 2
    start_resource = g.player.stats.resource
    g.skills.mechanics.emit = g.emit
    for tick in range(600):
        if cls == 'mage':
            if tick % 30 == 0: g._command(CastSkill('fireball',1))
        else:
            if tick == 0: g._command(Attack(1))
        g.tick()
    incoming = calculate_damage(DamageRequest(1,0,DamageType.PHYSICAL,0,can_crit=False),
        Stats(attack_power=20), stats, Random(20)).amount
    costs = []; current = item
    while current.enhancement_level < 5:
        costs.append(asdict(enhancement_cost(current))); current = enhanced_item(current)
    return dict(base=base,class_id=cls,level=20,item_level=20,rarity=item.rarity,enhancement=enhancement,
        affixes=[asdict(a) for a in item.affixes],effective_stats=asdict(stats),
        training=asdict(g.training.view),resource_start=start_resource,resource_end=g.player.stats.resource,
        physical_20_hit=incoming, sale=sell_price(item),salvage=dict(salvage_yield(item)),
        enhancement_costs=costs,plus5_base_stats=[asdict(m) for m in item_view(current).base_stats])


def timings():
    items = tuple(item_view(replace(generate_item(id,Rarity.RARE,20,Random(n)),id=f'{n}-{id}'))
        for n in range(1000) for id in (tuple(BASE_ITEMS)[n % len(BASE_ITEMS)],))
    def measure(call, repeats=5):
        values=[]
        for _ in range(repeats):
            start=perf_counter();call();values.append((perf_counter()-start)*1000)
        return dict(median_ms=median(values),max_ms=max(values))
    game=Simulation(start='town')
    state=game.snapshot()
    return dict(tooltip_labels_1000=measure(lambda:[(v.base_name,tuple(modifier_label(m) for m in v.base_stats),tuple(v.stats.items())) for v in items]),
        comparison_1000=measure(lambda:[compare_item(state.base_stats,state.primary_stat,state.intrinsic_modifiers,state.equipment,v,v.slot,class_id=state.class_id) for v in items]),
        generate_1000=measure(lambda:[generate_item(tuple(BASE_ITEMS)[n % len(BASE_ITEMS)],Rarity.RARE,20,Random(n)) for n in range(1000)]),
        sort_filter_1000=measure(lambda:organized_items(items,sort='name',text='a')),
        merchant_fixed_3=measure(lambda:[generate_item(o.base_id,Rarity.COMMON,1,Random(20)) for o in OFFERS if o.category=='equipment']),
        views_1000=measure(lambda:[item_view(replace(generate_item(tuple(BASE_ITEMS)[n % len(BASE_ITEMS)],Rarity.RARE,20,Random(n)),id=str(n))) for n in range(1000)]))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    if args.output.exists():raise ValueError('Refusing existing evidence')
    natural=sample(); legacy=sample(True)
    assert natural == sample()
    assert natural['unrelated'] == legacy['unrelated']
    assert natural['layouts'] == legacy['layouts']
    assert set(PAIRS) <= natural['total']['bases'].keys()
    comparisons=[]
    for cls in ('warrior','ranger','mage','knight'):
        for new, old in PAIRS.items():
            for enhancement in (0,5):
                pair=[controlled(id,cls,enhancement) for id in (old,new)]
                assert pair == [controlled(id,cls,enhancement) for id in (old,new)]
                assert pair[0]['affixes']==pair[1]['affixes']
                assert pair[0]['sale']==pair[1]['sale'] and pair[0]['salvage']==pair[1]['salvage']
                assert pair[0]['enhancement_costs']==pair[1]['enhancement_costs']
                comparisons.append(dict(new=new,old=old,class_id=cls,enhancement=enhancement,arms=pair))
    # Same-type interval splitting preserves all downstream equipment draws.
    assert natural['total']['total_equipment']==legacy['total']['total_equipment']
    assert natural['total']['rarities']==legacy['total']['rarities']
    assert natural['total']['sets']==legacy['total']['sets']
    assert natural['total']['slots']==legacy['total']['slots']
    changed_cases=sum(a!=b for a,b in zip(natural['cases'],legacy['cases']))
    result=dict(natural=natural,legacy=legacy,comparisons=comparisons,
        rng=dict(exact_non_equipment=True,exact_maps=True,changed_equipment_cases=changed_cases,
            equipment_count_delta=natural['total']['total_equipment']-legacy['total']['total_equipment']),
        performance=timings(),note='Natural map/drop generation only; deaths are invoked directly. Initialized 10s rank-one training comparisons; no overall balance claim.')
    args.output.parent.mkdir(parents=True,exist_ok=True)
    with args.output.open('x') as file:json.dump(result,file,indent=2);file.write('\n')
    print(json.dumps(dict(total=natural['total'],rng=result['rng'],performance=result['performance'])))


if __name__=='__main__':main()
