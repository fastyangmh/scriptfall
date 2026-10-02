"""F6.2 exact intent, ownership and durable all-or-nothing behavior."""
from dataclasses import replace, FrozenInstanceError
from random import Random
import sqlite3
import subprocess
import sys
import os
import pygame
import pytest
from scriptfall.application import Application
from scriptfall.game.simulation import Simulation
from scriptfall.game.items.generation import generate_item, item_modifiers
from scriptfall.game.items.models import Rarity
from scriptfall.game.items.views import item_view
from scriptfall.game.commands import SetItemProtected, ExecuteItemBatch, SellItem, SalvageItem, DepositItem, WithdrawItem, EquipItem, UnequipItem, checked_command
from scriptfall.game.item_safety import preview_batch, execute_batch, batch_ids
from scriptfall.game.economy import sell_price
from scriptfall.game.crafting import salvage_yield
from scriptfall.game.town import NPCS
from scriptfall.persistence import PersistenceError
from scriptfall.scripting.api import PlayerAPI
from scriptfall.ui.item_safety import SafeBatchPanel
from scriptfall.ui.services import TownServicePanel


def gear(seed=1, rarity=Rarity.RARE, enhanced=0):
    item = generate_item('iron_sword', rarity, 20, Random(seed), class_id='warrior')
    return replace(item, enhancement_level=enhanced, modifiers=item_modifiers(item.base_id, item.affixes, enhanced))


def service(game, action):
    game.player.x, game.player.y = NPCS['town:merchant' if action == 'sell' else 'town:blacksmith' if action == 'salvage' else 'town:stash'].position


def setup(action='sell'):
    game = Simulation(start="town")
    service(game, action)
    items = tuple(gear(n, rarity) for n, rarity in enumerate(Rarity, 1))
    for item in items: game.items.inventory.add(item)
    return game, items


@pytest.mark.parametrize('action', ['sell', 'salvage'])
@pytest.mark.parametrize('rarity', list(Rarity))
def test_exact_totals_pure_and_once(action, rarity):
    game, items = setup(action)
    item = next(i for i in items if i.rarity == rarity)
    before = (game.items.inventory.slots(), game.economy.wallet.gold, dict(game.crafting.balances), game.rng.getstate(), game.events.views())
    saves = []
    game.economy.persist = lambda: saves.append(True) or True
    quote = preview_batch(game.snapshot(), action, (item.id,))
    assert quote.executable
    assert quote == preview_batch(game.snapshot(), action, (item.id,))
    assert before == (game.items.inventory.slots(), game.economy.wallet.gold, dict(game.crafting.balances), game.rng.getstate(), game.events.views())
    assert not saves
    with pytest.raises(FrozenInstanceError): quote.gold = 4
    receipt = execute_batch(game, ExecuteItemBatch(quote))
    assert receipt.success and len(saves) == 1
    assert game.economy.wallet.gold == (sell_price(item) if action == 'sell' else 0)
    assert game.crafting.balances == (dict(salvage_yield(item)) if action == 'salvage' else dict.fromkeys(game.crafting.balances, 0))
    after = (game.economy.wallet.gold, dict(game.crafting.balances))
    assert not execute_batch(game, ExecuteItemBatch(quote)).success
    assert after == (game.economy.wallet.gold, dict(game.crafting.balances))


@pytest.mark.parametrize('bad', [(), [], 'abc', None, (1,), ('',), ('x'*37,), ('a','a'), tuple(str(i) for i in range(31))])
def test_bounded_transport(bad):
    with pytest.raises(ValueError): batch_ids(bad)


@pytest.mark.parametrize('action', ['sell','salvage'])
@pytest.mark.parametrize('change', ['protection','enhancement','location','owner','remote','dead','sequence'])
def test_live_revalidation(action, change):
    game, items = setup(action)
    quote = preview_batch(game.snapshot(), action, tuple(i.id for i in items))
    item = items[0]
    if change == 'protection': game.items.inventory.replace(replace(item, protected=True))
    elif change == 'enhancement': game.items.inventory.replace(replace(item, enhancement_level=1, modifiers=item_modifiers(item.base_id,item.affixes,1)))
    elif change == 'location': game.items.stash.add(game.items.inventory.remove(item.id))
    elif change == 'owner': game.character_id = 'other'
    elif change == 'remote': game.player.x, game.player.y = 24, 24
    elif change == 'dead': game.player.hp = 0
    else: game.economy.sequence += 1
    before = (game.items.inventory.slots(), game.items.stash.slots(), game.economy.wallet.gold, dict(game.crafting.balances))
    assert not execute_batch(game, ExecuteItemBatch(quote)).success
    assert before == (game.items.inventory.slots(), game.items.stash.slots(), game.economy.wallet.gold, dict(game.crafting.balances))


@pytest.mark.parametrize('action', ['sell','salvage'])
@pytest.mark.parametrize('invalid', ['protected','stash','equipped','missing'])
def test_mixed_batch_rejects_without_skipping(action, invalid):
    game, items = setup(action)
    item = items[0]
    id = item.id
    if invalid == 'protected': game.items.inventory.replace(replace(item,protected=True))
    elif invalid == 'stash': game.items.stash.add(game.items.inventory.remove(id))
    elif invalid == 'equipped': game.items.equipment.equip(game.items.inventory,id)
    else: id = 'missing'
    quote = preview_batch(game.snapshot(),action,(items[1].id,id))
    assert len(quote.rows)==2 and not quote.executable and quote.rows[1].rejection
    assert not execute_batch(game,ExecuteItemBatch(quote)).success
    assert game.items.inventory.get(items[1].id)==items[1]


@pytest.mark.parametrize('action', ['sell','salvage'])
def test_new_loot_does_not_join(action):
    game, items = setup(action)
    quote = preview_batch(game.snapshot(),action,(items[0].id,))
    new = gear(100)
    game.items.inventory.add(new)
    assert execute_batch(game,ExecuteItemBatch(quote)).success
    assert game.items.inventory.get(new.id)==new


@pytest.mark.parametrize('action', ['sell','salvage'])
def test_failed_persist_restores_all_and_pending_autosave(tmp_path, action):
    app = Application.open(tmp_path/'save.db',new=True,log=lambda _:None)
    game = app.simulation
    service(game,action)
    items = [gear(i,r) for i,r in enumerate(Rarity,1)]
    for item in items: game.items.inventory.add(item)
    assert app.save()
    app.preferences = replace(app.preferences, show_log=True)
    app._revision += 1
    assert app.pending_save
    quote = preview_batch(game.snapshot(),action,tuple(i.id for i in items))
    before = (game.items.inventory.slots(),game.economy.wallet.gold,dict(game.crafting.balances),set(game.crafting.unlocked),game.economy.sequence,game.crafting.sequence,game.rng.getstate())
    original = app.repository.save
    def fail(state): raise PersistenceError('forced failure')
    app.repository.save=fail
    assert not execute_batch(game,ExecuteItemBatch(quote)).success
    assert before == (game.items.inventory.slots(),game.economy.wallet.gold,dict(game.crafting.balances),set(game.crafting.unlocked),game.economy.sequence,game.crafting.sequence,game.rng.getstate())
    assert all(game.items.inventory.get(i.id) is i for i in items)
    assert app.pending_save
    assert not any(e.type=='item_batch_completed' for e in game.events.views())
    app.repository.save=original
    assert app.save()
    assert app.state.preferences.show_log and len(app.state.inventory)==4
    assert app.close()


@pytest.mark.parametrize('action', ['sell','salvage'])
def test_single_protection(action):
    game,items=setup(action)
    item=replace(items[0],protected=True)
    game.items.inventory.replace(item)
    game._command(SellItem(item.id,game.economy.sequence) if action=='sell' else SalvageItem(item.id))
    assert game.items.inventory.get(item.id)==item
    assert game.economy.wallet.gold==0 and not any(game.crafting.balances.values())


def test_protection_persistence_locations_fresh_process_and_isolation(tmp_path):
    path=tmp_path/'save.db'
    app=Application.open(path,new=True,log=lambda _:None)
    game=app.simulation
    item=gear()
    game.items.inventory.add(item)
    game._command(SetItemProtected(item.id,True,game.character_id))
    protected=replace(item,protected=True)
    assert game.items.inventory.get(item.id)==protected
    game._command(EquipItem(item.id))
    assert dict(game.items.equipment.items())['weapon']==protected
    game._command(UnequipItem('weapon'))
    service(game,'stash')
    game._command(DepositItem(item.id,game.character_id))
    assert game.items.stash.get(item.id)==protected
    cid=game.character_id
    assert app.close()
    env=dict(os.environ,PYTHONPATH='src')
    code='''import sys
from scriptfall.application import Application
from scriptfall.game.commands import WithdrawItem
from scriptfall.game.town import NPCS
app=Application.open(sys.argv[1],log=lambda _:None)
g=app.simulation
assert g.items.stash.items()[0].protected
g.player.x,g.player.y=NPCS['town:stash'].position
g._command(WithdrawItem(g.items.stash.items()[0].id,g.character_id))
assert g.items.inventory.items()[0].protected
assert app.close()
'''
    subprocess.run([sys.executable,'-c',code,str(path)],env=env,check=True)
    other=Application.open(path,new=True,log=lambda _:None)
    other.simulation._command(SetItemProtected(item.id,False,cid))
    assert not other.simulation.items.inventory.items()
    assert other.close()
    app=Application.open(path,character_id=cid,log=lambda _:None)
    assert app.simulation.items.inventory.get(item.id)==protected
    assert app.close()


def test_schema15_defaults_preserve_rows(tmp_path):
    path=tmp_path/'save.db';app=Application.open(path,new=True,log=lambda _:None)
    item=gear();app.simulation.items.inventory.add(item);assert app.close()
    with sqlite3.connect(path) as db:
        db.execute('ALTER TABLE item_instances DROP COLUMN protected')
        db.execute('UPDATE schema_version SET version=15')
        before=db.execute('SELECT * FROM item_instances').fetchall()
    app=Application.open(path,log=lambda _:None)
    assert app.simulation.items.inventory.get(item.id)==item
    assert not item.protected
    app.database.close()
    with sqlite3.connect(path) as db:
        assert db.execute('SELECT version FROM schema_version').fetchone()[0]==16
        assert [r[:-1] for r in db.execute('SELECT * FROM item_instances')]==before
        assert db.execute('SELECT protected FROM item_instances').fetchone()==(0,)


def test_protection_failure_and_access():
    game,items=setup();item=items[0]
    game.economy.persist=lambda:False
    game._command(SetItemProtected(item.id,True,game.character_id))
    assert game.items.inventory.get(item.id) is item
    game.economy.persist=lambda:True
    game._command(SetItemProtected(item.id,True,'foreign'))
    assert not game.items.inventory.get(item.id).protected
    game.items.stash.add(game.items.inventory.remove(item.id))
    game._command(SetItemProtected(item.id,True,game.character_id))
    assert not game.items.stash.get(item.id).protected
    service(game,'stash');game._command(SetItemProtected(item.id,True,game.character_id))
    assert game.items.stash.get(item.id).protected
    game._command(SetItemProtected(item.id,True,game.character_id))
    assert game.items.stash.get(item.id).protected


def test_selection_filter_sort_scroll_character_and_confirmation():
    game,items=setup();panel=SafeBatchPanel()
    state=game.snapshot();panel.rows(state)
    panel.selected_ids={items[0].id,items[1].id}
    panel.panel.organization.sort='rarity';panel.rows(state)
    assert len(panel.selected_ids)==2
    panel.panel.scroll=2;panel.rows(state);assert len(panel.selected_ids)==2
    panel.panel.organization.rarity=items[0].rarity
    panel.rows(state);assert panel.selected_ids=={items[0].id}
    panel.panel.organization.rarity=None;panel.rows(state);assert panel.selected_ids=={items[0].id}
    commands=[];panel.handle(pygame.event.Event(pygame.KEYDOWN,key=pygame.K_RETURN),state,commands.append)
    assert panel.confirmation and not commands
    panel.handle(pygame.event.Event(pygame.KEYDOWN,key=pygame.K_ESCAPE),state,commands.append)
    assert not commands and not panel.confirmation
    panel.handle(pygame.event.Event(pygame.KEYDOWN,key=pygame.K_RETURN),state,commands.append)
    panel.handle(pygame.event.Event(pygame.KEYDOWN,key=pygame.K_RETURN),state,commands.append)
    assert len(commands)==1 and commands[0].preview.ids==(items[0].id,)
    panel.selected_ids={items[0].id};game.character_id='other';panel.rows(game.snapshot())
    assert not panel.selected_ids and not panel.confirmation


def test_warnings_and_python_manual_shared_quote():
    game,items=setup('salvage')
    from scriptfall.game.items.sets import EQUIPMENT_SETS, generate_set_piece
    definition=next(s for s in EQUIPMENT_SETS.values() if s.class_id=='warrior')
    set_item=generate_set_piece(definition.id,definition.pieces[0].id,20,Random(10))
    game.items.inventory.add(set_item)
    enhanced=gear(20,enhanced=2);game.items.inventory.add(enhanced)
    ids=(items[-1].id,set_item.id,enhanced.id)
    commands=[];api=PlayerAPI(game.snapshot,commands.append)
    q=api.preview_salvage(ids)
    assert all(row.warning for row in q.rows)
    assert q==preview_batch(game.snapshot(),'salvage',ids)
    api.salvage_batch(q);checked_command(commands[0])
    assert execute_batch(game,commands[0]).success
    with pytest.raises(ValueError): api.sell_batch(q)


def test_invalid_command_shape():
    with pytest.raises(TypeError):checked_command(SetItemProtected('id',1,'c'))
    with pytest.raises(ValueError):checked_command(ExecuteItemBatch(object()))


@pytest.mark.parametrize('action', ['sell', 'salvage'])
def test_real_queue_python_and_sql_failure(tmp_path, action):
    from sqlalchemy import event
    from sqlalchemy.exc import OperationalError
    app=Application.open(tmp_path/'save.db',new=True,log=lambda _:None)
    g=app.simulation;service(g,action)
    items=(gear(1,Rarity.LEGENDARY),gear(2,Rarity.RARE,2))
    for item in items:g.items.inventory.add(item)
    assert app.save()
    api=PlayerAPI(g.snapshot,g.commands.submit)
    quote=api.preview_sell(tuple(i.id for i in items)) if action=='sell' else api.preview_salvage(tuple(i.id for i in items))
    before=app.capture()
    def hook(connection,cursor,statement,parameters,context,executemany):
        if statement.startswith('UPDATE characters'):
            raise OperationalError(statement,parameters,Exception('forced SQL rollback'))
    event.listen(app.database.engine,'before_cursor_execute',hook)
    (api.sell_batch if action=='sell' else api.salvage_batch)(quote)
    g._command(g.commands.drain()[0])
    assert all(g.items.inventory.get(i.id) is i for i in items)
    assert g.economy.wallet.gold==before.gold and tuple(g.crafting.balances.items())==before.materials
    event.remove(app.database.engine,'before_cursor_execute',hook)
    assert app.repository.load().inventory==before.inventory
    assert execute_batch(g,ExecuteItemBatch(quote)).success
    assert app.close()
    app=Application.open(tmp_path/'save.db',log=lambda _:None)
    assert not app.simulation.items.inventory.items()
    assert app.state.gold==(sum(sell_price(i) for i in items) if action=='sell' else before.gold)
    if action=='salvage':
        assert dict(app.state.materials)=={m:sum(salvage_yield(i)[m] for i in items) for m in g.crafting.balances}
    assert app.close()


def test_pointer_scroll_hit_test_and_search_focus():
    from scriptfall.ui.display import DisplayTransform
    g=Simulation(start='town');service(g,'sell')
    for n in range(20):g.items.inventory.add(gear(n))
    state=g.snapshot();panel=SafeBatchPanel();panel.rows(state)
    panel.panel.organization.sort='name';rows=panel.rows(state)
    panel.panel.scroll=8
    pointer=pygame.event.Event(pygame.MOUSEBUTTONDOWN,button=1,pos=(40,80))
    panel.handle(pointer,state,g.commands.submit,DisplayTransform((480,270),(960,540)))
    assert panel.selected_ids=={rows[8].id} and panel.panel.selected_id==rows[8].id
    panel.handle(pygame.event.Event(pygame.MOUSEWHEEL,y=-5),state,g.commands.submit)
    assert panel.selected_ids=={rows[8].id}
    panel.handle(pygame.event.Event(pygame.KEYDOWN,key=pygame.K_SLASH),state,g.commands.submit)
    panel.handle(pygame.event.Event(pygame.TEXTINPUT,text='no match'),state,g.commands.submit)
    assert panel.searching and not panel.selected_ids and not g.commands.pending()
    panel.handle(pygame.event.Event(pygame.KEYDOWN,key=pygame.K_l),state,g.commands.submit)
    assert not g.commands.pending()
    panel.handle(pygame.event.Event(pygame.KEYDOWN,key=pygame.K_ESCAPE),state,g.commands.submit)
    assert not panel.searching


@pytest.mark.parametrize('location', ['inventory','equipment','stash'])
def test_protection_failed_save_exact_instance(location):
    g,items=setup();item=items[0]
    if location=='equipment':g.items.equipment.equip(g.items.inventory,item.id)
    elif location=='stash':g.items.stash.add(g.items.inventory.remove(item.id));service(g,'stash')
    before=(g.items.inventory.slots(),g.items.stash.slots(),g.items.equipment.items(),g.items.equipment.revision,g.player.stats.derived)
    g.economy.persist=lambda:False
    g._command(SetItemProtected(item.id,True,g.character_id))
    assert before==(g.items.inventory.slots(),g.items.stash.slots(),g.items.equipment.items(),g.items.equipment.revision,g.player.stats.derived)
    assert not any(e.type=='item_protection_changed' for e in g.events.views())


def test_inventory_unequip_shortcut_preserved_and_explicit_protection():
    from scriptfall.ui.items import ItemPanel
    g,items=setup();item=items[0]
    g.items.equipment.equip(g.items.inventory,item.id)
    panel=ItemPanel(open=True,selected_slot='weapon')
    panel.handle(pygame.event.Event(pygame.KEYDOWN,key=pygame.K_l),g.snapshot(),g.commands.submit)
    g._command(g.commands.drain()[0])
    assert dict(g.items.equipment.items())['weapon'].protected
    panel.handle(pygame.event.Event(pygame.KEYDOWN,key=pygame.K_l,mod=pygame.KMOD_SHIFT),g.snapshot(),g.commands.submit)
    g._command(g.commands.drain()[0])
    assert not dict(g.items.equipment.items())['weapon'].protected
    panel.handle(pygame.event.Event(pygame.KEYDOWN,key=pygame.K_u),g.snapshot(),g.commands.submit)
    assert g.commands.drain()==(UnequipItem('weapon'),)


def test_batch_preview_malformed_transport_and_stale_manual_state():
    g,items=setup();q=preview_batch(g.snapshot(),'sell',(items[0].id,))
    for bad in (replace(q,ids=(items[0].id,)*2),replace(q,rows=()),replace(q,economy_sequence=-1),replace(q,materials=()),replace(q,rows=(replace(q.rows[0],id='other'),))):
        with pytest.raises(ValueError):checked_command(ExecuteItemBatch(bad))
    p=SafeBatchPanel();p.rows(g.snapshot());p.selected_ids={items[0].id}
    p.handle(pygame.event.Event(pygame.KEYDOWN,key=pygame.K_RETURN),g.snapshot(),g.commands.submit)
    assert p.confirmation
    g._command(SetItemProtected(items[0].id,True,g.character_id))
    p.rows(g.snapshot())
    assert not p.confirmation and p.selected_ids=={items[0].id} and 'preview again' in p.error


def test_service_change_clears_bulk_selection_and_pending_intent():
    g,items=setup();host=TownServicePanel(service='merchant',selling=True)
    host.bulk.rows(g.snapshot());host.bulk.selected_ids={items[0].id}
    host.bulk.confirmation=preview_batch(g.snapshot(),'sell',(items[0].id,))
    g.emit('service_opened',0,service='forge')
    host.sync(g.snapshot())
    assert host.service=='forge' and not host.bulk.selected_ids and not host.bulk.confirmation
