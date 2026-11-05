"""Reusable setup and drivers for sets tests."""
from random import Random
from scriptfall.game.commands import (CastSkill)
from scriptfall.game.combat.actions import cast_skill
from scriptfall.game.items.sets import EQUIPMENT_SETS, generate_set_piece
from scriptfall.game.items.views import item_view
from scriptfall.game.simulation import Simulation
from scriptfall.game.progression import Progression
from scriptfall.game.models import Entity
from scriptfall.game.stats import CharacterStats, Stats
from scriptfall.scripting.api import PlayerAPI
from scriptfall.ui.input import equip_selected


def execute(game, command):
    game.commands.submit(command)
    game.tick()


def wear(game, set_id, count=4, manual=False):
    items = []
    for index, piece in enumerate(EQUIPMENT_SETS[set_id].pieces[:count]):
        item = generate_set_piece(set_id, piece.id, 20, Random(100 + index))
        game.items.inventory.add(item)
        if manual:
            execute(game, equip_selected(item_view(item)))
        else:
            PlayerAPI(game.snapshot, game.commands.submit).equip(item.id)
            game.tick()
        items.append(item)
    return items


def arena(class_id, set_id=None):
    game = Simulation(class_id, start='town', progression=Progression(20, 0))
    game.player.x, game.player.y = 120, 168
    game.enemies = [Entity(1, 'Target', 132, 168,
        CharacterStats(Stats(max_health=100000, attack_power=0, movement_speed=0)))]
    if set_id:
        wear(game, set_id)
    game.enemies[:] = [e for e in game.enemies if e.id == 1]
    game.player.stats.resource = 0
    return game


def socket_skills(game, *skill_ids):
    book = game.skills
    board = book.board
    for skill_id in board.placed_skills:
        board = board.remove(skill_id)
    for index, skill_id in enumerate(skill_ids):
        board = board.legacy_equip(skill_id, index, learned=book.ranks)
    book.set_board(board)


def cast(game, skill_id, *, direction=None):
    if skill_id not in game.skills.ranks:
        game.skills.ranks[skill_id] = 1
    socket_skills(game, skill_id)
    game.skills.cooldowns[skill_id] = 0
    from scriptfall.game.skills import Targeting
    if direction:
        command = CastSkill(skill_id, direction=direction)
    elif game.skills.definition(skill_id).targeting in (Targeting.AROUND_PLAYER, Targeting.SELF):
        command = CastSkill(skill_id)
    else:
        command = CastSkill(skill_id, target_id=1)
    return cast_skill(command, game.player, game.enemies, game.skills, game.rng, sets=game.sets)
