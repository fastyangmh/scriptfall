"""Fixed movement, local preference repair and complete Settings/Controls routes."""
from dataclasses import fields, replace
import json
import subprocess
import sys
import warnings
import pygame
import pytest
from scriptfall.persistence.mappers import Preferences
from scriptfall.ui.bindings import ACTION_REGISTRY, DEFAULT_BINDINGS, GameKeys, KEYMAP, Keymap, normalize_bindings
from scriptfall.ui.controls import ControlsPanel
from scriptfall.ui.display import DisplayTransform
from scriptfall.ui.release import Menu
from scriptfall.ui.settings import SETTINGS_ROWS, SettingsPanel


def key(code, mod=0):
    return pygame.event.Event(pygame.KEYDOWN, key=code, mod=mod)


def click(point):
    return pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=point)


@pytest.fixture(autouse=True)
def defaults(monkeypatch):
    monkeypatch.setenv('SDL_VIDEODRIVER', 'dummy')
    monkeypatch.setenv('SDL_AUDIODRIVER', 'dummy')
    KEYMAP.configure()
    yield
    KEYMAP.configure()
    pygame.display.quit()


@pytest.mark.parametrize('action', ['move_up', 'move_left', 'move_down', 'move_right'])
@pytest.mark.parametrize('candidate', ['w', 'a', 's', 'd', 'mouse 2', 'up', 'left', 'x'])
def test_movement_is_fixed_even_for_default_or_mouse_override(action, candidate):
    assert not ACTION_REGISTRY[action].remappable
    with pytest.raises(ValueError, match='fixed'):
        Keymap({action: (candidate,)})


@pytest.mark.parametrize('arrow', ['up', 'down', 'left', 'right'])
@pytest.mark.parametrize('action', ['evade', 'interact', 'loot_labels', 'target_next'])
def test_arrows_cannot_be_assigned_to_any_other_gameplay_action(action, arrow):
    with pytest.raises(ValueError, match='arrows'):
        Keymap({action: (arrow,)})


def test_wasd_never_enters_held_movement_but_arrows_do():
    state = GameKeys()
    for code in (pygame.K_w, pygame.K_a, pygame.K_s, pygame.K_d):
        assert state.press(key(code))
        assert not state.held
        assert state.movement().dx == state.movement().dy == 0
    state.press(key(pygame.K_UP)); state.press(key(pygame.K_RIGHT))
    assert state.movement().dx > 0 and state.movement().dy < 0
    state.press(key(pygame.K_LEFT))
    assert state.movement().dx == 0 and state.movement().dy < 0
    state.release(pygame.event.Event(pygame.KEYUP, key=pygame.K_LEFT))
    assert state.movement().dx > 0
    state.clear()
    assert state.movement().dx == state.movement().dy == 0
    assert not state.press(key(pygame.K_UP))
    state.release(pygame.event.Event(pygame.KEYUP, key=pygame.K_UP))
    assert state.press(key(pygame.K_UP))


def test_migration_repairs_only_old_movement_and_its_actual_conflicts():
    with pytest.warns(RuntimeWarning, match='Controls repaired'):
        prefs = Preferences(control_bindings={'move_up': ['w'], 'move_right': ['d'],
            'evade': ['up'], 'pickup': ['mouse 3'], 'interact': ['x'], 'inventory': ['a']},
            master_volume=.2, fullscreen=True, loot_show_common=False, auto_loot=True)
    assert dict(prefs.control_bindings) == {'pickup': ('mouse 3',), 'interact': ('x',), 'inventory': ('a',)}
    assert prefs.master_volume == .2 and prefs.fullscreen and not prefs.loot_show_common and prefs.auto_loot
    assert any('Move Up' in notice for notice in prefs.control_notices)
    assert any('Evade' in notice for notice in prefs.control_notices)
    assert 'control_notices' not in {field.name for field in fields(Preferences)}
    assert replace(prefs) == prefs
    compiled = Keymap(dict(prefs.control_bindings))
    assert compiled.keys('move_up') == (pygame.K_UP,)
    assert compiled.action(key(pygame.K_a)) == 'inventory'


def test_invalid_entries_and_custom_collisions_do_not_discard_independent_remaps():
    with warnings.catch_warnings():
        warnings.simplefilter('ignore', RuntimeWarning)
        result = dict(normalize_bindings([['evade', ['x']], ['pickup', ['x']], ['interact', ['y']],
                                         ['move_up', 123], ['inventory', []], ['broken'], [None, ['d']]]))
    assert result == {'evade': ('x',), 'interact': ('y',)}
    # Mutually consistent custom remaps may legitimately use each other's defaults.
    assert dict(normalize_bindings({'evade': ['f'], 'pickup': ['c']})) == {'evade': ('f',), 'pickup': ('c',)}


def test_raw_legacy_database_upgrade_and_new_process_preserve_other_preferences(tmp_path):
    from scriptfall.persistence.database import Database
    from scriptfall.persistence.repositories import SaveRepository
    from scriptfall.persistence.models import Setting
    path = tmp_path/'legacy.db'; database = Database(path); repo = SaveRepository(database)
    repo.save_preferences(Preferences(master_volume=.3, auto_loot=True, loot_show_magic=False))
    with database.sessions.begin() as session:
        session.merge(Setting(key='control_bindings', value_json=json.dumps({
            'move_up': ['w'], 'evade': ['right'], 'interact': ['x'], 'pickup': ['mouse 3']})))
    with pytest.warns(RuntimeWarning):
        prefs = repo.preferences()
    repo.save_preferences(prefs)
    database.close()
    code = '''import json,sys
from scriptfall.persistence.database import Database
from scriptfall.persistence.repositories import SaveRepository
from scriptfall.ui.bindings import Keymap
p=SaveRepository(Database(sys.argv[1])).preferences()
k=Keymap(dict(p.control_bindings))
print(json.dumps([k.label('move_up'),k.label('evade'),k.label('interact'),k.label('pickup'),p.master_volume,p.auto_loot,p.loot_show_magic,p.control_notices]))
'''
    values = json.loads(subprocess.check_output([sys.executable, '-c', code, str(path)], text=True))
    assert values == ['UP', 'C', 'X', 'Mouse 3', .3, True, False, []]


def test_controls_mouse_selection_rebind_confirmation_and_all_resets():
    panel = ControlsPanel(); prefs = Preferences(master_volume=.4)
    panel.selected = panel.actions.index('evade')
    row = next(rect for index, rect in panel.row_rects() if index == panel.selected)
    panel.handle(click(row.center), prefs)
    panel.handle(click(dict(panel.buttons())['Rebind'].center), prefs)
    assert panel.mode == 'capture'
    panel.handle(key(pygame.K_x), prefs)
    assert panel.mode == 'confirm' and not prefs.control_bindings
    _, prefs = panel.handle(click(dict(panel.buttons())['Apply'].center), prefs)
    assert KEYMAP.label('evade') == 'X'
    panel.handle(click(dict(panel.buttons())['Reset one'].center), prefs)
    assert panel.mode == 'reset_one' and KEYMAP.label('evade') == 'X'
    panel.handle(click(dict(panel.buttons())['Cancel'].center), prefs)
    assert panel.mode == 'list' and KEYMAP.label('evade') == 'X'
    panel.handle(click(dict(panel.buttons())['Reset all'].center), prefs)
    _, prefs = panel.handle(click(dict(panel.buttons())['Apply'].center), prefs)
    assert not prefs.control_bindings and prefs.master_volume == .4
    close, _ = panel.handle(click(dict(panel.buttons())['Back'].center), prefs)
    assert close


def test_settings_every_row_mouse_and_keyboard_and_letterbox_agree():
    panel = SettingsPanel(); panel.open = True; prefs = Preferences()
    pygame.font.init(); canvas = pygame.Surface((480, 270)); font = pygame.font.Font(None, 14)
    transform = DisplayTransform((480, 270), (1000, 540))
    for index, (name, _) in enumerate(SETTINGS_ROWS):
        panel.selected = index
        panel.draw(canvas, font, prefs)
        row = next(rect for row_index, rect in panel.row_rects() if row_index == index)
        minus, plus = panel.adjustment_rects(row)
        before = prefs
        _, prefs = panel.handle(click(plus.center), prefs)
        if name == 'controls':
            assert panel.controls_open
            panel.handle(key(pygame.K_ESCAPE), prefs)
        else:
            assert getattr(prefs, name) != getattr(before, name) or getattr(before, name) in (1., 3)
            _, prefs = panel.handle(click(minus.center), prefs)
        assert panel.selected == index
    _, same = panel.handle(click((1, 100)), prefs, transform)
    assert same == prefs and panel.open  # letterbox cannot hit a row
    panel.handle(click(panel.back_rect.center), prefs)
    assert not panel.open


def test_title_long_content_is_fully_scrollable_and_back_remains_visible(monkeypatch):
    pygame.font.init(); canvas = pygame.Surface((480, 270)); font = pygame.font.Font(None, 14)
    menu = Menu('Diagnostics', ('Back',), tuple('Long line '+str(i)+'x'*100 for i in range(60)))
    menu.draw(canvas, font)
    assert menu.option_y + menu._row_height <= canvas.get_height()
    assert len(menu._wrapped_lines) > len(menu.lines)
    menu.handle(key(pygame.K_END)); menu.draw(canvas, font)
    capacity = menu.text_capacity
    assert menu.text_scroll+capacity >= len(menu._wrapped_lines)
    assert menu.handle(click((60, menu.option_y+3))) == 'Back'
    menu.handle(key(pygame.K_HOME)); assert menu.text_scroll == 0
    selected = menu.selected
    monkeypatch.setattr(pygame.mouse, 'get_pos', lambda: (menu.padding-1, 44))
    menu.handle(pygame.event.Event(pygame.MOUSEWHEEL, y=-1))
    assert menu.text_scroll == 0 and menu.selected == selected
    monkeypatch.setattr(pygame.mouse, 'get_pos', lambda: (menu.padding+1, 44))
    menu.handle(pygame.event.Event(pygame.MOUSEWHEEL, y=-1)); assert menu.text_scroll > 0


def test_keyboard_target_reverse_and_ui_focus_reverse_use_distinct_contexts():
    assert KEYMAP.action(key(pygame.K_TAB)) == 'target_next'
    assert KEYMAP.action(key(pygame.K_TAB, pygame.KMOD_SHIFT)) == 'target_previous'
    assert KEYMAP.action(key(pygame.K_TAB, pygame.KMOD_SHIFT), 'navigation') == 'focus_previous'
    assert KEYMAP.action(key(pygame.K_TAB), 'editor') == 'indent'
    assert KEYMAP.action(key(pygame.K_LEFTBRACKET), 'editor') is None


def test_title_blocks_backend_repeat_without_flag_during_character_creation(tmp_path, monkeypatch):
    from scriptfall.diagnostics import configure_logging
    from scriptfall.paths import UserPaths
    from scriptfall.ui.release import title
    paths = UserPaths(tmp_path)
    schedule = iter([
        [key(pygame.K_RETURN), pygame.event.Event(pygame.KEYUP, key=pygame.K_RETURN)],
        [pygame.event.Event(pygame.TEXTINPUT, text='Nova'), key(pygame.K_RETURN), key(pygame.K_RETURN)],
        [pygame.event.Event(pygame.KEYUP, key=pygame.K_RETURN), key(pygame.K_DOWN), key(pygame.K_RETURN)],
    ])
    monkeypatch.setattr(pygame.event, 'get', lambda: next(schedule, []))
    result = title(paths, paths.database, configure_logging(paths), frames=4)
    assert result == dict(new=True, character_id=None, name='Nova', class_id='ranger')


def test_menu_narrow_programming_guard_wrap_and_mouse_share_bounds():
    pygame.font.init()
    canvas = pygame.Surface((320, 270)); font = pygame.font.Font(None, 17)
    menu = Menu('Unsaved code', ('Save and continue', 'Discard', 'Cancel'),
                ('The current script contains unsaved changes. Choose what happens before replacing the buffer.',))
    menu.draw(canvas, font)
    available = canvas.get_width()-menu.padding*2-5
    assert all(font.size(line)[0] <= available for line in menu._wrapped_lines)
    assert menu.option_y+menu._row_height <= canvas.get_height()
    assert menu.handle(click((canvas.get_width()-menu.padding-1, menu.option_y+3))) == 'Save and continue'
    assert menu.handle(click((canvas.get_width()-menu.padding, menu.option_y+3))) is None


def test_clear_target_default_preserves_common_legacy_x_custom_binding():
    changed = Keymap({'evade': ('x',)})
    assert changed.action(key(pygame.K_BACKSPACE)) == 'clear_target'
    assert changed.action(key(pygame.K_x)) == 'evade'
    assert changed.action(key(pygame.K_BACKSPACE), 'editor') == 'backspace'
    assert dict(normalize_bindings({'evade': ['x']})) == {'evade': ('x',)}


def test_remapped_mouse_target_hint_does_not_invent_shift_mouse_binding():
    from scriptfall.ui.bindings import controls_lines
    lines = controls_lines(Keymap({'target_next': ('mouse 3',)}))
    target_hint = next(line for line in lines if 'next target' in line)
    assert target_hint == 'Mouse 3 next target | Z previous'


def test_world_details_default_is_contextual_remappable_and_repairs_only_conflicts():
    assert KEYMAP.action(key(pygame.K_m)) == 'world_info'
    assert KEYMAP.action(key(pygame.K_m), 'organization') == 'direction'
    assert KEYMAP.action(key(pygame.K_m), 'editor') is None
    assert ACTION_REGISTRY['world_info'].remappable
    assert ACTION_REGISTRY['world_info'].category == 'Panels / World'
    changed = Keymap({'world_info': ('y',), 'evade': ('m',)})
    assert changed.action(key(pygame.K_y)) == 'world_info'
    assert changed.action(key(pygame.K_m)) == 'evade'
    with pytest.warns(RuntimeWarning, match='Controls repaired'):
        migrated = dict(normalize_bindings({'evade': ['m'], 'interact': ['x']}))
    assert migrated == {'interact': ('x',)}
    assert KEYMAP.action(key(pygame.K_TAB, pygame.KMOD_SHIFT), 'world_info') == 'focus_previous'
