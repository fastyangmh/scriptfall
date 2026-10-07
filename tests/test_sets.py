"""Set identity, actual combat transitions, economy and historical saves."""
from dataclasses import replace, FrozenInstanceError
from random import Random
import sqlite3
import pytest
from scriptfall.application import Application
from scriptfall.game.classes import CLASSES
from scriptfall.game.commands import (EquipItem, UnequipItem, EnhanceItem, RerollAffix,
    SalvageItem, SellItem, ApplyLegendaryPower, CastSkill)
from scriptfall.game.combat.actions import cast_skill
from scriptfall.game.items.sets import EQUIPMENT_SETS, equipped_sets, generate_set_piece, validate_membership
from scriptfall.game.items.generation import generate_item
from scriptfall.game.items.loot import LOOT_PROFILES, BASIC_LOOT, roll_loot
from scriptfall.game.items.models import Rarity
from scriptfall.game.items.definitions import BASE_ITEMS
from scriptfall.game.items.views import item_view
from scriptfall.game.economy import sell_price, OFFERS
from scriptfall.game.crafting import salvage_yield, reroll_options
from scriptfall.game.simulation import Simulation
from scriptfall.game.progression import Progression
from scriptfall.game.models import Entity
from scriptfall.game.stats import CharacterStats, Stats
from scriptfall.game.town import NPCS
from scriptfall.scripting.api import PlayerAPI
from scriptfall.persistence import PersistenceError
from scriptfall.persistence.mappers import validate, logical_snapshot
from scriptfall.ui.items import set_tooltip_lines, comparison_data
from scriptfall.ui.forge import ForgePanel
from scriptfall.ui.input import equip_selected


def execute(game, command):
    game.commands.submit(command)
    game.tick()


def wear(game, set_id, count=4, manual=False):
    items = []
    for index, piece in enumerate(EQUIPMENT_SETS[set_id].pieces[:count]):
        item = generate_set_piece(set_id, piece.id, 20, Random(100 + index))
        game.items.inventory.add(item)
        if manual:
            execute(game, equip_selected(item_view(item)))
        else:
            PlayerAPI(game.snapshot, game.commands.submit).equip(item.id)
            game.tick()
        items.append(item)
    return items


def arena(class_id, set_id=None):
    game = Simulation(class_id, start='town', progression=Progression(20, 0))
    game.player.x, game.player.y = 120, 168
    game.enemies = [Entity(1, 'Target', 132, 168,
        CharacterStats(Stats(max_health=100000, attack_power=0, movement_speed=0)))]
    if set_id:
        wear(game, set_id)
    game.enemies[:] = [e for e in game.enemies if e.id == 1]
    game.player.stats.resource = 0
    return game


def cast(game, skill_id, *, direction=None):
    if skill_id not in game.skills.ranks:
        game.skills.ranks[skill_id] = 1
    game.skills.slots = [skill_id, None, None, None]
    game.skills.cooldowns[skill_id] = 0
    from scriptfall.game.skills import Targeting
    if direction:
        command = CastSkill(skill_id, direction=direction)
    elif game.skills.definition(skill_id).targeting in (Targeting.AROUND_PLAYER, Targeting.SELF):
        command = CastSkill(skill_id)
    else:
        command = CastSkill(skill_id, target_id=1)
    return cast_skill(command, game.player, game.enemies, game.skills, game.rng, sets=game.sets)


@pytest.mark.parametrize('set_id', EQUIPMENT_SETS)
def test_catalog_generation_immutability_and_reconstruction(set_id):
    definition = EQUIPMENT_SETS[set_id]
    assert definition.class_id in CLASSES and len(definition.pieces) == 4
    assert tuple(b.pieces for b in definition.bonuses) == (2, 3, 4)
    assert any(b.hook != 'stats' for b in definition.bonuses)
    with pytest.raises(FrozenInstanceError):
        definition.name = 'changed'
    for piece in definition.pieces:
        item = generate_set_piece(set_id, piece.id, 20, Random(42))
        assert item == generate_set_piece(set_id, piece.id, 20, Random(42))
        assert item.rarity == Rarity.RARE and 3 <= len(item.affixes) <= 4
        assert piece.slot in BASE_ITEMS[item.base_id].allowed_slots
        assert item.set_id == set_id and item.set_piece_id == piece.id
        view = item_view(item)
        assert view.set_name == definition.name and view.set_piece_name == piece.name
        with pytest.raises(FrozenInstanceError):
            view.set_id = 'changed'


@pytest.mark.parametrize('set_id', EQUIPMENT_SETS)
def test_all_thresholds_deactivation_replacement_and_inventory_exclusion(set_id):
    definition = EQUIPMENT_SETS[set_id]
    game = Simulation(definition.class_id, start='town')
    api = PlayerAPI(game.snapshot, game.commands.submit)
    items = []
    for count, piece in enumerate(definition.pieces, 1):
        item = generate_set_piece(set_id, piece.id, 10, Random(count))
        game.items.inventory.add(item)
        assert len(api.active_set_bonuses()) == max(0, count - 2)
        execute(game, EquipItem(item.id))
        assert api.equipment_sets()[0].equipped_pieces == count
        assert len(api.active_set_bonuses()) == max(0, count - 1)
        items.append(item)
    frozen = api.equipment_sets()[0]
    for count in (3, 2, 1, 0):
        execute(game, UnequipItem(definition.pieces[count].slot))
        assert len(api.active_set_bonuses()) == max(0, count - 1)
    assert api.equipment_sets() == () and frozen.equipped_pieces == 4
    for item in items[:3]:
        execute(game, EquipItem(item.id))
    ordinary = generate_item(items[0].base_id, Rarity.COMMON, 10, Random(11))
    game.items.inventory.add(ordinary)
    execute(game, EquipItem(ordinary.id))
    assert api.equipment_sets()[0].equipped_pieces == 2
    assert [b.pieces for b in api.active_set_bonuses()] == [2]


def test_duplicate_wrong_slot_invalid_identity_and_wrong_class_do_not_activate():
    game = Simulation('warrior', start='town')
    items = wear(game, 'stormforged', 2)
    entries = game.items.equipment.items()
    duplicated = entries + (entries[0], ('ring_1', replace(items[0], id='duplicate')))
    assert equipped_sets(duplicated, 'warrior')[0].equipped_pieces == 2
    assert not any(b.active for s in equipped_sets(entries, 'mage') for b in s.bonuses)
    broken = replace(items[0], set_piece_id='ashwalker:helmet')
    game.items.inventory.add(broken)
    execute(game, EquipItem(broken.id))
    assert game.items.equipment.items() == entries
    assert any('invalid set membership' in message for message in game.logs)
    assert equipped_sets((('helmet', broken),), 'warrior') == ()


@pytest.mark.parametrize('set_id', EQUIPMENT_SETS)
def test_manual_and_python_equipment_use_same_domain_and_effects(set_id):
    cls = EQUIPMENT_SETS[set_id].class_id
    first, second = Simulation(cls, start='town'), Simulation(cls, start='town')
    wear(first, set_id, manual=True)
    wear(second, set_id)
    assert first.snapshot() == second.snapshot()
    assert first.sets.active == second.sets.active


def test_mage_stats_and_comparison_immediately_include_threshold():
    game = Simulation('mage', start='town')
    items = wear(game, 'ashwalker', 2)
    third = generate_set_piece('ashwalker', 'ashwalker:gloves', 20, Random(102))
    game.items.inventory.add(third)
    api = PlayerAPI(game.snapshot, game.commands.submit)
    before = game.player.stats.derived
    predicted = api.compare(third.id)
    assert comparison_data(game.snapshot(), item_view(third))[2] == predicted
    execute(game, EquipItem(third.id))
    assert game.player.stats.derived.max_resource - before.max_resource == predicted['max_resource']
    assert game.player.stats.derived.max_resource >= before.max_resource + 15
    execute(game, UnequipItem('gloves'))
    assert game.player.stats.derived == before


def test_warrior_generates_rage_wider_whirlwind_and_bounded_group_refund():
    game = arena('warrior', 'stormforged')
    assert cast(game, 'cleave', direction=(1, 0))
    assert game.player.stats.resource == 8
    game.enemies.append(Entity(2, 'Edge', 170, 168, CharacterStats(Stats(max_health=100000))))
    game.player.stats.resource = 40
    events = cast(game, 'whirlwind')
    assert {e.target_id for e in events} == {1, 2}
    assert game.player.stats.resource == 28  # 40 - 20 + capped 8
    execute(game, UnequipItem('boots'))
    game.player.stats.resource = 40
    assert cast(game, 'whirlwind')
    assert game.player.stats.resource == 20


def test_ranger_tag_cost_widened_cone_and_refund_with_no_melee_leak():
    game = arena('ranger', 'volleyguard')
    game.enemies[0].x, game.enemies[0].y = 145, 197  # cosine .65: outside .75, inside .60
    game.player.stats.resource = 18
    api = PlayerAPI(game.snapshot, game.commands.submit)
    assert api.skill_ready('multishot')
    assert cast(game, 'multishot', direction=(1, 0))
    assert game.player.stats.resource == 2
    from scriptfall.game.skills import SKILLS
    assert game.sets.prepare(SKILLS['quick_strike'], game.skills.mechanics).resource_cost == 4


def test_mage_burn_refresh_cycle_refunds_once_and_never_on_first_application():
    game = arena('mage', 'ashwalker')
    game.player.stats.resource = 80
    before = game.player.stats.resource
    assert cast(game, 'flame_wave', direction=(1, 0))
    skill = game.skills.definition('flame_wave')
    assert game.player.stats.resource == before - skill.resource_cost
    burn = next(e for e in game.enemies[0].effects if e.id == 'burn')
    assert burn.duration == skill.burn_duration + 2
    before = game.player.stats.resource
    assert cast(game, 'flame_wave', direction=(1, 0))
    assert game.player.stats.resource == before - skill.resource_cost + 5
    assert sum(e.id == 'burn' for e in game.enemies[0].effects) == 1


def test_rogue_combo_cap_finisher_timing_and_poison_extension():
    game = arena('rogue', 'venomknife')
    game.player.stats.resource = 40
    cast(game, 'quick_strike')
    assert game.skills.mechanics.combo_points == 2
    cast(game, 'quick_strike')
    assert game.skills.mechanics.combo_points == 3
    game.skills.slots = ['finisher', None, None, None]
    game.player.stats.resource = 9
    assert PlayerAPI(game.snapshot, game.commands.submit).skill_ready('finisher')
    assert cast(game, 'finisher')
    assert game.player.stats.resource == 0 and game.skills.mechanics.combo_points == 0
    game.skills.mechanics.combo_points = 2
    game.player.stats.resource = 9
    game.skills.cooldowns['finisher'] = 0
    assert not PlayerAPI(game.snapshot, game.commands.submit).skill_ready('finisher')
    game.player.stats.resource = 40
    cast(game, 'poison_blade')
    assert next(e for e in game.enemies[0].effects if e.id == 'poison').duration == 6
    assert game.skills.mechanics.combo_points == 3


def test_martial_flow_retention_spirit_generation_and_hit_breakpoint():
    game = arena('martial_artist', 'flowweaver')
    cast(game, 'jab')
    assert game.skills.mechanics.flow == 1
    assert game.player.stats.resource == 11  # seven + two Set + two Flow
    assert game.skills.mechanics.flow_remaining == 3.5
    game.player.stats.resource = 50
    game.skills.mechanics.flow = 2
    assert len(cast(game, 'flurry')) == 3
    game.skills.mechanics.flow = 3
    game.player.stats.resource = 50
    assert len(cast(game, 'flurry')) == 4
    execute(game, UnequipItem('boots'))
    game.player.stats.resource = 50
    assert len(cast(game, 'flurry')) == 3


@pytest.mark.parametrize('set_id', EQUIPMENT_SETS)
def test_enhance_all_five_steps_reroll_preserves_identity_and_economy_yields(set_id):
    game = Simulation(EQUIPMENT_SETS[set_id].class_id, start='town')
    game.player.x, game.player.y = NPCS['town:blacksmith'].position
    game.economy.wallet.gain(10000)
    game.crafting.balances.update(scrap=100, arcane_dust=100)
    original = generate_set_piece(set_id, EQUIPMENT_SETS[set_id].pieces[0].id, 10, Random(5))
    game.items.inventory.add(original)
    for level in range(1, 6):
        execute(game, EnhanceItem(original.id, game.economy.sequence))
        item = game.items.inventory.get(original.id)
        assert item.enhancement_level == level and item.affixes == original.affixes
        assert (item.set_id, item.set_piece_id) == (original.set_id, original.set_piece_id)
        assert salvage_yield(item) == {'scrap': 2, 'arcane_dust': 1, 'legendary_essence': 0}
        assert sell_price(item) == 80
    options = reroll_options(item, 0, game.crafting.identity, game.crafting.sequence)
    execute(game, RerollAffix(item.id, 0, 0, options[0].sequence))
    item = game.items.inventory.get(item.id)
    assert item.enhancement_level == 5 and item.set_id == set_id and item.set_piece_id == original.set_piece_id
    assert item.reroll_count == 1 and item.affixes != original.affixes
    execute(game, ApplyLegendaryPower(item.id, 'whirlwind_echo'))
    assert game.items.inventory.get(item.id) == item
    assert any('Set items cannot receive Legendary powers' in message for message in game.logs)
    panel = ForgePanel(tab=2)
    with pytest.raises(ValueError, match='Set items cannot receive'):
        panel.preview(game.snapshot())
    balances = dict(game.crafting.balances)
    execute(game, SalvageItem(item.id))
    assert game.crafting.balances['scrap'] == balances['scrap'] + 2
    assert game.crafting.balances['arcane_dust'] == balances['arcane_dust'] + 1
    assert not game.crafting.unlocked


def test_sell_and_merchant_policy_and_tooltip_active_locked_contribution():
    game = Simulation('rogue', start='town')
    items = wear(game, 'venomknife', 3)
    lines = set_tooltip_lines(game.snapshot(), item_view(items[0]))
    assert '3/4' in lines[0] and 'Equipped piece' in lines[0]
    assert '[ACTIVE] 2:' in lines[1] and '[ACTIVE] 3:' in lines[2] and '[LOCKED] 4:' in lines[3]
    execute(game, UnequipItem('helmet'))
    assert 'not counted' in set_tooltip_lines(game.snapshot(), item_view(items[0]))[0]
    game.player.x, game.player.y = NPCS['town:merchant'].position
    execute(game, SellItem(items[0].id, game.economy.sequence))
    assert game.economy.wallet.gold == 160
    assert PlayerAPI(game.snapshot, game.commands.submit).equipment_sets()[0].equipped_pieces == 2
    assert all(offer.base_id in BASE_ITEMS for offer in OFFERS if offer.category == 'equipment')


@pytest.mark.parametrize('profile', LOOT_PROFILES)
def test_seeded_drop_budget_rng_legendary_and_level_rules(profile):
    table, rolls = LOOT_PROFILES[profile]
    ordinary_table = replace(table, set_weight=0)
    first, second, ordinary = Random(123), Random(123), Random(123)
    count = 0
    for _ in range(1500):
        item = roll_loot(table, first, class_id='mage')
        assert item == roll_loot(table, second, class_id='mage')
        baseline = roll_loot(ordinary_table, ordinary, class_id='mage')
        assert (item is None) == (baseline is None)
        if item:
            assert item.id == baseline.id and item.item_level == baseline.item_level
            if baseline.rarity == Rarity.LEGENDARY:
                assert item == baseline
            if item.set_id:
                count += 1
                validate_membership(item)
                assert item.set_id in ('ashwalker', 'pulsekeeper') and item.rarity == Rarity.RARE
    assert count > 0 and first.getstate() == ordinary.getstate()
    assert roll_loot(BASIC_LOOT, Random(1), class_id='mage').set_id is None


@pytest.mark.parametrize('weight', [-1, 101, float('inf'), float('nan')])
def test_invalid_set_weights_rejected(weight):
    with pytest.raises(ValueError):
        replace(BASIC_LOOT, set_weight=weight)


@pytest.mark.parametrize('corruption', ['unknown_set', 'unknown_piece', 'partial', 'wrong_base', 'legendary'])
def test_saved_membership_corruption_is_rejected(tmp_path, corruption):
    app = Application.open(tmp_path/'save.db', new=True, log=lambda _: None)
    item = generate_set_piece('stormforged', 'stormforged:helmet', 10, Random(5))
    changes = {'unknown_set': {'set_id': 'lost'}, 'unknown_piece': {'set_piece_id': 'lost'},
        'partial': {'set_id': None}, 'wrong_base': {'base_id': 'iron_boots'},
        'legendary': {'legendary_power_id': 'iron_fortress'}}[corruption]
    with pytest.raises(PersistenceError):
        validate(replace(app.capture(), inventory=((0, replace(item, **changes)),)))
    app.close()


@pytest.mark.parametrize('set_id', EQUIPMENT_SETS)
def test_save_reload_equipped_and_carried_identity_enhancement_and_active_thresholds(tmp_path, set_id):
    app = Application.open(tmp_path/'save.db', new=True, class_id=EQUIPMENT_SETS[set_id].class_id, log=lambda _: None)
    game = app.simulation
    items = wear(game, set_id, 3)
    game.player.x, game.player.y = NPCS['town:blacksmith'].position
    game.economy.wallet.gain(10000); game.crafting.balances.update(scrap=100, arcane_dust=100)
    execute(game, EnhanceItem(items[0].id, game.economy.sequence))
    assert game.items.equipment.items()[0][1].enhancement_level == 1
    assert app.save()
    expected = logical_snapshot(app.capture())
    app.close()
    app = Application.open(tmp_path/'save.db', log=lambda _: None)
    assert logical_snapshot(app.capture()) == expected
    api = PlayerAPI(app.simulation.snapshot, app.simulation.commands.submit)
    assert [b.pieces for b in api.active_set_bonuses()] == [2, 3]
    execute(app.simulation, UnequipItem('helmet'))
    assert [b.pieces for b in api.active_set_bonuses()] == [2]
    app.close()


@pytest.mark.parametrize('schema', [6, 7, 8])
def test_populated_historical_saves_forward_only_preserve_all_existing_state(tmp_path, schema):
    path = tmp_path/'historical.db'
    app = Application.open(path, new=True, log=lambda _: None)
    game = app.simulation
    ordinary = generate_item('iron_sword', Rarity.LEGENDARY, 10, Random(7), class_id='warrior')
    game.items.inventory.add(ordinary, position=17)
    execute(game, EquipItem(ordinary.id))
    game.economy.wallet.gain(123)
    game.crafting.balances.update(scrap=7, arcane_dust=9, legendary_essence=1)
    game.crafting.unlocked.add(ordinary.legendary_power_id)
    game.consumables.quantities['health_potion'] = 3
    game.consumables.cooldowns['health_potion'] = 12
    if schema == 8:
        game.player.x, game.player.y = NPCS['town:blacksmith'].position
        execute(game, EnhanceItem(ordinary.id, game.economy.sequence))
    expected = app.capture()
    app.close()
    script = tmp_path/'personal.py'; script.write_bytes(b'# personal\r\ndef update(): pass\r\n')
    with sqlite3.connect(path) as db:
        db.execute('DROP TABLE stash_slots')  # schema 15 is absent from this historical fixture
        db.execute('DROP TABLE build_presets')
        db.execute('ALTER TABLE characters DROP COLUMN attribute_allocations_json')
        db.execute('ALTER TABLE characters DROP COLUMN paragon_json')
        db.execute('ALTER TABLE item_instances DROP COLUMN set_id')
        db.execute('ALTER TABLE item_instances DROP COLUMN set_piece_id')
        if schema < 8:
            db.execute('ALTER TABLE item_instances DROP COLUMN enhancement_level')
            db.execute('ALTER TABLE characters DROP COLUMN consumables_json')
            expected = replace(expected, consumables=(('health_potion', 0, 0.),))
        if schema < 7:
            db.execute('ALTER TABLE characters DROP COLUMN gold')
            db.execute('ALTER TABLE characters DROP COLUMN economy_sequence')
            expected = replace(expected, gold=0, economy_sequence=0)
        db.execute('UPDATE schema_version SET version=?', (schema,))
    app = Application.open(path, log=lambda _: None)
    assert logical_snapshot(app.capture()) == logical_snapshot(expected)
    assert all(i.set_id is None and i.set_piece_id is None for _, i in app.state.inventory + app.state.equipment)
    assert script.read_bytes() == b'# personal\r\ndef update(): pass\r\n'
    app.close()
    with sqlite3.connect(path) as db:
        from scriptfall.persistence.migrations import CURRENT_VERSION
        assert db.execute('SELECT version FROM schema_version').fetchone()[0] == CURRENT_VERSION
        assert not db.execute('PRAGMA foreign_key_check').fetchall()


@pytest.mark.parametrize('failure', ['save', 'exception'])
def test_equipped_set_enhancement_failure_rolls_back_exact_threshold_stats_and_identity(failure):
    game = Simulation('mage', start='town')
    items = wear(game, 'ashwalker', 3)
    game.player.x, game.player.y = NPCS['town:blacksmith'].position
    game.economy.wallet.gain(10000); game.crafting.balances.update(scrap=100, arcane_dust=100)
    def fail():
        if failure == 'exception': raise RuntimeError('test persistence failure')
        return False
    game.economy.persist = fail
    before = (game.items.equipment.items(), game.items.equipment.revision,
        game.player.stats.derived, game.economy.wallet.gold, tuple(game.crafting.balances.items()), game.economy.sequence)
    execute(game, EnhanceItem(items[0].id, game.economy.sequence))
    after = (game.items.equipment.items(), game.items.equipment.revision,
        game.player.stats.derived, game.economy.wallet.gold, tuple(game.crafting.balances.items()), game.economy.sequence)
    assert before == after
    assert [b.pieces for b in PlayerAPI(game.snapshot, game.commands.submit).active_set_bonuses()] == [2, 3]


def test_set_and_other_slot_legendary_hooks_coexist_without_double_power():
    game = arena('warrior', 'stormforged')
    legendary = generate_item('copper_ring', Rarity.LEGENDARY, 20, Random(3),
        class_id='warrior', power_weights=(('whirlwind_echo', 1),))
    game.items.inventory.add(legendary)
    execute(game, EquipItem(legendary.id))
    game.sync_powers()
    game.player.stats.resource = 50
    game.skills.slots = ['whirlwind', None, None, None]
    events = cast_skill(CastSkill('whirlwind'), game.player, game.enemies, game.skills, game.rng,
                        powers=game.powers, sets=game.sets)
    assert any(e.legendary_power_id == 'whirlwind_echo' for e in events)
    assert any(e.type == 'set_bonus_triggered' and e.data['bonus_id'] == 'stormforged:4' for e in game.events.views())
    assert legendary.set_id is None and all(i.legendary_power_id is None for _, i in game.items.equipment.items() if i.set_id)


def test_set_source_filter_preserves_custom_table_and_no_empty_base_is_generated():
    table = replace(BASIC_LOOT, base_item_weights=(('iron_sword', 1), ('iron_helmet', 0)), set_weight=100)
    assert all(roll_loot(table, Random(seed), class_id='warrior').set_id is None for seed in range(30))
    table = replace(table, base_item_weights=(('iron_helmet', 1),), rarity_weights=((Rarity.COMMON, 1),))
    assert all(roll_loot(table, Random(seed), class_id='warrior').set_piece_id in ('stormforged:helmet', 'ironpromise:helmet') for seed in range(30))


def test_missed_set_casts_grant_no_resource_combo_or_flow_rewards():
    from scriptfall.game.skills import Targeting
    for set_id, skill_id in [('stormforged', 'whirlwind'), ('volleyguard', 'multishot'), ('flowweaver', 'roundhouse')]:
        game = arena(EQUIPMENT_SETS[set_id].class_id, set_id)
        game.enemies.clear(); game.player.stats.resource = 50
        before = game.player.stats.resource
        events = cast(game, skill_id, direction=(1, 0) if skill_id == 'multishot' else None)
        assert events == () and game.player.stats.resource < before
        assert game.skills.mechanics.flow == 0
        assert not any(e.type == 'set_bonus_triggered' for e in game.events.views())


def test_set_definition_validation_and_inventory_identity_is_not_name_inferred():
    definition = EQUIPMENT_SETS['stormforged']
    with pytest.raises(ValueError):
        replace(definition, pieces=(definition.pieces[0],) * 4)
    with pytest.raises(ValueError):
        replace(definition, bonuses=definition.bonuses[:2])
    normal = generate_item('iron_helmet', Rarity.RARE, 20, Random(1))
    assert item_view(normal).set_id is None
    with pytest.raises(ValueError):
        generate_set_piece('stormforged', 'ashwalker:helmet', 20, Random(1))


@pytest.mark.parametrize('set_id', EQUIPMENT_SETS)
@pytest.mark.parametrize('equipped', [False, True])
def test_every_set_tooltip_fits_current_detail_area(set_id, equipped):
    import pygame
    from scriptfall.ui.fonts import ui_font
    pygame.font.init()
    definition = EQUIPMENT_SETS[set_id]
    game = Simulation(definition.class_id, start='town')
    if equipped:
        items = wear(game, set_id)
        item = items[0]
    else:
        item = generate_set_piece(set_id, definition.pieces[0].id, 20, Random(1))
        game.items.inventory.add(item)
    lines = set_tooltip_lines(game.snapshot(), item_view(item))
    assert len(lines) == 4
    assert all(ui_font(12).size(line)[0] <= 468 for line in lines), (set_id, lines)
    assert all(('ACTIVE' if equipped else 'LOCKED') in line for line in lines[1:])
