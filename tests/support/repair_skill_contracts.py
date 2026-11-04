"""Reusable setup and drivers for repair skill contracts tests."""
from scriptfall.game.commands import EquipSkill, LearnSkill, UpgradeSkill


def learn(game, skill, rank, slot):
    commands = [] if skill in game.skills.ranks else [LearnSkill(skill)]
    commands += [UpgradeSkill(skill)] * (rank - game.skills.ranks.get(skill, 1))
    commands.append(EquipSkill(skill, slot))
    for command in commands:
        game.commands.submit(command)
    game.flush_management()
    game.skills.validate_build()
    assert game.skills.ranks[skill] == rank and game.skills.slots[slot] == skill
