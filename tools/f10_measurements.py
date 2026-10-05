"""F10 actual creation starters and declared initialized build measurements.

Seeds and limits are fixed before execution. All writable data is disposable.
No balancing, player save access, deadline changes or acceptance certification.
"""
import argparse
from collections import defaultdict
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
import scriptfall
from scriptfall.application import Application
from scriptfall.game.commands import (EnterDungeon, LearnSkill, EquipSkill, UpgradeSkill, AllocateAttribute)
from scriptfall.game.progression import Progression
from scriptfall.game.simulation import Simulation
from scriptfall.scripting.runtime import ScriptRuntime

ROOT = Path(__file__).resolve().parents[1]
SEEDS = (123, 7, 42)
TICK_LIMIT = 30000


def run(label, seed, directory, *, build=None):
    app = None
    if build is None:
        path = (Path(directory)/f'{label}-{seed}.db').resolve()
        assert path.is_relative_to(Path(directory).resolve()) and not path.exists()
        app = Application.open(path, new=True, class_id='assassin', seed=seed, log=lambda _: None)
        g = app.simulation
        source = (ROOT/'scripts/examples/assassin_starter.py').read_text()
        if label == 'attack':
            source = source.replace("        if player.mark is None and world.distance(player.position, enemy) <= 100 and player.skill_ready('patient_mark'):\n            player.cast('patient_mark', target=enemy)\n", '')
        tier = 1
    else:
        g = Simulation('assassin', seed, start='town', progression=Progression(20))
        slots = ('assassin_cut','patient_mark','precision_strike','patient_focus') if build=='controlled' else ('patient_mark','precision_strike','measured_step','energy_reserve')
        for slot, skill in enumerate(slots):
            if skill not in g.skills.ranks: g._command(LearnSkill(skill))
            g._command(EquipSkill(skill,slot))
            for _ in range(2): g._command(UpgradeSkill(skill))
        g._command(AllocateAttribute('strength',10));g._command(AllocateAttribute('intelligence',9))
        source = (ROOT/f'scripts/examples/assassin_{"starter" if build=="controlled" else "mobile"}.py').read_text()
        if build=='controlled':
            source = source.replace('        player.attack(enemy)', "        if player.mark and player.mark.ready and world.distance(player.position, enemy) <= 24 and player.skill_ready('precision_strike'):\n            player.cast('precision_strike', target=enemy)\n        player.attack(enemy)")
        tier = 3
    g.skills.validate_build()
    initial = dict(level=g.progression.level, hp=g.player.hp, energy=g.player.stats.resource,
        capacity=g.player.stats.derived.max_resource, regeneration=g.player.stats.derived.resource_regeneration,
        ranks=dict(g.skills.ranks), slots=list(g.skills.slots), skill_points=g.skills.skill_points,
        attributes=g.attributes.allocations, paragon=g.paragon.view().level,
        equipment=[(str(s),item.base_id) for s,item in g.items.equipment.items()],
        potions=g.consumables.quantities['health_potion'])
    facts = defaultdict(float);casts = defaultdict(int);rejections = defaultdict(int)
    original = g.skills.mechanics.measure
    def measure(name,count=1):
        facts[name]+=count
        if original: original(name,count)
    g.skills.mechanics.measure = measure
    entrance = next(o for o in g.world.object_views() if o.kind=='entrance')
    g.player.x,g.player.y = entrance.position
    g._command(EnterDungeon(tier=tier,seed=seed));assert g.world.kind=='dungeon'
    # Observe entry while the layout exists, so return-to-town history is valid.
    if app: assert app.save()
    script = Path(directory)/f'{label}-{seed}.py';script.write_text(source)
    scriptfall.bind(g);runtime = ScriptRuntime(script,g.logs.append)
    seen = 0;dealt = received = regen = callback = simulation = 0
    callbacks = 0;raw_events = []
    for tick in range(TICK_LIMIT):
        if tick%6==0:
            begin=perf_counter();runtime.update(g.ticks);callback+=perf_counter()-begin;callbacks+=1
        if g.player.hp>0:
            regen += min(g.player.stats.derived.max_resource-g.player.stats.resource,g.player.stats.derived.resource_regeneration/60)
        begin=perf_counter();g.tick();simulation+=perf_counter()-begin
        for event in g.events.views():
            if event.id<=seen:continue
            seen=event.id
            if event.type=='enemy_damaged':dealt+=event.data['amount']
            elif event.type=='player_damaged':received+=event.data['amount']
            elif event.type=='skill_cast':casts[event.data['skill_id']]+=1
            elif event.type=='skill_rejected':rejections[event.data['message']]+=1
            if event.type in ('skill_cast','skill_rejected','mark_applied','mark_ready','mark_consumed','mark_expired','player_damaged','player_died','dungeon_completed','level_up'):
                raw_events.append(dict(tick=event.tick,type=event.type,source=event.source_id,target=event.target_id,
                    data={k:v for k,v in event.data.items() if isinstance(v,(int,float,str,bool,type(None)))}))
        if runtime.last_error or g.world.kind=='town':break
    result = dict(label=label,seed=seed,tier=tier,initial=initial,
        fixture='real Application.open level-one defaults' if app else 'initialized level-20 build; no gear; not natural progression',
        outcome='runtime error' if runtime.last_error else 'completed' if g.world.completed_runs else 'combat death' if g.events.count('player_died') else 'simulation limit',
        ticks=tick+1,elapsed_simulation_seconds=(tick+1)/60,final_level=g.progression.level,
        damage_dealt=dealt,damage_received=received,deaths=g.events.count('player_died'),
        marks={name:facts[name] for name in ('marks_applied','marks_matured','marks_consumed','marks_expired','qualifying_bonus_hits')},energy_spent=facts['resource_spent'],additive_regeneration=regen,
        casts=dict(casts),rejections=dict(rejections),
        callback_seconds=callback,callback_ms_per_call=callback*1000/callbacks,
        simulation_seconds=simulation,simulation_ms_per_tick=simulation*1000/(tick+1),
        runtime_error=runtime.last_error,events=raw_events)
    if app: app.close()
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise ValueError('Refusing existing evidence')
    with TemporaryDirectory(prefix='scriptfall-f10-') as directory:
        cases=[run(policy,seed,directory) for seed in SEEDS for policy in ('attack','starter')]
        cases += [run(build,123,directory,build=build) for build in ('controlled','mobile')]
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(dict(seeds=SEEDS,tick_limit=TICK_LIMIT,callback_interval=6,cases=cases),indent=2)+'\n')
    for c in cases:print(c['label'],c['seed'],c['outcome'],c['ticks'],round(c['damage_dealt'],3),round(c['damage_received'],3),flush=True)
    assert not any(c['runtime_error'] for c in cases), 'Runtime failures retained in receipt'


if __name__=='__main__':main()
