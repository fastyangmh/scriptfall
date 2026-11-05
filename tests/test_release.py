"""Release boundaries: real saves, upgrades, character isolation and host UI."""
from dataclasses import replace
from pathlib import Path
import json
import sqlite3
from uuid import uuid4
import pytest
import pygame
import scriptfall
from scriptfall.application import Application
from scriptfall.paths import UserPaths, resource_path
from scriptfall.persistence import PersistenceError
from scriptfall.persistence.database import Database
from scriptfall.persistence.repositories import SaveRepository
from scriptfall.persistence import migrations
from scriptfall.persistence.mappers import now
from scriptfall.diagnostics import configure_logging, log_crash
from scriptfall.ui.release import Menu, title, recovery


def test_version_separate_from_api():
    assert scriptfall.__version__ == '1.0.0rc4'
    assert scriptfall.api_version == '1.0'
    import tomllib
    data = tomllib.loads(Path('pyproject.toml').read_text())
    assert data['tool']['setuptools']['dynamic']['version']['attr'] == 'scriptfall.version.__version__'


def test_paths_explicit_environment_and_platform(tmp_path, monkeypatch):
    monkeypatch.setenv('SCRIPTFALL_USER_DATA', str(tmp_path / 'env'))
    assert UserPaths.resolve().root == tmp_path / 'env'
    assert UserPaths.resolve(tmp_path).root == tmp_path
    monkeypatch.delenv('SCRIPTFALL_USER_DATA')
    from platformdirs import user_data_path
    assert UserPaths.resolve().root == user_data_path('Scriptfall', appauthor=False, roaming=False)
    with pytest.raises(ValueError): UserPaths(tmp_path).script('../escape')


def test_script_migration_is_byte_preserving_and_exclusive(tmp_path):
    paths = UserPaths(tmp_path / 'data'); legacy = tmp_path / 'player.py'
    source = b'# custom\r\ndef update():\r\n    pass\r\n'
    legacy.write_bytes(source)
    character = str(uuid4())
    script = paths.prepare_script(character, legacy)
    assert script.read_bytes() == legacy.read_bytes() == source
    script.write_bytes(b'# edited')
    assert paths.prepare_script(character, legacy).read_bytes() == b'# edited'
    assert legacy.read_bytes() == source
    second = paths.prepare_script(str(uuid4()))
    assert second != script and 'nearest_enemy' in second.read_text()


def test_character_switching_scopes_all_owned_state(tmp_path):
    from random import Random
    from scriptfall.game.items.generation import generate_item
    from scriptfall.game.items.models import Rarity
    from scriptfall.game.commands import EquipItem
    from scriptfall.persistence.mappers import RunRecord
    path = tmp_path / 'save.db'; paths = UserPaths(tmp_path)
    warrior = Application.open(path, new=True, name='Austin')
    wid = warrior.state.character_id
    item = generate_item('iron_sword', Rarity.LEGENDARY, 37, Random(1), class_id='warrior')
    warrior.simulation.items.inventory.add(item)
    warrior.simulation.commands.submit(EquipItem(item.id)); warrior.tick()
    warrior.simulation.crafting.balances['scrap'] = 17
    warrior.simulation.crafting.unlocked.add(item.legendary_power_id)
    stamp = now()
    warrior.state = replace(warrior.state, level=20, experience=0, skill_points=40, entered_runs=2, completed_runs=2,
        runs=(RunRecord(str(uuid4()),1,0,'warrior',stamp,stamp,True,True,tier=7,level_at_start=20,level_at_completion=20),
              RunRecord(str(uuid4()),2,1,'warrior',stamp,stamp,True,True,tier=7,level_at_start=20,level_at_completion=20,challenge=1)))
    warrior.database.close()
    # Restore declared valid history through the repository; active runtime remains ordinary.
    db = Database(path); SaveRepository(db).save(replace(warrior.state,
        equipment=warrior.simulation.items.equipment.items(), materials=(('scrap',17),('arcane_dust',0),('legendary_essence',0)),
        legendary_library=(item.legendary_power_id,))); db.close()
    ws = paths.prepare_script(wid); ws.write_text('# Warrior custom\ndef update(): pass\n')
    mage = Application.open(path, new=True, class_id='mage', name='Nova'); mid = mage.state.character_id
    assert mage.state.level == 1 and not mage.state.inventory and not mage.state.equipment
    assert not mage.state.runs and not mage.state.legendary_library
    assert all(q == 0 for _,q in mage.state.materials)
    ms = paths.prepare_script(mid); mage.close()
    warrior = Application.open(path, character_id=wid)
    assert warrior.state.name == 'Austin' and warrior.state.level == 20
    assert warrior.state.equipment[0][1] == item
    assert dict(warrior.state.materials)['scrap'] == 17
    scriptfall.bind(warrior.simulation)
    assert scriptfall.world.highest_completed_challenge() == 1
    assert ws.read_text().startswith('# Warrior custom') and ms != ws
    assert len(warrior.repository.characters()) == 2
    warrior.close()


@pytest.mark.parametrize('version', [2,3,4,5])
def test_frozen_schema_migration_matrix_and_single_backup(tmp_path, version):
    from sqlalchemy import create_engine
    path = tmp_path / 'old.db'; engine = create_engine(f'sqlite:///{path}')
    character = str(uuid4()); stamp = now()
    with engine.begin() as connection:
        migrations.SchemaVersion.__table__.create(connection)
        connection.execute(migrations.SchemaVersion.__table__.insert().values(id=1,version=version))
        for migration in migrations.MIGRATIONS[:version]: migration(connection)
        connection.execute(migrations.Character.__table__.insert().values(id=character,name='Historical',class_id='warrior',
            created_at=stamp,last_played_at=stamp,seed=123,entered_runs=0,completed_runs=0))
        connection.execute(migrations.Setting.__table__.insert().values(key='active_character',value_json=json.dumps(character)))
    engine.dispose()
    with sqlite3.connect(path) as connection: before = tuple(connection.iterdump())
    app = Application.open(path); assert app.state.character_id == character; app.close()
    backup = path.with_suffix('.db.bak')
    assert backup.exists() == (version < migrations.CURRENT_VERSION)
    if backup.exists():
        with sqlite3.connect(backup) as connection: assert tuple(connection.iterdump()) == before
        retained = backup.read_bytes()
        app = Application.open(path); app.close()
        assert backup.read_bytes() == retained


def test_legacy_save_import_once_and_failure_retains_source(tmp_path):
    legacy = tmp_path / 'legacy.db'; app = Application.open(legacy, name='Upgrade')
    identity = app.state.character_id; app.close(); source = legacy.read_bytes()
    paths = UserPaths(tmp_path / 'installed'); logs = []
    assert paths.import_save(legacy, logs.append)
    assert not paths.import_save(legacy, logs.append)
    assert legacy.read_bytes() == source
    app = Application.open(paths.database); assert app.state.character_id == identity; app.close()
    legacy.write_bytes(b'corrupt SQLite')
    target = UserPaths(tmp_path / 'failed')
    with pytest.raises(sqlite3.DatabaseError): target.import_save(legacy, logs.append)
    assert not target.database.exists() and legacy.read_bytes() == b'corrupt SQLite'


@pytest.mark.parametrize('sql', ["UPDATE item_instances SET base_id='gone'", "UPDATE item_affixes SET definition_id='gone'",
    "UPDATE schema_version SET version=999", "UPDATE inventory_slots SET item_id='foreign'"])
def test_corrupt_save_never_modified(tmp_path, sql):
    from random import Random
    from scriptfall.game.items.generation import generate_item
    from scriptfall.game.items.models import Rarity
    path = tmp_path / 'save.db'; app = Application.open(path)
    app.simulation.items.inventory.add(generate_item('iron_sword',Rarity.RARE,12,Random(2))); app.close()
    with sqlite3.connect(path) as connection: connection.execute(sql)
    before = path.read_bytes()
    with pytest.raises(PersistenceError):
        db = Database(path)
        try: SaveRepository(db).check_all()
        finally: db.close()
    assert path.read_bytes() == before


def test_bounded_host_logs_exclude_script_contents(tmp_path):
    logger = configure_logging(UserPaths(tmp_path))
    try: raise RuntimeError('host failure')
    except RuntimeError as error: log_crash(logger,error)
    handler = logger.handlers[0]
    assert handler.maxBytes == 1048576 and handler.backupCount == 2
    handler.flush(); data = (tmp_path/'logs'/'scriptfall.log').read_text()
    assert scriptfall.__version__ in data and 'RuntimeError: host failure' in data
    assert 'raise RuntimeError' not in data


def test_package_resource_discovery_from_foreign_cwd(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert resource_path('assets','manifest.json').is_file()
    from scriptfall.ui.assets import Assets
    assert Assets().path('sprites','mage').is_file()


@pytest.fixture
def display(monkeypatch):
    monkeypatch.setenv('SDL_VIDEODRIVER','dummy')
    pygame.display.init(); pygame.font.init(); pygame.display.set_mode((960,540))
    yield
    pygame.quit()


def key(k): return pygame.event.Event(pygame.KEYDOWN,key=k,mod=0)

def tap(k): return [key(k), pygame.event.Event(pygame.KEYUP, key=k)]


def test_clean_title_does_not_create_character(display,tmp_path):
    paths = UserPaths(tmp_path); logger = configure_logging(paths)
    assert title(paths,paths.database,logger,frames=1) is None
    db=Database(paths.database); assert not SaveRepository(db).characters(); db.close()


def test_title_new_mage_flow(display,tmp_path,monkeypatch):
    paths=UserPaths(tmp_path); logger=configure_logging(paths)
    schedule=iter([tap(pygame.K_RETURN), [pygame.event.Event(pygame.TEXTINPUT,text='Nova'), *tap(pygame.K_RETURN), *tap(pygame.K_RETURN)],
                   [*tap(pygame.K_DOWN), *tap(pygame.K_RETURN)]])
    monkeypatch.setattr(pygame.event,'get',lambda:next(schedule,[]))
    result=title(paths,paths.database,logger,frames=5)
    assert result == dict(new=True,character_id=None,name='Nova',class_id='mage')


def test_recovery_screen_preserves_corrupt_file(display,tmp_path,monkeypatch):
    paths=UserPaths(tmp_path); paths.database.write_bytes(b'broken')
    schedule=iter([[*tap(pygame.K_DOWN), *tap(pygame.K_RETURN)], [*tap(pygame.K_UP), *tap(pygame.K_RETURN)]])
    monkeypatch.setattr(pygame.event,'get',lambda:next(schedule,[]))
    assert not recovery(paths, frames=5)
    assert paths.database.read_bytes() == b'broken'


def test_settings_without_character_survive_creation(tmp_path):
    db=Database(tmp_path/'save.db'); repo=SaveRepository(db)
    preferences=replace(repo.preferences(),fullscreen=True,master_volume=.2)
    repo.save_preferences(preferences); db.close()
    app=Application.open(tmp_path/'save.db'); assert app.preferences == preferences; app.close()


def test_preferences_corruption_uses_save_recovery_error(tmp_path):
    database = Database(tmp_path / 'save.db')
    repository = SaveRepository(database)
    try:
        repository.save_preferences(repository.preferences())
        with sqlite3.connect(database.path) as connection:
            connection.execute("UPDATE settings SET value_json='invalid JSON' WHERE key='automation'")
        before = database.path.read_bytes()
        with pytest.raises(PersistenceError, match='Cannot load preferences'):
            repository.preferences()
        assert database.path.read_bytes() == before
    finally:
        database.close()


def test_preferences_write_failure_uses_save_recovery_error(tmp_path, monkeypatch):
    from sqlalchemy.exc import SQLAlchemyError

    database = Database(tmp_path / 'save.db')
    repository = SaveRepository(database)
    preferences = repository.preferences()
    try:
        def fail():
            raise SQLAlchemyError('write failed')

        monkeypatch.setattr(database.sessions, 'begin', fail)
        with pytest.raises(PersistenceError, match='Cannot save preferences'):
            repository.save_preferences(preferences)
    finally:
        database.close()


def test_scrolled_menu_click_only_selects_visible_rows(display):
    menu = Menu('Characters', tuple(f'Character {i}' for i in range(20)))
    menu.selected = 19
    canvas = pygame.Surface((480, 270))
    menu.draw(canvas, pygame.font.Font(None, 14))
    from scriptfall.ui.display import DisplayTransform
    transform = DisplayTransform(canvas.get_size(), canvas.get_size())
    for y in (menu.option_y - 1, 265):
        event = pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(60, y))
        assert menu.handle(event, transform) is None
        assert menu.selected == 19
    event = pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(60, menu.option_y + 1))
    assert menu.handle(event, transform) == menu.options[menu.scroll]


def test_existing_populated_upgrade_preserves_code_and_all_state(tmp_path):
    from random import Random
    from scriptfall.game.items.generation import generate_item
    from scriptfall.game.items.models import Rarity
    from scriptfall.persistence.mappers import logical_snapshot
    old=UserPaths(tmp_path/'old'); old.root.mkdir()
    app=Application.open(old.database,name='Existing',class_id='mage')
    item=generate_item('oak_staff',Rarity.LEGENDARY,37,Random(4),class_id='mage')
    app.simulation.items.inventory.add(item)
    app.simulation.crafting.balances['legendary_essence']=5
    app.simulation.crafting.unlocked.add(item.legendary_power_id)
    app.set_preferences(presentation=replace(app.preferences,master_volume=.3,reduced_flashes=True))
    before=logical_snapshot(app.capture()); identity=app.state.character_id; app.close()
    original=old.database.read_bytes()
    legacy=old.root/'player.py'; source=b'# personal strategy\r\ndef update(): pass\r\n'; legacy.write_bytes(source)
    new=UserPaths(tmp_path/'new'); assert new.import_save(old.database,lambda _:None)
    script=new.prepare_script(identity,legacy)
    app=Application.open(new.database)
    assert logical_snapshot(app.capture())==before
    app.close()
    assert script.read_bytes()==legacy.read_bytes()==source
    assert old.database.read_bytes()==original


def test_build_configuration_has_native_entry_docs_and_no_player_script():
    import importlib.util
    spec=importlib.util.spec_from_file_location('release_builder',Path('tools/build_release.py'))
    module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    manifest = json.loads(Path('src/scriptfall/assets/manifest.json').read_text())
    assert module.validate_assets() == sum(len(manifest[category]) for category in ('sprites', 'sounds'))
    for role, base in (('crypt_mauler', 'zombie'), ('ember_cantor', 'pyromancer')):
        assert manifest['sprites'][role] != manifest['sprites'][base]
        assert manifest['actors'][role] == manifest['actors'][base]
    for target in ('macos','windows'):
        output,command=module.configuration(target)
        assert scriptfall.__version__ in output.name
        assert '--windowed' in command and '--onedir' in command
        assert not any('player.py' in str(a) for a in command)
        assert any('release-documentation:scriptfall/resources' in str(a) for a in command)
    for path in Path('src/scriptfall').rglob('*.py'):
        assert '/Users/' not in path.read_text()


def test_invalid_utf8_code_is_a_script_error_and_is_preserved(tmp_path):
    from scriptfall.ui.programming import ProgrammingUI
    from scriptfall.scripting.runtime import ScriptRuntime,ScriptState
    source=b'def update():\n    pass\n#\xff'
    path=tmp_path/'player.py'; path.write_bytes(source)
    programming=ProgrammingUI(path)
    runtime=ScriptRuntime(path,lambda _:None)
    assert not runtime.run() and runtime.state==ScriptState.ERROR
    assert path.read_bytes()==source
    assert '\ufffd' in programming.editor.text


def test_duplicate_character_labels_select_correct_record(display,tmp_path,monkeypatch):
    paths=UserPaths(tmp_path); logger=configure_logging(paths)
    first=Application.open(paths.database,new=True,name='Same'); first.close()
    second=Application.open(paths.database,new=True,name='Same'); second.close()
    db=Database(paths.database); rows=SaveRepository(db).characters(); db.close()
    assert rows[0][1:] == rows[1][1:]
    schedule=iter([[*tap(pygame.K_DOWN), *tap(pygame.K_RETURN)], [*tap(pygame.K_DOWN), *tap(pygame.K_RETURN)]])
    monkeypatch.setattr(pygame.event,'get',lambda:next(schedule,[]))
    assert title(paths,paths.database,logger,frames=4)['character_id']==rows[1][0]


def test_frozen_engine_frames_do_not_consume_player_line_budget(tmp_path):
    from types import ModuleType
    from scriptfall.scripting.runtime import execution_budget,ExecutionLimit
    engine=ModuleType('scriptfall.game.frozen_probe')
    exec(compile('def work():\n    for _ in range(100):\n        pass\n','scriptfall/game/frozen_probe.py','exec'),engine.__dict__)
    script=str(tmp_path/'player.py')
    code=compile('helper.work()',script,'exec')
    with execution_budget(script,1,20):
        exec(code,{'helper':engine,'__name__':'_scriptfall_player'})
    engine.__dict__['__name__']='player_helper'
    with pytest.raises(ExecutionLimit):
        with execution_budget(script,1,20):
            exec(code,{'helper':engine,'__name__':'_scriptfall_player'})
