"""Committed mobility distance is independent of ordinary locomotion speed."""
import pytest

from scriptfall.game.combat.effects import StatusEffect
from scriptfall.game.commands import CastSkill, EquipSkill, LearnSkill
from scriptfall.game.models import Entity
from scriptfall.game.progression import Progression
from scriptfall.game.simulation import Simulation
from scriptfall.game.stats import CharacterStats, Stats


POSITION_MOBILITY = [('ranger', 'dash'), ('ranger', 'reposition'),
                     ('mage', 'teleport'), ('assassin', 'measured_step')]
TARGET_MOBILITY = [('warrior', 'charge'), ('warrior', 'pressing_advance'),
                   ('rogue', 'shadowstep'), ('martial_artist', 'dash_strike')]


def arena(class_id, skill_id, slow):
    game = Simulation(class_id, seed=17, start='town', progression=Progression(20))
    if skill_id not in game.skills.ranks:
        game._command(LearnSkill(skill_id))
    game._command(EquipSkill(skill_id, 3))
    target = Entity(-1, 'Training Dummy', game.player.x + 32, game.player.y,
                    CharacterStats(Stats(max_health=10000, movement_speed=0)),
                    monster_id='training_dummy')
    game.enemies = [target]
    if slow:
        game.player.effects.append(StatusEffect('frost_slow', 2, target.id, 2, .5))
    return game, target


@pytest.mark.parametrize('slow', [False, True])
@pytest.mark.parametrize('class_id,skill_id', POSITION_MOBILITY)
def test_position_cast_reaches_validated_aim_under_slow(class_id, skill_id, slow):
    game, target = arena(class_id, skill_id, slow)
    destination = target.x, target.y
    resource = game.player.stats.resource
    random_state = game.rng.getstate()

    game._command(CastSkill(skill_id, position=destination))

    assert game.player.view().position == pytest.approx(destination)
    assert game.player.stats.resource == pytest.approx(resource - game.skills.definition(skill_id).resource_cost)
    assert game.skills.cooldowns[skill_id] > 0
    assert game.rng.getstate() == random_state
    event, = (e for e in game.events.views() if e.type == 'skill_cast')
    assert event.data['aim'] == destination
    assert event.data['position'] == pytest.approx(destination)
    assert bool(any(e.id == 'frost_slow' for e in game.player.effects)) == slow


@pytest.mark.parametrize('slow', [False, True])
@pytest.mark.parametrize('class_id,skill_id', TARGET_MOBILITY)
def test_target_cast_keeps_approach_standoff_under_slow(class_id, skill_id, slow):
    game, target = arena(class_id, skill_id, slow)
    destination = target.x - 12, target.y

    game._command(CastSkill(skill_id, target_id=target.id))

    assert game.player.view().position == pytest.approx(destination)
    assert game.skills.cooldowns[skill_id] > 0
    event, = (e for e in game.events.views() if e.type == 'skill_cast')
    assert event.target_id == target.id
    assert event.data['position'] == pytest.approx(destination)
    assert bool(any(e.id == 'frost_slow' for e in game.player.effects)) == slow


def test_ordinary_walking_still_obeys_slow():
    normal, _ = arena('mage', 'teleport', False)
    slowed, _ = arena('mage', 'teleport', True)
    origin = normal.player.x

    normal._move(normal.player, 32, 0, .1)
    slowed._move(slowed.player, 32, 0, .1)

    assert slowed.player.x - origin == pytest.approx((normal.player.x - origin) * .5)
    assert normal.player.y == slowed.player.y
