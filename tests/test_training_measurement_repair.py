"""First dummy contact attributes exactly one committed cast's measurements."""
from dataclasses import asdict
from random import Random

import pytest

from scriptfall.game.commands import CastSkill, EquipItem, EquipSkill, Interact
from scriptfall.game.items.generation import generate_item
from scriptfall.game.items.models import Rarity
from scriptfall.game.progression import Progression
from scriptfall.game.simulation import Simulation
from scriptfall.game.training import TrainingView
from scriptfall.scripting.api import PlayerAPI
from scriptfall.ui.input import skill_slot


def fixture(class_id, *, explicit=False, timed=False, legendary=False):
    game = Simulation(class_id, start='town', progression=Progression(8))
    target = game.enemies[0]
    game.player.x, game.player.y = target.x - 15, target.y
    if explicit:
        game._command(Interact('town:dummy'))
    elif timed:
        game.start_training()
    if legendary:
        item = generate_item('copper_ring', Rarity.LEGENDARY, 8, Random(5),
                             class_id=class_id, power_weights=(('flowing_fists', 1),))
        game.items.inventory.add(item)
        game._command(EquipItem(item.id, 'ring_1'))
        game._command(EquipSkill('flurry', 0))
    game.player.stats.resource = 20
    game.rng = Random(0)
    return game


def cast(game, skill):
    game._command(CastSkill(skill, target_id=game.enemies[0].id))


@pytest.mark.parametrize('class_id,skill', [('mage', 'fireball'), ('martial_artist', 'jab'),
                                         ('rogue', 'quick_strike')])
def test_first_action_matches_explicit_start_and_keeps_real_outcome(class_id, skill):
    direct, explicit = (fixture(class_id, explicit=value) for value in (False, True))
    for game in (direct, explicit):
        cast(game, skill)
    assert direct.training.view == explicit.training.view
    assert direct.player.stats.resource == explicit.player.stats.resource
    assert direct.rng.getstate() == explicit.rng.getstate()
    assert direct.skills.cooldowns == explicit.skills.cooldowns
    view = direct.training.view
    assert view.hits == 1
    if class_id == 'mage':
        assert (view.resource_spent, view.resource_used, view.damage) == (5, 5, 32.5)
    elif class_id == 'martial_artist':
        assert (view.resource_generated, view.flow_gained, view.resource_spent) == (9, 1, 0)
    else:
        assert view.combo_generated == 1


@pytest.mark.parametrize('rejection', ['cooldown', 'resource', 'target'])
def test_rejected_first_action_never_starts_or_leaks_to_next_action(rejection):
    game = fixture('mage')
    if rejection == 'cooldown':
        game.skills.cooldowns['fireball'] = 1
    if rejection == 'resource':
        game.player.stats.resource = 0
    command = CastSkill('fireball', target_id=987 if rejection == 'target' else game.enemies[0].id)
    game._command(command)
    assert game.training.view == TrainingView()
    assert game.events.views()[-1].type == 'skill_rejected'
    game.skills.advance(1)
    game.player.stats.resource = 20
    cast(game, 'fireball')
    reference = fixture('mage', explicit=True)
    cast(reference, 'fireball')
    assert game.training.view == reference.training.view


def test_first_multihit_counts_legendary_and_following_actions_once():
    direct, explicit = (fixture('martial_artist', explicit=value, legendary=True) for value in (False, True))
    for game in (direct, explicit):
        cast(game, 'flurry')
    assert direct.training.view == explicit.training.view
    first = direct.training.view
    assert first.hits == first.multihit_count == 4
    assert first.legendary_activations == 1
    assert first.resource_spent == 18
    assert first.resource_used == 16  # First Flow generation restores two Spirit.
    for game in (direct, explicit):
        game.skills.advance(3)
        game.player.stats.resource = 20
        cast(game, 'flurry')
    assert direct.training.view == explicit.training.view
    second = direct.training.view
    assert second.hits == 2 * first.hits
    assert second.resource_spent == 2 * first.resource_spent
    assert second.legendary_activations == 2


def test_non_damaging_cast_is_not_carried_into_later_dummy_contact():
    game = fixture('mage')
    origin = game.player.view().position
    game._command(CastSkill('teleport', position=origin))
    assert not game.training.view.active
    game.player.stats.resource = 20
    cast(game, 'fireball')
    assert game.training.view.resource_spent == 5
    assert game.training.view.resource_used == 5


def test_timed_completion_and_explicit_reset_keep_existing_contract():
    game = fixture('mage', timed=True)
    cast(game, 'fireball')
    assert game.training.view.resource_spent == 5
    for _ in range(600):
        game.tick()
    completed = game.training.view
    assert completed.duration == 10 and not completed.active
    game.start_training(permanent=True)
    assert game.training.view == TrainingView(active=True)
    game.player.stats.resource = 20
    cast(game, 'fireball')
    assert game.training.view.resource_spent == 5
    game.training.advance(11)
    assert game.training.view.active and game.training.view.duration == 11


def test_public_python_and_manual_first_cast_share_measurement():
    scripted, manual = fixture('mage'), fixture('mage')
    api = PlayerAPI(scripted.snapshot, scripted.commands.submit)
    api.cast('fireball', scripted.enemies[0].view())
    command = skill_slot(manual.snapshot(), 0)
    manual.commands.submit(command)
    scripted.tick()
    manual.tick()
    assert asdict(scripted.training.view) == asdict(manual.training.view)
    assert scripted.training.view.resource_spent == 5
