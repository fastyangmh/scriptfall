"""F5.3 authoritative objectives, detached facts and independent generation."""
from dataclasses import FrozenInstanceError, replace
import pytest
from scriptfall.game.commands import EnterDungeon, Interact, ExitDungeon, ChooseDungeonEvent
from scriptfall.game.combat.damage import DamageEvent
from scriptfall.game.dungeon.generation import DungeonConfig, DungeonGenerator
from scriptfall.game.dungeon.objectives import enemy_died
from scriptfall.game.dungeon.pathfinding import find_path
from scriptfall.game.simulation import Simulation
from scriptfall.game.skills import DamageType
from scriptfall.scripting.api import PlayerAPI, WorldAPI
from scriptfall.ui.input import click


def entered(kind='boss_hunt', seed=2):
    game = Simulation(start='town', dungeon_config=DungeonConfig(objective=kind))
    game._command(EnterDungeon(seed=seed))
    return game


def kill(game, enemy, source=0):
    enemy.hp = 0
    game._record_damage(DamageEvent(source, enemy.id, DamageType.PHYSICAL, 100, False))


def interact(game, obj):
    game.player.x, game.player.y = game.world.terrain.center(obj.cell)
    game.world.discover((game.player.x, game.player.y))
    game._command(Interact(obj.id))


def test_selection_repeatable_distribution_and_stream_independence():
    counts = dict.fromkeys(('boss_hunt', 'purge', 'seal_breaker'), 0)
    for seed in range(100):
        a, b = entered(None, seed), entered(None, seed)
        assert a.world.objective.view() == b.world.objective.view()
        counts[a.world.objective.kind] += 1
        baseline = entered('boss_hunt', seed)
        assert a.world.layout == baseline.world.layout
        assert a.rng.getstate() == baseline.rng.getstate()
        assert a.items.rng.getstate() == baseline.items.rng.getstate()
        assert [(o.kind, o.cell, o.effect) for o in a.world.objects.values() if o.kind != 'seal'] == [
            (o.kind, o.cell, o.effect) for o in baseline.world.objects.values()]
    assert all(counts.values())


@pytest.mark.parametrize('kind', ['boss_hunt', 'purge', 'seal_breaker'])
def test_exit_and_completion_idempotent(kind):
    game = entered(kind)
    portal = next(o for o in game.world.objects.values() if o.kind == 'exit')
    boss = next(e for e in game.enemies if e.is_boss)
    kill(game, boss)
    if kind != 'boss_hunt':
        assert portal.state == 'locked'
    if kind == 'purge':
        for enemy in game.enemies:
            if enemy.hp:
                kill(game, enemy, -100)
    if kind == 'seal_breaker':
        for seal in tuple(game.world.objects.values()):
            if seal.kind == 'seal':
                interact(game, seal)
                rewards = tuple(game.items.ground)
                interact(game, seal)
                assert tuple(game.items.ground) == rewards
    objective = game.world.objective
    assert objective.completed and portal.state == 'active'
    rewards = tuple(game.items.ground)
    kill(game, boss)
    enemy_died(game, boss)
    assert tuple(game.items.ground) == rewards
    assert game.events.count('objective_completed') == 1
    interact(game, portal)
    game._command(ExitDungeon())
    assert game.world.completed_runs == 1 and game.world.objective is None
    assert game.events.count('dungeon_completed') == 1


def test_purge_membership_is_initial_ids_not_transient_roster():
    game = entered('purge')
    objective = game.world.objective
    initial = set(objective.remaining)
    assert initial == {e.id for e in game.enemies}
    # A hostile summon, optional member, training actor or friendly minion is
    # excluded by the same authoritative identity rule, regardless of type.
    from copy import deepcopy
    extra = deepcopy(game.enemies[0])
    extra.id = game.next_enemy_id()
    game.enemies.append(extra)
    kill(game, extra)
    assert objective.progress == 0 and objective.remaining == initial
    for enemy in game.enemies[:-1]:
        kill(game, enemy, -100)
    assert objective.progress == objective.required and not objective.remaining
    assert objective.completed


@pytest.mark.parametrize('seed', range(10))
def test_seals_reachable_bounded_and_fog_safe(seed):
    game = entered('seal_breaker', seed)
    world = WorldAPI(game.snapshot, game.commands.submit)
    private = [o for o in game.world.objects.values() if o.kind == 'seal']
    assert 2 <= len(private) <= 3
    assert not world.seals()
    assert not any(e.type == 'seal_activated' for e in game.events.views())
    for seal in private:
        assert find_path(game.world.terrain, game.world.layout.start, seal.cell)
        assert seal.cell not in {m.cell for m in game.world.layout.monsters}
        assert not world.path_to(*game.world.terrain.center(seal.cell))
        game._command(Interact(seal.id))
        assert seal.state == 'unused'
    view = world.objective()
    with pytest.raises(FrozenInstanceError):
        view.progress = 100
    assert not hasattr(view, 'remaining') and not hasattr(view, 'boss_id')
    for seal in private:
        interact(game, seal)
    assert view.progress == 0 and world.objective().progress == len(private)


def test_manual_python_shared_seal_command():
    game = entered('seal_breaker')
    seal = next(o for o in game.world.objects.values() if o.kind == 'seal')
    game.enemies.clear()  # Manual pointer has no enemy competing for the click.
    game.player.x, game.player.y = game.world.terrain.center(seal.cell)
    game.world.discover((game.player.x, game.player.y))
    world = WorldAPI(game.snapshot, game.commands.submit)
    player = PlayerAPI(game.snapshot, game.commands.submit)
    view = next(s for s in world.seals() if s.id == seal.id)
    manual = click(game.snapshot(), *view.position)
    player.interact(view)
    assert game.commands.drain() == (manual,)
    game._command(manual)
    assert world.objective().progress == 1


@pytest.mark.parametrize('kind,effect', [('purge', 'blood_altar'), ('purge', 'elite_hunt'),
                                        ('seal_breaker', 'cursed_cache'), ('seal_breaker', 'trial_chamber')])
def test_optional_content_is_not_required(kind, effect):
    from scriptfall.game.dungeon.events import DUNGEON_EVENTS
    game = entered(kind, 123)
    mandatory = {e.id for e in game.enemies}
    event = next(o for o in game.world.objects.values() if o.kind == 'event')
    event.effect, event.name = effect, DUNGEON_EVENTS[effect].name
    event.state = 'available' if effect in ('elite_hunt', 'trial_chamber') else 'unused'
    game.player.x, game.player.y = game.world.terrain.center(event.cell)
    game.world.discover((game.player.x, game.player.y))
    initial = set(game.world.objective.remaining)
    game._command(ChooseDungeonEvent(event.id, 'accept'))
    assert game.world.objective.progress == 0
    assert game.world.objective.remaining == initial
    optional = [e for e in game.enemies if e.id not in initial and not e.is_boss] if kind == 'purge' else []
    for enemy in optional:
        kill(game, enemy)
    assert game.world.objective.progress == 0
    for enemy in game.enemies:
        if enemy.hp and enemy.id in mandatory:
            kill(game, enemy)
    for seal in tuple(game.world.objects.values()):
        if seal.kind == 'seal':
            interact(game, seal)
    assert game.world.objective.completed


def test_death_cleanup_and_late_old_ids():
    game = entered('purge')
    old = game.world.objective
    enemy = game.enemies[0]
    game.player.hp = 0
    game._record_player_death(DamageEvent(enemy.id, 0, DamageType.PHYSICAL, 100, False))
    game.recover_from_death()
    assert game.world.objective is None and game.world.kind == 'town'
    game.player.hp = game.player.max_hp
    game._command(EnterDungeon(seed=2))
    current = game.world.objective
    enemy_died(game, enemy)
    assert current.progress == 0 and not current.completed
    assert old.progress == 0


def test_abyss_keeps_existing_objective():
    from scriptfall.game.dungeon.world import WorldState
    world = WorldState('town')
    world.enter(2, DungeonConfig(objective='seal_breaker'), 7, challenge=1)
    assert world.objective is None and not any(o.kind == 'seal' for o in world.objects.values())


def test_seals_before_boss_and_minimum_room_count():
    game = Simulation(start='town', dungeon_config=DungeonConfig(min_rooms=4, max_rooms=4, objective='seal_breaker'))
    game._command(EnterDungeon(seed=2))
    objective = game.world.objective
    assert objective.required == 2
    for seal in tuple(game.world.objects.values()):
        if seal.kind == 'seal':
            interact(game, seal)
    assert objective.progress == 2 and not objective.completed
    kill(game, next(e for e in game.enemies if e.is_boss))
    assert objective.completed


def test_required_hostile_summons_are_excluded_and_initial_roster_reachable():
    game = entered('purge')
    initial = set(game.world.objective.remaining)
    for placement in game.world.layout.monsters:
        assert find_path(game.world.terrain, game.world.layout.start, placement.cell)
    boss = next(e for e in game.enemies if e.is_boss)
    game.player.x, game.player.y = boss.x + 24, boss.y
    game.world.discover((game.player.x, game.player.y))
    game.ai.update(game, 3)
    summons = [enemy for enemy in game.enemies if enemy.id not in initial]
    assert summons
    for enemy in tuple(game.enemies):
        if enemy.id in initial:
            kill(game, enemy)
    assert game.world.objective.completed
    assert all(enemy.hp > 0 for enemy in summons)


@pytest.mark.parametrize('kind', ['purge', 'seal_breaker'])
@pytest.mark.parametrize('discard', ['restart', 'close'])
def test_save_and_runtime_discard_keep_town_only_policy(tmp_path, kind, discard):
    from scriptfall.application import Application
    path = tmp_path / 'isolated.db'
    app = Application.open(path, class_id='summoner')
    old = app.simulation
    old.dungeon_config = DungeonConfig(objective=kind)
    old._command(EnterDungeon(seed=2))
    if kind == 'seal_breaker':
        seal = next(o for o in old.world.objects.values() if o.kind == 'seal')
        interact(old, seal)
    else:
        kill(old, old.enemies[0], -101)
    assert app.save()
    getattr(app, discard)()
    assert old.world.objective is None
    if discard == 'restart':
        assert app.simulation.world.kind == 'town' and app.simulation.world.objective is None
        app.close()
    reopened = Application.open(path)
    assert reopened.simulation.world.kind == 'town'
    assert reopened.simulation.world.objective is None
    assert not reopened.simulation.items.ground
    reopened.close()


@pytest.mark.parametrize('kind', ['purge', 'seal_breaker'])
@pytest.mark.parametrize('state', ['refused', 'failed'])
def test_refused_failed_optional_content_does_not_gate(kind, state):
    from scriptfall.game.dungeon.events import update_events
    game = entered(kind, 123)
    initial = tuple(game.enemies)
    event = next(o for o in game.world.objects.values() if o.kind == 'event')
    event.effect, event.state = 'trial_chamber', 'available'
    game.player.x, game.player.y = game.world.terrain.center(event.cell)
    game.world.discover((game.player.x, game.player.y))
    game._command(ChooseDungeonEvent(event.id, 'leave' if state == 'refused' else 'accept'))
    if state == 'failed':
        game.player.x, game.player.y = game.world.terrain.center(game.world.layout.start)
        update_events(game)
        assert event.state == 'failed'
    for enemy in initial:
        kill(game, enemy)
    for seal in tuple(game.world.objects.values()):
        if seal.kind == 'seal':
            interact(game, seal)
    assert game.world.objective.completed
    assert game.events.count('dungeon_event_completed') == 0
