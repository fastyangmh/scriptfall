"""Complete management workflows use one focus/geometry and domain commands."""
from dataclasses import replace
from random import Random

import pygame
import pytest

from scriptfall.game.classes import CLASSES
from scriptfall.game.commands import (AllocateAttribute, AllocateTalent, BuyItem,
    ChooseDungeonEvent, EquipItem, RespecSkills, SaveBuildPreset, UnequipItem)
from scriptfall.game.items.definitions import BASE_ITEMS
from scriptfall.game.items.generation import generate_item
from scriptfall.game.items.models import Rarity
from scriptfall.game.items.slots import EquipmentSlot, SLOT_TYPES
from scriptfall.game.progression import Progression
from scriptfall.game.simulation import Simulation
from scriptfall.ui.builds import BuildPanel, skill_detail_lines
from scriptfall.ui.display import DisplayTransform
from scriptfall.ui.dungeon_events import DungeonEventPanel
from scriptfall.ui.items import ItemPanel
from scriptfall.ui.navigation import wrapped_lines
from scriptfall.ui.services import TownServicePanel


def key(code, **kw):
    return pygame.event.Event(pygame.KEYDOWN, key=code, mod=kw.pop('mod', 0), **kw)


def click(pos):
    return pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=pos)


def press_control(panel, action, state, commands):
    control = next(c for c in panel.controls() if c.action == action)
    panel.handle(click(control.rect.center), state, commands.append)


def game(class_id='warrior'):
    return Simulation(class_id, start='town', progression=Progression(40))


def add_item(g, base='iron_sword', seed=1):
    item = generate_item(base, Rarity.RARE, 30, Random(seed))
    g.items.inventory.add(item)
    return item


def test_keyboard_reaches_and_unequips_every_equipment_slot():
    g = game()
    for index, slot in enumerate(EquipmentSlot):
        base = next(base.id for base in BASE_ITEMS.values() if base.item_type in SLOT_TYPES[slot])
        item = add_item(g, base, index)
        g._command(EquipItem(item.id, slot))
    panel = ItemPanel(open=True)
    panel.handle(key(pygame.K_TAB), g.snapshot(), g.commands.submit)
    assert panel.focus == 'equipment'
    for index, slot in enumerate(EquipmentSlot):
        assert panel.selected_slot == slot
        assert panel.selected(g.snapshot()) is not None
        panel.handle(key(pygame.K_RETURN), g.snapshot(), g.commands.submit)
        assert g.commands.drain() == (UnequipItem(slot),)
        if index < 8:
            panel.handle(key(pygame.K_DOWN), g.snapshot(), g.commands.submit)
    panel.handle(key(pygame.K_TAB, mod=pygame.KMOD_SHIFT), g.snapshot(), g.commands.submit)
    assert panel.focus == 'inventory'


def test_inventory_pointer_actions_ring_choices_and_full_details():
    g = game()
    ring = add_item(g, 'copper_ring')
    panel = ItemPanel(open=True)
    panel.handle(click((20, 36)), g.snapshot(), g.commands.submit)
    commands = []
    press_control(panel, 'ring_2', g.snapshot(), commands)
    assert commands == [EquipItem(ring.id, EquipmentSlot.RING_2)]
    for action in ('compare', 'stats'):
        press_control(panel, action, g.snapshot(), commands)
    assert panel.comparison_page and panel.stats_page
    panel.handle(key(pygame.K_ESCAPE), g.snapshot(), commands.append)
    assert panel.open and not panel.stats_page and not panel.comparison_page
    panel.handle(key(pygame.K_ESCAPE), g.snapshot(), commands.append)
    assert not panel.open


@pytest.mark.parametrize('window', [(580, 270), (1060, 540), (1540, 810), (240, 135), (960, 400)])
def test_drawn_inventory_controls_hit_same_transformed_target(window):
    g = game(); item = add_item(g)
    panel = ItemPanel(open=True, selected_id=item.id)
    button = next(c for c in panel.controls() if c.action == 'equip')
    transform = DisplayTransform((480, 270), window)
    x, y = button.rect.center
    # Project through the renderer's actual output rectangle, including bars.
    viewport = transform.rect
    pos = (viewport.x+x*viewport.width/480, viewport.y+y*viewport.height/270)
    panel.handle(click(pos), g.snapshot(), g.commands.submit, transform)
    assert g.commands.drain() == (EquipItem(item.id),)
    panel.handle(click((0, 0)), g.snapshot(), g.commands.submit, transform)
    assert not g.commands.pending()


def test_tab_changes_focus_brackets_change_pages_and_mouse_matches():
    g = game(); panel = BuildPanel(open=True)
    state = g.snapshot()
    for expected in ('slots', 'details', 'actions', 'list'):
        panel.handle(key(pygame.K_TAB), state, g.commands.submit)
        assert panel.focus == expected and panel.tab_index == 0
    panel.handle(key(pygame.K_TAB, mod=pygame.KMOD_SHIFT), state, g.commands.submit)
    assert panel.focus == 'actions'
    for expected in (1, 2, 3, 4, 0):
        panel.handle(key(pygame.K_RIGHTBRACKET), state, g.commands.submit)
        assert panel.tab_index == expected and panel.focus == 'list'
    panel.handle(key(pygame.K_LEFTBRACKET), state, g.commands.submit)
    assert panel.tab_index == 4
    for index, tab in enumerate(panel.tabs()):
        panel.handle(click(tab.rect.center), state, g.commands.submit)
        assert panel.tab_index == index


@pytest.mark.parametrize('tab, row, pending, command', [
    (1, (20, 45), 'pending_attribute', AllocateAttribute),
    (4, (20, 56), 'pending_talent', AllocateTalent),
])
def test_build_mouse_select_preview_cancel_confirm(tab, row, pending, command):
    g = game(); panel = BuildPanel(open=True); panel.select_tab(tab)
    state = g.snapshot(); commands = []
    panel.handle(click(row), state, commands.append)
    press_control(panel, 'learn_upgrade', state, commands)
    assert getattr(panel, pending) and not commands
    press_control(panel, 'back', state, commands)
    assert getattr(panel, pending) is None and panel.open
    press_control(panel, 'learn_upgrade', state, commands)
    panel.handle(key(pygame.K_RETURN, repeat=True), state, commands.append)
    assert not commands
    press_control(panel, 'learn_upgrade', state, commands)
    assert len(commands) == 1 and isinstance(commands[0], command)


def test_skill_reset_is_explicit_confirm_and_blank_space_never_activates():
    g = game(); panel = BuildPanel(open=True); commands = []; state = g.snapshot()
    press_control(panel, 'respec', state, commands)
    assert panel.pending_skill == 'respec' and not commands
    panel.handle(click((479, 243)), state, commands.append)
    assert not commands and panel.pending_skill
    press_control(panel, 'learn_upgrade', state, commands)
    assert commands == [RespecSkills()]


def test_mouse_reset_preview_focuses_keyboard_confirm_without_retargeting():
    g = game(); panel = BuildPanel(open=True); commands = []; state = g.snapshot()
    press_control(panel, 'respec', state, commands)
    assert panel.focus == 'actions' and panel.action_index == 0 and not commands
    panel.handle(key(pygame.K_RETURN), state, commands.append)
    assert commands == [RespecSkills()]


def test_preset_mouse_naming_owns_game_and_page_keys_and_can_save():
    g = game(); panel = BuildPanel(open=True, presets_tab=True); commands = []
    press_control(panel, 'preset_save', g.snapshot(), commands)
    assert panel.naming
    for code in (pygame.K_TAB, pygame.K_RIGHTBRACKET, pygame.K_w, pygame.K_b, pygame.K_SPACE):
        panel.handle(key(code), g.snapshot(), commands.append)
    assert panel.naming and panel.presets_tab and not commands
    panel.handle(pygame.event.Event(pygame.TEXTINPUT, text='台灣 wasd'), g.snapshot(), commands.append)
    press_control(panel, 'learn_upgrade', g.snapshot(), commands)
    assert commands == [SaveBuildPreset('台灣 wasd', False)]


@pytest.mark.parametrize('service, initial', [('merchant', 0), ('forge', 0)])
def test_service_tabs_and_back_use_exact_drawn_rectangles(service, initial):
    g = game(); panel = TownServicePanel(service=service); state = g.snapshot()
    for index, tab in enumerate(panel.tabs()):
        panel.handle(click(tab.rect.center), state, g.commands.submit)
        actual = (2 if panel.selling else 1 if panel.category == 'consumables' else 0) if service == 'merchant' else 3 if panel.enhancing else panel.forge.tab
        assert actual == index
    panel.handle(click((479, 265)), state, g.commands.submit)
    assert panel.open and not g.commands.pending()
    current = panel.current_panel()
    back = next(c for c in current.controls() if c.action == 'back')
    panel.handle(click(back.rect.center), state, g.commands.submit)
    assert not panel.open


def test_purchase_second_event_required_repeat_ignored_and_quote_invalidates():
    g = game(); panel = TownServicePanel(service='merchant'); state = g.snapshot()
    panel.handle(key(pygame.K_RETURN), state, g.commands.submit)
    assert isinstance(panel.confirmation, BuyItem) and not g.commands.pending()
    panel.handle(key(pygame.K_RETURN, repeat=True), state, g.commands.submit)
    assert not g.commands.pending()
    changed = replace(state, economy_sequence=state.economy_sequence+1)
    panel.handle(key(pygame.K_RETURN), changed, g.commands.submit)
    assert not g.commands.pending() and panel.confirmation.sequence == changed.economy_sequence
    panel.handle(key(pygame.K_RETURN), changed, g.commands.submit)
    assert len(g.commands.drain()) == 1


@pytest.mark.parametrize('class_id', CLASSES)
def test_all_class_skill_facts_are_scrollable_and_draw_does_not_mutate(class_id):
    pygame.font.init()
    font = pygame.font.Font(None, 12); surface = pygame.Surface((480, 270))
    g = game(class_id); panel = BuildPanel(open=True); before = g.snapshot()
    rng = g.rng.getstate()
    for index, skill in enumerate(before.skill_catalog):
        panel.selected = index
        lines = skill_detail_lines(skill, font)
        assert all(font.size(line)[0] <= 232 for line in lines)
        assert skill.name in ' '.join(lines)
        panel.draw(surface, before, font)
        panel.handle(key(pygame.K_PAGEDOWN), before, g.commands.submit)
        panel.draw(surface, before, font)
    for tab in range(5):
        panel.select_tab(tab)
        panel.draw(surface, before, font)
    assert g.snapshot() == before and g.rng.getstate() == rng and not g.commands.pending()


def test_pixel_wrapping_keeps_long_names_ids_and_last_character():
    pygame.font.init(); font = pygame.font.Font(None, 12)
    message = 'A'*140+' 中文 tail'
    lines = wrapped_lines([message], font, 60)
    assert ''.join(lines).replace(' ', '') == message.replace(' ', '')
    assert all(font.size(line)[0] <= 60 for line in lines)


def test_details_wheel_never_changes_another_region_selection():
    pygame.font.init(); g = game(); state = g.snapshot(); panel = BuildPanel(open=True)
    panel.handle(pygame.event.Event(pygame.MOUSEWHEEL, y=-3, pos=(300, 80)), state, g.commands.submit)
    assert panel.selected == 0 and panel.detail_scroll == 3
    panel.handle(pygame.event.Event(pygame.MOUSEWHEEL, y=-3, pos=(475, 265)), state, g.commands.submit)
    assert panel.selected == 0 and panel.detail_scroll == 3


def test_inventory_stats_wheel_scrolls_stats_and_never_carried_items():
    g = game(); add_item(g); state = g.snapshot(); panel = ItemPanel(open=True)
    panel.handle(key(pygame.K_RIGHTBRACKET), state, g.commands.submit)
    assert panel.stats_page and panel.focus == 'details'
    panel.handle(pygame.event.Event(pygame.MOUSEWHEEL, y=-3, pos=(30, 50)), state, g.commands.submit)
    assert panel.detail_scroll == 3 and panel.scroll == 0 and panel.selected_id is None


def test_preset_selection_tracks_identity_and_removal_requires_reselection():
    from scriptfall.game.commands import DeleteBuildPreset, ApplyBuildPreset
    g = game()
    g._command(SaveBuildPreset('One'))
    g._command(SaveBuildPreset('Two'))
    state = g.snapshot()
    panel = BuildPanel(open=True, presets_tab=True)
    panel.handle(key(pygame.K_DOWN), state, g.commands.submit)
    chosen = panel.preset_selected_id
    assert chosen == state.build_presets[1].id
    reordered = replace(state, build_presets=tuple(reversed(state.build_presets)))
    panel.handle(key(pygame.K_RETURN), reordered, g.commands.submit)
    assert panel.pending_preset == ('apply', chosen)
    g._command(DeleteBuildPreset(chosen))
    panel.handle(key(pygame.K_RETURN), g.snapshot(), g.commands.submit)
    assert panel.pending_preset is None and not g.commands.pending()
    assert panel.preset_selection_missing
    panel.handle(key(pygame.K_DOWN), g.snapshot(), g.commands.submit)
    panel.handle(key(pygame.K_RETURN), g.snapshot(), g.commands.submit)
    panel.handle(key(pygame.K_RETURN), g.snapshot(), g.commands.submit)
    assert g.commands.drain() == (ApplyBuildPreset(g.snapshot().build_presets[0].id, 'full'),)


@pytest.mark.parametrize('page', [1, 2, 3])
def test_forge_empty_space_does_not_select_or_confirm(page):
    g = game(); add_item(g)
    host = TownServicePanel(service='forge'); host.select_tab(page)
    state = g.snapshot()
    current = host.current_panel()
    before = (getattr(current, 'index', None), getattr(current, 'choice', None))
    for point in ((479, 250), (0, 0), (200, 210), (468, 269)):
        host.handle(click(point), state, g.commands.submit)
    assert host.open and not getattr(current, 'confirmation', None) and not g.commands.pending()
    assert before == (getattr(current, 'index', None), getattr(current, 'choice', None))


def test_event_keyboard_select_cancel_and_accept_preserve_live_simulation():
    from tests.support.dungeon_events import event_game
    g, obj = event_game(); panel = DungeonEventPanel(); before = g.snapshot()
    assert panel.open_nearby(before)
    panel.handle(key(pygame.K_ESCAPE), before, g.commands.submit)
    assert not panel.open and not g.commands.pending()
    assert panel.open_nearby(before)
    panel.handle(key(pygame.K_TAB), before, g.commands.submit)
    panel.handle(key(pygame.K_RETURN), before, g.commands.submit)
    assert g.commands.drain() == (ChooseDungeonEvent(obj.id, 'leave'),)
    assert panel.open_nearby(before)
    panel.handle(key(pygame.K_RETURN), before, g.commands.submit)
    assert g.commands.drain() == (ChooseDungeonEvent(obj.id, 'accept'),)
    assert g.snapshot() == before
