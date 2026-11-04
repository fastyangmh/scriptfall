"""F21 registry, focus, UI and isolated settings acceptance."""
from dataclasses import replace
import json
import subprocess
import sys
import pygame
import pytest
from scriptfall.ui.bindings import ACTION_REGISTRY, DEFAULT_BINDINGS, KEYMAP, Keymap, GameKeys
from scriptfall.ui.controls import ControlsPanel
from scriptfall.persistence.mappers import Preferences
from tests.support.controls import key, tap, host


@pytest.fixture(autouse=True)
def defaults():
    KEYMAP.configure()
    yield
    KEYMAP.configure()


def test_registry_complete_stable_and_device_valid():
    assert set(ACTION_REGISTRY) == set(DEFAULT_BINDINGS)
    assert len(ACTION_REGISTRY) == len(set(ACTION_REGISTRY))
    for action, entry in ACTION_REGISTRY.items():
        assert entry.id == action and entry.default == DEFAULT_BINDINGS[action]
        assert entry.context in ('gameplay', 'programming', 'menu')
        assert entry.devices and entry.category and entry.name
        assert KEYMAP.keys(action)
    assert sum(a.startswith('skill_slot_') for a in ACTION_REGISTRY) == 4


def test_context_overlap_and_hard_conflict():
    assert KEYMAP.action(key(pygame.K_c)) == 'evade'
    assert KEYMAP.action(key(pygame.K_c), 'inventory') == 'compare'
    with pytest.raises(ValueError): KEYMAP.rebind('evade', ('q',))
    assert KEYMAP.label('evade') == 'C'


@pytest.mark.parametrize('action', DEFAULT_BINDINGS)
def test_all_defaults_route_one_intention(action):
    for code in KEYMAP.keys(action):
        assert KEYMAP.action(key(code)) == action


@pytest.mark.parametrize('context', ['text_entry', 'modal'])
@pytest.mark.parametrize('code', [pygame.K_w, pygame.K_a, pygame.K_s, pygame.K_d,
    pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4, pygame.K_c, pygame.K_q,
    pygame.K_g, pygame.K_h, pygame.K_e])
def test_isolated_contexts(context, code):
    assert KEYMAP.action(key(code), context) is None


@pytest.mark.parametrize('action', ['move_up', 'inventory', 'back', 'run_script'])
def test_unsupported_mouse_and_fixed_controls(action):
    with pytest.raises(ValueError): KEYMAP.rebind(action, ('mouse 2',))


@pytest.mark.parametrize('binding', [('mouse 1',), ('mouse 4',), ('return',), ('escape',), ('left shift',), ('ctrl+x',)])
def test_reserved_or_unsupported_inputs(binding):
    with pytest.raises(ValueError): KEYMAP.rebind('evade', binding)


def test_mouse_edge_and_pointer_independence():
    changed = Keymap({'evade': ('mouse 3',)})
    down = pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=3, pos=(30, 40))
    assert changed.action(down) == 'evade'
    assert changed.action(down, 'inventory') is None
    assert changed.action(pygame.event.Event(pygame.MOUSEMOTION, pos=(30, 40))) is None
    keys = GameKeys(changed)
    assert keys.press(down)
    assert not keys.press(down)
    keys.release(pygame.event.Event(pygame.MOUSEBUTTONUP, button=3, pos=(30, 40)))
    assert keys.press(down)
    assert keys.movement().dx == keys.movement().dy == 0


def select(panel, action): panel.selected = panel.actions.index(action)


def test_ui_capture_cancel_conflict_confirm_and_resets():
    panel = ControlsPanel(); prefs = Preferences(master_volume=.3, auto_loot=True)
    select(panel, 'evade')
    panel.handle(key(pygame.K_RETURN), prefs)
    panel.handle(key(pygame.K_q), prefs)
    assert panel.mode == 'capture' and 'Conflict' in panel.message
    _, prefs = panel.handle(key(pygame.K_x), prefs)
    assert panel.proposed == ('x',) and not prefs.control_bindings
    panel.handle(key(pygame.K_ESCAPE), prefs)
    assert KEYMAP.label('evade') == 'C'
    panel.handle(key(pygame.K_RETURN), prefs)
    panel.handle(key(pygame.K_x), prefs)
    _, prefs = panel.handle(key(pygame.K_RETURN), prefs)
    assert KEYMAP.label('evade') == 'X' and prefs.control_bindings
    panel.handle(key(pygame.K_DELETE), prefs)
    assert KEYMAP.label('evade') == 'X'
    _, prefs = panel.handle(key(pygame.K_RETURN), prefs)
    assert KEYMAP.label('evade') == 'C' and not prefs.control_bindings
    KEYMAP.configure({'evade': ['x']}); prefs = replace(prefs, control_bindings={'evade': ['x']})
    panel.handle(key(pygame.K_r), prefs)
    panel.handle(key(pygame.K_ESCAPE), prefs)
    assert prefs.control_bindings
    panel.handle(key(pygame.K_r), prefs)
    _, prefs = panel.handle(key(pygame.K_RETURN), prefs)
    assert not prefs.control_bindings and KEYMAP.label('evade') == 'C'
    assert prefs.master_volume == .3 and prefs.auto_loot


def test_ui_mouse_proposal_modifiers_navigation_and_fixed_rows():
    panel = ControlsPanel(); prefs = Preferences()
    panel.handle(key(pygame.K_DOWN), prefs); assert panel.selected == 1
    panel.handle(pygame.event.Event(pygame.MOUSEWHEEL, y=-1), prefs); assert panel.selected == 2
    select(panel, 'evade'); panel.handle(key(pygame.K_RETURN), prefs)
    panel.handle(key(pygame.K_x, pygame.KMOD_CTRL), prefs)
    assert panel.mode == 'capture' and 'unmodified' in panel.message
    panel.handle(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=2, pos=(0, 0)), prefs)
    assert panel.proposed == ('mouse 2',)
    _, prefs = panel.handle(key(pygame.K_RETURN), prefs)
    assert KEYMAP.label('evade') == 'Mouse 2'
    select(panel, 'back'); panel.handle(key(pygame.K_RETURN), prefs)
    assert panel.mode == 'list' and 'Fixed' in panel.message


@pytest.mark.parametrize('stored', [None, (), {}, {'removed': ['x']}, {'evade': []},
    {'evade': ['bad key']}, {'evade': ['q']}, {'evade': ['mouse 1']}, 'broken',
    {'back': ['x']}])
def test_settings_repair_keeps_unrelated_fields(stored):
    import warnings
    with warnings.catch_warnings(record=True):
        prefs = Preferences(control_bindings=stored, master_volume=.2, loot_show_rare=False)
    assert prefs.control_bindings == ()
    assert prefs.master_volume == .2 and not prefs.loot_show_rare


def test_settings_database_roundtrip_and_fresh_process(tmp_path):
    from scriptfall.persistence.database import Database
    from scriptfall.persistence.repositories import SaveRepository
    path = tmp_path/'controls.db'; database = Database(path)
    repo = SaveRepository(database)
    prefs = Preferences(control_bindings={'evade': ['x'], 'use_health_potion': ['mouse 3']},
                        auto_loot=True, master_volume=.2)
    repo.save_preferences(prefs)
    assert repo.preferences() == prefs
    code = '''import json, sys
from scriptfall.persistence.database import Database
from scriptfall.persistence.repositories import SaveRepository
from scriptfall.ui.bindings import Keymap
p = SaveRepository(Database(sys.argv[1])).preferences()
k = Keymap(dict(p.control_bindings))
print(json.dumps([k.label('evade'), k.label('use_health_potion'), p.auto_loot, p.master_volume]))
'''
    result = subprocess.check_output([sys.executable, '-c', code, str(path)], text=True)
    assert json.loads(result) == ['X', 'Mouse 3', True, .2]
    repo.save_preferences(replace(prefs, control_bindings=()))
    assert repo.preferences().control_bindings == ()


@pytest.mark.parametrize('panel_key', [pygame.K_i, pygame.K_b, pygame.K_F3, pygame.K_ESCAPE])
def test_host_modal_blocks_programming_window_shortcuts(monkeypatch, tmp_path, panel_key):
    from scriptfall.game.simulation import Simulation
    game = Simulation(start='town'); shells = []
    def inspect(shell):
        shells.append(shell)
        assert not shell.visible
        assert not shell.ui.simulation_paused
        return []
    host(monkeypatch, tmp_path, game, [tap(panel_key), tap(pygame.K_F4), tap(pygame.K_F7), inspect])
    assert shells


def test_host_rebound_mouse_potion_same_command_and_no_repeat(monkeypatch, tmp_path):
    from scriptfall.game.simulation import Simulation
    game = Simulation(start='town'); game.player.hp = 1; game.consumables.quantities['health_potion'] = 2
    def configure(shell):
        KEYMAP.configure({'use_health_potion': ['mouse 3']})
        event = pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=3, pos=(100, 100))
        return [event, event]
    frames = host(monkeypatch, tmp_path, game, [configure, []])
    assert game.consumables.quantities['health_potion'] == 1
    assert sum(e.type == 'consumable_used' for e in frames[-1].events) == 1


def test_settings_controls_draw_and_no_gameplay(monkeypatch, tmp_path):
    from scriptfall.ui.settings import SettingsPanel, SETTINGS_ROWS
    pygame.font.init()
    panel = SettingsPanel(); panel.open = True
    prefs = Preferences()
    panel.selected = next(i for i, row in enumerate(SETTINGS_ROWS) if row[0] == 'controls')
    panel.draw(pygame.Surface((480, 270)), pygame.font.Font(None, 14), prefs)
    consumed, prefs = panel.handle(key(pygame.K_RETURN), prefs)
    assert consumed and panel.controls_open
    panel.draw(pygame.Surface((480, 270)), pygame.font.Font(None, 14), prefs)
    panel.handle(key(pygame.K_ESCAPE), prefs); assert panel.open and not panel.controls_open
    panel.handle(key(pygame.K_ESCAPE), prefs); assert not panel.open


def test_programming_context_preserves_shortcuts_and_excludes_gameplay():
    assert KEYMAP.action(key(pygame.K_F5), 'programming') == 'run_script'
    assert KEYMAP.action(key(pygame.K_q), 'programming') is None


def test_reset_one_rejects_default_taken_by_another_custom_binding():
    changed = Keymap({'evade': ('x',), 'pickup': ('c',)})
    with pytest.raises(ValueError, match='conflicts with'):
        changed.rebind('evade', DEFAULT_BINDINGS['evade'])
    assert changed.label('evade') == 'X'


def test_generated_reference_uses_registry_including_fixed_and_summoner():
    from tools.controls_docs import markdown
    text = markdown()
    for entry in ACTION_REGISTRY.values():
        assert f'| {entry.name} |' in text
    KEYMAP.configure({'evade': ['x']})
    assert markdown() == text


@pytest.mark.parametrize('class_id', ['summoner', 'warrior'])
def test_host_class_orders_are_domain_owned(monkeypatch, tmp_path, class_id):
    from scriptfall.game.simulation import Simulation
    from scriptfall.game.commands import FocusMinions, RegroupMinions
    game = Simulation(class_id, start='town')
    submitted = []; submit = game.commands.submit
    def record(command):
        submitted.append(command); return submit(command)
    monkeypatch.setattr(game.commands, 'submit', record)
    host(monkeypatch, tmp_path, game, [tap(pygame.K_g), tap(pygame.K_h), []])
    assert sum(isinstance(c, FocusMinions) for c in submitted) == 1
    assert sum(isinstance(c, RegroupMinions) for c in submitted) == 1
