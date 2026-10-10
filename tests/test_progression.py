"""Progression facts, shared commands, migrated builds and reproducible campaigns."""
from dataclasses import FrozenInstanceError
from functools import lru_cache
from pathlib import Path
from random import Random
import json
import pytest
import scriptfall
from sqlalchemy import create_engine, text
from scriptfall.application import Application
from scriptfall.game.commands import Attack, CastSkill, EnterDungeon
from scriptfall.game.difficulty import DUNGEON_TIERS, available_tiers, progression_loot, xp_reward
from scriptfall.game.dungeon.generation import DungeonGenerator, MonsterPlacement
from scriptfall.game.dungeon.maps import Tile, TileMap
from scriptfall.game.items.generation import generate_item
from scriptfall.game.items.loot import LOOT_PROFILES, roll_loot
from scriptfall.game.items.models import Rarity
from scriptfall.game.monsters.definitions import MONSTERS
from scriptfall.game.monsters.spawning import spawn_monster
from scriptfall.game.progression import CLASS_GROWTH, LEVEL_CAP, Progression, XP_TABLE
from scriptfall.game.simulation import Simulation
from scriptfall.persistence import PersistenceError, schema_v2
from scriptfall.persistence.mappers import logical_snapshot, now
from scriptfall.scripting.api import PlayerAPI, WorldAPI
from scriptfall.scripting.runner import run_dungeon
from scriptfall.scripting.runtime import ScriptRuntime
from scriptfall.ui.input import interact_nearest


@pytest.mark.parametrize('bad', [(0,0),(41,0),(1,-1),(1,100),(40,1),(True,0),(1,False)])
def test_invalid_progression_rejected(bad):
    with pytest.raises(ValueError):
        Progression(*bad)


def test_threshold_multilevel_cap_and_cap_xp():
    progression = Progression()
    assert progression.grant(99) == ()
    assert progression.view().xp_to_next_level == 1
    assert progression.grant(1) == (2,)
    assert progression.xp == 0
    assert progression.grant(XP_TABLE[1] + XP_TABLE[2] + 7) == (3,4)
    assert progression.xp == 7
    progression.grant(sum(XP_TABLE) * 10)
    assert progression.level == LEVEL_CAP and progression.xp == 0
    assert progression.grant(10000) == ()
    assert progression.view().progress_to_next_level == 1
    assert progression.view().xp_to_next_level == 0
    with pytest.raises(ValueError):
        progression.grant(-1)


@pytest.mark.parametrize('class_id', ['warrior','ranger','mage'])
def test_class_growth_preserves_equipment_and_effect_sources(class_id):
    game = Simulation(class_id, start='town')
    baseline = game.player.stats.derived
    sword = generate_item('iron_sword', Rarity.COMMON, 1, Random(1))
    game.items.inventory.add(sword)
    game.items.equipment.equip(game.items.inventory, sword.id)
    game.player.stats.set_equipment_modifiers(game.items.equipment.modifiers())
    equipment = game.player.stats.equipment_modifiers
    game.grant_xp(100,'test')
    assert game.progression.level == 2
    assert game.player.stats.equipment_modifiers == equipment
    for stat, value in CLASS_GROWTH[class_id]:
        assert getattr(game.player.stats.derived, stat) >= getattr(baseline, stat) + value
    assert game.player.stats.derived.attack_power > baseline.attack_power + 8
    assert any('[Level]' in log for log in game.logs)
    for _ in range(301):
        game.tick()
    assert not game.snapshot().level_notice


@pytest.mark.parametrize('kind,elite', [('skeleton',''),('skeleton','armored'),('grave_warden','')])
def test_death_awards_configured_xp_once(kind, elite):
    game = Simulation(start='town')
    enemy = spawn_monster(101, MonsterPlacement(kind,(12,8),0,elite,1,1),game.world.terrain)
    game.world.kind = 'dungeon'
    from scriptfall.game.dungeon.world import WorldObject
    game.world.objects['exit'] = WorldObject('exit','exit','Exit',(13,8),'locked')
    game.player.x = enemy.x - 10
    enemy.hp = 1
    game.enemies = [enemy]
    game.commands.submit(Attack(enemy.id))
    game.tick()
    expected = Progression()
    expected.grant(xp_reward(MONSTERS[kind].xp,1,1,bool(elite)))
    assert game.progression == expected
    assert enemy.hp == 0
    event = game.damage_events[-1]
    game._record_damage(event)
    assert game.progression == expected
    assert xp_reward(20,1,1) < xp_reward(20,1,1,True) < xp_reward(200,1,1)


@pytest.mark.parametrize('class_id', ['warrior','ranger','mage'])
def test_locked_skill_api_and_level_unlocks(class_id):
    game = Simulation(class_id,start='town')
    player = PlayerAPI(game.snapshot,game.commands.submit)
    assert len(player.skills()) == 4 and len(player.unlocked_skills()) == 2
    third,fourth = player.skills()[2:]
    assert (third.unlock_level,fourth.unlock_level) == (6,10)
    assert not third.unlocked and not player.skill_ready(third.id)
    before = game.player.stats.resource
    player.cast(third.id, position=player.position)
    game.tick()
    assert 'requires level 6' in game.logs[-1]
    assert game.player.stats.resource == before and third.id not in game.skills.cooldowns
    game.grant_xp(sum(XP_TABLE[:9]),'test')
    assert player.level == 10 and len(player.unlocked_skills()) == 4
    assert any('Unlocked' in event for event in game.logs)
    with pytest.raises(FrozenInstanceError):
        player.skills()[0].unlocked = False
    with pytest.raises(AttributeError):
        player.level = 99
    with pytest.raises(FrozenInstanceError):
        game.snapshot().progression.xp = 9


@pytest.mark.parametrize('class_id', ['warrior','ranger','mage'])
def test_all_four_skills_usable_through_shared_executor(class_id):
    game = Simulation(class_id,start='town',progression=Progression(10,0))
    for skill in game.snapshot().skills:
        enemy = spawn_monster(101,MonsterPlacement('zombie',(12,8),0),game.world.terrain)
        game.enemies = [enemy]
        game.skills.cooldowns.clear()
        game.player.stats.resource = game.player.stats.derived.max_resource
        position = (game.player.x+16,game.player.y)
        definition = skill.definition
        if definition.movement_distance and definition.targeting == 'position':
            command = CastSkill(skill.id,position=position)
        elif definition.targeting == 'position':
            command = CastSkill(skill.id,position=(enemy.x,enemy.y))
        elif definition.targeting in ('around_player','self'):
            command = CastSkill(skill.id)
        else:
            game.player.x = enemy.x-(40 if definition.movement_distance else 10)
            command = CastSkill(skill.id,target_id=enemy.id)
        before_position = (game.player.x,game.player.y)
        game.commands.submit(command)
        game.tick()
        assert skill.id in game.skills.cooldowns
        assert not any('rejected' in message for message in list(game.logs)[-2:])
        if definition.movement_distance:
            assert (game.player.x,game.player.y) != before_position
        elif definition.buff_duration:
            assert any(effect.id == skill.id for effect in game.player.effects)
        else:
            assert enemy.hp < enemy.max_hp


@pytest.mark.parametrize('skill_id,class_id', [('dash','ranger'),('teleport','mage')])
def test_movement_skill_collision_is_atomic(skill_id,class_id):
    game = Simulation(class_id,start='town',progression=Progression(10,0))
    terrain = game.world.terrain
    rows = [list(row) for row in terrain.tiles]
    rows[8][12] = Tile.WALL
    game.world.terrain = TileMap(terrain.width,terrain.height,terrain.tile_size,tuple(tuple(row) for row in rows))
    before = game.player.stats.resource
    game.commands.submit(CastSkill(skill_id,position=terrain.center((12,8))))
    game.tick()
    assert (game.player.x,game.player.y) == terrain.center((11,8))
    assert game.player.stats.resource == before and skill_id not in game.skills.cooldowns
    assert 'blocked' in game.logs[-1]


def test_chain_lightning_uses_deterministic_bounded_chain():
    game = Simulation('mage',start='town',progression=Progression(10,0))
    game.enemies = [spawn_monster(101+i,MonsterPlacement('zombie',(12+2*i,8),0),game.world.terrain) for i in range(5)]
    game.commands.submit(CastSkill('chain_lightning',target_id=101))
    game.tick()
    assert [event.target_id for event in game.damage_events if event.source_id == 0] == [101,102,103,104]
    assert game.enemies[4].hp == game.enemies[4].max_hp


@pytest.mark.parametrize('level,tiers', [(1,(1,)),(4,(1,2)),(8,(1,2,3)),(12,(1,2,3,4)),(16,(1,2,3,4,5))])
def test_tier_availability(level,tiers):
    assert available_tiers(level) == tiers


def test_tier_commands_api_manual_parity_and_locked_rejection():
    game = Simulation(start='town')
    world = WorldAPI(game.snapshot,game.commands.submit)
    world.enter_dungeon(123,tier=2)
    assert game.commands.drain() == (EnterDungeon(123,2),)
    world.enter_dungeon(123,tier=2)
    game.tick()
    assert world.in_town() and 'locked' in game.logs[-1]
    game.grant_xp(sum(XP_TABLE[:3]),'test')
    assert world.available_dungeon_tiers() == (1,2)
    assert interact_nearest(game.snapshot(),2) == EnterDungeon(tier=2)
    world.enter_dungeon(123,tier=2)
    game.tick()
    assert world.current_dungeon_tier() == 2


@pytest.mark.parametrize('seed',[7,123,12345])
@pytest.mark.parametrize('tier',[1,2,5])
def test_tier_generation_scaling_loot_and_elite_frequency(seed,tier):
    layout = DungeonGenerator(seed,tier=tier).generate()
    assert layout == DungeonGenerator(seed,tier=tier).generate()
    low,high = DUNGEON_TIERS[tier].monster_levels
    assert all(low <= monster.level <= high and monster.tier == tier for monster in layout.monsters)
    boss = next(p for p in layout.monsters if p.monster_id == 'grave_warden')
    entity = spawn_monster(101,boss,layout.terrain)
    assert entity.max_hp >= MONSTERS['grave_warden'].stats.max_health
    assert entity.damage >= MONSTERS['grave_warden'].stats.attack_power
    if tier > 1:
        assert entity.max_hp > MONSTERS['grave_warden'].stats.max_health
        assert entity.damage > MONSTERS['grave_warden'].stats.attack_power
    table = progression_loot(LOOT_PROFILES['boss'][0],boss.level)
    first = roll_loot(table,Random(seed))
    assert first == roll_loot(table,Random(seed))
    assert max(1,boss.level-1) <= first.item_level <= boss.level+1
    assert DUNGEON_TIERS[5].extra_elite_chance > DUNGEON_TIERS[1].extra_elite_chance
    if tier == 5:
        assert len([p for p in layout.monsters if p.elite]) >= 2


def test_item_level_selects_existing_stronger_affix_tiers():
    low = generate_item('iron_sword',Rarity.LEGENDARY,1,Random(123))
    high = generate_item('iron_sword',Rarity.LEGENDARY,21,Random(123))
    assert all(affix.tier == 1 for affix in low.affixes)
    assert any(affix.tier >= 2 for affix in high.affixes)
    assert max(progression_loot(LOOT_PROFILES['boss'][0],3).item_level_range) < 10


def test_actual_mvp4_schema_migration_preserves_exact_build(tmp_path):
    path = tmp_path/'old.db'
    engine = create_engine(f'sqlite:///{path}')
    stamp = now()
    original = generate_item('iron_sword',Rarity.RARE,12,Random(123))
    identity = '00000000-0000-4000-8000-000000000001'
    with engine.begin() as connection:
        schema_v2.Base.metadata.create_all(connection)
        connection.execute(schema_v2.SchemaVersion.__table__.insert().values(id=1,version=2))
        connection.execute(schema_v2.Character.__table__.insert().values(id=identity,name='Old Warrior',class_id='warrior',
            created_at=stamp,last_played_at=stamp,seed=7,entered_runs=0,completed_runs=0))
        connection.execute(schema_v2.Item.__table__.insert().values(id=original.id,character_id=identity,
            base_id=original.base_id,rarity=original.rarity.value,item_level=original.item_level))
        for index,affix in enumerate(original.affixes):
            connection.execute(schema_v2.Affix.__table__.insert().values(item_id=original.id,position=index,
                definition_id=affix.definition_id,tier=affix.tier,value=affix.value))
        connection.execute(schema_v2.EquipmentSlotRow.__table__.insert().values(character_id=identity,slot='weapon',item_id=original.id))
        connection.execute(schema_v2.Setting.__table__.insert().values(key='active_character',value_json=json.dumps(identity)))
    engine.dispose()
    app = Application.open(path)
    assert app.simulation.progression == Progression(1,0)
    assert app.simulation.items.equipment.items()[0][1] == original
    with app.database.engine.connect() as connection:
        from scriptfall.persistence.migrations import CURRENT_VERSION
        assert connection.execute(text('SELECT version FROM schema_version')).scalar() == CURRENT_VERSION
    app.close()


def test_progression_load_recalculates_stats_and_rejects_corruption(tmp_path):
    path = tmp_path/'save.db'
    app = Application.open(path,class_id='mage')
    app.simulation.grant_xp(sum(XP_TABLE[:9])+7,'test')
    app.tick()
    stats = app.simulation.player.stats.derived
    state = app.capture()
    app.close()
    app = Application.open(path)
    assert logical_snapshot(app.capture()) == logical_snapshot(state)
    assert app.simulation.player.stats.derived == stats
    assert all(skill.unlocked for skill in app.simulation.snapshot().skills)
    app.close()
    import sqlite3
    with sqlite3.connect(path) as connection:
        connection.execute('UPDATE characters SET experience=999999')
    with pytest.raises(PersistenceError,match='Invalid level/experience'):
        Application.open(path)


def test_death_returns_to_town_retains_progression_and_saves_failed_history(tmp_path):
    app = Application.open(tmp_path/'save.db')
    app.simulation.commands.submit(EnterDungeon(7))
    app.tick()
    app.simulation.grant_xp(50,'test')
    app.simulation.player.hp = 0
    app.tick()
    assert app.simulation.world.kind == 'town'
    assert app.simulation.progression.xp == 50
    assert app.simulation.player.hp == app.simulation.player.max_hp
    assert app.runs[-1].failed and not app.runs[-1].returned_to_town
    assert app.repository.load().runs[-1].failed
    app.close()


@lru_cache(maxsize=None)
def campaign(class_id,seed):
    return run_dungeon(class_id,seed,max_ticks=45000,runs=3)


@pytest.mark.parametrize('class_id',['warrior','ranger','mage'])
@pytest.mark.parametrize('seed',[7,123,12345])
def test_three_run_progression_campaign(class_id,seed):
    result = campaign(class_id,seed)
    # Preserve the standalone first-dungeon contract at its original boundary;
    # later dungeons must not satisfy missing first-dungeon interactions.
    first = result.first_run
    assert first is not None, '\n'.join(result.events[-20:])
    assert first.completed and first.health > 0 and first.ticks <= 30000
    for marker in ('Entered Ashen Catacombs', 'Opened door', 'Opened chest', '[World] Activated',
                   '[Item] Picked up', '[Item] Equipped', '[Stats]', 'exit unlocked', 'Returned to Town'):
        assert any(marker in e for e in first.events), marker
    assert any('Fast ' in e and 'died' in e for e in first.events)
    assert any('Armored ' in e and 'died' in e for e in first.events)
    assert any('Skeleton #' in e and 'died' in e for e in first.events)
    assert not any('Error:' in e or 'rejected' in e for e in first.events)
    assert result.completed, '\n'.join(result.events[-12:])
    assert result.tiers[:2] == (1,2) and result.tiers[-1] >= 3
    assert result.level >= 10
    assert any('Unlocked' in event for event in result.events)
    assert any('Item Level 10' in event or 'Item Level 11' in event for event in result.events)
    assert any('[Item] Equipped' in event for event in result.events)


def test_progression_campaign_replay():
    assert campaign('mage',123) == run_dungeon('mage',123,max_ticks=45000,runs=3)


@pytest.mark.parametrize('class_id',['warrior','ranger','mage'])
def test_public_campaign_save_reload_and_continue(tmp_path,class_id):
    app = Application.open(tmp_path/'save.db',new=True,class_id=class_id,seed=7,
        character_id='00000000-0000-4000-8000-000000000001')
    scriptfall.bind(app.simulation)
    runtime = ScriptRuntime(Path('scripts/player.py'),app.simulation.logs.append)
    for _ in range(45000):
        if app.simulation.ticks%6 == 0:
            runtime.update()
            assert not runtime.last_error, runtime.last_error
        app.tick()
        if app.simulation.world.failed_run_number:
            pytest.fail('Public campaign died')
        if app.simulation.world.completed_runs == 2:
            break
    else:
        pytest.fail('Two-run campaign timeout')
    before = app.capture()
    stats = app.simulation.player.stats.derived
    assert before.level >= 6 and app.runs[1].tier == 2
    assert max(entry.item_level for _,entry in before.inventory+before.equipment) >= 10
    assert any(roll.tier >= 2 for _,entry in before.inventory+before.equipment for roll in entry.affixes)
    app.close()
    del runtime,app
    app = Application.open(tmp_path/'save.db')
    assert logical_snapshot(app.capture()) == logical_snapshot(before)
    assert app.simulation.player.stats.derived == stats
    assert app.simulation.snapshot().skills[2].unlocked
    scriptfall.bind(app.simulation)
    runtime = ScriptRuntime(Path('scripts/player.py'),app.simulation.logs.append)
    scriptfall.world.enter_dungeon(seed=123,tier=2)
    app.tick()
    for _ in range(20000):
        if app.simulation.ticks%6 == 0:
            runtime.update()
            assert not runtime.last_error, runtime.last_error
        app.tick()
        if app.simulation.world.failed_run_number:
            pytest.fail('Reloaded campaign died')
        if app.simulation.world.completed_runs == 3:
            break
    else:
        pytest.fail(f'Reloaded campaign timeout: script_error={runtime.last_error!r}; logs={list(app.simulation.logs)[-15:]}')
    assert app.capture().level > before.level
    app.close()


def test_war_cry_expires_without_removing_level_growth_or_equipment():
    game = Simulation(start='town',progression=Progression(10,0))
    original = generate_item('iron_sword',Rarity.COMMON,1,Random(1))
    game.items.inventory.add(original)
    game.items.equipment.equip(game.items.inventory,original.id)
    game.player.stats.set_equipment_modifiers(game.items.equipment.modifiers())
    before = game.player.stats.derived
    game.commands.submit(CastSkill('war_cry'))
    game.tick()
    assert game.player.stats.derived.attack_power > before.attack_power
    for _ in range(361):
        game.tick()
    assert game.player.stats.derived == before


def test_elite_frequency_is_configurable(monkeypatch):
    from dataclasses import replace
    from scriptfall.game.dungeon import generation
    ordinary = DungeonGenerator(123).generate()
    tiers = dict(DUNGEON_TIERS)
    tiers[1] = replace(tiers[1],extra_elite_chance=1)
    monkeypatch.setattr(generation,'DUNGEON_TIERS',tiers)
    more = DungeonGenerator(123).generate()
    assert sum(bool(p.elite) for p in more.monsters) > sum(bool(p.elite) for p in ordinary.monsters)
    assert more.terrain == ordinary.terrain


def test_version_three_failure_rolls_back_progression_columns(tmp_path,monkeypatch):
    from scriptfall.persistence import migrations
    from scriptfall.persistence.database import Database
    path = tmp_path/'v2.db'
    engine = create_engine(f'sqlite:///{path}')
    with engine.begin() as connection:
        schema_v2.Base.metadata.create_all(connection)
        connection.execute(schema_v2.SchemaVersion.__table__.insert().values(id=1,version=2))
    engine.dispose()
    def broken(connection):
        migrations.version_three(connection)
        connection.exec_driver_sql('INSERT INTO missing_table VALUES(1)')
    monkeypatch.setattr(migrations,'MIGRATIONS',(migrations.version_one,migrations.version_two,broken))
    with pytest.raises(PersistenceError):
        Database(path)
    import sqlite3
    with sqlite3.connect(path) as connection:
        assert connection.execute('SELECT version FROM schema_version').fetchone()[0] == 2
        assert 'level' not in {row[1] for row in connection.execute('PRAGMA table_info(characters)')}
