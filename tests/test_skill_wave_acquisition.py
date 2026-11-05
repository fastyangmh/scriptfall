"""A new class stone can enter an existing build through loot before paid mastery."""
import pytest

from scriptfall.application import Application
from scriptfall.game.classes import CLASSES
from scriptfall.game.progression import XP_TABLE
from scriptfall.game.skills import EXPANSION_ACTIVES
from scriptfall.scripting.api import PlayerAPI


@pytest.mark.parametrize('class_id,skill_id', EXPANSION_ACTIVES.items())
def test_found_skill_survives_save_without_mastery_or_a_shortcut(tmp_path, class_id, skill_id):
    path = tmp_path / 'character.db'
    app = Application.open(path, class_id=class_id, new=True, log=lambda _: None)
    try:
        game = app.simulation
        player = PlayerAPI(game.snapshot, game.commands.submit)
        game.grant_xp(sum(XP_TABLE[:8]), 'test')
        assert game.progression.level == 9
        player.learn_skill(skill_id)
        game.flush_management()
        assert player.skill_rank(skill_id) == 0
        assert skill_id not in player.gem_board().available(game.skills.ranks)
        assert {view.id for view in player.available_skills()}.intersection(EXPANSION_ACTIVES.values()) == {skill_id}

        game.grant_xp(XP_TABLE[8], 'test')
        assert game.progression.level == 10
        assert player.skill_rank(skill_id) == 0
        starting = game.skills.board
        for seed in range(512):
            dropped = starting.reward(seed, elite=True, learned=game.skills.ranks, level=game.progression.level)
            if skill_id in dict(dropped.stock):
                break
        else:
            pytest.fail(f'{skill_id} missing from the level-10 elite gem pool')
        assert skill_id not in dict(starting.reward(seed, elite=True, learned=game.skills.ranks, level=9).stock)
        game.skills.set_board(dropped)
        points = game.skills.skill_points
        player.remove_gem(CLASSES[class_id].skills[0])
        game.flush_management()
        player.place_gem(skill_id, 0, 0)
        game.flush_management()
        player.bind_gem(None, 0)
        game.flush_management()
        board = player.gem_board()
        assert skill_id in board.placed_skills and skill_id not in board.bindings
        assert player.skill_rank(skill_id) == 0 and game.skills.skill_points == points
        assert app.save()
    finally:
        app.database.close()

    restored = Application.open(path, log=lambda _: None)
    try:
        game = restored.simulation
        player = PlayerAPI(game.snapshot, game.commands.submit)
        assert player.gem_board() == board
        assert skill_id in {view.id for view in player.equipped_skills()}
        assert player.skill_rank(skill_id) == 0
        player.learn_skill(skill_id)
        game.flush_management()
        assert player.skill_rank(skill_id) == 1 and game.skills.skill_points == points - 1
        assert player.gem_board().layout == board.layout
    finally:
        restored.database.close()
