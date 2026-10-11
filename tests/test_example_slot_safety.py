"""Tutorial combat keeps working after ordinary equipped-slot changes."""
from pathlib import Path
from textwrap import indent

import pytest
import scriptfall

from scriptfall.game.commands import Attack, CastSkill, EquipSkill, LearnSkill, UnequipSkill
from scriptfall.game.progression import Progression
from scriptfall.game.simulation import Simulation
from scriptfall.scripting.runtime import ScriptRuntime


ROOT = Path(__file__).resolve().parents[1]
BOTS = ('scripts/player.py', 'scripts/examples/08_full_bot.py')


def combat_game():
    game = Simulation('warrior', progression=Progression(20))
    game.enemies[:] = game.enemies[:1]
    game.enemies[0].x, game.enemies[0].y = game.player.x + 14, game.player.y
    return game


def run_once(game, path):
    scriptfall.bind(game)
    runtime = ScriptRuntime(ROOT / path, game.logs.append)
    runtime.update(0)
    assert not runtime.last_error, runtime.last_error
    return game.commands.pending()


@pytest.mark.parametrize('path', (*BOTS, 'scripts/examples/03_class_skills.py'))
@pytest.mark.parametrize('skill', (None, 'slash', 'iron_skin'))
def test_tutorials_keep_attacking_with_empty_or_one_equipped_slot(path, skill):
    game = combat_game()
    for slot in range(4):
        game.skills.execute(UnequipSkill(slot), in_town=True)
    if skill:
        if skill not in game.skills.ranks:
            game.skills.execute(LearnSkill(skill), in_town=True)
        game.skills.execute(EquipSkill(skill, 3), in_town=True)
    build = (tuple(game.skills.slots), dict(game.skills.ranks), game.skills.skill_points)
    health = game.enemies[0].hp
    assert run_once(game, path)
    game.tick()
    assert game.enemies[0].hp < health
    assert not any('rejected' in event.type for event in game.events.views())
    assert (tuple(game.skills.slots), game.skills.ranks, game.skills.skill_points) == build


@pytest.mark.parametrize('path', BOTS)
def test_full_bot_named_policy_is_independent_of_slot_order(path):
    normal = combat_game()
    expected = run_once(normal, path)
    rearranged = combat_game()
    for slot in range(4):
        rearranged.skills.execute(UnequipSkill(slot), in_town=True)
    for slot, skill in enumerate(('war_cry', 'whirlwind', 'charge', 'slash')):
        rearranged.skills.execute(EquipSkill(skill, slot), in_town=True)
    assert run_once(rearranged, path) == expected
    rearranged.tick()
    assert not any('rejected' in event.type for event in rearranged.events.views())
    assert any(effect.id == 'war_cry' for effect in rearranged.player.effects)


def test_generated_cooldown_lesson_accepts_empty_equipped_slots(tmp_path):
    from scriptfall.scripting.reference import DETAILS
    game = combat_game()
    for slot in range(4):
        game.skills.execute(UnequipSkill(slot), in_town=True)
    path = tmp_path / 'cooldown_lesson.py'
    path.write_text('from scriptfall import player\n\ndef update():\n' +
                    indent(DETAILS['player.cooldown'][1], '    ') + '\n')
    assert not run_once(game, path)


@pytest.mark.parametrize('grouped', (False, True))
def test_skill_lesson_reserves_ranger_cone_for_groups_during_basic_cooldown(grouped):
    game = Simulation('ranger', progression=Progression(20))
    game.enemies[:] = game.enemies[:2 if grouped else 1]
    for index, enemy in enumerate(game.enemies):
        enemy.x, enemy.y = game.player.x + 40 + index * 5, game.player.y + index * 4
    game.skills.cooldowns['basic_shot'] = .2
    health = [enemy.hp for enemy in game.enemies]
    resource = game.player.stats.resource
    expected = (CastSkill('multishot', target_id=game.enemies[0].id) if grouped
                else Attack(game.enemies[0].id))
    assert run_once(game, 'scripts/examples/03_class_skills.py') == (expected,)
    game.tick()
    assert not any('rejected' in event.type for event in game.events.views())
    if grouped:
        assert all(enemy.hp < before for enemy, before in zip(game.enemies, health))
        assert game.player.stats.resource < resource
    else:
        assert game.player.stats.resource == resource
