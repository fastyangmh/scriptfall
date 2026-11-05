"""The Python facade uses immutable observations and the same board commands as the desktop."""
from dataclasses import FrozenInstanceError, replace
from pathlib import Path

import pytest
import scriptfall
from scriptfall.game.progression import Progression
from scriptfall.game.simulation import Simulation
from scriptfall.scripting.api import PlayerAPI
from scriptfall.scripting.runtime import ScriptRuntime


def test_board_preview_and_tick_validated_placement_removal():
    game = Simulation('mage', start='town')
    player = PlayerAPI(game.snapshot, game.commands.submit)
    before = player.gem_board()
    with pytest.raises(FrozenInstanceError):
        before.auto_cast = True
    with pytest.raises(ValueError):
        player.preview_gem('wide_link', 0, 0)  # Occupied by Fireball.
    with pytest.raises(ValueError, match='requires level'):
        player.preview_gem('chain_lightning', 3, 3)  # A locked starter cannot be moved yet.
    proposal = player.preview_gem('wide_link', 1, 1)
    assert proposal.links('fireball') == ('wide_link',)
    assert player.gem_board() == before and not game.commands.pending()

    player.place_gem('wide_link', 1, 1)
    assert player.gem_board() == before
    game.tick()
    assert player.gem_board() == proposal
    linked = next(s for s in player.skills() if s.id == 'fireball')
    player.remove_gem('wide_link')
    game.tick()
    base = next(s for s in player.skills() if s.id == 'fireball')
    assert player.gem_board() == before
    assert linked.definition.area_of_effect == pytest.approx(base.definition.area_of_effect * 1.4)


def test_physical_skill_can_cast_without_paid_rank_or_shortcut():
    game = Simulation('mage', start='town', progression=Progression(20))
    book = game.skills
    book.set_board(replace(book.board, stock=(*book.board.stock, ('flame_wave', 1))))
    player = PlayerAPI(game.snapshot, game.commands.submit)
    assert player.skill_rank('flame_wave') == 0
    assert player.cooldown('flame_wave') == 0

    player.remove_gem('fireball')
    game.tick()
    player.place_gem('flame_wave', 0, 0)
    game.tick()
    player.bind_gem(None, 0)
    game.tick()
    assert 'flame_wave' not in player.skill_slots()
    assert 'flame_wave' in {skill.id for skill in player.equipped_skills()}
    assert player.skill_ready('flame_wave')
    assert player.skill_rank('flame_wave') == 0

    player.cast('flame_wave', direction=(1, 0))
    game.tick()
    assert player.cooldown('flame_wave') > 0
    player.set_gem_autocast(False)
    game.tick()
    assert player.gem_board().auto_cast is False


def test_example_links_an_owned_support_and_preserves_existing_layout():
    game = Simulation('mage', start='town')
    scriptfall.bind(game)
    before = game.skills.board
    runtime = ScriptRuntime(Path('scripts/examples/mage_gem_board.py'), game.logs.append)
    for _ in range(45):
        runtime.update()
        assert not runtime.last_error
        game.tick()
        if 'wide_link' in game.skills.board.links('fireball'):
            break
    assert 'wide_link' in game.skills.board.links('fireball')
    assert set(before.placements).issubset(game.skills.board.placements)
    assert game.skills.board.bindings == before.bindings


def test_script_can_select_each_owned_shape_after_reforging():
    game = Simulation('mage', start='town')
    book = game.skills
    stock = dict(book.board.stock)
    stock['wide_link'] = 4
    book.set_board(replace(book.board, ash=1_000, stock=tuple(stock.items())))
    player = PlayerAPI(game.snapshot, game.commands.submit)

    assert player.gem_shapes('wide_link') == ('base',)
    player.reroll_gem('wide_link')
    game.tick()
    shapes = player.gem_shapes('wide_link')
    reforged = next(shape for shape in shapes if shape != 'base')
    assert 'base' in shapes and player.gem_board().ash == 0

    for shape in ('base', reforged):
        player.select_gem_shape('wide_link', shape)
        game.tick()
        assert dict(player.gem_board().variants).get('wide_link', 'base') == shape
        assert player.gem_shapes('wide_link') == shapes
