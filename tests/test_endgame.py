"""Finite challenge generation/progression and actual fixed-step build measurements."""
from dataclasses import FrozenInstanceError, replace
from pathlib import Path
from random import Random
import sys
import pytest
import scriptfall
from scriptfall.game.challenges import available_challenges, modify_layout, MAX_ITEM_LEVEL
from scriptfall.game.commands import EnterDungeon, ExitDungeon, StartTraining, MoveTo
from scriptfall.game.dungeon.generation import DungeonGenerator
from scriptfall.game.items.loot import BASIC_LOOT
from scriptfall.game.difficulty import progression_loot
from scriptfall.game.monsters.spawning import spawn_monster
from scriptfall.game.monsters.definitions import MONSTERS
from scriptfall.game.progression import Progression
from scriptfall.game.simulation import Simulation
from scriptfall.game.training import TrainingMeasurement
from scriptfall.persistence.mappers import restore
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from balance_report import benchmark_state, campaign, training_measurement


def test_challenge_unlock_order_bounds():
    assert available_challenges(19, {7}, set()) == ()
    assert available_challenges(20, {6}, set()) == ()
    assert available_challenges(20, {7}, set()) == (1,)
    assert available_challenges(20, {7}, {1,2}) == (1,2,3)
    assert available_challenges(20, {7}, set(range(1,11))) == tuple(range(1,11))
    game = restore(benchmark_state('warrior'))
    scriptfall.bind(game)
    assert scriptfall.world.available_challenges() == (1,)
    for level in (0, -1, 2, 11, 999999, True):
        if level == 2:
            scriptfall.world.enter_challenge(level)
            game.tick()
        else:
            with pytest.raises(ValueError): scriptfall.world.enter_challenge(level)
        assert game.world.kind == 'town'
    scriptfall.world.enter_challenge(1)
    game.tick()
    assert scriptfall.world.current_challenge() == 1
    assert len(scriptfall.world.challenge_modifiers()) == 6
    scriptfall.player.hp  # Public property remains read-only.


@pytest.mark.parametrize('theme', ['ashen_catacombs','infernal_crypt'])
@pytest.mark.parametrize('level', range(1,11))
def test_challenge_deterministic_geometry_elites_scaling_and_rewards(theme, level):
    normal = DungeonGenerator(123, tier=7, theme=theme).generate()
    layout = modify_layout(normal, level)
    assert layout == modify_layout(normal, level)
    assert layout.terrain == normal.terrain and layout.rooms == normal.rooms
    assert all(a.level == b.level + 2 * level for a,b in zip(layout.monsters,normal.monsters))
    assert sum(bool(m.elite) for m in layout.monsters) >= sum(bool(m.elite) for m in normal.monsters)
    assert all(len(m.elite_modifiers) == (2 if level >= 7 else 1) for m in layout.monsters if m.elite)
    if level >= 5:
        assert len(layout.objects) == len(normal.objects)-1
    for p, old in zip(layout.monsters,normal.monsters):
        a,b = spawn_monster(1,p,layout.terrain),spawn_monster(1,old,normal.terrain)
        # Modifier count can reduce elite armor/HP, so assert ordinary/boss progression directly.
        if not p.elite:
            assert a.max_hp > b.max_hp and a.damage > b.damage
        loot = progression_loot(BASIC_LOOT,p.level)
        assert loot.item_level_range[1] <= MAX_ITEM_LEVEL
        assert loot.item_level_range[0] > progression_loot(BASIC_LOOT,old.level).item_level_range[0]
    boss = next(m for m in layout.monsters if MONSTERS[m.monster_id].boss)
    if level == 10:
        assert boss.level == 56 and progression_loot(BASIC_LOOT,boss.level).item_level_range[1] == 57


def test_challenge_completion_failed_death_and_public_manual_parity():
    from scriptfall.ui.input import click, interact_nearest
    game = restore(benchmark_state('warrior'))
    scriptfall.bind(game)
    scriptfall.world.enter_challenge(1)
    intent = game.commands.drain()[0]
    state = game.snapshot()
    assert intent == click(state, *scriptfall.world.entrance().position, 7, 'ashen_catacombs', 1)
    assert intent == interact_nearest(state, 7, 'ashen_catacombs', 1)
    game.commands.submit(intent)
    game.tick()
    gear = game.items.equipment.items()
    game.player.hp = 0  # Scoped unit failure fixture, not campaign bypass.
    game.tick()
    assert game.world.kind == 'town' and game.world.failed_run_number
    assert not game.world.challenges_completed and game.items.equipment.items() == gear
    assert game.progression.xp == 0


@pytest.mark.parametrize('class_id',['warrior','ranger','mage'])
def test_training_normal_combat_window_is_deterministic_and_immutable(class_id):
    values=[]
    for _ in range(2):
        game = restore(benchmark_state(class_id))
        scriptfall.bind(game)
        game.player.x, game.player.y = (120, 184)
        scriptfall.world.start_training(); game.tick()
        dummy = scriptfall.world.training_dummy()
        scriptfall.player.attack(dummy)
        for _ in range(599):game.tick()
        t=scriptfall.world.training_results()
        assert t.duration == 10 and not t.active
        assert t.damage > 0 and t.hits > 0 and 0 <= t.criticals <= t.hits
        assert t.dps == t.damage / 10
        assert game.world.run == 1 and not game.items.ground
        with pytest.raises(FrozenInstanceError):t.hits=1
        game.tick()
        assert scriptfall.world.training_dummy() is not None
        values.append(t)
    assert values[0] == values[1]


def test_training_hit_damage_crit_count_and_fractional_simulation_duration():
    from scriptfall.game.combat.damage import DamageEvent
    from types import SimpleNamespace
    measurement=TrainingMeasurement()
    assert measurement.view.dps == 0
    measurement.start()
    measurement.hit(SimpleNamespace(amount=12,critical=True))
    measurement.hit(SimpleNamespace(amount=8,critical=False))
    measurement.advance(.1)
    assert (measurement.view.damage,measurement.view.hits,measurement.view.criticals) == (20,2,1)
    assert measurement.view.dps == 200
    for _ in range(99):measurement.advance(.1)
    assert measurement.view.duration == 10 and not measurement.view.active
    measurement.hit(SimpleNamespace(amount=999,critical=True))
    assert measurement.view.damage == 20


@pytest.mark.parametrize('style', ['whirlwind','defensive','crit','aoe','fire','frost'])
def test_six_build_measurements_are_repeatable(style):
    first=training_measurement(style)
    assert first == training_measurement(style)
    assert first['hits'] > 0 and first['duration'] == 10


@pytest.mark.parametrize('theme',['ashen_catacombs','infernal_crypt'])
@pytest.mark.parametrize('class_id',['warrior','ranger','mage'])
def test_public_all_classes_complete_challenge_both_themes(class_id,theme):
    result,game=campaign(class_id,theme)
    assert result['completed'], (result,tuple(game.logs)[-12:])
    assert game.world.challenges_completed == {1}
    assert result['item_levels'] and min(result['item_levels']) >= 35
