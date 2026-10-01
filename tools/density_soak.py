"""Bounded dense-combat save/reload and presentation lifecycle soak."""
import argparse
from dataclasses import replace
import gc
import json
import os
from pathlib import Path
import resource
import subprocess
from tempfile import TemporaryDirectory
from time import perf_counter
import scriptfall
from scriptfall.application import Application
from scriptfall.persistence.mappers import RunRecord, now
from scriptfall.scripting.runtime import ScriptRuntime
from scriptfall.ui.editor import CodeEditor
from scriptfall.ui.presentation import Presentation
from tools.density_scenarios import initialize, strategy, THEMES
from tools.economy_scenarios import approach
from scriptfall.game.commands import BuyItem, SellItem, EnhanceItem
from scriptfall.game.economy import sell_price
from scriptfall.game.town import NPCS


def town_transactions(app):
    """Spend earned rewards using production services; no balance grants."""
    game = app.simulation
    scriptfall.bind(game)
    approach(app, NPCS['town:merchant'])
    sold = 0
    if len(game.items.inventory.items()) >= game.items.inventory.capacity:
        item = game.items.inventory.items()[0]
        sold = sell_price(item)
        game.commands.submit(SellItem(item.id, game.economy.sequence)); app.tick()
        assert all(i.id != item.id for i in game.items.inventory.items())
    before = game.economy.wallet.gold
    ids = {i.id for i in game.items.inventory.items()}
    game.commands.submit(BuyItem('iron_helmet', game.economy.sequence)); app.tick()
    bought = next(i for i in game.items.inventory.items() if i.id not in ids)
    assert game.economy.wallet.gold == before-30
    approach(app, NPCS['town:blacksmith'])
    scrap = game.crafting.balances['scrap']
    game.commands.submit(EnhanceItem(bought.id, game.economy.sequence)); app.tick()
    assert game.items.inventory.get(bought.id).enhancement_level == 1
    assert game.crafting.balances['scrap'] == scrap-2
    approach(app, NPCS['town:merchant'])
    game.commands.submit(SellItem(bought.id, game.economy.sequence)); app.tick()
    assert all(i.id != bought.id for i in game.items.inventory.items())
    assert game.economy.wallet.gold == before-38  # 30 buy + 10 enhance - 2 sale
    return dict(bought=1,enhanced=1,sold=1,net_gold_cost=38,scrap_cost=2,
                inventory_capacity_sale=sold,fixture_currency_grants=False)


def initialized_state(app, name='warrior_whirlwind', trial=15):
    game=initialize(name,trial)
    stamp=now()
    history=tuple(RunRecord(f'00000000-0000-4000-8000-{n+200:012d}',n+1,123,
        game.class_definition.id,stamp,stamp,True,True,tier=7,level_at_start=40,
        level_at_completion=40,challenge=n) for n in range(trial))
    return replace(app.state, class_id=game.class_definition.id,seed=123,level=40,experience=0,
        inventory=(),equipment=game.items.equipment.items(),skill_points=game.skills.skill_points,
        skill_ranks=tuple(sorted(game.skills.ranks.items())),skill_slots=tuple(game.skills.slots),
        runs=history,entered_runs=trial,completed_runs=trial)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--iterations',type=int,default=8)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--services',action='store_true',help='Buy/enhance/sell using earned rewards between combat runs')
    args=parser.parse_args()
    assert 2 <= args.iterations <= 20
    started=perf_counter(); records=[]
    with TemporaryDirectory(prefix='scriptfall-density-soak-') as directory:
        path=Path(directory)/'save.db'
        app=Application.open(path,new=True,log=lambda _:None)
        state=initialized_state(app)
        app.repository.save(state); app.database.close()
        app=Application.open(path,log=lambda _:None)
        scene=Presentation(app.preferences,audio=False)
        script=Path(directory)/'strategy.py'
        for index in range(args.iterations):
            game=app.simulation; scriptfall.bind(game)
            starting_tick=game.ticks
            theme=THEMES[index%2]
            trial=15 if index%4>=2 else 0
            source=strategy('warrior_whirlwind',10,trial,theme,7 if index%2 else 123)
            script.write_text(source)
            editor=CodeEditor(script); editor.insert('# lifecycle probe\n'); editor.save()
            exact_bytes=script.read_bytes()
            editor=CodeEditor(script); assert editor.text.encode()==exact_bytes
            runtime=ScriptRuntime(script,game.logs.append)
            initial_runs=game.world.completed_runs
            death=index%4==3
            peaks=dict(enemies=0,effects=0,corpses=0,actors=0,events=0,logs=0)
            for tick in range(60000):
                if tick%6==0: runtime.update()
                app.tick()
                if death and tick==180:
                    game.player.hp=0  # Declared death branch only; never a clear fixture.
                if tick%3==0: scene.update(game.snapshot(),False)
                for key,value in dict(enemies=len(game.enemies),effects=len(scene.effects),
                    corpses=len(scene.corpses),actors=len(scene.actors),events=len(game.events.views()),
                    logs=len(game.logs)).items(): peaks[key]=max(peaks[key],value)
                if game.world.completed_runs>initial_runs or game.world.failed_run_number or runtime.last_error: break
            assert not runtime.last_error,runtime.last_error
            assert (game.world.completed_runs>initial_runs) != death
            runtime.stop()
            assert runtime.reload()  # Repeat runtime module lifecycle against unchanged bytes.
            runtime.stop()
            scene.update(game.snapshot(),False)
            assert game.world.kind=='town' and not game.ai.brains and not game.snapshot().hazards
            # Successful return legitimately displays its town healing number.
            assert not scene.corpses and all(e.kind=='number' and e.label.startswith('+') for e in scene.effects)
            for _ in range(60):
                app.tick(); scene.update(game.snapshot(),False)
            assert not scene.effects and not scene.corpses
            services = town_transactions(app) if args.services else None
            assert app.save()
            saved=app.capture()
            iteration_ticks=game.ticks-starting_tick
            app.close(); app=Application.open(path,log=lambda _:None)
            assert replace(app.state,last_played_at=saved.last_played_at)==saved
            assert script.read_bytes()==exact_bytes
            scene.update(app.simulation.snapshot(),False)
            gc.collect()
            current=int(subprocess.check_output(['ps','-o','rss=','-p',str(os.getpid())]))*1024
            record=dict(iteration=index+1,theme=theme,trial=trial,death=death,ticks=iteration_ticks,
                current_rss_bytes=current,peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                peaks=peaks,cleanup=dict(brains=len(app.simulation.ai.brains),hazards=len(app.simulation.snapshot().hazards),
                    effects=len(scene.effects),corpses=len(scene.corpses),actors=len(scene.actors)),
                exact_save_reload=True,script_bytes_preserved=True)
            record['services'] = services
            assert peaks['events']<=512 and peaks['logs']<=100 and peaks['effects']<=128 and peaks['corpses']<=32
            records.append(record); print(json.dumps(record),flush=True)
        app.close()
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(dict(iterations=records,simulation_seconds=sum(r['ticks'] for r in records)/60,
        wall_seconds=perf_counter()-started,memory='ps current RSS distinct from macOS ru_maxrss peak; initialized fixture'),indent=2)+'\n')


if __name__=='__main__':main()
