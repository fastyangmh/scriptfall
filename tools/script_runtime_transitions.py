"""Stress script reloads across town, dungeon, death and save/load."""
import json
from pathlib import Path
import tempfile

import scriptfall
from scriptfall.application import Application
from scriptfall.game.commands import EnterDungeon
from scriptfall.scripting.runtime import ScriptRuntime, ScriptState


def main():
    with tempfile.TemporaryDirectory(prefix='scriptfall-economy-transitions-') as directory:
        root = Path(directory); save = root/'save.db'; strategy = root/'strategy.py'
        app = Application.open(save, new=True, seed=123, log=lambda _: None)
        records = []
        for cycle in range(20):
            game = app.simulation
            game.script_controls_combat = True
            scriptfall.bind(game)
            strategy.write_text('from scriptfall import player, world\n'
                'def update():\n'
                '    if world.in_dungeon():\n'
                '        player.explore()\n'
                '    else:\n'
                '        _ = player.gold, world.town_npcs()\n'
                f'# revision {cycle}\n')
            runtime = ScriptRuntime(strategy, game.logs.append)
            for _ in range(10):
                runtime.update(); app.tick()
            assert runtime.state == ScriptState.RUNNING and not runtime.last_error
            game.player.x, game.player.y = (184, 136)
            game.commands.submit(EnterDungeon(seed=123+cycle, tier=1)); app.tick()
            assert game.world.kind == 'dungeon'
            for _ in range(10):
                runtime.update(); app.tick()
            assert runtime.state == ScriptState.RUNNING and not runtime.last_error
            game.player.hp = 0  # declared lethal fixture
            app.tick()
            assert game.world.kind == 'town' and game.world.failed_run_number
            for _ in range(10):
                runtime.update(); app.tick()
            assert runtime.state == ScriptState.RUNNING and not runtime.last_error
            assert app.save()
            records.append(dict(cycle=cycle+1, executions=runtime.executions,
                entered_runs=game.world.run, logs=len(game.logs), events=len(game.events.views())))
            assert records[-1]['logs'] <= 100 and records[-1]['events'] <= 512
            app.close()
            app = Application.open(save, log=lambda _: None)
            assert app.state.entered_runs == cycle+1
        app.close()
    output = Path('build/validation/economy/runtime-transitions.json')
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(dict(cycles=20, records=records), indent=2)+'\n')
    print(output)


if __name__ == '__main__':
    main()
