"""v0.2 build invariants, public parity and historical save preservation."""
from dataclasses import FrozenInstanceError, replace
import json
from pathlib import Path
from random import Random
import sqlite3
import pytest
from sqlalchemy import create_engine
from scriptfall.application import Application
from scriptfall.game.classes import CLASSES
from scriptfall.game.commands import (LearnSkill, UpgradeSkill, EquipSkill, UnequipSkill, RespecSkills,
    CastSkill, Attack, EnterDungeon)
from scriptfall.game.combat.targeting import CastRejected
from scriptfall.game.combat.actions import cast_skill
from scriptfall.game.items.generation import generate_item
from scriptfall.game.items.models import Rarity
from scriptfall.game.items.powers import LEGENDARY_POWERS
from scriptfall.game.progression import Progression, XP_TABLE
from scriptfall.game.simulation import Simulation
from scriptfall.game.skills import CLASS_PASSIVES, SKILLS
from scriptfall.persistence import PersistenceError, migrations
from scriptfall.persistence.mappers import now, logical_snapshot
from scriptfall.scripting.api import PlayerAPI
from scriptfall.ui.builds import BuildPanel
import pygame


def command(game, c):
    game.commands.submit(c)
    game.tick()


@pytest.mark.parametrize('class_id', CLASSES)
def test_starter_and_level_points(class_id):
    game = Simulation(class_id, start='town')
    assert game.skills.skill_points == 2
    assert len(game.skills.slots) == 4
    assert game.skills.ranks == dict.fromkeys(CLASSES[class_id].skills, 1)
    game.grant_xp(sum(XP_TABLE[:9]), 'test')
    assert game.skills.skill_points == 20
    assert game.skills.level == 10
    game.skills.validate_build()


@pytest.mark.parametrize('class_id', CLASSES)
def test_learning_upgrading_budget_and_max(class_id):
    game = Simulation(class_id, start='town', progression=Progression(10, 0))
    passive = CLASS_PASSIVES[class_id][0]
    command(game, LearnSkill(passive))
    assert game.skills.ranks[passive] == 1 and game.skills.skill_points == 19
    command(game, LearnSkill(passive))
    assert game.skills.skill_points == 19
    for _ in range(4): command(game, UpgradeSkill(passive))
    assert game.skills.ranks[passive] == 5 and game.skills.skill_points == 15
    command(game, UpgradeSkill(passive))
    assert 'requires level 21' in game.logs[-1] and game.skills.skill_points == 15
    game.skills.validate_build()


def test_insufficient_points_atomic_and_class_gate():
    game = Simulation(start='town')
    for _ in range(2): command(game, UpgradeSkill('slash'))
    before = (dict(game.skills.ranks), list(game.skills.slots))
    command(game, LearnSkill('iron_skin'))
    assert 'Insufficient' in game.logs[-1]
    assert before == (game.skills.ranks, game.skills.slots)
    command(game, LearnSkill('burning_soul'))
    assert 'another class' in game.logs[-1]
    command(game, UpgradeSkill('charge'))
    assert 'level requirement' in game.logs[-1]


@pytest.mark.parametrize('class_id', CLASSES)
def test_slot_swapping_does_not_erase_learning(class_id):
    game = Simulation(class_id, start='town')
    passive = CLASS_PASSIVES[class_id][0]
    command(game, LearnSkill(passive))
    command(game, EquipSkill(passive, 0))
    assert game.skills.slots[0] == passive
    assert CLASSES[class_id].skills[0] in game.skills.ranks
    command(game, EquipSkill(passive, 1))
    assert game.skills.slots[0] is None and game.skills.slots[1] == passive
    assert len(game.skills.slots) == 4
    command(game, EquipSkill(passive, 4))
    assert '0 through 3' in game.logs[-1]
    command(game, UnequipSkill(1))
    assert passive in game.skills.ranks and passive not in game.skills.slots
    game.skills.validate_build()


@pytest.mark.parametrize('class_id', CLASSES)
def test_passives_apply_only_equipped_and_cannot_cast(class_id):
    game = Simulation(class_id, start='town')
    passive = CLASS_PASSIVES[class_id][0]
    baseline = game.player.stats.derived
    command(game, LearnSkill(passive))
    assert game.player.stats.derived == baseline
    command(game, EquipSkill(passive, 3))
    if passive == 'patient_focus':
        from scriptfall.game.combat.actions import prepare_skill
        assert game.player.stats.derived == baseline
        assert prepare_skill(game.skills.definition('patient_mark'),game.player,game.skills).slow_duration == pytest.approx(2.1)
    else:
        assert game.player.stats.derived != baseline
    before = game.player.stats.resource
    command(game, CastSkill(passive))
    assert 'cannot be cast' in game.logs[-1]
    assert game.player.stats.resource == before
    command(game, UnequipSkill(3))
    assert game.player.stats.derived == baseline
    if passive == 'patient_focus':
        assert prepare_skill(game.skills.definition('patient_mark'),game.player,game.skills).slow_duration == 2


def test_empty_loadout_keeps_ordinary_attack_and_cast_restriction():
    game = Simulation(start='town')
    for i in range(4): command(game, UnequipSkill(i))
    game.start_training()
    dummy = game.enemies[0]
    command(game, CastSkill('slash', target_id=dummy.id))
    assert 'not equipped' in game.logs[-1]
    command(game, Attack(dummy.id))
    assert game.training.view.hits == 1


def test_rank_changes_combat_and_respec_refunds():
    game = Simulation('mage', start='town', progression=Progression(10, 0))
    command(game, UpgradeSkill('fireball'))
    game.start_training()
    command(game, CastSkill('fireball', target_id=game.enemies[0].id))
    upgraded = game.training.view.damage
    command(game, RespecSkills())
    assert game.skills.ranks['fireball'] == 1 and game.skills.skill_points == 20
    game.start_training()
    command(game, CastSkill('fireball', target_id=game.enemies[0].id))
    assert upgraded == pytest.approx(game.training.view.damage * 1.1)


def test_town_only_and_cooldown_preserved_on_swap():
    game = Simulation(start='town', progression=Progression(10, 0))
    game.skills.cooldowns['whirlwind'] = 2
    command(game, UnequipSkill(1)); command(game, EquipSkill('whirlwind', 1))
    assert game.skills.cooldowns['whirlwind'] > 1.9
    command(game, EnterDungeon(7))
    points = game.skills.skill_points
    command(game, UpgradeSkill('slash'))
    assert game.skills.skill_points == points and 'require town' in game.logs[-1]


def test_python_ui_domain_parity_and_immutable_views():
    games = [Simulation(start='town') for _ in range(3)]
    api = PlayerAPI(games[0].snapshot, games[0].commands.submit)
    api.learn_skill('iron_skin')
    panel = BuildPanel(open=True, selected=5)
    panel.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN), games[1].snapshot(), games[1].commands.submit)
    games[2].commands.submit(LearnSkill('iron_skin'))
    assert all(g.commands.pending() == (LearnSkill('iron_skin'),) for g in games)
    for g in games: g.tick()
    api.equip_skill('iron_skin', 2)
    panel.slot = 2
    panel.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_e), games[1].snapshot(), games[1].commands.submit)
    games[2].commands.submit(EquipSkill('iron_skin', 2))
    for g in games: g.tick()
    assert games[0].snapshot() == games[1].snapshot() == games[2].snapshot()
    assert api.skill_rank('iron_skin') == 1 and api.skill_points == 1
    assert len(api.skill_slots()) == 4
    with pytest.raises(FrozenInstanceError): api.learned_skills()[0].rank = 99
    with pytest.raises(AttributeError): api.skill_points = 99
    with pytest.raises(TypeError): api.skill_slots()[0] = 'fireball'
    with pytest.raises(TypeError): api.equip_skill('iron_skin', True)
    assert not api.skill_ready('iron_skin')


@pytest.mark.parametrize('class_id', CLASSES)
def test_build_persistence_autosaves(tmp_path, class_id):
    app = Application.open(tmp_path/'game.db', class_id=class_id, log=lambda _:None)
    passive = CLASS_PASSIVES[class_id][0]
    for c in (LearnSkill(passive), UpgradeSkill(passive), EquipSkill(passive, 0)):
        app.simulation.commands.submit(c); app.tick()
    before = logical_snapshot(app.capture())
    stats = app.simulation.player.stats.derived
    # Reload the database before normal close to verify tick-boundary autosaving.
    other = Application.open(tmp_path/'game.db', log=lambda _:None)
    assert logical_snapshot(other.capture()) == before
    assert other.simulation.player.stats.derived == stats
    other.close(); app.close()


@pytest.mark.parametrize('class_id', ('warrior', 'ranger', 'mage'))
@pytest.mark.parametrize('level,xp', [(12,17),(20,0)])
def test_real_schema_five_rows_migrate_preserving_all_non_build_data(tmp_path, class_id, level, xp):
    path = tmp_path/'v010.db'
    # Actual historical DDL, never current metadata.create_all.
    engine = create_engine(f'sqlite:///{path}')
    stamp = now(); identity = '00000000-0000-4000-8000-000000000001'
    item = generate_item({'warrior':'iron_sword', 'ranger':'short_bow', 'mage':'oak_staff'}[class_id],
                         Rarity.LEGENDARY, 20, Random(4), class_id=class_id)
    with engine.begin() as conn:
        migrations.SchemaVersion.__table__.create(conn)
        conn.exec_driver_sql('INSERT INTO schema_version VALUES(1,5)')
        for migration in migrations.MIGRATIONS[:5]: migration(conn)
        conn.exec_driver_sql('''INSERT INTO characters(id,name,class_id,created_at,last_played_at,seed,entered_runs,completed_runs,level,experience,crafting_sequence)
            VALUES(?,?,?,?,?,?,1,1,?,?,7)''', (identity,'Veteran',class_id,stamp,stamp,123,level,xp))
        conn.exec_driver_sql('INSERT INTO item_instances VALUES(?,?,?,?,?,?,?,?,?)',
            (item.id,identity,item.base_id,str(item.rarity),20,item.legendary_power_id,None,0,0))
        for i, a in enumerate(item.affixes):
            conn.exec_driver_sql('INSERT INTO item_affixes VALUES(?,?,?,?,?)', (item.id,i,a.definition_id,a.tier,a.value))
        conn.exec_driver_sql('INSERT INTO equipment_slots VALUES(?,?,?)',(identity,'weapon',item.id))
        carried = generate_item('copper_ring', Rarity.RARE, 12, Random(6))
        conn.exec_driver_sql('INSERT INTO item_instances VALUES(?,?,?,?,?,?,?,?,?)',
            (carried.id,identity,carried.base_id,str(carried.rarity),12,None,None,0,0))
        for i, a in enumerate(carried.affixes):
            conn.exec_driver_sql('INSERT INTO item_affixes VALUES(?,?,?,?,?)', (carried.id,i,a.definition_id,a.tier,a.value))
        conn.exec_driver_sql('INSERT INTO inventory_slots VALUES(?,?,?)',(identity,3,carried.id))
        conn.exec_driver_sql('INSERT INTO material_balances VALUES(?,?,?)',(identity,'scrap',17))
        conn.exec_driver_sql('INSERT INTO legendary_unlocks VALUES(?,?)',(identity,item.legendary_power_id))
        conn.exec_driver_sql('''INSERT INTO dungeon_runs VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',
            ('00000000-0000-4000-8000-000000000002',identity,1,123,class_id,stamp,stamp,1,1,7 if level==20 else 2,level,level,0,'ashen_catacombs',1 if level==20 else 0))
        conn.exec_driver_sql('INSERT INTO settings VALUES(?,?)',('active_character',json.dumps(identity)))
        conn.exec_driver_sql('INSERT INTO settings VALUES(?,?)',('master_volume','0.3'))
    engine.dispose()
    script = tmp_path/'player.py'; source = b'# personal\r\ndef update(): pass\r\n'; script.write_bytes(source)
    with sqlite3.connect(path) as db:
        tables = [r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name!='schema_version'")]
        before = {t:list(db.execute(f'SELECT * FROM {t}')) for t in tables}
        cols = {t: [r[1] for r in db.execute(f'PRAGMA table_info({t})')] for t in tables}
    app = Application.open(path, log=lambda _:None)
    with sqlite3.connect(path) as db:
        after = {t:list(db.execute(f'SELECT {",".join(cols[t])} FROM {t}')) for t in tables}
    assert after == before
    assert all(item.enhancement_level == 0 for _, item in app.state.inventory + app.state.equipment)
    assert app.state.consumables == (("health_potion", 0, 0.),)
    assert app.simulation.skills.skill_points == 2*level
    assert app.simulation.skills.slots == list(CLASSES[class_id].skills)
    assert app.state.equipment[0][1] == item
    assert app.state.inventory == ((3,carried),)
    assert (app.state.level,app.state.experience)==(level,xp)
    assert app.preferences.master_volume == .3
    assert app.simulation.world.challenges_completed == ({1} if level==20 else set())
    assert script.read_bytes() == source
    assert path.with_suffix('.db.bak').exists()
    app.close()


@pytest.mark.parametrize('payload', [
    {'points':999, 'ranks':{'slash':1,'whirlwind':1,'charge':1,'war_cry':1}, 'slots':['slash',None,None,None]},
    {'points':2, 'ranks':{'slash':1}, 'slots':['slash']},
    {'points':True, 'ranks':{}, 'slots':[None]*4},
    {'points':2, 'ranks':{'slash':1,'whirlwind':1,'charge':1,'war_cry':1}, 'slots':['slash','slash',None,None]},
    {'points':2, 'ranks':{'slash':1,'whirlwind':1,'charge':1,'war_cry':1,'burning_soul':1}, 'slots':[None]*4},
])
def test_corrupt_saved_build_rejected_without_modification(tmp_path,payload):
    path=tmp_path/'game.db';app=Application.open(path,log=lambda _:None);app.close()
    with sqlite3.connect(path) as db: db.execute('UPDATE characters SET skill_build_json=?',(json.dumps(payload),))
    before=path.read_bytes()
    with pytest.raises(PersistenceError): Application.open(path,log=lambda _:None)
    assert path.read_bytes()==before


def test_six_migration_failure_rolls_back(tmp_path, monkeypatch):
    from scriptfall.persistence.database import Database
    path=tmp_path/'old.db';engine=create_engine(f'sqlite:///{path}')
    with engine.begin() as conn:
        migrations.SchemaVersion.__table__.create(conn)
        conn.exec_driver_sql('INSERT INTO schema_version VALUES(1,5)')
        for m in migrations.MIGRATIONS[:5]: m(conn)
    engine.dispose()
    def broken(conn):
        migrations.version_six(conn)
        raise RuntimeError('injected migration failure')
    monkeypatch.setattr(migrations,'MIGRATIONS',(*migrations.MIGRATIONS[:5],broken))
    with pytest.raises((PersistenceError,RuntimeError)): Database(path)
    with sqlite3.connect(path) as db:
        assert db.execute('SELECT version FROM schema_version').fetchone()[0]==5
        assert 'skill_build_json' not in [r[1] for r in db.execute('PRAGMA table_info(characters)')]


@pytest.mark.parametrize('class_id', CLASSES)
def test_all_passive_loadout_and_basic_attack(class_id):
    game=Simulation(class_id,start='town',progression=Progression(10,0))
    for slot, passive in enumerate(CLASS_PASSIVES[class_id][:4]):
        command(game,LearnSkill(passive));command(game,EquipSkill(passive,slot))
    if len(CLASS_PASSIVES[class_id])<4:
        command(game,UnequipSkill(3))
    assert len(game.snapshot().skills)==min(4,len(CLASS_PASSIVES[class_id]))
    assert all(s.category=='passive' for s in game.snapshot().skills)
    game.start_training()
    command(game,Attack(game.enemies[0].id))
    for _ in range(100):game.tick()
    assert game.training.view.hits>0
    game.skills.validate_build()


@pytest.mark.parametrize('skill_id', SKILLS)
def test_rank_definitions_are_factual_immutable_and_data_driven(skill_id):
    original=SKILLS[skill_id]
    one=original.at_rank(1);five=original.at_rank(5)
    assert one==original
    assert five.damage_multiplier==pytest.approx(one.damage_multiplier*1.5)
    assert five.cooldown==pytest.approx(one.cooldown*original.rank_cooldown[4])
    assert five.resource_cost==pytest.approx(one.resource_cost*.85)
    assert five.buff_duration==pytest.approx(one.buff_duration if skill_id == 'patient_mark' else one.buff_duration*1.5)
    if original.category=='passive':
        assert all(m.flat==pytest.approx(n.flat*5) and m.percent==pytest.approx(n.percent*5)
                   for m,n in zip(five.passive_modifiers,one.passive_modifiers))
    assert original.at_rank(1)==one
    with pytest.raises(ValueError):original.at_rank(0)


def test_build_panel_renders_and_actual_slot_hotkey(monkeypatch):
    from scriptfall.ui.input import skill_slot
    monkeypatch.setenv('SDL_VIDEODRIVER','dummy')
    pygame.display.init();pygame.font.init()
    try:
        surface=pygame.Surface((480,270));font=pygame.font.Font(None,12)
        game=Simulation('mage',start='town')
        panel=BuildPanel(open=True)
        panel.draw(surface,game.snapshot(),font)
        command(game,UnequipSkill(0))
        assert skill_slot(game.snapshot(),1).skill_id=='frost_nova'
    finally:pygame.quit()


def test_six_build_fixtures_replay_and_fact_measurement():
    from tools.build_measurements import BUILDS,measure
    assert len(BUILDS)==6
    for name in BUILDS:
        facts=measure(name)
        assert facts==measure(name)
        assert facts['duration']==10
        assert facts['hits']>0 and facts['damage']>0 and facts['resource_used']>=0
        assert facts['passive_casts']>0
        assert len(facts['loadout'])==4


@pytest.mark.parametrize('method,args,expected', [
    ('learn_skill',('iron_skin',),LearnSkill('iron_skin')),
    ('upgrade_skill',('slash',),UpgradeSkill('slash')),
    ('equip_skill',('slash',3),EquipSkill('slash',3)),
    ('unequip_skill',(3,),UnequipSkill(3)),
    ('respec_skills',(),RespecSkills()),
])
def test_every_python_mutation_is_a_domain_command(method,args,expected):
    from scriptfall.game.commands import command_batch
    game=Simulation(start='town');api=PlayerAPI(game.snapshot,game.commands.submit)
    getattr(api,method)(*args)
    assert game.commands.drain()==(expected,)
    with pytest.raises(RuntimeError):
        with command_batch():
            getattr(api,method)(*args)
            raise RuntimeError('failed callback')
    assert game.commands.pending()==()


def test_unequipped_primary_attack_uses_starter_rank():
    game=Simulation('warrior',start='town')
    command(game,UpgradeSkill('slash'))
    command(game,UnequipSkill(0))
    game.start_training();command(game,Attack(game.enemies[0].id))
    upgraded_unloaded=game.training.view.damage
    command(game,RespecSkills());game.start_training()
    command(game,Attack(game.enemies[0].id))
    assert upgraded_unloaded==game.training.view.damage


def test_passive_stats_survive_death_and_completed_dungeon_return():
    from scriptfall.game.commands import ExitDungeon
    for die in (True, False):
        game=Simulation(start='town',progression=Progression(10,0))
        for slot,skill in enumerate(('iron_skin','endurance')):
            command(game,LearnSkill(skill));command(game,EquipSkill(skill,slot+2))
        before=game.player.stats.derived
        command(game,EnterDungeon(7))
        if die:
            game.player.hp=0
            game.tick()
        else:
            portal=next(o for o in game.world.objects.values() if o.kind=='exit')
            portal.state='active'
            game.player.x,game.player.y=game.world.terrain.center(portal.cell)
            command(game,ExitDungeon())
        assert game.world.kind=='town'
        assert game.player.stats.derived==before
        assert game.player.hp==game.player.max_hp==before.max_health
