"""Town authority, deterministic shared loot, atomic ownership and durable Gold."""
from dataclasses import FrozenInstanceError
from random import Random
import pytest
import scriptfall
from scriptfall.application import Application
from scriptfall.game.commands import BuyItem, SellItem, Interact, PickupItem, EquipItem, Attack, EnterDungeon
from scriptfall.game.economy import Wallet, OFFERS, sell_price, MAX_GOLD
from scriptfall.game.inventory import ItemError
from scriptfall.game.items.currency import Gold, GoldView
from scriptfall.game.items.generation import generate_item
from scriptfall.game.items.models import Rarity
from scriptfall.game.simulation import Simulation
from scriptfall.game.town import NPCS
from scriptfall.persistence import PersistenceError
from scriptfall.persistence.mappers import logical_snapshot
from scriptfall.ui.input import interact_nearest, pickup_nearest


def town(service='merchant'):
    game = Simulation(start='town', seed=123, loot_namespace=456)
    npc = next(n for n in NPCS.values() if service in n.services)
    game.player.x, game.player.y = npc.position
    return game


def execute(game, command):
    game.commands.submit(command)
    game.tick()


def gear(seed=1, rarity=Rarity.COMMON):
    return generate_item('iron_helmet', rarity, 1, Random(seed))


def fingerprint(game):
    return (game.items.inventory.slots(), game.economy.wallet.gold, game.economy.sequence)


def test_npc_definitions_frozen_and_world_ownership():
    game = town()
    assert len(NPCS) == 4
    assert {o.id for o in game.snapshot().objects if o.kind == 'npc'} == set(NPCS)
    with pytest.raises(FrozenInstanceError):
        NPCS['town:merchant'].role = 'changed'


@pytest.mark.parametrize('service', ['forge', 'merchant', 'training'])
def test_interaction_boundary_and_town_only(service):
    game = town(service)
    npc = next(n for n in NPCS.values() if service in n.services)
    game.player.x += npc.interaction_range + .1
    execute(game, Interact(npc.id))
    assert game.active_service is None
    game.player.x -= .1
    execute(game, Interact(npc.id))
    assert game.active_service == service
    game.active_service = None
    game.player.x, game.player.y = (184, 136)
    execute(game, EnterDungeon())
    execute(game, Interact(npc.id))
    assert game.active_service is None


def test_blacksmith_reuses_crafting_and_python_authority():
    game = town('forge'); scriptfall.bind(game)
    item = gear(); game.items.inventory.add(item)
    assert interact_nearest(game.snapshot()) == Interact('town:blacksmith')
    execute(game, Interact('town:blacksmith'))
    scriptfall.player.salvage(item.id); game.tick()
    assert game.crafting.balances['scrap'] == 1
    game.items.inventory.add(gear(2)); game.player.x += 100
    scriptfall.player.salvage(game.items.inventory.items()[0].id); game.tick()
    assert len(game.items.inventory.items()) == 1


@pytest.mark.parametrize('amount', [-1, True, 1.5, MAX_GOLD + 1])
def test_wallet_rejects_invalid_amount(amount):
    wallet = Wallet(10)
    with pytest.raises(ItemError): wallet.gain(amount)
    assert wallet.gold == 10


def test_wallet_gain_spend_insufficient_and_overflow():
    wallet = Wallet(); wallet.gain(30); wallet.spend(20)
    with pytest.raises(ItemError): wallet.spend(11)
    assert wallet.gold == 10
    with pytest.raises(ItemError): Wallet(MAX_GOLD).gain(1)


def test_buy_sell_and_duplicate_sequences():
    game = town(); game.economy.wallet.gain(100)
    execute(game, BuyItem(OFFERS[0].id, 0))
    item = game.items.inventory.items()[0]
    assert game.economy.wallet.gold == 70
    before = fingerprint(game)
    execute(game, BuyItem(OFFERS[0].id, 0))
    assert fingerprint(game) == before
    execute(game, SellItem(item.id, 1))
    assert game.economy.wallet.gold == 70 + sell_price(item)
    before = fingerprint(game)
    execute(game, SellItem(item.id, 2))
    assert fingerprint(game) == before
    assert {'item_bought','item_sold','gold_gained','gold_spent'} <= {e.type for e in game.events.views()}


def test_repeated_merchant_cycles_cannot_generate_gold():
    game = town(); game.economy.wallet.gain(1000)
    starting_gold = game.economy.wallet.gold
    for _ in range(20):
        sequence = game.economy.sequence
        execute(game, BuyItem(OFFERS[0].id, sequence))
        item = game.items.inventory.items()[0]
        execute(game, SellItem(item.id, sequence + 1))
        assert not game.items.inventory.items()
        assert game.economy.wallet.gold == starting_gold - game.economy.sequence // 2 * (30 - sell_price(item))
    # The inverse order also requires an already owned item and its sale cannot
    # fund a new copy at this fixed offer price.
    owned = gear(900); game.items.inventory.add(owned)
    before = game.economy.wallet.gold
    execute(game, SellItem(owned.id, game.economy.sequence))
    execute(game, BuyItem(OFFERS[0].id, game.economy.sequence))
    assert game.economy.wallet.gold == before + sell_price(owned) - 30


@pytest.mark.parametrize('failure', ['insufficient', 'full', 'offer', 'location', 'dungeon', 'dead'])
def test_buy_failure_never_partially_mutates(failure):
    game = town(); game.economy.wallet.gain(100)
    offer = OFFERS[0].id
    if failure == 'insufficient': game.economy.wallet.spend(100)
    if failure == 'full': game.items.inventory.capacity = 0
    if failure == 'offer': offer = 'unknown'
    if failure == 'location': game.player.x += 40
    if failure == 'dungeon':
        game.player.x, game.player.y = (184, 136)
        execute(game, EnterDungeon())
    if failure == 'dead': game.player.hp = 0
    before = fingerprint(game)
    execute(game, BuyItem(offer, 0))
    assert fingerprint(game) == before


def test_equipped_and_foreign_items_cannot_be_sold():
    game = town(); item = gear(); game.items.inventory.add(item)
    execute(game, EquipItem(item.id))
    for item_id in (item.id, 'foreign'):
        before = fingerprint(game)
        execute(game, SellItem(item_id, 0))
        assert fingerprint(game) == before
    assert game.items.equipment.items()[0][1] == item


def test_persistence_failure_rolls_back_inventory_gold_sequence(tmp_path, monkeypatch):
    app = Application.open(tmp_path/'save.db', log=lambda _: None)
    game = app.simulation; game.player.x, game.player.y = NPCS['town:merchant'].position
    game.economy.wallet.gain(100); assert app.save()
    before = fingerprint(game); disk = app.repository.load()
    save_attempts = []
    def fail(state, **kwargs):
        save_attempts.append(state)
        raise PersistenceError('forced transaction failure')
    with monkeypatch.context() as patch:
        patch.setattr(app.repository, 'save', fail)
        execute(game, BuyItem(OFFERS[0].id, 0))
    assert len(save_attempts) == 1
    assert fingerprint(game) == before
    assert app.repository.load() == disk
    execute(game, BuyItem(OFFERS[0].id, 0))
    saved = app.capture(); app.close()
    app = Application.open(tmp_path/'save.db', log=lambda _: None)
    assert logical_snapshot(app.capture()) == logical_snapshot(saved)
    assert app.simulation.items.wallet is app.simulation.economy.wallet
    app.close()


def test_gold_shared_pickup_capacity_range_and_python_parity():
    game = town(); scriptfall.bind(game)
    drop = Gold('gold-test', 7)
    game.items.place(drop, (game.player.x + 25, game.player.y))
    game.items.inventory.capacity = 0
    execute(game, PickupItem(drop.id))
    assert game.economy.wallet.gold == 0
    game.player.x += 1
    assert pickup_nearest(game.snapshot()) == PickupItem(drop.id)
    facts = scriptfall.world.gold_drops()
    assert isinstance(facts[0], GoldView)
    with pytest.raises(ValueError): scriptfall.player.compare(facts[0].id)
    assert scriptfall.world.items() == ()  # equipment-affix filters never see currency
    scriptfall.player.pickup(facts[0]); game.tick()
    assert scriptfall.player.gold == 7 and not game.items.ground
    execute(game, PickupItem(drop.id))
    assert scriptfall.player.gold == 7


def test_monster_gold_deterministic_without_changing_equipment_stream():
    games = [Simulation(seed=123) for _ in range(2)]
    for game in games:
        monster = game.enemies[0]
        game.items.monster_died(monster)
        before = tuple(game.items.ground.items())
        game.items.monster_died(monster)
        assert tuple(game.items.ground.items()) == before
    assert games[0].items.ground_views() == games[1].items.ground_views()
    assert any(isinstance(g.item, Gold) for g in games[0].items.ground.values())
    control = Simulation(seed=123)
    control.items.drop_from_table(control.items.loot_table, 1, (200,55), 'control')
    assert games[0].items.rng.getstate() == control.items.rng.getstate()


def test_permanent_dummy_unlimited_no_rewards_reset():
    game = town('training')
    assert len(game.enemies) == 1
    execute(game, Interact('town:dummy'))
    execute(game, Attack(game.enemies[0].id))
    for _ in range(700): game.tick()
    assert game.training.view.active and game.training.view.duration > 10
    assert game.training.view.damage > 0
    assert game.enemies[0].hp == game.enemies[0].max_hp
    assert not game.items.ground and game.economy.wallet.gold == 0
    assert game.progression.xp == 0 and game.world.run == 0
    assert not {'xp_gained','gold_gained','item_dropped','enemy_died'} & {e.type for e in game.events.views()}
    execute(game, Interact('town:dummy'))
    assert game.training.view.damage == 0


def test_merchant_data_and_readonly_python_facts():
    game = town(); scriptfall.bind(game)
    assert scriptfall.world.merchant_offers() == OFFERS
    assert len({o.id for o in OFFERS}) == len(OFFERS)
    assert all(type(o.price) is int and o.price > 0 for o in OFFERS)
    with pytest.raises(AttributeError): scriptfall.player.gold = 100
    with pytest.raises(FrozenInstanceError): OFFERS[0].price = 0


def test_v02_schema6_and_derived_schema5_migrate_without_item_changes():
    from tools.economy_migrations import validate
    migrations = validate(None)['migrations']
    assert [(row['source_schema'], row['fixture_scope']) for row in migrations] == [
        (5, 'synthetic_downgrade'), (6, 'source_generated')]


def test_merchant_panel_confirmation_routes_authoritative_commands():
    import pygame
    from scriptfall.ui.services import TownServicePanel
    game = town(); panel = TownServicePanel()
    execute(game, interact_nearest(game.snapshot()))
    panel.sync(game.snapshot())
    assert panel.service == 'merchant' and panel.open
    enter = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN)
    panel.handle(enter, game.snapshot(), game.commands.submit)
    assert game.commands.pending() == ()
    panel.handle(enter, game.snapshot(), game.commands.submit)
    assert game.commands.drain() == (BuyItem(OFFERS[0].id, 0),)
    execute(game, BuyItem(OFFERS[0].id, 0)); panel.sync(game.snapshot())
    assert panel.error == 'insufficient Gold'
    game.economy.wallet.gain(100)
    execute(game, BuyItem(OFFERS[0].id, 0))
    panel.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RIGHT), game.snapshot(), game.commands.submit)
    panel.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_DOWN), game.snapshot(), game.commands.submit)
    panel.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE), game.snapshot(), game.commands.submit)
    for _ in range(2): panel.handle(enter, game.snapshot(), game.commands.submit)
    from scriptfall.game.commands import ExecuteItemBatch
    from scriptfall.game.item_safety import preview_batch
    assert game.commands.drain() == (ExecuteItemBatch(preview_batch(game.snapshot(), 'sell', (game.items.inventory.items()[0].id,))),)
    panel.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE), game.snapshot(), game.commands.submit)
    panel.sync(game.snapshot())
    assert not panel.open


def test_gold_blocked_geometry_and_no_dummy_drop_even_when_called_directly():
    game = town()
    game.items.monster_died(game.enemies[0])
    assert not game.items.ground
    game.items.place(Gold('unknown-drop', 5), (game.player.x + 150, game.player.y))
    execute(game, PickupItem('unknown-drop'))
    assert game.economy.wallet.gold == 0


def test_sell_save_failure_restores_exact_inventory_positions(tmp_path, monkeypatch):
    app = Application.open(tmp_path/'sale.db', log=lambda _: None)
    game = app.simulation; game.player.x, game.player.y = NPCS['town:merchant'].position
    item = gear(); game.items.inventory.add(item, position=17); assert app.save()
    before = fingerprint(game)
    with monkeypatch.context() as patch:
        patch.setattr(game.economy, 'persist', lambda: False)
        execute(game, SellItem(item.id, 0))
    assert fingerprint(game) == before
    assert app.repository.load().inventory == ((17, item),)
    app.close()
