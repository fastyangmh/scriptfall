"""Compare manual and public Python commands/snapshots for all new actives."""
import json
from pathlib import Path
from scriptfall.game.classes import CLASSES
from scriptfall.game.commands import EquipSkill
from scriptfall.game.models import Entity
from scriptfall.game.progression import Progression
from scriptfall.game.simulation import Simulation
from scriptfall.game.stats import CharacterStats, Stats
from scriptfall.scripting.api import PlayerAPI
from scriptfall.ui.input import skill_slot


def main():
    results = []
    for class_id in ('rogue','martial_artist'):
        for skill_id in CLASSES[class_id].skills:
            games = [Simulation(class_id,start='town',seed=7,progression=Progression(20,0)) for _ in range(2)]
            for game in games:
                game.skills.execute(EquipSkill(skill_id,0),in_town=True)
                # Declared factual mechanic preconditions in an isolated fixture.
                game.skills.mechanics.combo_points = game.skills.mechanics.max_combo_points
                game.skills.mechanics.flow = game.skills.mechanics.max_flow
                game.skills.mechanics.flow_remaining = 2.5
                game.enemies = [Entity(1,'Parity target',game.player.x+16,game.player.y,
                    CharacterStats(Stats(max_health=10000,attack_power=0,movement_speed=0)))]
            skill = games[0].skills.definition(skill_id)
            player = PlayerAPI(games[0].snapshot,games[0].commands.submit)
            aim = games[0].enemies[0].view().position if skill.targeting == 'position' else None
            if skill.targeting == 'single': player.cast(skill_id,games[0].enemies[0].view())
            elif aim: player.cast(skill_id,position=aim)
            else: player.cast(skill_id)
            games[1].commands.submit(skill_slot(games[1].snapshot(),0,aim))
            assert games[0].commands.pending() == games[1].commands.pending()
            for game in games: game.tick()
            assert games[0].snapshot() == games[1].snapshot(), skill_id
            assert any(e.type == 'skill_cast' and e.data['skill_id'] == skill_id for e in games[0].events.views())
            results.append(dict(class_id=class_id,skill=skill_id,command_equal=True,snapshot_equal=True))
    Path('docs/v020-phase2-manual-python-parity.json').write_text(json.dumps(results,indent=2)+'\n')
    print('All 12 new active skills have identical manual/Python commands and authoritative outcomes')


if __name__ == '__main__': main()
