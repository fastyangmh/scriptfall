"""Bounded F17 public-runtime melee/ranged/Summoner traversal fixtures."""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
from unittest.mock import patch
import scriptfall
from scriptfall.game.dungeon.generation import DungeonConfig
from scriptfall.game.progression import Progression
from scriptfall.game.simulation import Simulation
from scriptfall.scripting.runtime import ScriptRuntime
import scriptfall.game.dungeon.navigation as navigation
import scriptfall.game.dungeon.pathfinding as paths
from tools.f17_measurements import THEMES, OBJECTIVES


def scenario(theme, cls, seed, objective, directory):
    g=Simulation(cls,seed,start='town',progression=Progression(20),dungeon_config=DungeonConfig(objective=objective))
    source=Path('scripts/examples/08_full_bot.py').read_text().replace('RUN_LIMIT = 3','RUN_LIMIT = 1')
    source=source.replace('tier=max(world.available_dungeon_tiers())',f'tier=1, theme={theme!r}')
    if cls=='summoner':
        from tools.f4_measurements import configure
        configure(g,('spirit_bolt','summon_guard','summon_spirit'))
        source=source.replace('    _last_enemy_position = enemy.position', '''    if len(player.minions()) < 2 and player.skill_ready('summon_guard'):
        player.cast('summon_guard')
        return
    if len(player.minions()) < 3 and player.skill_ready('summon_spirit'):
        player.cast('summon_spirit')
        return
    player.focus_minions(enemy)
    _last_enemy_position = enemy.position''')
    path=Path(directory)/'policy.py';path.write_text(source)
    scriptfall.bind(g);runtime=ScriptRuntime(path,g.logs.append)
    counts=dict(searches=0,failed=0,heap_pops=0,explored_cells=0,all_astar_heap_pops=0,
                successful_path_cost=0,peak_routes=0,peak_waypoints=0)
    explored = None
    original=navigation.find_path;pop=paths.heappop
    def search(*args,**kwargs):
        nonlocal explored
        explored=set()
        try:
            result=original(*args,**kwargs)
            counts['explored_cells']+=len(explored)
        finally:
            explored=None
        counts['searches']+=1
        counts['failed']+=not bool(result)
        if result:counts['successful_path_cost']+=len(result)-1
        return result
    def counted(queue):
        value=pop(queue)
        counts['all_astar_heap_pops']+=1
        if explored is not None:
            counts['heap_pops']+=1
            explored.add(value[2])
        return value
    minion_damage=damage=received=0;last_id=0;final=None
    started=perf_counter()
    with patch.object(navigation,'find_path',search),patch.object(paths,'heappop',counted):
        for tick in range(30000):
            if tick%6==0:runtime.update(g.ticks)
            g.tick()
            counts['peak_routes']=max(counts['peak_routes'],len(g.navigator.routes))
            counts['peak_waypoints']=max(counts['peak_waypoints'],sum(len(r.points) for r in g.navigator.routes.values()))
            if g.world.objective:final=g.world.objective.view()
            for event in g.events.views():
                if event.id<=last_id:continue
                last_id=event.id
                if event.type=='enemy_damaged':
                    damage+=event.data['amount']
                    if event.source_id and event.source_id<=-100:minion_damage+=event.data['amount']
                if event.type=='player_damaged':received+=event.data['amount']
            if g.world.completed_runs or g.world.failed_run_number or runtime.last_error:break
    receipt=dict(theme=theme,class_id=cls,seed=seed,objective=objective,ticks=tick+1,
        completed=g.world.completed_runs==1,deaths=g.events.count('player_died'),script_error=runtime.last_error,
        objective_completions=g.events.count('objective_completed'),progress=final.progress if final else None,
        required=final.required if final else None,damage=round(damage,6),received=round(received,6),
        minion_damage=round(minion_damage,6),navigation=counts,elapsed_ms=(perf_counter()-started)*1000)
    if not receipt['completed']:
        from tools.failure_context import failure_context
        receipt['failure_context']=failure_context(g,runtime)
        receipt['recent_logs']=list(g.logs)[-20:]
    receipt['retained_after_return']=dict(routes=len(g.navigator.routes),brains=len(g.ai.brains),ground=len(g.ai.ground_effects),minions=len(g.minions.owned))
    return receipt


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise ValueError('Refusing to overwrite evidence')
    results=[]
    with TemporaryDirectory(prefix='scriptfall-f17-') as directory:
        for theme in THEMES:
            for index,cls in enumerate(('warrior','ranger','summoner')):
                for seed in (7,42):
                    result=scenario(theme,cls,seed,OBJECTIVES[index],directory)
                    results.append(result)
                    print(theme,cls,seed,result['completed'],result['ticks'],flush=True)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(dict(fixture='Initialized level20/tier1 bare rank-one starters, Summoner adds Spirit; maintained full bot; 30000 tick cap, ordinary fog/doors/collision/combat; no entity relocation or roster removal',cases=results),indent=2)+'\n')
    assert all(r['completed'] and not r['deaths'] and not r['script_error'] and r['objective_completions']==1 for r in results)
    assert all(r['minion_damage']>0 for r in results if r['class_id']=='summoner')
    assert all(not any(r['retained_after_return'].values()) for r in results)


if __name__=='__main__':main()
