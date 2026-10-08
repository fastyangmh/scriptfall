"""Deterministic content/generation, inventory transactions and item command tests."""
from dataclasses import FrozenInstanceError, replace
from pathlib import Path
from random import Random

import pytest
import scriptfall
from scriptfall.game.commands import Attack, DropItem, EquipItem, PickupItem, UnequipItem
from scriptfall.game.equipment import Equipment
from scriptfall.game.inventory import Inventory, ItemError
from scriptfall.game.items.affixes import AFFIXES, AffixKind
from scriptfall.game.items.definitions import BASE_ITEMS
from scriptfall.game.items.generation import generate_item, weighted_choice
from scriptfall.game.items.loot import BASIC_LOOT, RARITY_WEIGHTS, LootTable, roll_loot
from scriptfall.game.classes import CLASSES
from scriptfall.game.items.models import BaseItem, ItemInstance, Rarity, RolledAffix
from scriptfall.game.items.slots import EquipmentSlot as Slot, ItemType, SLOT_TYPES
from scriptfall.game.items.system import ItemSystem
from scriptfall.game.items.views import item_view
from scriptfall.game.simulation import Simulation
from scriptfall.game.stats import StatModifier
from scriptfall.scripting.api import PlayerAPI, WorldAPI
from scriptfall.scripting.runtime import ScriptRuntime
from scriptfall.ui.input import click, drop_selected, equip_selected, pickup_nearest, unequip_selected


def common(base_id: str = 'iron_sword', seed: int = 1) -> ItemInstance:
    return generate_item(base_id, Rarity.COMMON, 1, Random(seed))


def test_frozen_hashes_survive_copy_and_cross_process_serialization():
    import base64
    import os
    import pickle
    import subprocess
    import sys
    from copy import deepcopy
    from scriptfall.game.items.models import EquipmentView
    from scriptfall.game.stats import Stats
    view = item_view(common())
    values = (Stats(strength=17), StatModifier('armor', flat=3), common(), strong_sword(), view,
              EquipmentView(Slot.WEAPON, view))
    for value in values:
        saved = {value: 'retained'}
        assert saved[replace(value)] == 'retained'
        assert saved[deepcopy(value)] == 'retained'
    payload = base64.b64encode(pickle.dumps(values)).decode('ascii')
    code = ('import base64,pickle,sys\nfrom dataclasses import replace\n'
            'values=pickle.loads(base64.b64decode(sys.argv[1]))\n'
            'assert all(hash(v)==hash(replace(v)) for v in values)\n')
    for seed in ('9173', '6172'):
        result = subprocess.run([sys.executable, '-c', code, payload],
            env=dict(os.environ, PYTHONHASHSEED=seed), capture_output=True, text=True)
        assert result.returncode == 0, result.stderr


def strong_sword() -> ItemInstance:
    base = BASE_ITEMS['iron_sword']
    return ItemInstance('strength-sword', base.id, Rarity.MAGIC, 20,
                        (RolledAffix('strong', 3, 10),), base.base_stats + (StatModifier('strength', flat=10),))


def test_inventory_views_follow_replacement_gaps_restore_and_failed_transactions():
    system = ItemSystem(Random(1), lambda message: None)
    inventory = system.inventory
    first, second = common(seed=1), common(seed=2)
    inventory.add(first, position=4)
    inventory.add(second, position=1)
    old = system.inventory_views()
    assert tuple(v.id for v in old) == (second.id, first.id)
    saved = inventory.slots()
    changed = replace(first, enhancement_level=2)
    inventory.replace(changed)
    assert inventory.slots() == ((1, second), (4, changed))
    assert system.inventory_views()[1].enhancement_level == 2
    assert old[1].enhancement_level == 0
    inventory.remove(second.id)
    assert tuple(v.id for v in system.inventory_views()) == (first.id,)
    inventory.restore_slots(saved)
    assert system.inventory_views() == old
    with pytest.raises(ItemError, match='occupied'):
        inventory.restore_slots(((1, first), (1, second)))
    assert inventory.slots() == saved and system.inventory_views() == old
    with pytest.raises(ItemError, match='duplicate'):
        inventory.add(first)
    assert system.inventory_views() == old
    system.inventory = Inventory()
    assert system.inventory_views() == ()


def test_catalog_definitions_and_slots():
    assert len(BASE_ITEMS) == 26
    assert len(AFFIXES) == 50
    assert len(Slot) == 9
    assert set(b.item_type for b in BASE_ITEMS.values()) == set(ItemType)
    assert {a.kind for a in AFFIXES.values()} == {AffixKind.PREFIX, AffixKind.SUFFIX}
    for base in BASE_ITEMS.values():
        assert base.item_type in SLOT_TYPES[base.equipment_slot]
        assert base.required_level == 1
        assert base.base_stats
    with pytest.raises(TypeError):
        BASE_ITEMS['new'] = BASE_ITEMS['iron_sword']
    with pytest.raises(FrozenInstanceError):
        BASE_ITEMS['iron_sword'].name = 'Changed'
    with pytest.raises(ValueError):
        BaseItem('wrong', 'Wrong', ItemType.BOW, Slot.CHEST, 1, ())


@pytest.mark.parametrize('rarity,allowed', [(Rarity.COMMON, {0}), (Rarity.MAGIC, {1, 2}),
                                           (Rarity.RARE, {3, 4}), (Rarity.LEGENDARY, {4})])
def test_rarity_affix_counts_for_all_bases(rarity, allowed):
    for base_id in BASE_ITEMS:
        for seed in (0, 1, 12):
            item = generate_item(base_id, rarity, 1, Random(seed))
            assert len(item.affixes) in allowed
            assert len(item.modifiers) == len(BASE_ITEMS[base_id].base_stats) + len(item.affixes)


@pytest.mark.parametrize('level', [1, 9, 10, 19, 20, 30])
def test_affix_restrictions_tiers_families_and_rolls(level):
    for base_id, base in BASE_ITEMS.items():
        item = generate_item(base_id, Rarity.LEGENDARY, level, Random(123))
        families = []
        for roll in item.affixes:
            definition = AFFIXES[roll.definition_id]
            assert base.item_type in definition.allowed_item_types
            assert definition.min_item_level <= level
            tier_index, tier = definition.eligible_tier(level)
            assert roll.tier == tier_index
            assert tier.min_value <= roll.value <= tier.max_value
            families.append(definition.family)
        assert len(families) == len(set(families))


def test_tier_boundaries_and_minimum_level():
    strong = AFFIXES['strong']
    assert strong.eligible_tier(9)[0] == 1
    assert strong.eligible_tier(10)[0] == 2
    assert strong.eligible_tier(20)[0] == 3
    mighty = AFFIXES['mighty']
    with pytest.raises(ValueError):
        mighty.eligible_tier(9)
    assert mighty.eligible_tier(10)[0] == 1
    assert mighty.eligible_tier(20)[0] == 2
    assert mighty.eligible_tier(30)[0] == 3
    with pytest.raises(ValueError):
        generate_item('iron_sword', Rarity.COMMON, 0, Random(0))


def test_weighted_choice_fixed_seed_and_zero_weight():
    weights = (('never', 0), ('strength', 100), ('haste', 60), ('critical', 40))
    assert weighted_choice(weights, Random(1)) == 'strength'
    assert weighted_choice(weights, Random(0)) == 'critical'
    assert weighted_choice((('never', 0), ('only', 1), ('also_never', 0)), Random(0)) == 'only'


@pytest.mark.parametrize('weights', [(), (('x', 0),), (('x', -1),), (('x', float('nan')),), (('x', float('inf')),)] )
def test_bad_weights(weights):
    with pytest.raises(ValueError):
        weighted_choice(weights, Random(0))


def test_generated_items_deterministic_ids_and_modifiers():
    first = generate_item('iron_sword', Rarity.RARE, 12, Random(12345))
    assert first == generate_item('iron_sword', Rarity.RARE, 12, Random(12345))
    assert first != generate_item('iron_sword', Rarity.RARE, 12, Random(54321))
    rng = Random(12345)
    assert generate_item('iron_sword', Rarity.RARE, 12, rng).id != generate_item('iron_sword', Rarity.RARE, 12, rng).id
    expected = list(BASE_ITEMS[first.base_id].base_stats)
    for roll in first.affixes:
        definition = AFFIXES[roll.definition_id]
        expected.append(StatModifier(definition.stat, percent=roll.value) if definition.percent
                        else StatModifier(definition.stat, flat=roll.value))
    assert first.modifiers == tuple(expected)


def test_prefix_suffix_naming_and_immutable_view_stats():
    base = BASE_ITEMS['iron_sword']
    affixes = (RolledAffix('strong', 1, 3), RolledAffix('of_haste', 1, 0.05), RolledAffix('vital', 1, 10))
    item = ItemInstance('fixture', base.id, Rarity.RARE, 1, affixes,
                        base.base_stats + (StatModifier('strength', flat=3),
                        StatModifier('attack_speed', percent=0.05), StatModifier('max_health', flat=10)))
    view = item_view(item)
    assert view.name == 'Strong Iron Sword of Haste'  # First prefix/suffix only.
    assert view.stats == {'attack_power': 8, 'strength': 3, 'attack_speed_percent': 0.05, 'max_health': 10}
    assert item_view(common()).name == 'Iron Sword'
    assert item_view(replace(item, affixes=(affixes[0],))).name == 'Strong Iron Sword'
    assert item_view(replace(item, affixes=(affixes[1],))).name == 'Iron Sword of Haste'
    with pytest.raises(TypeError):
        view.stats['attack_power'] = 999
    with pytest.raises(FrozenInstanceError):
        view.affixes[0].value = 999


def test_inventory_add_remove_capacity_and_duplicates():
    inventory = Inventory(1)
    first, second = common(seed=1), common(seed=2)
    inventory.add(first)
    assert inventory.full
    assert inventory.get(first.id) == first
    with pytest.raises(ItemError, match='duplicate'):
        inventory.add(first)
    with pytest.raises(ItemError, match='full'):
        inventory.add(second)
    assert inventory.items() == (first,)
    assert inventory.remove(first.id) == first
    assert not inventory.full
    with pytest.raises(ItemError):
        inventory.remove(first.id)
    inventory.add(second)
    with pytest.raises(ValueError):
        Inventory(-1)


def test_equipment_equip_swap_full_inventory_and_unequip():
    inventory, equipment = Inventory(1), Equipment()
    first, second = common(seed=1), common('battle_axe', seed=2)
    inventory.add(first)
    assert equipment.equip(inventory, first.id) == Slot.WEAPON
    assert inventory.items() == ()
    inventory.add(second)
    equipment.equip(inventory, second.id)
    assert inventory.items() == (first,)
    with pytest.raises(ItemError, match='full'):
        equipment.unequip(inventory, Slot.WEAPON)
    assert next(v.item.id for v in equipment.views() if v.slot == Slot.WEAPON) == second.id
    inventory.remove(first.id)
    assert equipment.unequip(inventory, Slot.WEAPON) == second
    assert inventory.items() == (second,)
    assert all(view.item is None for view in equipment.views())


@pytest.mark.parametrize('slot', [Slot.CHEST, 'unknown'])
def test_equipment_rejection_atomic(slot):
    inventory, equipment = Inventory(), Equipment()
    sword = common()
    inventory.add(sword)
    with pytest.raises(ItemError):
        equipment.equip(inventory, sword.id, slot)
    assert inventory.items() == (sword,)
    assert all(v.item is None for v in equipment.views())
    with pytest.raises(ItemError):
        equipment.equip(inventory, 'missing')
    with pytest.raises(ItemError):
        equipment.unequip(inventory, Slot.WEAPON)


def test_ring_slot_fill_order_and_explicit_replace():
    inventory, equipment = Inventory(), Equipment()
    rings = [common('copper_ring', seed=i) for i in range(3)]
    for ring in rings:
        inventory.add(ring)
    assert equipment.equip(inventory, rings[0].id) == Slot.RING_1
    assert equipment.equip(inventory, rings[1].id) == Slot.RING_2
    with pytest.raises(ItemError, match='specify'):
        equipment.equip(inventory, rings[2].id)
    assert inventory.items() == (rings[2],)
    equipment.equip(inventory, rings[2].id, Slot.RING_2)
    assert inventory.items() == (rings[1],)
    assert next(v.item.id for v in equipment.views() if v.slot == Slot.RING_1) == rings[0].id


def test_equipment_feeds_derived_stats_combat_and_restores():
    game = Simulation()
    sword = strong_sword()
    game.items.inventory.add(sword)
    game.enemies = game.enemies[:1]
    game.enemies[0].x, game.enemies[0].y = 75, 105
    game.commands.submit(EquipItem(sword.id))
    game.commands.submit(Attack(1))
    game.tick()
    assert game.player.stats.derived.strength == 20
    assert game.player.damage == 28  # 15 baseline + 8 base item + 5 strength-derived.
    assert game.enemies[0].hp == 12  # Real skill execution uses equipped stats.
    game.commands.submit(UnequipItem(Slot.WEAPON))
    game.tick()
    assert game.player.damage == 15
    assert game.player.stats.derived.strength == 10
    assert game.items.inventory.items() == (sword,)
    assert any('Attack Power 15 -> 28' in entry for entry in game.logs)


def test_multiple_equipment_and_intrinsic_modifiers_remain_independent():
    game = Simulation()
    game.player.stats.recalculate((StatModifier('strength', flat=2),))
    items = (strong_sword(), common('iron_helmet', seed=2), common('leather_gloves', seed=3))
    for item in items:
        game.items.inventory.add(item)
        game.commands.submit(EquipItem(item.id))
    game.tick()
    assert game.player.damage == 29
    assert game.player.stats.derived.armor == 15
    assert game.player.stats.derived.attack_speed == pytest.approx(1.03)
    game.player.stats.recalculate((StatModifier('strength', flat=4),))
    assert game.player.damage == 30
    for slot in (Slot.WEAPON, Slot.HELMET, Slot.GLOVES):
        game.commands.submit(UnequipItem(slot))
    game.tick()
    assert game.player.damage == 17
    assert game.player.stats.derived.armor == 10
    assert game.player.stats.derived.attack_speed == 1


def test_equipment_max_vitals_no_heal_and_unequip_clamp():
    game = Simulation()
    ring, focus = common('copper_ring', seed=2), common('apprentice_wand', seed=3)
    for item in (ring, focus):
        game.items.inventory.add(item)
        game.commands.submit(EquipItem(item.id))
    game.tick()
    assert game.player.max_hp == 105
    assert game.player.hp == 100  # Equipping health is not healing.
    assert game.player.stats.derived.max_resource == 70
    game.player.hp = 105
    game.player.stats.resource = 70
    game.commands.submit(UnequipItem(Slot.RING_1))
    game.commands.submit(UnequipItem(Slot.WEAPON))
    game.tick()
    assert game.player.hp == 100
    assert game.player.stats.resource == 60


def test_configured_rarity_and_seeded_loot():
    assert RARITY_WEIGHTS == ((Rarity.COMMON, 60), (Rarity.MAGIC, 28), (Rarity.RARE, 10), (Rarity.LEGENDARY, 2))
    first = roll_loot(BASIC_LOOT, Random(123))
    assert first == roll_loot(BASIC_LOOT, Random(123))
    assert first.rarity == Rarity.COMMON
    assert first.base_id == 'battle_axe'
    assert roll_loot(replace(BASIC_LOOT, drop_chance=0), Random(0)) is None
    for rarity in Rarity:
        table = LootTable(1, (('iron_sword', 1),), ((rarity, 1),), (1, 1))
        assert roll_loot(table, Random(0)).rarity == rarity


@pytest.mark.parametrize('kwargs', [{'drop_chance': -1}, {'item_level_range': (0, 1)},
                                    {'rarity_weights': ((Rarity.COMMON, 0),)}, {'base_item_weights': (('missing', 1),)}])
def test_loot_configuration_validation(kwargs):
    with pytest.raises((ValueError, KeyError)):
        replace(BASIC_LOOT, **kwargs)


def test_death_creates_one_equipment_and_gold_drop_without_perturbing_combat_rng():
    game = Simulation(seed=12)
    game.enemies = game.enemies[:1]
    enemy = game.enemies[0]
    enemy.x, enemy.y, enemy.hp = 75, 105, 1
    game.commands.submit(Attack(enemy.id))
    game.tick()
    ground = game.snapshot().ground_items
    from scriptfall.game.items.models import ItemView
    assert sum(isinstance(drop, ItemView) for drop in ground) == 1
    assert sum(hasattr(drop, "amount") for drop in ground) == 1
    assert ground[0].position == (75, 105)
    assert ground[0].ground_id == 1
    assert game.items.inventory.items() == ()
    rng_state = game.rng.getstate()
    game.items.monster_died(enemy)
    assert len(game.items.ground) == len(ground)
    assert game.rng.getstate() == rng_state
    assert any(entry.startswith('[Loot]') for entry in game.logs)


def test_pickup_distance_capacity_drop_and_identity():
    game = Simulation()
    item = common()
    game.items = ItemSystem(Random(0), game.logs.append, inventory_capacity=1)
    game.items.place(item, (game.player.x + 25, game.player.y))
    placed = game.items.ground_views()
    assert placed[0].id == item.id and placed[0].position == (game.player.x + 25, game.player.y)
    game.commands.submit(PickupItem(item.id))
    game.tick()
    assert 'out of pickup range' in game.logs[-1]
    assert game.items.inventory.items() == ()
    game.player.x += 1  # At the inclusive 24-unit boundary.
    game.commands.submit(PickupItem(item.id))
    game.tick()
    assert game.items.inventory.items() == (item,)
    assert not game.items.ground
    assert game.items.ground_views() == ()
    second = common(seed=2)
    game.items.place(second, (game.player.x, game.player.y))
    game.commands.submit(PickupItem(second.id))
    game.tick()
    assert 'inventory is full' in game.logs[-1]
    assert second.id in game.items.ground
    game.commands.submit(DropItem(item.id))
    game.tick()
    assert game.items.inventory.items() == ()
    assert game.items.ground[item.id].position == (game.player.x, game.player.y)
    assert game.items.ground[item.id].item is item
    assert game.items.ground[item.id].id == 3
    dropped = next(view for view in game.items.ground_views() if view.id == item.id)
    assert dropped.position == (game.player.x, game.player.y) and dropped.ground_id == 3
    assert placed[0].ground_id == 1 and placed[0].position != dropped.position
    game.commands.submit(PickupItem(item.id))
    game.tick()
    assert game.items.inventory.items() == (item,)


@pytest.mark.parametrize('command', [PickupItem('missing'), DropItem('missing'), EquipItem('missing'), UnequipItem('unknown')])
def test_bad_item_commands_rejected_and_dead_player_safe(command):
    game = Simulation()
    before = game.player.stats.derived
    game.commands.submit(command)
    game.tick()
    assert 'rejected' in game.logs[-1]
    assert game.player.stats.derived == before
    game.player.hp = 0
    game.commands.submit(command)
    game.tick()
    assert 'player is dead' in game.logs[-1]
    assert game.items.inventory.items() == ()


def test_api_views_and_manual_command_equivalence():
    game = Simulation()
    player, world = PlayerAPI(game.snapshot, game.commands.submit), WorldAPI(game.snapshot)
    item = common()
    game.items.place(item, (65, 105))
    view = world.nearest_item()
    assert world.items() == (view,)
    assert (view.base_name, view.item_type, view.slot, view.position) == ('Iron Sword', ItemType.SWORD, Slot.WEAPON, (65, 105))
    player.pickup(view)
    assert game.commands.drain() == (pickup_nearest(game.snapshot()),)
    assert click(game.snapshot(), 65, 105) == PickupItem(item.id)
    assert player.inventory() == ()  # Command deferred, no API mutation.
    player.pickup(view)
    game.tick()
    inventory = player.inventory()
    assert inventory[0].position is None
    player.equip(inventory[0])
    player.drop(inventory[0])
    player.unequip(Slot.WEAPON)
    assert game.commands.drain() == (equip_selected(inventory[0]), drop_selected(inventory[0]), unequip_selected(Slot.WEAPON))
    player.equip(inventory[0])
    game.tick()
    gear = player.equipment()
    assert gear[Slot.WEAPON].id == item.id
    assert len(gear) == 9
    with pytest.raises(TypeError):
        gear[Slot.WEAPON] = None
    with pytest.raises(FrozenInstanceError):
        gear[Slot.WEAPON].name = 'Modified'
    with pytest.raises(FrozenInstanceError):
        inventory[0].modifiers[0].flat = 999
    assert inventory == (inventory[0],)  # Old snapshot remains unchanged.
    assert player.inventory() == ()
    player.unequip('weapon')
    game.tick()
    assert gear[Slot.WEAPON] is not None
    assert player.equipment()[Slot.WEAPON] is None
    assert player.stats.attack_power == 15


def test_comparison_final_derived_differences_and_no_mutation():
    game = Simulation()
    player = PlayerAPI(game.snapshot, game.commands.submit)
    item = strong_sword()
    game.items.place(item, (65, 105))
    view = WorldAPI(game.snapshot).nearest_item()
    before = game.snapshot()
    delta = player.compare(view)
    assert delta == {'attack_power': 13, 'strength': 10}
    with pytest.raises(TypeError):
        delta['attack_power'] = 0
    assert game.snapshot() == before
    assert game.commands.drain() == ()
    player.pickup(view)
    game.tick()
    player.equip(view)
    game.tick()
    assert player.compare(view) == {}
    weaker = common('battle_axe', seed=8)
    game.items.inventory.add(weaker)
    assert player.compare(weaker.id) == {'attack_power': -3, 'strength': -10}
    with pytest.raises(ValueError):
        player.compare('unknown')
    player.unequip('weapon')
    game.tick()
    player.drop(item.id)
    game.tick()
    assert player.compare(view)['attack_power'] == 13  # UUID resolves the latest view.


def test_ring_comparison_requires_slot_when_full():
    game = Simulation()
    player = PlayerAPI(game.snapshot, game.commands.submit)
    rings = [common('copper_ring', seed=i) for i in range(3)]
    for ring in rings:
        game.items.inventory.add(ring)
    assert player.compare(rings[0].id) == {'max_health': 5}
    player.equip(rings[0].id)
    game.tick()
    assert player.compare(rings[1].id) == {'max_health': 5}
    player.equip(rings[1].id)
    game.tick()
    with pytest.raises(ValueError, match='specify'):
        player.compare(rings[2].id)
    assert player.compare(rings[2].id, Slot.RING_2) == {}
    player.equip(rings[2].id, Slot.RING_2)
    assert game.commands.drain() == (EquipItem(rings[2].id, Slot.RING_2),)


@pytest.mark.parametrize('class_id', ['warrior', 'ranger', 'mage'])
def test_example_kills_collects_and_equips_all_classes(class_id):
    game = Simulation(class_id, seed=123)
    game.items.loot_table = LootTable(1, (('iron_sword', 1),), ((Rarity.COMMON, 1),), (1, 1))
    scriptfall.bind(game)
    runtime = ScriptRuntime(Path('scripts/player.py'), game.logs.append)
    for tick in range(1800):
        if tick % 6 == 0:
            runtime.update()
        game.tick()
    assert game.player.hp > 0
    assert not game.snapshot().enemies
    assert not WorldAPI(game.snapshot).items()
    assert WorldAPI(game.snapshot).gold_drops()
    assert game.player.damage == 23

    assert len(game.snapshot().inventory) == 2
    assert next(view.item for view in game.snapshot().equipment if view.slot == Slot.WEAPON).base_id == 'iron_sword'
    assert not any('rejected' in message or 'Error:' in message for message in game.logs)


def test_script_equips_dropped_item_before_combat_continues():
    game = Simulation('warrior', seed=123)
    game.items.loot_table = LootTable(1, (('iron_sword', 1),), ((Rarity.COMMON, 1),), (1, 1))
    game.enemies = game.enemies[:2]
    game.enemies[0].x, game.enemies[0].y, game.enemies[0].hp = 75, 105, 1
    game.enemies[1].x, game.enemies[1].y = 200, 105
    scriptfall.bind(game)
    runtime = ScriptRuntime(Path('scripts/player.py'), game.logs.append)
    for tick in range(1200):
        if tick % 6 == 0:
            runtime.update()
        game.tick()
    assert not game.snapshot().enemies
    logs = list(game.logs)
    drop = next(i for i, entry in enumerate(logs) if entry.startswith('[Loot]'))
    pickup = next(i for i, entry in enumerate(logs) if entry.startswith('[Item] Picked up'))
    equip = next(i for i, entry in enumerate(logs) if entry.startswith('[Item] Equipped'))
    stats = next(i for i, entry in enumerate(logs) if 'Attack Power 15 -> 23' in entry)
    continued = next(i for i, entry in enumerate(logs) if 'Skeleton #2 takes 23.0' in entry)
    assert drop < pickup < equip < stats < continued
    assert game.player.damage == 23


def test_loot_rng_does_not_change_critical_sequence():
    enabled, disabled = Simulation('ranger', seed=42), Simulation('ranger', seed=42)
    disabled.items.loot_table = replace(BASIC_LOOT, drop_chance=0)
    for game in (enabled, disabled):
        for _ in range(1200):
            enemy = WorldAPI(game.snapshot).nearest_enemy()
            if enemy:
                game.commands.submit(Attack(enemy.id))
            game.tick()
    assert enabled.damage_events == disabled.damage_events
    assert enabled.rng.getstate() == disabled.rng.getstate()
    assert enabled.snapshot().ground_items
    assert not WorldAPI(disabled.snapshot).items()
    assert WorldAPI(disabled.snapshot).gold_drops()


def test_comparison_and_equip_resolve_ids_instead_of_trusting_supplied_view():
    game = Simulation()
    player = PlayerAPI(game.snapshot, game.commands.submit)
    item = common()
    game.items.inventory.add(item)
    original = player.inventory()[0]
    forged = replace(original, modifiers=(StatModifier('attack_power', flat=999),))
    assert player.compare(forged) == {'attack_power': 8}
    player.equip(forged)
    game.tick()
    assert game.player.damage == 23

    # A later snapshot must replace the ID index even within the same tick.
    game.items.equipment.unequip(game.items.inventory, Slot.WEAPON)
    game.items.inventory.remove(item.id)
    with pytest.raises(ValueError, match='Unknown, stale'):
        player.compare(original)
    replacement = replace(item, modifiers=(StatModifier('attack_power', flat=11),))
    game.items.inventory.add(replacement)
    assert player.compare(original) == {'attack_power': 11}


def test_comparison_cache_follows_base_primary_effects_and_equipment():
    game = Simulation('warrior', start='town')
    player = PlayerAPI(game.snapshot, game.commands.submit)
    sword, axe = common(), common('battle_axe', seed=2)
    percent = replace(sword, id='percentage-sword',
                      modifiers=(StatModifier('attack_power', percent=.2),))
    for item in (sword, axe, percent):
        game.items.inventory.add(item)
    original = player.compare(sword.id)
    assert original == {'attack_power': 8}
    assert player.compare(axe.id) == {'attack_power': 10}
    assert player.compare(percent.id)['attack_power'] == pytest.approx(3)
    game.player.stats.base = replace(game.player.stats.base, attack_power=30)
    game.player.stats.recalculate(())
    assert player.compare(percent.id)['attack_power'] == pytest.approx(7)
    game.player.stats.primary = 'dexterity'
    game.player.stats.recalculate(())
    assert player.compare(percent.id)['attack_power'] == pytest.approx(6)
    game.player.stats.set_effect_modifiers((StatModifier('attack_power', percent=.5),))
    assert player.compare(sword.id) == {'attack_power': 12}
    assert original == {'attack_power': 8}
    game.items.equipment.equip(game.items.inventory, sword.id)
    game.player.stats.set_equipment_modifiers(game.items.equipment.modifiers())
    assert player.compare(sword.id) == {}
    assert player.compare(axe.id) == {'attack_power': 3}
    game.player.stats.set_effect_modifiers(())
    assert player.compare(axe.id) == {'attack_power': 2}


def test_failed_unequip_full_inventory_preserves_stats_and_item_ownership():
    game = Simulation()
    game.items = ItemSystem(Random(0), game.logs.append, inventory_capacity=1)
    sword, spare = common(seed=1), common('battle_axe', seed=2)
    game.items.inventory.add(sword)
    game.commands.submit(EquipItem(sword.id))
    game.tick()
    game.items.inventory.add(spare)
    before = game.snapshot()
    game.commands.submit(UnequipItem(Slot.WEAPON))
    game.tick()
    assert 'inventory is full' in game.logs[-1]
    assert game.snapshot().stats == before.stats
    assert game.snapshot().equipment == before.equipment
    assert game.snapshot().inventory == before.inventory


@pytest.mark.parametrize('class_id', CLASSES)
def test_current_class_legendary_drop_is_obtainable_and_replayable(class_id):
    from scriptfall.game.items.powers import LEGENDARY_POWERS
    # Force category only, using normal eligible class/type/level selection.
    table = LootTable(1, (('copper_ring', 1),), ((Rarity.LEGENDARY, 1),), (1, 1), set_weight=100)
    item = roll_loot(table, Random(20261007), class_id=class_id)
    assert item == roll_loot(table, Random(20261007), class_id=class_id)
    assert item.rarity == Rarity.LEGENDARY and item.set_id is None
    assert LEGENDARY_POWERS[item.legendary_power_id].class_id == class_id


def test_legendary_drop_without_an_eligible_base_falls_back_to_rare():
    table = LootTable(1, (('iron_sword', 1),), ((Rarity.LEGENDARY, 1),), (1, 1), (('twin_flame', 1),))
    item = roll_loot(table, Random(7), class_id='mage')
    assert item.rarity == Rarity.RARE and item.legendary_power_id is None
