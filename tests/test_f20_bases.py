"""F20 static content through canonical generation, services and persistence."""
from dataclasses import replace
import os
from random import Random
import subprocess
import sys
from uuid import uuid5, NAMESPACE_DNS

import pytest
from scriptfall.application import Application
from scriptfall.game.commands import (DepositItem, WithdrawItem, EquipItem, UnequipItem,
    EnhanceItem, RerollAffix, SellItem, SalvageItem, SetItemProtected, ExecuteItemBatch)
from scriptfall.game.crafting import reroll_options, salvage_yield
from scriptfall.game.economy import OFFERS, sell_price
from scriptfall.game.enhancement import enhanced_item, enhancement_cost, enhanced_base_stats
from scriptfall.game.item_safety import preview_batch, execute_batch
from scriptfall.game.items.definitions import BASE_ITEMS
from scriptfall.game.items.generation import generate_item, item_modifiers
from scriptfall.game.items.loot import BASIC_LOOT, LOOT_PROFILES, roll_loot
from scriptfall.game.items.models import Rarity
from scriptfall.game.items.organization import organized_items
from scriptfall.game.items.powers import LEGENDARY_POWERS
from scriptfall.game.items.sets import EQUIPMENT_SETS
from scriptfall.game.items.slots import EquipmentSlot
from scriptfall.game.items.views import item_view
from scriptfall.game.simulation import Simulation
from scriptfall.game.town import NPCS
from scriptfall.persistence.mappers import Preferences
from scriptfall.ui.items import comparison_data, modifier_label, ItemPanel

PAIRS = {
    'balanced_sword': 'iron_sword', 'warding_focus': 'arcane_focus',
    'padded_chest': 'plate_chest', 'duelist_gloves': 'leather_gloves',
    'guard_ring': 'copper_ring', 'flow_amulet': 'silver_amulet',
}


def gear(base, rarity=Rarity.RARE, level=20):
    return generate_item(base, rarity, level, Random(20))


def near(g, npc):
    g.player.x, g.player.y = NPCS['town:' + npc].position


@pytest.mark.parametrize('base', PAIRS)
@pytest.mark.parametrize('level', [1, 20, 67])
@pytest.mark.parametrize('rarity', list(Rarity))
def test_content_generation_and_affix_contract(base, level, rarity):
    definition = BASE_ITEMS[base]
    assert definition.required_level == 1
    item = gear(base, rarity, level)
    assert item == gear(base, rarity, level)
    assert item.base_id == base and item.item_level == level
    assert item.modifiers == item_modifiers(base, item.affixes)
    # Same type/level/rarity/seed means the affix pipeline is unchanged.
    old = gear(PAIRS[base], rarity, level)
    assert item.affixes == old.affixes
    assert item.legendary_power_id == old.legendary_power_id
    if rarity == Rarity.LEGENDARY:
        assert LEGENDARY_POWERS[item.legendary_power_id].eligible(definition.item_type, level)
    with pytest.raises(ValueError):
        gear(base, rarity, 0)


def test_exact_additions_distribution_and_set_isolation():
    assert tuple(BASE_ITEMS)[20:] == tuple(PAIRS)
    assert len({BASE_ITEMS[id].equipment_slot for id in PAIRS}) == 6
    assert set(PAIRS).isdisjoint(p.base_id for s in EQUIPMENT_SETS.values() for p in s.pieces)
    assert {id for id, weight in BASIC_LOOT.base_item_weights if weight} == set(BASE_ITEMS)
    assert all(id not in PAIRS for id in (o.base_id for o in OFFERS))
    for name, (table, count) in LOOT_PROFILES.items():
        assert table.base_item_weights == BASIC_LOOT.base_item_weights
    rng = Random(2020)
    items = [roll_loot(BASIC_LOOT, rng) for _ in range(2000)]
    assert set(PAIRS) <= {i.base_id for i in items}
    replay = Random(2020)
    assert items == [roll_loot(BASIC_LOOT, replay) for _ in items]


@pytest.mark.parametrize('base', PAIRS)
def test_services_ownership_protection_and_failed_enhancement(base):
    g = Simulation(start='town')
    original = gear(base)
    g.items.inventory.add(original, position=17)
    g._command(SetItemProtected(original.id, True, g.character_id))
    g.economy.wallet.gain(10000)
    g.crafting.balances.update(scrap=100, arcane_dust=100)
    near(g, 'blacksmith')
    before = (g.items.inventory.slots(), g.economy.wallet.gold, dict(g.crafting.balances))
    g.economy.persist = lambda: False
    g._command(EnhanceItem(original.id, g.economy.sequence))
    assert before == (g.items.inventory.slots(), g.economy.wallet.gold, dict(g.crafting.balances))
    g.economy.persist = lambda: True
    for level in range(1, 6):
        expected = enhanced_item(g.items.inventory.get(original.id))
        g._command(EnhanceItem(original.id, g.economy.sequence))
        assert g.items.inventory.get(original.id) == expected
        assert expected.enhancement_level == level
        assert expected.protected
        assert expected.modifiers == item_modifiers(base, original.affixes, level)
    enhanced = g.items.inventory.get(original.id)
    g._command(EnhanceItem(original.id, g.economy.sequence))
    assert g.items.inventory.get(original.id) == enhanced
    choices = reroll_options(enhanced, 0, g.crafting.identity, g.crafting.sequence)
    assert choices
    g._command(SetItemProtected(original.id, True, g.character_id))
    g._command(RerollAffix(original.id, 0, 0, g.crafting.sequence))
    changed = g.items.inventory.get(original.id)
    assert changed.base_id == base and changed.protected and changed.enhancement_level == 5
    assert changed.affixes[0].definition_id == choices[0].affix.id
    assert changed.modifiers == item_modifiers(base, changed.affixes, 5)
    g._command(EquipItem(original.id))
    assert g.items.equipment.items()[0][1] == changed
    g._command(UnequipItem(BASE_ITEMS[base].equipment_slot))
    near(g, 'stash')
    g._command(DepositItem(original.id, g.character_id))
    assert g.items.stash.get(original.id) == changed
    g._command(WithdrawItem(original.id, g.character_id))
    for action, command, npc in [('sell', SellItem(original.id, g.economy.sequence), 'merchant'),
                                  ('salvage', SalvageItem(original.id), 'blacksmith')]:
        near(g, npc)
        quote = preview_batch(g.snapshot(), action, (original.id,))
        assert not quote.executable
        g._command(command)
        assert g.items.inventory.get(original.id) == changed
    g._command(SetItemProtected(original.id, False, g.character_id))
    near(g, 'merchant')
    quote = preview_batch(g.snapshot(), 'sell', (original.id,))
    assert quote.executable
    assert quote.rows[0].item.base_id == base
    assert quote.rows[0].item.name == item_view(changed).name
    assert quote.rows[0].warning == 'Enhanced +5'
    old_gold = g.economy.wallet.gold
    assert execute_batch(g, ExecuteItemBatch(quote)).success
    assert g.economy.wallet.gold == old_gold + sell_price(changed)
    other = replace(changed, id='salvage-' + base, protected=False)
    g.items.inventory.add(other)
    near(g, 'blacksmith')
    quote = preview_batch(g.snapshot(), 'salvage', (other.id,))
    before_materials = dict(g.crafting.balances)
    assert execute_batch(g, ExecuteItemBatch(quote)).success
    assert all(g.crafting.balances[m] == before_materials[m] + q for m, q in salvage_yield(other).items())


@pytest.mark.parametrize('base', PAIRS)
@pytest.mark.parametrize('rarity', list(Rarity))
def test_filter_autoloot_search_comparison_and_economy(base, rarity):
    g = Simulation(start='town')
    item = gear(base, rarity)
    view = item_view(item)
    assert view.base_name == BASE_ITEMS[base].name and view.slot == BASE_ITEMS[base].equipment_slot
    assert view.base_stats == enhanced_base_stats(base)
    assert all(modifier_label(m) for m in view.base_stats)
    for sort in ('name', 'rarity', 'level'):
        assert organized_items((view,), sort=sort, text=view.base_name.lower(), rarity=rarity, slot=view.slot) == (view,)
    if view.slot == EquipmentSlot.RING_1:
        assert organized_items((view,), slot=EquipmentSlot.RING_2) == (view,)
    g.items.place(item, (g.player.x, g.player.y))
    key = str(rarity).lower()
    g.configure_loot(replace(Preferences(), auto_loot=True, **{'loot_show_' + key: False, 'loot_auto_' + key: False}))
    assert not g.snapshot().loot_filter.allows(view)
    g._auto_loot_elapsed = .25; g.auto_loot_scan()
    assert item.id in g.items.ground
    g.configure_loot(replace(Preferences(), auto_loot=True, **{'loot_auto_' + key: True}))
    g._auto_loot_elapsed = .25; g.auto_loot_scan()
    assert g.items.inventory.get(item.id) == item
    assert not g.items.stash.items() and not g.items.equipment.items() and not item.protected
    old = replace(gear(PAIRS[base], rarity), id=str(uuid5(NAMESPACE_DNS, 'old-' + base)))
    g.items.inventory.add(old)
    g._command(EquipItem(old.id))
    slot, current, delta = comparison_data(g.snapshot(), view, view.slot)
    assert current.base_id == PAIRS[base]
    assert any(v < 0 for v in delta.values()) and any(v > 0 for v in delta.values())
    assert sell_price(item) == sell_price(old)
    assert salvage_yield(item) == salvage_yield(old)
    assert enhancement_cost(item) == enhancement_cost(old)


@pytest.mark.parametrize('rarity', list(Rarity))
def test_fresh_process_exact_save_restore_all_locations(tmp_path, rarity):
    import pickle
    path = tmp_path / 'f20.db'
    app = Application.open(path, log=lambda _: None)
    g = app.simulation
    values = []
    for n, base in enumerate(PAIRS):
        item = replace(enhanced_item(gear(base, rarity)), protected=True, id=str(uuid5(NAMESPACE_DNS, base)))
        values.append(item)
        if n < 2:
            g.items.inventory.add(item, position=n + 9)
        elif n < 4:
            g.items.stash.add(item, position=n + 11)
        else:
            g.items.inventory.add(item)
            g._command(EquipItem(item.id))
    expected = (g.items.inventory.slots(), g.items.stash.slots(), g.items.equipment.items())
    assert app.close()
    payload = tmp_path / 'expected.pkl'
    payload.write_bytes(pickle.dumps(expected))
    code = '''import pickle,sys
from pathlib import Path
from scriptfall.application import Application
app=Application.open(Path(sys.argv[1]),log=lambda _:None)
g=app.simulation
assert (g.items.inventory.slots(),g.items.stash.slots(),g.items.equipment.items()) == pickle.loads(Path(sys.argv[2]).read_bytes())
assert app.close()
'''
    result = subprocess.run([sys.executable, '-c', code, str(path), str(payload)],
        env=dict(os.environ, PYTHONPATH='src'), capture_output=True, text=True)
    assert result.returncode == 0, result.stderr


@pytest.mark.parametrize('base', PAIRS)
def test_tooltip_draw_preserves_base_affix_and_enhancement_labels(base, monkeypatch):
    import pygame
    g = Simulation(start='town')
    item = enhanced_item(gear(base))
    g.items.inventory.add(item)
    labels = []
    pygame.font.init()
    delegate = pygame.font.Font(None, 12)
    class RecordingFont:
        def render(self, label, *args):
            labels.append(label)
            return delegate.render(label, *args)
        def size(self, label):
            return delegate.size(label)
        def get_linesize(self):
            return delegate.get_linesize()
    font = RecordingFont()
    monkeypatch.setattr('scriptfall.ui.fonts.ui_font', lambda *args: font)
    panel = ItemPanel(open=True, selected_id=item.id)
    surface = pygame.Surface((480,270))
    state = g.snapshot()
    panel.draw(surface,state,font)
    # The complete facts now live in a scrollable detail region. Inspect every
    # page and retain the exact base/affix/enhancement assertions below.
    for _ in range(len(panel.detail_lines(state))):
        panel.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_PAGEDOWN), state, g.commands.submit)
        panel.draw(surface,state,font)
    assert BASE_ITEMS[base].name in labels
    assert f'{BASE_ITEMS[base].equipment_slot} | Base +1' in labels
    assert 'AFFIXES' in labels and 'TOTAL ITEM STATS' in labels
    assert all(modifier_label(m) in labels for m in enhanced_base_stats(base,1))


@pytest.mark.parametrize('class_id', ['warrior','ranger','mage','rogue','martial_artist','summoner','knight','barbarian','assassin'])
@pytest.mark.parametrize('level', [1,20,67])
def test_base_interval_split_preserves_downstream_rng(class_id, level):
    table = replace(BASIC_LOOT, drop_chance=.7, item_level_range=(level,level),set_weight=4)
    legacy = replace(table,base_item_weights=tuple((id,1) for id in tuple(BASE_ITEMS)[:20]))
    first, second = Random(2020), Random(2020)
    differences = set()
    for _ in range(500):
        a,b = roll_loot(table,first,class_id=class_id),roll_loot(legacy,second,class_id=class_id)
        assert first.getstate() == second.getstate()
        assert (a is None) == (b is None)
        if a is None: continue
        assert BASE_ITEMS[a.base_id].item_type == BASE_ITEMS[b.base_id].item_type
        assert a.rarity == b.rarity and a.item_level == b.item_level
        assert a.id == b.id and a.affixes == b.affixes
        assert a.legendary_power_id == b.legendary_power_id
        assert (a.set_id,a.set_piece_id) == (b.set_id,b.set_piece_id)
        if a.base_id != b.base_id:
            assert PAIRS[a.base_id] == b.base_id
            differences.add(a.base_id)
        else:
            assert a == b
    assert differences
