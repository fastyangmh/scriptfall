"""Disposable initialized F18 combat and natural spawn sanity receipts."""
import argparse
from collections import Counter
import json
from pathlib import Path
from statistics import median
from time import perf_counter
from unittest.mock import patch
from tools.f16_measurements import fixture
from scriptfall.game.commands import Attack, CastSkill, Evade, Stop
from scriptfall.game.dungeon.generation import DungeonGenerator, MonsterPlacement
from scriptfall.game.dungeon.objectives import DungeonObjective
from scriptfall.game.monsters.archetypes import IDS, WEIGHTS
from scriptfall.game.monsters.ai import Brain
from scriptfall.game.monsters.spawning import spawn_monster
from scriptfall.game.progression import XP_TABLE
from scriptfall.game.simulation import STEP
import scriptfall.game.dungeon.navigation as nav

AFFIXES=('volatile','warden','pursuer','arcane_zone')
CLASSES=('warrior','ranger','summoner','knight','barbarian','assassin')


def initialized(cls, kinds, affixes=(), theme='ashen_catacombs'):
    g,_=fixture(cls)
    g.enemies=[];g.clear_navigation()
    cells=((9,7),(10,8),(9,9),(11,7),(11,9),(10,10),(8,9))
    for i,kind in enumerate(kinds):
        e=spawn_monster(101+i,MonsterPlacement(kind,cells[i],0,level=20,tier=3,elite_modifiers=affixes if i==0 else ()),g.world.terrain)
        g.enemies.append(e);g.ai.brains[e.id]=Brain((e.x,e.y))
    g._enemy_id=100+len(kinds)
    g.world.objective=DungeonObjective('purge',g.world.run,len(kinds))
    g.world.objective.remaining={e.id for e in g.enemies}
    # Real generated room geometry for the mixed theme fixtures. Fixtures move
    # all actors to legal initialized room cells and deliberately open doors.
    if len(kinds)==4 and kinds==IDS:
        layout=DungeonGenerator(42,theme=theme,tier=3).generate()
        room=next(r for r in layout.rooms if r.id not in (layout.start_room,layout.boss_room))
        g.world.terrain=layout.terrain;g.world.objects={}
        g.world.discovered={(x,y) for y in range(layout.terrain.height) for x in range(layout.terrain.width)}
        positions=((room.x+2,room.y+2),(room.x+3,room.y+2),(room.x+2,room.y+3),(room.x+3,room.y+3))
        g.player.x,g.player.y=layout.terrain.center((room.x+1,room.y+1))
        for e,cell in zip(g.enemies,positions):
            e.x,e.y=layout.terrain.center(cell);g.ai.brains[e.id]=Brain((e.x,e.y))
    return g


def combat(cls,kinds,affixes=(),theme='ashen_catacombs',performance=False):
    g=initialized(cls,kinds,affixes,theme)
    if performance:g.player.stats.health=1e9
    xp_before=sum(XP_TABLE[:g.progression.level-1])+g.progression.xp
    totals=Counter();attempts=Counter();actions=Counter();activations=Counter()
    record=g._record_damage
    def damage(event):
        totals['received' if event.target_id==0 else 'dealt' if event.target_id in {e.id for e in g.enemies} else 'minion_received']+=event.amount
        record(event)
    g._record_damage=damage
    incoming=g.enemy_damage
    def enemy_damage(source,dtype,multiplier=1,target=None,*,direct=True):
        attempts['direct_heavy' if direct and multiplier==2 else 'direct' if direct else 'hazard']+=1
        return incoming(source,dtype,multiplier,target,direct=direct)
    g.enemy_damage=enemy_damage
    peak_ground=peak_effects=peak_support=peak_routes=0
    previous=set();cost=0;completed_at=None
    with patch('scriptfall.game.dungeon.navigation.find_path',wraps=nav.find_path) as search:
        for tick in range(600 if performance else 2400):
            if not performance and tick>=300 and tick%6==0:
                visible=g._visible_enemies()
                if cls=='summoner' and not g.minions.owned:
                    g.commands.submit(CastSkill('summon_guard'));actions['summon_guard']+=1
                if visible:
                    target=min(visible,key=lambda e:(g.player.distance(e),e.id))
                    if cls=='knight' and g.skills.cooldowns.get('shield_guard',0)<=0:
                        g.commands.submit(CastSkill('shield_guard',direction=(target.x-g.player.x,target.y-g.player.y)));actions['shield_guard']+=1
                    danger=next((h for h in g.snapshot().hazards if ((g.player.x-h.position[0])**2+(g.player.y-h.position[1])**2)**.5<=h.radius and h.remaining<=.3),None)
                    if danger and g.evade.charges and not g.evade.active:
                        g.commands.submit(Evade(0,1 if g.player.y<130 else -1));actions['evade']+=1
                    else:g.commands.submit(Attack(target.id));actions['attack']+=1
            start=perf_counter();g.tick();cost+=perf_counter()-start
            active={h.label for h in g.snapshot().hazards}
            active.update(s.id for e in g.enemies for s in e.effects if s.id.startswith(('keeper_','warden_','pursuer_')))
            active.update('skirmisher_reposition' for b in g.ai.brains.values() if b.tactical_goal is not None)
            for label in active-previous:activations[label]+=1
            previous=active
            peak_ground=max(peak_ground,len(g.ai.ground_effects))
            peak_effects=max(peak_effects,sum(len(e.effects) for e in g.enemies))
            peak_support=max(peak_support,sum(len(ids) for ids in g.ai.supported.values()))
            peak_routes=max(peak_routes,len(g.navigator.routes))
            if all(e.hp<=0 for e in g.enemies) and completed_at is None:
                completed_at=tick;g.commands.submit(Stop())
            if g.player.hp<=0 or (completed_at is not None and tick-completed_at>=120):break
        searches=search.call_count
    receipt=dict(class_id=cls,monsters=kinds,affixes=affixes,theme=theme,seconds=round((tick+1)*STEP,6),
        actions=dict(actions),activations=dict(activations),damage_attempts=dict(attempts),damage={k:round(v,6) for k,v in totals.items()},
        player_deaths=g.events.count('player_died'),enemy_deaths=g.events.count('enemy_died'),evades=g.events.count('evade_started'),
        dodged=g.events.count('evade_dodged'),guarded=g.events.count('knight_guarded'),
        xp=sum(XP_TABLE[:g.progression.level-1])+g.progression.xp-xp_before,loot=len(g.items.ground),
        purge_progress=g.world.objective.progress,purge_complete=g.world.objective.completed,
        path_searches=searches,peak_ground=peak_ground,peak_effects=peak_effects,peak_support=peak_support,peak_routes=peak_routes)
    g.enemies.clear();g.clear_navigation()
    receipt['retained_after_cleanup']=dict(brains=len(g.ai.brains),routes=len(g.navigator.routes),ground=len(g.ai.ground_effects),support=len(g.ai.supported),minions=len(g.minions.owned))
    assert not any(receipt['retained_after_cleanup'].values())
    return receipt,cost/(tick+1)*1000


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
    if args.output.exists():raise ValueError('Refusing to overwrite evidence')
    specs=[(cls,(id,),(), 'ashen_catacombs') for cls in CLASSES for id in IDS]
    specs += [(cls,IDS,(),theme) for cls in ('warrior','ranger','summoner') for theme in ('ashen_catacombs','winding_ossuary','ember_halls')]
    specs += [('warrior',(id,),(affix,), 'ashen_catacombs') for id in IDS for affix in AFFIXES]
    specs += [('knight',('ossuary_brute','cinder_hexer'),(), 'ashen_catacombs'),('warrior',('crypt_keeper','skeleton','zombie','fallen'),('warden',),'ashen_catacombs')]
    rows=[];timings=[]
    for spec in specs:
        row,ms=combat(*spec);replay,_=combat(*spec);assert row==replay,spec
        rows.append(row);timings.append(ms)
    perf={}
    for label,kinds,affixes in [(id,(id,),()) for id in IDS]+[('mixed',IDS,()),('keeper_many',('crypt_keeper','skeleton','zombie','fallen','skeleton','zombie','fallen'),()),('hexer_arcane',('cinder_hexer',),('arcane_zone',)),('pursuer_skirmisher',('bone_skirmisher',),('pursuer',))]:
        runs=[combat('warrior',kinds,affixes,performance=True) for _ in range(3)]
        assert all(r[0]==runs[0][0] for r in runs)
        perf[label]={**runs[0][0], 'median_simulation_ms_per_step':median(r[1] for r in runs)}
    natural={}
    for theme in WEIGHTS:
        counts=Counter();elite_counts=Counter();total=0
        for tier in (1,3,8):
            for seed in range(24):
                layout=DungeonGenerator(seed,tier=tier,theme=theme).generate()
                assert layout==DungeonGenerator(seed,tier=tier,theme=theme).generate()
                for m in layout.monsters:
                    total+=1
                    if m.monster_id in IDS:
                        counts[m.monster_id]+=1
                        if m.elite:elite_counts[m.monster_id]+=1
        assert all(counts[id]>0 for id in IDS)
        natural[theme]=dict(maps=72,total_enemies=total,archetypes=dict(counts),elite_archetypes=dict(elite_counts))
    evidence=dict(fixture='Seed16, level20 rank-one starters; enemy level20/tier3. Policies wait5s then visible attacks, .3s-warning Evade, Knight Guard, Summoner Guard. Mixed fixtures seed42 initialized generated rooms with open doors/discovery. 40s cap. Performance10s immortal stationary player, no player policy. No natural progression balance claim.',
                  exact_replays=True,cases=rows,simulation_ms_per_step=timings,performance=perf,natural_spawn=dict(seeds=list(range(24)),tiers=[1,3,8],themes=natural))
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(evidence,indent=2)+'\n')
    print(f'{len(rows)} controlled fixtures and exact replays; {len(perf)} performance cases; 288 natural maps')


if __name__=='__main__':main()
