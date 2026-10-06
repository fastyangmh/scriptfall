"""Disposable F23 controlled encounters, natural Trial sample and bounded timing."""
import argparse
from collections import Counter
from dataclasses import replace
import json
from pathlib import Path
from statistics import median
from unittest.mock import patch
from tools import f18_measurements as f18, balance_report as balance
from scriptfall.game.commands import ExitDungeon
from scriptfall.game.dungeon.mutators import apply_enemy, reward_bonus, reward_percent, select
from scriptfall.game.monsters.spawning import spawn_monster
from scriptfall.game.dungeon.generation import MonsterPlacement
from scriptfall.game.progression import Progression
from scriptfall.game.simulation import STEP

PROFILES = ((), ('ironclad',), ('drought','thin_vials'),
            ('relentless','elite_vanguard','restless_ground'))
CLASSES = ('warrior','ranger','summoner','knight','barbarian','assassin')


def controlled(cls, ids, performance=False, kinds=f18.IDS):
    original = f18.initialized
    holders=[]; metrics=Counter()
    def initialize(*args, **kwargs):
        g=original(*args, **kwargs)
        g.progression=Progression(40);g.skills.level=40;g.player.level=40
        g.player.stats.set_level_modifiers(g.progression.growth(cls))
        g.player.hp=g.player.max_hp
        g.world.objective.boss_defeated=True  # Room-only Purge fixture: external boss prerequisite satisfied.
        from scriptfall.game.dungeon.world import WorldObject
        g.world.objects['exit']=WorldObject('exit','exit','Exit',g.world.terrain.cell(g.player.x,g.player.y),'locked')
        g.world.mutator_ids=ids;g.sync_effect_stats()
        for e in g.enemies:
            placement=MonsterPlacement(e.monster_id,g.world.terrain.cell(e.x,e.y),0,
                level=36,tier=7,challenge=1,elite_modifiers=e.elite_modifiers)
            e.stats=apply_enemy(spawn_monster(e.id,placement,g.world.terrain),ids).stats
            e.level=36;e.dungeon_tier=7
        g.skills.mechanics.measure=lambda key,value:metrics.update({key:value})
        tick=g.tick
        def measured_tick():
            gain=min(g.player.stats.derived.max_resource-g.player.stats.resource,
                     g.player.stats.derived.resource_regeneration*STEP)
            metrics['ordinary_regeneration']+=max(0,gain)
            tick()
        g.tick=measured_tick
        holders.append(g)
        return g
    with patch.object(f18,'initialized',initialize):
        row,ms=f18.combat(cls,kinds,('warden','arcane_zone'),performance=performance)
    g=holders[0]
    row.update(mutators=ids,reward_percent=reward_percent(ids),potions=g.events.count('consumable_used'),
               resources={k:round(v,6) for k,v in metrics.items()},
               base_combat_xp=g.world.mutator_base_xp,
               outcome='combat_defeat' if row['player_deaths'] else 'completion' if row['purge_complete'] else 'time_limit')
    if row['purge_complete'] and not row['player_deaths']:
        portal=next(o for o in g.world.objects.values() if o.kind=='exit')
        g.player.x,g.player.y=g.world.terrain.center(portal.cell)
        g.commands.submit(ExitDungeon());g.tick()
        facts=[e.data for e in g.events.views() if e.type=='mutator_reward']
        row['completion_bonus']=facts[-1]['bonus'] if facts else 0
        assert row['completion_bonus']==reward_bonus(row['base_combat_xp'],ids)
    else:row['completion_bonus']=0
    g.world.town();g.sync_effect_stats()
    row['retained_after_cleanup'].update(mutators=len(g.world.mutator_ids),base_xp=g.world.mutator_base_xp)
    assert not any(row['retained_after_cleanup'].values())
    return row,ms


def natural(seed,theme):
    benchmark=balance.benchmark_state; restore=balance.restore; observed={}
    def state(cls):return replace(benchmark(cls),seed=seed)
    def load(*args,**kwargs):
        g=restore(*args,**kwargs); emit=g.emit
        def record(type,*args,**kwargs):
            if type=='dungeon_entered':
                observed.update(mutators=g.world.mutator_ids,objective=g.world.objective.kind if g.world.objective else 'boss_hunt')
            emit(type,*args,**kwargs)
        g.emit=record
        return g
    with patch.object(balance,'benchmark_state',state),patch.object(balance,'restore',load):
        row,g=balance.campaign('warrior',theme)
    row.update(observed)
    row['outcome']='completion' if row['completed'] else 'combat_defeat' if row['deaths'] else 'time_limit'
    return row


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    if args.output.exists():raise ValueError('Refusing existing evidence')
    rows=[]
    for cls in CLASSES:
        for ids in PROFILES:
            row,_=controlled(cls,ids);replay,_=controlled(cls,ids)
            assert row==replay,(cls,ids)
            rows.append(row)
    perf={}
    for ids in (PROFILES[0],PROFILES[1],PROFILES[3]):
        runs=[controlled('warrior',ids,True) for _ in range(3)]
        assert all(r[0]==runs[0][0] for r in runs)
        perf['+'.join(ids) or 'none']={**runs[0][0],'median_simulation_ms_per_step':median(r[1] for r in runs)}
    themes=('ashen_catacombs','infernal_crypt','winding_ossuary','ember_halls')
    samples=[natural(seed,themes[seed%4]) for seed in range(12)]
    frequencies=Counter(id for row in samples for id in row['mutators'])
    combos=Counter('+'.join(row['mutators']) or 'none' for row in samples)
    selection=Counter(id for seed in range(256) for id in select(seed,7,1))
    data=dict(fixture='Initialized level40, rank-one free starters, no gear/attributes/Paragon, fixed seed16 combat RNG and seed42 discovered room, Purge, four F18 monsters level36/tier7/Trial1; first enemy Warden+Arcane. Same maintained F18 attack/Guard/summon/Evade policy and 40s cap. Potion use zero under this policy. Elite composition tested separately on natural layouts. 10s performance fixture uses immortal stationary player. Natural sample uses unchanged maintained full-bot Warrior level20/generated level37 gear Trial1 policy, 40000-tick cap. No human balance inference.',
              exact_replays=True,controlled=rows,performance=perf,natural=samples,
              natural_frequencies=dict(frequencies),natural_combinations=dict(combos),selection_256=dict(selection))
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(data,indent=2)+'\n')
    print(f'{len(rows)} controlled exact replays; {len(perf)} dense performance cases; {len(samples)} natural Trial runs')


if __name__=='__main__':main()
