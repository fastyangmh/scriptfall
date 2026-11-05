"""Ground rings and summon pulses through normal player input and board combat."""
from math import dist
from random import Random
from unittest.mock import patch

import pytest

from scriptfall.game.commands import CastSkill
from scriptfall.game.dungeon.maps import Tile, TileMap
from scriptfall.game.dungeon.world import WorldObject
from scriptfall.game.gem_autocast import auto_cast_command
from scriptfall.game.gems import GemBoard
from scriptfall.game.progression import Progression
from scriptfall.game.simulation import Simulation
from scriptfall.game.skills import DamageType
from scriptfall.ui.input import ManualCombat
from tests.support.summoner import summon


def arena(class_id, skill, *companions):
    game = Simulation(class_id, seed=19, progression=Progression(20))
    game.skills.ranks[skill] = 1
    game.skills.skill_points -= 1
    slots = (skill, *companions) + (None,) * (3 - len(companions))
    game.skills.set_board(GemBoard.from_legacy(class_id, slots, auto_cast=True))
    return game


def cast_fact(game):
    return next(e for e in reversed(game.events.views()) if e.type == 'skill_cast').data


def cost_state(game):
    return (game.player.stats.resource, tuple(game.skills.cooldowns.items()), game.skills.action_sequence,
            game.rng.getstate(), tuple(e.hp for e in game.enemies), tuple(game.damage_events))


def test_concord_hits_each_visible_enemy_of_its_two_summons_once_as_one_hero_action():
    game = arena('summoner', 'lantern_concord', 'summon_guard')
    guard_a = summon(game)
    game.skills.cooldowns.clear()
    game.player.stats.resource = game.player.stats.derived.max_resource
    guard_b = summon(game)
    guard_a.actor.x, guard_a.actor.y = 190, 100
    guard_b.actor.x, guard_b.actor.y = 208, 100
    both, second, distant = game.enemies
    both.x, both.y = 199, 100
    second.x, second.y = 240, 100
    # An enemy next to the hero is outside either summon pulse.
    distant.x, distant.y = game.player.x + 1, game.player.y
    game.player.stats.resource = game.player.stats.derived.max_resource
    # Seed 31's first real roll is below the summoner's base critical chance.
    game.rng = Random(31)
    before = cost_state(game)
    command = auto_cast_command(game)
    assert command == CastSkill('lantern_concord') and cost_state(game) == before
    with patch.object(game.powers, 'after_cast', wraps=game.powers.after_cast) as proc:
        game._command(command)

    assert len(game.minions.owned) == 2 and game.minions.owned == [guard_a, guard_b]
    assert game.skills.action_sequence == before[2] + 1
    assert game.player.stats.resource == before[0] - game.skills.definition('lantern_concord').resource_cost
    assert game.skills.cooldowns['lantern_concord'] > 0
    assert [(e.source_id, e.target_id, e.damage_type) for e in game.damage_events] == [
        (game.player.id, victim.id, DamageType.LIGHTNING) for victim in (both, second)]
    assert game.damage_events[0].critical
    assert proc.call_count == 1 and proc.call_args.args[2] is game.player
    assert tuple(proc.call_args.args[3]) == (both, second)
    assert distant.hp == distant.max_hp
    fact = cast_fact(game)
    assert (fact['area_centers'], fact['area_radius'], fact['inner_radius']) == (((190, 100), (208, 100)), 34, 0)


@pytest.mark.parametrize('invalid', ['absent', 'dead', 'foreign_owner', 'foreign_character',
                                     'old_map', 'unsocketed_origin', 'empty', 'hidden_target'])
def test_concord_rejects_without_spending_or_rolling_for_ineligible_summons_or_victims(invalid, monkeypatch):
    game = arena('summoner', 'lantern_concord', 'summon_guard')
    minion = summon(game)
    victim = game.enemies[0]
    victim.x, victim.y = minion.actor.x, minion.actor.y
    game.enemies = [victim]
    if invalid == 'absent':
        game.minions.owned.clear()
    elif invalid == 'dead':
        minion.actor.hp = 0
    elif invalid == 'foreign_owner':
        minion.owner = victim
    elif invalid == 'foreign_character':
        minion.owner_id = 'another-save'
    elif invalid == 'old_map':
        minion.lifetime = (None, 'town', -1)
    elif invalid == 'unsocketed_origin':
        game.skills.set_board(game.skills.board.remove('summon_guard'))
    elif invalid == 'empty':
        victim.x += 35
    else:
        monkeypatch.setattr(game, '_can_observe', lambda _point: False)
    before = cost_state(game)
    assert auto_cast_command(game) is None
    game._command(CastSkill('lantern_concord'))
    assert game.events.views()[-1].type == 'skill_rejected' and cost_state(game) == before


def test_concord_can_hit_visible_enemy_from_unseen_summon_without_disclosing_center(monkeypatch):
    game = arena('summoner', 'lantern_concord', 'summon_guard')
    minion = summon(game)
    minion.actor.x, minion.actor.y = 100, 100
    visible, hidden, distant = game.enemies
    visible.x, visible.y = 101, 100
    hidden.x, hidden.y = 103, 100
    distant.x, distant.y = 150, 100
    monkeypatch.setattr(game, '_can_observe', lambda p: p not in ((100, 100), (103, 100)))
    game._command(CastSkill('lantern_concord'))
    assert [e.target_id for e in game.damage_events] == [visible.id]
    assert cast_fact(game)['area_centers'] == ()
    assert hidden.hp == hidden.max_hp


def test_ring_keyboard_and_auto_find_legal_center_for_an_isolated_enemy_beyond_cast_range():
    game = arena('knight', 'vesper_ring')
    game.enemies = [game.enemies[0]]
    target = game.enemies[0]
    target.x, target.y = game.player.x + 100, game.player.y
    skill = game.skills.definition('vesper_ring')
    before = cost_state(game)
    command = auto_cast_command(game)
    assert command == ManualCombat(selected_id=target.id).skill(game.snapshot(), 0)
    assert command is not None and command.position != (target.x, target.y)
    assert skill.area_of_effect * skill.inner_radius_ratio <= dist((target.x, target.y), command.position) <= skill.area_of_effect
    assert dist((game.player.x, game.player.y), command.position) <= skill.range
    assert cost_state(game) == before
    game._command(command)
    assert [e.target_id for e in game.damage_events] == [target.id]
    fact = cast_fact(game)
    assert (fact['area_centers'], fact['area_radius'], fact['inner_radius']) == ((command.position,), 32, 16)


def test_ring_ground_aim_needs_a_discovered_visible_floor_and_a_victim_outside_the_hole():
    game = arena('knight', 'vesper_ring')
    terrain = TileMap(16, 12, 16, ((Tile.FLOOR,) * 16,) * 12)
    game.world.terrain = terrain
    game.player.x, game.player.y = terrain.center((3, 5))
    game.enemies = [game.enemies[0]]
    target = game.enemies[0]
    target.x, target.y = terrain.center((7, 5))
    game.world.discovered = {(3, 5), (7, 5)}
    before = cost_state(game)
    assert auto_cast_command(game) is None
    assert ManualCombat(selected_id=target.id).skill(game.snapshot(), 0) is None
    for point in ((target.x, target.y), terrain.center((5, 5))):
        game._command(CastSkill('vesper_ring', position=point))
        assert game.events.views()[-1].type == 'skill_rejected' and cost_state(game) == before
    game.world.discovered.add((5, 5))
    game.world.revision += 1
    door = WorldObject('test-door', 'door', 'Test door', (5, 5), 'closed')
    game.world.objects[door.id] = door
    assert auto_cast_command(game) is None
    door.state = 'open'
    command = auto_cast_command(game)
    assert command and terrain.cell(*command.position) == (5, 5)
    game._command(command)
    assert [e.target_id for e in game.damage_events] == [target.id]


def test_ring_auto_aim_can_use_off_axis_floor_center_in_a_narrow_opening():
    game = arena('knight', 'vesper_ring')
    terrain = TileMap(32, 24, 8, ((Tile.FLOOR,) * 32,) * 24)
    game.world.terrain = terrain
    game.player.x, game.player.y = 56, 88
    game.enemies = [game.enemies[0]]
    target = game.enemies[0]
    target.x, target.y = 120, 88
    opening = (11, 9)
    game.world.discovered = {terrain.cell(56, 88), terrain.cell(120, 88), opening}
    command = auto_cast_command(game)
    assert command == CastSkill('vesper_ring', position=terrain.center(opening))
    game._command(command)
    assert [hit.target_id for hit in game.damage_events] == [target.id]
