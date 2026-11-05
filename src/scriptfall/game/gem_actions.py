"""Validated skill-board edits and earned dungeon gem drops."""
from dataclasses import replace

from scriptfall.game.commands import BindGem, PlaceGem, RemoveGem, RerollGem, SelectGemShape, SetGemAutocast


def preview_placement(board, gem_id, x, y, rotation=0, *, learned, level):
    """Return the prospective board using the same rules as the game command."""
    from scriptfall.game.skills import SKILLS
    skill = SKILLS.get(gem_id)
    if skill is not None and level < skill.unlock_level:
        raise ValueError(f'{skill.name} requires level {skill.unlock_level}')
    return board.place(gem_id, x, y, rotation, learned=learned)


def edit_board(game, command):
    book = game.skills
    board = book.board
    if game.player.hp <= 0:
        raise ValueError('Gem changes require a living character')
    if isinstance(command, SetGemAutocast):
        return replace(board, auto_cast=command.enabled)
    if game.world.kind != 'town':
        raise ValueError('Arrange and craft skill gems in town')
    if isinstance(command, PlaceGem):
        return preview_placement(board, command.gem_id, command.x, command.y, command.rotation,
                                 learned=book.ranks, level=book.level)
    if isinstance(command, RemoveGem):
        return board.remove(command.gem_id)
    if isinstance(command, BindGem):
        return board.bind(command.gem_id, command.slot)
    if isinstance(command, SelectGemShape):
        return board.select_shape(command.gem_id, command.variant, learned=book.ranks)
    if isinstance(command, RerollGem):
        return board.reroll(command.gem_id, learned=book.ranks)
    raise TypeError('Unknown gem command')


def award_dungeon_gems(game, target):
    """Use an independent seed; clearing a duplicate death never rolls another gem."""
    book = game.skills
    old = book.board
    seed = f'gem-drop:{game.seed}:{game.world.run}:{target.id}'
    new = old.reward(seed, elite=bool(target.elite), boss=target.is_boss, learned=book.ranks, level=game.progression.level)
    if new == old:
        return
    book.set_board(new)
    previous = dict(old.stock)
    drops = [gem_id for gem_id, count in new.stock if count > previous.get(gem_id, 0)]
    if drops:
        game.logs.append('[Gems] Found ' + ', '.join(drops))
    if new.ash > old.ash and (target.elite or target.is_boss):
        game.logs.append(f'[Gems] +{new.ash-old.ash} ash ({new.ash} total)')


def apply_build_change(game, command):
    """Persist one candidate edit, or restore the entire previously playable build."""
    from scriptfall.game.commands import GEM_COMMAND_TYPES

    book, stats = game.skills, game.player.stats
    board_edit = isinstance(command, GEM_COMMAND_TYPES)
    requires_stats = not isinstance(command, (BindGem, SetGemAutocast))
    old_ranks, old_board, old_points = book.ranks.copy(), book.board, book.skill_points
    old_stats = stats.effect_modifiers, stats.derived, stats.health, stats.resource
    try:
        if board_edit:
            book.set_board(edit_board(game, command))
        else:
            book.execute(command, in_town=game.world.kind == 'town' and game.player.hp > 0)
        if requires_stats:
            game.sync_effect_stats()
        if not book.persist():
            raise ValueError('Build save failed')
    except Exception as error:
        book.ranks, book.skill_points = old_ranks, old_points
        book.restore_board(old_board)
        stats.effect_modifiers, stats.derived, stats.health, stats.resource = old_stats
        game.logs.append(f'[Build] rejected: {error}')
        game.emit('gem_board_rejected' if board_edit else 'build_rejected', 0, message=str(error))
        return

    if requires_stats:
        if game.class_definition.id in ('knight', 'barbarian', 'assassin'):
            if game.class_definition.id == 'assassin':
                book.mechanics.cancel_mark('successful skill build change')
            game.reconcile_knight()
        else:
            game.reset_mechanics()
        game.minions.reconcile(game)
    action = type(command).__name__
    if board_edit:
        game.emit('gem_board_changed', 0, action=action, gem_id=getattr(command, 'gem_id', None))
    else:
        game.emit('build_changed', 0, action=action)
    game.logs.append('[Build] ' + action)
