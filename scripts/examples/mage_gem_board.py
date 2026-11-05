"""Fit a stored Spread support next to Fireball in town, then cast by stable skill ID.

Pause this policy to hand combat back to the board when Auto-cast is enabled.
"""
from scriptfall import player, world

_seen_board = None
_candidates = iter(())


def fit_wide_link(board):
    global _candidates, _seen_board
    if 'fireball' not in board.placed_skills or dict(board.stock).get('wide_link', 0) < 1:
        return
    if any(gem.gem_id == 'wide_link' for gem in board.placements):
        return  # Leave the player's existing support placement alone.
    if board != _seen_board:
        _seen_board = board
        _candidates = ((x, y, rotation) for y in range(5) for x in range(5)
                       for rotation in range(4))
    # Try a few layouts per callback. Previews use the same rules as placement.
    for _ in range(4):
        candidate = next(_candidates, None)
        if candidate is None:
            return
        try:
            proposed = player.preview_gem('wide_link', *candidate)
        except ValueError:
            continue
        if 'wide_link' in proposed.links('fireball'):
            player.place_gem('wide_link', *candidate)
            return


def update():
    board = player.gem_board()
    if world.in_town():
        fit_wide_link(board)
        return
    enemy = world.nearest_enemy()
    if enemy is None:
        return
    if 'fireball' in board.placed_skills and player.skill_ready('fireball'):
        fireball = next(skill for skill in player.equipped_skills() if skill.id == 'fireball')
        if world.distance(player.position, enemy) <= fireball.definition.range:
            player.cast('fireball', enemy)
            return
    player.attack(enemy)
