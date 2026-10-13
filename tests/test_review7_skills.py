"""Regression coverage for flat Spirit costs combined with percentage Talents."""
from random import Random

import pytest

from scriptfall.game.commands import (
    AllocateTalent, Attack, CastSkill, EquipItem, EquipSkill, LearnSkill,
    UpgradeSkill,
)
from scriptfall.game.items.sets import EQUIPMENT_SETS, generate_set_piece
from scriptfall.game.progression import Progression
from scriptfall.game.simulation import Simulation
from scriptfall.scripting.api import PlayerAPI


def martial_build(*, skill_rank=1, passive_rank=5, set_count=0,
                  talents=True, full_flow=False):
    game = Simulation('martial_artist', 123, start='town',
                      progression=Progression(40))
    discount = 'burst_discipline' if full_flow else 'counter_cadence'
    technique = 'roundhouse' if full_flow else 'counter'
    slots = ('turning_sweep', 'spirit_discipline', discount, technique)
    for slot, skill_id in enumerate(slots):
        if skill_id not in game.skills.ranks:
            game._command(LearnSkill(skill_id))
        rank = skill_rank if slot == 0 else passive_rank if slot in (1, 2) else 1
        for _ in range(rank - 1):
            game._command(UpgradeSkill(skill_id))
        game._command(EquipSkill(skill_id, slot))
    if talents:
        nodes = (('flow.flowing_flurry', 'flow.sweeping_arc', 'flow.complete_flow')
                 if full_flow else
                 ('retaliation.counter_patience', 'retaliation.ready_sweep'))
        for node in nodes:
            game._command(AllocateTalent('martial_artist.' + node))
    for index, piece in enumerate(EQUIPMENT_SETS['returninghand'].pieces[:set_count]):
        item = generate_set_piece('returninghand', piece.id, 20, Random(700 + index))
        game.items.inventory.add(item)
        game._command(EquipItem(item.id))
    game.skills.validate_build()
    assert tuple(game.skills.slots) == slots
    assert not any(event.type.endswith('rejected') for event in game.events.views())

    target = next(enemy for enemy in game.enemies if enemy.monster_id == 'training_dummy')
    game.player.x, game.player.y = target.x - 16, target.y
    # The ordinary unequipped Jab remains the rank-one basic action. Generate
    # Flow through real successful actions rather than inventing a fifth slot.
    game._command(Attack(target.id, pursue=False))
    if full_flow:
        game._command(CastSkill('roundhouse'))
        for _ in range(30):
            game.tick()
        game._command(Attack(target.id, pursue=False))
        assert game.skills.mechanics.flow == 3
    else:
        game._command(CastSkill('counter'))
        assert game.skills.mechanics.flow == 1
    return game


def sweep_view(game):
    return next(skill for skill in game.snapshot().skill_catalog
                if skill.id == 'turning_sweep')


@pytest.mark.parametrize('rank,base_cost,next_cost,set_count', (
    (1, 16, 16, 0),
    (5, 13.6, 13.28, 0),
    (10, 12, None, 0),
    (1, 16, 16, 2),
    (1, 16, 16, 4),
))
def test_flat_spirit_reduction_precedes_conditional_talent_and_set_discounts(
        rank, base_cost, next_cost, set_count):
    game = martial_build(skill_rank=rank, set_count=set_count)
    equipment_factor = (.9 if set_count >= 2 else 1) * (.7 if set_count == 4 else 1)
    # Spirit Discipline subtracts 5 before the shared percentage stage:
    # Counter Cadence 20% plus Ready Sweep 10%, then Returning Hand if worn.
    expected = (base_cost - 5) * .7 * equipment_factor
    before_reads = (game.rng.getstate(), game.skills.action_sequence)
    view = sweep_view(game)
    assert view.effective_resource_cost == pytest.approx(expected)
    if next_cost is not None:
        assert view.next_effective_definition.resource_cost == pytest.approx(
            (next_cost - 5) * .7 * equipment_factor)
    assert (game.rng.getstate(), game.skills.action_sequence) == before_reads

    api = PlayerAPI(game.snapshot, game.commands.submit)
    cost = view.effective_resource_cost
    game.player.stats.resource = cost - .001
    assert not api.skill_ready('turning_sweep')
    before_rejection = (game.player.stats.resource, game.rng.getstate(),
                        dict(game.skills.cooldowns), game.skills.action_sequence,
                        game.skills.mechanics.flow)
    game._command(CastSkill('turning_sweep', direction=(1, 0)))
    assert (game.player.stats.resource, game.rng.getstate(),
            dict(game.skills.cooldowns), game.skills.action_sequence,
            game.skills.mechanics.flow) == before_rejection
    assert game.events.views()[-1].type == 'skill_rejected'

    game.player.stats.resource = cost
    assert api.skill_ready('turning_sweep')
    api.cast('turning_sweep', direction=(1, 0))
    command, = game.commands.drain()
    assert command == CastSkill('turning_sweep', direction=(1, 0))
    game._command(command)
    assert game.player.stats.resource == pytest.approx(0)
    assert game.skills.action_sequence == before_rejection[3] + 1
    assert game.skills.mechanics.flow == 0
    assert game.skills.cooldowns['turning_sweep'] > 0
    assert not api.skill_ready('turning_sweep')


def test_percentage_ceiling_is_applied_after_flat_spirit_with_real_full_flow():
    game = martial_build(skill_rank=10, passive_rank=10, full_flow=True)
    # A legal four-slot build: ranked cost 12, flat Spirit reduction 7.5,
    # Burst Discipline 30% + Complete Flow 30% stop at the shared 50% ceiling.
    expected = (12 - 7.5) * .5
    assert sweep_view(game).effective_resource_cost == pytest.approx(expected)
    before = game.player.stats.resource
    game._command(CastSkill('turning_sweep', direction=(1, 0)))
    assert before - game.player.stats.resource == pytest.approx(expected)
    assert game.skills.mechanics.flow == 0


def test_passive_only_cost_is_preserved_without_talents():
    game = martial_build(talents=False)
    assert sweep_view(game).effective_resource_cost == pytest.approx((16 - 5) * .8)
    before = game.player.stats.resource
    game._command(CastSkill('turning_sweep', direction=(1, 0)))
    assert before - game.player.stats.resource == pytest.approx((16 - 5) * .8)


def test_counter_expiry_removes_both_conditional_discounts_from_cached_preview():
    game = martial_build()
    first = sweep_view(game)
    assert first.effective_resource_cost == pytest.approx(7.7)
    for _ in range(72):
        game.tick()
    assert game.skills.mechanics.flow == 1
    assert not any(effect.id == 'counter_ready' for effect in game.player.effects)
    expired = sweep_view(game)
    assert expired.effective_resource_cost == pytest.approx(11)
    assert first.effective_resource_cost == pytest.approx(7.7)
    before = game.player.stats.resource
    game._command(CastSkill('turning_sweep', direction=(1, 0)))
    assert before - game.player.stats.resource == pytest.approx(11)
