"""Paired Phase 3 economy and deadline probes; declared legal initialized builds.

Can run against an archived Phase 2 source tree through PYTHONPATH. No production
legacy switch or damage mutation; only precombat fixture setup is changed.
"""
import argparse
from dataclasses import asdict, replace
import json
import os
from pathlib import Path
import platform
from random import Random
import resource
from tempfile import TemporaryDirectory
from time import perf_counter
import scriptfall
from scriptfall.game.commands import UpgradeSkill
from scriptfall.game.difficulty import xp_reward
from scriptfall.game.enhancement import enhanced_item
from scriptfall.game.items.generation import generate_item
from scriptfall.game.monsters.definitions import MONSTERS
from scriptfall.game.progression import XP_TABLE
from scriptfall.persistence.mappers import restore
from scriptfall.scripting.runtime import ScriptRuntime
from tools.build_fixtures import BUILDS, prepare

SELECTED = ('warrior_whirlwind', 'ranger_aoe', 'mage_frost', 'rogue_trap', 'martial_spirit')
THEMES = ('ashen_catacombs', 'infernal_crypt')


def summary(values):
    if not values:
        return None
    values = sorted(values)
    return dict(samples=len(values), mean_ms=sum(values)/len(values)*1000,
                p50_ms=values[len(values)//2]*1000, p95_ms=values[int((len(values)-1)*.95)]*1000,
                p99_ms=values[int((len(values)-1)*.99)]*1000, max_ms=values[-1]*1000)


def initialize(name, trial=0, level=40):
    assert level in (20, 40) and (not trial or level == 40)
    game, _, state = prepare(name)
    if trial:
        history = tuple(replace(state.runs[0], id=f'00000000-0000-4000-8000-{n+100:012d}',
                               number=n+1, challenge=n) for n in range(1, trial))
        state = replace(state, runs=state.runs+history, entered_runs=trial, completed_runs=trial)
        game = restore(state)
    if level == 40:
        game.grant_xp(sum(XP_TABLE), 'declared level-40 density fixture')
    else:
        assert game.progression.level == 20 and game.progression.xp == 0
    for skill in game.skills.slots:
        for _ in range(5-game.skills.ranks[skill]):
            game.commands.submit(UpgradeSkill(skill))
        game.tick()
    # Higher Trials use legal generated source-57 gear enhanced through the
    # existing item constructor. No exceptional stat rolls or combat overrides.
    if trial:
        from scriptfall.game.inventory import Inventory
        for slot, _ in game.items.equipment.items():
            game.items.equipment.unequip(game.items.inventory, slot)
        game.items.inventory = Inventory()
        for index, (slot, original) in enumerate(state.equipment):
            item = generate_item(original.base_id, original.rarity, 57, Random(100+index),
                class_id=game.class_definition.id,
                power_weights=((original.legendary_power_id, 1),) if original.legendary_power_id else None)
            for _ in range(5): item = enhanced_item(item)
            game.items.inventory.add(item)
            game.items.equipment.equip(game.items.inventory, item.id, slot)
        game.player.stats.set_equipment_modifiers(game.items.equipment.modifiers())
    game.skills.validate_build()
    game.player.hp = game.player.max_hp
    game.player.stats.resource = game.player.stats.derived.max_resource
    return game


def strategy(name, tier, trial, theme, seed):
    entry = f'world.enter_challenge({trial},theme="{theme}",seed={seed})' if trial else f'world.enter_dungeon(tier={tier},theme="{theme}",seed={seed})'
    source = Path('scripts/examples', name+'.py').read_text().replace(
        'world.enter_dungeon(tier=max(world.available_dungeon_tiers()))', entry)
    # Controlled fixed gear and no potions. Collect existing currencies through
    # public observations/commands between fights, identically before and after.
    source = source.replace('if equip_upgrade():', 'if False:  # fixed fixture gear')
    return source + '''
_combat_update = update
def update():
    if not world.in_town() and not world.enemies():
        drops = (*world.gold_drops(), *world.material_drops())
        for item in sorted(drops, key=lambda i: (dist(player.position, i.position), i.id)):
            if dist(player.position, item.position) <= player.pickup_range:
                player.pickup(item)
                return
            path = world.path_to(*item.position)
            if path:
                player.move_to(*path[-1])
                return
    _combat_update()
'''


def scenario(name, theme, seed, tier=10, trial=0, equipment_set=None, level=40):
    game = initialize(name, trial, level)
    if equipment_set:
        from scriptfall.game.items.sets import EQUIPMENT_SETS, generate_set_piece
        for index,piece in enumerate(EQUIPMENT_SETS[equipment_set].pieces):
            item=generate_set_piece(equipment_set,piece.id,57,Random(300+index))
            for _ in range(5):item=enhanced_item(item)
            game.items.inventory.add(item)
            game.items.equipment.equip(game.items.inventory,item.id)
        game.player.stats.set_equipment_modifiers(game.items.equipment.modifiers())
        game.player.hp=game.player.max_hp
        game.player.stats.resource=game.player.stats.derived.max_resource
    game.seed = seed
    scriptfall.bind(game)
    source = strategy(name, tier, trial, theme, seed)
    equipment = [dict(slot=str(slot), base=item.base_id, level=item.item_level,
                      enhancement=item.enhancement_level, power=item.legendary_power_id,
                      set_id=item.set_id, affixes=[asdict(a) for a in item.affixes])
                 for slot, item in game.items.equipment.items()]
    initial_runs = game.world.completed_runs
    initial_gold = game.economy.wallet.gold
    initial_xp = sum(XP_TABLE[:game.progression.level-1])+game.progression.xp
    last_id = game.events.views()[-1].id if game.events.views() else 0
    gold = nominal_xp = deaths = potion_uses = kills = 0
    damage_dealt = damage_received = resource_decreases = 0
    previous_resource = game.player.stats.resource
    materials = {}
    rarities = {}
    levels = []
    updates, callbacks = [], []
    peaks = dict(enemies=0, living=0, summons=0, hazards=0, events=0, logs=0, effects=0)
    initial_population = None
    started = perf_counter()
    with TemporaryDirectory(prefix='scriptfall-density-') as directory:
        path = Path(directory)/'strategy.py'; path.write_text(source)
        runtime = ScriptRuntime(path, game.logs.append)
        for tick in range(60000):
            if tick % 6 == 0:
                before = perf_counter(); runtime.update(); callbacks.append(perf_counter()-before)
            before = perf_counter(); game.tick(); updates.append(perf_counter()-before)
            resource_decreases += max(0, previous_resource-game.player.stats.resource)
            previous_resource = game.player.stats.resource
            if game.world.layout and initial_population is None:
                initial_population = len(game.world.layout.monsters)
            peaks['enemies'] = max(peaks['enemies'], len(game.enemies))
            peaks['living'] = max(peaks['living'], sum(e.hp > 0 for e in game.enemies))
            peaks['summons'] = max(peaks['summons'], sum(b.summons for b in game.ai.brains.values()))
            peaks['hazards'] = max(peaks['hazards'], len(game.snapshot().hazards))
            peaks['events'] = max(peaks['events'], len(game.events.views()))
            peaks['logs'] = max(peaks['logs'], len(game.logs))
            peaks['effects'] = max(peaks['effects'], sum(len(e.effects) for e in game.enemies))
            for event in game.events.views():
                if event.id <= last_id: continue
                last_id = event.id
                if event.type == 'enemy_died':
                    enemy = event.data['enemy']; kills += 1
                    nominal_xp += xp_reward(MONSTERS[enemy.monster_id].xp, enemy.level, 7 if trial else tier, bool(enemy.elite))
                elif event.type == 'gold_dropped': gold += event.data['item'].amount
                elif event.type == 'material_dropped':
                    item = event.data['item']; materials[item.material_id] = materials.get(item.material_id, 0)+item.quantity
                elif event.type == 'item_dropped':
                    item = event.data['item']; levels.append(item.item_level)
                    rarity = 'Set' if item.set_id else item.rarity
                    rarities[rarity] = rarities.get(rarity, 0)+1
                elif event.type == 'consumable_used': potion_uses += 1
                elif event.type == 'player_died': deaths += 1
                elif event.type == 'enemy_damaged': damage_dealt += event.data['amount']
                elif event.type == 'player_damaged': damage_received += event.data['amount']
            if game.world.completed_runs > initial_runs or game.world.failed_run_number or runtime.last_error:
                break
    simulated = (tick+1)/60
    wallet_income = game.economy.wallet.gold - initial_gold
    return dict(build=name, class_id=game.class_definition.id, theme=theme, seed=seed, tier=7 if trial else tier,
        trial=trial, equipment_set=equipment_set, active_set_thresholds=[b.pieces for b in scriptfall.player.active_set_bonuses()], initialized_level=level, legal_initialized_fixture=True, equipment=equipment,
        ranks=dict(game.skills.ranks), slots=list(game.skills.slots), unspent_points=game.skills.skill_points,
        consumable_policy='No potions; fixed equipment, currency pickup between fights',
        completed=game.world.completed_runs > initial_runs, deaths=deaths, kills=kills,
        nominal_xp=nominal_xp, retained_xp=sum(XP_TABLE[:game.progression.level-1])+game.progression.xp-initial_xp, gold_available=gold, wallet_income=wallet_income,
        gold_available_per_minute=gold*60/simulated, wallet_income_per_minute=wallet_income*60/simulated,
        materials_available=materials, materials_collected=dict(game.crafting.balances),
        items=len(levels), rarities=rarities, item_level_range=[min(levels),max(levels)] if levels else None,
        potion_usage=potion_uses,potion_cost=potion_uses*15, simulation_seconds=simulated,
        damage_dealt=damage_dealt,damage_received=damage_received,
        observed_resource_decreases=resource_decreases,
        initial_population=initial_population, peaks=peaks, simulation_update=summary(updates),
        script_callback=summary(callbacks), script_error=runtime.last_error, script_deadline_seconds=.1,
        wall_seconds=perf_counter()-started, hp=game.player.hp, town_cleanup=dict(
            town=game.world.kind=='town', brains=len(game.ai.brains), hazards=len(game.snapshot().hazards)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline', action='store_true')
    parser.add_argument('--smoke', action='store_true')
    parser.add_argument('--set', action='store_true',help='Two additional legal Stormforged Trial-15 fixtures')
    parser.add_argument('--lower',action='store_true',help='Five legal level-20 tier-3 economy/build samples')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    tasks = [(n,t,123,10,0) for n in SELECTED for t in THEMES]
    tasks += [(SELECTED[0],t,7,8,0) for t in THEMES]
    if not args.baseline:
        tasks += [(n,THEMES[i%2],7 if trial==11 else 123,7,trial)
                  for trial in (11,15) for i,n in enumerate(SELECTED)]
    if args.set: tasks=[(SELECTED[0],theme,123,7,15,'stormforged') for theme in THEMES]
    if args.smoke: tasks = [(SELECTED[0],THEMES[0],123,7,15)]
    if args.lower:
        assert not (args.baseline or args.smoke or args.set)
        tasks=[(name,THEMES[i%2],123,3,0,None,20) for i,name in enumerate(SELECTED)]
    results = []
    args.output.parent.mkdir(parents=True, exist_ok=True)
    for task in tasks:
        result = scenario(*task); results.append(result)
        print(task, result['completed'], result['simulation_seconds'], result['script_error'], flush=True)
        args.output.write_text(json.dumps(dict(host=platform.platform(),python=platform.python_version(),
            source=str(scriptfall.__file__),load=os.getloadavg(),headless=True,
            peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
            results=results),indent=2)+'\n')
    assert all(r['completed'] and not r['script_error'] for r in results), 'See outcomes; no damage/budget bypass allowed'


if __name__ == '__main__': main()
