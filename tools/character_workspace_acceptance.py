"""Render the 1280x720 character workspace using disposable in-memory fixtures."""
import argparse
import json
import os
from pathlib import Path
from random import Random


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=Path('build/validation/controls-redesign/widescreen'))
    args = parser.parse_args(argv)
    os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
    import pygame
    from scriptfall.game.classes import CLASSES
    from scriptfall.game.commands import EquipItem
    from scriptfall.game.items.generation import generate_item
    from scriptfall.game.items.models import Rarity
    from scriptfall.game.progression import Progression
    from scriptfall.game.simulation import Simulation
    from scriptfall.ui.builds import BuildPanel
    from scriptfall.ui.character_workspace import CharacterWorkspace, PAGES
    from scriptfall.ui.display import DisplayTransform
    from scriptfall.ui.fonts import ui_font
    from scriptfall.ui.items import ItemPanel

    pygame.font.init()
    args.output.mkdir(parents=True, exist_ok=True)
    font = ui_font(12)
    receipt = {'kind': 'surface / synthetic events; not native or human acceptance',
               'default_window': [1280, 720], 'classes': {}, 'screenshots': []}
    for class_id in CLASSES:
        game = Simulation(class_id, 123, start='town', progression=Progression(40))
        for seed, base in enumerate(('copper_ring', 'plate_chest', 'silver_amulet')):
            item = generate_item(base, Rarity.RARE, 30, Random(seed))
            game.items.inventory.add(item)
            game.commands.submit(EquipItem(item.id))
            game.flush_management()
        game.items.inventory.add(generate_item('copper_ring', Rarity.LEGENDARY, 30, Random(20)))
        state, rng = game.snapshot(), game.rng.getstate()
        panel, builds, workspace = ItemPanel(selected_id=state.inventory[0].id), BuildPanel(workspace_mode=True), CharacterWorkspace()
        pages = range(len(PAGES)) if class_id == 'warrior' else (0,)
        for index in pages:
            workspace.select(index, panel, builds)
            canvas = workspace.draw(state, panel, builds, font)
            if index == 0:
                workspace.overview_panel.selection = workspace.overview_panel.focus = 'inventory'
                canvas = workspace.draw(state, panel, builds, font)
            name = class_id+'-'+PAGES[index].lower()+'.png'
            pygame.image.save(canvas, args.output/name)
            receipt['screenshots'].append(name)
            if class_id == 'warrior' and index == 0:
                for size in ((640, 360), (1920, 1080), (1100, 800)):
                    output = pygame.Surface(size)
                    DisplayTransform(canvas.get_size(), size).draw(canvas, output)
                    name = f'overview-{size[0]}x{size[1]}.png'
                    pygame.image.save(output, args.output/name)
                    receipt['screenshots'].append(name)
        assert game.snapshot() == state and game.rng.getstate() == rng
        receipt['classes'][class_id] = {'snapshot_and_rng_unchanged': True, 'equipment_slots': len(state.equipment), 'skill_slots': len(state.skill_slots)}
    (args.output/'receipt.json').write_text(json.dumps(receipt, indent=2)+'\n')
    print(json.dumps({'classes': len(receipt['classes']), 'screenshots': len(receipt['screenshots']), 'output': str(args.output)}))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
