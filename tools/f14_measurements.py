"""Initialized deterministic Evade comparisons and bounded simulation costs."""
import argparse
import json
from time import perf_counter
from pathlib import Path
from statistics import median
from scriptfall.game.commands import Attack, Evade
from scriptfall.game.models import Entity
from scriptfall.game.stats import CharacterStats, Stats
from scriptfall.game.progression import Progression
from scriptfall.game.simulation import Simulation, STEP
from scriptfall.game.skills import DamageType

CLASSES=('warrior','knight','barbarian','assassin','ranger')


def fixture(class_id):
    g=Simulation(class_id,7,progression=Progression(20))
    from scriptfall.game.monsters.definitions import MONSTERS
    from scriptfall.game.difficulty import monster_modifiers
    definition=MONSTERS['skeleton_archer']
    g.enemies=[]
    for i in range(8):
        stats=CharacterStats(definition.stats);stats.recalculate(monster_modifiers(40,7))
        stats.health=stats.derived.max_health
        g.enemies.append(Entity(i+1,definition.name,110+(i%2)*16,49+(i//2)*32,
            stats,reach=definition.attack_range,monster_id=definition.id,
            detection_range=definition.detection_range,level=40,dungeon_tier=7))
    return g


def encounter(class_id,policy):
    g=fixture(class_id);attempts=accepted=0;utilization=0;cost=0
    totals={'received':0.0,'damage':0.0}
    original=g._record_damage
    def record(event):
        if event.target_id==0:totals['received']+=event.amount
        elif event.source_id==0:totals['damage']+=event.amount
        original(event)
    g._record_damage=record
    for tick in range(1800):
        visible=g._visible_enemies()
        if tick%6==0:
            target=min(visible,key=lambda e:(g.player.distance(e),e.id),default=None)
            if target:g.commands.submit(Attack(target.id))
            # Offline comparison policy uses only ordinary public cooldown/position facts.
            threatening=min((e for e in visible if e.hp>0 and g.player.distance(e)<=e.reach
                and e.cooldown<=STEP),key=lambda e:e.id,default=None)
            if policy and threatening and g.evade.charges and not g.evade.active:
                dx,dy=g.player.x-threatening.x,g.player.y-threatening.y
                if dx or dy:
                    attempts+=1;g.commands.submit(Evade(-dy,dx))
        utilization+=g.evade.charges<2
        before=g.events.count('evade_started')
        start=perf_counter();g.tick();cost+=perf_counter()-start
        if g.events.count('evade_started')>before:accepted+=1
        if g.player.hp<=0 or not any(e.hp>0 for e in g.enemies):break
    assert g.progression.level==20, g.progression.level
    duration=(tick+1)*STEP
    rejected=attempts-accepted
    return dict(class_id=class_id,policy='conservative' if policy else 'none',
        completion=not any(e.hp>0 for e in g.enemies),failure='death' if g.player.hp<=0 else 'time limit' if any(e.hp>0 for e in g.enemies) else None,
        damage_dealt=round(totals['damage'],6),damage_received=round(totals['received'],6),deaths=g.events.count('player_died'),
        evades_attempted=attempts,evades_accepted=accepted,evades_rejected=rejected,
        attacks_avoided=g.events.count('evade_dodged'),charges_consumed=accepted,
        recharge_utilization=round(utilization/(tick+1),6),duration_seconds=round(duration,6)),cost/(tick+1)*1000


def performance(use_evade,dense=False):
    g=fixture('warrior');g.player.stats=CharacterStats(Stats(max_health=1e9))
    g.enemies[0].reach=g.enemies[1].reach=1e6
    if dense:
        # 64 hostile direct hits each tick, no retained attack-ID history.
        g.enemies[0].stats=CharacterStats(Stats(max_health=650,attack_power=0,movement_speed=0,critical_chance=0))
    start=perf_counter()
    for tick in range(1200):
        g.evade.advance(STEP)
        if use_evade and tick%240==0:g._command(Evade(1 if tick%480==0 else -1,0))
        if dense:
            for _ in range(64):g.enemy_damage(g.enemies[0],DamageType.PHYSICAL)
    return (perf_counter()-start)/1200*1000


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise ValueError('Refusing to overwrite evidence')
    cases=[];timings=[]
    for cls in CLASSES:
        for policy in (False,True):
            result,ms=encounter(cls,policy);replay,_=encounter(cls,policy)
            assert result==replay,(result,replay)
            cases.append(result);timings.append(dict(class_id=cls,policy=result['policy'],mean_tick_ms=ms))
    perf={}
    for dense in (False,True):
        none=median(performance(False,dense) for _ in range(5))
        evade=median(performance(True,dense) for _ in range(5))
        perf['dense_hits' if dense else 'timer_actions']=dict(no_evade_ms_per_tick=none,evade_ms_per_tick=evade,delta_ms=evade-none)
    evidence=dict(fixture='initialized level-20 rank-one starters, no gear/attributes/Paragon; seed 7; eight canonical level-40 Tier-7 Skeleton Archers in the fixed combat room (unchanged stats/timing), 30s limit; not natural progression',
        exact_replay=True,cases=cases,simulation_timings=timings,performance=perf)
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(evidence,indent=2)+'\n')
    print(json.dumps(evidence,indent=2))


if __name__=='__main__':main()
