"""Observed UI failures through real controllers, snapshots and host dispatch."""
from dataclasses import replace
from random import Random

import pygame
import pytest

from scriptfall.game.classes import CLASSES
from scriptfall.game.commands import EnterDungeon, Move
from scriptfall.game.dungeon.generation import DungeonConfig
from scriptfall.game.items.generation import generate_item
from scriptfall.game.items.models import Rarity
from scriptfall.game.simulation import Simulation
from scriptfall.scripting.runtime import ScriptRuntime
from scriptfall.ui.bindings import KEYMAP, shortcut_key
from scriptfall.ui.builds import BuildPanel
from scriptfall.ui.character_overview import CharacterOverview
from scriptfall.ui.display import DisplayTransform
from scriptfall.ui.editor import CodeEditor
from scriptfall.ui.game_info import info_sections
from scriptfall.ui.game_screen import GameScreen, SKILLS
from scriptfall.ui.hud import slot_status
from scriptfall.ui.presentation import Presentation
from scriptfall.ui.programming import ProgrammingUI
from scriptfall.ui.services import TownServicePanel
from test_controls import host, key, tap


@pytest.fixture(autouse=True)
def display(monkeypatch):
    monkeypatch.setenv('SDL_VIDEODRIVER', 'dummy')
    monkeypatch.setenv('SDL_AUDIODRIVER', 'dummy')
    KEYMAP.configure()
    pygame.init()
    pygame.display.set_mode((1280, 720))
    yield
    KEYMAP.configure()
    pygame.quit()


def screen_point(point, logical, window):
    rect = DisplayTransform(logical, window).rect
    return rect.x + point[0]*rect.width/logical[0], rect.y + point[1]*rect.height/logical[1]


@pytest.mark.parametrize('window', [(640, 360), (1280, 720), (1920, 1080), (1100, 800)])
@pytest.mark.parametrize('storing', [True, False])
def test_stash_search_retains_owner_until_explicit_done(window, storing):
    game = Simulation(start='town')
    item = generate_item('iron_sword', Rarity.RARE, 1, Random(1))
    (game.items.inventory if storing else game.items.stash).add(item)
    state = game.snapshot()
    service = TownServicePanel(service='stash')
    service.stash.storing = storing
    pane = service.stash.panes[0 if storing else 1]
    service.stash.view(state)
    pane = service.stash.panes[0 if storing else 1]
    pane.selected_id = item.id
    commands = []
    transform = DisplayTransform((480, 270), window)
    service.handle(key(pygame.K_SLASH), state, commands.append, transform)
    service.stash.focus, service.stash.action_index = 'actions', 2
    service.stash.draw(pygame.Surface((480, 270)), state, pygame.font.Font(None, 12))
    assert not service.stash.controls()  # No live-looking transfer buttons under text capture.
    for point in ((300 if storing else 100, 10), (40, 250)):
        service.handle(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1,
            pos=screen_point(point, (480, 270), window)), state, commands.append, transform)
    service.handle(key(pygame.K_b), state, commands.append, transform)
    assert service.searching and service.stash.storing == storing and not commands
    service.handle(pygame.event.Event(pygame.TEXTINPUT, text='iron'), state, commands.append, transform)
    assert pane.organization.text == 'iron'
    done = next(c for c in pane.organization.controls() if c.action == 'search')
    service.handle(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1,
        pos=screen_point(done.rect.center, (480, 270), window)), state, commands.append, transform)
    assert not service.searching
    service.handle(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1,
        pos=screen_point((300 if storing else 100, 10), (480, 270), window)), state, commands.append, transform)
    assert service.stash.storing != storing


@pytest.mark.parametrize('action', ['basic_attack', 'evade', 'focus_minions', 'regroup_minions'])
@pytest.mark.parametrize('window,embedded', [((640, 360), False), ((1280, 720), False),
    ((1920, 1080), False), ((1100, 800), False), ((1100, 800), True)])
def test_bound_mouse_combat_respects_world_and_keeps_keyboard_semantics(monkeypatch, tmp_path, action, window, embedded):
    from scriptfall.ui import app
    from scriptfall.scripting.api import PlayerAPI
    monkeypatch.setattr(app, 'game_window_size', lambda scale: window)
    game = Simulation('summoner')
    game.enemies[0].x, game.enemies[0].y = 75, 105
    game.enemies[1].x, game.enemies[1].y = 100, 105
    submitted = []
    original = game.commands.submit
    def submit(command):
        submitted.append(command)
        return original(command)
    monkeypatch.setattr(game.commands, 'submit', submit)
    logical = (640, 520) if embedded else (1280, 720)
    inside = (100, 105) if embedded else (16+100*2.6, 16+105*2.6)
    outside = (400, 100) if embedded else (1000, 150)
    def setup(shell):
        KEYMAP.configure(((action, ('mouse 3',)),))
        if embedded:
            shell.fallback = True
            shell.ui.editor_visible = True
            shell.ui.detached = False
            shell.ui.focused = False
        return []
    def mouse(point):
        pos = screen_point(point, logical, window)
        return [pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=3, pos=pos),
                pygame.event.Event(pygame.MOUSEBUTTONUP, button=3, pos=pos)]
    def reject(shell):
        assert not submitted
        return mouse(inside)[:1] * 2  # Backends may repeat without a repeat flag.
    host(monkeypatch, tmp_path, game, [setup, mouse(outside),
        [pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=3, pos=(-1, -1)),
         pygame.event.Event(pygame.MOUSEBUTTONUP, button=3, pos=(-1, -1))], reject, []])
    commands = []
    api = PlayerAPI(game.snapshot, commands.append)
    if action == 'basic_attack':
        api.attack(game.snapshot().enemies[0])
        expected = replace(commands[-1], pursue=False)
    elif action == 'evade':
        api.evade((1, 0)); expected = commands[-1]
    elif action == 'focus_minions':
        api.focus_minions(game.snapshot().enemies[0]); expected = commands[-1]
    else:
        api.regroup_minions(); expected = commands[-1]
    assert submitted == [expected]


@pytest.mark.parametrize('bindings', [('mouse 3',), ('backspace',), ('space',), ('print screen', 'scroll lock')])
def test_skill_cards_show_entire_active_binding(bindings):
    overrides = [('skill_slot_1', bindings)]
    if 'backspace' in bindings: overrides.append(('clear_target', ('x',)))
    if 'space' in bindings: overrides.append(('basic_attack', ('x',)))
    KEYMAP.configure(tuple(overrides))
    state = Simulation('ranger').snapshot()
    scene = Presentation(audio=False); scene.update(state)
    screen = GameScreen(); screen.draw(state, scene)
    label = KEYMAP.label('skill_slot_1')
    assert any(text == label and SKILLS[0].contains(rect) for text, rect in screen.text_bounds)
    assert any(text == state.skills[0].name and SKILLS[0].contains(rect) for text, rect in screen.text_bounds)


@pytest.mark.parametrize('class_id', CLASSES)
def test_dead_readiness_is_shared_by_hud_overview_and_full_details(class_id):
    game = Simulation(class_id); game.player.stats.health = 0
    state = game.snapshot(); scene = Presentation(audio=False); scene.update(state)
    active = next(skill for skill in state.skills if skill.category == 'active')
    assert slot_status(active, state) == 'Dead'
    overview = CharacterOverview(selection='skills', selected_skill_slot=active.slot)
    assert 'Dead' in overview.detail_messages(state)
    assert 'Dead' in next(section.lines for section in info_sections(state) if section.id == 'skills')
    screen = GameScreen(); screen.draw(state, scene)
    assert any(text == 'Dead' and SKILLS[active.slot].contains(rect) for text, rect in screen.text_bounds)
    assert slot_status(None, state).startswith('Empty')
    passive = next(skill for skill in state.skill_catalog if skill.category == 'passive')
    assert slot_status(passive, state).startswith('Passive')


def test_discovery_preserves_scene_effects_but_new_run_resets_them(monkeypatch):
    game = Simulation('ranger', seed=7, start='town'); game._command(EnterDungeon())
    state = game.snapshot(); scene = Presentation(audio=False); scene.update(state)
    scene.spawn('impact', state.tick, state.player.position, duration=42)
    scene.notices.append((state.tick, 'retained'))
    effects = tuple(scene.effects)
    actor = scene.actors[0]
    unknown = next(o for o in game.world.objects.values() if o.id not in {v.id for v in state.objects})
    snaps = []
    update = scene.camera.update
    def camera(*args, **kwargs):
        snaps.append(kwargs.get('snap'))
        return update(*args, **kwargs)
    monkeypatch.setattr(scene.camera, 'update', camera)
    game.world.discover(game.world.terrain.center(unknown.cell))
    discovered = game.snapshot()
    assert discovered.objects != state.objects and discovered.scene_id == state.scene_id
    scene.update(discovered)
    assert tuple(scene.effects) == effects and tuple(scene.notices) == ((state.tick, 'retained'),)
    assert scene.actors[0] is actor and snaps == [False]
    game.world.enter(8, DungeonConfig())
    changed = game.snapshot()
    assert changed.scene_id != state.scene_id
    scene.update(changed)
    assert not scene.effects and not scene.notices and snaps[-1] is True


@pytest.mark.parametrize('tab,point,field', [(1, (30, 100), 'attribute_selected'),
    (3, (30, 125), 'paragon_selected'), (4, (30, 150), 'talent_selected')])
def test_build_detail_wheel_only_scrolls_the_drawn_page(tab, point, field):
    panel = BuildPanel(open=True); panel.select_tab(tab)
    state = Simulation(start='town').snapshot()
    panel.handle(pygame.event.Event(pygame.MOUSEWHEEL, x=0, y=-1, pos=point), state, lambda _: pytest.fail('inspection submitted command'))
    assert getattr(panel, field) == 0
    assert (panel.talent_scroll if tab == 4 else panel.detail_scroll) == 1


@pytest.mark.parametrize('y', range(124, 138))
def test_every_pixel_of_last_talent_row_selects_it(y):
    panel = BuildPanel(open=True); panel.select_tab(4)
    panel.handle(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(30, y)),
                 Simulation(start='town').snapshot(), lambda _: pytest.fail('selection submitted command'))
    assert panel.talent_selected == 5 and panel.focus == 'list'


def layout_key(letter, *, symbol=12551, mod=pygame.KMOD_GUI, **extra):
    return pygame.event.Event(pygame.KEYDOWN, key=symbol,
        scancode=pygame.KSCAN_A+ord(letter)-ord('a'), mod=mod, **extra)


def test_native_layout_shortcuts_preserve_logical_latin_and_text_ownership():
    assert shortcut_key(layout_key('a')) == pygame.K_a  # Recorded Zhuyin native event.
    assert shortcut_key(layout_key('q', symbol=pygame.K_a)) == pygame.K_a  # AZERTY logical A.
    assert shortcut_key(layout_key('y', symbol=pygame.K_z)) == pygame.K_z  # QWERTZ logical Z.
    assert shortcut_key(layout_key('a', unicode='z')) == pygame.K_z  # Native command character wins.
    assert shortcut_key(layout_key('a', mod=0)) is None
    assert shortcut_key(layout_key('a', mod=pygame.KMOD_CTRL | pygame.KMOD_ALT)) is None
    assert KEYMAP.action(layout_key('a')) is None


def test_layout_edit_shortcuts_and_save_use_same_resolver(tmp_path, monkeypatch):
    path = tmp_path/'player.py'; path.write_text('original')
    editor = CodeEditor(path)
    clipboard = []
    monkeypatch.setattr(pygame.scrap, 'put_text', clipboard.append)
    monkeypatch.setattr(pygame.scrap, 'get_text', lambda: clipboard[-1])
    editor.handle(layout_key('a')); assert editor.selection == (0, len('original'))
    editor.handle(layout_key('c')); assert clipboard == ['original']
    editor.handle(layout_key('x')); assert editor.text == ''
    editor.handle(layout_key('v')); assert editor.text == 'original'
    editor.handle(layout_key('z')); assert editor.text == ''
    editor.handle(layout_key('z', mod=pygame.KMOD_GUI | pygame.KMOD_SHIFT)); assert editor.text == 'original'
    editor.handle(layout_key('z')); editor.handle(layout_key('y')); assert editor.text == 'original'
    game = Simulation(); runtime = ScriptRuntime(path, game.logs.append)
    panel = ProgrammingUI(path); panel.editor_visible = panel.focused = True
    panel.editor.insert('changed')
    panel.handle(layout_key('s'), runtime, game)
    assert path.read_text() == 'changedoriginal' and not panel.editor.dirty
    panel.release_input(pygame.event.Event(pygame.KEYUP, key=12551))
    panel.handle(layout_key('o'), runtime, game)
    assert panel.examples_visible
    # Plain committed Unicode remains text, with no shortcut translation.
    editor.handle(pygame.event.Event(pygame.TEXTINPUT, text='ㄇ中文'))
    assert editor.text.endswith('ㄇ中文')
