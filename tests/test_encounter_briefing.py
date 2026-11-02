"""Briefings describe public mechanics without disclosing hidden combatants."""
from dataclasses import replace

import pytest

from scriptfall.game.dungeon.themes import DUNGEON_THEMES
from scriptfall.game.models import EntityView
from scriptfall.game.monsters.definitions import MONSTERS
from scriptfall.game.simulation import Simulation
from scriptfall.ui.encounter_briefing import enemy_advice, expedition_briefing
from scriptfall.ui.game_info import info_sections, target_lines


@pytest.mark.parametrize('theme_id', DUNGEON_THEMES)
def test_briefing_explains_selected_region_boss_and_actual_completion(theme_id):
    game = Simulation(start='town')
    state = game.snapshot()
    rng = game.rng.getstate()
    sections = {section.id: section for section in info_sections(state, selected_theme=theme_id)}
    briefing = sections['briefing'].lines
    text = '\n'.join(briefing)
    assert briefing == expedition_briefing(theme_id)
    assert DUNGEON_THEMES[theme_id].name in text
    assert MONSTERS[DUNGEON_THEMES[theme_id].boss_id].name in text
    assert 'active exit' in text and 'remains live' in text
    assert game.rng.getstate() == rng


@pytest.mark.parametrize('monster_id', MONSTERS)
def test_tactical_advice_requires_a_living_visible_selected_target(monster_id):
    state = Simulation(start='town').snapshot()
    enemy = EntityView(99, 'Target', state.player.position, 100, 100, monster_id=monster_id)
    advice = enemy_advice(monster_id)
    assert advice
    assert set(advice) <= set(target_lines(replace(state, enemies=(enemy,)), 99))
    for hidden in (replace(enemy, hp=0), replace(enemy, position=(1000000, 1000000))):
        assert not set(advice) & set(target_lines(replace(state, enemies=(hidden,)), 99))
    assert not set(advice) & set(target_lines(replace(state, enemies=(enemy,)), None))


def test_unknown_content_has_no_invented_guidance():
    assert enemy_advice('unknown') == expedition_briefing('unknown') == ()
