"""Native Cocoa title creation/build/manual combat/Python/dungeon/reload acceptance.

Host-injected SDL events exercise the existing game loop. Uses fresh isolated
user data only; never points at the player's database or personal scripts.
"""
import argparse
import json
from pathlib import Path
import sys
import pygame
from scriptfall.ui import app
from scriptfall.application import Application
from scriptfall.game.classes import CLASSES
from scriptfall.game.skills import CLASS_PASSIVES
from scriptfall.game.commands import MoveTo
from scriptfall.scripting.api import PlayerAPI, WorldAPI


def smoke(class_id, directory, output):
    assert not directory.exists(), 'Choose fresh isolated user data'
    output.parent.mkdir(parents=True, exist_ok=True)
    opened = []
    runtimes = []
    real_runtime = app.ScriptRuntime
    def script_runtime(*args, **kwargs):
        result = real_runtime(*args, **kwargs)
        runtimes.append(result)
        return result
    title_frame = frame = 0
    saved_build = None
    facts = dict(class_id=class_id)
    real_open, real_get, real_flip = app.Application.open, pygame.event.get, pygame.display.flip
    def open_app(*args, **kwargs):
        result = real_open(*args, **kwargs)
        opened.append(result)
        return result
    def key(k): return pygame.event.Event(pygame.KEYDOWN, key=k, mod=0)
    def events():
        if not opened:
            changes = 3 if class_id == 'rogue' else 4
            schedule = {1:[key(pygame.K_RETURN)],
                2:[pygame.event.Event(pygame.TEXTINPUT, text='Phase2 '+CLASSES[class_id].name)],
                3:[key(pygame.K_RETURN)] * changes,
                4:[key(pygame.K_DOWN), key(pygame.K_RETURN)]}
            return real_get() + schedule.get(title_frame, [])
        schedule = {2:[key(pygame.K_F6)], 4:[key(pygame.K_DOWN)] * 6,
                    6:[key(pygame.K_RETURN)], 8:[key(pygame.K_4), key(pygame.K_e)],
                    12:[key(pygame.K_F6)], 18:[key(pygame.K_y)],
                    22:[key(pygame.K_SPACE)], 58:[key(pygame.K_F4)],
                    62:[key(pygame.K_F5)], 90:[pygame.event.Event(pygame.QUIT)]}
        return real_get() + schedule.get(frame, [])
    def flip():
        nonlocal title_frame, frame, saved_build
        real_flip()
        assert pygame.display.get_driver() == 'cocoa', 'Requires native Cocoa display access'
        if not opened:
            title_frame += 1
            return
        application = opened[-1]
        game = application.simulation
        player, world = PlayerAPI(game.snapshot,game.commands.submit), WorldAPI(game.snapshot, game.commands.submit)
        passive = CLASS_PASSIVES[class_id][0]
        if frame == 10:
            assert game.class_definition.id == class_id
            assert game.skills.slots[3] == passive and game.skills.ranks[passive] == 1
            pygame.image.save(pygame.display.get_surface(), str(output.with_name(output.stem+'-build.png')))
            facts.update(title_creation=True, manual_build=True, manual_learning=True, manual_equipping=True)
        if frame == 14:
            player.upgrade_skill(passive)
        if frame == 26:
            assert game.skills.ranks[passive] == 2
            assert game.training.view.hits > 0
            state = game.snapshot()
            assert state.combo_points > 0 if class_id == 'rogue' else state.flow > 0
            pygame.image.save(pygame.display.get_surface(), str(output.with_name(output.stem+'-hud.png')))
            facts.update(manual_combat=True, mechanic_hud=True, python_upgrade=True)
            player.attack(world.training_dummy())
        if frame == 28:
            # End the isolated dummy measurement through its normal bounded clock.
            for _ in range(600): application.tick()
            player.stop()
            entrance = world.entrance()
            player.move_to(*entrance.position)
            for _ in range(60): application.tick()
            world.enter_dungeon()
            application.tick()
            assert game.world.kind == 'dungeon'
            facts.update(dungeon=True, python_combat=True)
            saved_build = (dict(game.skills.ranks), tuple(game.skills.slots), game.skills.skill_points)
        if frame == 56:
            # A real public starter script, opened/run through F4/F5.
            script = directory/'scripts'/application.state.character_id/'player.py'
            assert script.exists()
            facts['editor_script'] = str(script.relative_to(directory))
        if frame == 80:
            assert runtimes[-1].state.value == 'Running' and runtimes[-1].executions > 0
            assert not any('[Script Error]' in line for line in game.logs)
            pygame.image.save(pygame.display.get_surface(), str(output.with_name(output.stem+'-editor.png')))
            facts.update(editor=True, python_automation=True, python_updates=runtimes[-1].executions)
        frame += 1
    app.ScriptRuntime = script_runtime
    app.Application.open = staticmethod(open_app)
    pygame.event.get, pygame.display.flip = events, flip
    saved_argv = sys.argv
    try:
        sys.argv = ['scriptfall', '--user-data', str(directory), '--no-audio', '--frames', '110']
        app.main()
    finally:
        sys.argv = saved_argv
        app.ScriptRuntime = real_runtime
        app.Application.open = staticmethod(real_open)
        pygame.event.get, pygame.display.flip = real_get, real_flip
    loaded = Application.open(directory/'scriptfall.db', log=lambda _:None)
    try:
        assert saved_build == (loaded.simulation.skills.ranks, tuple(loaded.simulation.skills.slots), loaded.simulation.skills.skill_points)
        facts.update(driver='cocoa', frames=frame, persistence=True, slots=loaded.simulation.skills.slots)
        output.write_text(json.dumps(facts, indent=2)+'\n')
    finally:
        loaded.close()
    print(f'Native Cocoa acceptance passed: {class_id}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    for class_id in ('rogue','martial_artist'):
        smoke(class_id, args.data/class_id, args.output/('v020-phase2-native-'+class_id+'.json'))


if __name__ == '__main__': main()
