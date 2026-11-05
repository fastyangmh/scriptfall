"""MVP-8 presentation boundaries and interaction contracts, without native SDL."""
from dataclasses import replace
from random import Random
import os
import subprocess
import sys
import pygame
import pytest
import scriptfall
from scriptfall.application import Application
from scriptfall.game.commands import Attack, CastSkill, EquipSkill, LearnSkill
from scriptfall.game.classes import CLASSES
from scriptfall.game.events import EventBuffer
from scriptfall.game.items.generation import generate_item
from scriptfall.game.items.models import Rarity
from scriptfall.game.items.slots import EquipmentSlot
from scriptfall.game.items.views import item_view
from scriptfall.game.models import EntityView
from scriptfall.game.simulation import Simulation
from scriptfall.game.progression import Progression
from scriptfall.game.skills import SKILLS
from scriptfall.persistence import PersistenceError
from scriptfall.persistence.mappers import Preferences
from scriptfall.scripting.runtime import ScriptRuntime
from scriptfall.ui.assets import Assets, AssetError, AnimationClip
from scriptfall.ui.display import DisplayTransform
from scriptfall.ui.items import ItemPanel, comparison_data, loot_labels
from scriptfall.ui.presentation import ActorAnimation, Camera, Presentation, SKILL_EFFECTS
from scriptfall.ui.programming import ProgrammingUI
from scriptfall.ui.settings import SettingsPanel
from scriptfall.ui.world import draw_minimap, draw_world, tile_variant


@pytest.fixture
def display(monkeypatch):
    monkeypatch.setenv('SDL_VIDEODRIVER', 'dummy')
    monkeypatch.setenv('SDL_AUDIODRIVER', 'dummy')
    pygame.display.init(); pygame.font.init()
    pygame.display.set_mode((960, 540))
    yield
    pygame.quit()


def key(value):
    return pygame.event.Event(pygame.KEYDOWN, key=value, mod=0)


def test_asset_cache_missing_keys_and_missing_files(display, tmp_path):
    assets = Assets()
    assert assets.sprite('warrior') is assets.sprite('warrior')
    assert assets.animation('mage', 'cast', 'up', 0) is assets.animation('mage', 'cast', 'up', 1)
    with pytest.raises(AssetError, match='Unknown Scriptfall'):
        assets.sprite('not-an-asset')
    with pytest.raises(AssetError, match='manifest unavailable'):
        Assets(tmp_path)
    (tmp_path / 'manifest.json').write_text('{"clips": {}, "sprites": {"missing": "absent.png"}}')
    with pytest.raises(AssetError, match='Missing Scriptfall asset'):
        Assets(tmp_path).sprite('missing')


def test_every_manifest_sprite_sound_and_actor_clip_exists(display):
    assets = Assets()
    for name in assets.manifest['sprites']:
        assert assets.sprite(name).get_width() > 0
    for name in assets.manifest['sounds']:
        assert assets.path('sounds', name).stat().st_size > 44
    for name, actor in assets.manifest['actors'].items():
        for state in actor['states']:
            for direction in actor['directions']:
                assert assets.animation(name, state, direction, 12).get_size() == tuple(actor['size'])


def test_clip_loop_clamp_and_animation_direction_priority():
    loop = AnimationClip((0, 1, 2), 10)
    once = replace(loop, loop=False)
    assert loop.frame(18) == 0 and once.frame(180) == 2
    entity = EntityView(1, 'fixture', (10, 10), 10, 10)
    actor = ActorAnimation((0, 10))
    actor.observe(entity, 1)
    assert (actor.state, actor.direction) == ('walk', 'right')
    actor.react('attack', 2, 12)
    actor.observe(replace(entity, position=(10, 7)), 3)
    assert (actor.state, actor.direction) == ('attack', 'up')
    actor.observe(entity, 15)
    assert actor.state == 'walk'
    actor.observe(replace(entity, hp=0), 16)
    actor.react('hit', 17)
    assert actor.state == 'death'


@pytest.mark.parametrize('window,scale', [((960, 540), 2), ((1280, 720), 8/3), ((1920, 1080), 4), ((700, 410), 700/480)])
def test_fitted_scale_and_letterbox_inverse(window, scale):
    transform = DisplayTransform((480, 270), window)
    assert transform.scale == pytest.approx(scale)
    point = transform.rect.x + 90 * transform.rect.width/480, transform.rect.y + 47 * transform.rect.height/270
    assert transform.point(point) == pytest.approx((90, 47))
    assert transform.point((-1, -1)) is None


def test_camera_bounds_smoothing_and_pause():
    state = Simulation().snapshot()
    camera = Camera()
    assert camera.update(state) == (0, 0)
    moved = replace(state, tick=1, width=1000, player=replace(state.player, position=(700, 140)))
    offset = camera.update(moved)
    assert 0 < offset[0] < 520
    assert camera.update(moved) == offset
    assert camera.update(replace(moved, tick=2), smooth=False)[0] == 520
    small = replace(state, width=100, height=100)
    assert Camera().update(small) == (0, 0)


@pytest.mark.parametrize('skill', sorted({s for c in CLASSES.values() for s in c.active_skills}))
def test_all_skill_feedback_from_facts_not_collision(display, skill):
    game = Simulation()
    state = game.snapshot()
    definition = SKILLS[skill]
    area = {}
    if SKILL_EFFECTS[skill][0] == 'area_boundary':
        area = dict(area_centers=((90, 140),), area_radius=definition.area_of_effect,
                    inner_radius=definition.area_of_effect * definition.inner_radius_ratio)
    event = EventBuffer().emit('skill_cast', 1, 0, skill_id=skill, origin=(65, 140),
        position=(90, 140), aim=(145, 140), direction=(1, 0), hits=((1, (145, 140)),), powers=(), **area)
    state = replace(state, tick=1, events=(event,))
    scene = Presentation(audio=False)
    scene.update(state)
    assert scene.effects
    assert scene.actors[0].state in ('attack', 'cast', 'charge', 'dash')
    canvas, font = pygame.Surface((480, 270)), pygame.font.Font(None, 14)
    draw_world(canvas, state, font, scene)
    assert game.player.hp == game.player.max_hp and not game.damage_events


def test_scene_deduplicates_expires_bounds_and_freezes_on_pause(display):
    state = Simulation().snapshot()
    scene = Presentation(audio=False)
    scene.update(state)
    for i in range(1000):
        scene.spawn('impact', 0, (50, 50))
    assert len(scene.effects) == 128
    before = tuple(scene.effects)
    scene.update(state, paused=True)
    assert tuple(scene.effects) == before
    scene.update(replace(state, tick=60))
    assert not scene.effects
    buffer = EventBuffer()
    event = buffer.emit('enemy_damaged', 61, 0, 1, amount=20, critical=True,
                        damage_type='physical', position=(80, 80), legendary_power_id='whirlwind_echo')
    scene.update(replace(state, tick=61, events=(event,)))
    before = tuple(scene.effects)
    scene.update(replace(state, tick=61, events=(event,)), paused=True)
    assert tuple(scene.effects) == before
    assert any(e.label == '20!' for e in before)
    assert any(e.kind == 'whirlwind' for e in before)
    second = buffer.emit('enemy_damaged', 61, 0, 1, amount=10, critical=False,
                         damage_type='physical', position=(80, 80), legendary_power_id=None)
    scene.update(replace(state, tick=61, events=(event, second)))
    numbers = [e for e in scene.effects if e.kind == 'number']
    assert len(numbers) == 2 and numbers[0].origin != numbers[1].origin


def test_map_change_clears_old_visuals_and_actor_state(display):
    game = Simulation()
    scene = Presentation(audio=False)
    scene.update(game.snapshot())
    scene.spawn('pulse', 0, (50, 50))
    scene.update(replace(game.snapshot(), map_kind='town', tick=1))
    assert not scene.effects
    assert len(scene.actors) == 4


def test_comfort_disables_numbers_and_shake(display):
    scene = Presentation(Preferences(damage_numbers=False, screen_shake=False), audio=False)
    state = Simulation().snapshot()
    event = EventBuffer().emit('player_damaged', 0, 1, 0, amount=10, critical=True,
                              position=state.player.position, legendary_power_id=None)
    scene.update(replace(state, events=(event,)))
    assert not any(e.kind == 'number' for e in scene.effects)
    assert scene.offset == scene.camera.update(state)


def test_renderer_does_not_mutate_simulation_or_rng(display):
    game, control = Simulation('mage', 123), Simulation('mage', 123)
    scene = Presentation(audio=False)
    font, canvas = pygame.font.Font(None, 14), pygame.Surface((480, 270))
    for _ in range(90):
        for sim in (game, control):
            sim.commands.submit(Attack(1)); sim.tick()
        before = game.snapshot()
        rng = game.rng.getstate(), game.items.rng.getstate()
        scene.update(before)
        draw_world(canvas, before, font, scene)
        assert game.snapshot() == before
        assert (game.rng.getstate(), game.items.rng.getstate()) == rng
    assert game.snapshot() == control.snapshot()
    assert game.rng.getstate() == control.rng.getstate()


def test_successful_cast_fact_rejected_cast_emits_none():
    game = Simulation('mage')
    game.commands.submit(CastSkill('fireball', target_id=1)); game.tick()
    assert any(e.type == 'skill_cast' for e in game.events.views())
    last_id = game.events.views()[-1].id
    game.commands.submit(CastSkill('fireball', target_id=999)); game.tick()
    assert not any(e.type == 'skill_cast' and e.id > last_id for e in game.events.views())


def test_inventory_selection_comparison_equivalence(display):
    game = Simulation()
    item = generate_item('iron_sword', Rarity.RARE, 12, Random(5))
    game.items.inventory.add(item)
    state = game.snapshot()
    panel = ItemPanel(open=True)
    panel.click(state, 15, 36)
    assert panel.selected(state).id == item.id
    scriptfall.bind(game)
    slot, current, deltas = comparison_data(state, panel.selected(state))
    assert slot == EquipmentSlot.WEAPON and current is None
    assert dict(deltas) == dict(scriptfall.player.compare(item.id))
    panel.comparison_page = True
    panel.draw(pygame.Surface((480, 270)), state, pygame.font.Font(None, 14))
    panel.selected_slot = EquipmentSlot.HELMET
    assert panel.selected(state) is None


def test_overlapping_loot_labels_are_separated_in_lanes(display):
    font = pygame.font.Font(None, 14)
    items = tuple(item_view(generate_item('iron_sword', Rarity.COMMON, 1, Random(i)), (60, 70)) for i in range(30))
    labels = loot_labels(items, font)
    ys = [pos[1] for _, _, pos, _ in labels]
    assert len(ys) < 30 and len(set(ys)) == len(ys)
    assert all(b - a >= 12 for a, b in zip(ys, ys[1:]))


def test_minimap_and_tile_variation_are_fog_safe(display):
    game = Simulation(start='town')
    from scriptfall.game.commands import EnterDungeon
    game.commands.submit(EnterDungeon(seed=123)); game.tick()
    state = game.snapshot()
    assert len(state.map_view.discovered) < state.map_view.width * state.map_view.height
    canvas = pygame.Surface((480, 270))
    canvas.fill((0, 0, 0)); draw_minimap(canvas, state)
    assert canvas.get_at((374, 47))[:3] == (65, 60, 70)
    x, y = next((x, y) for y in range(state.map_view.height) for x in range(state.map_view.width)
                if (x, y) not in state.map_view.discovered and x > 1 and y > 1)
    assert state.map_view.tiles[y][x] is None
    import random
    rng = (random.getstate(), game.rng.getstate(), game.items.rng.getstate())
    coordinates = ((10, 4), (11, 4), (10, 5), (11, 5))
    variants = [tile_variant(*cell) for cell in coordinates]
    assert variants == [2, 3, 1, 0]
    assert [tile_variant(*cell) for cell in reversed(coordinates)] == list(reversed(variants))
    assert (random.getstate(), game.rng.getstate(), game.items.rng.getstate()) == rng


@pytest.mark.parametrize('width,height,digest', [
    (8, 5, '1a20e0600a5f5970cc1638a84d0ef01761790f9aada07fb1a08edba2413b4169'),
    (64, 48, 'a188bd64029d529a5ba84c35db283d725519ee9d6f27021854b8a7a3f5d0769d'),
    (128, 96, 'a9a9e8466cc3175412f4f1478a3e53fd06038cd873ed6a62bcc49078fc7c0000'),
    (97, 63, 'f08d209e09f285d9f0a456b3b6829833dbe60fa76cb6a6184d2c5d7d03443402'),
    (251, 137, '5834571d17e3b16ff8b398905c188b7d5c89fb7c61f70881bb9aee6598a48018'),
    (93, 63, '03cbc1e376b8469b38a55e6e5ba8758a27905fa7274076b8330e093c819c599c'),
    (5, 4, 'b4ddc34f3292f1c3cdaca3dcb2dde43ecd3e4b57324489073666f61502661387'),
    (255, 7, '011228e300be04ec702b8ef3f92f94f96731ca7e97152e9cd74b4a59e2a4f1bd'),
])
def test_minimap_layer_preserves_original_pixels_and_transparency(display, width, height, digest):
    import hashlib
    from scriptfall.game.dungeon.maps import MapView, Tile

    # Digests were captured from the original uncached renderer. Include
    # fractional projection, overlapping one-pixel cells and transparent fog.
    known = frozenset((x, y) for y in range(height) for x in range(width) if (x+y) % 3)
    closed = frozenset((x, y) for x, y in known if x % 5 == 0 and y % 3 == 1)
    tiles = tuple(tuple((Tile.WALL if (x+y) % 4 == 0 else Tile.DOOR if (x, y) in closed else Tile.FLOOR)
                       if (x, y) in known else None for x in range(width)) for y in range(height))
    original = Simulation(start='town').snapshot()
    state = replace(original, map_view=MapView('Fixture', 'dungeon', width, height, 16, tiles, closed, known),
                    objects=(), player=replace(original.player, position=(24, 24)))
    scene = Presentation(audio=False)
    for presentation in (None, scene, scene):
        canvas = pygame.Surface((480, 270), pygame.SRCALPHA, 32)
        canvas.fill((19, 31, 47, 80))
        draw_minimap(canvas, state, presentation)
        assert hashlib.sha256(pygame.image.tobytes(canvas, 'RGBA')).hexdigest() == digest


def test_minimap_reuses_only_tile_layer_and_refreshes_actual_map_inputs(display):
    from scriptfall.game.dungeon.maps import Tile
    from scriptfall.game.dungeon.world import ObjectView

    state = Simulation(start='town').snapshot()
    scene = Presentation(audio=False)
    def check(state):
        cached, direct = [pygame.Surface((480, 270), pygame.SRCALPHA, 32) for _ in range(2)]
        for canvas in (cached, direct):
            canvas.fill((19, 31, 47, 80))
            canvas.set_clip((379, 51, 85, 59))
        draw_minimap(cached, state, scene)
        draw_minimap(direct, state)
        pixels = pygame.image.tobytes(cached, 'RGBA')
        assert pixels == pygame.image.tobytes(direct, 'RGBA')
        return pixels
    before = check(state)
    layer = scene.minimap_layer
    assert layer.get_size() == (95, 65)
    state = replace(state, player=replace(state.player, position=(88, 40)),
                    objects=(ObjectView('chest', 'chest', 'Chest', (72, 40), 'unused'),))
    assert check(state) != before and scene.minimap_layer is layer
    state = replace(state, objects=(replace(state.objects[0], state='used'),))
    before = check(state)
    assert scene.minimap_layer is layer
    # Discovery can shrink as well as grow; removed cells must become transparent.
    cell = (10, 10)
    rows = list(state.map_view.tiles)
    rows[10] = tuple(None if x == 10 else tile for x, tile in enumerate(rows[10]))
    state = replace(state, map_view=replace(state.map_view, tiles=tuple(rows),
                    discovered=state.map_view.discovered - {cell}))
    assert check(state) != before and scene.minimap_layer is not layer
    layer = scene.minimap_layer
    rows[10] = tuple(Tile.FLOOR if x == 10 else tile for x, tile in enumerate(rows[10]))
    state = replace(state, map_view=replace(state.map_view, tiles=tuple(rows),
                    discovered=state.map_view.discovered | {cell}, closed_doors=frozenset({cell})))
    before = check(state)
    assert scene.minimap_layer is not layer
    state = replace(state, map_view=replace(state.map_view, closed_doors=frozenset()))
    assert check(state) != before
    # A same-size map from another run cannot reuse the previous tile layer.
    other = Simulation('mage', 456, start='town').snapshot()
    layer = scene.minimap_layer
    check(other)
    assert scene.minimap_view is other.map_view and scene.minimap_layer is not layer
    check(replace(other, map_view=None))
    assert scene.minimap_view is scene.minimap_layer is None


def test_minimap_cache_releases_previous_map_view(display):
    import gc
    from weakref import ref

    state = Simulation(start='town').snapshot()
    scene = Presentation(audio=False)
    canvas = pygame.Surface((480, 270))
    draw_minimap(canvas, state, scene)
    previous = ref(state.map_view)
    del state
    draw_minimap(canvas, Simulation(start='town').snapshot(), scene)
    gc.collect()
    assert previous() is None


def test_focus_click_restores_gameplay_then_captures_typing(display, tmp_path):
    game = Simulation()
    ui = ProgrammingUI(tmp_path / 'player.py', editor_visible=True, console_visible=True)
    runtime = ScriptRuntime(ui.editor.path, game.logs.append, auto_start=False)
    assert ui.captures_keyboard
    ui.focus_pointer(100, 100)
    assert not ui.captures_keyboard
    assert not ui.handle(key(pygame.K_w), runtime, game)
    ui.focus_pointer(100, 320)
    assert ui.captures_keyboard
    assert ui.handle(key(pygame.K_w), runtime, game)
    assert ui.handle(pygame.event.Event(pygame.TEXTINPUT, text='wasd'), runtime, game)
    assert ui.editor.text.startswith('wasd') and not game.commands.pending()
    ui.handle(key(pygame.K_F4), runtime, game)
    assert not ui.editor_visible and not ui.captures_keyboard


def test_audio_settings_roundtrip_defaults_and_validation(tmp_path):
    path = tmp_path / 'settings.db'
    app = Application.open(path, log=lambda _: None)
    expected = replace(app.preferences, master_volume=0, music_volume=.4, effects_volume=.2,
                       ui_volume=.3, screen_shake=False, reduced_flashes=True, damage_numbers=False,
                       smooth_camera=False, ui_scale=3)
    app.set_preferences(presentation=expected)
    app.set_preferences(editor_visible=True)
    app.close()
    restored = Application.open(path, log=lambda _: None)
    assert restored.preferences == replace(expected, editor_visible=True)
    from sqlalchemy import text
    with restored.database.engine.begin() as connection:
        connection.execute(text("DELETE FROM settings WHERE key = 'music_volume'"))
    restored.database.close()
    restored = Application.open(path, log=lambda _: None)
    assert restored.preferences.music_volume == Preferences().music_volume
    restored.database.close()


@pytest.mark.parametrize('field,value', [('master_volume', float('nan')), ('effects_volume', 2),
    ('music_volume', True), ('ui_volume', -.1), ('screen_shake', 1), ('ui_scale', 4)])
def test_invalid_comfort_settings_refused(tmp_path, field, value):
    app = Application.open(tmp_path / 'settings.db', log=lambda _: None)
    state = replace(app.capture(), preferences=replace(app.preferences, **{field: value}))
    with pytest.raises(PersistenceError):
        app.repository.save(state)
    app.database.close()


def test_settings_panel_owns_input_and_changes_only_selected_option(display):
    panel = SettingsPanel()
    prefs = Preferences()
    handled, same = panel.handle(key(pygame.K_F3), prefs)
    assert handled and panel.open and same == prefs
    _, updated = panel.handle(key(pygame.K_LEFT), prefs)
    assert updated.master_volume == pytest.approx(.6)
    assert updated.effects_volume == prefs.effects_volume
    handled, _ = panel.handle(key(pygame.K_w), updated)
    assert handled
    panel.handle(key(pygame.K_ESCAPE), updated)
    assert not panel.open


def test_audio_disabled_needs_no_mixer(display):
    pygame.mixer.quit()
    scene = Presentation(audio=False)
    scene.audio.play('cast')
    scene.update(Simulation().snapshot())
    assert scene.audio.played == 0 and not pygame.mixer.get_init()


def test_audio_event_hooks_muting_and_cached_sound(display):
    pygame.mixer.init(frequency=22050, size=-16, channels=1)
    scene = Presentation(Preferences(master_volume=1), audio=True)
    event = EventBuffer().emit('item_picked_up', 0, 0, 'item')
    scene.audio.event(event)
    assert scene.audio.played == 1
    assert scene.assets.sound('pickup') is scene.assets.sound('pickup')
    scene.configure(replace(scene.preferences, master_volume=0))
    scene.audio.event(event)
    assert scene.audio.played == 1
    assert all(not pygame.mixer.Channel(i).get_busy() for i in range(1, 16))


def test_headless_import_with_no_display_audio_or_pygame():
    source = '''import sys
sys.modules['pygame'] = None
from scriptfall.game.simulation import Simulation
from scriptfall.scripting.runtime import ScriptRuntime
game = Simulation('ranger', 123)
for _ in range(10): game.tick()
assert game.ticks == 10
'''
    result = subprocess.run([sys.executable, '-c', source], capture_output=True, text=True,
        env={**os.environ, 'SDL_VIDEODRIVER': 'unavailable', 'SDL_AUDIODRIVER': 'unavailable'})
    assert result.returncode == 0, result.stderr


def test_lethal_cast_retains_known_target_aim():
    game = Simulation('mage')
    target = game.enemies[0]
    target.hp = 1
    aim = (target.x, target.y)
    game.commands.submit(CastSkill('fireball', target_id=target.id)); game.tick()
    fact = next(e for e in game.events.views() if e.type == 'skill_cast')
    assert target.hp == 0 and fact.data['aim'] == aim


def test_error_summary_retains_file_line_exception_and_message():
    from scriptfall.ui.programming import error_summary
    trace = 'Traceback (most recent call last):\n  File "/a/very/long/path/player.py", line 42, in update\n    undefined()\nNameError: useful error message'
    assert error_summary(trace) == ('player.py:42', 'NameError: useful error message')


def test_equipped_ring_comparison_matches_public_api_with_full_slots():
    game = Simulation()
    for slot, seed in ((EquipmentSlot.RING_1, 1), (EquipmentSlot.RING_2, 2)):
        item = generate_item('copper_ring', Rarity.RARE, 12, Random(seed))
        game.items.inventory.add(item)
        game.items.equipment.equip(game.items.inventory, item.id, slot)
    scriptfall.bind(game)
    state = game.snapshot()
    item = next(view.item for view in state.equipment if view.slot == EquipmentSlot.RING_1)
    slot, current, deltas = comparison_data(state, item)
    assert slot == EquipmentSlot.RING_1 and current.id == item.id
    assert dict(deltas) == dict(scriptfall.player.compare(item.id)) == {}


def test_conditional_legendary_feedback_requires_actual_activation(display):
    game = Simulation('ranger')
    item = generate_item('copper_ring', Rarity.LEGENDARY, 12, Random(3),
                         class_id='ranger', power_weights=(('endless_volley', 1),))
    game.items.inventory.add(item)
    game.items.equipment.equip(game.items.inventory, item.id)
    from scriptfall.game.combat.effects import StatusEffect
    game.player.effects.append(StatusEffect('power:endless_volley', 3, 0, 3, 1))
    game.commands.submit(CastSkill('multishot', direction=(-1, 0))); game.tick()
    fact = next(e for e in game.events.views() if e.type == 'skill_cast')
    assert not fact.data['hits'] and not fact.data['powers']
    scene = Presentation(audio=False); scene.update(game.snapshot())
    assert not any(e.kind == 'power' for e in scene.effects)


@pytest.mark.parametrize('class_id', tuple(CLASSES))
def test_playable_class_has_complete_actor_animation(display, class_id):
    """A sprite alias alone is insufficient: the live renderer needs actor rows."""
    game = Simulation(class_id, start='town')
    state = game.snapshot()
    scene = Presentation(audio=False)
    scene.update(state)
    assert scene.actor_sprite(state.player, state).get_size() == (16, 24)
    for animation in ('idle', 'walk', 'attack', 'cast', 'hit', 'death', 'dash', 'charge'):
        for direction in ('down', 'up', 'left', 'right'):
            assert scene.assets.animation(class_id, animation, direction, 0).get_size() == (16, 24)
    draw_world(pygame.Surface((480, 270)), state, pygame.font.Font(None, 12), scene)


def test_active_catalog_and_presentation_mappings_correspond():
    assert set(SKILL_EFFECTS) == {s for c in CLASSES.values() for s in c.active_skills}


def test_melee_sweep_uses_its_configured_reach(display, monkeypatch):
    """A 35-unit Cleave must not be shown as the 18-unit ordinary Slash."""
    from math import dist
    scene = Presentation(audio=False)
    scene.spawn('slash', 0, (100, 100), (150, 100), radius=35)
    recorded = []
    original = pygame.draw.lines
    def draw(surface, color, closed, points, *args, **kwargs):
        recorded.extend(points)
        return original(surface, color, closed, points, *args, **kwargs)
    monkeypatch.setattr(pygame.draw, 'lines', draw)
    scene.draw_effects(pygame.Surface((360, 210)), Simulation().snapshot(), pygame.font.Font(None, 12))
    assert recorded and all(abs(dist((100, 100), point)-35) < 1 for point in recorded)


@pytest.mark.parametrize('class_id', CLASSES)
def test_real_starter_skill_commits_and_renders(display, class_id):
    game = Simulation(class_id, 123, start='town' if class_id == 'summoner' else 'training')
    enemy = game.enemies[0]
    if class_id != 'summoner':
        game.player.x, game.player.y = enemy.x - 10, enemy.y
    scene = Presentation(audio=False)
    scene.update(game.snapshot())
    skill = game.class_definition.skills[0]
    if class_id == 'summoner':
        skill = 'summon_guard'
    game._command(CastSkill(skill, target_id=None if class_id == 'summoner' else enemy.id))
    state = game.snapshot()
    assert any(e.type == 'skill_cast' and e.data['skill_id'] == skill for e in state.events)
    scene.update(state)
    assert scene.effects
    draw_world(pygame.Surface((480, 270)), state, pygame.font.Font(None, 14), scene)
    assert game.snapshot() == state


@pytest.mark.parametrize(('class_id', 'spell', 'center', 'inner_ratio'), [
    ('mage', 'rime_halo', (100, 100), .5),
    ('knight', 'vesper_ring', (118, 100), .5),
    ('summoner', 'lantern_concord', (150, 100), 0),
])
def test_linked_area_renders_cast_time_center_and_both_hit_boundaries(display, class_id, spell, center, inner_ratio):
    game = Simulation(class_id, 123, progression=Progression(10))
    book = game.skills
    book.execute(LearnSkill(spell), in_town=True)
    book.execute(EquipSkill(spell, 0), in_town=True)
    # Slot zero occupies the top left corner. Attach Spread along its bottom edge.
    board = book.board.place('wide_link', 1, 1, learned=book.ranks)
    assert 'wide_link' in board.links(spell)
    book.set_board(board)
    game.player.x, game.player.y = 100, 100
    if class_id == 'summoner':
        game._command(CastSkill('summon_guard', target_self=True))
        summon = game.minions.owned[0].actor
        summon.x, summon.y = center
    for i, enemy in enumerate(game.enemies):
        enemy.x, enemy.y = center[0] + SKILLS[spell].area_of_effect * .85 + i, center[1]

    scene = Presentation(audio=False)
    scene.update(game.snapshot())
    game._command(CastSkill(spell, position=center) if class_id == 'knight' else CastSkill(spell))
    game.player.x += 15
    if class_id == 'summoner':
        summon.x += 20
    state = game.snapshot()
    scene.update(state)
    boundary, = [effect for effect in scene.effects if effect.kind == 'area_boundary']
    assert boundary.origin == center
    assert boundary.radius == pytest.approx(SKILLS[spell].area_of_effect * 1.4)
    assert boundary.inner_radius == pytest.approx(boundary.radius * inner_ratio)

    # Inspect only this cast's outline; hit numbers and previous summons may overlap.
    scene.effects.clear()
    scene.effects.append(boundary)
    scene.offset = (0, 0)
    canvas = pygame.Surface((360, 210))
    scene.draw_effects(canvas, state, pygame.font.Font(None, 12))
    x, y = center
    assert canvas.get_at((x - round(boundary.radius), y))[:3] == boundary.color
    if inner_ratio:
        assert canvas.get_at((x - round(boundary.inner_radius), y))[:3] == boundary.color
        assert canvas.get_at(center)[:3] == (0, 0, 0)
