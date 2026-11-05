"""Gameplay entry points that connect the socket board, scheduler and durable character."""

from scriptfall.application import Application
from scriptfall.game.commands import CastSkill, EnterDungeon, Move, PlaceGem, SetGemAutocast
from scriptfall.game.combat.damage import DamageEvent
from scriptfall.game.simulation import Simulation
from scriptfall.game.skills import DamageType


def test_native_gems_yield_to_an_explicit_cast_and_script_control_but_fire_while_moving():
    game = Simulation('mage', seed=31)
    for enemy, offset in zip(game.enemies, (40, 70, 100)):
        enemy.x, enemy.y = game.player.x + offset, game.player.y
    game.commands.submit(SetGemAutocast(True))
    game.flush_management()
    game.script_controls_combat = True
    for _ in range(6):
        game.tick()
    assert game.events.count('skill_cast') == 0

    game.script_controls_combat = False
    for _ in range(5):
        game.tick()
    explicit_target = game.enemies[-1].id
    game.commands.submit(CastSkill('fireball', target_id=explicit_target))
    game.tick()
    casts = [event for event in game.events.views() if event.type == 'skill_cast']
    assert len(casts) == 1 and casts[0].target_id == explicit_target

    # Once Fireball recovers, movement alone still allows the board to fire.
    for _ in range(60):
        game.commands.submit(Move(0, .1))
        game.tick()
    assert game.events.count('skill_cast') > 1


def test_failed_layout_save_preserves_board_effects_and_existing_cooldowns(tmp_path):
    app = Application.open(tmp_path/'character.sqlite', new=True, class_id='mage', log=lambda _: None)
    try:
        game = app.simulation
        original = game.skills.board
        game.skills.cooldowns['fireball'] = .4
        persist = game.skills.persist
        game.skills.persist = lambda: False
        game.commands.submit(PlaceGem('wide_link', 1, 1))
        game.flush_management()
        assert game.skills.board == original and game.skills.cooldowns['fireball'] == .4
        assert game.events.count('gem_board_rejected') == 1
        assert app.repository.load().gem_board == original

        game.skills.persist = persist
        game.commands.submit(PlaceGem('wide_link', 1, 1))
        game.flush_management()
        assert game.skills.board.links('fireball') == ('wide_link',)
        assert app.repository.load().gem_board == game.skills.board
        assert game.skills.cooldowns['fireball'] == .4
    finally:
        app.close()


def test_dungeon_kill_awards_gems_once_and_keeps_independent_character_inventory(tmp_path):
    path = tmp_path/'saves.db'
    app = Application.open(path, new=True, class_id='mage', seed=47, log=lambda _: None)
    try:
        game = app.simulation
        game.commands.submit(EnterDungeon(seed=123))
        app.tick()
        enemy = game.enemies[0]
        enemy.hp = 0
        damage = DamageEvent(game.player.id, enemy.id, DamageType.PHYSICAL, 10000, False)
        game._record_damage(damage)
        earned = game.skills.board
        assert earned.ash > 0
        game._record_damage(damage)
        assert game.skills.board == earned
    finally:
        app.close()
    resumed = Application.open(path, log=lambda _: None)
    try:
        assert resumed.simulation.skills.board == earned
    finally:
        resumed.close()
    other = Application.open(path, new=True, class_id='ranger', log=lambda _: None)
    try:
        assert other.simulation.skills.board.ash == 0
    finally:
        other.close()
