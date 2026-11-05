"""Finite density/profile boundaries, legal layout and forward history migration."""
from collections import Counter
from dataclasses import replace
from random import Random
import json
import sqlite3
import pytest
import scriptfall
from scriptfall.application import Application
from scriptfall.game.challenges import MAX_CHALLENGE, MAX_ITEM_LEVEL, available_challenges, modify_layout
from scriptfall.game.commands import EnterDungeon
from scriptfall.game.dungeon.density import BASE_DENSITY, DensityProfile, SPECIALS
from scriptfall.game.dungeon.generation import DungeonGenerator
from scriptfall.game.dungeon.pathfinding import find_path
from scriptfall.game.difficulty import progression_loot
from scriptfall.game.items.loot import BASIC_LOOT
from scriptfall.game.monsters.definitions import MONSTERS
from scriptfall.game.monsters.spawning import spawn_monster
from scriptfall.persistence import migrations
from scriptfall.persistence.mappers import restore
from tools.balance_report import benchmark_state


@pytest.mark.parametrize('tier', range(1, 11))
@pytest.mark.parametrize('theme', ('ashen_catacombs', 'infernal_crypt'))
def test_density_budgets_geometry_original_rng_and_composition(tier, theme):
    for seed in (7, 123, 901):
        old = DungeonGenerator(seed, tier=tier, theme=theme, density=BASE_DENSITY).generate()
        new = DungeonGenerator(seed, tier=tier, theme=theme).generate()
        assert new == DungeonGenerator(seed, tier=tier, theme=theme).generate()
        assert replace(new, monsters=old.monsters) == old
        assert new.monsters[:len(old.monsters)] == old.monsters
        added = new.monsters[len(old.monsters):]
        assert len(added) == (3 if tier >= 8 else 0)
        assert len(new.monsters) <= 3 * (len(new.rooms) - 2) + 1 + (3 if tier >= 8 else 0)
        rooms = Counter(m.room_id for m in new.monsters)
        assert max(rooms.values()) <= (4 if tier >= 8 else 3)
        assert len({m.cell for m in new.monsters}) == len(new.monsters)
        assert not any(m.room_id == new.start_room for m in new.monsters)
        for m in added:
            assert not m.elite and not MONSTERS[m.monster_id].ranged
            assert not any(p.monster_id in SPECIALS for p in old.monsters if p.room_id == m.room_id)
        for m in new.monsters:
            assert new.terrain.can_stand(*new.terrain.center(m.cell), frozenset())
            assert find_path(new.terrain, new.start, m.cell)
        assert find_path(new.terrain, new.start, new.exit)
        for room in new.rooms:
            group = [m for m in new.monsters if m.room_id == room.id]
            assert sum(m.monster_id in SPECIALS for m in group) <= 1
            assert sum(bool(m.elite) for m in group) <= 1


@pytest.mark.parametrize('trial', range(11, 16))
@pytest.mark.parametrize('theme', ('ashen_catacombs', 'infernal_crypt'))
def test_new_trial_scaling_bounds_and_sequential_access(trial, theme):
    normal = DungeonGenerator(123, tier=7, theme=theme).generate()
    new = modify_layout(normal, trial)
    assert new == modify_layout(normal, trial)
    assert len(new.monsters) == len(normal.monsters) + 3
    assert new.terrain == normal.terrain
    assert len(new.objects) == len(normal.objects) - 1
    assert max(Counter(m.room_id for m in new.monsters).values()) <= 4
    assert all(len(m.elite_modifiers) <= 2 for m in new.monsters)
    for m in new.monsters:
        assert 34 + 2*trial <= m.level <= 36 + 2*trial
        assert progression_loot(BASIC_LOOT, m.level).item_level_range[1] <= MAX_ITEM_LEVEL
        enemy = spawn_monster(1, m, new.terrain)
        assert enemy.hp == enemy.max_hp and enemy.damage > 0
    assert max(m.level for m in new.monsters) == 36 + 2*trial
    assert available_challenges(40, {7}, set(range(1, trial))) == tuple(range(1, trial+1))
    state = benchmark_state('warrior')
    history = tuple(replace(state.runs[0], id=f'00000000-0000-4000-8000-{n+100:012d}',
                           number=n+1, challenge=n) for n in range(1, trial))
    game = restore(replace(state, runs=state.runs+history, entered_runs=trial, completed_runs=trial))
    scriptfall.bind(game)
    assert len(scriptfall.world.challenge_progress()) == MAX_CHALLENGE
    assert scriptfall.world.available_challenges()[-1] == trial
    if trial < MAX_CHALLENGE:
        scriptfall.world.enter_challenge(trial+1, theme=theme); game.tick()
        assert game.world.kind == 'town'
    scriptfall.world.enter_challenge(trial, theme=theme); game.tick()
    assert game.world.layout.challenge == trial
    from scriptfall.ui.input import interact_nearest
    other = restore(replace(state, runs=state.runs+history, entered_runs=trial, completed_runs=trial))
    assert interact_nearest(other.snapshot(), 7, theme, trial) == EnterDungeon(None, 7, theme, trial)


@pytest.mark.parametrize('level', (-1, 0, 16, True, 1.0, '15'))
def test_invalid_trial_requests(level):
    from scriptfall.game.challenges import challenge_modifiers
    with pytest.raises(ValueError): challenge_modifiers(level)
    scriptfall.bind(restore(benchmark_state('warrior')))
    with pytest.raises(ValueError): scriptfall.world.enter_challenge(level)


def test_profile_configuration_bounds():
    for value in (-1, 4, True, 2.5):
        with pytest.raises(ValueError): DensityProfile(value)
    assert DensityProfile(0).room_limit == 3 and DensityProfile(3).room_limit == 4


def test_schema10_exact_rows_history_and_new_trial_roundtrip(tmp_path, monkeypatch):
    path = tmp_path/'save.db'
    app = Application.open(path, new=True, log=lambda _: None)
    state = benchmark_state('warrior')
    from scriptfall.persistence.repositories import SaveRepository
    history = tuple(replace(state.runs[0], id=f'00000000-0000-4000-8000-{n+100:012d}',
                           number=n+1, challenge=n) for n in range(1,11))
    SaveRepository(app.database).save(replace(state, runs=state.runs+history, entered_runs=11, completed_runs=11))
    app.database.close()
    from tools.historical_save_fixture import historical_fixture
    historical_fixture(path, 10)
    def rows(db):
        tables = [r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'") if r[0] != 'schema_version']
        return {t:[dict(zip([d[0] for d in c.description], r)) for r in c] for t in tables for c in [db.execute(f'SELECT * FROM {t}') ]}
    with sqlite3.connect(path) as db: before = rows(db)
    from scriptfall.persistence.database import Database
    database = Database(path, lambda _: None)
    with sqlite3.connect(path) as db:
        after = rows(db)
        assert after.pop("stash_slots") == []
        assert after.pop("build_presets") == []
        assert all(row.pop("attribute_allocations_json") == "{}" for row in after["characters"])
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
        assert db.execute('SELECT version FROM schema_version').fetchone()[0] == migrations.CURRENT_VERSION
        db.execute('UPDATE dungeon_runs SET challenge=15 WHERE challenge=10')
        with pytest.raises(sqlite3.IntegrityError): db.execute('UPDATE dungeon_runs SET challenge=16')
        assert not db.execute('PRAGMA foreign_key_check').fetchall()
        db.rollback()
    from scriptfall.persistence.repositories import SaveRepository
    saved = SaveRepository(database).load(state.character_id)
    game = restore(saved); scriptfall.bind(game)
    assert game.world.challenges_completed == set(range(1,11))
    assert scriptfall.world.available_challenges()[-1] == 11
    history = saved.runs + (replace(saved.runs[-1], id='00000000-0000-4000-8000-000000000015',
                                    number=12, challenge=15),)
    expanded = replace(saved, runs=history, entered_runs=12, completed_runs=12)
    SaveRepository(database).save(expanded)
    assert SaveRepository(database).load(state.character_id) == expanded
    database.close()


def test_forward_migration_rolls_back_exactly(tmp_path):
    from sqlalchemy import create_engine
    engine = create_engine(f'sqlite:///{tmp_path}/rollback.db')
    with engine.begin() as connection:
        connection.exec_driver_sql('CREATE TABLE dungeon_runs (id TEXT PRIMARY KEY, challenge INTEGER NOT NULL CHECK(challenge BETWEEN 0 AND 10))')
        connection.exec_driver_sql("INSERT INTO dungeon_runs VALUES ('old',10)")
    with pytest.raises(RuntimeError):
        with engine.begin() as connection:
            # Explicit BEGIN is required for SQLite transactional DDL.
            connection.exec_driver_sql('BEGIN')
            migrations.version_eleven(connection)
            raise RuntimeError('injected after DDL')
    with engine.connect() as connection:
        assert connection.exec_driver_sql('SELECT * FROM dungeon_runs').all() == [('old',10)]
        assert 'BETWEEN 0 AND 10' in connection.exec_driver_sql("SELECT sql FROM sqlite_master WHERE name='dungeon_runs'").scalar()
    engine.dispose()


@pytest.mark.parametrize('rarity', ('common','rare','legendary'))
def test_item67_owned_rolls_and_enhancement_roundtrip(tmp_path, rarity):
    from scriptfall.game.items.models import Rarity
    from scriptfall.game.items.generation import generate_item
    from scriptfall.game.enhancement import enhanced_item
    app=Application.open(tmp_path/'item.db',new=True,log=lambda _:None)
    item=generate_item('copper_ring',Rarity(rarity.title()),67,Random(91),class_id='warrior')
    affixes=item.affixes
    for _ in range(5): item=enhanced_item(item)
    app.simulation.items.inventory.add(item)
    app.close()
    app=Application.open(tmp_path/'item.db',log=lambda _:None)
    assert app.simulation.items.inventory.get(item.id)==item
    assert item.affixes==affixes and item.enhancement_level==5
    assert all(a.tier<=4 for a in item.affixes)
    app.close()
