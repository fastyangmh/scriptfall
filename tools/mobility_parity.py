"""Deterministic manual/public-Python Rank 2 movement scenarios on real maps."""
import json
from pathlib import Path
from scriptfall.game.commands import UpgradeSkill
from scriptfall.game.models import Entity
from scriptfall.game.progression import Progression
from scriptfall.game.simulation import Simulation
from scriptfall.game.stats import CharacterStats, Stats
from scriptfall.scripting.api import PlayerAPI
from scriptfall.ui.input import skill_slot


def scenario(class_id, skill_id, control):
    game = Simulation(class_id, seed=123, start='town', progression=Progression(20, 0))
    game.skills.execute(UpgradeSkill(skill_id), in_town=True)
    api = PlayerAPI(game.snapshot, game.commands.submit)
    origin = game.player.view().position
    casts = 0
    for tick in range(1200):
        if game.skills.cooldowns.get(skill_id, 0) <= 1e-9:
            destination = (origin[0] + (32 if casts % 2 == 0 else -32), origin[1])
            game.enemies = [Entity(1, 'Visible target', *destination,
                                  CharacterStats(Stats(max_health=10000, attack_power=0, movement_speed=0)))]
            before = game.player.view().position
            if control == 'manual':
                view = next(s for s in game.snapshot().skills if s.id == skill_id)
                game.commands.submit(skill_slot(game.snapshot(), view.slot,
                    None if skill_id == 'shadowstep' else destination))
            elif skill_id == 'shadowstep':
                api.cast(skill_id, game.enemies[0].view())
            else:
                api.cast(skill_id, position=destination)
            game.tick()
            assert game.skills.cooldowns.get(skill_id, 0) > 0, list(game.logs)[-5:]
            assert game.player.view().position != before, (class_id, tick, casts, before, destination, game.player.view().position, list(game.logs)[-5:])
            casts += 1
        else:
            game.tick()
        assert 0 <= game.player.stats.resource <= game.player.stats.derived.max_resource
        assert game.world.terrain.walkable(game.world.terrain.cell(*game.player.view().position))
    assert casts >= 4 and game.player.hp > 0
    return dict(class_id=class_id, skill=skill_id, rank=2, ticks=1200, casts=casts,
                position=game.player.view().position, resource=game.player.stats.resource,
                remaining_cooldown=game.skills.cooldowns[skill_id], logs=list(game.logs))


def main():
    Path('build/validation').mkdir(parents=True, exist_ok=True)
    results = []
    for cls, skill in [('ranger', 'dash'), ('mage', 'teleport'), ('rogue', 'shadowstep')]:
        first = scenario(cls, skill, 'python')
        assert first == scenario(cls, skill, 'python') == scenario(cls, skill, 'manual')
        results.append(first)
        print(cls, skill, 'deterministic manual/Python parity passed', flush=True)
    Path('build/validation/rank-headless.json').write_text(json.dumps(results, indent=2)+'\n')


if __name__ == '__main__':
    main()
