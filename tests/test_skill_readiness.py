"""Public readiness agrees with actual discounted casts at resource boundaries."""
from random import Random

import pytest

from scriptfall.game.commands import AllocateTalent, CastSkill, EquipItem, EquipSkill, LearnSkill
from scriptfall.game.items.generation import generate_item
from scriptfall.game.items.models import Rarity
from scriptfall.game.items.sets import EQUIPMENT_SETS, generate_set_piece
from scriptfall.game.models import Entity
from scriptfall.game.progression import Progression
from scriptfall.game.simulation import Simulation
from scriptfall.game.skills import F19_SKILLS
from scriptfall.game.stats import CharacterStats, Stats
from scriptfall.scripting.api import PlayerAPI


def equip_skill(game, skill, slot):
    if skill not in game.skills.ranks:
        game._command(LearnSkill(skill))
    game._command(EquipSkill(skill, slot))
    assert game.skills.slots[slot] == skill


@pytest.mark.parametrize('discount', ['talent', 'legendary', 'conditional_set'])
@pytest.mark.parametrize('extra_passive', [False, True])
def test_readiness_discount_boundary_matches_cast(discount, extra_passive):
    cls = {'talent': 'summoner', 'legendary': 'barbarian', 'conditional_set': 'warrior'}[discount]
    game = Simulation(cls, 73, start='town', progression=Progression(40))
    if extra_passive:
        equip_skill(game, F19_SKILLS[cls][1], 3)
    if discount == 'talent':
        game._command(AllocateTalent('summoner.binder.guard_binding'))
        skill = 'summon_guard'
    elif discount == 'legendary':
        item = generate_item('copper_ring', Rarity.LEGENDARY, 20, Random(9),
                             class_id=cls, power_weights=(('berserk_economy', 1),))
        game.items.inventory.add(item); game._command(EquipItem(item.id, 'ring_1'))
        equip_skill(game, 'berserk', 2)
        game.player.stats.resource = 100
        game._command(CastSkill('berserk'))
        assert any(e.id == 'berserk' for e in game.player.effects)
        skill = 'heavy_swing'
    else:
        for index, piece in enumerate(EQUIPMENT_SETS['ironpromise'].pieces):
            item = generate_set_piece('ironpromise', piece.id, 20, Random(index))
            game.items.inventory.add(item); game._command(EquipItem(item.id))
        equip_skill(game, 'bulwark', 0); equip_skill(game, 'heavy_strike', 1)
        game.player.stats.resource = 100
        game._command(CastSkill('bulwark'))
        assert any(e.id == 'set:ironpromise:4' for e in game.player.effects)
        skill = 'heavy_strike'
    game.enemies = [Entity(1000, 'Boundary target', game.player.x + 16, game.player.y,
                           CharacterStats(Stats(max_health=10000)))]
    api = PlayerAPI(game.snapshot, game.commands.submit)
    view = next(s for s in api.skills() if s.id == skill)
    cost = view.effective_resource_cost
    assert cost is not None and cost < view.resource_cost
    game.player.stats.resource = cost - 1e-6
    assert not api.skill_ready(skill)
    sequence = game.skills.action_sequence
    game._command(CastSkill(skill, target_id=None if cls == 'summoner' else 1000))
    assert game.skills.action_sequence == sequence and not game.skills.cooldowns.get(skill)
    game.player.stats.resource = cost
    before_rng = game.rng.getstate()
    assert api.skill_ready(skill)
    assert game.rng.getstate() == before_rng
    game._command(CastSkill(skill, target_id=None if cls == 'summoner' else 1000))
    assert game.skills.action_sequence == sequence + 1
    assert game.player.stats.resource == pytest.approx(0)
    assert game.skills.cooldowns[skill] > 0
    assert not api.skill_ready(skill)
