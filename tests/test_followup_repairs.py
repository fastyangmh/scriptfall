"""Regression contracts for incremental saves, bounded editing and safe overlays."""
from dataclasses import replace
import json
from random import Random
from types import SimpleNamespace
import pygame
import pytest
from sqlalchemy import event
from scriptfall.application import Application
from scriptfall.game.commands import Attack, EquipItem, Move, Stop
from scriptfall.game.items.generation import generate_item
from scriptfall.game.items.models import Rarity
from scriptfall.game.simulation import Simulation
from scriptfall.persistence import PersistenceError
from scriptfall.persistence.repositories import SaveRepository
from scriptfall.scripting.limits import MAX_SOURCE_BYTES
from scriptfall.ui.app import overlay_paused, submit_player_command
from scriptfall.ui.assets import Assets, AssetError
from scriptfall.ui.editor import CodeEditor, MAX_HISTORY_BYTES, MAX_HISTORY_EDITS
from scriptfall.ui.presentation import Presentation


def capture_sql(database):
    statements = []
    def record(connection, cursor, statement, parameters, context, executemany):
        statements.append(statement.lower())
    event.listen(database.engine, 'before_cursor_execute', record)
    return statements, record


def test_unchanged_save_retains_owned_rows_and_skips_history_reads(tmp_path):
    app = Application.open(tmp_path / 'save.db', new=True)
    for seed in range(8):
        app.simulation.items.inventory.add(generate_item('iron_sword', Rarity.RARE, 10, Random(seed)))
    assert app.save()
    statements, listener = capture_sql(app.database)
    try:
        assert app.save()
        owned = ('item_instances', 'item_affixes', 'inventory_slots', 'equipment_slots', 'stash_slots')
        assert not any(s.startswith(('insert', 'delete', 'update')) and any(t in s for t in owned) for s in statements)
        assert not any('dungeon_runs' in s for s in statements)
    finally:
        event.remove(app.database.engine, 'before_cursor_execute', listener)
        app.database.close()


def test_affixes_load_in_one_query_independent_of_item_count(tmp_path):
    app = Application.open(tmp_path / 'save.db', new=True)
    for seed in range(12):
        app.simulation.items.inventory.add(generate_item('iron_sword', Rarity.RARE, 10, Random(seed)))
    assert app.save()
    statements, listener = capture_sql(app.database)
    try:
        loaded = SaveRepository(app.database).load()
        assert len(loaded.inventory) == 12
        assert sum(s.startswith('select') and 'item_affixes' in s for s in statements) == 1
    finally:
        event.remove(app.database.engine, 'before_cursor_execute', listener)
        app.database.close()


def test_failed_commit_does_not_acknowledge_run_checkpoint(tmp_path, monkeypatch):
    app = Application.open(tmp_path / 'save.db', new=True)
    checkpoint = app.repository._committed_runs
    state = replace(app.state, last_played_at='2099-01-01T00:00:00+00:00')
    original = app.repository._save_items
    def fail(*args):
        raise PersistenceError('injected before commit')
    monkeypatch.setattr(app.repository, '_save_items', fail)
    with pytest.raises(PersistenceError, match='injected'):
        app.repository.save(state)
    assert app.repository._committed_runs == checkpoint
    monkeypatch.setattr(app.repository, '_save_items', original)
    app.repository.save(state)
    assert app.repository._committed_runs[1] == state.last_played_at
    app.database.close()


@pytest.mark.parametrize('text', ['x' * MAX_SOURCE_BYTES, '字' * (MAX_SOURCE_BYTES // 3) + 'x'])
def test_editor_utf8_boundary_is_atomic_for_insert_replace_and_save(tmp_path, text):
    path = tmp_path / 'player.py'
    path.write_text(text, encoding='utf-8')
    editor = CodeEditor(path)
    editor.move_cursor(len(text))
    before = (editor.text, editor.cursor, editor.anchor, editor.history_bytes)
    with pytest.raises(ValueError, match='UTF-8'):
        editor.insert('字')
    assert (editor.text, editor.cursor, editor.anchor, editor.history_bytes) == before
    with pytest.raises(ValueError, match='UTF-8'):
        editor.replace_buffer(text + '字')
    assert editor.text == text
    editor.text += '字'
    with pytest.raises(ValueError, match='UTF-8'):
        editor.save()
    assert path.read_text(encoding='utf-8') == text


def test_typing_history_stores_deltas_and_restores_selection(tmp_path):
    path = tmp_path / 'player.py'
    path.write_text('x' * (MAX_SOURCE_BYTES - 200))
    editor = CodeEditor(path)
    editor.move_cursor(len(editor.text))
    for _ in range(100):
        editor.insert('a')
    assert editor.history_bytes < 20000
    assert len(editor._undo) == MAX_HISTORY_EDITS
    for _ in range(100):
        editor.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_z, mod=pygame.KMOD_CTRL))
    assert editor.text == path.read_text()
    for _ in range(100):
        editor.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_z, mod=pygame.KMOD_CTRL | pygame.KMOD_SHIFT))
    assert editor.text.endswith('a' * 100)
    editor.anchor, editor.cursor = 3, 9
    editor.insert('字')
    editor.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_z, mod=pygame.KMOD_CTRL))
    assert (editor.anchor, editor.cursor) == (3, 9)
    editor.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_z, mod=pygame.KMOD_CTRL | pygame.KMOD_SHIFT))
    assert editor.text[3:4] == '字'


def test_large_replacements_bound_combined_undo_redo_storage(tmp_path):
    path = tmp_path / 'player.py'
    path.write_text('x' * MAX_SOURCE_BYTES)
    editor = CodeEditor(path)
    for i in range(10):
        editor.replace_buffer(('x' if i % 2 else 'y') * MAX_SOURCE_BYTES)
        assert editor.history_bytes <= MAX_HISTORY_BYTES
    editor.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_z, mod=pygame.KMOD_CTRL))
    assert editor.history_bytes <= MAX_HISTORY_BYTES
    editor.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_z, mod=pygame.KMOD_CTRL | pygame.KMOD_SHIFT))
    assert editor.history_bytes <= MAX_HISTORY_BYTES


@pytest.mark.parametrize('escape', ['../outside.png', 'link.png'])
def test_asset_manifest_cannot_escape_root(tmp_path, escape):
    root = tmp_path / 'assets'
    root.mkdir()
    outside = tmp_path / 'outside.png'
    outside.write_bytes(b'outside')
    (root / 'link.png').symlink_to(outside)
    (root / 'manifest.json').write_text(json.dumps({'clips': {}, 'sprites': {'bad': escape}}))
    with pytest.raises(AssetError, match='escapes'):
        Assets(root).path('sprites', 'bad')


def test_paused_inventory_applies_and_persists_equipment_without_combat_time(tmp_path):
    app = Application.open(tmp_path / 'save.db', new=True)
    game = app.simulation
    item = generate_item('iron_sword', Rarity.RARE, 10, Random(9))
    game.items.inventory.add(item)
    before = (game.ticks, game.player.hp, game.player.cooldown, game.player.stats.resource)
    game.commands.submit(Move(1, 0))
    game.commands.submit(EquipItem(item.id, 'weapon'))
    game.commands.submit(Stop())
    app.flush_management()
    assert item.id in {i.id for _, i in game.items.equipment.items()}
    assert (game.ticks, game.player.hp, game.player.cooldown, game.player.stats.resource) == before
    assert game.commands.pending() == (Move(1, 0),)
    assert item.id in {i.id for _, i in SaveRepository(app.database).load().equipment}
    app.database.close()


@pytest.mark.parametrize('panel', range(4))
def test_each_inspection_overlay_pauses(panel):
    panels = [SimpleNamespace(open=i == panel) for i in range(4)]
    assert overlay_paused(*panels, None, False)
    assert not overlay_paused(*(SimpleNamespace(open=False) for _ in range(4)), None, False)


def test_target_selection_tracks_alive_visible_intent_without_state_mutation():
    game = Simulation()
    visual = Presentation(audio=False)
    state = game.snapshot()
    visual.update(state)
    target = next(e for e in state.enemies if e.alive)
    submit_player_command(game, visual, Attack(target.id))
    assert visual.target_id == target.id
    assert game.snapshot() == state
    visual.update(replace(state, enemies=tuple(e for e in state.enemies if e.id != target.id)))
    assert visual.target_id is None


@pytest.mark.parametrize('kind', ['arrow', 'fireball', 'cold', 'enemy_fire'])
def test_resolved_hit_effect_is_at_impact_on_first_frame(monkeypatch, kind):
    monkeypatch.setenv('SDL_VIDEODRIVER', 'dummy')
    pygame.font.init()
    visual = Presentation(audio=False)
    monkeypatch.setattr(visual.assets, 'sprite', lambda name: pytest.fail(
        f'Resolved-hit feedback must not load a raster effect sprite: {name}'))
    visual.spawn(kind, 0, (10, 30), (80, 30), color=(255, 0, 0))
    surface = pygame.Surface((100, 60))
    visual.draw_effects(surface, Simulation().snapshot(), pygame.font.Font(None, 12))
    assert surface.get_at((83, 30))[:3] == (255, 0, 0)
    pygame.font.quit()
