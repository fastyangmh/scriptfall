"""Controlled level-40 Talent matrix, exact replay and bounded local timings."""
import argparse
from collections import Counter
from dataclasses import asdict
import json
from pathlib import Path
from statistics import median
from time import perf_counter
from tools.f16_measurements import fixture
from tools.f19_measurements import build
from scriptfall.game.classes import CLASSES
from scriptfall.game.commands import CastSkill, Attack, FocusMinions, RegroupMinions, AllocateTalent
from scriptfall.game.progression import Progression
from scriptfall.game.skills import SKILLS
from scriptfall.game.simulation import STEP
from scriptfall.game.stats import StatModifier
from scriptfall.game.talents import NODES, validate_allocations

SLOTS = {
 'warrior': ('cleave','bulwark','pressing_advance','heavy_strike'),
 'ranger': ('binding_arrow','reposition','aimed_shot','spacing_shot'),
 'mage': ('arcane_pulse','flame_wave','thermal_exchange','ice_lance'),
 'rogue': ('poison_blade','quick_strike','finisher','venom_throw'),
 'martial_artist': ('jab','roundhouse','counter','turning_sweep'),
 'summoner': ('summon_guard','summon_spirit','directed_ward','spirit_bolt'),
 'knight': ('sanctuary','shield_guard','judgment','resolve_wave'),
 'barbarian': ('fury_strike','berserk','heavy_swing','fury_surge'),
 'assassin': ('patient_mark','prepared_dart','precision_strike','measured_step'),
}


def allocations(cls,arm):
    paths=tuple(dict.fromkeys(n.path_id for n in NODES.values() if n.class_id==cls))
    a,b=(tuple(n for n in NODES.values() if n.path_id==p) for p in paths)
    chosen={'zero':(), 'A':a+b[:2], 'B':b+a[:2], 'mixed':a[:2]+b[:2]}[arm]
    return tuple(sorted((n.id,1) for n in chosen))


def initialized(cls,arm):
    g,e=fixture(cls,boss=True)
    g.progression=Progression(40);g.skills.level=g.player.level=40;g.skills.skill_points=80
    g.player.stats.set_level_modifiers(g.progression.growth(cls))
    build(g,SLOTS[cls],5)
    g.world.kind='town'
    for node in sorted((NODES[id] for id,_ in allocations(cls,arm)),key=lambda n:n.tier):
        g._command(AllocateTalent(node.id))
        assert g.events.views()[-1].type=='talents_changed',g.logs
    g.world.kind='dungeon'
    e.stats.recalculate(e.stats.modifiers+(StatModifier('max_health',percent=9),))
    e.hp=e.max_hp
    g.player.hp=g.player.max_hp;g.player.stats.resource=g.player.stats.derived.max_resource
    return g


def run(cls,arm,ticks=1800,performance=False,inactive=False):
    g=initialized(cls,arm)
    if performance:
        for actor in (g.player,*g.enemies):
            actor.stats.recalculate(actor.stats.modifiers+(StatModifier('max_health',flat=1e9),))
            actor.hp=actor.max_hp
    initial=dict(seed=16,level=40,rank=5,slots=g.skills.slots,ranks=g.skills.ranks,
        attributes=g.attributes.allocations,paragon=asdict(g.paragon.view()),equipment=[],
        allocation=g.talents.allocations,available=validate_allocations(cls,40,g.talents.allocations),
        encounter='grave_warden level 40 tier 3 x10 HP',enemy_hp=g.enemies[0].hp)
    metrics=Counter();triggers=Counter();casts=Counter();last_id=0
    record=g._record_damage
    def damage(event):
        metrics['damage_received' if event.target_id==0 else 'damage_dealt' if event.target_id>0 else 'minion_received']+=event.amount
        record(event)
    g._record_damage=damage
    g.skills.mechanics.measure=lambda key,value:metrics.update({key:value})
    elapsed=0;outcome='time_limit'
    for tick in range(ticks):
        begin=perf_counter()
        if not inactive and tick%6==0:
            targets=g._visible_enemies()
            if targets:
                target=min(targets,key=lambda e:(g.player.distance(e),e.id))
                if cls=='summoner' and g.minions.owned and tick%120==0:
                    g._command(FocusMinions(target.id) if tick%240==0 else RegroupMinions())
                for id in SLOTS[cls]:
                    if g.skills.cooldowns.get(id,0)>1e-9:continue
                    if id in ('summon_guard','summon_spirit') and any(m.source_skill==id for m in g.minions.owned):continue
                    if id=='counter' and (not g.skills.mechanics.flow or target.cooldown>.2):continue
                    if id=='turning_sweep' and g.skills.mechanics.flow<3 and g.skills.mechanics.talent_counter_remaining<=1e-9:continue
                    if id in ('finisher','venom_throw') and g.skills.mechanics.combo_points<3:continue
                    if id=='directed_ward' and g.minions.owned:
                        g._command(FocusMinions(target.id))
                    definition=g.skills.definition(id)
                    selectors={'target_id':target.id} if definition.targeting in ('single','direction') else {}
                    if definition.targeting=='position':selectors={'position':(g.player.x,g.player.y+(-8 if tick%120<60 else 8))}
                    if id=='prepared_dart' and g.skills.mechanics.mark:selectors={'target_id':g.skills.mechanics.mark.target_id}
                    previous=g.skills.action_sequence
                    g._cast(CastSkill(id,**selectors),report_failure=False)
                    casts[id]+=int(g.skills.action_sequence>previous)
                g.commands.submit(Attack(target.id))
        before=g.player.stats.resource;spent=metrics['resource_spent'];gain=metrics['resource_generated']
        g.tick();elapsed+=perf_counter()-begin
        metrics['resource_regenerated']+=max(0,g.player.stats.resource-before+metrics['resource_spent']-spent-metrics['resource_generated']+gain)
        for event in g.events.views():
            if event.id>last_id and event.type in ('talent_triggered','counter_triggered','combo_finisher','flow_changed','mark_consumed','minion_order','knight_guarded','fury_generated'):
                triggers[event.data.get('node_id',event.type)]+=1
        last_id=g.events.views()[-1].id if g.events.views() else last_id
        if g.events.count('player_died'):outcome='death';break
        if not any(e.hp>0 for e in g.enemies):outcome='completed';break
    row=dict(class_id=cls,arm=arm,initial=initial,
        damage_dealt=round(metrics['damage_dealt'],6),damage_received=round(metrics['damage_received'],6),
        resource_generated=round(metrics['resource_generated'],6),resource_spent=round(metrics['resource_spent'],6),
        resource_regenerated=round(metrics['resource_regenerated'],6),triggers=dict(triggers),casts=dict(casts),
        duration=round((tick+1)*STEP,6),deaths=g.events.count('player_died'),
        potions=g.events.count('consumable_used'),evades=g.events.count('evade_started'),outcome=outcome)
    if performance:row['ms_per_step']=elapsed/(tick+1)*1000
    return row


def controlled_loadouts(cls):
    from unittest.mock import patch
    from tools import f24_measurements as f24
    original_simulation, original_facts = f24.Simulation, f24.facts
    def factory(*args,**kwargs):
        g=original_simulation(*args,**kwargs)
        original_command=g._command
        def command(c):
            from scriptfall.game.commands import SaveBuildPreset, ResetTalents
            if isinstance(c,SaveBuildPreset):
                original_command(ResetTalents())
                for node in sorted((NODES[id] for id,_ in allocations(cls,c.name)),key=lambda n:n.tier):
                    original_command(AllocateTalent(node.id))
                    assert g.events.views()[-1].type=='talents_changed'
            original_command(c)
        g._command=command
        return g
    def facts(g):
        return dict(original_facts(g),talents=g.talents.allocations)
    with patch.object(f24,'Simulation',factory),patch.object(f24,'facts',facts):
        result=f24.controlled_switch(cls)
    for switch in result['switches']:
        expected=result['starting_'+switch['target'].lower()]
        assert switch['after']['talents']==expected['talents']
        assert switch['after']['stats']==switch['preview']['after']
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    if args.output.exists():raise SystemExit('Refusing to overwrite evidence')
    matrix=[run(cls,arm) for cls in CLASSES for arm in ('zero','A','B','mixed')]
    assert matrix==[run(cls,arm) for cls in CLASSES for arm in ('zero','A','B','mixed')]
    for cls in CLASSES:
        rows=[r for r in matrix if r['class_id']==cls]
        fixed=('seed','level','rank','slots','ranks','attributes','paragon','equipment','encounter','enemy_hp')
        assert all(all(r['initial'][key]==rows[0]['initial'][key] for key in fixed) for r in rows)
    perf=[]
    for cls in CLASSES:
        for label,arm,inactive in (('zero','zero',True),('six_points_passive','A',True),('trigger_heavy','B',False),('trigger_zero','zero',False)):
            samples=[run(cls,arm,600,True,inactive)['ms_per_step'] for _ in range(3)]
            perf.append(dict(class_id=cls,workload=label,median_ms=median(samples),samples_ms=samples))
    result=dict(matrix=matrix,performance=perf,loadouts=[controlled_loadouts(cls) for cls in CLASSES],exact_replay=True,
        grant_boundaries={str(level):sum(level>=x for x in (20,24,28,32,36,40)) for level in range(19,41)},
        limitation='Initialized fixtures, fixed rank-five slots per class, bare equipment; not natural progression or human balance/UX acceptance. Six spent points allocate five nodes; six allocated nodes would cost eight and are illegal. Mixed uses four points and both Tier 2 nodes.')
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(dict(cases=len(matrix),outcomes=dict(Counter(r['outcome'] for r in matrix)),deaths=sum(r['deaths'] for r in matrix))))


if __name__=='__main__':main()
