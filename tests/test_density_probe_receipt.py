"""Controlled payload checks; these do not establish native display acceptance."""
import atexit
import json
from pathlib import Path
from types import SimpleNamespace

import pygame
import pytest


@pytest.fixture
def density_controller(tmp_path, monkeypatch):
    from scriptfall.game.simulation import Simulation
    from scriptfall.scripting.runtime import ScriptRuntime
    from scriptfall.ui import app
    from scriptfall.ui.character_workspace import CharacterWorkspace
    from scriptfall.ui.game_screen import GameScreen
    strategy = tmp_path / 'strategy.py'
    strategy.write_text('def update(): pass\n')
    output = tmp_path / 'receipt.json'
    monkeypatch.setenv('SCRIPTFALL_DENSITY_STRATEGY', str(strategy))
    monkeypatch.setenv('SCRIPTFALL_DENSITY_RESULT', str(output))
    monkeypatch.setattr(atexit, 'register', lambda callback: callback)
    monkeypatch.setattr(pygame.display, 'flip', lambda: None)
    monkeypatch.setattr(ScriptRuntime, 'update', lambda runtime: None)
    for owner, name in ((app, 'draw'), (GameScreen, 'draw'),
                        (CharacterWorkspace, 'draw'), (Simulation, 'tick')):
        monkeypatch.setattr(owner, name, getattr(owner, name))
    namespace = {'__file__': str(Path('tools/native_density_performance_controller.py').resolve())}
    exec(Path(namespace['__file__']).read_text(), namespace)
    try:
        yield namespace, output
    finally:
        namespace['restore_hooks']()


@pytest.mark.parametrize('driver', ('dummy', 'cocoa'))
def test_density_receipt_retains_observed_driver_and_runtime_budget_after_shutdown(
        density_controller, monkeypatch, driver):
    from scriptfall.scripting.runtime import ScriptRuntime
    namespace, output = density_controller
    monkeypatch.setattr(pygame.display, 'get_driver', lambda: driver)
    pygame.display.flip()
    ScriptRuntime.update(SimpleNamespace(seconds=.025, last_error=''))
    monkeypatch.setattr(pygame.display, 'get_init', lambda: False)
    def no_display_after_shutdown():
        raise pygame.error('video system not initialized')
    monkeypatch.setattr(pygame.display, 'get_driver', no_display_after_shutdown)
    namespace['receipt']()
    result = json.loads(output.read_text())
    assert result['driver'] == driver
    assert result['script_deadline_seconds'] == .025


def test_density_receipt_does_not_invent_unobserved_host_facts(density_controller, monkeypatch):
    namespace, output = density_controller
    monkeypatch.setattr(pygame.display, 'get_init', lambda: False)
    namespace['receipt']()
    result = json.loads(output.read_text())
    assert result['driver'] is None
    assert result['script_deadline_seconds'] is None
    assert result['frame'] is None and not result['placed']


def test_density_probe_separates_cpu_work_from_wall_delay(density_controller):
    namespace, output = density_controller
    namespace['_placed'] = True
    namespace['_original_tick'] = lambda game: None
    wall, cpu = iter((1.0, 1.05)), iter((2.0, 2.002))
    namespace['perf_counter'] = lambda: next(wall)
    namespace['thread_time'] = lambda: next(cpu)
    namespace['tick'](None)
    namespace['receipt']()
    result = json.loads(output.read_text())
    assert result['simulation']['mean_ms'] == pytest.approx(50)
    assert result['cpu']['simulation']['mean_ms'] == pytest.approx(2)
    assert result['raw_seconds']['simulation_cpu'] == pytest.approx([.002])


def test_paused_runtime_updates_are_not_callback_samples(density_controller):
    from scriptfall.scripting.runtime import ScriptRuntime
    namespace, output = density_controller
    namespace['_placed'] = True
    runtime = SimpleNamespace(seconds=.1, last_error='', executions=0)
    ScriptRuntime.update(runtime)
    namespace['receipt']()
    assert json.loads(output.read_text())['callback'] is None
    def execute(runtime):
        runtime.executions += 1
    namespace['_original_update'] = execute
    ScriptRuntime.update(runtime)
    namespace['receipt']()
    result = json.loads(output.read_text())
    assert result['callback']['samples'] == 1
    assert result['cpu']['runtime_update']['samples'] == 1
