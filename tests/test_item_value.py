"""C3 category distributions, prospective quotes and unchanged saved power."""
from dataclasses import replace
from random import Random

import pytest
import scriptfall
from scriptfall.application import Application
from scriptfall.game.commands import EnhanceItem, EquipItem, SalvageItem
from scriptfall.game.enhancement import (
    enhancement_cost, enhancement_pricing_ceiling, enhanced_item, enhanced_base_stats)
from scriptfall.game.items.affixes import AFFIXES, AffixTier
from scriptfall.game.items.definitions import BASE_ITEMS
from scriptfall.game.items.generation import generate_item
from scriptfall.game.items.models import Rarity
from scriptfall.game.items.sets import EQUIPMENT_SETS, generate_set_piece
from scriptfall.game.items.views import item_view
from scriptfall.game.simulation import Simulation
from scriptfall.game.town import NPCS
from scriptfall.persistence.mappers import logical_snapshot
from scriptfall.ui.enhance import EnhancementPanel
from tools.item_value_measurements import distribution, semantic


@pytest.mark.parametrize('base', BASE_ITEMS)
@pytest.mark.parametrize('rarity', list(Rarity))
def test_category_ceiling_distribution_and_all_price_steps(base, rarity):
    ceiling = enhancement_pricing_ceiling(base, rarity)
    assert ceiling == (1 if rarity == Rarity.COMMON else 40)
    assert distribution(base, rarity, ceiling) == distribution(base, rarity, 67)
    if ceiling > 1:
        assert distribution(base, rarity, ceiling - 1) != distribution(base, rarity, ceiling)
    for seed in (7, 42, 123):
        low, high = [generate_item(base, rarity, level, Random(seed)) for level in (ceiling, 67)]
        assert semantic(low) == semantic(high)
        original = high
        for step in range(1, 6):
            cost = enhancement_cost(high)
            assert cost == enhancement_cost(low) == enhancement_cost(item_view(high))
            multiplier = list(Rarity).index(rarity) + 1
            assert cost.gold == 10 * step * multiplier * (1 + (ceiling - 1) // 5)
            assert dict(cost.materials) == {'scrap': 2 * step, 'arcane_dust': max(0, step - 3)}
            high, low = enhanced_item(high), enhanced_item(low)
            assert high.modifiers == low.modifiers
            assert high.affixes == original.affixes and high.item_level == 67
        with pytest.raises(ValueError, match='maximum enhancement'):
            enhancement_cost(high)


@pytest.mark.parametrize('affix', AFFIXES.values(), ids=lambda a: a.id)
def test_affix_tier_boundaries_are_actual_definition_ranges(affix):
    for index, tier in enumerate(affix.tiers, 1):
        assert affix.eligible_tier(tier.min_item_level) == (index, tier)
        if index > 1:
            assert affix.eligible_tier(tier.min_item_level - 1) == (index - 1, affix.tiers[index - 2])
    assert affix.eligible_tier(67) == (len(affix.tiers), affix.tiers[-1])


@pytest.mark.parametrize('level,band', [(1, 1), (5, 1), (6, 2), (35, 7), (36, 8), (39, 8), (40, 8), (41, 8), (67, 8)])
def test_noncommon_pricing_band_boundaries(level, band):
    item = generate_item('copper_ring', Rarity.RARE, level, Random(42))
    assert enhancement_cost(item).gold == 30 * band


def test_ceiling_tracks_future_category_definitions(monkeypatch):
    import scriptfall.game.items.affixes as affixes
    import scriptfall.game.items.powers as powers
    advanced = replace(AFFIXES['mighty'], tiers=(*AFFIXES['mighty'].tiers, AffixTier(55, 25, 50)))
    power = next(p for p in powers.LEGENDARY_POWERS.values() if p.eligible(BASE_ITEMS['iron_sword'].item_type, 67))
    later_power = replace(power, min_item_level=60)
    enhancement_pricing_ceiling.cache_clear()
    try:
        monkeypatch.setattr(affixes, 'AFFIXES', dict(AFFIXES, mighty=advanced))
        monkeypatch.setattr(powers, 'LEGENDARY_POWERS', dict(powers.LEGENDARY_POWERS, **{power.id: later_power}))
        assert enhancement_pricing_ceiling('iron_sword', Rarity.COMMON) == 1
        assert enhancement_pricing_ceiling('iron_sword', Rarity.RARE) == 55
        assert enhancement_pricing_ceiling('iron_sword', Rarity.LEGENDARY) == 60
        assert enhancement_pricing_ceiling('oak_staff', Rarity.RARE) == 40
    finally:
        enhancement_pricing_ceiling.cache_clear()


def town():
    game = Simulation(start='town', seed=123)
    game.player.x, game.player.y = NPCS['town:blacksmith'].position
    game.economy.wallet.gain(10000)
    game.crafting.balances.update(scrap=100, arcane_dust=100)
    return game


def test_preview_public_quote_and_action_are_pure_then_exact():
    game = town()
    original = generate_item('leather_gloves', Rarity.LEGENDARY, 67, Random(42))
    game.items.inventory.add(original)
    scriptfall.bind(game)
    state = game.snapshot()
    rng = game.items.rng.getstate()
    events = game.events.views()
    saves = []
    game.economy.persist = lambda: saves.append(True) or True
    panel = EnhancementPanel()
    for _ in range(3):
        command, lines = panel.preview(state)
        quote = scriptfall.player.enhancement_cost(state.inventory[0])
        assert quote == enhancement_cost(original)
        assert f'Next step Gold: {quote.gold} / owned {state.gold}' in lines
        assert 'Base only; affixes/Set/power unchanged' in lines
    assert game.snapshot() == state and game.items.rng.getstate() == rng
    assert game.events.views() == events and not saves and not game.commands.pending()
    game.economy.execute(game, command)
    assert saves == [True]
    assert game.economy.wallet.gold == state.gold - quote.gold
    upgraded = game.items.inventory.get(original.id)
    assert upgraded == enhanced_item(original)
    assert dict(game.crafting.balances)['scrap'] == dict(state.materials)['scrap'] - 2
    game.economy.execute(game, command)
    assert saves == [True] and game.items.inventory.get(original.id) == upgraded


@pytest.mark.parametrize('base,stat,delta', [('iron_sword', 'attack_power', 4), ('plate_chest', 'armor', 6),
    ('leather_gloves', 'attack_speed', .015), ('copper_ring', 'max_health', 2.5), ('silver_amulet', 'max_resource', 2.5)])
def test_actual_equipped_character_delta_at_plus_five(base, stat, delta):
    game = town()
    original = generate_item(base, Rarity.COMMON, 67, Random(42))
    game.items.inventory.add(original)
    game.commands.submit(EquipItem(original.id)); game.tick()
    before = getattr(game.player.stats.derived, stat)
    for level in range(5):
        game.economy.execute(game, EnhanceItem(original.id, level))
    assert getattr(game.player.stats.derived, stat) - before == pytest.approx(delta)
    item = next(i for _, i in game.items.equipment.items())
    assert item.modifiers == enhanced_base_stats(base, 5)


@pytest.mark.parametrize('set_id', EQUIPMENT_SETS)
def test_set_identity_and_salvage_not_amplified(set_id):
    definition = EQUIPMENT_SETS[set_id]
    game = town()
    original = generate_set_piece(set_id, definition.pieces[0].id, 67, Random(42))
    game.items.inventory.add(original)
    for level in range(5):
        game.economy.execute(game, EnhanceItem(original.id, level))
    item = game.items.inventory.get(original.id)
    assert (item.set_id, item.set_piece_id, item.affixes) == (original.set_id, original.set_piece_id, original.affixes)
    before = dict(game.crafting.balances)
    game.crafting.execute(game, SalvageItem(item.id))
    assert game.crafting.balances['scrap'] == before['scrap'] + 2
    assert game.crafting.balances['arcane_dust'] == before['arcane_dust'] + 1
    assert game.economy.wallet.gold == 6400


def test_old_high_level_save_is_not_rewritten_and_quotes_prospectively(tmp_path):
    path = tmp_path / 'isolated.db'
    app = Application.open(path, new=True, log=lambda _: None)
    game = app.simulation
    original = generate_item('copper_ring', Rarity.RARE, 67, Random(42))
    for _ in range(3):
        original = enhanced_item(original)
    game.items.inventory.add(original)
    game.economy.wallet.gain(7777)
    game.crafting.balances.update(scrap=100, arcane_dust=100)
    saved = app.capture()
    assert app.close()
    app = Application.open(path, log=lambda _: None)
    try:
        assert logical_snapshot(app.capture()) == logical_snapshot(saved)
        game = app.simulation
        loaded = game.items.inventory.get(original.id)
        assert loaded == original and game.economy.wallet.gold == 7777
        assert enhancement_cost(loaded) == enhancement_cost(replace(original, id='new-item'))
        assert enhancement_cost(loaded).gold == 960
        game.player.x, game.player.y = NPCS['town:blacksmith'].position
        before = logical_snapshot(app.capture())
        game.economy.persist = lambda: False
        game.economy.execute(game, EnhanceItem(loaded.id, game.economy.sequence))
        assert logical_snapshot(app.capture()) == before
    finally:
        app.close()
