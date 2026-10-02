"""Economy authority, durable identity, conservative stacks and economy guardrails."""
from dataclasses import replace, FrozenInstanceError
from random import Random
import sqlite3
import pytest
import scriptfall
from scriptfall.application import Application
from scriptfall.game.commands import (BuyItem, SellItem, EnhanceItem, UseConsumable,
    EquipItem, UnequipItem, PickupItem, RerollAffix, ApplyLegendaryPower, SalvageItem)
from scriptfall.game.enhancement import enhancement_cost, enhanced_base_stats, ENHANCEMENT_CAP
from scriptfall.game.consumables import CONSUMABLES
from scriptfall.game.items.generation import generate_item, item_modifiers
from scriptfall.game.items.models import Rarity, ItemView
from scriptfall.game.items.materials import MaterialDrop, MaterialView, MAX_MATERIAL
from scriptfall.game.items.currency import Gold
from scriptfall.game.simulation import Simulation
from scriptfall.game.town import NPCS
from scriptfall.persistence.mappers import logical_snapshot, validate
from scriptfall.persistence import PersistenceError
from scriptfall.ui.input import gameplay_action
from scriptfall.ui.services import TownServicePanel
from scriptfall.ui.enhance import EnhancementPanel


def town(npc='blacksmith'):
    g = Simulation(start='town', seed=123)
    g.player.x, g.player.y = NPCS['town:' + npc].position
    g.economy.wallet.gain(10000)
    g.crafting.balances.update(scrap=100, arcane_dust=100, legendary_essence=10)
    return g


def execute(g, c):
    g.commands.submit(c)
    g.tick()


def gear(g, rarity=Rarity.COMMON, base='iron_sword', seed=1):
    item = generate_item(base, rarity, 10, Random(seed))
    g.items.inventory.add(item, position=17)
    return item


def fingerprint(g):
    return (g.items.inventory.slots(), g.items.equipment.items(), g.items.equipment.revision,
            g.player.stats.derived, g.economy.wallet.gold, g.economy.sequence,
            tuple(g.crafting.balances.items()), tuple(g.consumables.quantities.items()))


@pytest.mark.parametrize('rarity', list(Rarity))
def test_guaranteed_all_levels_all_rarities_preserve_identity(rarity):
    g = town(); original = gear(g, rarity)
    item = original
    for level in range(1, 6):
        cost = enhancement_cost(item)
        gold, materials = g.economy.wallet.gold, dict(g.crafting.balances)
        execute(g, EnhanceItem(item.id, g.economy.sequence))
        item = g.items.inventory.get(item.id)
        assert item.enhancement_level == level
        assert item.id == original.id and item.affixes == original.affixes
        assert item.legendary_power_id == original.legendary_power_id
        assert item.item_level == original.item_level and item.rarity == original.rarity
        assert item.modifiers == item_modifiers(item.base_id, item.affixes, level)
        assert g.economy.wallet.gold == gold - cost.gold
        assert all(g.crafting.balances[m] == materials[m] - q for m, q in cost.materials)
    before = fingerprint(g)
    execute(g, EnhanceItem(item.id, g.economy.sequence))
    assert fingerprint(g) == before


@pytest.mark.parametrize('base', ['iron_sword', 'iron_helmet', 'copper_ring', 'leather_gloves', 'oak_staff'])
def test_base_scaling_is_original_based_and_affixes_unchanged(base):
    g = town(); original = gear(g, Rarity.RARE, base)
    execute(g, EnhanceItem(original.id, 0))
    view = g.snapshot().inventory[0]
    assert view.enhancement_level == 1 and view.name.endswith(' +1')
    assert view.base_stats == enhanced_base_stats(base, 1)
    assert view.affixes == scriptfall.game.items.views.item_view(original).affixes
    assert view.modifiers[len(view.base_stats):] == original.modifiers[len(view.base_stats):]


@pytest.mark.parametrize('failure', ['gold', 'scrap', 'dust', 'foreign', 'location', 'dungeon', 'dead', 'stale', 'save', 'exception'])
def test_enhancement_failures_are_atomic(failure):
    g = town(); item = gear(g)
    if failure == 'dust':
        for _ in range(3): execute(g, EnhanceItem(item.id, g.economy.sequence))
        g.crafting.balances['arcane_dust'] = 0
    if failure == 'gold': g.economy.wallet.spend(g.economy.wallet.gold)
    if failure == 'scrap': g.crafting.balances['scrap'] = 0
    if failure == 'location': g.player.x += 40
    if failure == 'dungeon': g.world.kind = 'dungeon'
    if failure == 'dead': g.player.hp = 0
    if failure == 'save': g.economy.persist = lambda: False
    if failure == 'exception':
        def fail(): raise RuntimeError('disk failure')
        g.economy.persist = fail
    before = fingerprint(g)
    # Call service directly so death recovery cannot disguise the no-mutation guarantee.
    g.economy.execute(g, EnhanceItem('foreign' if failure == 'foreign' else item.id,
                                    g.economy.sequence + (1 if failure == 'stale' else 0)))
    assert fingerprint(g) == before
    assert g.events.views()[-1].type == 'economy_rejected'


def test_equipped_stats_immediate_rollback_and_unequip():
    g = town(); item = gear(g)
    execute(g, EquipItem(item.id))
    before = g.player.stats.derived.attack_power
    execute(g, EnhanceItem(item.id, 0))
    assert g.player.stats.derived.attack_power == pytest.approx(before + .8)
    facts = fingerprint(g)
    g.economy.persist = lambda: False
    execute(g, EnhanceItem(item.id, 1))
    assert fingerprint(g) == facts
    g.economy.persist = lambda: True
    execute(g, UnequipItem('weapon'))
    assert g.items.inventory.get(item.id).enhancement_level == 1
    execute(g, EquipItem(item.id))
    assert g.items.equipment.items()[0][1].enhancement_level == 1


def test_legendary_reroll_apply_and_extraction():
    from scriptfall.game.crafting import reroll_options, salvage_yield
    from scriptfall.game.items.powers import LEGENDARY_POWERS
    g = town(); original = gear(g, Rarity.LEGENDARY)
    execute(g, EnhanceItem(original.id, 0))
    item = g.items.inventory.get(original.id)
    option = reroll_options(item, 0, g.crafting.identity, 0)[0]
    execute(g, RerollAffix(item.id, 0, option.choice, 0))
    item = g.items.inventory.get(item.id)
    assert item.enhancement_level == 1 and item.reroll_count == 1
    assert item.modifiers == item_modifiers(item.base_id, item.affixes, 1)
    power = next(p for p in LEGENDARY_POWERS.values() if p.id != item.legendary_power_id and p.eligible('sword', 10))
    g.crafting.unlocked.add(power.id)
    execute(g, ApplyLegendaryPower(item.id, power.id))
    item = g.items.inventory.get(item.id)
    assert item.enhancement_level == 1 and item.legendary_power_id == power.id
    assert salvage_yield(item) == salvage_yield(original)
    execute(g, SalvageItem(item.id))
    assert not g.items.inventory.items() and power.id in g.crafting.unlocked


@pytest.mark.parametrize('equipped', [False, True])
def test_save_load_enhancement_potions_and_durable_cooldown(tmp_path, equipped):
    path = tmp_path/'save.db'
    app = Application.open(path, new=True, log=lambda _: None)
    g = app.simulation; g.player.x, g.player.y = NPCS['town:blacksmith'].position
    g.economy.wallet.gain(1000); g.crafting.balances['scrap'] = 10
    item = gear(g)
    if equipped: execute(g, EquipItem(item.id))
    execute(g, EnhanceItem(item.id, 0))
    g.player.x, g.player.y = NPCS['town:merchant'].position
    execute(g, BuyItem('health_potion', 1)); execute(g, BuyItem('health_potion', 2))
    g.player.hp = 1
    execute(g, UseConsumable())
    saved = app.capture(); assert app.close()
    app = Application.open(path, log=lambda _: None)
    assert logical_snapshot(app.capture()) == logical_snapshot(saved)
    assert app.state.consumables[0][1] == 1 and app.state.consumables[0][2] > 29
    assert (app.state.equipment if equipped else app.state.inventory)[0][1].enhancement_level == 1
    app.simulation.player.hp = 1
    execute(app.simulation, UseConsumable())
    assert app.simulation.consumables.quantities['health_potion'] == 1
    app.close()


@pytest.mark.parametrize('failure', ['gold', 'cap', 'stale', 'save', 'location'])
def test_potion_purchase_atomic_and_capacity_independent(failure):
    g = town('merchant'); g.items.inventory.capacity = 0
    if failure == 'gold': g.economy.wallet.spend(g.economy.wallet.gold)
    if failure == 'cap': g.consumables.quantities['health_potion'] = 5
    if failure == 'save': g.economy.persist = lambda: False
    if failure == 'location': g.player.x += 40
    before = fingerprint(g)
    execute(g, BuyItem('health_potion', 1 if failure == 'stale' else 0))
    assert fingerprint(g) == before


def test_potion_purchase_stack_and_replays():
    g = town('merchant'); g.items.inventory.capacity = 0
    for n in range(5): execute(g, BuyItem('health_potion', n))
    assert g.consumables.quantities['health_potion'] == 5
    assert g.economy.wallet.gold == 10000 - 75
    before = fingerprint(g)
    execute(g, BuyItem('health_potion', 5)); execute(g, BuyItem('health_potion', 0))
    execute(g, SellItem('health_potion', 5))
    assert fingerprint(g) == before


@pytest.mark.parametrize('location', ['town', 'dungeon', 'training'])
def test_potion_healing_cap_same_manual_python_command(location):
    g = town(); g.world.kind = location
    g.consumables.quantities['health_potion'] = 2
    g.player.hp = g.player.max_hp - 1
    scriptfall.bind(g)
    manual = gameplay_action('use_health_potion')
    scriptfall.player.use_consumable()
    assert g.commands.drain() == (manual,)
    # Execute directly to avoid unrelated combat/recovery.
    g.consumables.execute(g, manual)
    assert g.player.hp == g.player.max_hp and scriptfall.player.potion_count() == 1
    assert scriptfall.player.consumables()[0].remaining_cooldown == 30
    g.player.hp = 1; g.consumables.execute(g, manual)
    assert scriptfall.player.potion_count() == 1 and g.player.hp == 1
    g.consumables.advance(30); g.consumables.execute(g, manual)
    assert g.player.hp == pytest.approx(1 + .3 * g.player.max_hp)
    assert scriptfall.player.potion_count() == 0


@pytest.mark.parametrize('failure', ['empty', 'full', 'dead', 'cooldown', 'unknown', 'save'])
def test_potion_use_no_partial_mutation(failure):
    g = town(); g.player.hp = 1; g.consumables.quantities['health_potion'] = 1
    if failure == 'empty': g.consumables.quantities['health_potion'] = 0
    if failure == 'full': g.player.hp = g.player.max_hp
    if failure == 'dead': g.player.hp = 0
    if failure == 'cooldown': g.consumables.cooldowns['health_potion'] = 1
    if failure == 'save': g.economy.persist = lambda: False
    before = (fingerprint(g), g.player.hp, dict(g.consumables.cooldowns))
    g.consumables.execute(g, UseConsumable('missing' if failure == 'unknown' else 'health_potion'))
    assert (fingerprint(g), g.player.hp, dict(g.consumables.cooldowns)) == before


def test_shared_material_pickup_seed_filter_and_no_xp():
    games = [Simulation(seed=42) for _ in range(2)]
    for g in games:
        monster = g.enemies[0]; monster.elite = 'armored'
        g.items.monster_died(monster)
        scriptfall.bind(g)
        materials = [v for v in g.items.ground_views() if isinstance(v, MaterialView)]
        assert {m.material_id for m in materials} == {'scrap', 'arcane_dust'}
        g.player.x, g.player.y = monster.x, monster.y
        assert all(isinstance(i, ItemView) for i in scriptfall.world.items())
        g.items.inventory.capacity = 0
        for m in scriptfall.world.material_drops(): scriptfall.player.pickup(m)
        g.tick()
        assert g.crafting.balances['scrap'] == 2 and g.crafting.balances['arcane_dust'] == 1
        assert g.progression.xp == 0
        before = dict(g.crafting.balances)
        for m in materials: execute(g, PickupItem(m.id))
        assert g.crafting.balances == before
    assert games[0].items.ground_views() == games[1].items.ground_views()
    assert games[0].items.rng.getstate() == games[1].items.rng.getstate()


def test_material_overflow_and_salvage_no_refund_loop():
    g = town(); item = gear(g)
    g.crafting.balances['scrap'] = MAX_MATERIAL
    drop = MaterialDrop('material', 'scrap', 1); g.items.place(drop, (g.player.x, g.player.y))
    execute(g, PickupItem(drop.id))
    assert drop.id in g.items.ground and g.crafting.balances['scrap'] == MAX_MATERIAL
    before = fingerprint(g); execute(g, SalvageItem(item.id)); assert fingerprint(g) == before
    g.crafting.balances['scrap'] = 10
    execute(g, EnhanceItem(item.id, 0)); execute(g, SalvageItem(item.id))
    assert g.crafting.balances['scrap'] == 9


def test_buy_enhance_sell_is_loss_and_no_free_rounding():
    from scriptfall.game.economy import OFFERS, sell_price
    g = town('merchant'); before = g.economy.wallet.gold
    execute(g, BuyItem(OFFERS[0].id, 0)); item = g.items.inventory.items()[0]
    g.player.x, g.player.y = NPCS['town:blacksmith'].position
    execute(g, EnhanceItem(item.id, 1)); upgraded = g.items.inventory.get(item.id)
    assert sell_price(upgraded) == sell_price(item)
    g.player.x, g.player.y = NPCS['town:merchant'].position
    execute(g, SellItem(item.id, 2))
    assert g.economy.wallet.gold < before
    assert enhancement_cost(item).gold > 0 and all(q >= 0 for _, q in enhancement_cost(item).materials)


def test_blacksmith_preview_and_confirmation():
    import pygame
    g = town(); item = gear(g); p = EnhancementPanel()
    c, lines = p.preview(g.snapshot())
    assert c == EnhanceItem(item.id, 0)
    assert any('->' in line for line in lines) and any('Gold:' in line for line in lines)
    assert any('Requirements satisfied' in line for line in lines)
    enter = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN)
    p.handle(enter, g.snapshot(), g.commands.submit); assert not g.commands.pending()
    p.handle(enter, g.snapshot(), g.commands.submit); assert g.commands.drain() == (c,)


@pytest.mark.parametrize('bad', [-1, 6, True, 1.5])
def test_invalid_enhancement_persistence_rejected(tmp_path, bad):
    app = Application.open(tmp_path/'invalid.db', log=lambda _: None)
    item = gear(app.simulation)
    state = replace(app.capture(), inventory=((17, replace(item, enhancement_level=bad)),))
    with pytest.raises(PersistenceError): validate(state)
    app.close()


def test_schema7_forward_migration_preserves_gold_items_and_provenance(tmp_path):
    from scriptfall.persistence.database import Database
    from scriptfall.persistence.migrations import MIGRATIONS
    from scriptfall.persistence.schema_v2 import SchemaVersion
    from sqlalchemy import text
    path = tmp_path/'schema7.db'
    # Make a populated latest fixture, then remove only enhancement/consumable columns to form a genuine schema-7 layout.
    app = Application.open(path, new=True, log=lambda _: None)
    gear(app.simulation, Rarity.RARE); app.simulation.economy.wallet.gain(87)
    saved = app.capture(); app.close()
    with sqlite3.connect(path) as db:
        db.execute('DROP TABLE stash_slots')  # schema 15 is absent from this historical fixture
        db.execute('DROP TABLE build_presets')
        db.execute('ALTER TABLE characters DROP COLUMN attribute_allocations_json')
        db.execute('ALTER TABLE characters DROP COLUMN paragon_json')
        db.execute('ALTER TABLE item_instances DROP COLUMN set_id')
        db.execute('ALTER TABLE item_instances DROP COLUMN set_piece_id')
        db.execute('ALTER TABLE item_instances DROP COLUMN enhancement_level')
        db.execute('ALTER TABLE characters DROP COLUMN consumables_json')
        db.execute('UPDATE schema_version SET version=7')
    app = Application.open(path, log=lambda _: None)
    assert app.state.inventory == saved.inventory and app.state.gold == 87
    assert app.state.consumables == (('health_potion', 0, 0.),)
    assert app.state.inventory[0][1].enhancement_level == 0
    app.close()
    with sqlite3.connect(path) as db:
        from scriptfall.persistence.migrations import CURRENT_VERSION
        assert db.execute('SELECT version FROM schema_version').fetchone()[0] == CURRENT_VERSION
        assert not db.execute('PRAGMA foreign_key_check').fetchall()
