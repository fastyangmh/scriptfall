"""Repair-plan contracts through real controllers, transactions and resources."""
from contextlib import closing
from dataclasses import replace
from random import Random
import sqlite3

import pygame
import pytest
from sqlalchemy import text

from scriptfall.application import Application
from scriptfall.game.commands import BuyItem
from scriptfall.game.economy import OFFERS, merchant_equipment
from scriptfall.game.items.generation import generate_item
from scriptfall.game.items.models import Rarity
from scriptfall.game.simulation import Simulation
from scriptfall.game.town import NPCS
from scriptfall.persistence import PersistenceError
from scriptfall.persistence.database import preflight
from scriptfall.paths import UserPaths
from scriptfall.ui.bindings import GameKeys, KEYMAP
from scriptfall.ui.forge import ForgePanel
from scriptfall.ui.items import ItemPanel
from scriptfall.ui.services import TownServicePanel


@pytest.fixture(autouse=True)
def display(monkeypatch):
    monkeypatch.setenv('SDL_VIDEODRIVER', 'dummy')
    monkeypatch.setenv('SDL_AUDIODRIVER', 'dummy')
    pygame.init(); pygame.display.set_mode((1280, 720)); KEYMAP.configure()
    yield
    KEYMAP.configure(); pygame.quit()


def key(code, repeat=False):
    return pygame.event.Event(pygame.KEYDOWN, key=code, mod=0, repeat=repeat)


def stocked():
    game = Simulation(start='town')
    for seed in range(4):
        game.items.inventory.add(generate_item('iron_sword', Rarity.RARE, 30, Random(seed)))
    return game


@pytest.mark.parametrize('failure', ['materials', 'save'])
def test_crafting_rejection_survives_management_flush_and_clears_on_success(failure):
    game = stocked(); game.player.x, game.player.y = NPCS['town:blacksmith'].position
    service = TownServicePanel(service='forge'); service.forge.tab = 1
    if failure == 'save':
        game.crafting.balances.update(scrap=20, arcane_dust=20)
        game.economy.persist = lambda: False
    before = game.items.inventory.slots(), dict(game.crafting.balances), game.crafting.sequence
    for _ in range(2): service.handle(key(pygame.K_RETURN), game.snapshot(), game.commands.submit)
    game.flush_management(); service.sync(game.snapshot())
    assert service.forge.error == ('insufficient materials' if failure == 'materials' else 'crafting save failed')
    assert before == (game.items.inventory.slots(), dict(game.crafting.balances), game.crafting.sequence)
    rejected = [event for event in game.events.views() if event.type == 'crafting_rejected']
    assert len(rejected) == 1 and rejected[0].data['message'] == service.forge.error
    seen = []
    class Font:
        base = pygame.font.Font(None, 12)
        def render(self, value, *args): seen.append(value); return self.base.render(value, *args)
        def __getattr__(self, name): return getattr(self.base, name)
    service.draw(pygame.Surface((480, 270)), game.snapshot(), Font())
    assert any(service.forge.error in value for value in seen)
    game.economy.persist = lambda: True
    game.crafting.balances.update(scrap=20, arcane_dust=20)
    for _ in range(2): service.handle(key(pygame.K_RETURN), game.snapshot(), game.commands.submit)
    game.flush_management(); service.sync(game.snapshot())
    assert not service.forge.error and game.crafting.sequence == before[2]+1


@pytest.mark.parametrize('route', ['wheel', 'mouse', 'keyboard'])
@pytest.mark.parametrize('locked', [False, True])
def test_forge_item_switch_uses_valid_affix_and_clears_dependent_selection(route, locked):
    game = Simulation(start='town')
    rare = generate_item('iron_sword', Rarity.RARE, 30, Random(1))
    magic = generate_item('iron_sword', Rarity.MAGIC, 30, Random(2))
    if locked: magic = replace(magic, reroll_slot=0, reroll_count=1)
    game.items.inventory.add(rare); game.items.inventory.add(magic)
    panel = ForgePanel(open=True, tab=1); panel.selected(game.snapshot())
    panel.slot, panel.choice, panel.detail_scroll = 2, 2, 7
    event = key(pygame.K_DOWN) if route == 'keyboard' else pygame.event.Event(
        pygame.MOUSEWHEEL, x=0, y=-1, pos=(40, 80)) if route == 'wheel' else pygame.event.Event(
        pygame.MOUSEBUTTONDOWN, button=1, pos=(40, 80))
    panel.handle(event, game.snapshot(), game.commands.submit)
    assert panel.selected(game.snapshot()).id == magic.id
    assert panel.slot == panel.choice == panel.detail_scroll == 0
    command, _ = panel.preview(game.snapshot()); assert command.affix_index == 0


@pytest.mark.parametrize('kind', ['inventory', 'merchant', 'forge', 'enhance', 'stash', 'salvage', 'sell'])
def test_gamekeys_to_management_panel_repeats_navigation_only(kind):
    game = stocked(); state = game.snapshot(); submitted = []
    if kind == 'inventory':
        panel = ItemPanel(open=True); selected = lambda: panel.selected_id
    else:
        panel = TownServicePanel(service='merchant' if kind in ('merchant', 'sell') else 'stash' if kind == 'stash' else 'forge')
        if kind == 'forge': panel.forge.tab = 1
        if kind == 'enhance': panel.select_tab(3); panel.current_panel()
        if kind == 'sell': panel.select_tab(2)
        selected = (lambda: panel.index) if kind == 'merchant' else (lambda: panel.forge.selected_id) if kind == 'forge' else (
            lambda: panel.enhancement.index) if kind == 'enhance' else (lambda: panel.stash.panes[0].selected_id) if kind == 'stash' else (
            lambda: panel.forge.bulk.panel.selected_id) if kind == 'salvage' else (lambda: panel.bulk.panel.selected_id)
    keys = GameKeys()
    for repeat in (False, True):
        event = key(pygame.K_DOWN, repeat); assert keys.press(event, movement_enabled=False)
        before = selected(); panel.handle(event, state, submitted.append)
        assert selected() != before
    event = key(pygame.K_RETURN, True)
    assert not keys.press(event, movement_enabled=False)
    panel.handle(event, state, submitted.append)  # Additional panel defense.
    assert not submitted


def test_help_uses_bindings_after_load_and_live_remap():
    from scriptfall.ui.release import learn_lines
    original = learn_lines()
    KEYMAP.configure((('interact', ('a',)),))
    assert any('enter portal (A)' in line for line in learn_lines())
    KEYMAP.configure((('skill_slot_1', ('a',)),))
    assert any('A/2/3/4 cast bound gems' in line for line in learn_lines())
    KEYMAP.configure()
    assert learn_lines() == original


def test_workspace_stats_escape_returns_items_and_brackets_change_sections():
    from scriptfall.ui.character_workspace import CharacterWorkspace
    from scriptfall.ui.builds import BuildPanel
    state = Simulation().snapshot(); panel = ItemPanel(open=True, stats_page=True)
    builds = BuildPanel(); workspace = CharacterWorkspace()
    workspace.handle(key(pygame.K_ESCAPE), state, lambda _: None, panel, builds, (1280,720))
    assert panel.open and not panel.stats_page
    panel.stats_page = True
    workspace.handle(key(pygame.K_RIGHTBRACKET), state, lambda _: None, panel, builds, (1280,720))
    assert builds.open and not panel.open and workspace.page(panel, builds) == 2


@pytest.mark.parametrize('offer', [offer for offer in OFFERS if offer.category == 'equipment'])
def test_merchant_preview_matches_bought_properties_and_does_not_mutate(offer):
    game = Simulation(start='town'); game.player.x, game.player.y = NPCS['town:merchant'].position
    game.economy.wallet.gain(100)
    state, rng = game.snapshot(), game.rng.getstate()
    preview = merchant_equipment(offer)
    lines = TownServicePanel().offer_details(state, offer)
    assert 'Common / Item level 1' in lines and any('Compared with' in line for line in lines)
    assert game.snapshot() == state and game.rng.getstate() == rng and not game.commands.pending()
    game.commands.submit(BuyItem(offer.id, game.economy.sequence)); game.flush_management()
    item = game.items.inventory.items()[-1]
    assert (item.base_id, item.rarity, item.item_level, item.modifiers, item.affixes) == (
        preview.base_id, preview.rarity, preview.item_level, preview.modifiers, preview.affixes)


@pytest.mark.parametrize('size', [12, 14, 18])
def test_settings_measures_value_without_covering_glyphs_and_buttons_work(size):
    from scriptfall.ui.settings import SettingsPanel, SETTINGS_ROWS
    from scriptfall.persistence.mappers import Preferences
    panel = SettingsPanel(); panel.open = True
    panel.selected = next(i for i,(name,_) in enumerate(SETTINGS_ROWS) if name=='ui_scale')
    font = pygame.font.SysFont('arial', size)
    row = next(row for index,row in panel.row_rects() if index==panel.selected)
    value = panel.value_rect(row, font, '1920×1080'); minus, plus = panel.adjustment_rects(row)
    assert value.right < minus.left and not value.colliderect(minus)
    glyph = font.render('1920×1080', False, 'white').get_bounding_rect().move(value.topleft)
    assert not glyph.colliderect(minus)
    prefs = Preferences(ui_scale=2)
    _,prefs = panel.handle(pygame.event.Event(pygame.MOUSEBUTTONDOWN,button=1,pos=plus.center),prefs)
    assert prefs.ui_scale == 3
    _,prefs = panel.handle(pygame.event.Event(pygame.MOUSEBUTTONDOWN,button=1,pos=minus.center),prefs)
    assert prefs.ui_scale == 2


def test_duplicate_consumable_keys_refuse_ambiguous_save_and_preserve_disk(tmp_path):
    path = tmp_path/'save.db'; app = Application.open(path,new=True,log=lambda _:None)
    with app.database.engine.begin() as connection:
        connection.execute(text('UPDATE characters SET consumables_json=:value'),
            {'value':'{"health_potion":[5,0],"health_potion":[0,0]}'})
    before = path.read_bytes()
    with pytest.raises(PersistenceError,match='Duplicate saved JSON key'): app.repository.load()
    assert path.read_bytes() == before
    app.close()


@pytest.mark.parametrize('operation', ['preflight', 'import'])
@pytest.mark.parametrize('fail_backup', [False, True])
def test_sqlite_connections_close_with_real_backup_and_exception(tmp_path, monkeypatch, operation, fail_backup):
    from tests.support.persistence import older_database
    source = tmp_path/'old.db'; older_database(source)
    original_connect = sqlite3.connect; opened = []
    class Connection(sqlite3.Connection):
        def backup(self, target, *args, **kwargs):
            if fail_backup: raise sqlite3.OperationalError('injected backup failure')
            return super().backup(target, *args, **kwargs)
    def connect(*args, **kwargs):
        kwargs['factory'] = Connection
        result = original_connect(*args, **kwargs); opened.append(result); return result
    monkeypatch.setattr(sqlite3,'connect',connect)
    def run():
        if operation == 'preflight': preflight(source,lambda _:None)
        else: assert UserPaths(tmp_path/'imported').import_save(source,lambda _:None)
    if fail_backup:
        with pytest.raises((PersistenceError,sqlite3.OperationalError)): run()
    else:
        run()
        if operation == 'preflight':
            with closing(original_connect(source.with_suffix('.db.bak'))) as backup:
                assert backup.execute('PRAGMA quick_check').fetchone() == ('ok',)
        else:
            app = Application.open(tmp_path/'imported/scriptfall.db',log=lambda _:None)
            assert app.state.name == 'Old'; app.close()
    assert len(opened) >= 2
    for connection in opened:
        with pytest.raises(sqlite3.ProgrammingError,match='closed'): connection.execute('SELECT 1')


@pytest.mark.parametrize('source,reason', [('def update():\n    raise RuntimeError("probe")\n','script_error'),
    ('def update():\n    pass\n','tick_limit'), ('def update():\n    while True: pass\n','script_error')])
def test_runner_keeps_stop_reason_and_original_execution_limits(tmp_path,source,reason):
    from scriptfall.scripting.runner import run_dungeon
    path=tmp_path/'player.py';path.write_text(source)
    result=run_dungeon('warrior',123,max_ticks=2,script=path)
    assert not result.completed and result.stop_reason == reason
    assert result.diagnostic['seconds'] == .1 and result.diagnostic['lines'] == 20000
    if 'while True' in source:
        assert result.diagnostic['limit_diagnostic']['callback'] == 'update'
        assert result.diagnostic['limit_diagnostic']['tick'] == 0
