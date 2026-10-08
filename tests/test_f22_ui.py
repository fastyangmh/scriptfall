"""Bounded Build catalog interaction and text geometry regressions."""
from dataclasses import replace
import pygame
import pytest
from scriptfall.game.classes import CLASSES
from scriptfall.game.simulation import Simulation
from scriptfall.ui.builds import BuildPanel, skill_row_label
from scriptfall.ui.display import DisplayTransform
from scriptfall.ui.fonts import ui_font


@pytest.mark.parametrize('class_id', CLASSES)
def test_skill_catalog_wheel_bounds_selection_and_command_identity(class_id):
    state = Simulation(class_id).snapshot()
    panel = BuildPanel(open=True)
    commands = []
    for _ in state.skill_catalog:
        assert panel.handle(pygame.event.Event(pygame.MOUSEWHEEL, y=-1, pos=(20, 50)), state, commands.append)
    assert panel.selected == len(state.skill_catalog) - 1
    assert commands == []
    panel.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN), state, commands.append)
    assert commands[-1].skill_id == state.skill_catalog[-1].id
    panel.handle(pygame.event.Event(pygame.MOUSEWHEEL, y=100, pos=(20, 50)), state, commands.append)
    assert panel.selected == 0


@pytest.mark.parametrize('class_id', CLASSES)
def test_current_skill_names_fit_list_column_and_remain_inspectable(class_id):
    pygame.font.init()
    try:
        font = ui_font(14)
        state = Simulation(class_id).snapshot()
        panel = BuildPanel(open=True)
        for index, skill in enumerate(state.skill_catalog):
            label = skill_row_label(skill, True, font)
            assert font.size(label)[0] <= 220
            assert label.endswith(f'R{skill.rank} {skill.category}')
            panel.selected = index
            panel.draw(pygame.Surface((480, 270)), state, font)
            assert panel.scroll <= panel.selected < panel.scroll + 7
            assert len(skill.name) <= 64  # selected name has two reserved lines
            assert all(font.size(line)[0] <= 220 for line in __import__('textwrap').wrap(skill.name, 32))
    finally:
        pygame.font.quit()


def test_build_click_detail_column_and_letterbox_do_not_change_slot():
    panel = BuildPanel(open=True, slot=2)
    state = Simulation().snapshot()
    transform = DisplayTransform((480, 270), (1000, 600))
    for pos in ((900, 410), (0, 0)):
        assert panel.handle(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=pos), state, lambda c: pytest.fail('click submitted command'), transform)
        assert panel.slot == 2


@pytest.mark.parametrize('kind', ('enhance', 'forge'))
def test_service_selection_follows_id_and_removed_item_cancels_quote(kind):
    from random import Random
    from scriptfall.game.items.generation import generate_item
    from scriptfall.game.items.models import Rarity
    from scriptfall.game.items.views import item_view
    from scriptfall.ui.enhance import EnhancementPanel
    from scriptfall.ui.forge import ForgePanel
    items = tuple(item_view(generate_item('iron_sword', Rarity.RARE, 10, Random(seed))) for seed in (1, 2, 3))
    state = replace(Simulation(start='town').snapshot(), inventory=items)
    panel = EnhancementPanel(index=1) if kind == 'enhance' else ForgePanel(open=True, item_index=1, tab=1)
    assert panel.selected(state).id == items[1].id
    reordered = replace(state, inventory=tuple(reversed(items)))
    assert panel.selected(reordered).id == items[1].id
    panel.confirmation = object()
    missing = replace(state, inventory=(items[0], items[2]))
    assert panel.selected(missing) is None
    assert panel.confirmation is None
    commands = []
    panel.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN), missing, commands.append)
    assert commands == []
    panel.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_DOWN), missing, commands.append)
    assert panel.selected(missing) is not None


@pytest.mark.parametrize('kind', ('enhance', 'forge'))
def test_service_character_change_invalidates_pending_quote(kind):
    from types import SimpleNamespace
    from scriptfall.ui.enhance import EnhancementPanel
    from scriptfall.ui.forge import ForgePanel
    item = SimpleNamespace(id='stable-item')
    panel = EnhancementPanel() if kind == 'enhance' else ForgePanel()
    state = SimpleNamespace(character_id='one', inventory=(item,), equipment=())
    panel.selected(state)
    panel.confirmation = object()
    panel.selected(SimpleNamespace(character_id='two', inventory=(item,), equipment=()))
    assert panel.confirmation is None
