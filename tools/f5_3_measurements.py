"""Bounded all-class objective completion through public runtime and normal fog.

Host setup selects a level-20, tier-one bare starter fixture. No target relocation,
roster deletion, discovery override, save writes or runtime budget changes.
"""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import scriptfall
from scriptfall.game.dungeon.generation import DungeonConfig
from scriptfall.game.progression import Progression
from scriptfall.game.simulation import Simulation
from scriptfall.scripting.runtime import ScriptRuntime

CLASSES = ('warrior', 'ranger', 'mage', 'rogue', 'martial_artist', 'summoner')
OBJECTIVES = ('boss_hunt', 'purge', 'seal_breaker')


def scenario(class_id, kind, directory):
    theme = 'infernal_crypt' if CLASSES.index(class_id) % 2 else 'ashen_catacombs'
    game = Simulation(class_id, seed=2, start='town', progression=Progression(20),
                      dungeon_config=DungeonConfig(objective=kind))
    source = Path('scripts/examples/08_full_bot.py').read_text().replace('RUN_LIMIT = 3', 'RUN_LIMIT = 1')
    source = source.replace('tier=max(world.available_dungeon_tiers())', f'tier=1, theme={theme!r}')
    if class_id == 'summoner':
        from tools.f4_measurements import configure
        configure(game, ('spirit_bolt', 'summon_guard', 'summon_spirit'))
        source = source.replace('    _last_enemy_position = enemy.position', '''    if len(player.minions()) < 2 and player.skill_ready('summon_guard'):
        player.cast('summon_guard')
        return
    if len(player.minions()) < 3 and player.skill_ready('summon_spirit'):
        player.cast('summon_spirit')
        return
    player.focus_minions(enemy)
    _last_enemy_position = enemy.position''')
    path = Path(directory) / f'{class_id}_{kind}.py'
    path.write_text(source)
    scriptfall.bind(game)
    runtime = ScriptRuntime(path, game.logs.append)
    minion_damage = 0
    minion_final_hits = 0
    observed = 0
    final_view = None
    for tick in range(30000):
        if tick % 6 == 0:
            runtime.update(game.ticks)
        game.tick()
        if game.world.objective:
            final_view = game.world.objective.view()
        for event in game.events.views():
            if event.id <= observed:
                continue
            observed = event.id
            if event.type == 'enemy_damaged' and event.source_id and event.source_id <= -100:
                minion_damage += event.data['amount']
            if event.type == 'enemy_died' and event.source_id and event.source_id <= -100:
                minion_final_hits += 1
        if game.world.completed_runs or game.world.failed_run_number or runtime.last_error:
            break
    result = dict(class_id=class_id, objective=kind, seed=2, theme=theme,
                  fixture='level 20, tier 1, bare rank-one build; Summoner adds spirit; full legal exploration',
                  ticks=tick + 1, completed=game.world.completed_runs == 1,
                  deaths=game.events.count('player_died'), script_error=runtime.last_error,
                  objective_completions=game.events.count('objective_completed'),
                  final_progress=final_view.progress if final_view else None,
                  required=final_view.required if final_view else None,
                  minion_damage=round(minion_damage, 3), minion_final_hits=minion_final_hits)
    if not result['completed']:
        result['recent_logs'] = list(game.logs)[-20:]
    return result


def main():
    target = Path('build/validation/batch-f5-3/measurements.json')
    if target.exists():
        raise ValueError('Refusing to overwrite measurement receipt')
    results = []
    with TemporaryDirectory(prefix='scriptfall-f5-3-') as directory:
        for class_id in CLASSES:
            for kind in OBJECTIVES:
                result = scenario(class_id, kind, directory)
                results.append(result)
                print(class_id, kind, result['completed'], result['ticks'], flush=True)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(results, indent=2) + '\n')
    assert all(r['completed'] and not r['deaths'] and not r['script_error'] and
               r['objective_completions'] == 1 for r in results), results
    assert all(r['minion_damage'] > 0 for r in results if r['class_id'] == 'summoner')


if __name__ == '__main__':
    main()
