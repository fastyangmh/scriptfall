"""Phase 1 boundaries, source coverage and forward-save compatibility."""
import json
from dataclasses import replace
from random import Random
import sqlite3
import pytest
from scriptfall.application import Application
from scriptfall.game.classes import CLASSES
from scriptfall.game.commands import EnterDungeon, Interact, UpgradeSkill, EquipSkill
from scriptfall.game.difficulty import DUNGEON_TIERS, monster_modifiers, progression_loot
from scriptfall.game.items.affixes import AFFIXES
from scriptfall.game.items.generation import generate_item
from scriptfall.game.items.loot import LOOT_PROFILES, roll_loot
from scriptfall.game.items.models import Rarity
from scriptfall.game.progression import CLASS_GROWTH, Progression, XP_TABLE
from scriptfall.game.simulation import Simulation
from scriptfall.game.enhancement import enhancement_cost, enhanced_item
from scriptfall.game.economy import sell_price
from scriptfall.scripting.api import PlayerAPI, WorldAPI


@pytest.mark.parametrize('level', [19, 20, 39])
def test_thresholds_and_current_vitals(level):
    game = Simulation('mage', start='town')
    game.grant_xp(sum(XP_TABLE[:level-1]), 'fixture')
    game.player.hp = 23
    game.player.stats.resource = 17
    game.grant_xp(XP_TABLE[level-1]-1, 'boundary')
    assert game.progression.level == level
    game.grant_xp(1, 'boundary')
    assert game.progression.level == level+1 and game.progression.xp == 0
    assert game.player.hp == 23 and game.player.stats.resource == 17
    assert game.skills.skill_points == 2*(level+1)


def test_old_curve_multilevel_and_new_cap():
    assert XP_TABLE[:19] == tuple(100+40*(level-1) for level in range(1,20))
    assert all(value > 0 for value in XP_TABLE) and len(XP_TABLE) == 39
    progression = Progression(19)
    assert progression.grant(820+860+7) == (20,21)
    assert progression.xp == 7
    assert Progression(40).grant(10**12) == ()
    assert Progression(20, 0).view().xp_required == 860
    assert Progression(40).view().progress_to_next_level == 1


@pytest.mark.parametrize('class_id', CLASSES)
@pytest.mark.parametrize('level', [21,30,40])
def test_growth_and_skill_budget(class_id, level):
    game = Simulation(class_id,start='town')
    game.grant_xp(sum(XP_TABLE[:level-1]), 'initialized fixture')
    assert game.player.stats.level_modifiers == Progression(level).growth(class_id)
    for modifier, (stat, increment) in zip(game.player.stats.level_modifiers, CLASS_GROWTH[class_id]):
        assert modifier.stat == stat and modifier.flat == increment*(level-1)
    player = PlayerAPI(game.snapshot, game.commands.submit)
    assert player.level == level and player.skill_points == level*2
    for index, skill in enumerate(game.class_definition.skills[:4]):
        for _ in range(4):
            game.commands.submit(UpgradeSkill(skill))
        game.commands.submit(EquipSkill(skill,index))
    game.tick()
    assert player.skill_points == level*2-4*len(game.class_definition.skills[:4])
    assert len(player.skill_slots()) == 4
    game.skills.validate_build()
    game.commands.submit(EquipSkill(game.class_definition.skills[0],4)); game.tick()
    assert len(player.skill_slots()) == 4


@pytest.mark.parametrize('tier', [8,9,10])
@pytest.mark.parametrize('theme', ['ashen_catacombs','infernal_crypt'])
def test_entry_requirements_and_source_levels(tier,theme):
    definition = DUNGEON_TIERS[tier]
    game = Simulation(start='town')
    game.grant_xp(sum(XP_TABLE[:definition.unlock_level-2]), 'below access')
    world = WorldAPI(game.snapshot,game.commands.submit)
    world.enter_dungeon(tier=tier,theme=theme); game.tick()
    assert game.world.kind == 'town'
    game.grant_xp(game.progression.required, 'unlock')
    world.enter_dungeon(tier=tier,theme=theme); game.tick()
    assert game.world.layout.tier == tier
    low,high = definition.monster_levels
    assert all(low <= enemy.level <= high for enemy in game.enemies)
    assert all(enemy.level == high for enemy in game.enemies if enemy.elite or enemy.is_boss)
    for source in ('normal','elite','boss','chest'):
        table,count = LOOT_PROFILES[source]
        levels = range(low,high+1) if source == 'normal' else [high]
        for level in levels:
            loot = progression_loot(table,level)
            assert loot.item_level_range == (level-1,level+1)
            rolls = [roll_loot(loot,Random(seed)) for seed in range(50)]
            assert any(rolls)
            assert all(level-1 <= item.item_level <= level+1 for item in rolls if item)
    chest = next(obj for obj in game.world.objects.values() if obj.kind == 'chest')
    game.player.x,game.player.y = game.world.terrain.center(chest.cell)
    game.world.discover((game.player.x,game.player.y))
    game.commands.submit(Interact(chest.id)); game.tick()
    assert chest.state == 'used'
    assert all(high-1 <= item.item_level <= high+1 for item in game.items.ground_views())
    # Lower unlocked tiers remain selectable.
    other = Simulation(start='town'); other.grant_xp(sum(XP_TABLE), 'cap fixture')
    other.commands.submit(EnterDungeon(tier=1)); other.tick()
    assert other.world.layout.tier == 1


@pytest.mark.parametrize('tier,level', [(8,41),(9,46),(10,51)])
def test_new_scaling(tier,level):
    health, damage = monster_modifiers(level,tier)
    assert health.percent == pytest.approx(.07*(level-1)+.12*(tier-1))
    assert damage.percent == pytest.approx(.035*(level-1)+.08*(tier-1))


def test_advanced_affix_boundary_preserves_old_ranges():
    advanced = [a for a in AFFIXES.values() if a.min_item_level == 10]
    assert len(advanced) == 8
    for affix in advanced:
        assert affix.eligible_tier(39)[0] == 3
        rank,tier = affix.eligible_tier(40)
        assert rank == 4 and tier.min_value == affix.tiers[0].min_value*4
        assert tier.max_value == affix.tiers[0].max_value*4
        assert affix.tiers[2].min_value == affix.tiers[0].min_value*3


@pytest.mark.parametrize('level', [20,21,39,40])
def test_save_roundtrip_no_duplicate_points_or_item_regeneration(tmp_path,level):
    path = tmp_path/'save.db'
    app = Application.open(path,new=True,log=lambda _:None)
    game = app.simulation
    game.grant_xp(sum(XP_TABLE[:level-1])+ (17 if level < 40 else 0),'fixture')
    item = generate_item('iron_sword',Rarity.RARE,37,Random(99))
    game.items.inventory.add(item)
    game.items.equipment.equip(game.items.inventory,item.id)
    app.save(); before = app.state
    app.close()
    for _ in range(2):
        app = Application.open(path,log=lambda _:None)
        assert replace(app.state,last_played_at=before.last_played_at) == before
        assert app.simulation.items.equipment.items()[0][1].affixes == item.affixes
        app.close()


def test_schema9_migration_preserves_every_row_and_checks(tmp_path,monkeypatch):
    path = tmp_path/'v03.db'
    app = Application.open(path,new=True,log=lambda _:None)
    app.simulation.grant_xp(sum(XP_TABLE[:19]),'old cap fixture')
    item = generate_item('iron_sword',Rarity.RARE,37,Random(14))
    app.simulation.items.inventory.add(item)
    app.close()
    from tools.historical_save_fixture import historical_fixture
    historical_fixture(path, 9)
    with sqlite3.connect(path) as db:
        tables = [r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'") if r[0]!='schema_version']
        before = {table: [dict(zip([d[0] for d in cursor.description], row)) for row in cursor] for table in tables for cursor in [db.execute(f'SELECT * FROM {table}') ]}
    app = Application.open(path,log=lambda _:None)
    assert app.simulation.progression == Progression(20,0)
    app.close()
    with sqlite3.connect(path) as db:
        after = {table: [dict(zip([d[0] for d in cursor.description], row)) for row in cursor] for table in tables for cursor in [db.execute(f'SELECT * FROM {table}') ]}
        # last-played timestamps change when opening through Application.
        for records in (before['characters'],after['characters']):
            for row in records: row.pop('last_played_at')
        assert all(json.loads(row.pop("attribute_allocations_json")) == dict.fromkeys(("strength", "dexterity", "intelligence"), 0) for row in after["characters"])
        from scriptfall.game.paragon import ZERO
        assert all(json.loads(row.pop('paragon_json')) == {'level': 0, 'xp': 0, 'allocations': dict(ZERO)}
                   for row in after['characters'])
        assert all(row.pop("protected") == 0 for row in after["item_instances"])
        for row in after['characters']:
            gems = json.loads(row.pop('gem_board_json'))
            assert gems['auto_cast'] is False
            if row['skill_build_json'] is not None:
                assert gems['bindings'] == json.loads(row['skill_build_json'])['slots']
        assert after == before
        db.execute('UPDATE characters SET level=40')
        with pytest.raises(sqlite3.IntegrityError): db.execute('UPDATE characters SET level=41')
        assert not db.execute('PRAGMA foreign_key_check').fetchall()
    assert path.with_suffix('.db.bak').exists()


@pytest.mark.parametrize('level', [40,42,47,52,57,67])
def test_high_item_economy_numeric_guardrails(level):
    item = generate_item('iron_sword',Rarity.RARE,level,Random(1))
    assert sell_price(item) == 8*level
    total = 0
    for step in range(1,6):
        cost = enhancement_cost(item)
        # Historical uncapped 30*step*(1+(level-1)//5) overcharged the plateau.
        # C3 keeps level-40 Rare pricing, including at the reachable maximum.
        assert cost.gold == 240*step
        assert dict(cost.materials) == {'scrap':2*step,'arcane_dust':max(0,step-3)}
        total += cost.gold
        previous = item
        item = enhanced_item(item)
        assert item.affixes == previous.affixes and item.id == previous.id
    assert total == 3600 and total > sell_price(item)
