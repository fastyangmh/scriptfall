"""Bounded F4 public strategies and isolated save/preset fixtures."""
from collections import defaultdict
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
import scriptfall
from scriptfall.application import Application
from scriptfall.game.simulation import Simulation
from scriptfall.game.progression import Progression
from scriptfall.scripting.api import PlayerAPI
from scriptfall.scripting.runtime import ScriptRuntime

SOURCE = '''from scriptfall import player, world
from math import dist
last_focus = None

def update():
    global last_focus
    if world.in_town():
        entrance=world.entrance()
        if world.can_interact(entrance): world.enter_dungeon(tier=TIER)
        else: player.move_to(*entrance.position)
        return
    enemy=world.nearest_enemy()
    if enemy:
        for skill, kind, cap in SUMMONS:
            if sum(m.type==kind for m in player.minions())<cap and len(player.minions())<3 and player.skill_ready(skill):
                player.cast(skill)
                return
        if player.minions() and last_focus!=enemy.id:
            player.focus_minions(enemy)
            last_focus=enemy.id
        if 'spirit_ward' in [s.id for s in player.skills()] and player.skill_ready('spirit_ward') and player.hp_percent<70:
            player.cast('spirit_ward')
        player.attack(enemy)
        if player.hp_percent<45 and player.potion_count():player.use_consumable()
        return
    if player.minions() and last_focus is not None:
        player.regroup_minions()
        last_focus=None
    for door in world.doors():
        if door.state=='closed' and world.can_interact(door):
            player.interact(door)
            return
    if world.exit_available():
        exit=world.exit()
        if world.can_interact(exit):world.exit_dungeon()
        elif world.path_to(*exit.position):player.move_to(*exit.position)
        else:player.explore()
    else:player.explore()
'''


def configure(game, slots):
    api=PlayerAPI(game.snapshot,game.commands.submit)
    for slot, skill in enumerate(slots):
        if not any(v.id==skill and v.rank for v in api.available_skills()):api.learn_skill(skill)
        api.equip_skill(skill,slot)
    game.tick()
    game.skills.validate_build()


def encounter(label, level, slots, summons, tier, directory):
    g=Simulation('summoner',123,start='town',progression=Progression(level))
    configure(g, slots)
    path=Path(directory)/f'{label}.py'
    path.write_text(SOURCE.replace('TIER',str(tier)).replace('SUMMONS',repr(summons)))
    scriptfall.bind(g);runtime=ScriptRuntime(path,g.logs.append)
    facts=defaultdict(float);seen=0;peak=0;callback=simulation=0
    initial_level=g.progression.level
    for tick in range(30000):
        if tick%6==0:
            begin=perf_counter();runtime.update(g.ticks);callback+=perf_counter()-begin
        begin=perf_counter();g.tick();simulation+=perf_counter()-begin
        peak=max(peak,len(g.minions.owned))
        for event in g.events.views():
            if event.id<=seen:continue
            if event.type in ('enemy_damaged','training_hit'):
                facts['minion_damage' if event.source_id and event.source_id<=-100 else 'player_damage']+=event.data['amount']
            if event.type=='player_damaged':facts['player_damage_taken']+=event.data['amount']
            if event.type=='minion_damaged':facts['minion_damage_taken']+=event.data['amount']
            if event.type in ('player_died','minion_died','minion_summoned','minion_order'):facts[event.type]+=1
            if event.type=='minion_order':facts[event.data['order']+'_orders']+=1
            if event.type=='skill_cast':facts['resource_spent']+=g.skills.definition(event.data['skill_id']).resource_cost
            seen=max(seen,event.id)
        if runtime.last_error or g.world.failed_run_number or g.world.completed_runs:break
    for key in ('player_died','minion_died','minion_damage','player_damage','player_damage_taken','minion_damage_taken','resource_spent','minion_summoned','focus_orders','regroup_orders'):
        facts[key] += 0
    result=dict(label=label,fixture='fresh level 1' if level==1 else f'initialized level {level}; legal rank-one slots; no gear',
        slots=slots,tier=tier,ticks=tick+1,completed=bool(g.world.completed_runs),
        failure='callback error' if runtime.last_error else 'combat death' if g.world.failed_run_number else 'tick limit' if not g.world.completed_runs else '',
        error=runtime.last_error,metrics=dict(facts),resummons=max(0,facts['minion_summoned']-peak),peak_minions=peak,
        final_minions=len(g.minions.owned),final_enemy_count=len(g.enemies),minion_plans=g.minions.plans,
        stat_refreshes=g.minions.stat_refreshes,callback_seconds=callback,simulation_seconds=simulation, callback_ms_per_call=callback*1000/(tick//6+1), simulation_ms_per_tick=simulation*1000/(tick+1),
        initial_level=initial_level,final_level=g.progression.level)
    assert not runtime.last_error,result
    assert peak<=3
    return result


def presets(directory):
    app=Application.open(Path(directory)/'preset.db',new=True,class_id='summoner',log=lambda _:None)
    g=app.simulation;g.grant_xp(100+140,'initialized level-3 fixture')
    api=PlayerAPI(g.snapshot,g.commands.submit)
    api.save_build_preset('Guard');g.tick();a=g.presets.records[0]
    api.learn_skill('summon_spirit');api.equip_skill('summon_spirit',1);g.tick()
    api.save_build_preset('Spirit');g.tick();b=g.presets.records[1]
    for recipe in (a,b,a):api.apply_build_preset(recipe.id);g.tick();assert tuple(g.skills.slots)==recipe.skill_slots
    api.cast('summon_guard');g.tick();assert g.minions.owned
    assert app.close()
    app=Application.open(Path(directory)/'preset.db',log=lambda _:None)
    assert not app.simulation.minions.owned and tuple(app.simulation.skills.slots)==a.skill_slots
    app.close()
    return dict(preset_A_B_A=True,save_reload=True,transient_minions_restored=0)


def main():
    target=Path('build/validation/batch-f4');target.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(prefix='scriptfall-f4-') as directory:
        results=[encounter('fresh',1,('spirit_bolt','summon_guard'),(('summon_guard','guard',2),),1,directory),
            encounter('guard',10,('spirit_bolt','summon_guard','bound_vigor','spirit_ward'),(('summon_guard','guard',2),),1,directory),
            encounter('mixed',10,('spirit_bolt','summon_guard','summon_spirit','spirit_training'),(('summon_guard','guard',1),('summon_spirit','spirit',2)),1,directory),
            encounter('high',40,('spirit_bolt','summon_guard','summon_spirit','spirit_training'),(('summon_guard','guard',1),('summon_spirit','spirit',2)),7,directory)]
        comparisons=[encounter('guard_no_summons',10,('spirit_bolt','summon_guard','bound_vigor','spirit_ward'),(),1,directory),
            encounter('mixed_no_summons',10,('spirit_bolt','summon_guard','summon_spirit','spirit_training'),(),1,directory)]
        output=dict(encounters=results,comparisons=comparisons,presets=presets(directory))
    (target/'measurements.json').write_text(json.dumps(output,indent=2)+'\n')
    for r in results:print(r['label'],r['completed'],r['failure'],r['metrics'],flush=True)
    assert all(r['completed'] for r in results[:3]),results

if __name__=='__main__':main()
