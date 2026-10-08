"""Named action, modal, edge and real-host input regressions."""
import pygame
import pytest
from scriptfall.game.simulation import Simulation
from scriptfall.game.town import NPCS
from scriptfall.game.commands import CastSkill
from scriptfall.ui.bindings import KEYMAP, Keymap, GameKeys, controls_lines
from scriptfall.ui.input import interaction_prompt, skill_slot
from scriptfall.ui.services import TownServicePanel
from scriptfall.ui.items import ItemPanel


def key(value, mod=0, repeat=False):
    return pygame.event.Event(pygame.KEYDOWN, key=value, mod=mod, repeat=repeat)


def tap(value):
    return [key(value), pygame.event.Event(pygame.KEYUP, key=value)]


def test_build_smoke_learns_equips_upgrades_and_reloads_with_current_controls(tmp_path, monkeypatch):
    """Exercise the real host/tool flow with dummy SDL; no native acceptance claim."""
    import json
    import sys
    from tools import native_build_smoke

    monkeypatch.setenv('SDL_VIDEODRIVER', 'dummy')
    monkeypatch.setenv('SDL_AUDIODRIVER', 'dummy')
    # Bypass only the tool's native-driver requirement for this source regression.
    monkeypatch.setattr(pygame.display, 'get_driver', lambda: 'cocoa')
    data, output = tmp_path / 'data', tmp_path / 'result.json'
    monkeypatch.setattr(sys, 'argv', ['native_build_smoke', '--data', str(data), '--output', str(output)])
    original_open = native_build_smoke.Application.__dict__['open']
    native_build_smoke.main()
    assert native_build_smoke.Application.__dict__['open'] is original_open
    receipt = json.loads(output.read_text())
    assert receipt['frames'] == 30 and receipt['rank'] == 2
    assert receipt['slots'][3] == 'burning_soul' and receipt['points'] == 0
    assert all(receipt[check] for check in ('manual_learning', 'manual_equip', 'python_upgrade', 'persistence'))


@pytest.mark.parametrize('action,binding', [
    ('move_up', 'up'), ('move_left', 'left'), ('move_down', 'down'), ('move_right', 'right'),
    ('skill_slot_1', '1'), ('skill_slot_2', '2'), ('skill_slot_3', '3'), ('skill_slot_4', '4'),
    ('use_health_potion', 'q'), ('interact', 'e'), ('pickup', 'f'), ('inventory', 'i'),
    ('build_panel', 'b'), ('programming_window', 'f4'), ('back', 'escape')])
def test_defaults_and_named_resolution(action, binding):
    assert KEYMAP.bindings[action][0] == binding
    assert KEYMAP.action(key(KEYMAP.key(action))) == action


@pytest.mark.parametrize('overrides', [
    {'interact': ('q',)}, {'unknown': ('x',)}, {'interact': ()},
    {'interact': ('invalid key',)}, {'interact': ('unknown key',)},
    {'interact': ('x', 'x')}])
def test_invalid_internal_bindings_rejected(overrides):
    with pytest.raises(ValueError):
        Keymap(overrides)


def test_help_and_context_prompt_follow_internal_binding():
    game = Simulation(start='town')
    game.player.x, game.player.y = NPCS['town:merchant'].position
    changed = Keymap({'interact': ('x',), 'use_health_potion': ('y',)})
    assert interaction_prompt(game.snapshot(), changed).startswith('[X]')
    assert any('Y Potion' in line for line in controls_lines(changed))
    assert Keymap().label('interact') == 'E'  # fresh defaults, no global mutation
    game.player.x += 100
    assert not interaction_prompt(game.snapshot(), changed)
    game.player.hp = 0
    assert not interaction_prompt(game.snapshot(), changed)


def test_one_press_one_action_held_movement_and_navigation_repeat():
    state = GameKeys()
    for value in (pygame.K_q, pygame.K_e, pygame.K_1, pygame.K_i, pygame.K_RETURN, pygame.K_d):
        assert state.press(key(value), movement_enabled=False)
        assert not state.press(key(value), movement_enabled=False)
        assert not state.press(key(value, repeat=True), movement_enabled=False)
        state.release(pygame.event.Event(pygame.KEYUP, key=value))
        assert state.press(key(value), movement_enabled=False)
        state.clear()
    assert state.press(key(pygame.K_UP))
    assert not state.press(key(pygame.K_UP, repeat=True))
    assert state.movement().dy == -1
    state.clear()  # focus/modal transition
    assert state.movement().dy == 0
    assert not state.press(key(pygame.K_UP, repeat=True))
    assert state.movement().dy == 0
    assert state.press(key(pygame.K_DOWN), movement_enabled=False)
    assert state.press(key(pygame.K_DOWN, repeat=True), movement_enabled=False)


@pytest.mark.parametrize('modifier', [pygame.KMOD_CTRL, pygame.KMOD_GUI, pygame.KMOD_ALT])
def test_system_shortcuts_do_not_become_game_actions(modifier):
    assert KEYMAP.action(key(pygame.K_s, modifier)) is None
    assert KEYMAP.action(key(pygame.K_q, modifier)) is None
    state = GameKeys(); state.press(key(pygame.K_w, modifier))
    assert state.movement().dy == 0


def test_four_slots_and_passive_command_guard():
    from scriptfall.game.progression import Progression
    from scriptfall.game.commands import LearnSkill, EquipSkill
    game = Simulation(start='town', progression=Progression(20, 0))
    for slot, skill in enumerate(('slash', 'whirlwind', 'charge', 'war_cry')):
        if skill not in game.skills.ranks:
            game.commands.submit(LearnSkill(skill)); game.tick()
        game.commands.submit(EquipSkill(skill, slot)); game.tick()
        assert isinstance(skill_slot(game.snapshot(), slot), CastSkill)
    game.commands.submit(LearnSkill('iron_skin')); game.tick()
    game.commands.submit(EquipSkill('iron_skin', 2)); game.tick()
    assert skill_slot(game.snapshot(), 2) is None
    assert skill_slot(game.snapshot(), 4) is None


def test_inventory_modal_blocks_combat_and_escape_closes():
    game = Simulation(start='town'); panel = ItemPanel(open=True)
    for value in (pygame.K_q, pygame.K_e, pygame.K_1, pygame.K_SPACE):
        assert panel.handle(key(value), game.snapshot(), game.commands.submit)
    assert not game.commands.pending()
    panel.handle(key(pygame.K_ESCAPE), game.snapshot(), game.commands.submit)
    assert not panel.open


@pytest.mark.parametrize('service', ['merchant', 'forge'])
def test_service_escape_cancels_confirmation_before_closing(service):
    game = Simulation(start='town'); panel = TownServicePanel(service=service)
    if service == 'merchant':
        panel.confirmation = object()
    else:
        panel.forge.bulk.confirmation = object()
    panel.handle(key(pygame.K_ESCAPE), game.snapshot(), game.commands.submit)
    assert panel.open
    panel.handle(key(pygame.K_ESCAPE), game.snapshot(), game.commands.submit)
    assert not panel.open


def host(monkeypatch, tmp_path, game, schedule):
    """Actual event loop and domain ticks, with a deterministic SDL event source."""
    from scriptfall.ui import app
    monkeypatch.setenv('SDL_VIDEODRIVER', 'dummy')
    monkeypatch.setattr(app, 'Simulation', lambda *a, **kw: game)
    shells = []; frames = []; batch = iter(schedule)
    original = app.ProgrammingWindow
    def shell(*a, **kw):
        result = original(*a, **kw); result.focused_id = result.main.id
        shells.append(result); return result
    monkeypatch.setattr(app, 'ProgrammingWindow', shell)
    def events():
        entry = next(batch, [])
        return entry(shells[0]) if callable(entry) else entry
    monkeypatch.setattr(pygame.event, 'get', events)
    class Clock:
        def tick(self, fps): return 100
    monkeypatch.setattr(pygame.time, 'Clock', Clock)
    monkeypatch.setattr(pygame.display, 'flip', lambda: frames.append(game.snapshot()))
    monkeypatch.setattr('sys.argv', ['scriptfall', '--training', '--no-audio', '--script', str(tmp_path/'test.py'), '--frames', str(len(schedule))])
    app.main()
    return frames


def test_host_render_reuses_post_command_state_without_retaining_it_between_frames(monkeypatch, tmp_path):
    from random import Random
    from scriptfall.game.commands import EquipItem
    from scriptfall.game.items.generation import generate_item
    from scriptfall.game.items.models import Rarity
    from scriptfall.ui import app

    game = Simulation('mage', start='town')
    item = generate_item('oak_staff', Rarity.RARE, 1, Random(7))
    game.items.inventory.add(item)
    snapshots, rendered, renderers = [], [], []
    original_snapshot, original_draw = game.snapshot, app.draw
    original_game_draw, original_workspace_draw = app.GameScreen.draw, app.CharacterWorkspace.draw
    def snapshot():
        state = original_snapshot()
        snapshots.append(state)
        return state
    def draw(*args, state=None, **kwargs):
        assert state is snapshots[-1]
        calls = len(snapshots)
        original_draw(*args, state=state, **kwargs)
        assert len(snapshots) == calls
        rendered.append(state)
        renderers.append('legacy')
    def native_draw(name, original, screen, state, *args, **kwargs):
        assert state is snapshots[-1]
        calls = len(snapshots)
        result = original(screen, state, *args, **kwargs)
        assert len(snapshots) == calls
        rendered.append(state)
        renderers.append(name)
        return result
    monkeypatch.setattr(game, 'snapshot', snapshot)
    monkeypatch.setattr(app, 'draw', draw)
    monkeypatch.setattr(app.GameScreen, 'draw', lambda *a, **kw: native_draw('game', original_game_draw, *a, **kw))
    monkeypatch.setattr(app.CharacterWorkspace, 'draw', lambda *a, **kw: native_draw('workspace', original_workspace_draw, *a, **kw))
    def equip(shell):
        game.commands.submit(EquipItem(item.id))
        return []
    frames = host(monkeypatch, tmp_path, game, [[], tap(pygame.K_b), equip, [], tap(pygame.K_b)])
    assert len(rendered) == len(frames) == 5
    assert renderers == ['game', 'workspace', 'workspace', 'workspace', 'game']
    assert all(a is not b for a, b in zip(rendered, rendered[1:]))
    assert not any(v.item for v in rendered[1].equipment)
    assert any(v.item and v.item.id == item.id for v in rendered[2].equipment)
    assert rendered[1].tick == rendered[2].tick == rendered[3].tick
    assert rendered[4].tick > rendered[3].tick


def test_host_potion_and_interact_single_activation(monkeypatch, tmp_path):
    game = Simulation(start='town'); game.player.x, game.player.y = NPCS['town:merchant'].position
    game.player.hp = 1; game.consumables.quantities['health_potion'] = 3
    frames = host(monkeypatch, tmp_path, game, [
        [key(pygame.K_q), key(pygame.K_q), key(pygame.K_q, repeat=True)],
        [key(pygame.K_e), key(pygame.K_e), key(pygame.K_e, repeat=True)], []])
    assert game.consumables.quantities['health_potion'] == 2
    assert sum(e.type == 'consumable_used' for e in frames[-1].events) == 1
    assert sum(e.type == 'service_opened' for e in frames[-1].events) == 1


def test_host_panel_switching_and_escape_hierarchy(monkeypatch, tmp_path):
    game = Simulation(start='town')
    captured = []; build_panels = []
    from scriptfall.ui import app
    item = app.ItemPanel; build = app.BuildPanel
    def items(*a, **kw):
        panel = item(*a, **kw); captured.append(panel); return panel
    def builds(*a, **kw):
        panel = build(*a, **kw); build_panels.append(panel); return panel
    monkeypatch.setattr(app, 'ItemPanel', items); monkeypatch.setattr(app, 'BuildPanel', builds)
    status = []
    def observe(shell):
        status.append((captured[0].open, build_panels[0].open)); return []
    frames = host(monkeypatch, tmp_path, game, [
        tap(pygame.K_i), observe, tap(pygame.K_b), observe, tap(pygame.K_i), observe,
        tap(pygame.K_ESCAPE), observe, tap(pygame.K_ESCAPE), [], tap(pygame.K_ESCAPE), []])
    assert status == [(True, False), (False, True), (True, False), (False, False)]
    assert frames[8].tick == frames[9].tick  # normal gameplay Escape pauses
    assert frames[11].tick > frames[9].tick  # next Escape resumes


def test_host_editor_consumes_combat_and_typing_with_no_stale_movement(monkeypatch, tmp_path):
    game = Simulation(start='town'); game.player.hp = 1; game.consumables.quantities['health_potion'] = 2
    initial = game.player.view().position
    def editor_events(shell):
        return [pygame.event.Event(pygame.KEYDOWN, key=v, mod=0, window=shell.window)
                for v in (pygame.K_w, pygame.K_1, pygame.K_q, pygame.K_e)] + [
                pygame.event.Event(pygame.TEXTINPUT, text='wasd1234qe', window=shell.window)]
    def focus_game(shell):
        assert shell.ui.editor.text.endswith('wasd1234qe')
        return [pygame.event.Event(pygame.WINDOWFOCUSGAINED, window=shell.main)]
    frames = host(monkeypatch, tmp_path, game, [tap(pygame.K_F4), editor_events, focus_game, tap(pygame.K_UP), []])
    assert all(f.player.position == initial for f in frames[:3])
    # A tap released within the same event batch has no held movement.
    assert game.consumables.quantities['health_potion'] == 2
    assert not any(e.type in ('skill_cast', 'service_opened', 'consumable_used') for e in game.events.views())


def test_reopening_service_requires_a_fresh_preview():
    game = Simulation(start='town'); panel = TownServicePanel(service='merchant')
    panel.confirmation = object(); panel.forge.confirmation = object()
    from scriptfall.ui.enhance import EnhancementPanel
    panel.enhancement = EnhancementPanel(confirmation=object())
    panel.close()
    assert panel.confirmation is panel.forge.confirmation is panel.enhancement.confirmation is None
    panel.service = 'merchant'
    panel.handle(key(pygame.K_RETURN), game.snapshot(), game.commands.submit)
    assert panel.confirmation and not game.commands.pending()


def test_host_four_active_slots_use_authoritative_casts(monkeypatch, tmp_path):
    from scriptfall.game.progression import Progression
    from scriptfall.game.commands import LearnSkill, EquipSkill
    game = Simulation(start='town', progression=Progression(20, 0))
    game.player.x, game.player.y = NPCS['town:dummy'].position
    expected = ('slash', 'whirlwind', 'war_cry', 'bulwark')
    for slot, skill in enumerate(expected):
        if skill not in game.skills.ranks:
            game.commands.submit(LearnSkill(skill)); game.tick()
        game.commands.submit(EquipSkill(skill, slot)); game.tick()
    frames = host(monkeypatch, tmp_path, game, [tap(v) for v in (pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4)] + [[]])
    casts = [e.data['skill_id'] for e in frames[-1].events if e.type == 'skill_cast']
    assert casts == list(expected)


def test_host_held_movement_clears_on_focus_loss(monkeypatch, tmp_path):
    game = Simulation(start='town'); initial = game.player.view().position
    def lose(shell):
        return [pygame.event.Event(pygame.WINDOWFOCUSLOST, window=shell.main)]
    def regain(shell):
        return [pygame.event.Event(pygame.WINDOWFOCUSGAINED, window=shell.main)]
    frames = host(monkeypatch, tmp_path, game, [[key(pygame.K_UP)], [], lose, regain,
        [key(pygame.K_UP, repeat=True)], [pygame.event.Event(pygame.KEYUP, key=pygame.K_UP)],
        [key(pygame.K_RIGHT)], []])
    assert frames[0].player.position[1] < initial[1]
    assert frames[1].player.position[1] < frames[0].player.position[1]
    assert all(f.player.position == frames[1].player.position for f in frames[2:6])
    assert frames[-1].player.position[0] > frames[5].player.position[0]


def test_embedded_fallback_typing_and_back_are_isolated(monkeypatch, tmp_path):
    from scriptfall.ui import app
    original = app.ProgrammingWindow
    def fallback(*a, **kw):
        shell = original(*a, **kw)
        shell.fallback = True; shell.ui.detached = False
        return shell
    monkeypatch.setattr(app, 'ProgrammingWindow', fallback)
    game = Simulation(start='town'); game.player.hp = 1; game.consumables.quantities['health_potion'] = 2
    frames = host(monkeypatch, tmp_path, game, [tap(pygame.K_F4),
        [key(pygame.K_q), key(pygame.K_1), key(pygame.K_e), pygame.event.Event(pygame.TEXTINPUT, text='qe1234wasd')],
        tap(pygame.K_ESCAPE), []])
    assert game.consumables.quantities['health_potion'] == 2
    assert not any(e.type in ('consumable_used', 'service_opened', 'skill_cast') for e in frames[-1].events)
    assert frames[-1].tick > frames[2].tick  # editor Esc hides, does not pause


def test_controls_reference_matches_defaults_and_fits_menu():
    from tools.controls_docs import markdown
    from pathlib import Path
    from scriptfall.ui.release import Menu
    assert Path('docs/controls/CONTROLS.md').read_text() == markdown()
    assert Path('src/scriptfall/resources/CONTROLS.md').read_text() == markdown()
    assert Menu('Controls', ('Back',), controls_lines()).option_y + 20 <= 270


def test_backend_repeat_without_flag_is_blocked_until_release():
    state = GameKeys()
    state.observe(key(pygame.K_q))  # held in the other window
    state.clear()
    assert not state.press(key(pygame.K_q))  # backend repeat without a repeat flag
    state.release(pygame.event.Event(pygame.KEYUP, key=pygame.K_q))
    assert state.press(key(pygame.K_q))


def test_focus_transition_preserves_script_navigation(monkeypatch, tmp_path):
    from scriptfall.game.commands import MoveTo
    game = Simulation(start='town'); game.commands.submit(MoveTo(game.player.x + 50, game.player.y))
    def lose(shell):
        return [pygame.event.Event(pygame.WINDOWFOCUSLOST, window=shell.main)]
    frames = host(monkeypatch, tmp_path, game, [[], lose, [], []])
    assert frames[-1].player.position[0] > frames[0].player.position[0]


def test_save_shortcut_works_with_game_inventory_open(monkeypatch, tmp_path):
    game = Simulation(start='town')
    host(monkeypatch, tmp_path, game, [tap(pygame.K_i), [key(pygame.K_s, pygame.KMOD_GUI)], []])
    assert '[Save] Training room is not persistent' in game.logs


def test_enhance_back_click_cannot_confirm_transaction():
    from random import Random
    from scriptfall.game.items.generation import generate_item
    from scriptfall.game.items.models import Rarity
    game = Simulation(start='town'); game.player.x, game.player.y = NPCS['town:blacksmith'].position
    game.economy.wallet.gain(1000); game.crafting.balances['scrap'] = 30
    game.items.inventory.add(generate_item('iron_helmet', Rarity.COMMON, 1, Random(1)))
    panel = TownServicePanel(service='forge', enhancing=True)
    panel.handle(key(pygame.K_RETURN), game.snapshot(), game.commands.submit)
    assert panel.enhancement.confirmation
    back_click = pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(350, 246))
    panel.handle(back_click, game.snapshot(), game.commands.submit)
    assert panel.open and panel.enhancement.confirmation is None
    assert not game.commands.pending()
    panel.handle(back_click, game.snapshot(), game.commands.submit)
    assert not panel.open



def test_fresh_movement_press_in_focus_gain_batch_is_not_lost(monkeypatch, tmp_path):
    game = Simulation(start='town'); initial = game.player.view().position
    class QueuedKeys:
        def __getitem__(self, value): return value == pygame.K_UP
    # SDL state already includes later events returned in the same batch.
    monkeypatch.setattr(pygame.key, 'get_pressed', QueuedKeys)
    def focus_and_press(shell):
        return [pygame.event.Event(pygame.WINDOWFOCUSGAINED, window=shell.main), key(pygame.K_UP)]
    frames = host(monkeypatch, tmp_path, game, [[], focus_and_press, []])
    assert frames[-1].player.position[1] < initial[1]


@pytest.mark.parametrize('exit_event', ['quit', 'close', 'title'])
def test_host_dirty_exit_cancel_blocks_other_window(monkeypatch, tmp_path, exit_event):
    game = Simulation()
    shells = []
    buffer = 'def update():\n    pass\n'
    def dirty(shell):
        shells.append(shell)
        shell.ui.editor.insert(buffer)
        if exit_event == 'title':
            return tap(pygame.K_ESCAPE) + [key(pygame.K_DOWN) for _ in range(7)] + tap(pygame.K_RETURN)
        return [pygame.event.Event(pygame.QUIT)] if exit_event == 'quit' else [pygame.event.Event(pygame.WINDOWCLOSE, window=shell.main)]
    def blocked(shell):
        return [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_q, mod=0, window=shell.window)] if shell.window else [key(pygame.K_q)]
    frames = host(monkeypatch, tmp_path, game, [dirty, blocked, tap(pygame.K_ESCAPE), []])
    assert len(frames) == 4
    assert frames[0].tick == frames[1].tick
    assert not any(e.type == 'consumable_used' for e in frames[-1].events)
    assert shells[0].ui.editor.dirty and shells[0].ui.editor.text.startswith(buffer)


def test_host_dirty_exit_save_typed_and_pasted_code(monkeypatch, tmp_path):
    game = Simulation()
    retained = []
    def type_code(shell):
        retained.append(shell.ui.editor)
        shell.ui.editor.handle(pygame.event.Event(pygame.TEXTINPUT, text='def update():'))
        shell.ui.editor.handle(key(pygame.K_RETURN))
        monkeypatch.setattr(pygame.scrap, 'get_text', lambda: '    pass\n# pasted\n')
        shell.ui.editor.handle(key(pygame.K_v, pygame.KMOD_CTRL))
        return [pygame.event.Event(pygame.WINDOWCLOSE, window=shell.main)]
    frames = host(monkeypatch, tmp_path, game, [type_code, tap(pygame.K_RETURN), []])
    assert len(frames) == 2
    assert not retained[0].dirty
    assert retained[0].path.read_text() == retained[0].text
    assert '# pasted\n' in retained[0].text


def test_host_pointer_single_target_uses_screen_conversion(monkeypatch, tmp_path):
    game = Simulation('ranger')
    game.enemies[0].x, game.enemies[0].y = 75, 105
    game.enemies[1].x, game.enemies[1].y = 100, 105
    # World (100,105) is inside the scene at (16,16) with a 2.6x sprite scale.
    monkeypatch.setattr(pygame.mouse, 'get_pos', lambda: (276, 289))
    frames = host(monkeypatch, tmp_path, game, [[key(pygame.K_1, pygame.KMOD_SHIFT), pygame.event.Event(pygame.KEYUP, key=pygame.K_1)], []])
    hits = [e for e in frames[-1].events if e.type == 'enemy_damaged']
    assert hits and hits[0].target_id == game.enemies[1].id


def test_host_exit_save_failure_keeps_window_and_buffer(monkeypatch, tmp_path):
    game = Simulation(); editors = []
    def request(shell):
        editors.append(shell.ui.editor)
        shell.ui.editor.insert('print(1)\nprint(2)\n')
        def fail(): raise OSError('injected script save failure')
        monkeypatch.setattr(shell.ui.editor, 'save', fail)
        return [pygame.event.Event(pygame.QUIT)]
    frames = host(monkeypatch, tmp_path, game, [request, tap(pygame.K_RETURN), tap(pygame.K_ESCAPE), []])
    assert len(frames) == 4 and frames[0].tick == frames[1].tick
    assert editors[0].dirty and editors[0].text.startswith('print(1)\nprint(2)\n')


def test_host_preset_name_entry_owns_unicode_and_panel_shortcuts(monkeypatch, tmp_path):
    from scriptfall.game.progression import Progression
    game = Simulation(start='town', progression=Progression(20))
    before = game.player.view().position
    def type_name(shell):
        return [key(pygame.K_b), key(pygame.K_i), key(pygame.K_q), key(pygame.K_1),
                pygame.event.Event(pygame.TEXTINPUT, text='防禦 build', window=shell.main)]
    def verify(shell):
        assert game.presets.records[0].name == '防禦 build'
        return []
    host(monkeypatch, tmp_path, game, [tap(pygame.K_b), tap(pygame.K_RIGHTBRACKET), tap(pygame.K_RIGHTBRACKET),
         tap(pygame.K_n), type_name, tap(pygame.K_RETURN), verify, tap(pygame.K_ESCAPE),
         tap(pygame.K_F4), []])
    assert game.player.view().position == before
    assert not any(e.type in ('skill_cast', 'consumable_used') for e in game.events.views())
