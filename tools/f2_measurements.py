"""Initialized level-40 controlled rank/power comparisons, not natural progression."""
from dataclasses import replace, asdict
import json
from pathlib import Path
from scriptfall.game.commands import UpgradeSkill, LearnSkill
from scriptfall.game.progression import XP_TABLE
from tools.strategy_measurements import measure
from tools.build_fixtures import BUILDS

PROFILES=('warrior_burst','ranger_mobility','mage_lightning','rogue_poison','martial_flurry','warrior_defensive','martial_counter')
POWERS={'ranger_mobility':'binding_cover','mage_lightning':'pulse_reserves'}


def run(name,high=False,power=None):
    facts={}
    def setup(game):
        game.grant_xp(sum(XP_TABLE[19:39]),'initialized F2 fixture')
        if high:
            for s in game.skills.slots:
                while game.skills.ranks[s]<10:
                    before=game.skills.ranks[s]
                    game._command(UpgradeSkill(s))
                    assert game.skills.ranks[s]==before+1,game.logs
            extra=next(s for s in game.skills.catalog if s not in game.skills.ranks)
            game._command(LearnSkill(extra));game._command(UpgradeSkill(extra))
            facts['unequipped_investment']=extra
        if power:
            equipment=game.items.equipment
            for slot,item in equipment.items():
                if item.legendary_power_id:
                    equipment._slots[slot]=replace(item,legendary_power_id=power)
                    break
            equipment.revision += 1
        game.sync_effect_stats()
        game.skills.validate_build()
        facts.update(level=game.progression.level,ranks=dict(game.skills.ranks),points=game.skills.skill_points,
            slots=list(game.skills.slots),attributes=game.attributes.allocations)
    def observe(game,tick):
        if tick==599:
            facts.update(hp=game.player.hp,resource=game.player.stats.resource,
                         effects=[e.id for e in game.player.effects],outcome='survived 600-tick training')
    result=measure(name,observe,setup)
    return dict(profile=name,high=high,new_power=power,build=facts,result=result)


def main():
    results=[]
    for name in PROFILES:
        for high,power in [(False,None),(True,None)]+([(True,POWERS[name])] if name in POWERS else []):
            result=run(name,high,power)
            assert result==run(name,high,power),name
            results.append(result)
            r=result['result']
            print(name,high,power,'damage',round(r['damage'],4),'spent',round(r['resource_spent'],4),
                  'taken',round(r['damage_taken'],4),'activations',r['legendary_activations'])
    interactions=[]
    from scriptfall.game.simulation import Simulation
    from scriptfall.game.progression import Progression
    from scriptfall.game.commands import CastSkill, EquipSkill
    from scriptfall.game.items.powers import LEGENDARY_POWERS
    from scriptfall.game.combat.actions import cast_skill
    from scriptfall.game.models import Entity
    from scriptfall.game.stats import CharacterStats, Stats
    for power_id in POWERS.values():
        power=LEGENDARY_POWERS[power_id]
        for rank in (1,10):
            for count in (1,2):
                game=Simulation(power.class_id,seed=123,start='town',progression=Progression(40))
                game.skills.execute(LearnSkill(power.skill_id),in_town=True)
                for _ in range(rank-1):game.skills.execute(UpgradeSkill(power.skill_id),in_town=True)
                game.skills.execute(EquipSkill(power.skill_id,0),in_town=True)
                game.powers.active=(power,)
                enemies=[Entity(i+1,'Dummy',game.player.x+10,game.player.y+i,
                    CharacterStats(Stats(max_health=100000))) for i in range(count)]
                command=CastSkill(power.skill_id,target_id=1) if power_id=='binding_cover' else CastSkill(power.skill_id)
                game.player.stats.resource=20
                before=game.player.stats.resource
                events=cast_skill(command,game.player,enemies,game.skills,game.rng,powers=game.powers)
                game.sync_effect_stats()
                result=dict(power=power_id,rank=rank,victims=count,damage=sum(e.amount for e in events),
                    net_resource_change=game.player.stats.resource-before,armor=game.player.stats.derived.armor,
                    regeneration=game.player.stats.derived.resource_regeneration,
                    effects=[dict(id=e.id,remaining=e.remaining) for e in game.player.effects])
                assert bool(result['effects'])==(count==2)
                interactions.append(result)
    Path('build/validation/batch-f2/interactions.json').write_text(json.dumps(interactions,indent=2)+'\n')
    path=Path('build/validation/batch-f2/measurements.json')
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(results,indent=2)+'\n')

if __name__=='__main__':main()
