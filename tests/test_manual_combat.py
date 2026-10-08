"""Manual intentions retain arrow motion and never acquire script pursuit."""
from dataclasses import asdict, replace
from math import hypot
import pickle
from random import Random

import pytest

from scriptfall.game.commands import (Attack, CastSkill, CommandQueue, Evade,
    FocusMinions, Interact, Move, MoveTo, PickupItem, RegroupMinions, command_batch)
from scriptfall.game.dungeon.maps import Tile, TileMap
from scriptfall.game.items.generation import generate_item
from scriptfall.game.items.models import Rarity
from scriptfall.game.simulation import STEP, Simulation
from scriptfall.game.skills import SKILLS, SkillView
from scriptfall.game.stats import StatModifier
from scriptfall.game.town import NPCS
from scriptfall.scripting.api import PlayerAPI
from scriptfall.ui.input import ManualCombat, click, target_candidates


def arena(class_id='warrior', distance=10):
    game = Simulation(class_id)
    enemy = game.enemies[0]
    enemy.x, enemy.y = game.player.x + distance, game.player.y
    enemy.stats.recalculate((StatModifier('movement_speed', percent=-1),
                             StatModifier('attack_power', percent=-1)))
    game.enemies = [enemy]
    game.player.stats.recalculate((StatModifier('critical_chance', percent=-1),))
    return game, enemy


@pytest.mark.parametrize('attack_first', [False, True])
def test_attack_and_arrow_movement_are_independent_in_both_queue_orders(attack_first):
    game, enemy = arena()
    origin, health = game.snapshot().player.position, enemy.hp
    commands = [Attack(enemy.id, pursue=False), Move(0, -1)]
    if not attack_first:
        commands.reverse()
    for command in commands:
        game.commands.submit(command)
    game.tick()
    assert enemy.hp < health
    assert game.player.x == origin[0]
    assert game.player.y == pytest.approx(origin[1] - game.player.speed * STEP)
    assert game._direction == (0, -1) and game._target is None


def test_manual_attack_has_no_automatic_repeat_or_chase():
    game, enemy = arena(distance=70)
    origin, health = game.snapshot().player.position, enemy.hp
    game.commands.submit(Attack(enemy.id, pursue=False))
    game.tick()
    assert any('target out of range' in log for log in game.logs)
    assert game.snapshot().player.position == origin and enemy.hp == health
    enemy.x = game.player.x + 10
    for _ in range(90):
        game.tick()
    assert enemy.hp == health and game.snapshot().player.position == origin
    game.commands.submit(Attack(enemy.id, pursue=False))
    game.tick()
    health = enemy.hp
    for _ in range(90):
        game.tick()
    assert enemy.hp == health


def test_manual_attack_interrupts_script_destination_without_replacing_arrows():
    game, enemy = arena()
    game.commands.submit(MoveTo(300, 105))
    game.tick()
    origin = game.snapshot().player.position
    game.commands.submit(Attack(enemy.id, pursue=False))
    game.tick()
    assert game.snapshot().player.position == origin
    assert game._destination is None and game._target is None


def test_python_attack_still_pursues_and_navigation_still_walks():
    game, enemy = arena(distance=70)
    api = PlayerAPI(game.snapshot, game.commands.submit)
    origin = game.player.x
    api.attack(enemy.id)
    assert game.commands.pending() == (Attack(enemy.id, pursue=True),)
    game.tick()
    assert game.player.x > origin and game._target == enemy.id
    api.move_to(40, game.player.y)
    origin = game.player.x
    game.tick()
    assert game.player.x < origin


@pytest.mark.parametrize('pursue', [0, 1, 'false', None, [], {}])
def test_attack_transport_rejects_nonboolean_pursuit(pursue):
    queue = CommandQueue()
    with pytest.raises(TypeError, match='pursue'):
        queue.submit(Attack(1, pursue=pursue))
    assert not queue.pending()


def test_attack_intent_survives_batch_and_dataclass_diagnostics():
    queue = CommandQueue()
    command = Attack(1, pursue=False)
    with command_batch():
        queue.submit(command)
        assert not queue.pending()
    assert queue.drain() == (command,)
    assert Attack(**asdict(command)) == pickle.loads(pickle.dumps(command)) == command
    assert Attack(**{'target_id': 1}).pursue is True


def test_empty_world_click_does_not_create_a_command():
    game, _ = arena()
    game.enemies.clear()
    assert click(game.snapshot(), 250, 180) is None
    assert not game.commands.pending()


def test_far_loot_click_produces_range_feedback_without_walking():
    game, _ = arena()
    game.enemies.clear()
    item = generate_item('iron_sword', Rarity.COMMON, 1, Random(3))
    position = (game.player.x + 65, game.player.y)
    game.items.place(item, position)
    command = click(game.snapshot(), *position)
    assert command == PickupItem(item.id)
    origin = game.snapshot().player.position
    game.commands.submit(command)
    game.tick()
    assert game.snapshot().player.position == origin and item.id in game.items.ground
    assert any('range' in log for log in game.logs)


def test_far_npc_click_produces_range_feedback_without_walking():
    game = Simulation(start='town')
    npc = NPCS['town:merchant']
    game.player.x, game.player.y = npc.position[0] + 70, npc.position[1]
    command = click(game.snapshot(), *npc.position)
    assert command == Interact(npc.id)
    origin = game.snapshot().player.position
    game.commands.submit(command)
    game.tick()
    assert game.snapshot().player.position == origin and game.active_service is None
    assert any('out of interaction range' in log for log in game.logs)


def test_full_inventory_click_reports_capacity_without_silently_ignoring_item():
    game, _ = arena()
    game.enemies.clear()
    game.items.inventory.capacity = 0
    item = generate_item('iron_sword', Rarity.COMMON, 1, Random(3))
    game.items.place(item, game.snapshot().player.position)
    command = click(game.snapshot(), *game.snapshot().player.position)
    assert command == PickupItem(item.id)
    game.commands.submit(command)
    game.tick()
    assert item.id in game.items.ground
    assert any('full' in log.lower() for log in game.logs)


def test_target_cycle_is_deterministic_and_lost_target_is_cleared():
    game = Simulation()
    state = game.snapshot()
    ordered = target_candidates(state)
    combat = ManualCombat()
    assert [combat.cycle(state).id for _ in ordered] == [enemy.id for enemy in ordered]
    assert combat.cycle(state).id == ordered[0].id
    assert combat.cycle(state, reverse=True).id == ordered[-1].id
    dead = replace(state, enemies=tuple(replace(enemy, hp=0) for enemy in state.enemies))
    assert combat.reconcile(dead) is None and combat.selected_id is None
    assert combat.attack(dead) is None


def test_target_selection_checks_geometry_even_for_stale_snapshot_roster():
    game, enemy = arena(distance=32)
    game.player.x, game.player.y = 40, 40
    enemy.x, enemy.y = 72, 40
    game.world.terrain = TileMap(8, 6, 16, tuple(tuple(
        Tile.WALL if x == 3 else Tile.FLOOR for x in range(8)) for _ in range(6)))
    game.world.discovered = {(x, y) for x in range(8) for y in range(6)}
    state = replace(game.snapshot(), enemies=(enemy.view(),))
    combat = ManualCombat(selected_id=enemy.id)
    assert not target_candidates(state)
    assert combat.reconcile(state) is None and combat.selected_id is None
    origin = game.snapshot().player.position
    game.commands.submit(Attack(enemy.id, pursue=False))
    game.tick()
    assert game.snapshot().player.position == origin
    assert any('invalid target' in log for log in game.logs)


def test_keyboard_attack_and_minion_orders_share_selected_target():
    game = Simulation()
    combat = ManualCombat()
    target = combat.cycle(game.snapshot(), reverse=True)
    assert combat.attack(game.snapshot()) == Attack(target.id, pursue=False)
    assert combat.order(game.snapshot(), 'focus_minions') == FocusMinions(target.id)
    assert combat.order(game.snapshot(), 'regroup_minions') == RegroupMinions()


def test_direction_skill_uses_motion_then_target_then_last_facing():
    game, enemy = arena('ranger')
    combat = ManualCombat(selected_id=enemy.id)
    combat.update_movement(Move(0, -1))
    assert combat.skill(game.snapshot(), 1) == CastSkill('multishot', direction=(0, -1))
    combat.update_movement(Move(0, 0))
    assert combat.skill(game.snapshot(), 1) == CastSkill('multishot', target_id=enemy.id)
    game.enemies.clear()
    assert combat.skill(game.snapshot(), 1) == CastSkill('multishot', direction=(0, -1))
    assert combat.skill(game.snapshot(), 1, pointer=(game.player.x + 10, game.player.y)) == CastSkill('multishot', direction=(10, 0))


def test_ground_skill_uses_selected_position_then_bounded_keyboard_point():
    game, enemy = arena('ranger')
    state = replace(game.snapshot(), skills=(SkillView(SKILLS['rain_of_arrows'], 0, True, slot=0),))
    combat = ManualCombat(selected_id=enemy.id)
    assert combat.skill(state, 0) == CastSkill('rain_of_arrows', position=enemy.view().position)
    combat.selected_id = None
    combat.update_movement(Move(1, -1))
    command = combat.skill(state, 0)
    assert command.position == combat.aim_point(state, 160)
    assert hypot(command.position[0] - state.player.position[0], command.position[1] - state.player.position[1]) == pytest.approx(64)
    assert combat.adjust_aim(99) == 112 and combat.adjust_aim(-99) == 16
    assert combat.skill(state, 0, pointer=(80, 80)).position == (80, 80)


def test_keyboard_evade_uses_movement_and_retains_facing_after_release():
    game, _ = arena()
    combat = ManualCombat()
    combat.update_movement(Move(-1, -1))
    direction = combat.evade()
    assert hypot(direction.dx, direction.dy) == pytest.approx(1)
    combat.update_movement(Move(0, 0))
    assert combat.evade() == direction
    origin = game.snapshot().player.position
    game.commands.submit(combat.evade())
    game.tick()
    assert hypot(game.player.x - origin[0], game.player.y - origin[1]) == pytest.approx(40)
    assert game.evade.charges == 1


@pytest.mark.parametrize('skill_id', ['whirlwind', 'war_cry'])
def test_self_and_around_player_skill_never_require_a_pointer(skill_id):
    game, _ = arena()
    state = replace(game.snapshot(), skills=(SkillView(SKILLS[skill_id], 0, True, slot=0),))
    assert ManualCombat().skill(state, 0) == CastSkill(skill_id)


def test_passive_and_empty_slots_do_not_submit_casts():
    game, _ = arena()
    state = replace(game.snapshot(), skills=(SkillView(SKILLS['iron_skin'], 0, True, slot=0),))
    assert ManualCombat().skill(state, 0) is None
    assert ManualCombat().skill(state, 1) is None


def test_manual_cast_and_move_preserve_both_intentions():
    game, enemy = arena('ranger')
    combat = ManualCombat(selected_id=enemy.id)
    combat.update_movement(Move(0, -1))
    origin, health = game.player.y, enemy.hp
    game.commands.submit(Move(0, -1))
    game.commands.submit(combat.skill(game.snapshot(), 0))
    game.tick()
    assert enemy.hp < health and game.player.y < origin


def test_keyboard_mobility_skill_retains_authoritative_displacement():
    from scriptfall.game.classes import CLASSES
    from scriptfall.game.combat.actions import SkillBook
    game, _ = arena('ranger')
    game.skills = SkillBook(CLASSES['ranger'].skills, level=10, class_id='ranger')
    combat = ManualCombat()
    origin = game.snapshot().player.position
    command = combat.skill(game.snapshot(), game.skills.slots.index('dash'))
    assert command.position == (origin[0] + 64, origin[1])
    game.commands.submit(command)
    game.tick()
    assert game.player.x > origin[0] and game.player.y == origin[1]


def test_aim_and_selection_reads_do_not_mutate_simulation_or_rng():
    game, _ = arena('ranger')
    combat = ManualCombat()
    before = (game.snapshot(), game.rng.getstate(), game.items.rng.getstate())
    combat.cycle(before[0])
    combat.attack(before[0])
    combat.skill(before[0], 0)
    combat.skill(before[0], 1)
    combat.aim_point(before[0])
    combat.evade()
    assert before == (game.snapshot(), game.rng.getstate(), game.items.rng.getstate())
    assert not game.commands.pending()
