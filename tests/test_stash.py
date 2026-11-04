"""F6.1 authority, durable identity, rollback and presentation contracts."""
from dataclasses import FrozenInstanceError, replace
from random import Random
from uuid import uuid4
import os
import pickle
import sqlite3
import subprocess
import sys
import pytest
import pygame
from sqlalchemy import event
from sqlalchemy.exc import OperationalError
from scriptfall.application import Application
from scriptfall.game.commands import (DepositItem, WithdrawItem, EquipItem, Interact,
    SellItem, SalvageItem, EnhanceItem, checked_command)
from scriptfall.game.items.generation import generate_item, item_modifiers
from scriptfall.game.items.models import Rarity
from scriptfall.game.items.organization import organized_items
from scriptfall.game.items.sets import EQUIPMENT_SETS, generate_set_piece, equipped_sets
from scriptfall.game.items.slots import EquipmentSlot
from scriptfall.game.items.views import item_view
from scriptfall.game.simulation import Simulation
from scriptfall.game.town import NPCS
from scriptfall.persistence import PersistenceError
from scriptfall.persistence.database import Database
from scriptfall.persistence.mappers import logical_snapshot
from scriptfall.persistence.repositories import SaveRepository
from scriptfall.scripting.api import PlayerAPI
from scriptfall.scripting.observations import observation_batch, observed_read
from scriptfall.ui.items import ItemPanel, Organization
from scriptfall.ui.services import TownServicePanel
from scriptfall.ui.stash import StashPanel
from scriptfall.ui.display import DisplayTransform


def gear(seed=1, rarity=Rarity.RARE, level=20, base='iron_sword', enhanced=0):
    item = generate_item(base, rarity, level, Random(seed), class_id='warrior')
    return replace(item, enhancement_level=enhanced,
                   modifiers=item_modifiers(item.base_id, item.affixes, enhanced))


def town(game):
    game.player.x, game.player.y = NPCS['town:stash'].position
    return game


def transfer(game, item, deposit=True, character=None):
    command = DepositItem if deposit else WithdrawItem
    game._command(command(item.id if hasattr(item, 'id') else item,
                          character if character is not None else game.character_id))


def owned(game):
    return (game.items.inventory.slots(), game.items.stash.slots(), game.items.equipment.items(),
            game.player.stats.derived, game.economy.wallet.gold, dict(game.crafting.balances))


@pytest.fixture
def app(tmp_path):
    result = Application.open(tmp_path/'stash.db', log=lambda _: None)
    town(result.simulation)
    yield result
    result.database.close()


@pytest.mark.parametrize('rarity', list(Rarity))
@pytest.mark.parametrize('enhanced', [0, 3, 5])
def test_transfer_preserves_complete_instance_and_fresh_reader(app, rarity, enhanced):
    game = app.simulation
    item = gear(rarity=rarity, enhanced=enhanced)
    game.items.inventory.add(item, position=7)
    assert app.save()
    stats = game.player.stats.derived
    transfer(game, item)
    assert game.items.stash.get(item.id) is item
    assert not game.items.inventory.items()
    assert app.repository.load().stash == ((0, item),)
    # Independent connection/session, including all rolls, metadata and modifiers.
    reader = Database(app.database.path, log=lambda _: None)
    try:
        assert SaveRepository(reader).load().stash == ((0, item),)
    finally:
        reader.close()
    transfer(game, item, False)
    assert game.items.inventory.get(item.id) is item
    assert not app.repository.load().stash
    assert game.player.stats.derived == stats


def test_set_identity_roundtrip_and_stats_exclusion(app):
    game = app.simulation
    definition = EQUIPMENT_SETS['stormforged']
    pieces = [generate_set_piece(definition.id, p.id, 20, Random(i)) for i, p in enumerate(definition.pieces)]
    for item in pieces:
        game.items.inventory.add(item)
    for item in pieces[:2]:
        game._command(EquipItem(item.id))
    before = game.player.stats.derived, game.items.equipment.modifiers()
    for item in pieces[2:]:
        transfer(game, item)
    assert (game.player.stats.derived, game.items.equipment.modifiers()) == before
    assert equipped_sets(game.items.equipment.items(), game.class_definition.id)[0].equipped_pieces == 2
    assert app.repository.load().stash == tuple(enumerate(pieces[2:]))
    transfer(game, pieces[2], False)
    game._command(EquipItem(pieces[2].id))
    assert equipped_sets(game.items.equipment.items(), game.class_definition.id)[0].equipped_pieces == 3


@pytest.mark.parametrize('deposit', [True, False])
@pytest.mark.parametrize('rule', ['dead', 'dungeon', 'far', 'blocked', 'wrong_character', 'invalid', 'stale'])
def test_revalidate_all_access_and_location_rules(app, monkeypatch, deposit, rule):
    game = app.simulation
    item = gear()
    game.items.inventory.add(item)
    if not deposit:
        transfer(game, item)
    if rule == 'dead':
        game.player.hp = 0
    elif rule == 'dungeon':
        game.world.kind = 'dungeon'
    elif rule == 'far':
        game.player.x += 27
    elif rule == 'blocked':
        monkeypatch.setattr(type(game.world.terrain), 'line_clear', lambda *a: False)
    elif rule == 'stale':
        transfer(game, item, deposit)
    before = owned(game)
    transfer(game, 'missing' if rule == 'invalid' else item, deposit,
             str(uuid4()) if rule == 'wrong_character' else None)
    assert owned(game) == before
    assert game.events.views()[-1].type == 'stash_rejected'


def test_proximity_inclusive_and_panel_not_permanent_authorization(app):
    game = app.simulation
    item = gear(); game.items.inventory.add(item)
    game._command(Interact('town:stash'))
    panel = TownServicePanel(); panel.sync(game.snapshot())
    assert panel.service == 'stash'
    game.player.x += 26
    transfer(game, item)
    assert game.items.stash.get(item.id) == item
    game.player.x += .01
    transfer(game, item, False)
    assert game.events.views()[-1].type == 'stash_rejected'
    assert game.items.stash.get(item.id) == item


def test_equipped_rejection_without_unequip(app):
    game = app.simulation
    item = gear(); game.items.inventory.add(item)
    game._command(EquipItem(item.id))
    before = owned(game)
    transfer(game, item)
    assert owned(game) == before
    assert game.events.views()[-1].type == 'stash_rejected'


@pytest.mark.parametrize('deposit', [True, False])
def test_capacity_boundaries_ignore_filters(app, deposit):
    game = app.simulation
    target = game.items.stash if deposit else game.items.inventory
    source = game.items.inventory if deposit else game.items.stash
    for index in range(target.capacity - 1):
        target.add(gear(index+10))
    items = gear(100), gear(101)
    for item in items:
        source.add(item)
    transfer(game, items[0], deposit)
    assert target.full
    rows = organized_items(tuple(item_view(i) for i in target.items()), text=item_view(items[0]).name)
    assert len(rows) < target.capacity
    before = owned(game)
    transfer(game, items[1], deposit)
    assert owned(game) == before
    assert 'full' in game.events.views()[-1].data['message']
    assert game.items.inventory.capacity == 30 and game.items.stash.capacity == 60


@pytest.mark.parametrize('deposit', [True, False])
def test_duplicate_queued_requests_cannot_duplicate_items(app, deposit):
    game = app.simulation
    item = gear(); game.items.inventory.add(item)
    if not deposit:
        transfer(game, item)
    command = (DepositItem if deposit else WithdrawItem)(item.id, game.character_id)
    game.commands.submit(command); game.commands.submit(command)
    app.tick()
    locations = [i.id for _, i in game.items.inventory.slots()+game.items.stash.slots()+game.items.equipment.items()]
    assert locations == [item.id]
    assert game.events.views()[-1].type == 'stash_rejected'


@pytest.mark.parametrize('deposit', [True, False])
@pytest.mark.parametrize('failure', ['return_false', 'exception', 'sqlite'])
def test_atomic_failure_preserves_pending_save_and_never_replays(app, monkeypatch, deposit, failure):
    game = app.simulation
    item = gear(enhanced=3); game.items.inventory.add(item, position=7)
    if not deposit:
        transfer(game, item)
    assert app.save()
    committed = logical_snapshot(app.repository.load())
    before = owned(game)
    game.economy.wallet.gain(17)
    app._revision += 1
    app.preferences = replace(app.preferences, show_log=not app.preferences.show_log)
    original = app.repository.save
    def fail(state, **kwargs):
        raise PersistenceError('injected')
    hook = None
    if failure == 'return_false':
        monkeypatch.setattr(game.items, 'persist_stash', lambda: False)
    elif failure == 'exception':
        monkeypatch.setattr(app.repository, 'save', fail)
    else:
        def hook(connection, cursor, statement, parameters, context, executemany):
            if statement.startswith('INSERT INTO inventory_slots' if not deposit else 'INSERT INTO stash_slots'):
                raise OperationalError(statement, parameters, Exception('injected SQL failure'))
        event.listen(app.database.engine, 'before_cursor_execute', hook)
    transfer(game, item, deposit)
    assert owned(game)[:4] == before[:4]
    assert game.economy.wallet.gold == before[4] + 17
    assert app.pending_save
    assert logical_snapshot(app.repository.load()) == committed
    assert game.events.views()[-1].type == 'stash_rejected'
    if hook:
        event.remove(app.database.engine, 'before_cursor_execute', hook)
    monkeypatch.setattr(app.repository, 'save', original)
    monkeypatch.setattr(game.items, 'persist_stash', lambda: app.save(transaction=True))
    game.ticks = app._retry_at
    app.tick()
    assert not app.pending_save
    reloaded = app.repository.load()
    assert reloaded.gold == before[4]+17 and reloaded.preferences == app.preferences
    assert reloaded.inventory == before[0] and reloaded.stash == before[1]


def test_frozen_schema14_migration_preserves_existing_columns_and_script(app, tmp_path):
    item = gear(enhanced=5)
    app.simulation.items.inventory.add(item, position=7)
    assert app.save()
    app.database.close()
    path = app.database.path
    # The frozen registry reconstructs a synthetic schema, not an original-tag save.
    from tools.historical_save_fixture import historical_fixture
    historical_fixture(path,14)
    with sqlite3.connect(path) as connection:
        tables = [r[0] for r in connection.execute("SELECT name FROM sqlite_master WHERE type='table' AND name!='schema_version'")]
        columns = {table: ','.join('"'+r[1]+'"' for r in connection.execute(f'PRAGMA table_info("{table}")')) for table in tables}
        rows = {table: connection.execute(f'SELECT {columns[table]} FROM "{table}"').fetchall() for table in tables}
        assert 'protected' not in columns['item_instances'] and 'stash_slots' not in tables
    script = tmp_path/'isolated_player.py'; content=b'# custom\r\n# \xe7\x8e\xa9\xe5\xae\xb6\r\ndef update(): pass\r\n'; script.write_bytes(content)
    database = Database(path, log=lambda _: None)
    try:
        state = SaveRepository(database).load()
        assert state.stash == () and state.inventory == ((7, item),)
        with sqlite3.connect(path) as connection:
            assert connection.execute('SELECT version FROM schema_version').fetchone()[0] == 16
            assert {table: connection.execute(f'SELECT {columns[table]} FROM "{table}"').fetchall() for table in tables} == rows
        assert script.read_bytes() == content
    finally:
        database.close()


def test_new_process_stash_withdraw_equip_and_character_isolation(app):
    game = app.simulation
    item = gear(enhanced=5, rarity=Rarity.LEGENDARY)
    game.items.inventory.add(item)
    transfer(game, item)
    first_id = app.state.character_id
    second = replace(app.state, character_id=str(uuid4()), name='Second', inventory=(), equipment=(), stash=())
    app.repository.save(second)
    assert app.repository.load(second.character_id).stash == ()
    source = '''import pickle, sys
from scriptfall.application import Application
from scriptfall.game.commands import WithdrawItem, EquipItem
from scriptfall.game.town import NPCS
app=Application.open(sys.argv[1], character_id=sys.argv[2], log=lambda _:None)
g=app.simulation
item=g.items.stash.items()[0]
assert not g.items.inventory.items()
g.player.x,g.player.y=NPCS['town:stash'].position
g._command(WithdrawItem(item.id, g.character_id))
assert g.items.inventory.get(item.id)==item
g._command(EquipItem(item.id))
assert app.save()
assert not app.repository.load().stash
print(pickle.dumps(app.repository.load().equipment[0][1]).hex())
app.close()
'''
    result = subprocess.run([sys.executable, '-c', source, str(app.database.path), first_id],
                            capture_output=True, text=True, check=True, env={**os.environ, 'PYTHONPATH': 'src'})
    assert pickle.loads(bytes.fromhex(result.stdout.strip())) == item
    state = app.repository.load(first_id)
    assert state.equipment == ((EquipmentSlot.WEAPON, item),) and not state.stash and not state.inventory
    assert app.repository.load(second.character_id).stash == ()


@pytest.mark.parametrize('service', ['sale', 'salvage', 'enhance', 'equip'])
def test_stashed_items_not_carried_services_or_orphans(app, service):
    game = app.simulation
    item = gear(); game.items.inventory.add(item); transfer(game, item)
    npc = NPCS['town:merchant' if service == 'sale' else 'town:blacksmith']
    game.player.x, game.player.y = npc.position
    before = owned(game)
    command = {'sale': SellItem(item.id, game.economy.sequence), 'salvage': SalvageItem(item.id),
               'enhance': EnhanceItem(item.id, game.economy.sequence), 'equip': EquipItem(item.id)}[service]
    game._command(command)
    assert owned(game) == before
    assert app.save()
    assert app.repository.load().stash == ((0, item),)


@pytest.mark.parametrize('kind', ['duplicate_inventory', 'duplicate_equipment', 'negative', 'out_of_bounds', 'duplicate_position', 'over_capacity'])
def test_invalid_stash_state_rejected_without_truncation(app, kind):
    item = gear()
    slots = ((0, item),)
    inventory, equipment = (), ()
    if kind == 'duplicate_inventory': inventory = ((0, item),)
    if kind == 'duplicate_equipment': equipment = ((EquipmentSlot.WEAPON, item),)
    if kind == 'negative': slots = ((-1, item),)
    if kind == 'out_of_bounds': slots = ((60, item),)
    if kind == 'duplicate_position': slots = ((0, item), (0, gear(2)))
    if kind == 'over_capacity': slots = tuple((i, gear(i)) for i in range(61))
    state = replace(app.capture(), stash=slots, inventory=inventory, equipment=equipment)
    with pytest.raises(PersistenceError): app.repository.save(state)
    assert not app.repository.load().stash


def test_database_cross_location_corruption_rejected(app):
    item = gear(); app.simulation.items.inventory.add(item); transfer(app.simulation, item)
    with app.database.engine.begin() as connection:
        connection.exec_driver_sql('INSERT INTO inventory_slots VALUES (?, ?, ?)', (app.state.character_id, 0, item.id))
    with pytest.raises(PersistenceError, match='Duplicate item ownership'):
        app.repository.load()


@pytest.mark.parametrize('sort', [None, 'name', 'rarity', 'level'])
@pytest.mark.parametrize('descending', [False, True])
def test_sort_filter_determinism_and_no_view_mutation(app, sort, descending):
    game = app.simulation
    instances = tuple(gear(i, r, 10+i, base='copper_ring' if i % 2 else 'iron_sword') for i,r in enumerate(Rarity))
    for item in instances: game.items.inventory.add(item)
    views = game.snapshot().inventory
    before = owned(game), game.events.views(), app._revision
    for rarity in (None, *Rarity):
        for slot in (None, EquipmentSlot.WEAPON, EquipmentSlot.RING_1, EquipmentSlot.RING_2):
            for text in ('', 'SWORD', 'no such item'):
                rows = organized_items(views, sort=sort, descending=descending, rarity=rarity, slot=slot, text=text)
                assert rows == organized_items(tuple(views), sort=sort, descending=descending, rarity=rarity, slot=slot, text=text)
                assert all(not text or text.casefold() in i.name.casefold() for i in rows)
                assert all(rarity is None or i.rarity == rarity for i in rows)
                if sort:
                    key = {'name': lambda i:i.name.casefold(), 'rarity':lambda i:list(Rarity).index(i.rarity), 'level':lambda i:i.item_level}[sort]
                    assert [key(i) for i in rows] == sorted((key(i) for i in rows), reverse=descending)
    assert (owned(game), game.events.views(), app._revision) == before
    assert game.items.inventory.items() == instances


def test_sort_ties_use_name_then_stable_identity():
    items = tuple(item_view(gear(i, Rarity.COMMON, 1)) for i in range(5))
    for sort in ('name', 'rarity', 'level'):
        for descending in (False, True):
            assert tuple(i.id for i in organized_items(items, sort=sort, descending=descending)) == tuple(sorted(i.id for i in items))


def key(value):
    return pygame.event.Event(pygame.KEYDOWN, key=value, mod=0)


def click(x,y):
    return pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(x,y))


@pytest.mark.parametrize('stash', [False, True])
def test_id_selection_after_sort_filter_scroll_refresh_and_character_switch(stash):
    game = town(Simulation(start='town'))
    for index in range(20): game.items.inventory.add(gear(index, level=20+index))
    state = game.snapshot()
    host = StashPanel() if stash else ItemPanel(open=True)
    panel = host.panes[0] if stash else host
    if stash:
        host.view(state); panel = host.panes[0]
    panel.organization.sort = 'level'; panel.organization.descending = True
    rows = panel.rows(state)
    # Pointer coordinates are transformed using the same logical panel layout.
    transform = DisplayTransform((480,270), (960,540))
    host.handle(click(30, 72), state, game.commands.submit, transform)
    assert panel.selected_id == rows[0].id
    host.handle(key(pygame.K_DOWN), state, game.commands.submit)
    assert panel.selected_id == rows[1].id
    host.handle(pygame.event.Event(pygame.MOUSEWHEEL, y=-8), state, game.commands.submit)
    host.handle(click(30, 72), state, game.commands.submit, transform)
    assert panel.selected_id == rows[8].id
    selected = panel.selected_id
    panel.organization.sort = 'name'
    assert panel.selected(state).id == selected
    panel.organization.text = 'no such gear'
    assert panel.selected(state) is None
    panel.organization.text = ''
    assert panel.selected(state) is None  # clearing cannot silently change action target
    panel.click(state, 15, 36)
    selected = panel.selected_id
    game.items.inventory.remove(selected)
    assert panel.selected(game.snapshot()) is None
    panel.rows(replace(game.snapshot(), character_id='other'))
    assert panel.selected_id is None and panel.scroll == 0 and panel.organization == Organization()


def test_stash_manual_python_parity_and_immutable_observation(app):
    game = app.simulation
    item = gear(); game.items.inventory.add(item)
    api = PlayerAPI(game.snapshot, game.commands.submit)
    panel = StashPanel()
    panel.handle(click(15,36), game.snapshot(), game.commands.submit)
    panel.handle(key(pygame.K_RETURN), game.snapshot(), game.commands.submit)
    manual = game.commands.drain()
    api.deposit(item.id)
    assert game.commands.drain() == manual == (DepositItem(item.id, game.character_id),)
    game._command(manual[0])
    observation = api.stash()
    assert isinstance(observation, tuple) and api.stash_capacity == 60
    assert not api.inventory()
    with pytest.raises(FrozenInstanceError): observation[0].name = 'mutated'
    with pytest.raises(TypeError): observation[0].stats['armor'] = 999
    assert game.snapshot().stash is game.snapshot().stash
    panel.handle(key(pygame.K_TAB), game.snapshot(), game.commands.submit)
    panel.handle(click(15,36), game.snapshot(), game.commands.submit)
    panel.handle(key(pygame.K_RETURN), game.snapshot(), game.commands.submit)
    manual = game.commands.drain()
    api.withdraw(item.id)
    assert game.commands.drain() == manual == (WithdrawItem(item.id, game.character_id),)
    game._command(manual[0])
    assert observation[0].id == item.id and api.stash() == ()
    reads = []
    def read():
        reads.append(1); return game.snapshot()
    api = PlayerAPI(observed_read(read), game.commands.submit)
    with observation_batch():
        api.stash(); api.inventory(); _ = api.stash_capacity
    assert len(reads) == 1


@pytest.mark.parametrize('command', [DepositItem(1, 'character'), WithdrawItem('item', None)])
def test_command_transport_rejects_non_string_identity(command):
    with pytest.raises(TypeError): checked_command(command)


@pytest.mark.parametrize('stash', [False, True])
def test_host_search_focus_blocks_gameplay_global_shortcuts_and_programming(monkeypatch, tmp_path, stash):
    from tests.support.controls import host, tap
    game = town(Simulation(start='town'))
    position = game.player.view().position
    events = [tap(pygame.K_e if stash else pygame.K_i), tap(pygame.K_SLASH),
              [pygame.event.Event(pygame.TEXTINPUT, text='玩家 sword'), key(pygame.K_w), key(pygame.K_1), key(pygame.K_F4), key(pygame.K_F5)],
              tap(pygame.K_RETURN), tap(pygame.K_ESCAPE), []]
    frames = host(monkeypatch, tmp_path, game, events)
    assert frames and game.player.view().position == position
    assert not any(e.type in ('skill_cast', 'item_deposited', 'item_withdrawn') for e in game.events.views())


def test_panel_boundaries_and_draw_are_view_only(app, monkeypatch):
    monkeypatch.setenv('SDL_VIDEODRIVER', 'dummy')
    pygame.init()
    try:
        item = gear(); app.simulation.items.inventory.add(item)
        state = app.simulation.snapshot()
        panel = StashPanel()
        panel.handle(click(15,36), state, app.simulation.commands.submit)
        before = owned(app.simulation), app._revision, app.simulation.events.views()
        panel.handle(click(600,246), state, app.simulation.commands.submit)
        panel.draw(pygame.Surface((480,270)), state, pygame.font.Font(None,12))
        assert (owned(app.simulation), app._revision, app.simulation.events.views()) == before
        assert app.simulation.commands.pending() == ()
    finally:
        pygame.quit()


def test_crafting_provenance_retained_on_transfer_and_reload(app):
    item = gear(7, Rarity.LEGENDARY, enhanced=3)
    assert item.legendary_power_id
    item = replace(item, reroll_slot=1, reroll_count=4, power_changed=True)
    app.simulation.items.inventory.add(item)
    transfer(app.simulation, item)
    state = app.repository.load()
    assert state.stash == ((0, item),)
    transfer(app.simulation, item, False)
    assert app.repository.load().inventory == ((0, item),)


@pytest.mark.parametrize('version', range(5, 15))
def test_historical_schema_empty_stash_preserves_existing_named_fields(app, version):
    from tools.historical_save_fixture import historical_fixture
    game = app.simulation
    item = gear(3)
    game.items.inventory.add(item, position=7)
    assert app.save()
    path = app.database.path
    app.database.close()
    historical_fixture(path, version)
    with sqlite3.connect(path) as connection:
        tables = [r[0] for r in connection.execute("SELECT name FROM sqlite_master WHERE type='table' AND name!='schema_version'")]
        columns = {t: [r[1] for r in connection.execute(f'PRAGMA table_info({t})')] for t in tables}
        before = {t: connection.execute('SELECT '+','.join(columns[t])+' FROM '+t).fetchall() for t in tables}
    database = Database(path, log=lambda _: None)
    try:
        state = SaveRepository(database).load()
        assert state.stash == () and state.inventory == ((7, item),)
        with sqlite3.connect(path) as connection:
            after = {t: connection.execute('SELECT '+','.join(columns[t])+' FROM '+t).fetchall() for t in tables}
        assert before == after
    finally:
        database.close()


def test_character_switch_cannot_reuse_old_queued_transfer(app):
    item = gear()
    app.simulation.items.inventory.add(item)
    previous_id = app.simulation.character_id
    app.simulation.character_id = str(uuid4())
    before = owned(app.simulation)
    transfer(app.simulation, item, character=previous_id)
    assert owned(app.simulation) == before
    assert app.simulation.events.views()[-1].type == 'stash_rejected'


def test_stash_corrupt_foreign_reference_refused_on_fresh_open(app):
    path = app.database.path
    app.database.close()
    with sqlite3.connect(path) as connection:
        connection.execute('INSERT INTO stash_slots VALUES (?,0,?)', (app.state.character_id, str(uuid4())))
    with pytest.raises(PersistenceError, match='missing or foreign'):
        Database(path, log=lambda _:None)
