"""Expansion gems keep the same combat contract across all three input paths.

These are controlled arenas, not claims of earned progression or native input.
The Python arm loads a real player script; the automatic arm waits for the
simulation's normal sixth-tick decision instead of manually submitting its plan.
"""
from dataclasses import asdict
from random import Random

import pytest
import scriptfall

from scriptfall.game.commands import CastSkill, LearnSkill, UpgradeSkill
from scriptfall.game.gem_autocast import auto_cast_command
from scriptfall.game.gems import GemBoard, SUPPORTS
from scriptfall.game.models import Entity
from scriptfall.game.progression import Progression
from scriptfall.game.simulation import Simulation
from scriptfall.game.skills import EXPANSION_ACTIVES
from scriptfall.game.stats import CharacterStats, Stats
from scriptfall.scripting.runtime import ScriptRuntime
from scriptfall.ui.input import ManualCombat


# Explicit gameplay contracts: all nine are active spenders, and these named
# families additionally support area, projectile or melee modifications.
AREA_CLASSES = ('mage', 'rogue', 'summoner', 'knight', 'barbarian')
PROJECTILE_CLASSES = ('ranger', 'assassin')
MELEE_CLASSES = ('warrior', 'martial_artist', 'barbarian')
CASES = (
    [(class_id, support) for class_id in EXPANSION_ACTIVES
     for support in (None, 'swift_link', 'thrift_link')]
    + [(class_id, support) for class_id in AREA_CLASSES
       for support in ('wide_link', 'focus_link')]
    + [(class_id, 'fork_link') for class_id in PROJECTILE_CLASSES]
    + [(class_id, 'vigor_link') for class_id in MELEE_CLASSES]
    + [(class_id, ('wide_link', 'focus_link')) for class_id in AREA_CLASSES]
)


def arena(class_id, support, rank):
    game = Simulation(class_id, seed=351, progression=Progression(40))
    skill_id = EXPANSION_ACTIVES[class_id]
    game.skills.execute(LearnSkill(skill_id), in_town=True)
    for _ in range(rank - 1):
        game.skills.execute(UpgradeSkill(skill_id), in_town=True)
    supports = (support,) if isinstance(support, str) else support or ()
    stock = tuple((key, 1) for key in supports) + (('prism_link', 1),)
    board = GemBoard(class_id, stock=stock)
    board = board.place(skill_id, 0, 0, learned=game.skills.ranks)
    for key, position in zip(supports, ((2, 0), (0, 2)), strict=False):
        board = board.place(key, *position, learned=game.skills.ranks)
    if any(SUPPORTS[key].class_id not in (None, class_id) for key in supports):
        board = board.place('prism_link', 4, 0, learned=game.skills.ranks)
    assert board.links(skill_id) == supports
    companion = {'summoner': 'summon_guard', 'martial_artist': 'jab'}.get(class_id)
    if companion:
        board = board.place(companion, 0, 3, learned=game.skills.ranks)
    game.skills.set_board(board)
    game.player.x, game.player.y = 100, 100
    game.enemies = [
        Entity(index, f'Target {index}', 100 + offset, 100,
               CharacterStats(Stats(max_health=2000, armor=0, movement_speed=0)))
        for index, offset in enumerate((12, 32, 54, 78), 1)
    ]
    if companion:
        aim = {'target_id': 1} if companion == 'jab' else {}
        game._command(CastSkill(companion, **aim))
        assert game.skills.action_sequence == 1
    game.player.stats.resource = game.player.stats.derived.max_resource
    game.damage_events.clear()
    game.rng = Random(31)  # Includes a critical hit, shared by every input arm.
    game.ticks = 5
    return game


def combat_state(game):
    """Committed combat facts, excluding console output and process-local IDs."""
    return (
        game.player.hp, game.player.stats.resource, dict(game.skills.cooldowns),
        game.skills.action_sequence, game.rng.getstate(),
        tuple((enemy.id, enemy.hp, tuple(tuple(asdict(effect).items()) for effect in enemy.effects))
              for enemy in game.enemies),
        tuple(game.damage_events),
        tuple((trap.position, trap.damage, trap.poison_damage, trap.remaining, trap.arm_remaining)
              for trap in game.skills.mechanics.traps),
        tuple((minion.actor.id, minion.actor.hp, minion.actor.x, minion.actor.y, minion.target_id)
              for minion in game.minions.owned),
        game.skills.mechanics.flow, game.skills.mechanics.flow_remaining,
    )


@pytest.mark.parametrize('class_id,support', CASES,
                         ids=[f'{class_id}-{support or "unlinked"}' for class_id, support in CASES])
@pytest.mark.parametrize('rank', (1, 5, 10))
def test_expansion_gem_and_links_match_manual_python_and_native_auto(class_id, support, rank, tmp_path):
    outcomes = []
    skill_id = EXPANSION_ACTIVES[class_id]
    for mode in ('manual', 'python', 'automatic'):
        game = arena(class_id, support, rank)
        initial = combat_state(game)
        command = ManualCombat(selected_id=1).skill(game.snapshot(), 0)
        assert command is not None and command.skill_id == skill_id
        assert auto_cast_command(game) == command
        assert combat_state(game) == initial  # Preflight cannot spend, hit or roll.
        view = next(skill for skill in game.snapshot().skills if skill.id == skill_id)
        before_actions = game.skills.action_sequence
        before_casts = game.events.count('skill_cast')
        runtime = None
        if mode == 'manual':
            game.commands.submit(command)
        elif mode == 'python':
            scriptfall.bind(game)
            path = tmp_path / f'{class_id}-{support or "plain"}.py'
            path.write_text(
                'from scriptfall import player\n'
                'def update():\n'
                f'    player.cast({skill_id!r}, target={command.target_id!r}, '
                f'position={command.position!r}, direction={command.direction!r}, '
                f'target_self={command.target_self!r})\n', encoding='utf-8')
            runtime = ScriptRuntime(path, game.logs.append)
            runtime.update()
            assert not runtime.last_error
            assert game.commands.pending() == (command,)
        try:
            game.tick(.1)
        finally:
            if runtime:
                runtime.stop()
        assert game.skills.action_sequence == before_actions + 1
        assert game.events.count('skill_cast') == before_casts + 1
        assert game.skills.cooldowns[skill_id] == pytest.approx(view.effective_cooldown)
        assert game.player.stats.resource == pytest.approx(initial[1] - view.effective_resource_cost)
        committed = combat_state(game)
        # Suppress subsequent automatic decisions equally, then advance actual
        # poison, burn, trap, slow and minion clocks through the simulation.
        game.script_controls_combat = True
        for _ in range(30):
            game.tick(.1)
        assert any(hit.source_id == game.player.id and hit.amount > 0 for hit in game.damage_events)
        outcomes.append((committed, combat_state(game)))
    assert outcomes[0] == outcomes[1] == outcomes[2]
