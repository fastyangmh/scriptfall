"""F1.1 zero/save-only compatibility and five-class A→B→A training receipts."""
import argparse
from dataclasses import asdict
import json
from pathlib import Path
from scriptfall.game.commands import (SaveBuildPreset, ApplyBuildPreset, ResetAttributes,
    RespecSkills, AllocateAttribute, LearnSkill, UpgradeSkill, EquipSkill)
from scriptfall.game.presets import preview_preset
from tools.attribute_measurements import zero_measurements
from tools.build_fixtures import BUILDS
from tools.strategy_measurements import measure
from tools.set_measurements import SET_BUILDS, setup_set


def save_current(game):
    game._command(SaveBuildPreset('Unchanged build'))
    assert len(game.presets.records) == 1


def save_only_measurements():
    results = {name: measure(name, setup=save_current) for name in BUILDS}
    for id, name in SET_BUILDS.items():
        def setup(game, id=id):
            setup_set(game, id, 4)
            save_current(game)
        results[f'{id}:4'] = measure(name, setup=setup)
    return results


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    baseline=json.loads(args.baseline.read_text())
    zero=zero_measurements()
    saved=save_only_measurements()
    normalized=lambda value:json.loads(json.dumps(value))
    assert normalized(zero)==baseline['zero']
    assert normalized(saved)==baseline['setup_control']
    allocated=[]
    profiles={'warrior_burst':('strength','dexterity'),'ranger_crit':('dexterity','strength'),
              'mage_fire':('intelligence','strength'),'rogue_crit':('dexterity','strength'),
              'martial_flurry':('dexterity','strength')}
    for build,directions in profiles.items():
        for attribute in directions:
            key=f'{build}:{attribute}'
            def setup(game):
                game._command(AllocateAttribute(attribute,10))
                save_current(game)
            first=measure(build,setup=setup)
            assert normalized(first)==baseline['allocated'][key]
            allocated.append(dict(build=build,attribute=attribute,result=first,save_only_exact_head=True))
    scenarios=[]
    for build in profiles:
        for final in ('A','B'):
            facts={}
            def setup(game):
                game._command(AllocateAttribute(game.class_definition.primary_stat,10))
                extra=next(v.id for v in game.skills.catalog_views() if v.category=='passive' and not v.rank)
                game._command(LearnSkill(extra));game._command(UpgradeSkill(extra))
                game._command(SaveBuildPreset('A'))
                a=game.presets.records[-1]
                a_stats=game.player.stats.derived
                game._command(ResetAttributes());game._command(RespecSkills())
                game._command(AllocateAttribute('strength',10))
                passive=next(v.id for v in game.skills.catalog_views() if v.category=='passive')
                game._command(LearnSkill(passive));game._command(EquipSkill(passive,3))
                game._command(SaveBuildPreset('B'))
                b=game.presets.records[-1]
                for recipe in (a,b,a):
                    preview=preview_preset(game.snapshot(),recipe.id)
                    assert preview.valid
                    game._command(ApplyBuildPreset(recipe.id))
                    assert game.player.stats.derived==preview.after
                    assert game.attributes.allocations==recipe.attribute_allocations
                    assert tuple(sorted(game.skills.ranks.items()))==recipe.skill_ranks
                    assert tuple(game.skills.slots)==recipe.skill_slots
                assert game.player.stats.derived==a_stats
                recipe=a if final=='A' else b
                if final=='B':game._command(ApplyBuildPreset(b.id))
                facts.update(class_id=game.class_definition.id,level=game.progression.level,
                    final=final,allocations=recipe.attribute_allocations,ranks=recipe.skill_ranks,
                    slots=recipe.skill_slots,attribute_points=game.progression.level-1-sum(n for _,n in recipe.attribute_allocations),
                    skill_points=game.skills.skill_points,stats=asdict(game.player.stats.derived),unequipped_investment=extra,
                    a_b_a_exact=True)
            first=measure(build,setup=setup)
            assert first==measure(build,setup=setup)
            first['learned_ranks']=dict(facts['ranks'])
            scenarios.append(dict(build=build,**facts,result=first,exact_replay=True))
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(dict(zero_exact_head=20,save_only_exact_head=20,
        allocated_save_only_exact_head=10,allocated_compatibility=allocated,scenarios=scenarios,
        note='Initialized level-20 builds, fixed level-37 gear; ten training scenarios, not natural progression balance.'),indent=2)+'\n')
    print('20 zero and 20 save-only exact HEAD fixtures; 10 F1 allocated save-only comparisons; 10 preset scenarios with exact replay')
    for s in scenarios:print(s['class_id'],s['final'],'damage',round(s['result']['damage'],4),
        'resource spent',round(s['result']['resource_spent'],4),'points',s['attribute_points'],s['skill_points'])


if __name__=='__main__':main()
