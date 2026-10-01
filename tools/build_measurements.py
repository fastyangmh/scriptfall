"""Six deterministic skill-build fixtures; facts only, no ranking."""
import argparse
from dataclasses import asdict
import json
from pathlib import Path
import scriptfall
from scriptfall.game.commands import LearnSkill, UpgradeSkill, EquipSkill
from scriptfall.game.progression import Progression
from scriptfall.game.simulation import Simulation
from scriptfall.scripting.api import PlayerAPI
from tools.balance_report import benchmark_state
from scriptfall.persistence.mappers import restore

BUILDS = {
 'whirlwind': ('warrior', 'whirlwind_echo', ('slash','whirlwind','battle_training','rage_flow'), 'whirlwind'),
 'defensive_melee': ('warrior','iron_fortress',('slash','war_cry','iron_skin','endurance'),'war_cry'),
 'crit': ('ranger','splitting_arrows',('basic_shot','dash','keen_eye','fleet_foot'),'basic_shot'),
 'multihit': ('ranger','storm_of_arrows',('basic_shot','multishot','rain_of_arrows','volley_training'),'rain_of_arrows'),
 'fire': ('mage','twin_flame',('fireball','teleport','burning_soul','arcane_flow'),'fireball'),
 'frost': ('mage','frozen_heart',('fireball','frost_nova','chain_lightning','frozen_heart'),'frost_nova'),
}


def measure(name):
    class_id, power, loadout, main = BUILDS[name]
    game = restore(benchmark_state(class_id,power))
    player = PlayerAPI(game.snapshot,game.commands.submit)
    for slot, skill in enumerate(loadout):
        if not player.skill_rank(skill): player.learn_skill(skill)
        # Three ranks on selected damaging/defensive skill, two on passives.
        player.equip_skill(skill, slot)
        for _ in range(2 if skill == main else 1 if skill not in game.skills.skill_ids else 0):
            player.upgrade_skill(skill)
        game.tick()
    game.start_training()
    for tick in range(600):
        if tick % 6 == 0:
            dummy = game.enemies[0].view()
            if player.skill_ready(main):
                d = next(s.definition for s in player.skills() if s.id == main)
                if d.targeting in ('self','around_player'): player.cast(main)
                elif d.targeting == 'position': player.cast(main,position=dummy.position)
                elif d.targeting == 'direction': player.cast(main,direction=(1,0))
                else: player.cast(main,dummy)
            else: player.attack(dummy)
        game.tick()
    t=game.training.view
    return dict(build=name,class_id=class_id,loadout=list(game.skills.slots),
                ranks=dict(sorted(game.skills.ranks.items())),skill_points=player.skill_points,
                legendary_power=power,scenario='10 seconds, one zero-armor training dummy',
                **asdict(t),dps=t.dps)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=Path('build/validation/build-measurements.json'))
    args=parser.parse_args()
    measurements=[measure(name) for name in BUILDS]
    assert measurements == [measure(name) for name in BUILDS], 'Non-deterministic build replay'
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(measurements,indent=2)+'\n')
    print(f'{len(measurements)} build fixtures and deterministic replays passed: {args.output}')


if __name__=='__main__': main()
