"""Second-review regressions for supported seeds and ordinary Python modules."""
from dataclasses import replace
import sys
from types import ModuleType
from uuid import uuid4

import pytest
import scriptfall

from scriptfall.application import Application
from scriptfall.game.commands import Move, Stop
from scriptfall.game.simulation import Simulation
from scriptfall.persistence import PersistenceError
from scriptfall.persistence.mappers import RunRecord, logical_snapshot
from scriptfall.scripting.api import PlayerAPI, WorldAPI
from scriptfall.scripting.runtime import ScriptRuntime, ScriptState


MIN_SEED, MAX_SEED = -(2**63), 2**63 - 1
INVALID_SEEDS = (True, False, MIN_SEED - 1, MAX_SEED + 1, 1.5, '123')


@pytest.mark.parametrize('seed', INVALID_SEEDS)
def test_invalid_public_entry_seed_cannot_poison_persistent_history(tmp_path, seed):
    app = Application.open(tmp_path / 'save.db', new=True, log=lambda _: None)
    game = app.simulation
    before = logical_snapshot(app.repository.load())
    world = WorldAPI(game.snapshot, game.commands.submit)
    terrain, rng = game.world.terrain, game.rng.getstate()
    try:
        world.enter_dungeon(seed=seed)
        app.tick()
        assert game.world.kind == 'town' and game.world.run == 0
        assert game.world.terrain is terrain and game.rng.getstate() == rng
        assert not app.runs and not app.pending_save
        assert 'seed must be' in game.logs[-1]
        assert app.save()
        assert logical_snapshot(app.repository.load()) == before
    finally:
        app.close()


@pytest.mark.parametrize('seed', INVALID_SEEDS)
def test_simulation_rejects_unsupported_character_seeds(seed):
    with pytest.raises(ValueError, match='seed must be'):
        Simulation(seed=seed)


@pytest.mark.parametrize('seed', (MIN_SEED, -1, 0, MAX_SEED))
def test_explicit_seed_boundaries_round_trip_exactly(tmp_path, seed):
    path = tmp_path / 'save.db'
    app = Application.open(path, new=True, log=lambda _: None)
    WorldAPI(app.simulation.snapshot, app.simulation.commands.submit).enter_dungeon(seed=seed)
    app.tick()
    assert app.simulation.world.kind == 'dungeon'
    assert not app.pending_save
    saved = app.repository.load()
    assert len(saved.runs) == 1 and saved.runs[0].seed == seed
    assert type(saved.runs[0].seed) is int
    assert app.close()
    loaded = Application.open(path, log=lambda _: None)
    try:
        assert loaded.state.runs == saved.runs
    finally:
        loaded.close()


@pytest.mark.parametrize('via_object', (False, True))
@pytest.mark.parametrize('base_seed', (MIN_SEED, 0, MAX_SEED))
def test_default_run_seed_preserves_addition_and_wraps_at_storage_boundary(tmp_path, via_object, base_seed):
    path = tmp_path / 'save.db'
    app = Application.open(path, new=True, seed=base_seed, log=lambda _: None)
    game = app.simulation
    world = WorldAPI(game.snapshot, game.commands.submit)
    player = PlayerAPI(game.snapshot, game.commands.submit)
    expected = (base_seed, MIN_SEED if base_seed == MAX_SEED else base_seed + 1)
    for seed in expected:
        if via_object:
            player.interact(world.entrance())
        else:
            world.enter_dungeon()
        app.tick()
        assert game.world.kind == 'dungeon' and game.world.layout.seed == seed
        assert not app.pending_save
        world.return_to_town()
        app.tick()
        assert game.world.kind == 'town' and not app.pending_save
    saved = app.repository.load()
    assert saved.seed == base_seed and tuple(run.seed for run in saved.runs) == expected
    assert all(run.failed and not run.returned_to_town for run in saved.runs)
    assert app.close()
    loaded = Application.open(path, log=lambda _: None)
    try:
        assert loaded.simulation.seed == base_seed and loaded.state.runs == saved.runs
    finally:
        loaded.close()


@pytest.mark.parametrize('location', ('character', 'run'))
@pytest.mark.parametrize('seed', INVALID_SEEDS)
def test_repository_rejects_unsupported_seeds_before_writing(tmp_path, location, seed):
    app = Application.open(tmp_path / 'save.db', new=True, log=lambda _: None)
    original = app.repository.load()
    if location == 'character':
        invalid = replace(original, seed=seed)
    else:
        run = RunRecord(str(uuid4()), 1, seed, original.class_id, original.last_played_at)
        invalid = replace(original, entered_runs=1, runs=(run,))
    try:
        with pytest.raises(PersistenceError):
            app.repository.save(invalid)
        assert app.repository.load() == original
    finally:
        app.close()


ANNOTATED_STRATEGY = '''from __future__ import annotations
from dataclasses import dataclass, fields
from typing import ClassVar, get_type_hints
from scriptfall import player

@dataclass
class State:
    steps: int = 0
    next: State | None = None
    label: ClassVar[str] = "strategy"

state = State()

def update():
    assert get_type_hints(State)["next"] == State | None
    assert [field.name for field in fields(State)] == ["steps", "next"]
    @dataclass
    class Frame:
        previous: State
    assert get_type_hints(Frame)["previous"] is State
    state.steps += 1
    player.move("east")
'''


def script_modules():
    return {name: module for name, module in sys.modules.copy().items()
            if name.startswith('_scriptfall_player')}


def test_postponed_dataclasses_and_forward_references_work_during_load_and_callbacks(tmp_path):
    path = tmp_path / 'player.py'
    path.write_text(ANNOTATED_STRATEGY, encoding='utf-8')
    game = Simulation(start='town')
    scriptfall.bind(game)
    before = script_modules()
    runtime = ScriptRuntime(path, game.logs.append)
    runtime.update()
    assert runtime.state == ScriptState.RUNNING, runtime.last_error
    assert runtime._module.state.steps == 1
    assert game.commands.pending() == (Move(1, 0),)
    assert script_modules() == before
    game.tick()
    runtime.update()
    assert runtime.state == ScriptState.RUNNING, runtime.last_error
    assert runtime._module.state.steps == 2
    assert game.commands.pending() == (Move(1, 0),)
    assert script_modules() == before


@pytest.mark.parametrize('phase', ('load', 'update'))
@pytest.mark.parametrize('failure', ('exception', 'lines', 'deadline'))
@pytest.mark.parametrize('prior_registration', (False, True))
def test_module_registration_restores_on_load_callback_and_budget_failure(tmp_path, monkeypatch,
                                                                         phase, failure, prior_registration):
    game = Simulation(start='town')
    scriptfall.bind(game)
    game.commands.submit(Stop())
    path = tmp_path / 'player.py'
    body = 'player.move("east")\n' + {
        'exception': 'raise ValueError("failed execution")\n',
        'lines': 'while True:\n    pass\n',
        'deadline': 'import time\ntime.sleep(1)\n',
    }[failure]
    if phase == 'load':
        source = 'from scriptfall import player\n' + body + '\ndef update(): pass\n'
    else:
        source = 'from scriptfall import player\ndef update():\n' + ''.join(
            '    ' + line + '\n' for line in body.splitlines())
    path.write_text(source, encoding='utf-8')
    runtime = ScriptRuntime(path, game.logs.append, seconds=.03, lines=1000 if failure == 'lines' else 20000)
    if prior_registration:
        previous = ModuleType(runtime._module_name)
        monkeypatch.setitem(sys.modules, runtime._module_name, previous)
    before = script_modules()
    runtime.update()
    assert runtime.state == ScriptState.ERROR
    assert ('ValueError' if failure == 'exception' else 'ExecutionLimit') in runtime.last_error
    assert game.commands.pending() == (Stop(),)
    assert script_modules() == before


def test_annotated_module_reload_failure_resumes_healthy_globals_without_registration_leaks(tmp_path):
    game = Simulation(start='town')
    scriptfall.bind(game)
    path = tmp_path / 'player.py'
    path.write_text(ANNOTATED_STRATEGY, encoding='utf-8')
    before = script_modules()
    runtime = ScriptRuntime(path, game.logs.append)
    runtime.update()
    assert runtime.state == ScriptState.RUNNING, runtime.last_error
    healthy = runtime._module
    game.commands.drain()
    path.write_text(ANNOTATED_STRATEGY.replace('state.steps += 1', 'raise ValueError("new callback failed")'), encoding='utf-8')
    runtime.update()
    assert runtime.state == ScriptState.ERROR and runtime._module is healthy
    assert not game.commands.pending() and healthy.state.steps == 1
    assert script_modules() == before
    assert runtime.resume()
    runtime.update()
    assert runtime.state == ScriptState.RUNNING, runtime.last_error
    assert healthy.state.steps == 2 and game.commands.pending() == (Move(1, 0),)
    assert script_modules() == before


def test_nested_runtimes_resolve_their_own_and_callers_annotated_types(tmp_path):
    game = Simulation(start='town')
    scriptfall.bind(game)
    prefix = 'from __future__ import annotations\nfrom dataclasses import dataclass\n' \
             'from typing import get_type_hints\nfrom scriptfall import player\n'
    parent_path, child_path = tmp_path / 'parent.py', tmp_path / 'child.py'
    parent_path.write_text(prefix + '''Alias = int
@dataclass
class Marker:
    value: Alias = 0
def update():
    assert get_type_hints(Marker)["value"] is int
    player.move("north")
    child.update()
    assert get_type_hints(Marker)["value"] is int
    player.move("south")
''', encoding='utf-8')
    child_path.write_text(prefix + '''Alias = str
@dataclass
class Marker:
    value: Alias = ""
def update():
    assert get_type_hints(Marker)["value"] is str
    assert get_type_hints(parent._module.Marker)["value"] is int
    player.move("west")
''', encoding='utf-8')
    before = script_modules()
    parent = ScriptRuntime(parent_path, game.logs.append)
    child = ScriptRuntime(child_path, game.logs.append)
    assert parent.reload(), parent.last_error
    assert child.reload(), child.last_error
    parent._module.child, child._module.parent = child, parent
    assert parent._module.Marker.__module__ != child._module.Marker.__module__
    parent.update()
    assert parent.state == child.state == ScriptState.RUNNING, (parent.last_error, child.last_error)
    assert game.commands.pending() == (Move(0, -1), Move(-1, 0), Move(0, 1))
    assert script_modules() == before
