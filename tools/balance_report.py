"""Offline factual build and challenge measurements; never tunes or ranks builds."""
import argparse
from dataclasses import replace
import json
from pathlib import Path
from random import Random
import tempfile
from uuid import UUID
import scriptfall
from scriptfall.game.items.generation import generate_item
from scriptfall.game.items.models import Rarity
from scriptfall.game.items.slots import EquipmentSlot
from scriptfall.persistence.mappers import SaveState, RunRecord, now, restore
from scriptfall.scripting.runtime import ScriptRuntime

BUILDS = {
    'whirlwind': ('warrior', 'whirlwind_echo', 'whirlwind'),
    'defensive': ('warrior', 'iron_fortress', 'war_cry'),
    'crit': ('ranger', 'splitting_arrows', 'basic_shot'),
    'aoe': ('ranger', 'storm_of_arrows', 'rain_of_arrows'),
    'fire': ('mage', 'twin_flame', 'fireball'),
    'frost': ('mage', 'frozen_heart', 'frost_nova'),
}


def benchmark_state(class_id, power=None):
    """Declared generated level-37 equipment fixture; no live combat mutation."""
    power = power or {'warrior': 'whirlwind_echo', 'ranger': 'splitting_arrows', 'mage': 'twin_flame', 'rogue': 'assassins_edge', 'martial_artist': 'flowing_fists'}[class_id]
    bases = {'helmet':'iron_helmet', 'chest':'plate_chest', 'gloves':'leather_gloves',
             'boots':'travel_boots', 'amulet':'silver_amulet', 'ring_1':'copper_ring', 'ring_2':'copper_ring',
             'weapon':{'warrior':'iron_sword','ranger':'short_bow','mage':'oak_staff','rogue':'iron_sword','martial_artist':'iron_sword'}[class_id],
             'offhand':'wooden_shield' if class_id != 'mage' else 'arcane_focus'}
    from scriptfall.game.items.definitions import BASE_ITEMS
    # Resolve documented base names against current catalog.
    for slot, base in list(bases.items()):
        if base not in BASE_ITEMS:
            bases[slot] = next(b.id for b in BASE_ITEMS.values() if EquipmentSlot(slot) in b.allowed_slots)
    equipment = []
    for index, (slot, base) in enumerate(bases.items()):
        item = generate_item(base, Rarity.LEGENDARY if slot != 'offhand' or class_id != 'ranger' else Rarity.RARE,
            37, Random(100 + index), class_id=class_id if slot != 'offhand' or class_id != 'ranger' else None,
            power_weights=((power, 1),) if slot != 'offhand' or class_id != 'ranger' else None)
        equipment.append((EquipmentSlot(slot), item))
    stamp = now()
    run = RunRecord(str(UUID(int=2, version=4)), 1, 123, class_id, stamp, stamp, True, True,
                    tier=7, level_at_start=20, level_at_completion=20)
    return SaveState(str(UUID(int=1, version=4)), 'Benchmark fixture', class_id, stamp, stamp,
        123, 1, 1, (), tuple(equipment), runs=(run,), level=20)


def training_measurement(style):
    class_id, power, skill = BUILDS[style]
    game = restore(benchmark_state(class_id, power))
    scriptfall.bind(game)
    from scriptfall.game.town import NPCS
    game.player.x, game.player.y = NPCS['town:dummy'].position
    scriptfall.world.start_training()
    game.tick()
    for tick in range(599):
        if tick % 6 == 0:
            dummy = scriptfall.world.training_dummy()
            if dummy:
                if scriptfall.player.skill_ready(skill):
                    definition = next(s.definition for s in scriptfall.player.skills() if s.id == skill)
                    if definition.targeting in ('around_player', 'self'):
                        scriptfall.player.cast(skill)
                    elif definition.targeting == 'position':
                        scriptfall.player.cast(skill, position=dummy.position)
                    else:
                        scriptfall.player.cast(skill, dummy)
                else:
                    scriptfall.player.attack(dummy)
        game.tick()
    t = game.training.view
    return dict(build=style, scenario='single zero-armor dummy', damage=round(t.damage, 4),
                hits=t.hits, criticals=t.criticals, duration=t.duration, dps=round(t.dps, 4))


def campaign(class_id, theme='ashen_catacombs', challenge=1, max_ticks=40000, *, salvage=False):
    state = benchmark_state(class_id)
    # Declared history unlocks the measured Trial through ordinary load rules.
    if challenge > 1:
        history = tuple(replace(state.runs[0], id=str(UUID(int=n+2, version=4)),
            number=n+1, challenge=n) for n in range(1, challenge))
        state = replace(state, runs=state.runs + history, entered_runs=challenge, completed_runs=challenge)
    game = restore(state)
    scriptfall.bind(game)
    source = Path('scripts/examples/08_full_bot.py').read_text().replace('RUN_LIMIT = 3', 'RUN_LIMIT = 1').replace(
        'world.enter_dungeon(tier=max(world.available_dungeon_tiers()))',
        f"world.enter_challenge({challenge}, theme='{theme}')")
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / 'controller.py'
        path.write_text(source)
        runtime = ScriptRuntime(path, game.logs.append)
        last_event = 0
        dungeon_seed = None
        damage = received = 0
        drops = {'Rare':0, 'Legendary':0}
        levels = []
        for tick in range(max_ticks):
            if tick % 6 == 0:
                runtime.update(game.ticks)
            game.tick()
            for e in game.events.views():
                if e.id <= last_event:
                    continue
                last_event = e.id
                if e.type == 'dungeon_entered': dungeon_seed = e.data['seed']
                if e.type == 'enemy_damaged': damage += e.data['amount']
                if e.type == 'player_damaged': received += e.data['amount']
                if e.type == 'item_dropped':
                    if e.item.rarity in drops: drops[e.item.rarity] += 1
                    levels.append(e.item.item_level)
            if game.world.completed_runs > state.completed_runs or game.world.failed_run_number or runtime.last_error:
                break
    from scriptfall.game.crafting import salvage_yield
    income = {m:sum(salvage_yield(i)[m] for i in game.items.inventory.items()) for m in game.crafting.balances}
    clear_ticks = game.ticks
    material_before = dict(game.crafting.balances)
    if salvage and game.world.kind == 'town':
        from scriptfall.game.town import NPCS
        game.player.x, game.player.y = NPCS['town:blacksmith'].position
        # Explicit offline controller action, never an implicit engine rule.
        for item in scriptfall.player.inventory():
            scriptfall.player.salvage(item)
            game.tick()
    material_income = {m: game.crafting.balances[m] - material_before[m] for m in material_before}
    result = dict(class_id=class_id, theme=theme, challenge=challenge, seed=dungeon_seed, completed=game.world.completed_runs > state.completed_runs,
                ticks=clear_ticks, salvage_ticks=game.ticks-clear_ticks, damage=round(damage,4), damage_received=round(received,4),
                deaths=game.events.count('player_died'), rare_drops=drops['Rare'], legendary_drops=drops['Legendary'],
                item_levels=levels, potential_salvage_income=income, material_income=material_income,
                script_error=runtime.last_error,
                stop_reason='script_error' if runtime.last_error else 'completed' if game.world.completed_runs > state.completed_runs else 'failed_run' if game.world.failed_run_number else 'tick_limit')
    if not result['completed'] or runtime.last_error:
        from tools.failure_context import failure_context
        result['failure_context'] = failure_context(game, runtime)
    return result, game


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--campaigns', action='store_true')
    parser.add_argument('--salvage', action='store_true', help='Explicitly salvage all carried campaign loot in the offline fixture')
    parser.add_argument('--challenge', type=int, choices=range(1,11), default=1)
    args = parser.parse_args()
    result = {'fixture':'level 20; nine generated level-37 items; character seed 123; one completed normal Tier 7 run',
              'campaign_prior_trials':list(range(1,args.challenge)), 'campaign_next_seed':123+args.challenge,
              'training':[training_measurement(style) for style in BUILDS]}
    if args.campaigns:
        result['campaigns'] = [campaign(c,t,args.challenge,salvage=args.salvage)[0] for t in ('ashen_catacombs','infernal_crypt') for c in ('warrior','ranger','mage')]
    content = json.dumps(result, indent=2)
    if args.output: args.output.write_text(content+'\n')
    print(content)


if __name__ == '__main__':
    main()
