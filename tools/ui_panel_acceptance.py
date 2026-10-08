"""Reproducible panel render evidence; does not claim native/human acceptance.

Run from the repository root with the locked environment. All characters and
commands are in-memory fixtures; no player save or script is opened.
"""
import argparse
import json
import os
from pathlib import Path
from random import Random


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=Path('build/validation/controls-redesign/panels'))
    args = parser.parse_args(argv)
    os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
    import pygame
    from scriptfall.game.classes import CLASSES
    from scriptfall.game.items.generation import generate_item
    from scriptfall.game.items.models import Rarity
    from scriptfall.game.progression import Progression
    from scriptfall.game.simulation import Simulation
    from scriptfall.ui.builds import BuildPanel, skill_detail_lines
    from scriptfall.ui.fonts import ui_font
    from scriptfall.ui.items import ItemPanel
    from scriptfall.ui.services import TownServicePanel

    pygame.font.init()
    args.output.mkdir(parents=True, exist_ok=True)
    font = ui_font(12)
    canvas = pygame.Surface((480, 270))
    receipt = {'kind': 'automated SDL surface rendering and synthetic panel events',
               'native_events': False, 'physical_keyboard_or_ime': False,
               'logical_canvas': [480, 270], 'classes': {}, 'screenshots': []}
    atlas = []

    def save(name, draw, state):
        draw(canvas, state, font)
        path = args.output/(name+'.png')
        pygame.image.save(canvas, str(path))
        receipt['screenshots'].append(str(path))
        return canvas.copy()

    for class_id in CLASSES:
        simulation = Simulation(class_id, 123, start='town', progression=Progression(40))
        state = simulation.snapshot()
        rng = simulation.rng.getstate()
        panel = BuildPanel(open=True)
        inspected = []
        for index, skill in enumerate(state.skill_catalog):
            panel.selected = index
            lines = skill_detail_lines(skill, font)
            assert all(font.size(line)[0] <= 232 for line in lines)
            panel.draw(canvas, state, font)
            top = panel.detail_scroll
            for _ in range(len(lines)):
                panel.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_PAGEDOWN), state, simulation.commands.submit)
                panel.draw(canvas, state, font)
            assert not simulation.commands.pending()
            inspected.append({'id': skill.id, 'detail_lines': len(lines), 'first_scroll': top, 'last_scroll': panel.detail_scroll})
        for index, name in enumerate(('skills', 'attributes', 'presets', 'paragon', 'talents')):
            panel.select_tab(index)
            panel.detail_scroll = panel.talent_scroll = panel.preset_detail_scroll = 0
            snapshot = save(class_id+'-'+name, panel.draw, state)
            if class_id == 'warrior': atlas.append(snapshot)
        assert simulation.snapshot() == state and simulation.rng.getstate() == rng
        receipt['classes'][class_id] = {'skills_inspected': inspected, 'all_five_tabs_rendered': True,
                                       'snapshot_and_rng_unchanged': True}

    simulation = Simulation(start='town', progression=Progression(40))
    for seed, base in enumerate(('iron_sword', 'copper_ring', 'plate_chest', 'silver_amulet')):
        simulation.items.inventory.add(generate_item(base, Rarity.RARE, 30, Random(seed)))
    simulation.economy.wallet.gain(10000)
    simulation.crafting.balances.update(scrap=200, arcane_dust=200)
    state = simulation.snapshot()
    panel = ItemPanel(open=True, selected_id=state.inventory[0].id)
    atlas.append(save('inventory', panel.draw, state))
    panel.stats_page = True
    atlas.append(save('inventory-stats', panel.draw, state))
    for name, service, page in (('merchant', 'merchant', 0), ('potions', 'merchant', 1),
                                ('sell', 'merchant', 2), ('salvage', 'forge', 0),
                                ('reroll', 'forge', 1), ('legendary', 'forge', 2),
                                ('enhance', 'forge', 3), ('stash', 'stash', 0)):
        host = TownServicePanel(service=service)
        if service != 'stash': host.select_tab(page)
        host.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_DOWN), state, simulation.commands.submit)
        atlas.append(save(name, host.draw, state))
    assert simulation.snapshot() == state
    sheet = pygame.Surface((480*3, 270*((len(atlas)+2)//3)))
    sheet.fill((8, 9, 15))
    for index, rendered in enumerate(atlas):
        sheet.blit(rendered, (index % 3*480, index//3*270))
    pygame.image.save(sheet, str(args.output/'overview.png'))
    (args.output/'receipt.json').write_text(json.dumps(receipt, indent=2)+'\n')
    print(f'{len(CLASSES)} classes, {sum(len(c["skills_inspected"]) for c in receipt["classes"].values())} skills, '
          f'{len(receipt["screenshots"])} panel screenshots: {args.output}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
