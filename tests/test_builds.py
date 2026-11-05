"""MVP-7 deterministic content and measured combat behavior.

Arena state preparation is confined to unit fixtures. Full-dungeon tests restore
valid detached starting saves and use ordinary loot and public controllers only.
"""
from dataclasses import FrozenInstanceError, replace
from pathlib import Path
from random import Random
from uuid import UUID
import json
import sqlite3
import pytest
import scriptfall
from sqlalchemy import create_engine, text
from scriptfall.application import Application
from scriptfall.game.classes import CLASSES
from scriptfall.game.commands import CastSkill, EnterDungeon, EquipItem, UnequipItem
from scriptfall.game.combat.actions import cast_skill
from scriptfall.game.combat.damage import DamageRequest, calculate_damage
from scriptfall.game.difficulty import DUNGEON_TIERS, available_tiers, progression_loot
from scriptfall.game.dungeon.generation import DungeonGenerator, MonsterPlacement
from scriptfall.game.dungeon.pathfinding import find_path
from scriptfall.game.dungeon.themes import DUNGEON_THEMES
from scriptfall.game.items.affixes import AFFIXES
from scriptfall.game.items.definitions import BASE_ITEMS
from scriptfall.game.items.generation import generate_item
from scriptfall.game.items.loot import BASIC_LOOT, LOOT_PROFILES, LootTable, roll_loot
from scriptfall.game.items.models import Rarity
from scriptfall.game.items.powers import LEGENDARY_POWERS
from scriptfall.game.items.slots import ItemType
from scriptfall.game.items.views import item_view
from scriptfall.game.models import Entity
from scriptfall.game.monsters.definitions import ELITE_DEFINITIONS, MONSTERS
from scriptfall.game.monsters.spawning import spawn_monster
from scriptfall.game.progression import Progression
from scriptfall.game.simulation import Simulation
from scriptfall.game.stats import CharacterStats, StatModifier, Stats
from scriptfall.persistence import PersistenceError, migrations, schema_v2
from scriptfall.persistence.database import Database
from scriptfall.persistence.mappers import RunRecord, SaveState, logical_snapshot, now, reconstruct_item
from scriptfall.scripting.runner import run_dungeon
from scriptfall.ui.input import click, interact_nearest


def arena(class_id='warrior', positions=((110, 100), (120, 100), (130, 100))):
    game = Simulation(class_id, progression=Progression(10, 0))
    game.skills.skill_ids = CLASSES[class_id].skills
    game.player.x, game.player.y = 100, 100
    game.enemies = [Entity(i, 'Target', x, y, CharacterStats(Stats(max_health=1000, movement_speed=0, attack_power=0)))
                    for i, (x, y) in enumerate(positions, 1)]
    return game


def power_item(id, seed=1, base='copper_ring'):
    p = LEGENDARY_POWERS[id]
    return generate_item(base, Rarity.LEGENDARY, 20, Random(seed), class_id=p.class_id, power_weights=((id, 1),))


def equip(game, id, seed=1, slot='ring_1'):
    item = power_item(id, seed)
    game.items.inventory.add(item)
    game.items.execute(EquipItem(item.id, slot), game.player)
    game.sync_powers()
    return item


def cast(game, id, target=None, position=None):
    return cast_skill(CastSkill(id, target_id=target, position=position), game.player, game.enemies,
                      game.skills, game.rng, game._prepare_skill_movement, game.powers)


@pytest.mark.parametrize('id', tuple(LEGENDARY_POWERS))
def test_power_content_eligibility_and_generation(id):
    power = LEGENDARY_POWERS[id]
    first = power_item(id)
    assert first == power_item(id)
    assert first.legendary_power_id == id and len(first.affixes) == 4
    view = item_view(first).legendary_power
    assert view.id == id and view.name and view.description
    with pytest.raises(FrozenInstanceError):
        view.description = 'changed'
    for type in power.allowed_item_types:
        assert power.eligible(type, power.min_item_level, power.class_id)
        assert not power.eligible(type, power.min_item_level - 1)
        assert not power.eligible(type, 20, 'mage' if power.class_id != 'mage' else 'warrior')
    assert not power.eligible(next(type for type in ItemType if type not in power.allowed_item_types), 20)
    assert reconstruct_item(first.id, first.base_id, first.rarity, first.item_level, first.affixes, id) == first


def test_weighted_power_selection_and_off_class_bases():
    seen = {generate_item('copper_ring', Rarity.LEGENDARY, 20, Random(seed), class_id='warrior',
            power_weights=(('whirlwind_echo', 1), ('iron_fortress', 0))).legendary_power_id for seed in range(30)}
    assert seen == {'whirlwind_echo'}
    with pytest.raises(ValueError, match='No eligible'):
        generate_item('short_bow', Rarity.LEGENDARY, 1, Random(1), class_id='mage')
    table = replace(BASIC_LOOT, rarity_weights=((Rarity.LEGENDARY, 1),))
    for class_id in CLASSES:
        first = [roll_loot(table, Random(seed), class_id=class_id) for seed in range(20)]
        assert first == [roll_loot(table, Random(seed), class_id=class_id) for seed in range(20)]
        assert all(item.rarity == Rarity.LEGENDARY and
                   LEGENDARY_POWERS[item.legendary_power_id].eligible(
                       BASE_ITEMS[item.base_id].item_type, item.item_level, class_id) for item in first)


@pytest.mark.parametrize('id,skill,class_id', [('whirlwind_echo', 'whirlwind', 'warrior'),
    ('storm_of_arrows', 'rain_of_arrows', 'ranger'), ('twin_flame', 'fireball', 'mage')])
def test_echo_is_measured_and_unequip_reequip_removes_restores(id, skill, class_id):
    game = arena(class_id)
    item = equip(game, id)
    def attempt():
        game.skills.cooldowns.clear()
        game.player.stats.resource = game.player.stats.derived.max_resource
        for enemy in game.enemies:
            enemy.hp = enemy.max_hp
        args = {'position': (120, 100)} if skill == 'rain_of_arrows' else {'target': 1} if skill == 'fireball' else {}
        return cast(game, skill, **args)
    powered = attempt()
    game.items.execute(UnequipItem('ring_1'), game.player)
    game.sync_powers()
    baseline = attempt()
    # Keep identical affixes while removing only power identity for the comparison.
    powerless = replace(item, legendary_power_id=None)
    game.items.inventory.remove(item.id)
    game.items.inventory.add(powerless)
    game.items.execute(EquipItem(item.id, 'ring_1'), game.player)
    game.sync_powers()
    baseline = attempt()
    game.items.execute(UnequipItem('ring_1'), game.player)
    game.items.inventory.remove(item.id)
    game.items.inventory.add(item)
    game.items.execute(EquipItem(item.id, 'ring_1'), game.player)
    game.sync_powers()
    restored = attempt()
    assert len(powered) == len(restored) > len(baseline)
    assert sum(e.amount for e in restored) > sum(e.amount for e in baseline) * 1.25


def test_splitting_arrows_adds_one_nearby_target_not_primary():
    game = arena('ranger')
    equip(game, 'splitting_arrows')
    events = cast(game, 'basic_shot', 1)
    assert [e.target_id for e in events] == [1, 2]
    assert events[1].amount > 0 and events[2:] == ()


def test_blood_rush_refund_requires_charge_kill():
    game = arena()
    equip(game, 'blood_rush')
    cast(game, 'charge', 1)
    ordinary = game.skills.cooldowns['charge']
    game.skills.cooldowns.clear()
    game.enemies[0].hp = 1
    cast(game, 'charge', 1)
    assert game.skills.cooldowns['charge'] == pytest.approx(ordinary * .25)


def test_iron_fortress_is_conditional_and_cache_tracks_only_equipment():
    game = arena()
    equip(game, 'iron_fortress')
    armor = game.player.stats.derived.armor
    revision = game.powers.revision
    game.items.inventory.add(generate_item('iron_sword', Rarity.COMMON, 1, Random(3)))
    game.sync_powers()
    assert game.powers.revision == revision
    game.enemies[1].x = game.enemies[2].x = 300
    game.sync_powers()
    assert game.player.stats.derived.armor == armor - 35
    game.items.execute(UnequipItem('ring_1'), game.player)
    game.sync_powers()
    assert not game.powers.active


def test_nearby_armor_checks_sight_only_until_two_living_visible_enemies():
    dead, far, unknown, blocked = (110, 100), (161, 100), (130, 100), (140, 100)
    first, boundary, spare = (155, 100), (160, 100), (111, 100)
    game = arena(positions=(dead, far, unknown, blocked, first, boundary, spare))
    game.enemies[0].hp = 0
    game.world.known = lambda position: position != unknown
    occluded = {blocked}
    sight_checks = []

    def visible(viewer, position):
        sight_checks.append(position)
        return position not in occluded

    game.world.visible = visible
    equip(game, 'iron_fortress')
    assert sight_checks == [blocked, first, boundary]
    assert any(effect.id == 'power:iron_fortress' for effect in game.player.effects)

    sight_checks.clear()
    occluded.update((boundary, spare))
    game.sync_powers()
    assert sight_checks == [blocked, first, boundary, spare]
    assert not any(effect.id == 'power:iron_fortress' for effect in game.player.effects)


@pytest.mark.parametrize('id,skill,class_id,stat,value', [
    ('battle_cry', 'war_cry', 'warrior', 'attack_speed', .4),
    ('endless_volley', 'multishot', 'ranger', 'attack_speed', .35),
    ('shadow_step', 'dash', 'ranger', 'critical_chance', .3)])
def test_buff_powers_change_final_stats_and_remove_on_unequip(id, skill, class_id, stat, value):
    game = arena(class_id)
    equip(game, id)
    before = getattr(game.player.stats.derived, stat)
    if skill == 'dash':
        cast(game, skill, position=(100, 110))
    elif skill == 'multishot':
        cast(game, skill, 1)
    else:
        cast(game, skill)
    game.sync_effect_stats()
    assert getattr(game.player.stats.derived, stat) > before
    assert any(e.id == 'power:' + id for e in game.player.effects)
    game.items.execute(UnequipItem('ring_1'), game.player)
    game.sync_powers()
    assert not any(e.id == 'power:' + id for e in game.player.effects)


def test_frozen_heart_changes_actual_slow_and_defense():
    game = arena('mage')
    equip(game, 'frozen_heart')
    before = game.player.stats.derived
    cast(game, 'frost_nova')
    game.sync_effect_stats()
    assert game.enemies[0].effects[0].movement_multiplier == .25
    assert game.enemies[0].effects[0].remaining == 3.5
    assert game.player.stats.derived.armor == before.armor + 20
    assert game.player.stats.derived.cold_resistance == before.cold_resistance + 25
    for _ in range(241):
        game.tick()
    assert not game.enemies[0].effects
    assert not any(e.id == 'power:frozen_heart' for e in game.player.effects)
    assert game.player.stats.derived.armor == before.armor


def test_momentum_and_twin_flame_interact_without_consuming_rejected_cast():
    game = arena('mage')
    equip(game, 'arcane_momentum')
    equip(game, 'twin_flame', 2, 'ring_2')
    cast(game, 'teleport', position=(100, 105))
    with pytest.raises(ValueError):
        cast(game, 'fireball')
    assert any(e.id == 'power:arcane_momentum' for e in game.player.effects)
    powered = cast(game, 'fireball', 1)
    assert not any(e.id == 'power:arcane_momentum' for e in game.player.effects)
    game.skills.cooldowns.clear()
    normal = cast(game, 'fireball', 1)
    assert len(powered) == len(normal)
    assert sum(e.amount for e in powered) >= sum(e.amount for e in normal) * 1.3


def test_chain_reaction_adds_one_bounce_and_duplicate_powers_do_not_stack():
    game = arena('mage', ((110, 100), (120, 100), (130, 100), (140, 100), (150, 100), (160, 100)))
    equip(game, 'chain_reaction')
    equip(game, 'chain_reaction', 2, 'ring_2')
    assert len(game.powers.active) == 1
    assert len(cast(game, 'chain_lightning', 1)) == 5


@pytest.mark.parametrize('kind,bonus,resistance', [('physical', 'physical_damage', 'armor'), ('fire', 'fire_damage', 'fire_resistance'), ('cold', 'cold_damage', 'cold_resistance')])
def test_elemental_affixes_and_resistances_have_real_damage_effects(kind, bonus, resistance):
    from scriptfall.game.skills import DamageType
    request = DamageRequest(0, 1, DamageType(kind), 0)
    base = Stats(attack_power=20)
    assert calculate_damage(request, base, Stats(), Random(0)).amount == 20
    assert calculate_damage(request, replace(base, **{bonus: .5}), replace(Stats(), **{resistance: 100}), Random(0)).amount == 15


def test_crit_speed_cooldown_and_regeneration_affixes_change_gameplay():
    game = arena('ranger')
    baseline = [calculate_damage(DamageRequest(0, 1, 'physical', 0), game.player.stats.derived, Stats(), Random(s)).critical for s in range(30)]
    game.player.stats.recalculate((StatModifier('critical_chance', flat=.5), StatModifier('attack_speed', percent=.5),
        StatModifier('cooldown_reduction', flat=.2), StatModifier('resource_regeneration', flat=4)))
    built = [calculate_damage(DamageRequest(0, 1, 'physical', 0), game.player.stats.derived, Stats(), Random(s)).critical for s in range(30)]
    assert sum(built) > sum(baseline) * 2
    cast(game, 'basic_shot', 1)
    assert game.skills.cooldowns['basic_shot'] == pytest.approx(.6 * .8 / 1.5)
    game.player.stats.resource = 0
    game.tick()
    assert game.player.stats.resource == pytest.approx(12 / 60)


@pytest.mark.parametrize('theme', tuple(DUNGEON_THEMES))
@pytest.mark.parametrize('seed', [7, 123, 12345])
@pytest.mark.parametrize('tier', [1, 6, 7])
def test_shared_theme_generation_composition_connected_and_deterministic(theme, seed, tier):
    layout = DungeonGenerator(seed, tier=tier, theme=theme).generate()
    assert layout == DungeonGenerator(seed, tier=tier, theme=theme).generate()
    content = DUNGEON_THEMES[theme]
    from scriptfall.game.dungeon.themes import ENCOUNTERS
    allowed = set(content.spawn_pool) | {id for encounter in ENCOUNTERS
        if encounter.theme == theme and encounter.minimum_tier <= tier for id in encounter.members}
    actual = {m.monster_id for m in layout.monsters if not MONSTERS[m.monster_id].boss}
    assert actual <= allowed
    if tier == 1:
        from unittest.mock import patch
        with patch('scriptfall.game.monsters.archetypes.compose', side_effect=lambda x:x):
            legacy = DungeonGenerator(seed, tier=tier, theme=theme).generate()
        assert {m.monster_id for m in legacy.monsters if not MONSTERS[m.monster_id].boss} == set(content.monster_pool)
        assert actual & set(content.monster_pool)  # mixed retained roster
        assert len(layout.monsters) == len(legacy.monsters)
    assert next(m.monster_id for m in layout.monsters if MONSTERS[m.monster_id].boss) == content.boss_id
    assert all(find_path(layout.terrain, layout.start, room.center) for room in layout.rooms)
    if tier >= 6:
        assert all(len(m.elite_modifiers) == 2 and len(set(m.elite_modifiers)) == 2 for m in layout.monsters if m.elite)
        assert any(m.level >= 30 for m in layout.monsters)


@pytest.mark.parametrize('theme', tuple(DUNGEON_THEMES))
def test_theme_fog_and_manual_public_entry_parity(theme):
    game = Simulation(start='town', progression=Progression(10, 0))
    scriptfall.bind(game)
    state = game.snapshot()
    assert scriptfall.world.available_dungeon_themes() == tuple(DUNGEON_THEMES)
    scriptfall.world.enter_dungeon(theme=theme, tier=3)
    command = game.commands.drain()[0]
    assert command == click(state, *scriptfall.world.entrance().position, 3, theme)
    assert command == interact_nearest(state, 3, theme)
    game.commands.submit(command)
    game.tick()
    boss = next(e for e in game.enemies if e.is_boss)
    assert boss.id not in {e.id for e in scriptfall.world.enemies()}
    assert not scriptfall.world.path_to(boss.x, boss.y)
    assert scriptfall.world.current_dungeon_theme() == theme


def test_theme_lock_and_new_tier_affix_reachability():
    game = Simulation(start='town')
    game.commands.submit(EnterDungeon(theme='infernal_crypt'))
    game.tick()
    assert game.world.kind == 'town' and 'locked' in game.logs[-1]
    assert available_tiers(18) == (1, 2, 3, 4, 5, 6)
    assert available_tiers(20) == (1, 2, 3, 4, 5, 6, 7)
    level = DUNGEON_TIERS[6].monster_levels[1]
    assert progression_loot(BASIC_LOOT, level).item_level_range == (30, 32)
    for id in ('mighty', 'nimble', 'learned', 'reinforced', 'of_endurance', 'of_discipline', 'of_celerity', 'of_guarding'):
        assert AFFIXES[id].eligible_tier(30)[0] == 3


def elite_arena(id, monster='skeleton'):
    game = Simulation(start='town', progression=Progression(10, 0))
    game.commands.submit(EnterDungeon(123))
    game.tick()
    cell = game.world.terrain.cell(game.player.x, game.player.y)
    enemy = spawn_monster(900, MonsterPlacement(monster, cell, 0, id), game.world.terrain)
    game.enemies = [enemy]
    return game, enemy


@pytest.mark.parametrize('id', tuple(ELITE_DEFINITIONS))
def test_each_elite_passive_active_and_replay(id):
    outcomes = []
    for _ in range(2):
        game, enemy = elite_arena(id)
        plain = MONSTERS['skeleton'].stats
        if id == 'fast':
            assert enemy.speed == plain.movement_speed * 1.5
        elif id == 'armored':
            assert enemy.stats.derived.armor == plain.armor + 18
        elif id == 'fire_enchanted':
            assert enemy.stats.derived.fire_resistance == 30
        elif id == 'frozen':
            assert enemy.stats.derived.cold_resistance == 30
        enemy.hp = enemy.max_hp / 2
        health = enemy.hp
        game._enemy_attack(enemy)
        if id == 'vampiric':
            assert enemy.hp > health
        elif id == 'fire_enchanted':
            assert [str(e.damage_type) for e in game.damage_events][-2:] == ['physical', 'fire']
        elif id == 'frozen':
            assert any(e.id == 'elite_frozen' and e.movement_multiplier == .65 for e in game.player.effects)
        elif id == 'teleporting':
            origin = enemy.x, enemy.y
            for _ in range(241):
                game.ai.update(game, 1 / 60)
            assert origin != (enemy.x, enemy.y)
            assert game.world.terrain.can_stand(enemy.x, enemy.y, game.world.closed_doors)
        outcomes.append((enemy.view(), game.player.view(), tuple(game.damage_events)))
    assert outcomes[0] == outcomes[1]


def test_ash_tyrant_timed_ground_attack_is_fog_safe_shared_damage_and_dodgeable():
    game, enemy = elite_arena('', 'ash_tyrant')
    scriptfall.bind(game)
    for _ in range(181):
        game.tick()
    hazards = game.snapshot().hazards
    assert hazards and hazards[0].damage_type == 'fire'
    assert scriptfall.world.hazards() == hazards
    with pytest.raises(FrozenInstanceError):
        hazards[0].remaining = 100
    before = len(game.damage_events)
    for _ in range(61):
        game.tick()
    assert len(game.damage_events) > before
    assert any(e.damage_type == 'fire' for e in game.damage_events)
    assert not any('summons' in line for line in game.logs)


def test_ash_ground_attack_can_be_dodged_with_normal_movement():
    game, enemy = elite_arena('', 'ash_tyrant')
    for _ in range(181):
        game.tick()
    hazard = game.snapshot().hazards[0]
    from scriptfall.game.commands import Move
    # Ordinary held movement across open room floor; no HP/position test mutation.
    game.commands.submit(Move(1, 0))
    for _ in range(61):
        game.tick()
    assert __import__('math').dist((game.player.x, game.player.y), hazard.position) > hazard.radius
    assert not any(e.amount == pytest.approx(enemy.damage * 2) for e in game.damage_events)


def test_power_echo_kill_records_death_once_and_generic_event_identifies_power():
    game = arena(positions=((110, 100),))
    equip(game, 'whirlwind_echo')
    damage = game.player.stats.derived.attack_power * 1.5 * (1 + game.player.stats.derived.physical_damage)
    game.enemies[0].hp = damage * 1.25
    game._cast(CastSkill('whirlwind'))
    assert game.enemies[0].hp == 0
    assert sum('died' in line for line in game.logs) == 1
    assert any(event.data.get('legendary_power_id') == 'whirlwind_echo' for event in game.events.views())


def test_composed_elite_hits_use_both_effects_and_hide_unseen_slow_source():
    game, enemy = elite_arena('fire_enchanted+frozen')
    assert enemy.elite_modifiers == ('fire_enchanted', 'frozen')
    game._enemy_attack(enemy)
    assert [str(e.damage_type) for e in game.damage_events][-2:] == ['physical', 'fire']
    assert any(e.id == 'elite_frozen' for e in game.player.effects)
    from scriptfall.game.monsters.elite import on_hit
    enemy.x, enemy.y = 10000, 10000  # Scoped fog unit fixture only.
    on_hit(game, enemy, game.damage_events[0])
    assert next(e for e in game.player.effects if e.id == 'elite_frozen').source == 'unseen'


def starting_save(class_id='warrior', seed=123, level=10):
    timestamp = now()
    return SaveState(str(UUID(int=1, version=4)), 'Build trial', class_id, timestamp, timestamp,
                     seed, 0, 0, (), (), level=level)


def create_mvp6_database(path):
    """Reconstruct schema 3 from frozen migrations, not a source-tag save."""
    state = starting_save()
    old_item = replace(power_item('whirlwind_echo'), legendary_power_id=None)
    engine = create_engine(f'sqlite:///{path}')
    with engine.begin() as connection:
        schema_v2.Base.metadata.create_all(connection)
        connection.execute(schema_v2.SchemaVersion.__table__.insert().values(id=1, version=3))
        migrations.version_three(connection)
        connection.execute(text('''INSERT INTO characters
            (id,name,class_id,created_at,last_played_at,seed,entered_runs,completed_runs,level,experience)
            VALUES (:id,'Build trial','warrior',:stamp,:stamp,123,1,0,10,7)'''),
            {'id': state.character_id, 'stamp': state.created_at})
        connection.execute(schema_v2.Item.__table__.insert().values(id=old_item.id, character_id=state.character_id,
            base_id=old_item.base_id, rarity=old_item.rarity.value, item_level=old_item.item_level))
        for index, roll in enumerate(old_item.affixes):
            connection.execute(schema_v2.Affix.__table__.insert().values(item_id=old_item.id, position=index,
                definition_id=roll.definition_id, tier=roll.tier, value=roll.value))
        connection.execute(schema_v2.EquipmentSlotRow.__table__.insert().values(character_id=state.character_id, slot='ring_1', item_id=old_item.id))
        connection.execute(schema_v2.Setting.__table__.insert(), [dict(key='active_character', value_json=json.dumps(state.character_id)),
            dict(key='automation', value_json='true'), dict(key='editor_visible', value_json='true')])
        connection.execute(schema_v2.Waypoint.__table__.insert().values(character_id=state.character_id, waypoint_id='town'))
        connection.execute(text('''INSERT INTO dungeon_runs
            (id,character_id,run_number,seed,class_id,started_at,boss_defeated,returned_to_town,tier,level_at_start,failed)
            VALUES (:run,:id,1,7,'warrior',:stamp,0,0,3,10,0)'''),
            {'run': str(UUID(int=2, version=4)), 'id': state.character_id, 'stamp': state.created_at})
    engine.dispose()
    return old_item


def dump(path):
    with sqlite3.connect(path) as connection:
        return tuple(connection.iterdump())


def test_frozen_schema3_migration_preserves_build_then_new_power_history_round_trip(tmp_path):
    path = tmp_path / 'mvp6.db'
    old_item = create_mvp6_database(path)
    with sqlite3.connect(path) as connection:
        before = {name: connection.execute(f'SELECT * FROM {name}').fetchall() for name in
                  ('characters', 'item_affixes', 'equipment_slots', 'settings', 'waypoints')}
        columns = {name: ','.join(row[1] for row in connection.execute(f'PRAGMA table_info({name})')) for name in before}
    app = Application.open(path, log=lambda _: None)
    with app.database.engine.connect() as connection:
        assert connection.execute(text('SELECT version FROM schema_version')).scalar() == migrations.CURRENT_VERSION
        for name, rows in before.items():
            # Schema 10 moves replaced constraint columns; compare every old
            # named field in its original order, not SELECT * physical order.
            assert [tuple(row) for row in connection.exec_driver_sql(f'SELECT {columns[name]} FROM {name}').fetchall()] == rows
    assert app.state.level == 10 and app.state.experience == 7
    assert app.state.preferences.automation and app.state.preferences.editor_visible
    assert app.simulation.items.equipment.items()[0][1] == old_item
    assert item_view(old_item).legendary_power is None
    new_item = power_item('whirlwind_echo', 3)
    app.simulation.items.inventory.add(new_item)
    scriptfall.bind(app.simulation)
    scriptfall.player.equip(new_item.id, 'ring_2')
    app.tick()
    # Valid detached endgame history exercises the widened SQLite CHECK.
    app.runs.append(RunRecord(str(UUID(int=3, version=4)), 2, 123, 'warrior', now(), tier=7, level_at_start=20, theme='infernal_crypt'))
    app.simulation.world.run = 2
    app._observed_run = 2
    assert app.save()
    saved = app.capture()
    app.close()
    # A continued save can remain in town under a legitimate idle controller.
    idle = tmp_path / 'idle.py'
    idle.write_text('def update():\n    pass\n')
    waiting = run_dungeon(saved.class_id, saved.seed, max_ticks=6, script=idle, starting_state=saved)
    assert not waiting.completed and waiting.tiers == () and waiting.ticks == 6
    app = Application.open(path, log=lambda _: None)
    assert logical_snapshot(app.capture()) == logical_snapshot(saved)
    assert any(p.id == 'whirlwind_echo' for p in app.simulation.powers.active)
    app.close()


def test_schema_four_failure_rolls_back_item_column_table_copy_and_version(tmp_path, monkeypatch):
    path = tmp_path / 'mvp6.db'
    create_mvp6_database(path)
    before = dump(path)
    def broken(connection):
        migrations.version_four(connection)
        connection.exec_driver_sql('INSERT INTO missing_table VALUES (1)')
    monkeypatch.setattr(migrations, 'MIGRATIONS', migrations.MIGRATIONS[:3] + (broken,))
    with pytest.raises(PersistenceError):
        Database(path, log=lambda _: None)
    assert dump(path) == before


@pytest.mark.parametrize('power,rarity,base', [('absent', Rarity.LEGENDARY, 'iron_sword'),
    ('twin_flame', Rarity.LEGENDARY, 'iron_sword'), ('whirlwind_echo', Rarity.RARE, 'iron_sword')])
def test_invalid_saved_power_refused(power, rarity, base):
    item = generate_item(base, rarity, 20, Random(1))
    with pytest.raises(PersistenceError, match='legendary power'):
        reconstruct_item(item.id, item.base_id, item.rarity, item.item_level, item.affixes, power)


@pytest.mark.parametrize('class_id', tuple(CLASSES))
@pytest.mark.parametrize('seed', [7, 123, 12345])
def test_public_all_classes_three_seeds_complete_infernal_crypt(infernal_runs, class_id, seed):
    result = infernal_runs(class_id, seed)
    assert result.completed, result.events[-20:]
    assert any('Ash Tyrant defeated' in line for line in result.events)
    assert any('Infernal Crypt' in line for line in result.events)
    assert not any('Traceback' in line for line in result.events)
    print(json.dumps({'scenario': 'theme', 'theme': 'infernal_crypt', 'class': class_id, 'seed': seed,
                      'ticks': result.ticks, 'hp': result.health, 'completed': result.completed}))


@pytest.fixture(scope='module')
def infernal_runs(tmp_path_factory):
    # Start from a valid level-10 save to meet the ordinary derived theme lock.
    source = Path('scripts/examples/08_full_bot.py').read_text().replace(
        'world.enter_dungeon(tier=max(world.available_dungeon_tiers()))',
        "world.enter_dungeon(tier=1, theme='infernal_crypt')")
    script = tmp_path_factory.mktemp('infernal-campaign') / 'infernal.py'
    script.write_text(source)
    results = {}
    def run(class_id, seed, *, replay=False):
        key = (class_id, seed)
        if key not in results:
            state = starting_save(class_id, seed)
            results[key] = (state, run_dungeon(class_id, seed, script=script, starting_state=state))
        state, first = results[key]
        # Replay always constructs a fresh Simulation and ScriptRuntime.
        return run_dungeon(class_id, seed, script=script, starting_state=state) if replay else first
    return run


@pytest.mark.parametrize('class_id,power,path', [
    ('warrior', 'whirlwind_echo', '09_whirlwind_build.py'),
    ('ranger', 'splitting_arrows', '10_crit_ranger.py'),
    ('mage', 'twin_flame', '11_fire_mage.py'),
    ('mage', 'frozen_heart', '12_frost_mage.py')])
def test_public_find_equip_detect_build_and_clear_higher_tier(class_id, power, path):
    base = {'warrior': 'iron_sword', 'ranger': 'short_bow', 'mage': 'oak_staff'}[class_id]
    # Explicit deterministic test loot configuration; production retains weights.
    table = LootTable(1, ((base, 1),), ((Rarity.LEGENDARY, 1),), (13, 17), ((power, 1),))
    profiles = dict(LOOT_PROFILES)
    profiles['normal'] = table, 1
    result = run_dungeon(class_id, 123, script=Path('scripts/examples') / path,
        starting_state=starting_save(class_id), loot_profiles=profiles)
    assert result.completed and result.tiers == (3,), result.events[-20:]
    assert any('Build power: ' + power in line for line in result.events)
    assert any('[Item] Picked up' in line for line in result.events)
    assert any('[Item] Equipped' in line for line in result.events)
    expected = {'warrior': 'Whirlwind', 'ranger': 'Basic Shot', 'mage': 'Frost Nova' if power == 'frozen_heart' else 'Fireball'}[class_id]
    assert any('Casting ' + expected in line for line in result.events)
    if power != 'frozen_heart':
        assert any('Power hit: ' + power in line for line in result.events)
    if class_id == 'ranger':
        assert result.stats.critical_chance > CLASSES[class_id].base_stats.critical_chance
        assert result.stats.attack_speed > CLASSES[class_id].base_stats.attack_speed
    print(json.dumps({'scenario': 'build', 'power': power, 'class': class_id, 'seed': 123,
        'ticks': result.ticks, 'hp': result.health, 'tier': result.tiers[0],
        'crit': result.stats.critical_chance, 'attack_speed': result.stats.attack_speed, 'completed': result.completed}))


def test_infernal_public_combat_loot_replay(infernal_runs):
    first = infernal_runs('mage', 123)
    assert first.completed
    assert first == infernal_runs('mage', 123, replay=True)
