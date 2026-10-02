"""Controlled F3 profiles and eligible high-tier XP; initialized, not natural pacing."""
from dataclasses import asdict
import json
from pathlib import Path
from scriptfall.game.commands import AllocateParagon
from scriptfall.game.paragon import Paragon, XP_TABLE
from tools import density_scenarios as density
from tools.strategy_measurements import measure
from tools.build_fixtures import BUILDS


def main():
    target=Path('build/validation/batch-f3');target.mkdir(parents=True,exist_ok=True)
    zero={name:measure(name) for name in BUILDS}
    (target/'zero-combat.json').write_text(json.dumps(zero,indent=2)+'\n')
    baseline=target/'head-zero-combat.json'
    assert json.loads(json.dumps(zero))==json.loads(baseline.read_text()),'Zero-allocation fixed combat changed'
    results=[];original=density.initialize
    profiles={'zero':(), 'durability':('max_health','armor'), 'resource':('max_resource','resource_regeneration')}
    for name in density.SELECTED:
        for profile,nodes in profiles.items():
            facts={}
            def initialize(name,trial=0,level=40):
                game=original(name,trial,level)
                # Explicit level-20 Paragon fixture on ALL sides, zero investments on A.
                # No inference about naturally earned XP or discarded historical XP.
                game.paragon=Paragon(20)
                before=game.player.stats.derived
                for node in nodes:game._command(AllocateParagon(node,10))
                assert game.paragon.view().available_points==(0 if nodes else 20)
                game.player.hp=game.player.max_hp
                game.player.stats.resource=game.player.stats.derived.max_resource
                facts.update(before=asdict(before),after=asdict(game.player.stats.derived),allocations=game.paragon.allocations)
                return game
            density.initialize=initialize
            result=density.scenario(name,'infernal_crypt',123,tier=10)
            results.append(dict(profile=profile,stats=facts,result=result))
            print(name,profile,'XP',result['nominal_xp'],'completed',result['completed'],'damage received',result['damage_received'],flush=True)
            (target/'measurements.json').write_text(json.dumps(results,indent=2)+'\n')
    density.initialize=original
    # Additional legal Trial-15 sample (same maintained fixture, declared prior history).
    trial=density.scenario('warrior_whirlwind','infernal_crypt',123,trial=15)
    (target/'xp-curve.json').write_text(json.dumps(dict(requirements=XP_TABLE,cumulative=sum(XP_TABLE),
        tier10_samples=[r['result']['nominal_xp'] for r in results if r['profile']=='zero'],trial15=trial,
        estimated_runs=[sum(XP_TABLE)/r['result']['nominal_xp'] for r in results if r['profile']=='zero'],
        note='Fixed initialized builds, single seed/theme; eligible XP measured through legal combat. Not naturally played progression or human pacing.'),indent=2)+'\n')
    print('15 unchanged HEAD combat dictionaries; 15 controlled profiles; one Trial-15 XP sample',flush=True)

if __name__=='__main__':main()
