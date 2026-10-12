"""Canonical pickup and detached ground presentation contracts, isolated fixtures."""
from dataclasses import FrozenInstanceError, replace
from random import Random
import pytest
from scriptfall.game.simulation import Simulation
from scriptfall.game.commands import PickupItem
from scriptfall.game.items.currency import Gold
from scriptfall.game.items.materials import MaterialDrop
from scriptfall.game.items.generation import generate_item
from scriptfall.game.items.models import Rarity
from scriptfall.persistence.mappers import Preferences
from scriptfall.ui.input import pickup_nearest


def item(seed=1, rarity=Rarity.COMMON):
    return generate_item('iron_sword', rarity, 10, Random(seed))


def scan(g):
    g._auto_loot_elapsed = .25
    g.auto_loot_scan()


def place(g, value, offset=0):
    g.items.place(value, (g.player.x + offset, g.player.y))


@pytest.mark.parametrize('rarity', list(Rarity))
def test_rarity_filter_preserves_world_rng_and_explicit_pickup(rarity):
    g = Simulation(start='town')
    value = item(rarity=rarity)
    place(g, value)
    before = g.rng.getstate()
    assert pickup_nearest(g.snapshot()).item_id == value.id
    g.configure_loot(replace(Preferences(), **{'loot_show_' + str(rarity).lower(): False}))
    assert pickup_nearest(g.snapshot()) is None
    assert [v.id for v in g.snapshot().ground_items] == [value.id]
    assert g.rng.getstate() == before
    g._command(PickupItem(value.id))
    assert g.items.inventory.get(value.id) == value


@pytest.mark.parametrize('category,value', [('gold', Gold('gold', 7)), ('materials', MaterialDrop('mat', 'scrap', 3))])
def test_categories_are_independent_of_filter(category, value):
    g = Simulation(start='town')
    place(g, value)
    scan(g)
    assert value.id in g.items.ground
    g.configure_loot(replace(Preferences(), auto_loot=True, **{'loot_show_' + category: False}))
    scan(g)
    assert value.id not in g.items.ground
    assert g.economy.wallet.gold == (7 if category == 'gold' else 0)
    assert g.crafting.balances['scrap'] == (3 if category == 'materials' else 0)
    scan(g)
    assert g.economy.wallet.gold == (7 if category == 'gold' else 0)


@pytest.mark.parametrize('distance,expected', [(24, True), (24.001, False)])
def test_radius(distance, expected):
    g = Simulation(start='town')
    g.configure_loot(replace(Preferences(), auto_loot=True))
    place(g, Gold('gold', 1), distance)
    scan(g)
    assert ('gold' not in g.items.ground) == expected


def test_fog_and_reveal_are_separate(monkeypatch):
    g = Simulation(start='town')
    place(g, Gold('gold', 1))
    g.configure_loot(replace(Preferences(), auto_loot=True))
    monkeypatch.setattr(g.world, 'visible', lambda *args: False)
    scan(g)
    assert 'gold' in g.items.ground
    monkeypatch.setattr(g.world, 'known', lambda *args: False)
    assert not g.snapshot().ground_items


def test_full_inventory_no_spam_other_categories_continue():
    g = Simulation(start='town')
    for seed in range(g.items.inventory.capacity):
        g.items.inventory.add(item(seed))
    dropped = item(500)
    place(g, dropped)
    place(g, Gold('gold', 9))
    g.configure_loot(replace(Preferences(), auto_loot=True, loot_auto_common=True))
    before = len(g.logs)
    for _ in range(100):
        scan(g)
    assert g.items.ground[dropped.id].item == dropped
    assert g.economy.wallet.gold == 9
    assert len(g.logs) == before
    assert 'full' in g.auto_loot_status
    g.items.inventory.remove(item(0).id)
    scan(g)
    assert g.items.inventory.get(dropped.id) == dropped


@pytest.mark.parametrize('manual_first', [True, False])
def test_manual_auto_contention(manual_first):
    g = Simulation(start='town')
    dropped = item()
    place(g, dropped)
    g.configure_loot(replace(Preferences(), auto_loot=True, loot_auto_common=True))
    if manual_first:
        g._command(PickupItem(dropped.id))
    scan(g)
    g._command(PickupItem(dropped.id))
    scan(g)
    assert g.items.inventory.items() == (dropped,)
    assert g.events.count('item_picked_up') == 1


def test_identity_protection_and_set_rule():
    g = Simulation(start='town')
    # Membership metadata determines policy; no tooltip parsing.
    from scriptfall.game.items.sets import EQUIPMENT_SETS, generate_set_piece
    definition = EQUIPMENT_SETS['stormforged']
    value = replace(generate_set_piece(definition.id, definition.pieces[0].id, 37, Random(1300)),
                    enhancement_level=3, protected=True)
    from scriptfall.game.items.views import item_view
    view = item_view(value)
    g.configure_loot(replace(Preferences(), loot_show_common=False))
    assert g.loot_filter.allows(view)
    g.configure_loot(replace(Preferences(), loot_show_set=False))
    assert not g.loot_filter.allows(view)
    place(g, value)
    g.configure_loot(replace(Preferences(), auto_loot=True, loot_auto_set=True))
    scan(g)
    assert g.items.inventory.items() == (value,)
    assert not any(v.item for v in g.items.equipment.views())
    assert not g.items.stash.items()


def test_immutable_observations():
    g = Simulation()
    with pytest.raises(FrozenInstanceError):
        g.snapshot().loot_filter.common = False
    with pytest.raises(FrozenInstanceError):
        g.snapshot().auto_loot_policy.gold = False


def test_settings_round_trip_global_scope_and_restart(tmp_path):
    from scriptfall.application import Application
    app = Application.open(tmp_path/'isolated.db', log=lambda _: None)
    preferences = replace(app.preferences, loot_show_common=False, auto_loot=True, loot_auto_rare=True)
    app.set_preferences(presentation=preferences)
    identity = app.state.character_id
    assert app.close()
    app = Application.open(tmp_path/'isolated.db', character_id=identity, log=lambda _: None)
    assert app.preferences == preferences
    assert app.simulation.auto_loot_enabled
    app.restart()
    assert app.simulation.auto_loot_policy.rare
    assert app.close()


def test_bounded_dense_scans_and_world_replacement():
    g = Simulation(start='town')
    g.configure_loot(replace(Preferences(), auto_loot=True))
    for n in range(1000):
        place(g, Gold(str(n), 1))
    scan(g)
    assert 0 < g.economy.wallet.gold <= 64
    for _ in range(50):
        scan(g)
    assert not g.items.ground and g.economy.wallet.gold == 1000
    assert not g.items.pickup_schedule
    g.items.ground = {}
    place(g, Gold('new', 1))
    scan(g)
    assert g.economy.wallet.gold == 1001

@pytest.mark.parametrize('rarity', list(Rarity))
def test_equipment_policy_is_explicit(rarity):
    g = Simulation(start='town')
    dropped = item(rarity=rarity)
    place(g, dropped)
    g.configure_loot(replace(Preferences(), auto_loot=True))
    scan(g)
    assert dropped.id in g.items.ground
    g.configure_loot(replace(Preferences(), auto_loot=True, **{'loot_auto_' + str(rarity).lower(): True}))
    scan(g)
    assert g.items.inventory.get(dropped.id) == dropped


def test_failed_deferred_save_retains_once_only_live_ownership(tmp_path, monkeypatch):
    from scriptfall.application import Application
    from scriptfall.persistence import PersistenceError
    app = Application.open(tmp_path/'isolated.db', log=lambda _: None)
    app.set_preferences(presentation=replace(app.preferences, auto_loot=True))
    original = app.repository.save
    def fail(*args, **kwargs):
        raise PersistenceError('fixture save failure')
    monkeypatch.setattr(app.repository, 'save', fail)
    place(app.simulation, Gold('gold', 11))
    for _ in range(90):
        app.tick()
    assert app.simulation.economy.wallet.gold == 11
    assert 'gold' not in app.simulation.items.ground
    assert app.pending_save
    assert app.simulation.events.count('gold_gained') == 1
    monkeypatch.setattr(app.repository, 'save', original)
    assert app.save()
    assert app.close()
    app = Application.open(tmp_path/'isolated.db', log=lambda _: None)
    assert app.simulation.economy.wallet.gold == 11
    assert app.close()


def test_disabled_categories_and_bounded_cadence():
    g = Simulation(start='town')
    place(g, Gold('gold', 1))
    g.configure_loot(replace(Preferences(), auto_loot=True, loot_auto_gold=False))
    for _ in range(20):
        scan(g)
    assert 'gold' in g.items.ground
    g.configure_loot(replace(Preferences(), auto_loot=True))
    g._auto_loot_elapsed = .249
    g.auto_loot_scan()
    assert 'gold' in g.items.ground
    scan(g)
    assert not g.items.ground


def test_undiscovered_nearby_drop_not_auto_collected(monkeypatch):
    g = Simulation(start='town')
    place(g, Gold('gold', 1))
    g.configure_loot(replace(Preferences(), auto_loot=True))
    monkeypatch.setattr(g.world, 'known', lambda *args: False)
    scan(g)
    assert 'gold' in g.items.ground
    assert not g.snapshot().ground_items


@pytest.mark.parametrize('set_id', tuple(__import__('scriptfall.game.items.sets', fromlist=['EQUIPMENT_SETS']).EQUIPMENT_SETS))
def test_real_set_identity(set_id):
    from scriptfall.game.items.sets import EQUIPMENT_SETS, generate_set_piece
    g = Simulation(start='town')
    definition = EQUIPMENT_SETS[set_id]
    value = generate_set_piece(set_id, definition.pieces[0].id, 37, Random(1300))
    value = replace(value, enhancement_level=2)
    place(g, value)
    g.configure_loot(replace(Preferences(), auto_loot=True, loot_auto_set=True, loot_show_common=False, loot_show_rare=False))
    assert g.loot_filter.allows(g.snapshot().ground_items[0])
    scan(g)
    assert g.items.inventory.get(value.id) == value
    assert not value.protected

@pytest.mark.parametrize('power_id', tuple(__import__('scriptfall.game.items.powers', fromlist=['LEGENDARY_POWERS']).LEGENDARY_POWERS))
def test_legendary_exact_rolls_off_class_pickup(power_id):
    from scriptfall.game.items.powers import LEGENDARY_POWERS
    definition = LEGENDARY_POWERS[power_id]
    g = Simulation(start='town')
    # Acquisition is legal even if the carried power cannot be equipped by this class.
    value = replace(generate_item('copper_ring', Rarity.LEGENDARY, 37, Random(1300),
                                  class_id=definition.class_id, power_weights=((power_id, 1),)),
                    enhancement_level=2)
    place(g, value)
    g.configure_loot(replace(Preferences(), auto_loot=True, loot_auto_legendary=True,
                            loot_show_common=False, loot_show_magic=False, loot_show_rare=False))
    assert g.loot_filter.allows(g.snapshot().ground_items[0])
    scan(g)
    assert g.items.inventory.get(value.id) == value
    assert not value.protected


def test_public_runtime_can_read_frozen_policies(tmp_path):
    from scriptfall.scripting.runtime import ScriptRuntime
    g = Simulation(start='town')
    import scriptfall
    scriptfall.bind(g)
    path = tmp_path/'player.py'
    path.write_text('from scriptfall import player\ndef update():\n    assert player.loot_filter.common\n    assert player.auto_loot_policy.gold\n    assert not player.auto_loot_enabled\n')
    runtime = ScriptRuntime(path, g.logs.append)
    runtime.update()
    assert not runtime.last_error
    assert runtime.executions == 1
    assert not g.commands.drain()


def test_manual_settings_all_rules_reachable():
    import pygame
    from scriptfall.ui.settings import SettingsPanel, OPTIONS
    from scriptfall.ui.bindings import KEYMAP
    panel = SettingsPanel()
    panel.open = True
    preferences = Preferences()
    for index, (name, _) in enumerate(OPTIONS):
        if not name.startswith('loot_') and name != 'auto_loot':
            continue
        panel.selected = index
        handled, changed = panel.handle(pygame.event.Event(pygame.KEYDOWN, key=KEYMAP.key('increase', 'settings')), preferences)
        assert handled
        assert getattr(changed, name) is True  # Right / On has an explicit destination.
        handled, changed = panel.handle(pygame.event.Event(pygame.KEYDOWN, key=KEYMAP.key('decrease', 'settings')), changed)
        assert handled and getattr(changed, name) is False
        handled, changed = panel.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN), changed)
        assert handled and getattr(changed, name) is True  # Enter still toggles.
        assert all(getattr(changed, other) == getattr(preferences, other) for other, _ in OPTIONS if other != name)
