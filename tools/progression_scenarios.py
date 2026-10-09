"""Initialized high-level public-runtime campaigns and factual economy measures.

These fixtures are not natural level-1-to-40 campaigns. Existing production
simulation, script budgets, loot profiles and NPC transaction rules are retained.
"""
from dataclasses import asdict
import json
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory
import time
import scriptfall
from scriptfall.application import Application
from scriptfall.game.commands import EnterDungeon, EnhanceItem, SellItem, BuyItem, UseConsumable
from scriptfall.game.enhancement import enhancement_cost
from scriptfall.game.items.generation import generate_item
from scriptfall.game.items.models import Rarity
from scriptfall.game.progression import XP_TABLE
from scriptfall.game.town import NPCS
from scriptfall.scripting.runtime import ScriptRuntime
from tools.build_fixtures import prepare

SELECTED = ('warrior_burst','ranger_aoe','mage_frost','rogue_trap','martial_spirit')


def scenario(name, tier):
    game, _, _ = prepare(name)
    game.grant_xp(sum(XP_TABLE), 'declared initialized level-40 fixture')
    # Explicit fixture-only refill after growth; production level-up does not refill.
    game.player.hp = game.player.max_hp
    game.player.stats.resource = game.player.stats.derived.max_resource
    scriptfall.bind(game)
    source = Path('scripts/examples', name+'.py').read_text().replace(
        'world.enter_dungeon(tier=max(world.available_dungeon_tiers()))',
        f'world.enter_dungeon(tier={tier})')
    target = game.world.completed_runs+1
    started = time.perf_counter()
    peak_level = 0
    dropped_gold = 0
    generated_item_levels = []
    last_event = game.events.views()[-1].id if game.events.views() else 0
    with TemporaryDirectory(prefix='scriptfall-progression-') as directory:
        path = Path(directory)/'controller.py'; path.write_text(source)
        runtime = ScriptRuntime(path,game.logs.append)
        for tick in range(60000):
            if tick % 6 == 0: runtime.update(game.ticks)
            game.tick()
            peak_level = max([peak_level, *(enemy.level for enemy in game.enemies)])
            for event in game.events.views():
                if event.id <= last_event:
                    continue
                last_event = event.id
                if event.type == 'gold_dropped':
                    dropped_gold += event.data['item'].amount
                elif event.type == 'item_dropped':
                    generated_item_levels.append(event.data['item'].item_level)
            game.skills.validate_build()
            assert game.progression.level == 40 and game.progression.xp == 0
            assert 0 <= game.player.hp <= game.player.max_hp
            if game.world.completed_runs >= target or game.world.failed_run_number or runtime.last_error:
                break
    result = dict(build=name,class_id=game.class_definition.id,tier=tier,level=40,
        initialized=True,equipment_item_level=37,production_tuning=True,
        completed=game.world.completed_runs >= target,ticks=tick+1,
        failed_run=bool(game.world.failed_run_number),script_error=runtime.last_error,
        highest_monster_level=peak_level,hp=game.player.hp,points=game.skills.skill_points,
        gold_dropped=dropped_gold,gold_picked_up=game.economy.wallet.gold,
        generated_item_level_range=(min(generated_item_levels),max(generated_item_levels)) if generated_item_levels else None,
        wall_seconds=time.perf_counter()-started)
    if not result['completed'] or runtime.last_error:
        from tools.failure_context import failure_context
        result['failure_context'] = failure_context(game, runtime)
    assert not runtime.last_error, result
    return result


def service_scenario(class_id):
    with TemporaryDirectory(prefix='scriptfall-high-services-') as directory:
        path=Path(directory)/'save.db'
        app=Application.open(path,new=True,class_id=class_id,log=lambda _:None)
        game=app.simulation
        game.grant_xp(sum(XP_TABLE),'declared initialized fixture')
        item=generate_item('iron_sword',Rarity.RARE,52,Random(123))
        game.items.inventory.add(item)
        game.economy.wallet.gain(10000)
        game.crafting.balances.update(scrap=100,arcane_dust=20)
        game.player.x,game.player.y=NPCS['town:blacksmith'].position
        game.world.discover((game.player.x,game.player.y))
        costs=[]
        for _ in range(5):
            owned=game.items.inventory.get(item.id)
            costs.append(asdict(enhancement_cost(owned)))
            game.commands.submit(EnhanceItem(item.id,game.economy.sequence));app.tick()
        assert game.items.inventory.get(item.id).enhancement_level == 5
        assert game.items.inventory.get(item.id).affixes == item.affixes
        # C3 prospective category ceiling: level-52 Rare total 4,950 -> 3,600.
        assert game.economy.wallet.gold == 6400
        game.player.x,game.player.y=NPCS['town:merchant'].position
        game.world.discover((game.player.x,game.player.y))
        game.commands.submit(SellItem(item.id,game.economy.sequence));app.tick()
        assert game.economy.wallet.gold == 6816
        game.commands.submit(BuyItem('health_potion',game.economy.sequence));app.tick()
        assert game.economy.wallet.gold == 6801
        game.player.hp = game.player.max_hp/2
        before=game.player.hp
        game.commands.submit(UseConsumable());app.tick()
        assert game.player.hp >= before+game.player.max_hp*.3
        app.save(); state=app.state; app.close()
        app=Application.open(path,log=lambda _:None)
        assert app.state.level == 40 and app.state.gold == 6801
        assert app.state.skill_points == state.skill_points
        assert app.state.consumables == state.consumables
        # New-tier run history must persist actual high-level start/completion fields.
        game=app.simulation
        game.commands.submit(EnterDungeon(tier=10));app.tick()
        assert game.world.layout.tier == 10
        game.player.hp=0;app.tick()
        assert app.runs[-1].tier == 10 and app.runs[-1].level_at_start == 40
        app.save(); history=app.state.runs; app.close()
        app=Application.open(path,log=lambda _:None)
        assert app.state.runs == history
        app.close()
        return dict(class_id=class_id,item_level=52,enhancement_costs=costs,
            enhancement_total=3600,sale=416,potion_price=15,saved_gold=6801,
            level40_roundtrip=True,tier10_history_roundtrip=True,initialized=True)


def main():
    results=[]
    for name in SELECTED:
        for tier in (8,9,10):
            result=scenario(name,tier);results.append(result)
            print(name,tier,result['completed'],result['ticks'],flush=True)
    services=[service_scenario(c) for c in ('warrior','ranger','mage','rogue','martial_artist')]
    evidence=dict(campaigns=results,services=services,
        limitation='Initialized level 40 with existing level-37 benchmark gear; no natural 1→40 claim.')
    target=Path('build/validation/progression/high-level.json');target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text(json.dumps(evidence,indent=2)+'\n')
    assert all(r['completed'] for r in results), 'See high-level evidence for balance failures'


if __name__ == '__main__': main()
