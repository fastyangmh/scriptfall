"""F1 allocation contracts across domain, presentation, API and fresh readers."""
from dataclasses import FrozenInstanceError, replace
import pytest
import pygame
from scriptfall.application import Application
from scriptfall.game.attributes import (ATTRIBUTE_IDS, ZERO_ALLOCATIONS, PROFILES,
    available_points, preview_snapshot, validate_allocations)
from scriptfall.game.classes import CLASSES
from scriptfall.game.commands import AllocateAttribute, ResetAttributes, CommandQueue, command_batch
from scriptfall.game.progression import Progression, LEVEL_CAP, XP_TABLE
from scriptfall.game.simulation import Simulation
from scriptfall.game.stats import calculate_stats, StatModifier
from scriptfall.persistence import PersistenceError
from scriptfall.scripting.api import PlayerAPI
from scriptfall.scripting.observations import observation_batch
from scriptfall.ui.builds import BuildPanel


def game_for(class_id='warrior', level=10):
    return Simulation(class_id, 11, start='town', progression=Progression(level))


@pytest.mark.parametrize('level', [1, 2, 10, LEVEL_CAP])
def test_budget(level):
    game = game_for(level=level)
    assert available_points(level, game.attributes.allocations) == level-1
    skills = game.skills.skill_points
    if level > 1:
        game._command(AllocateAttribute('strength', level-1))
        assert available_points(level, game.attributes.allocations) == 0
    assert game.skills.skill_points == skills


def test_multilevel_and_no_repeated_grants():
    game = game_for(level=1)
    game.grant_xp(sum(XP_TABLE[:5]), 'fixture')
    assert game.progression.level == 6
    assert available_points(6, game.attributes.allocations) == 5
    game._command(AllocateAttribute('strength', 2))
    for _ in range(5):
        game.snapshot()
    assert available_points(6, game.attributes.allocations) == 3


@pytest.mark.parametrize('class_id', CLASSES)
@pytest.mark.parametrize('attribute', ATTRIBUTE_IDS)
def test_class_effect_preview_apply_and_zero_legacy(class_id, attribute):
    game = game_for(class_id)
    stats = game.player.stats
    stats.recalculate((StatModifier('max_health', percent=.2), StatModifier('attack_power', percent=.1)))
    stats.set_equipment_modifiers((StatModifier('dexterity', flat=7), StatModifier('armor', flat=3)))
    stats.set_effect_modifiers((StatModifier('critical_chance', flat=.02),))
    legacy = calculate_stats(stats.base, stats.primary, stats.modifiers+stats.level_modifiers+stats.equipment_modifiers+stats.effect_modifiers)
    assert stats.derived == legacy
    old = game.snapshot()
    rng, events = game.rng.getstate(), game.events.views()
    vitals = stats.health, stats.resource
    preview = preview_snapshot(old, attribute, 3)
    assert (stats.health, stats.resource) == vitals
    assert game.rng.getstate() == rng and game.events.views() == events
    assert game.attributes.allocations == ZERO_ALLOCATIONS
    assert preview.before == legacy
    for m in preview.additional:
        assert m.flat == dict(PROFILES[class_id][ATTRIBUTE_IDS.index(attribute)])[m.stat]*3
    game._command(AllocateAttribute(attribute, 3))
    assert stats.derived == preview.after
    assert old.stats == legacy and old.attribute_allocations == ZERO_ALLOCATIONS
    assert game.snapshot().stats != old.stats
    game._command(ResetAttributes())
    assert stats.derived == legacy
    assert (stats.health, stats.resource) == vitals
    with pytest.raises(FrozenInstanceError):
        preview.remaining = 50


@pytest.mark.parametrize('quantity', [0, -1, True, 1.5, '1', None, 10**100])
def test_bad_quantities_atomic(quantity):
    game = game_for()
    before = game.attributes.allocations, game.player.stats.derived
    game._command(AllocateAttribute('strength', quantity))
    assert before == (game.attributes.allocations, game.player.stats.derived)
    assert game.events.views()[-1].type == 'attributes_rejected'
    if quantity != 10**100:
        with pytest.raises((ValueError, TypeError)):
            CommandQueue().submit(AllocateAttribute('strength', quantity))


@pytest.mark.parametrize('id', ['vitality', '', None, [], True])
def test_bad_ids(id):
    game = game_for()
    game._command(AllocateAttribute(id))
    assert game.attributes.allocations == ZERO_ALLOCATIONS
    with pytest.raises(ValueError):
        preview_snapshot(game.snapshot(), id)


@pytest.mark.parametrize('kind,hp', [('dungeon', 10), ('training', 10), ('town', 0)])
def test_town_eligibility(kind, hp):
    game = game_for()
    game._command(AllocateAttribute('strength'))
    old = game.attributes.allocations
    game.world.kind = kind
    game.player.hp = hp
    game._command(AllocateAttribute('dexterity'))
    game._command(ResetAttributes())
    assert game.attributes.allocations == old


def test_cap_disclosed():
    game = game_for('ranger')
    game.player.stats.recalculate((StatModifier('critical_chance', flat=1),))
    preview = preview_snapshot(game.snapshot(), 'dexterity')
    assert 'critical_chance' in preview.limited
    assert preview.after.critical_chance == preview.before.critical_chance == 1
    game._command(AllocateAttribute('dexterity'))
    assert game.player.stats.derived == preview.after


def test_vitals_no_healing_and_rollback():
    game = game_for('mage')
    game.player.hp = 20
    game.player.stats.resource = 10
    for _ in range(4):
        game._command(AllocateAttribute('strength', 4))
        game._command(AllocateAttribute('intelligence', 4))
        game._command(ResetAttributes())
        assert (game.player.hp, game.player.stats.resource) == (20, 10)
    game._command(AllocateAttribute('strength', 4))
    game.player.hp = game.player.max_hp
    old_hp = game.player.hp
    game.attributes.persist = lambda: False
    game._command(ResetAttributes())
    assert game.player.hp == old_hp
    assert dict(game.attributes.allocations)['strength'] == 4


def test_api_manual_confirmation_cancel_and_parity():
    game = game_for()
    panel = BuildPanel(open=True, attributes_tab=True)
    submit = game.commands.submit
    key = lambda k: pygame.event.Event(pygame.KEYDOWN, key=k)
    panel.handle(key(pygame.K_RETURN), game.snapshot(), submit)
    assert panel.pending_attribute == 'strength' and not game.commands.pending()
    panel.handle(key(pygame.K_ESCAPE), game.snapshot(), submit)
    assert panel.pending_attribute is None and game.attributes.allocations == ZERO_ALLOCATIONS
    panel.handle(key(pygame.K_RETURN), game.snapshot(), submit)
    panel.handle(key(pygame.K_RETURN), game.snapshot(), submit)
    manual_command, = game.commands.drain()
    api = PlayerAPI(game.snapshot, submit)
    api.allocate_attribute('strength')
    assert game.commands.drain() == (manual_command,)
    game._command(manual_command)
    assert api.attribute_points == 8
    assert api.attributes()[0].allocated == 1
    panel.handle(key(pygame.K_r), game.snapshot(), submit)
    panel.handle(key(pygame.K_ESCAPE), game.snapshot(), submit)
    assert not game.commands.pending()
    panel.handle(key(pygame.K_r), game.snapshot(), submit)
    panel.handle(key(pygame.K_RETURN), game.snapshot(), submit)
    reset, = game.commands.drain()
    api.reset_attributes()
    assert game.commands.drain() == (reset,) == (ResetAttributes(),)


def test_stale_preview_execution_and_observation_batches():
    game = game_for(level=2)
    api = PlayerAPI(game.snapshot, game.commands.submit)
    with observation_batch(), command_batch():
        assert api.attribute_points == 1
        api.allocate_attribute('strength')
        assert api.attribute_points == 1
        api.allocate_attribute('dexterity')
    for command in game.commands.drain():
        game._command(command)
    assert api.attribute_points == 0
    assert game.events.views()[-1].type == 'attributes_rejected'


@pytest.mark.parametrize('class_id', CLASSES)
def test_save_load_isolation_and_legacy_budget(tmp_path, class_id):
    path = tmp_path/'f1.db'
    app = Application.open(path, new=True, class_id=class_id, log=lambda _:None)
    id = app.state.character_id
    app.simulation.grant_xp(sum(XP_TABLE[:9]), 'fixture')
    assert app.save()
    app.database.close()
    app = Application.open(path, character_id=id, log=lambda _:None)
    assert available_points(10, app.simulation.attributes.allocations) == 9
    app.simulation._command(AllocateAttribute('intelligence', 4))
    expected = app.simulation.player.stats.derived
    app.database.close()
    fresh = Application.open(path, character_id=id, log=lambda _:None)
    assert fresh.simulation.player.stats.derived == expected
    assert available_points(10, fresh.simulation.attributes.allocations) == 5
    fresh.database.close()
    other = Application.open(path, new=True, class_id=class_id, log=lambda _:None)
    assert other.simulation.attributes.allocations == ZERO_ALLOCATIONS
    other.database.close()
    fresh = Application.open(path, character_id=id, log=lambda _:None)
    assert dict(fresh.simulation.attributes.allocations)['intelligence'] == 4
    fresh.database.close()


def test_persistence_failure_preserves_unrelated_pending_retry(tmp_path, monkeypatch):
    app = Application.open(tmp_path/'f1.db', new=True, log=lambda _:None)
    game = app.simulation
    game.grant_xp(sum(XP_TABLE[:3]), 'fixture')
    app._revision += 1
    save = app.repository.save
    def fail(state, **kwargs):
        raise PersistenceError('injected failure')
    monkeypatch.setattr(app.repository, 'save', fail)
    game._command(AllocateAttribute('strength'))
    assert game.attributes.allocations == ZERO_ALLOCATIONS and app.pending_save
    assert game.events.views()[-1].type == 'attributes_rejected'
    monkeypatch.setattr(app.repository, 'save', save)
    assert app.save()
    id = app.state.character_id
    app.database.close()
    fresh = Application.open(tmp_path/'f1.db', character_id=id, log=lambda _:None)
    assert fresh.simulation.progression.level == 4
    assert fresh.simulation.attributes.allocations == ZERO_ALLOCATIONS
    fresh.simulation._command(AllocateAttribute('strength'))
    assert fresh.simulation.events.views()[-1].type == 'attributes_changed'
    fresh.database.close()
    reader = Application.open(tmp_path/'f1.db', character_id=id, log=lambda _:None)
    assert dict(reader.simulation.attributes.allocations)['strength'] == 1
    reader.database.close()


@pytest.mark.parametrize('allocations', [(("strength", 10), ("dexterity", 0), ("intelligence", 0)),
    (("strength", True), ("dexterity", 0), ("intelligence", 0)),
    (("strength", -1), ("dexterity", 0), ("intelligence", 0)),
    (("strength", 1), ("strength", 0), ("intelligence", 0))])
def test_corrupt_allocations(allocations):
    with pytest.raises(ValueError):
        validate_allocations(10, allocations)


@pytest.mark.parametrize('class_id', CLASSES)
def test_schema11_migration_preserves_fields_and_scripts_exactly(tmp_path, class_id):
    import sqlite3
    from tools.historical_save_fixture import historical_fixture
    app = Application.open(tmp_path/'old.db', new=True, class_id=class_id, log=lambda _:None)
    app.simulation.grant_xp(sum(XP_TABLE[:19]), 'old fixture')
    app.simulation.economy.wallet.gain(57)
    app.simulation.crafting.balances['scrap'] = 8
    app.close()
    expected = replace(app.state, gem_board=replace(app.state.gem_board, auto_cast=False))
    historical_fixture(tmp_path/'old.db', 11)
    script = tmp_path/'personal.py'
    content = b'# Unicode \xe7\xad\x96\xe7\x95\xa5\r\ndef update(): pass\r\n'
    script.write_bytes(content)
    with sqlite3.connect(tmp_path/'old.db') as db:
        columns = [r[1] for r in db.execute('PRAGMA table_info(characters)')]
        before = db.execute('SELECT '+','.join(columns)+' FROM characters').fetchall()
    for _ in range(2):
        reader = Application.open(tmp_path/'old.db', log=lambda _:None)
        assert reader.state == expected
        assert reader.simulation.attributes.allocations == ZERO_ALLOCATIONS
        assert available_points(20, reader.simulation.attributes.allocations) == 19
        reader.database.close()
    with sqlite3.connect(tmp_path/'old.db') as db:
        assert before == db.execute('SELECT '+','.join(columns)+' FROM characters').fetchall()
    assert script.read_bytes() == content


@pytest.mark.parametrize('payload', ['{"strength":1,"strength":2,"dexterity":0,"intelligence":0}',
    '{"strength":true,"dexterity":0,"intelligence":0}', '{"strength":1}', '[]',
    '{"strength":99,"dexterity":0,"intelligence":0}', 'null'])
def test_corrupt_database_rejected(tmp_path, payload):
    import sqlite3
    app = Application.open(tmp_path/'corrupt.db', new=True, log=lambda _:None)
    app.database.close()
    with sqlite3.connect(tmp_path/'corrupt.db') as db:
        db.execute('UPDATE characters SET attribute_allocations_json=?', (payload,))
    with pytest.raises(PersistenceError):
        Application.open(tmp_path/'corrupt.db', log=lambda _:None)


@pytest.mark.parametrize('class_id', CLASSES)
def test_attributes_offscreen_render_and_no_input_leak(class_id):
    game = game_for(class_id)
    pygame.font.init()
    font = pygame.font.Font(None, 12)
    surface = pygame.Surface((480, 270))
    panel = BuildPanel(open=True, attributes_tab=True)
    before = game.attributes.allocations
    for i in range(3):
        panel.attribute_selected = i
        panel.draw(surface, game.snapshot(), font)
        assert panel.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN), game.snapshot(), game.commands.submit)
        panel.draw(surface, game.snapshot(), font)
        assert panel.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE), game.snapshot(), game.commands.submit)
    panel.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_r), game.snapshot(), game.commands.submit)
    panel.draw(surface, game.snapshot(), font)
    assert game.attributes.allocations == before and not game.commands.pending()


def test_preview_modifier_order_and_precision():
    game = game_for('ranger')
    stats = game.player.stats
    stats.recalculate((StatModifier('critical_chance', flat=.00000000000001),))
    stats.set_equipment_modifiers((StatModifier('critical_chance', flat=.12345678901234),))
    stats.set_effect_modifiers((StatModifier('critical_chance', flat=.000000000000001),))
    preview = preview_snapshot(game.snapshot(), 'dexterity', 2)
    assert preview.before == stats.derived
    game._command(AllocateAttribute('dexterity', 2))
    assert preview.after == stats.derived


def test_public_runtime_attributes_share_one_observation_and_refresh(tmp_path):
    import scriptfall
    from scriptfall.scripting.runtime import ScriptRuntime
    game = game_for(level=3)
    reads = [0]
    snapshot = game.snapshot
    def counted():
        reads[0] += 1
        return snapshot()
    game.snapshot = counted
    scriptfall.bind(game)
    source = tmp_path/'f1.py'
    source.write_text('''from scriptfall import player, world
old = None
def update():
    global old
    if old is None:
        assert world.in_town()
        assert player.attribute_points == 2
        old = player.attributes()
        assert old[0].allocated == 0
        preview = player.preview_attribute("strength", 2)
        assert preview.remaining == 0
        player.allocate_attribute("strength", 2)
        assert player.attribute_points == 2
    else:
        assert old[0].allocated == 0
        assert player.attributes()[0].allocated == 2
        assert player.attribute_points == 0
''')
    runtime = ScriptRuntime(source, game.logs.append)
    runtime.update()
    assert not runtime.last_error
    assert reads[0] == 1
    game.tick()
    runtime.update()
    assert not runtime.last_error
    assert reads[0] == 2
