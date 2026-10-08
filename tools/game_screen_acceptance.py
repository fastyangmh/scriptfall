"""Read-only evidence for native-size HUD text outside the world viewport."""
import argparse
from dataclasses import replace
import json
import os
from pathlib import Path


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=Path('build/validation/controls-redesign/hud-readability'))
    args = parser.parse_args(argv)
    os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
    import pygame
    from scriptfall.game.classes import CLASSES
    from scriptfall.game.combat.effects import StatusView
    from scriptfall.game.dungeon.objectives import ObjectiveView
    from scriptfall.game.simulation import Simulation
    from scriptfall.game.town import NPCS
    from scriptfall.ui.display import DisplayTransform
    from scriptfall.ui.game_screen import GameScreen, WORLD_RECT
    from scriptfall.ui.presentation import Presentation

    pygame.font.init()
    args.output.mkdir(parents=True, exist_ok=True)
    receipt = {'kind': 'detached rendering fixtures, not human playtesting',
               'world': list(WORLD_RECT), 'screenshots': [], 'classes': {}}

    def render(game, state, name, *, feedback=False, bottom=False):
        presentation = Presentation(audio=False)
        presentation.update(state)
        if state.enemies:
            presentation.select_target(state, state.enemies[0].id)
        if feedback:
            presentation.input_feedback = (state.tick, '[Input] The skill is cooling down. Use the arrow keys to reposition; all target, cooldown and objective details remain in this sidebar.')
        screen = GameScreen()
        if bottom:
            screen._info_key = screen.information_key(state, presentation)
            screen.scroll = 10000
        original, rng = game.snapshot(), game.rng.getstate()
        canvas = screen.draw(state, presentation, runtime_state='Stopped')
        assert game.snapshot() == original and game.rng.getstate() == rng
        assert all(not rect.colliderect(WORLD_RECT) for _, rect in screen.text_bounds)
        for index, (text, rect) in enumerate(screen.text_bounds):
            for other, bounds in screen.text_bounds[index+1:]:
                assert not rect.colliderect(bounds), (name, text, other, rect, bounds)
        pygame.image.save(canvas, args.output/(name+'.png'))
        receipt['screenshots'].append(name+'.png')
        return canvas

    for class_id in CLASSES:
        game = Simulation(class_id, start='town')
        game.player.x, game.player.y = NPCS['town:merchant'].position
        game.economy.wallet.gain(15)
        render(game, game.snapshot(), class_id+'-town')
        receipt['classes'][class_id] = {'fixed_text_outside_world': True, 'text_bounds_do_not_overlap': True, 'state_and_rng_unchanged': True}
    game = Simulation('warrior')
    render(game, game.snapshot(), 'training')
    state = game.snapshot()
    effects = tuple(StatusView(name, 30, 'fixture', 20, 1) for name in ('poison', 'burn', 'slow', 'power:legendary_stalwart_guard'))
    boss = replace(state.enemies[0], name='Grave Warden, Armored Frozen Boss', is_boss=True, hp=1234, max_hp=5678,
                   effects=(StatusView('boss_phase_2',30,'fixture',20,1),))
    objective = ObjectiveView('seal_breaker','Seal Breaker','Activate every seal and defeat the boss',2,3,False,False,'Explore the dungeon for remaining seals')
    complex_state = replace(state, player=replace(state.player,hp=20,effects=effects), enemies=(boss,), objective=objective,
                            map_kind='dungeon', map_name='Ashen Catacombs', dungeon_tier=7, resource=0)
    canvas = render(game, complex_state, 'boss-objective-effects', feedback=True)
    render(game, complex_state, 'complete-info-scroll', feedback=True, bottom=True)
    for size in ((640,360),(1920,1080),(1100,800)):
        output = pygame.Surface(size)
        DisplayTransform(canvas.get_size(), size).draw(canvas, output)
        name = f'game-{size[0]}x{size[1]}.png'
        pygame.image.save(output, args.output/name)
        receipt['screenshots'].append(name)
    (args.output/'receipt.json').write_text(json.dumps(receipt, indent=2)+'\n')
    print(json.dumps({'classes': len(receipt['classes']), 'screenshots': len(receipt['screenshots']), 'output': str(args.output)}))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
