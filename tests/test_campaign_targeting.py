"""Earned campaign strategies respect observed skill range, links and Mark ownership."""
import pytest

import scriptfall
from scriptfall.game.commands import Attack, CastSkill, EquipSkill, LearnSkill
from scriptfall.game.progression import Progression
from scriptfall.game.simulation import Simulation
from tools.natural_progression import Policy


@pytest.mark.parametrize('class_id,mobility', [('ranger', 'dash'), ('mage', 'teleport')])
@pytest.mark.parametrize('distance,can_cast', [(60, True), (100, False)])
def test_position_skill_policy_checks_cast_range(class_id, mobility, distance, can_cast):
    game = Simulation(class_id, seed=123, progression=Progression(9))
    enemy = game.enemies[0]
    game.enemies = [enemy]
    enemy.x, enemy.y = game.player.x + distance, game.player.y
    game.skills.cooldowns.update((skill, 100) for skill in game.skills.equipped_ids if skill != mobility)
    scriptfall.bind(game)

    Policy(class_id, 'mechanic').update(game)

    command, = game.commands.drain()
    if can_cast:
        assert command == CastSkill(mobility, position=(enemy.x, enemy.y))
    else:
        assert command == Attack(enemy.id)


@pytest.mark.parametrize('mark_nearest', [False, True])
def test_prepared_dart_policy_checks_marked_target(mark_nearest):
    game = Simulation('assassin', seed=123, progression=Progression(20))
    game.skills.execute(LearnSkill('prepared_dart'), in_town=True)
    game.skills.execute(EquipSkill('prepared_dart', 2), in_town=True)
    nearest, further = game.enemies[:2]
    game.enemies = [nearest, further]
    nearest.x, nearest.y = game.player.x + 20, game.player.y
    further.x, further.y = game.player.x + 40, game.player.y
    marked = nearest if mark_nearest else further
    game._command(CastSkill('patient_mark', target_id=marked.id))
    assert game.skills.mechanics.mark.target_id == marked.id
    game.skills.cooldowns['assassin_cut'] = 100
    scriptfall.bind(game)

    Policy('assassin', 'mechanic').update(game)

    command, = game.commands.drain()
    if mark_nearest:
        assert command == CastSkill('prepared_dart', target_id=nearest.id)
    else:
        assert command == Attack(nearest.id)


def test_policy_uses_set_effective_area_for_a_valid_cast():
    from tests.support.sets import wear

    game = Simulation('warrior', seed=123, progression=Progression(20))
    wear(game, 'stormforged', count=3)
    game.skills.cooldowns.update((skill, 100) for skill in game.skills.equipped_ids if skill != 'whirlwind')
    scriptfall.bind(game)
    skill = next(s for s in scriptfall.player.equipped_skills() if s.id == 'whirlwind')
    baseline = skill.definition.area_of_effect
    outer = skill.effective_definition.area_of_effect
    assert outer > baseline
    enemy = game.enemies[0]
    game.enemies = [enemy]
    enemy.x, enemy.y = game.player.x + (baseline + outer) / 2, game.player.y

    Policy('warrior', 'mechanic').update(game)

    assert game.commands.drain() == (CastSkill('whirlwind'),)
