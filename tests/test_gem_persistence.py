"""Character-owned gem boards survive upgrades, and build presets cannot duplicate loot."""
from contextlib import closing
from dataclasses import replace
import json
import sqlite3
from uuid import uuid4

import pytest
from sqlalchemy import create_engine

from scriptfall.application import Application
from scriptfall.game.attributes import ATTRIBUTE_IDS
from scriptfall.game.classes import CLASSES
from scriptfall.game.commands import ApplyBuildPreset, SaveBuildPreset
from scriptfall.game.presets import preview_preset
from scriptfall.persistence import PersistenceError
from scriptfall.persistence import migrations
from scriptfall.persistence.mappers import now


def historical_save(path, class_id, *, damaged=False):
    """Write the real schema-16 tables, skill ranks, non-contiguous keys and a v1 recipe."""
    identity, preset_id, stamp = str(uuid4()), str(uuid4()), now()
    starters = CLASSES[class_id].skills
    ranks = dict.fromkeys(starters, 1)
    bindings = (None, starters[0], None, starters[1])
    engine = create_engine(f'sqlite:///{path}')
    try:
        with engine.begin() as connection:
            migrations.SchemaVersion.__table__.create(connection)
            connection.exec_driver_sql('INSERT INTO schema_version VALUES (1,16)')
            for migration in migrations.MIGRATIONS[:16]:
                migration(connection)
            connection.execute(migrations.Character.__table__.insert().values(id=identity, name='Historical',
                class_id=class_id, created_at=stamp, last_played_at=stamp, seed=47, entered_runs=0, completed_runs=0))
            build = dict(points=40, ranks=ranks, slots=['missing_skill', None, None, None] if damaged else bindings)
            connection.exec_driver_sql('UPDATE characters SET level=20, gold=29, skill_build_json=? WHERE id=?',
                                       (json.dumps(build), identity))
            connection.exec_driver_sql("INSERT INTO settings VALUES ('active_character',?)", (json.dumps(identity),))
            payload = dict(version=1, allocations=[(key, 0) for key in ATTRIBUTE_IDS], ranks=list(ranks.items()), slots=bindings)
            connection.exec_driver_sql("INSERT INTO build_presets VALUES (?,?,0,'Original',?,?)",
                                       (preset_id, identity, class_id, json.dumps(payload)))
    finally:
        engine.dispose()
    return identity, preset_id, ranks, bindings


@pytest.mark.parametrize('class_id', CLASSES)
def test_schema16_board_and_old_preset_roundtrip(tmp_path, class_id):
    path = tmp_path / 'old.db'
    identity, preset_id, ranks, bindings = historical_save(path, class_id)
    original_dump = database_dump(path)
    app = Application.open(path, log=lambda _: None)
    try:
        book = app.simulation.skills
        assert app.state.character_id == identity and app.state.gold == 29
        assert (book.skill_points, book.ranks) == (40, ranks)
        assert book.board.bindings == bindings and set(book.equipped_ids) == set(r for r in bindings if r)
        assert book.board.auto_cast is False
        old = app.simulation.presets.records[0]
        assert old.id == preset_id and old.gem_layout is None
        preview = preview_preset(app.simulation.snapshot(), preset_id)
        assert preview.valid and preview.gem_layout_after == book.board.layout
        app.simulation._command(ApplyBuildPreset(preset_id))
        assert book.board.layout == preview.gem_layout_after
        assert app.close()
    finally:
        app.database.close()
    assert database_dump(path.with_suffix('.db.bak')) == original_dump
    app = Application.open(path, log=lambda _: None)
    try:
        assert app.state.gem_board.bindings == bindings
        assert app.state.gem_board == app.simulation.skills.board
        assert app.state.build_presets == (old,)
    finally:
        app.database.close()


def database_dump(path):
    with closing(sqlite3.connect(path)) as connection:
        return tuple(connection.iterdump())


def test_invalid_legacy_board_aborts_migration_without_partial_ddl(tmp_path):
    path = tmp_path / 'damaged.db'
    historical_save(path, 'mage', damaged=True)
    original = database_dump(path)
    with pytest.raises(PersistenceError, match='Cannot migrate skill gems'):
        Application.open(path, log=lambda _: None)
    assert database_dump(path) == database_dump(path.with_suffix('.db.bak')) == original


def test_preset_applies_only_layout_and_rolls_back_failed_save(tmp_path):
    path = tmp_path / 'gems.db'
    app = Application.open(path, new=True, class_id='mage', log=lambda _: None)
    try:
        game, book = app.simulation, app.simulation.skills
        assert book.board.auto_cast
        target = book.board.place('swift_link', 1, 1, learned=book.ranks)
        book.set_board(target)
        game._command(SaveBuildPreset('Haste'))
        recipe = game.presets.records[0]
        assert recipe.gem_layout == target.layout

        # Earn new loot after taking the recipe. Applying an older arrangement
        # may move owned gems, but cannot spend or manufacture a second copy.
        current = replace(target.remove('swift_link'), auto_cast=False).reward(42, boss=True, learned=book.ranks)
        assert current.stock != target.stock and current.ash > target.ash
        book.set_board(current)
        preview = preview_preset(game.snapshot(), recipe.id)
        assert preview.valid and preview.gem_layout_before == current.layout
        assert preview.gem_layout_after == target.layout
        assert app.save()

        persist = game.presets.persist
        game.presets.persist = lambda: False
        game._command(ApplyBuildPreset(recipe.id))
        assert game.events.views()[-1].type == 'preset_rejected' and book.board == current
        game.presets.persist = persist
        game._command(ApplyBuildPreset(recipe.id))
        assert book.board == current.with_layout(target.layout, learned=book.ranks)
        assert app.close()
    finally:
        app.database.close()

    app = Application.open(path, log=lambda _: None)
    try:
        assert app.state.gem_board == book.board
        assert app.state.build_presets == (recipe,)
        with closing(sqlite3.connect(path)) as database:
            payload = json.loads(database.execute('SELECT payload_json FROM build_presets').fetchone()[0])
        assert set(payload['gems']) == {'placements', 'bindings', 'auto_cast', 'shapes'}
    finally:
        app.database.close()


def test_rejects_tampered_board_without_resetting_player_inventory(tmp_path):
    path = tmp_path / 'tampered.db'
    app = Application.open(path, new=True, class_id='mage', log=lambda _: None)
    assert app.close()
    with closing(sqlite3.connect(path)) as database, database:
        board = json.loads(database.execute('SELECT gem_board_json FROM characters').fetchone()[0])
        board['bindings'] = [None] * 4
        database.execute('UPDATE characters SET gem_board_json=?', (json.dumps(board),))
    original = path.read_bytes()
    with pytest.raises(PersistenceError, match='quick bindings'):
        Application.open(path, log=lambda _: None)
    assert path.read_bytes() == original


def test_unmastered_dropped_skill_persists_and_recipe_cannot_recreate_a_missing_copy(tmp_path):
    path = tmp_path / 'drop.db'
    app = Application.open(path, new=True, class_id='mage', log=lambda _: None)
    try:
        game, book = app.simulation, app.simulation.skills
        owned = replace(book.board.remove('frost_nova'), stock=book.board.stock + (('flame_wave', 1),))
        book.set_board(owned.place('flame_wave', 3, 0, learned=book.ranks))
        assert 'flame_wave' not in book.ranks
        game._command(SaveBuildPreset('Physical gem'))
        recipe = game.presets.records[0]
        assert preview_preset(game.snapshot(), recipe.id).valid
        assert app.close()
    finally:
        app.database.close()

    app = Application.open(path, log=lambda _: None)
    try:
        game, book = app.simulation, app.simulation.skills
        assert 'flame_wave' in book.equipped_ids and 'flame_wave' not in book.ranks
        removed = book.board.remove('flame_wave')
        missing = replace(removed, stock=tuple(entry for entry in removed.stock if entry[0] != 'flame_wave'))
        book.set_board(missing)
        assert not preview_preset(game.snapshot(), recipe.id).valid
        game._command(ApplyBuildPreset(recipe.id))
        assert game.events.views()[-1].type == 'preset_rejected' and book.board == missing
    finally:
        app.database.close()


def test_preset_remembers_selected_shape_without_restoring_copy_counts(tmp_path):
    path = tmp_path / 'variants.db'
    app = Application.open(path, new=True, class_id='mage', log=lambda _: None)
    try:
        game, book = app.simulation, app.simulation.skills
        base = replace(book.board, stock=book.board.stock + (('fireball', 1),),
                       variant_stock=(('fireball', 'compact', 1),))
        compact = base.select_shape('fireball', 'compact', learned=book.ranks)
        book.set_board(compact)
        game._command(SaveBuildPreset('Compact'))
        recipe = game.presets.records[0]
        assert dict(recipe.gem_layout.shapes) == {'fireball': 'compact'}
        grown = base.reward(46, boss=True, learned=book.ranks)
        book.set_board(grown)
        preview = preview_preset(game.snapshot(), recipe.id)
        assert preview.valid and preview.gem_layout_after.shapes == (('fireball', 'compact'),)
        assert not game.snapshot().build_presets[0].matches_current
        game._command(ApplyBuildPreset(recipe.id))
        assert book.board.selected_shape('fireball', book.ranks) == 'compact'
        assert (book.board.stock, book.board.variant_stock, book.board.ash) == (grown.stock, grown.variant_stock, grown.ash)
        assert app.close()
    finally:
        app.database.close()

    app = Application.open(path, log=lambda _: None)
    try:
        restored = app.simulation.skills
        assert restored.board == book.board
        assert restored.board.shape_counts('fireball', restored.ranks) == (('base', 1), ('compact', 1))
        assert app.simulation.snapshot().build_presets[0].matches_current
        legacy = replace(recipe, gem_layout=None)
        app.simulation.presets.records = (legacy,)
        preview = preview_preset(app.simulation.snapshot(), legacy.id)
        assert preview.valid and dict(preview.gem_layout_after.shapes) == {'fireball': 'compact'}
    finally:
        app.database.close()
