"""Wide character workspace: simultaneous facts and one input owner."""
from dataclasses import fields, replace
from random import Random

import pygame
import pytest

from scriptfall.game.classes import CLASSES
from scriptfall.game.commands import EquipItem, SetItemProtected, UnequipItem
from scriptfall.game.items.definitions import BASE_ITEMS
from scriptfall.game.items.generation import generate_item
from scriptfall.game.items.models import Rarity
from scriptfall.game.items.slots import EquipmentSlot, SLOT_TYPES
from scriptfall.game.progression import Progression
from scriptfall.game.simulation import Simulation
from scriptfall.game.stats import Stats
from scriptfall.ui.character_overview import (ATTRIBUTES, CONTENT, DETAIL_BODY,
    DETAILS, EQUIPMENT, FOCUS_ORDER, INVENTORY, LOGICAL_SIZE, SKILLS,
    CharacterOverview)
from scriptfall.ui.display import DisplayTransform
from scriptfall.ui.fonts import ui_font
from scriptfall.ui.hud import slot_status
from scriptfall.ui.navigation import wrapped_lines


def key(code, **kwargs):
    return pygame.event.Event(pygame.KEYDOWN, key=code, mod=kwargs.pop('mod', 0), **kwargs)


def click(point):
    return pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=point)


def character(class_id='warrior', equipped=False):
    game = Simulation(class_id, 123, start='town', progression=Progression(40))
    for index, slot in enumerate(EquipmentSlot):
        base = next(base.id for base in BASE_ITEMS.values() if base.item_type in SLOT_TYPES[slot])
        item = generate_item(base, Rarity.RARE, 30, Random(index))
        game.items.inventory.add(item)
        if equipped:
            game._command(EquipItem(item.id, slot))
    return game


def test_three_columns_show_all_equipment_stats_and_four_skills_together():
    game = character(equipped=True); state = game.snapshot(); panel = CharacterOverview()
    rows, headings = panel.stat_rows()
    assert {row.action.split(':', 1)[1] for row in rows} == {field.name for field in fields(Stats)}
    assert len(rows) == 20 and {title for title, _ in headings} == {'Core', 'Offense', 'Defense', 'Utility'}
    assert len(panel.equipment_rows(state)) == 9
    assert len(panel.skill_rows()) == 4
    for rect, controls in ((EQUIPMENT, panel.equipment_rows(state)), (ATTRIBUTES, rows), (SKILLS, panel.skill_rows())):
        assert all(rect.contains(control.rect) for control in controls)
        assert all(not left.rect.colliderect(right.rect) for i, left in enumerate(controls) for right in controls[i+1:])
        assert not rect.colliderect(DETAILS)
    assert CONTENT.contains(DETAIL_BODY)
    assert all(CONTENT.contains(control.rect) for control in panel.controls(state))
    assert any(line.startswith('BASE:') for line in panel.detail_messages(state)[:3])


def test_keyboard_focus_selects_all_nine_slots_and_submits_only_unequip_commands():
    game = character(equipped=True); state = game.snapshot(); panel = CharacterOverview(); commands = []
    for index, slot in enumerate(EquipmentSlot):
        panel.handle(key(pygame.K_RETURN), state, commands.append)
        assert commands[-1] == UnequipItem(slot)
        if index < 8: panel.handle(key(pygame.K_DOWN), state, commands.append)
    assert len(commands) == 9
    assert panel.focus == panel.selection == 'equipment'
    for expected in FOCUS_ORDER[1:]+('equipment',):
        panel.handle(key(pygame.K_TAB), state, commands.append)
        assert panel.focus == expected
    panel.handle(key(pygame.K_TAB, mod=pygame.KMOD_SHIFT), state, commands.append)
    assert panel.focus == 'actions'


def test_inventory_equip_protect_and_page_requests_have_mouse_keyboard_parity():
    game = character(); state = game.snapshot(); panel = CharacterOverview(); commands = []
    panel.handle(click(panel.inventory_rows(state)[0].rect.center), state, commands.append)
    item = state.inventory[0]
    assert panel.focus == panel.selection == 'inventory' and panel.selected_item_id == item.id
    panel.handle(key(pygame.K_RETURN), state, commands.append)
    assert commands == [EquipItem(item.id)]
    protect = next(c for c in panel.controls(state) if c.action == 'protect')
    panel.handle(click(protect.rect.center), state, commands.append)
    assert commands[-1] == SetItemProtected(item.id, True, state.character_id)
    for page in ('inventory', 'skills'):
        control = next(c for c in panel.controls(state) if c.action == page)
        panel.handle(click(control.rect.center), state, commands.append)
        assert panel.take_request() == page and panel.take_request() is None
    assert len(commands) == 2


def test_item_identity_survives_reorder_and_removal_never_retargets_action():
    game = character(); state = game.snapshot(); panel = CharacterOverview(); commands = []
    panel.handle(click(panel.inventory_rows(state)[0].rect.center), state, commands.append)
    chosen = panel.selected_item_id
    reordered = replace(state, inventory=tuple(reversed(state.inventory)))
    panel.handle(key(pygame.K_RETURN), reordered, commands.append)
    assert commands == [EquipItem(chosen)]
    missing = replace(state, inventory=tuple(i for i in state.inventory if i.id != chosen))
    panel.handle(key(pygame.K_RETURN), missing, commands.append)
    assert len(commands) == 1 and panel.selected_item_id is None
    assert not panel.controls(missing)[0].enabled
    panel.handle(key(pygame.K_DOWN), missing, commands.append)
    panel.handle(key(pygame.K_RETURN), missing, commands.append)
    assert commands[-1] == EquipItem(missing.inventory[0].id)


def test_full_inventory_disables_unequip_with_visible_reason():
    game = character(equipped=True); state = game.snapshot()
    state = replace(state, inventory_capacity=0)
    panel = CharacterOverview(); commands = []
    panel.handle(key(pygame.K_RETURN), state, commands.append)
    assert not commands and not panel.controls(state)[0].enabled
    assert 'Inventory is full' in '\n'.join(panel.detail_messages(state))


def test_keyboard_skill_and_stat_inspection_request_the_same_workspace_pages():
    game = character(); state = game.snapshot(); panel = CharacterOverview(); commands = []
    panel.handle(click(panel.skill_rows()[2].rect.center), state, commands.append)
    assert panel.focus == panel.selection == 'skills' and panel.selected_skill_slot == 2
    panel.handle(key(pygame.K_RETURN), state, commands.append)
    assert panel.take_request() == 'skills' and not commands
    stat = next(c for c in panel.stat_rows()[0] if c.action == 'stats:critical_damage')
    panel.handle(click(stat.rect.center), state, commands.append)
    assert panel.selected_stat == 'critical_damage'
    assert 'multiplier' in '\n'.join(panel.detail_messages(state))
    panel.handle(key(pygame.K_RETURN), state, commands.append)
    assert panel.take_request() == 'attributes' and not commands


def test_wheel_scrolls_only_hovered_inventory_or_details_region():
    game = character(); state = game.snapshot(); panel = CharacterOverview(); commands = []
    panel.handle(click(panel.inventory_rows(state)[0].rect.center), state, commands.append)
    selected = panel.selected_item_id
    panel.handle(pygame.event.Event(pygame.MOUSEWHEEL, y=-4, pos=INVENTORY.center), state, commands.append)
    assert panel.inventory_scroll == 4 and panel.detail_scroll == 0 and panel.selected_item_id == selected
    panel.handle(pygame.event.Event(pygame.MOUSEWHEEL, y=-3, pos=DETAILS.center), state, commands.append)
    assert panel.detail_scroll == 3 and panel.inventory_scroll == 4 and panel.selected_item_id == selected
    panel.handle(pygame.event.Event(pygame.MOUSEWHEEL, y=-7, pos=ATTRIBUTES.center), state, commands.append)
    assert panel.detail_scroll == 3 and panel.inventory_scroll == 4 and not commands


@pytest.mark.parametrize('window', [(1280, 720), (1920, 1080), (2560, 1440), (1280, 900), (960, 540)])
def test_pointer_geometry_respects_scaling_bars_and_control_gaps(window):
    game = character(); state = game.snapshot(); panel = CharacterOverview(); commands = []
    transform = DisplayTransform(LOGICAL_SIZE, window)
    rect = transform.rect
    target = panel.inventory_rows(state)[0].rect.center
    projected = (rect.x+target[0]*rect.width/1280, rect.y+target[1]*rect.height/720)
    assert panel.handle(click(projected), state, commands.append, transform)
    assert panel.selection == 'inventory' and panel.selected_item_id == state.inventory[0].id
    # The gap after the first action has no command or page request.
    gap = (324, 653)
    projected = (rect.x+gap[0]*rect.width/1280, rect.y+gap[1]*rect.height/720)
    panel.handle(click(projected), state, commands.append, transform)
    panel.handle(click((0, 0)), state, commands.append, transform)
    assert not commands and panel.take_request() is None


def test_escape_and_brackets_remain_workspace_owned_and_repeat_cannot_equip():
    game = character(); state = game.snapshot(); panel = CharacterOverview(); commands = []
    panel.handle(click(panel.inventory_rows(state)[0].rect.center), state, commands.append)
    for code in (pygame.K_ESCAPE, pygame.K_LEFTBRACKET, pygame.K_RIGHTBRACKET):
        assert panel.handle(key(code), state, commands.append) is False
    panel.handle(key(pygame.K_RETURN, repeat=True), state, commands.append)
    assert not commands and panel.take_request() is None
    panel.handle(key(pygame.K_DOWN, repeat=True), state, commands.append)
    assert panel.selected_item_id == state.inventory[1].id


@pytest.mark.parametrize('class_id', CLASSES)
def test_all_classes_render_all_selected_details_without_state_or_rng_mutation(class_id):
    pygame.font.init(); font = ui_font(18); canvas = pygame.Surface(LOGICAL_SIZE)
    game = character(class_id, equipped=True); state = game.snapshot()
    before_rng = game.rng.getstate(), game.items.rng.getstate()
    panel = CharacterOverview()
    canvas.fill((7, 9, 11))
    for control in (*panel.equipment_rows(state), *panel.stat_rows()[0], *panel.skill_rows()):
        panel.handle(click(control.rect.center), state, game.commands.submit)
        panel.draw(canvas, state, font)
        lines = wrapped_lines(panel.detail_messages(state, font), font, DETAIL_BODY.width-8)
        assert all(font.size(line)[0] <= DETAIL_BODY.width-8 for line in lines)
        for _ in range(len(lines)):
            panel.handle(key(pygame.K_PAGEDOWN), state, game.commands.submit)
            panel.draw(canvas, state, font)
    assert canvas.get_at((0, 0))[:3] == (7, 9, 11)  # Header belongs to workspace.
    assert game.snapshot() == state
    assert (game.rng.getstate(), game.items.rng.getstate()) == before_rng
    assert not game.commands.pending()


def test_character_change_clears_selection_scroll_and_unconsumed_page_request():
    first = character(); second = character('mage')
    state = first.snapshot(); panel = CharacterOverview()
    panel.handle(click(panel.inventory_rows(state)[1].rect.center), state, first.commands.submit)
    panel.requested_page = 'skills'; panel.detail_scroll = 7; panel.inventory_scroll = 5
    changed = replace(second.snapshot(), character_id='another-character')
    panel.detail_messages(changed)
    assert panel.focus == panel.selection == 'equipment'
    assert panel.detail_scroll == panel.inventory_scroll == 0
    assert panel.take_request() is None


def test_long_item_name_and_last_description_line_remain_in_scrollable_details():
    pygame.font.init(); font = ui_font(18); game = character(); state = game.snapshot()
    original = state.inventory[0]
    long_name = 'Complete ancient equipment name '*16+'FINAL NAME'
    item = replace(original, name=long_name)
    state = replace(state, inventory=(item, *state.inventory[1:]))
    panel = CharacterOverview(); panel.handle(click(panel.inventory_rows(state)[0].rect.center), state, game.commands.submit)
    lines = wrapped_lines(panel.detail_messages(state, font), font, DETAIL_BODY.width-8)
    assert long_name in ' '.join(lines)
    assert lines[-1] == 'Item ID: '+item.id
    canvas = pygame.Surface(LOGICAL_SIZE)
    panel.draw(canvas, state, font)
    panel.handle(key(pygame.K_PAGEDOWN), state, game.commands.submit)
    panel.draw(canvas, state, font)
    assert panel.detail_scroll > 0


def test_all_four_skill_slot_states_are_identifiable_in_the_same_frame():
    pygame.font.init(); delegate = ui_font(18); labels = []
    class RecordingFont:
        def render(self, text, *args):
            labels.append(text)
            return delegate.render(text, *args)
        def size(self, text): return delegate.size(text)
        def get_linesize(self): return delegate.get_linesize()
    game = character(); state = game.snapshot()
    active = next(s for s in state.skill_catalog if s.category == 'active')
    expensive = next(s for s in state.skill_catalog if s.category == 'active' and s.effective_resource_cost and s.id != active.id)
    passive = next(s for s in state.skill_catalog if s.category == 'passive')
    catalog = tuple(replace(s, remaining_cooldown=4.2) if s.id == active.id else
                    replace(s, rank=1) if s.id == passive.id else s for s in state.skill_catalog)
    state = replace(state, resource=0, skill_catalog=catalog,
                    skill_slots=(active.id, passive.id, None, expensive.id))
    panel = CharacterOverview()
    panel.draw(pygame.Surface(LOGICAL_SIZE), state, RecordingFont())
    text = '\n'.join(labels)
    assert 'Cooldown 4.2s' in text and 'Passive R1' in text
    assert 'Empty - bind in Skill gems' in text and 'Need ' in text


def test_level_one_overview_shows_charge_and_war_cry_locked_like_game_hud():
    pygame.font.init(); delegate = ui_font(18); labels = []
    class RecordingFont:
        def render(self, text, *args):
            labels.append(text)
            return delegate.render(text, *args)
        def size(self, text): return delegate.size(text)
        def get_linesize(self): return delegate.get_linesize()
    game = Simulation('warrior', start='town')
    state = game.snapshot()
    panel = CharacterOverview()
    panel.draw(pygame.Surface(LOGICAL_SIZE), state, RecordingFont())
    for skill_id, level in (('charge', 6), ('war_cry', 10)):
        skill = next(skill for skill in state.skill_catalog if skill.id == skill_id)
        assert not skill.unlocked and skill_id in state.skill_slots
        expected = f'Locked: level {level} / rank {skill.rank}'
        assert expected in labels and delegate.size(expected)[0] <= panel.skill_rows()[skill.slot].rect.width-14
        panel.handle(click(panel.skill_rows()[skill.slot].rect.center), state, game.commands.submit)
        details = panel.detail_messages(state, delegate)
        assert slot_status(skill, state) == f'Locked: level {level}'
        assert f'Locked: level {level}' in details
        assert f'Slot {skill.slot+1} / active / rank {skill.rank}' in details
    assert game.snapshot() == state and not game.commands.pending()


def test_complete_shared_skill_readiness_remains_in_details_when_card_elides():
    pygame.font.init(); font = ui_font(18)
    game = character(); state = game.snapshot()
    skill = next(skill for skill in state.skill_catalog if skill.slot is not None and skill.effective_resource_cost)
    state = replace(state, resource=0, resource_name='The exceptionally long resource name '*12+'FINAL RESOURCE')
    expected = slot_status(skill, state)
    assert font.size(expected)[0] > CharacterOverview.skill_rows()[skill.slot].rect.width-14
    panel = CharacterOverview()
    panel.handle(click(panel.skill_rows()[skill.slot].rect.center), state, game.commands.submit)
    panel.draw(pygame.Surface(LOGICAL_SIZE), state, font)
    messages = panel.detail_messages(state, font)
    assert expected in messages
    lines = wrapped_lines(messages, font, DETAIL_BODY.width-8)
    assert expected in ' '.join(lines)
    assert all(font.size(line)[0] <= DETAIL_BODY.width-8 for line in lines)
