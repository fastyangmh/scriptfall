"""Exercise wave gems through queued combat on simulation time."""
from dataclasses import replace

import pytest

from scriptfall.game.combat.effects import StatusEffect
from scriptfall.game.commands import CastSkill
from scriptfall.game.models import Entity
from scriptfall.game.progression import Progression
from scriptfall.game.simulation import Simulation
from scriptfall.game.stats import CharacterStats, Stats


def arena(class_id, skill, distances, support=None):
    game = Simulation(class_id, seed=63, progression=Progression(level=10))
    game.player.x, game.player.y = 100, 100
    game.enemies = [Entity(i, f'Target {i}', 100+dx, 100, CharacterStats(Stats(max_health=2000, movement_speed=0)),
                           reach=0) for i, dx in enumerate(distances, start=1)]
    book = game.skills
    stock = {**dict(book.board.stock), skill: 1}
    if support:
        stock[support] = 1
    board = replace(book.board, placements=(), bindings=(None,)*4, stock=tuple(stock.items()))
    board = board.place(skill, 0, 0, learned=book.ranks)
    if support:
        next_row = 1 + max(y for _, y in board.shape(skill))
        board = board.place(support, 0, next_row, learned=book.ranks)
    book.set_board(board)
    return game


def cast(game, skill, **aim):
    game.commands.submit(CastSkill(skill, **aim))
    game.tick()


def hit_ids(game):
    return [hit.target_id for hit in game.damage_events if hit.source_id == game.player.id]


def test_cinder_reach_chains_in_melee_and_burns_each_surviving_recipient():
    game = arena('warrior', 'cinder_reach', (18, 48, 78, 109))
    initial_resource = game.player.stats.resource
    cast(game, 'cinder_reach', target_id=1)
    assert hit_ids(game) == [1, 2, 3]
    assert game.skills.action_sequence == 1 and game.events.count('skill_cast') == 1
    assert game.player.stats.resource == pytest.approx(initial_resource-20)
    for foe in game.enemies[:3]:
        burn, = foe.effects
        assert burn.id == 'burn' and burn.source == game.player.id and burn.remaining == 2
    assert game.enemies[3].hp == game.enemies[3].max_hp and not game.enemies[3].effects

    for _ in range(10):
        game.tick(.1)
    assert hit_ids(game) == [1, 2, 3, 1, 2, 3]
    assert all(not hit.critical and hit.amount == pytest.approx(.18*game.player.damage)
               for hit in list(game.damage_events)[3:])


def test_shatterline_chain_plus_fork_select_three_different_targets_and_check_each_slow():
    distances = (25, 50, 95, 135)
    plain = arena('ranger', 'shatterline_arrow', distances)
    control = arena('ranger', 'shatterline_arrow', distances, support='fork_link')
    slowed = arena('ranger', 'shatterline_arrow', distances, support='fork_link')
    slowed.enemies[1].effects.append(StatusEffect('frost_slow', 2, 0, 2, .6))
    for game in (plain, control, slowed):
        cast(game, 'shatterline_arrow', target_id=1)
        assert game.skills.action_sequence == 1 and game.events.count('skill_cast') == 1
        assert game.player.stats.resource == pytest.approx(game.player.stats.derived.max_resource-17)
    assert hit_ids(plain) == [1, 2]
    assert hit_ids(slowed) == hit_ids(control) == [1, 2, 3]
    for base, modified in zip(control.damage_events, slowed.damage_events):
        assert modified.amount == pytest.approx(base.amount*(1.55 if base.target_id == 2 else 1))
    assert not slowed.enemies[0].effects and not slowed.enemies[2].effects


def test_gall_bloom_arms_then_bursts_once_and_poison_ticks_across_the_expanded_radius():
    # First enemy stands on the trap; the second is 54 units from its center
    # (outside 44, inside 44*1.4). A third target lies beyond even Spread.
    plain = arena('rogue', 'gall_bloom', (20, 74, 98))
    linked = arena('rogue', 'gall_bloom', (20, 74, 98), support='wide_link')
    for game in (plain, linked):
        cast(game, 'gall_bloom', position=(120, 100))
        assert not hit_ids(game) and game.events.count('trap_placed') == 1
        for _ in range(4):
            game.tick(.1)
        assert not hit_ids(game) and len(game.skills.mechanics.traps) == 1
        game.tick(.1)
        assert not game.skills.mechanics.traps and game.events.count('trap_triggered') == 1
    assert hit_ids(plain) == [1] and hit_ids(linked) == [1, 2]
    assert linked.damage_events[0].amount == pytest.approx(plain.damage_events[0].amount*.85)
    for game, expected in ((plain, [1]), (linked, [1, 2])):
        for foe in game.enemies:
            if foe.id in expected:
                poison, = foe.effects
                assert poison.id == 'poison' and poison.source == game.player.id and poison.remaining == 4
            else:
                assert not foe.effects and foe.hp == foe.max_hp
        for _ in range(10):
            game.tick(.1)
        assert hit_ids(game) == expected + expected
        assert all(not event.critical and event.amount == pytest.approx(.32*game.player.damage)
                   for event in list(game.damage_events)[len(expected):])
        assert game.events.count('trap_triggered') == 1


def test_thunder_relay_needs_flow_and_spends_once_for_the_whole_chain():
    game = arena('martial_artist', 'thunder_relay', (18, 51, 84, 117))
    rng, resource = game.rng.getstate(), game.player.stats.resource
    cast(game, 'thunder_relay', target_id=1)
    assert game.events.count('skill_rejected') == 1 and game.skills.action_sequence == 0
    assert game.rng.getstate() == rng and game.player.stats.resource == resource
    assert not game.skills.cooldowns and not hit_ids(game)

    # Build Flow with an actual Jab before casting again.
    game.skills.set_board(game.skills.board.place('jab',0,1,learned=game.skills.ranks))
    cast(game, 'jab',target_id=1)
    assert game.skills.mechanics.flow == 1
    resource = game.player.stats.resource
    cast(game, 'thunder_relay',target_id=1)
    assert game.skills.mechanics.flow == 0 and game.skills.action_sequence == 2
    assert game.player.stats.resource == pytest.approx(resource-18)
    assert game.events.count('skill_cast') == 2 and hit_ids(game) == [1, 1, 2, 3]
    for hit in list(game.damage_events)[1:]:
        critical = game.player.stats.derived.critical_damage if hit.critical else 1
        assert hit.amount == pytest.approx(game.player.damage*.80*1.35*critical)
