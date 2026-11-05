"""Regression boundaries for maintained tools, using disposable tiny fixtures."""
import ast
import json
from pathlib import Path
from random import Random
from types import SimpleNamespace

import pygame
import pytest


def test_asset_regeneration_preserves_complete_catalog(tmp_path, monkeypatch):
    from tools.generate_assets import generate
    from tools import build_release
    assets = tmp_path/'src/scriptfall/assets'
    generated = generate(assets)
    canonical = json.loads(Path('src/scriptfall/assets/manifest.json').read_text())
    assert generated == canonical
    monkeypatch.setattr(build_release, 'ROOT', tmp_path)
    assert build_release.validate_assets() == sum(len(canonical[category]) for category in ('sprites', 'sounds'))
    referenced = set(generated['sprites'].values()) | set(generated['sounds'].values())
    for root in (assets, Path('src/scriptfall/assets')):
        assert {path.relative_to(root).as_posix() for path in root.rglob('*')
                if path.suffix in ('.png', '.wav')} == referenced
    for relative in generated['sprites'].values():
        assert pygame.image.load(str(assets/relative)).get_width() > 0


def test_damage_telemetry_forwards_targets_and_indirect_damage():
    from tools.boss_measurements import track_enemy_damage
    from scriptfall.game.combat.damage import DamageEvent
    from scriptfall.game.skills import DamageType
    calls, observed = [], []
    player, minion, enemy = (SimpleNamespace(id=n) for n in (0, 1, 2))
    def authority(source, kind, multiplier, target=None, *, direct=True):
        calls.append((source, kind, multiplier, target, direct))
        return DamageEvent(source.id, (target or player).id, kind, 7, False)
    game = SimpleNamespace(player=player, enemy_damage=authority)
    wrapper = track_enemy_damage(game, lambda *args: observed.append(args))
    assert wrapper(enemy, DamageType.FIRE, 2, target=minion, direct=False).target_id == minion.id
    assert observed == []
    assert wrapper(enemy, DamageType.PHYSICAL, target=player).target_id == player.id
    assert wrapper(enemy, DamageType.FIRE, direct=False).amount == 7
    assert [c[-2:] for c in calls] == [(minion, False), (player, True), (None, False)]
    assert len(observed) == 2


def test_boss_duel_accepts_current_ai_damage_requests():
    from tools.boss_measurements import duel
    result = duel('warrior', 'ashen_catacombs', max_ticks=1000)
    assert result


def test_clean_economy_host_advances_while_simulation_tick_is_frozen(tmp_path, monkeypatch):
    from tools.clean_install_economy import CONTROLLER
    monkeypatch.setattr(pygame.event, 'get', lambda: [])
    namespace = dict(update=lambda: None, OUTPUT_PATH=str(tmp_path/'receipt.json'), DIRECT_SERVICES=False)
    exec(CONTROLLER, namespace)
    namespace.update(_stage=1, _wait=0,
        world=SimpleNamespace(completed_runs=1, in_town=lambda: True, in_dungeon=lambda: False),
        player=SimpleNamespace(gold=100, materials=lambda: {'scrap': 2}, inventory=lambda: [], potion_count=lambda: 0),
        events=SimpleNamespace(tick=0, recent=lambda size: []))
    keys = []
    namespace['_key'] = lambda value, mod=0: keys.append((value, mod))
    for _ in range(20):
        pygame.event.get()
    assert namespace['_stage'] == 2
    assert namespace['events'].tick == 0
    assert [key for key, _ in keys] == [pygame.K_LEFT, pygame.K_c, pygame.K_RETURN, pygame.K_RETURN]
    assert namespace['CURRENT_VERSION'] > 0


def test_session_transition_completes_seals_without_bypassing_objective():
    from tools.session_save_profile import transition
    from scriptfall.game.simulation import Simulation
    from scriptfall.game.progression import Progression
    game = Simulation(start='town', seed=123, progression=Progression(level=10))
    for cycle in range(5):
        transition(game, cycle)
        assert game.world.kind == 'town'
    assert game.events.count('seal_activated') == 3
    assert game.world.completed_runs == 3


def test_release_soak_commits_crafting_after_approaching_blacksmith(tmp_path):
    from tools.release_soak import craft_in_town
    from scriptfall.application import Application
    from scriptfall.game.items.generation import generate_item
    from scriptfall.game.items.models import Rarity
    app = Application.open(tmp_path/'save.db', new=True, log=lambda _: None)
    try:
        game = app.simulation
        game.crafting.balances.update(scrap=50, arcane_dust=50)
        game.items.inventory.add(generate_item('iron_sword', Rarity.RARE, 10, Random(1)))
        outcome = craft_in_town(app)
        assert outcome == dict(rerolled=1, salvaged=1, protected_skipped=0, blacksmith_approached=True)
        assert not game.items.inventory.items()
        assert app.save()
    finally:
        app.close()


@pytest.mark.parametrize(('platform', 'expected'), [('darwin', 17), ('linux', 17 * 1024)])
def test_peak_rss_reports_bytes_on_supported_hosts(monkeypatch, platform, expected):
    from tools import metrics
    monkeypatch.setattr(metrics.sys, 'platform', platform)
    monkeypatch.setattr(metrics.resource, 'getrusage', lambda _: SimpleNamespace(ru_maxrss=17))
    assert metrics.peak_rss_bytes() == expected


def test_explicit_zero_seed_survives_natural_progression_cli(tmp_path, monkeypatch):
    from tools import natural_progression as tool
    tasks = []
    class Pool:
        def __init__(self, **kwargs): pass
        def __enter__(self): return self
        def __exit__(self, *args): pass
        def map(self, function, values):
            tasks.extend(values)
            return []
    monkeypatch.setattr(tool, 'ProcessPoolExecutor', Pool)
    monkeypatch.setattr('sys.argv', ['natural_progression', '--output', str(tmp_path/'run'),
                                  '--seed', '0', '--classes', 'warrior', '--arms', 'general'])
    tool.main()
    assert tasks == [('warrior', 'general', 0, False, 600000, False)]


def test_measurement_output_paths_are_distinct_and_non_overwriting(tmp_path, monkeypatch):
    from tools import strategy_measurements, build_measurements
    for module in (strategy_measurements, build_measurements):
        occupied = tmp_path/(module.__name__ + '.json')
        occupied.write_text('previous evidence')
        monkeypatch.setattr('sys.argv', [module.__name__, '--output', str(occupied)])
        with pytest.raises(ValueError, match='overwrite'):
            module.main()
        assert occupied.read_text() == 'previous evidence'
    monkeypatch.setattr(strategy_measurements, 'BUILDS', {})
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr('sys.argv', ['strategy_measurements'])
    strategy_measurements.main()
    assert (tmp_path/'build/validation/strategy-measurements.json').read_text().strip() == '[]'
    assert not (tmp_path/'build/validation/build-measurements.json').exists()


def test_native_payload_preserves_legacy_character_coverage_without_slicing():
    from tools.native_payload import controller_source
    source = controller_source('tools/native_editor_acceptance.py')
    tree = ast.parse(source)
    assert any(isinstance(node, ast.FunctionDef) and node.name == 'native' for node in tree.body)
    characters = next(ast.literal_eval(node.value) for node in tree.body if isinstance(node, ast.Assign)
                      and any(isinstance(target, ast.Name) and target.id == 'CHARACTERS' for target in node.targets))
    assert set('aAzZ0129!@#$%^&*()[]{}') - {'@', '$', '^', '&'} <= set(characters)
    assert "assert panel.editor.text=='SC    '" in source  # Shift, CapsLock and Tab remain real native cases.
    for controller in ('native_programming_controller', 'native_controls_controller',
                       'native_clipboard_acceptance', 'native_mobility_controller'):
        payload = controller_source(f'tools/{controller}.py')
        compile(payload, controller, 'exec')
        assert "split('\\nimport gc\\n')" not in payload


def test_native_economy_marks_exact_item_and_commits_while_paused(tmp_path, monkeypatch):
    import scriptfall
    from scriptfall.application import Application
    from scriptfall.game.commands import Interact
    from scriptfall.game.town import NPCS
    from scriptfall.ui.services import TownServicePanel
    from tools.set_economy_cocoa import fixture
    fixture(tmp_path)
    app = Application.open(tmp_path/'scriptfall.db', log=lambda _: None)
    monkeypatch.setattr(pygame.display, 'get_driver', lambda: 'cocoa')
    monkeypatch.setattr(pygame.event, 'get', lambda: [])
    try:
        game = app.simulation
        scriptfall.bind(game)
        game.player.x, game.player.y = NPCS['town:merchant'].position
        game.commands.submit(Interact('town:merchant'))
        app.tick()
        panel = TownServicePanel()
        panel.sync(game.snapshot())
        namespace = dict(OUTPUT_PATH=str(tmp_path/'result.json'), SCREENSHOT_DIR=str(tmp_path))
        exec(Path('tools/native_set_economy_controller.py').read_text(), namespace)
        namespace.update(stage=1, wait=0, frame=19, focus_game=lambda: True)
        sent = []
        namespace['key'] = lambda key, mod=0: sent.append(pygame.event.Event(pygame.KEYDOWN, key=key, mod=mod))
        before_tick = game.ticks
        namespace['advance']()
        for event in sent:
            panel.handle(event, game.snapshot(), game.commands.submit)
        app.flush_management()
        assert game.ticks == before_tick
        assert game.economy.wallet.gold == 1080, (list(game.logs), panel.service, panel.selling, panel.bulk.error, panel.bulk.confirmation, panel.bulk.selected_ids)
        assert namespace['sale_id'] not in {item.id for _, item in game.items.inventory.slots()}
        namespace['frame'] += 1
        namespace['advance']()
        assert namespace['stage'] == 2.5
        assert 'merchant_sale' in namespace['checks']
    finally:
        app.close()


def test_native_economy_two_slot_clicks_unequip_both_items_through_host(tmp_path, monkeypatch):
    from scriptfall.game.commands import EquipItem
    from scriptfall.game.items.sets import EQUIPMENT_SETS, generate_set_piece
    from scriptfall.game.simulation import Simulation
    from tests.support.controls import host, tap
    game = Simulation(start='town')
    for index, piece in enumerate(EQUIPMENT_SETS['stormforged'].pieces):
        item = generate_set_piece('stormforged', piece.id, 10, Random(index))
        game.items.inventory.add(item)
        game.commands.submit(EquipItem(item.id))
        game.tick()
    assert sum(view.item is not None for view in game.snapshot().equipment) == 4
    # Load the actual payload helper without installing its host event hook.
    tree = ast.parse(Path('tools/native_set_economy_controller.py').read_text())
    click = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == 'click_slot')
    namespace = {'pygame': pygame}
    exec(compile(ast.Module(body=[click], type_ignores=[]), '<native slot helper>', 'exec'), namespace)
    sent = []
    monkeypatch.setattr(pygame.event, 'post', sent.append)
    def unequip(index):
        def events(shell):
            sent.clear()
            namespace['click_slot'](index)
            return [*sent, *tap(pygame.K_u)]
        return events
    frames = host(monkeypatch, tmp_path, game,
                  [tap(pygame.K_i), unequip(3), unequip(1), []])
    assert [sum(view.item is not None for view in frame.equipment) for frame in frames] == [4, 3, 2, 2]
    remaining = {str(view.slot) for view in frames[-1].equipment if view.item}
    assert remaining == {'helmet', 'gloves'}
    assert all(frame.tick == frames[0].tick for frame in frames)


def test_performance_probe_counts_every_paused_render_after_warmup(tmp_path, monkeypatch):
    import pygame
    from tools.native_performance import measure_mode

    # Use SDL's dummy display to test instrumentation counts, not Cocoa timing.
    monkeypatch.setenv('SDL_VIDEODRIVER', 'dummy')
    monkeypatch.setenv('SDL_AUDIODRIVER', 'dummy')
    monkeypatch.setattr(pygame.display, 'get_driver', lambda: 'cocoa')
    events = iter([[pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE, mod=0)]])
    monkeypatch.setattr(pygame.event, 'get', lambda: next(events, []))

    result = measure_mode('closed', tmp_path, frames=4, warmup=1)

    assert [result[key]['samples'] for key in ('main_render', 'frame', 'programming_loop')] == [3, 3, 3]
