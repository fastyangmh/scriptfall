"""Initialized F16 encounters, exact replays and bounded-state performance.

Writes only a new evidence file; no original player data or release artifacts.
"""
import argparse
import json
from pathlib import Path
from random import Random
from time import perf_counter
from unittest.mock import patch
from statistics import median
import subprocess
import types
import sys

from scriptfall.game.simulation import Simulation, STEP
from scriptfall.game.progression import Progression, XP_TABLE
from scriptfall.game.dungeon.world import WorldObject
from scriptfall.game.dungeon.maps import TileMap, Tile
from scriptfall.game.dungeon.generation import MonsterPlacement
from scriptfall.game.dungeon.objectives import DungeonObjective
from scriptfall.game.monsters.spawning import spawn_monster
from scriptfall.game.monsters.ai import Brain
from scriptfall.game.commands import Attack, CastSkill, Evade, Stop
import scriptfall.game.dungeon.navigation as nav

AFFIXES=('volatile','warden','pursuer','arcane_zone')
CLASSES=('warrior','ranger','summoner','knight','assassin')


def fixture(cls, ids=(), boss=False):
    g=Simulation(cls,16,start='town',progression=Progression(20))
    w=g.world;w.kind='dungeon'
    w.terrain=TileMap(18,14,16,tuple(tuple(Tile.WALL if x in (0,17) or y in (0,13) else Tile.FLOOR for x in range(18)) for y in range(14)))
    w.discovered={(x,y) for y in range(14) for x in range(18)}
    w.objects={'exit':WorldObject('exit','exit','Exit',(16,12),'locked')}
    g.player.x,g.player.y=w.terrain.center((7,7))
    g.enemies=[spawn_monster(101,MonsterPlacement('grave_warden' if boss else 'skeleton',(9,7),0,level=40,tier=3,elite_modifiers=ids),w.terrain)]
    e=g.enemies[0];g._enemy_id=e.id;g.ai.brains[e.id]=Brain((e.x,e.y))
    w.objective=DungeonObjective('purge',w.run,1);w.objective.remaining={101}
    w.objective.boss_id=101 if boss else None
    g.rng=Random(16)
    return g,e


def encounter(cls,ids=(),boss=False,reference=None,phase1=False,evade=False):
    g,e=fixture(cls,ids,boss)
    if reference is not None:g.ai=reference()
    if phase1:
        # Controlled Phase-1-only comparison, not a production gameplay switch.
        g.ai.boss_phase=lambda *args:False
    initial_xp=sum(XP_TABLE[:g.progression.level-1])+g.progression.xp
    totals={'dealt':0.,'received':0.,'minion_received':0.}
    original=g._record_damage
    def record(event):
        key='received' if event.target_id==0 else 'dealt' if event.target_id in {enemy.id for enemy in g.enemies} else 'minion_received'
        totals[key]+=event.amount
        original(event)
    g._record_damage=record
    attack_requests={};damage=g.enemy_damage
    def incoming(source,dtype,multiplier=1,target=None,*,direct=True):
        category='cleave' if direct and multiplier==2 else 'direct' if direct else 'volatile' if source.hp<=0 else 'arcane_zone'
        attack_requests[category]=attack_requests.get(category,0)+1
        return damage(source,dtype,multiplier,target=target,direct=direct)
    g.enemy_damage=incoming
    peak_hazards=peak_effects=0;mechanics={};previous=set();cost=0;dead_tick=None
    with patch('scriptfall.game.dungeon.navigation.find_path',wraps=nav.find_path) as search:
        for tick in range(2400):
            visible=g._visible_enemies()
            if tick%6==0 and (boss or tick>=300):
                if cls=='summoner' and not g.minions.owned:g.commands.submit(CastSkill('summon_guard'))
                if cls=='knight' and g.skills.cooldowns.get('shield_guard',0)<=0:g.commands.submit(CastSkill('shield_guard',direction=(e.x-g.player.x,e.y-g.player.y)))
                hazards=g.snapshot().hazards
                danger=next((h for h in hazards if ((g.player.x-h.position[0])**2+(g.player.y-h.position[1])**2)**.5<=h.radius),None)
                if evade and danger and g.evade.charges and not g.evade.active:
                    g.commands.submit(Evade(0,1 if g.player.y<130 else -1))
                elif visible:
                    target=min(visible,key=lambda x:(g.player.distance(x),x.id))
                    g.commands.submit(Attack(target.id))
            start=perf_counter();g.tick();cost+=perf_counter()-start
            active={s.id for enemy in g.enemies for s in enemy.effects if s.id.startswith(('warden_','pursuer_','boss_'))}
            active.update(h.label for h in g.snapshot().hazards)
            for id in active-previous:mechanics[id]=mechanics.get(id,0)+1
            previous=active
            peak_hazards=max(peak_hazards,len(g.snapshot().hazards))
            peak_effects=max(peak_effects,sum(len(x.effects) for x in g.enemies))
            if e.hp<=0 and dead_tick is None:dead_tick=tick;g.commands.submit(Stop())
            if g.player.hp<=0 or (dead_tick is not None and tick-dead_tick>=120):break
        searches=search.call_count
    receipt=dict(class_id=cls,affixes=ids,boss=boss,mode='prior' if reference else 'phase1' if phase1 else 'full',policy='visible-warning Evade' if evade else 'attack/standard class skills',
        seed=16,seconds=round((tick+1)*STEP,6),damage_dealt=round(totals['dealt'],6),damage_received=round(totals['received'],6),minion_damage_received=round(totals['minion_received'],6),
        player_deaths=g.events.count('player_died'),enemy_deaths=g.events.count('enemy_died'),boss_kills=g.events.count('boss_killed'),
        evades=g.events.count('evade_started'),avoided=g.events.count('evade_dodged'),guarded=g.events.count('knight_guarded'),
        objective_progress=g.world.objective.progress,objective_completed=g.world.objective.completed,xp=sum(XP_TABLE[:g.progression.level-1])+g.progression.xp-initial_xp,loot_objects=len(g.items.ground),
        mechanics=mechanics,damage_attempts=attack_requests,peak_hazards=peak_hazards,peak_effects=peak_effects,path_searches=searches,completed=e.hp<=0)
    g.enemies.clear();g.clear_navigation()
    receipt['retained_after_cleanup']=dict(brains=len(g.ai.brains),routes=len(g.navigator.routes),ground=len(getattr(g.ai,'ground_effects',{})))
    return receipt,cost/(tick+1)*1000


def performance(ids=(),boss=False,phase2=False):
    g,e=fixture('warrior',ids,boss)
    g.player.hp=g.player.max_hp
    e.cooldown=1000
    g.player.stats.health=1e9
    # Stationary distant target inside perception; no player combat decisions.
    g.player.x,g.player.y=g.world.terrain.center((5,7))
    if phase2:e.hp=e.max_hp/2
    peak=peak_effects=peak_hazards=0
    with patch('scriptfall.game.dungeon.navigation.find_path',wraps=nav.find_path) as search:
        start=perf_counter()
        for _ in range(600):
            g.tick();peak=max(peak,len(g.ai.ground_effects))
            peak_effects=max(peak_effects,sum(len(enemy.effects) for enemy in g.enemies))
            peak_hazards=max(peak_hazards,len(g.ai.hazards(g)))
        elapsed=(perf_counter()-start)/600*1000
        searches=search.call_count
    g.enemies.clear();g.clear_navigation()
    return dict(ms_per_step=elapsed,searches=searches,peak_ground=peak,peak_effects=peak_effects,peak_hazards=peak_hazards,retained=[len(g.ai.brains),len(g.ai.ground_effects),len(g.navigator.routes)])


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise ValueError('Refusing to overwrite evidence')
    # Read-only source reference; no checkout, index changes or artifact rebuild.
    old=types.ModuleType('f16_reference_ai');sys.modules[old.__name__]=old
    source=subprocess.check_output(['git','show','HEAD:src/scriptfall/game/monsters/ai.py'],text=True)
    exec(compile(source,'reference_ai','exec'),old.__dict__)
    # Compatibility only for current simulation teardown, no old behavior changes.
    old.MonsterAI.reset=lambda self,game:self.brains.clear()
    old.MonsterAI.enemy_died=lambda *args:None
    cases=[];timings=[]
    specs=[(cls,(id,),False,None,False,cls=='assassin') for cls in CLASSES for id in AFFIXES]
    specs += [('warrior',pair,False,None,False,False) for pair in (('volatile','pursuer'),('warden','arcane_zone'),('pursuer','arcane_zone'))]
    specs += [(cls,(),True,ref,only,cls=='assassin') for cls in CLASSES for ref,only in ((old.MonsterAI,False),(None,True),(None,False))]
    for spec in specs:
        receipt,ms=encounter(*spec);replay,_=encounter(*spec)
        assert receipt==replay,(receipt,replay)
        cases.append(receipt);timings.append(ms)
    perf={}
    for label,ids,boss,phase in [('baseline',('armored',),False,False),*((id,(id,),False,False) for id in AFFIXES),('combined',('warden','arcane_zone'),False,False),('boss_phase1',(),True,False),('boss_phase2',(),True,True)]:
        runs=[performance(ids,boss,phase) for _ in range(5)]
        perf[label]={**runs[0],'ms_per_step':median(r['ms_per_step'] for r in runs)}
    evidence=dict(fixture='seed 16; initialized level-20 rank-one starters; no equipment, attributes or Paragon; elite level40/tier3; existing boss level40/tier3; elites wait 5s before attacking to activate affixes; 40s cap plus 2s after source death; not natural progression',exact_replay=True,cases=cases,simulation_ms_per_step=timings,performance=perf)
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(evidence,indent=2)+'\n')
    print(f'{len(cases)} exact controlled replays; {len(perf)} performance scenarios')


if __name__=='__main__':main()
