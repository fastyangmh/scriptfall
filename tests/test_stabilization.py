"""Batch A regressions use temporary saves and detached simulation fixtures."""
from random import Random
import pytest
from scriptfall.application import Application
from scriptfall.persistence import PersistenceError
from scriptfall.game.commands import EnterDungeon
from scriptfall.game.simulation import Simulation
from scriptfall.game.items.generation import generate_item
from scriptfall.game.items.models import Rarity
from scriptfall.game.items.currency import Gold
from scriptfall.game.combat.damage import DamageEvent
from scriptfall.game.skills import DamageType
from scriptfall.ui.input import skill_slot, pickup_nearest, click


def test_entry_failure_retries_without_ownership_change(tmp_path, monkeypatch):
    app = Application.open(tmp_path / 'save.db', log=lambda _: None)
    writer = app.repository.save
    calls = []
    def fail_once(state, **kwargs):
        calls.append(state)
        if len(calls) == 1:
            raise PersistenceError('injected')
        writer(state, **kwargs)
    monkeypatch.setattr(app.repository, 'save', fail_once)
    app.simulation.commands.submit(EnterDungeon())
    app.tick()
    assert app.state.entered_runs == 0
    assert app.simulation.world.kind == 'dungeon'
    for _ in range(120):
        app.tick()
    assert app.state.entered_runs == 1
    assert len(app.state.runs) == 1
    app.database.close()


def test_pointer_target_beats_player_distance():
    game = Simulation()
    game.enemies[0].x, game.enemies[0].y = 75, 105
    game.enemies[1].x, game.enemies[1].y = 100, 105
    assert skill_slot(game.snapshot(), 0, (100, 105)).target_id == game.enemies[1].id


def test_full_inventory_overlapping_gold():
    game = Simulation()
    game.items.inventory.capacity = 0
    gear = generate_item('iron_sword', Rarity.COMMON, 1, Random(1))
    game.items.place(gear, (65, 105))
    game.items.place(Gold('gold', 3), (65, 105))
    assert pickup_nearest(game.snapshot()).item_id == 'gold'
    assert click(game.snapshot(), 65, 105).item_id == 'gold'


def test_death_event_once_with_run_context():
    game = Simulation(start='town')
    game.commands.submit(EnterDungeon()); game.tick()
    run = game.world.run
    game.player.hp = 0
    damage = DamageEvent(101, 0, DamageType.PHYSICAL, 10000, False)
    game._record_damage(damage); game._record_damage(damage)
    game.recover_from_death()
    events = [e for e in game.events.views() if e.type == 'player_died']
    assert len(events) == 1
    assert events[0].data['run'] == run
    assert game.world.failed_run_number == run
    assert game.world.kind == 'town'
    assert not game.world.completed_runs


@pytest.mark.parametrize('failures', [1, 3])
def test_pending_level_new_state_and_idle(tmp_path, monkeypatch, failures):
    app = Application.open(tmp_path / 'save.db', log=lambda _: None)
    writer = app.repository.save
    calls = []
    def failing(state, **kwargs):
        calls.append(state)
        if len(calls) <= failures:
            raise PersistenceError('injected')
        writer(state, **kwargs)
    monkeypatch.setattr(app.repository, 'save', failing)
    app.simulation.grant_xp(100, 'fixture')
    app.tick()
    assert app.pending_save
    persisted_revision = app._persisted_revision
    for _ in range(30): app.tick()
    assert len(calls) == 1
    assert app._persisted_revision == persisted_revision
    app.simulation.economy.wallet.gain(7)
    for _ in range(failures * 60): app.tick()
    assert not app.pending_save
    assert app.state.level == 2 and app.state.gold == 7
    assert len(calls) == failures + 1
    assert sum('[Save] Failed:' in line for line in app.simulation.logs) == 1
    for _ in range(120): app.tick()
    assert len(calls) == failures + 1
    app.database.close()


@pytest.mark.parametrize('normal_pending', [False, True])
def test_rollback_does_not_queue_purchase(tmp_path, monkeypatch, normal_pending):
    from scriptfall.game.commands import BuyItem
    from scriptfall.game.town import NPCS
    app = Application.open(tmp_path / 'save.db', log=lambda _: None)
    game = app.simulation
    game.player.x, game.player.y = NPCS['town:merchant'].position
    game.economy.wallet.gain(100)
    assert app.save()
    writer = app.repository.save
    def fail(state, **kwargs): raise PersistenceError('injected transaction')
    monkeypatch.setattr(app.repository, 'save', fail)
    if normal_pending:
        game.grant_xp(100, 'fixture')
    game.commands.submit(BuyItem('iron_helmet', game.economy.sequence))
    app.tick()
    assert app.pending_save == normal_pending
    assert game.economy.wallet.gold == 100
    assert not game.items.inventory.items()
    monkeypatch.setattr(app.repository, 'save', writer)
    for _ in range(120): app.tick()
    assert app.state.gold == 100 and not app.state.inventory
    assert game.economy.sequence == 0
    assert app.state.level == (2 if normal_pending else 1)
    app.database.close()


@pytest.mark.parametrize('capacity', [0, 1])
def test_overlapping_materials_are_collectible_once(capacity):
    from scriptfall.game.items.materials import MaterialDrop
    game = Simulation()
    game.items.inventory.capacity = capacity
    gear = generate_item('iron_sword', Rarity.COMMON, 1, Random(1))
    game.items.place(gear, (65, 105))
    for material in ('scrap', 'arcane_dust'):
        game.items.place(MaterialDrop(material, material, 3), (65, 105))
    game.items.place(Gold('gold', 3), (65, 105))
    for _ in range(3):
        command = click(game.snapshot(), 65, 105)
        assert command.item_id != gear.id
        game._command(command)
        game._command(command)  # stale action does not double credit
    assert game.economy.wallet.gold == 3
    assert game.crafting.balances['scrap'] == game.crafting.balances['arcane_dust'] == 3
    assert len(game.items.ground) == 1
    if capacity == 0:
        assert pickup_nearest(game.snapshot()) is None
    else:
        assert pickup_nearest(game.snapshot()).item_id == gear.id


def test_ineligible_loot_overflow_and_range():
    from scriptfall.game.items.materials import MaterialDrop, MAX_MATERIAL
    from scriptfall.game.economy import MAX_GOLD
    game = Simulation()
    game.economy.wallet.gain(MAX_GOLD)
    game.crafting.balances['scrap'] = MAX_MATERIAL
    game.items.place(Gold('gold', 1), (65, 105))
    game.items.place(MaterialDrop('scrap', 'scrap', 1), (65, 105))
    game.items.place(MaterialDrop('dust', 'arcane_dust', 1), (200, 105))
    assert pickup_nearest(game.snapshot()) is None
    assert len(game.items.ground) == 3


def test_pointer_out_of_range_rejects_without_substitution():
    game = Simulation()
    game.enemies[0].x, game.enemies[0].y = 75, 105
    game.enemies[1].x, game.enemies[1].y = 100, 105
    hp = [e.hp for e in game.enemies]
    command = skill_slot(game.snapshot(), 0, pointer=(100, 105))
    game._command(command)
    assert [e.hp for e in game.enemies] == hp
    assert any('out of range' in line for line in game.logs)


def test_death_history_eviction_and_second_run(tmp_path):
    game = Simulation(start='town')
    for _ in range(2):
        game.commands.submit(EnterDungeon()); game.tick()
        game.player.hp = 0
        game.tick()
    for _ in range(600): game.emit('diagnostic_fixture')
    assert not any(e.type == 'player_died' for e in game.events.views())
    assert game.events.count('player_died') == 2
    assert game.events.count('run_failed') == 2
    assert Simulation(start='town').events.count('player_died') == 0


@pytest.mark.parametrize('choice', ['Save', 'Discard', 'Cancel'])
@pytest.mark.parametrize('action', ['Quit', 'Return to Title'])
def test_dirty_exit_choices(tmp_path, choice, action):
    from scriptfall.ui.editor import CodeEditor
    from scriptfall.ui.exit_guard import ExitGuard
    path = tmp_path / 'player.py'; path.write_text('# original\n')
    editor = CodeEditor(path)
    editor.insert('def update():\n    pass\n')
    guard = ExitGuard(editor)
    assert not guard.request(action)
    assert guard.choose(choice) == (None if choice == 'Cancel' else action)
    assert path.read_text() == (editor.text if choice == 'Save' else '# original\n')
    assert editor.text.startswith('def update():\n    pass\n')


@pytest.mark.parametrize('failure', ['writer', 'conflict'])
def test_exit_save_failure_retains_buffer(tmp_path, monkeypatch, failure):
    from scriptfall.ui.editor import CodeEditor
    from scriptfall.ui.exit_guard import ExitGuard
    path = tmp_path / 'player.py'; path.write_text('# original\n')
    editor = CodeEditor(path); editor.insert('print(1)\nprint(2)\n')
    guard = ExitGuard(editor); guard.request('Quit')
    if failure == 'conflict': path.write_text('# external\n')
    else:
        def fail(*a, **kw): raise OSError('injected writer')
        monkeypatch.setattr('os.replace', fail)
    assert guard.choose('Save') is None
    assert guard.action == 'Quit' and editor.dirty
    assert editor.text.startswith('print(1)\nprint(2)\n')
    assert guard.choose('Cancel') is None
    assert editor.dirty


def test_measurement_report_observes_lethal_damage_despite_eviction(monkeypatch):
    import tools.campaigns as campaigns
    from scriptfall.game.combat.actions import apply_damage
    from scriptfall.game.combat.damage import DamageRequest
    class LethalController:
        last_error = ''
        def __init__(self, path, log): self.calls = 0
    # Public API objects hide the backing game, so bind captures the tool's game.
    import scriptfall
    original = scriptfall.bind
    games = []
    def bind(game): games.append(game); original(game)
    monkeypatch.setattr(scriptfall, 'bind', bind)
    def update(self):
        game = games[-1]
        self.calls += 1
        if self.calls == 1: game.commands.submit(EnterDungeon())
        else:
            damage = apply_damage(DamageRequest(0, 0, DamageType.PHYSICAL, 100000), game.player, game.player, game.rng)
            game._record_damage(damage)
            for _ in range(600): game.emit('fixture_eviction')
    LethalController.update = update
    monkeypatch.setattr(campaigns, 'ScriptRuntime', LethalController)
    report = campaigns.campaign(('warrior', 'fresh three-run'))
    assert report['deaths'] == 1 and not report['completed']
    assert games[-1].world.kind == 'town'
    assert not any(e.type == 'player_died' for e in games[-1].events.views())


@pytest.mark.parametrize('outcome', ['completed', 'failed'])
def test_run_history_retry(tmp_path, monkeypatch, outcome):
    app = Application.open(tmp_path / 'save.db', log=lambda _: None)
    app.simulation.commands.submit(EnterDungeon()); app.tick()
    writer = app.repository.save
    def fail(state, **kwargs): raise PersistenceError('injected history')
    monkeypatch.setattr(app.repository, 'save', fail)
    if outcome == 'failed':
        app.simulation.player.hp = 0
    else:
        app.simulation.world.completed_runs += 1
        app.simulation.world.town()
        app.simulation.enemies.clear()
    app.tick()
    assert app.pending_save
    monkeypatch.setattr(app.repository, 'save', writer)
    for _ in range(60): app.tick()
    assert not app.pending_save
    assert getattr(app.state.runs[-1], 'returned_to_town' if outcome == 'completed' else 'failed')
    app.database.close()


@pytest.mark.parametrize('scale', [1, 2, 3])
def test_scaled_camera_pointer_python_parity(scale):
    from scriptfall.ui.display import DisplayTransform
    from scriptfall.scripting.api import PlayerAPI
    game = Simulation('ranger')
    game.enemies[0].x, game.enemies[0].y = 75, 105
    game.enemies[1].x, game.enemies[1].y = 150, 125
    transform = DisplayTransform((480, 270), (480 * scale + 20, 270 * scale + 30))
    camera = (50, 20)
    point = transform.point((transform.rect.x + 100 * transform.rect.width/480,
                             transform.rect.y + 105 * transform.rect.height/270))
    aim = (point[0] + camera[0], point[1] + camera[1])
    manual = skill_slot(game.snapshot(), 0, pointer=aim)
    PlayerAPI(game.snapshot, game.commands.submit).cast(manual.skill_id, target=game.enemies[1].id)
    assert game.commands.drain() == (manual,)
    assert manual.target_id == game.enemies[1].id


def test_execution_limit_diagnostic_excludes_script_contents(tmp_path):
    from scriptfall.scripting.runtime import ScriptRuntime
    path = tmp_path / 'player.py'
    path.write_text('# confidential fixture marker\ndef update():\n    while True:\n        pass\n')
    runtime = ScriptRuntime(path, lambda _: None, lines=20)
    runtime.update(123)
    diagnostic = runtime.limit_diagnostic
    assert diagnostic['callback'] == 'update' and diagnostic['tick'] == 123
    assert diagnostic['frames'] and diagnostic['error']
    assert diagnostic['cpu_ms'] >= 0 and diagnostic['elapsed_ms'] >= 0
    assert 'confidential fixture marker' not in str(diagnostic)
