"""Ring footprints and near-hit damage through the ordinary simulation cast path."""
from random import Random

import pytest

from scriptfall.game.commands import CastSkill, LearnSkill
from scriptfall.game.gems import GemBoard
from scriptfall.game.models import Entity
from scriptfall.game.progression import Progression
from scriptfall.game.simulation import Simulation
from scriptfall.game.skills import SKILLS
from scriptfall.game.stats import CharacterStats, Stats


def arena(class_id, skill_id, support=None):
    game = Simulation(class_id, seed=19, progression=Progression(40))
    if skill_id not in game.skills.ranks:
        game.skills.execute(LearnSkill(skill_id), in_town=True)
    board = GemBoard.from_legacy(class_id, (skill_id,))
    if support:
        board = board.place(support, 1, 1, learned=game.skills.ranks)
    game.skills.set_board(board)
    game.player.x, game.player.y = 0, 0
    game.player.stats.resource = game.player.stats.derived.max_resource
    game.rng = Random(0)  # The first four damage rolls are non-critical for these classes.
    return game


def foe(identifier, xy):
    return Entity(identifier, f'Target {identifier}', *xy,
                  CharacterStats(Stats(max_health=1000, armor=0, movement_speed=0)))


@pytest.mark.parametrize('class_id,skill_id,aim_distance', [
    ('mage', 'rime_halo', 0),
    ('knight', 'vesper_ring', 50),
])
@pytest.mark.parametrize('support,scale', [(None, 1.), ('wide_link', 1.4), ('focus_link', .7)])
def test_ring_cast_has_inclusive_edges_and_an_empty_center(class_id, skill_id, aim_distance, support, scale):
    game = arena(class_id, skill_id, support)
    game.player.x, game.player.y = 16, 32
    center_x, center_y = game.player.x, game.player.y + aim_distance
    outer = SKILLS[skill_id].area_of_effect * scale
    inner = outer * SKILLS[skill_id].inner_radius_ratio
    middle = (inner + outer) / 2
    positions = [(center_x + offset, center_y)
                 for offset in (0, inner - .125, inner, middle, outer, outer + .125)]
    positions.append((center_x, center_y + middle))
    game.enemies = [foe(index, xy) for index, xy in enumerate(positions, 1)]
    hidden_position = positions[-1]
    game.world.visible = lambda viewer, position: position != hidden_position
    selectors = {'position': (center_x, center_y)} if aim_distance else {}

    game._command(CastSkill(skill_id, **selectors))

    assert any(event.type == 'skill_cast' and event.data['skill_id'] == skill_id
               for event in game.events.views())
    hits = [e.target_id for e in game.damage_events]
    assert hits == [3, 4, 5]
    assert [e.id for e in game.enemies if e.hp < e.max_hp] == hits
    if skill_id == 'rime_halo':
        assert [e.id for e in game.enemies if any(s.id == 'frost_slow' for s in e.effects)] == hits


@pytest.mark.parametrize('class_id,skill_id,selectors', [
    ('mage', 'frost_nova', {}),
    ('ranger', 'rain_of_arrows', {'position': (0, 0)}),
])
def test_ordinary_area_skills_keep_their_center(class_id, skill_id, selectors):
    game = arena(class_id, skill_id)
    game.enemies = [foe(1, (0, 0))]

    game._command(CastSkill(skill_id, **selectors))

    assert [e.target_id for e in game.damage_events] == [1]


def test_crater_fist_resolves_each_cone_victim_at_its_own_distance():
    game = arena('barbarian', 'crater_fist')
    skill = SKILLS['crater_fist']
    game.enemies = [foe(1, (skill.close_range, 0)), foe(2, (skill.close_range + .125, 0)),
                    foe(3, (-2, 0))]  # Close but behind the caster.

    game._command(CastSkill(skill.id, direction=(1, 0)))

    near, far = game.damage_events
    assert (near.target_id, far.target_id) == (1, 2)
    assert not near.critical and not far.critical
    assert near.amount == pytest.approx(far.amount * (1 + skill.status_bonus))
    assert [e.hp for e in game.enemies] == pytest.approx([1000 - near.amount, 1000 - far.amount, 1000])


def test_veil_needle_close_bonus_applies_to_each_hit_without_hitting_a_second_victim():
    skill = SKILLS['veil_needle']
    amounts = []
    for distance in (skill.close_range, skill.close_range + .125):
        game = arena('assassin', skill.id)
        target, bystander = foe(1, (distance, 0)), foe(2, (distance + 1, 0))
        game.enemies = [target, bystander]

        game._command(CastSkill(skill.id, target_id=target.id))

        assert [e.target_id for e in game.damage_events] == [target.id, target.id]
        assert target.hp == pytest.approx(1000 - sum(e.amount for e in game.damage_events))
        assert bystander.hp == bystander.max_hp
        amounts.append(tuple(e.amount for e in game.damage_events))
    near, far = amounts
    assert near == pytest.approx(tuple(damage * (1 + skill.status_bonus) for damage in far))


@pytest.mark.parametrize('class_id,skill_id,selectors,reason', [
    ('mage', 'rime_halo', {'position': (0, 0)}, 'unsupported targeting mode'),
    ('knight', 'vesper_ring', {'target_id': 1}, 'unsupported targeting mode'),
    ('knight', 'vesper_ring', {'position': (83, 0)}, 'position out of range'),
])
def test_ring_cast_rejects_incorrect_aim_before_spending(class_id, skill_id, selectors, reason):
    game = arena(class_id, skill_id)
    game.enemies = [foe(1, (30, 0))]
    before = (game.player.stats.resource, dict(game.skills.cooldowns), game.rng.getstate())

    game._command(CastSkill(skill_id, **selectors))

    assert game.events.views()[-1].data['message'] == reason
    assert before == (game.player.stats.resource, game.skills.cooldowns, game.rng.getstate())
    assert not game.damage_events and game.enemies[0].hp == 1000
