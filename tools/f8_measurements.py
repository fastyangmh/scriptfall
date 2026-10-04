"""Isolated initialized Knight fixtures; no balance or native-acceptance claim."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
import scriptfall
from scriptfall.game.simulation import Simulation
from scriptfall.game.progression import Progression
from scriptfall.game.commands import (AllocateAttribute, CastSkill, EnterDungeon,
    LearnSkill, EquipSkill, UpgradeSkill)
from scriptfall.scripting.runtime import ScriptRuntime

ROOT=Path(__file__).resolve().parents[1]


def fixture(label, level, tier, direction, directory):
    g=Simulation('knight',123,start='town',progression=Progression(level))
    if direction=='guard':
        slots=('knight_strike','shield_guard','sanctuary','steadfast')
        source=(ROOT/'scripts/examples/knight_starter.py').read_text().replace(
            "        player.attack(enemy)", "        if world.distance(player.position, enemy) <= 26 and player.skill_ready('sanctuary'):\n            player.cast('sanctuary')\n        player.attack(enemy)")
    elif direction=='resolve':
        slots=('knight_strike','judgment','sanctuary','resolve_discipline')
        source=(ROOT/'scripts/examples/knight_resolve.py').read_text()
    else:
        slots=('knight_strike','shield_guard')
        source=(ROOT/'scripts/examples/knight_starter.py').read_text()
    for slot,s in enumerate(slots):
        if s not in g.skills.ranks:g._command(LearnSkill(s))
        g._command(EquipSkill(s,slot))
        if level>=20:
            for _ in range(2):g._command(UpgradeSkill(s))
    if level>1:g._command(AllocateAttribute('strength' if direction=='guard' else 'intelligence',level-1))
    g.skills.validate_build()
    facts=defaultdict(float)
    original=g.skills.mechanics.measure
    def measure(name,count=1):
        facts[name]+=count
        original(name,count)
    g.skills.mechanics.measure=measure
    entrance=next(o for o in g.world.object_views() if o.kind=='entrance')
    g.player.x,g.player.y=entrance.position
    g._command(EnterDungeon(tier=tier,seed=123))
    assert g.world.kind=='dungeon'
    script=Path(directory)/f'{label}.py';script.write_text(source)
    scriptfall.bind(g);runtime=ScriptRuntime(script,g.logs.append)
    seen=0;callback=simulation=time_regeneration=0;casts=defaultdict(int);dealt=received=0;guards=0;guard_gain=0
    start_potions=g.consumables.quantities['health_potion']
    started=perf_counter();callbacks=0
    for tick in range(30000):
        if tick%6==0:
            begin=perf_counter();runtime.update(g.ticks);callback+=perf_counter()-begin;callbacks+=1
        if g.player.hp>0:
            time_regeneration += min(g.player.stats.derived.max_resource-g.player.stats.resource,
                                     g.player.stats.derived.resource_regeneration/60)
        begin=perf_counter();g.tick();simulation+=perf_counter()-begin
        for event in g.events.views():
            if event.id<=seen:continue
            seen=event.id
            if event.type=='enemy_damaged':dealt+=event.data['amount']
            elif event.type=='player_damaged':received+=event.data['amount']
            elif event.type=='skill_cast':casts[event.data['skill_id']]+=1
            elif event.type=='knight_guarded':guards+=1;guard_gain+=event.data['resolve_gain']
        if runtime.last_error or g.world.kind=='town':break
    complete=g.world.completed_runs>0
    return dict(label=label,level=level,tier=tier,seed=123,gear='none',ranks=dict(g.skills.ranks),
        allocations=g.attributes.allocations,slots=slots,completed=complete,
        outcome='runtime error' if runtime.last_error else 'completed' if complete else 'death' if g.events.count('player_died') else 'simulation limit',
        ticks=tick+1,damage_dealt=round(dealt,3),damage_received=round(received,3),
        qualifying_guards=guards,guard_resolve_budget=round(guard_gain,3),
        resource_generated_combat_hooks=round(facts['resource_generated'],3),
        resource_spent=round(facts['resource_spent'],3),resource_remaining=round(g.player.stats.resource,3),
        time_regeneration=round(time_regeneration,3),
        resource_generated_total=round(time_regeneration+facts['resource_generated'],3),
        resource_note='Time generation is capped each fixed tick before costs; excludes town restoration. Guard budget can exceed stored gain at cap.',
        guard_casts=casts['shield_guard'],zone_casts=casts['sanctuary'],judgment_casts=casts['judgment'],
        deaths=g.events.count('player_died'),potions_used=start_potions-g.consumables.quantities['health_potion'],
        callback_seconds=round(callback,6),simulation_seconds=round(simulation,6),callbacks=callbacks,
        wall_seconds=round(perf_counter()-started,6),script_error=runtime.last_error)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise ValueError('Refusing existing evidence')
    with TemporaryDirectory(prefix='scriptfall-f8-measurements-') as d:
        cases=[fixture('fresh-level-one',1,1,'starter',d)]
        for level,tier in ((20,3),(40,10)):
            cases += [fixture(f'{direction}-level-{level}',level,tier,direction,d) for direction in ('guard','resolve')]
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(dict(initialized=True,natural_progression_balance=False,cases=cases),indent=2)+'\n')
    for c in cases:print(c['label'],c['outcome'],c['ticks'],c['damage_dealt'],c['damage_received'],flush=True)


if __name__=='__main__':main()
