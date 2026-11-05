"""A socket, not a shortcut or paid rank, authorizes a gem's combat effect."""
from dataclasses import replace

import pytest

from scriptfall.game.classes import CLASSES
from scriptfall.game.commands import CastSkill
from scriptfall.game.gem_autocast import auto_cast_command
from scriptfall.game.progression import Progression
from scriptfall.game.simulation import Simulation


def arena(class_id):
    game = Simulation(class_id, seed=12, progression=Progression(level=20))
    for index, enemy in enumerate(game.enemies):
        enemy.x = game.player.x + 10 + index * 15
        enemy.y = game.player.y
    return game


@pytest.mark.parametrize('class_id', CLASSES)
def test_first_automatic_cast_matches_an_explicit_cast_for_every_class(class_id):
    automatic, manual = arena(class_id), arena(class_id)
    automatic.skills.set_board(replace(automatic.skills.board, auto_cast=True))
    rng = automatic.rng.getstate()
    command = auto_cast_command(automatic)
    assert command is not None and command.skill_id == automatic.skills.equipped_ids[0]
    assert automatic.rng.getstate() == rng and not automatic.skills.cooldowns
    # Same target and action through both normal simulation entry points.
    automatic._cast(command, report_failure=False)
    manual._command(command)
    assert automatic.skills.action_sequence == manual.skills.action_sequence == 1
    assert automatic.skills.cooldowns == manual.skills.cooldowns
    assert automatic.player.stats.resource == manual.player.stats.resource
    assert [e.hp for e in automatic.enemies] == [e.hp for e in manual.enemies]
    assert automatic.rng.getstate() == manual.rng.getstate()


def test_unspecialized_found_skill_and_passive_work_beyond_four_shortcuts():
    game = arena('mage')
    book = game.skills
    initial_points = book.skill_points
    bindings = book.board.bindings
    stock = dict(book.board.stock, ice_lance=1, arcane_flow=1)
    board = replace(book.board, stock=tuple(stock.items()))
    board = board.place('ice_lance', 1, 2, learned=book.ranks)
    board = board.place('arcane_flow', 2, 4, learned=book.ranks)
    book.set_board(board)
    game.sync_effect_stats()

    assert len(book.equipped_ids) == 6 and book.board.bindings == bindings
    view = next(s for s in game.snapshot().skills if s.id == 'ice_lance')
    assert view.equipped and not view.learned and view.slot is None
    assert book.passive_modifiers() == book.definition('arcane_flow').passive_modifiers
    assert book.skill_points == initial_points

    game._command(CastSkill('ice_lance', target_id=game.enemies[0].id))
    assert book.action_sequence == 1 and book.cooldowns['ice_lance'] > 0
    book.set_board(board.remove('ice_lance'))
    game._command(CastSkill('ice_lance', target_id=game.enemies[0].id))
    assert book.action_sequence == 1


def test_linked_area_and_haste_change_victims_and_actual_recovery():
    plain, linked = arena('mage'), arena('mage')
    b = linked.skills.board.place('wide_link', 1, 1, learned=linked.skills.ranks)
    b = b.place('swift_link', 0, 2, learned=linked.skills.ranks)
    linked.skills.set_board(b)
    assert set(b.links('fireball')) == {'wide_link', 'swift_link'}

    for game in (plain, linked):
        game._command(CastSkill('fireball', target_id=game.enemies[0].id))

    assert len(plain.damage_events) == 1 and len(linked.damage_events) == 2
    assert linked.damage_events[0].amount < plain.damage_events[0].amount
    assert linked.skills.cooldowns['fireball'] == pytest.approx(.8 * plain.skills.cooldowns['fireball'])
    assert linked.player.stats.resource == plain.player.stats.resource


def test_fork_hits_one_distinct_visible_target_and_commits_once(monkeypatch):
    game = arena('ranger')
    book = game.skills
    b = replace(book.board, stock=(('fork_link', 1),))
    book.set_board(b.place('fork_link', 0, 1, learned=book.ranks))
    primary, hidden, visible = game.enemies[:3]
    monkeypatch.setattr(game, '_can_observe', lambda p: p != (hidden.x, hidden.y))

    game._command(CastSkill('basic_shot', target_id=primary.id))

    assert [hit.target_id for hit in game.damage_events] == [primary.id, visible.id]
    assert book.action_sequence == 1 and game.events.count('skill_cast') == 1
    assert hidden.hp == hidden.max_hp


def test_autocast_skips_empty_area_without_spending_and_resumes_in_range():
    game = arena('mage')
    board = game.skills.board
    for s in board.placed_skills:
        if s != 'frost_nova':
            board = board.remove(s)
    game.skills.set_board(replace(board, auto_cast=True))
    for enemy in game.enemies:
        enemy.x = game.player.x + 150
    before = game.player.stats.resource
    assert auto_cast_command(game) is None
    assert not game.skills.cooldowns and game.player.stats.resource == before
    game.enemies[0].x = game.player.x + 1
    assert auto_cast_command(game) == CastSkill('frost_nova')
