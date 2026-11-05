"""World text moves to readable HUD sections without losing facts or mutating."""
from dataclasses import FrozenInstanceError, replace
from random import getstate
from types import SimpleNamespace

import pygame
import pytest

from scriptfall.game.classes import CLASSES
from scriptfall.game.combat.assassin import MarkView
from scriptfall.game.combat.effects import StatusView
from scriptfall.game.dungeon.objectives import ObjectiveView
from scriptfall.game.dungeon.maps import MapView, Tile
from scriptfall.game.dungeon.themes import DUNGEON_THEMES
from scriptfall.game.evade import EvadeView
from scriptfall.game.models import EntityView, HazardView
from scriptfall.game.simulation import Simulation
from scriptfall.game.skills import DamageType
from scriptfall.ui.game_info import (class_status_lines, evade_lines, feedback_lines,
    info_sections, interaction_line, objective_lines, target_lines)
from scriptfall.ui.world import draw_minimap


@pytest.mark.parametrize('class_id', CLASSES)
def test_every_class_keeps_complete_resource_mechanic_and_snapshot_facts(class_id):
    game = Simulation(class_id, 123, start='town'); state = game.snapshot()
    rng = getstate(), game.rng.getstate(), game.items.rng.getstate()
    sections = info_sections(state)
    text = '\n'.join(class_status_lines(state))
    assert state.class_name in text and state.resource_name in text
    assert f'{state.resource:g}/{state.max_resource:g}' in text
    if class_id == 'rogue': assert 'Combo Points' in text
    if class_id == 'martial_artist': assert 'Flow' in text
    if class_id == 'summoner': assert 'Minions' in text and 'Guards' in text and 'Spirits' in text
    if class_id == 'assassin': assert 'Mark' in text
    if class_id == 'knight': assert 'Guard' in text
    if class_id == 'barbarian': assert 'Berserk' in text
    assert {'target', 'class', 'evade', 'inventory', 'location'} <= {section.id for section in sections}
    with pytest.raises(FrozenInstanceError): sections[0].title = 'changed'
    assert state == game.snapshot()
    assert rng == (getstate(), game.rng.getstate(), game.items.rng.getstate())


def test_long_feedback_notices_failure_and_log_messages_are_never_cut_or_consumed():
    game = Simulation(start='town')
    long = 'Resource restriction and precise target reason '*30+'FINAL SENTINEL'
    game.emit('skill_rejected', 0, message=long)
    state = replace(game.snapshot(), tick=200)
    # Old events are omitted but fresh presentation messages remain intact.
    presentation = SimpleNamespace(failure=(199, ('Run failed: '+long, 'Items retained')),
        input_feedback=(199, long), notices=((199, 'Notice: '+long), (0, 'expired notice')),
        target_id=None, show_loot=False)
    before = vars(presentation).copy()
    logs = ('Log: '+long,)
    lines = feedback_lines(state, presentation, logs, True)
    assert long in lines and 'Notice: '+long in lines and 'Log: '+long in lines
    assert 'Run failed: '+long in lines and 'expired notice' not in lines
    assert vars(presentation) == before and logs == ('Log: '+long,)
    assert all('FINAL SENTINEL' in line for line in lines if line != 'Items retained')
    assert 'Log: '+long not in feedback_lines(state, presentation, logs, False)


def test_all_recent_rejections_and_level_notice_remain_available_together():
    game = Simulation(start='town')
    game.emit('minion_order_rejected', 0, message='No living summons')
    game.emit('evade_rejected', 0, message='No charges')
    game.emit('skill_rejected', 0, message='Out of range')
    state = replace(game.snapshot(), level_notice='Level 12 reached')
    lines = feedback_lines(state)
    assert {'No living summons', 'No charges', 'Out of range', 'Level 12 reached'} <= set(lines)
    assert not feedback_lines(replace(state, tick=400, level_notice=''))


def test_target_boss_objective_hazard_effects_and_supplies_can_coexist_without_elision():
    state = Simulation(start='town').snapshot()
    name = 'The Unabridged Ancient Boss Name '*12
    boss = EntityView(91, name, state.player.position, 190, 200, is_boss=True)
    effect = StatusView('long_power_status_name', 20, 0, 15, 1)
    state = replace(state, enemies=(boss,), map_view=None,
        player=replace(state.player, effects=(effect,)),
        objective=ObjectiveView('purge', 'Purge', 'Defeat every initial hostile', 5, 8, False, False, 'Explore remaining rooms'),
        hazards=(HazardView(state.player.position, 32, .7, DamageType.FIRE),), gold=1234,
        auto_loot_enabled=True, auto_loot_status='Waiting: inventory full')
    presentation = SimpleNamespace(target_id=boss.id, show_loot=False)
    sections = {section.id: section for section in info_sections(state, presentation)}
    assert {'target', 'boss', 'objective', 'hazards', 'effects', 'inventory'} <= sections.keys()
    assert name in sections['target'].lines and name+' / ENGAGED' in sections['boss'].lines
    assert 'Explore remaining rooms' in objective_lines(state)
    assert 'Gold 1234' in sections['inventory'].lines
    assert 'Show ground labels: off' in sections['inventory'].lines
    assert 'Auto-Loot: on' in sections['inventory'].lines
    assert 'Waiting: inventory full' in sections['inventory'].lines


def test_invalid_dead_and_hidden_target_ids_do_not_disclose_target_names():
    state = Simulation(start='town').snapshot()
    hidden = EntityView(999, 'Hidden sentinel name', (1_000_000, 1_000_000), 100, 100)
    assert 'Hidden sentinel name' not in '\n'.join(target_lines(replace(state, enemies=(hidden,)), hidden.id))
    dead = replace(hidden, hp=0, position=state.player.position)
    assert 'Hidden sentinel name' not in '\n'.join(target_lines(replace(state, enemies=(dead,)), dead.id))
    assassin = replace(state, class_id='assassin', mark=MarkView(None, .5, 0, .75), enemies=(hidden,))
    assert 'Hidden sentinel name' not in '\n'.join(class_status_lines(assassin))


def test_assassin_knight_barbarian_and_evade_windows_are_explicit():
    state = Simulation('assassin', start='town').snapshot()
    mark = replace(state, mark=MarkView(None, 0, 1.7, .75))
    assert any('ready 1.7s' in line and '+75%' in line for line in class_status_lines(mark))
    knight = Simulation('knight', start='town').snapshot()
    guard = StatusView('shield_guard', 5, 0, 2.5, 1)
    zone = StatusView('sanctuary', 5, 0, 1.5, 1, radius=30)
    knight = replace(knight, player=replace(knight.player, effects=(guard, zone)))
    assert any('Guard active 2.5s' in line for line in class_status_lines(knight))
    assert any('Sanctuary 1.5s / radius 30' in line for line in class_status_lines(knight))
    barbarian = Simulation('barbarian', start='town').snapshot()
    catalog = tuple(replace(s, active_remaining=3.2) if s.id == 'berserk' else s for s in barbarian.skill_catalog)
    assert any('Berserk active 3.2s' in line for line in class_status_lines(replace(barbarian, skill_catalog=catalog)))
    evade = replace(state, evade=EvadeView(charges=1, next_charge_seconds=2.2, active=True))
    assert any('1/2' in line for line in evade_lines(evade))
    assert 'Next charge in 2.2s' in evade_lines(evade) and 'Evade window active' in evade_lines(evade)


def test_nearby_prompt_and_trial_preview_use_supplied_facts_and_current_keymap():
    from scriptfall.game.town import NPCS
    game = Simulation('summoner', start='town')
    game.player.x, game.player.y = NPCS['town:merchant'].position
    state = game.snapshot()
    class KeyHints:
        def label(self, action): return 'CUSTOM '+action
        def hint(self, text):
            from string import Formatter
            return text.format_map({name: self.label(name) for _, name, _, _ in Formatter().parse(text) if name})
    keys = KeyHints()
    assert '[CUSTOM interact]' in interaction_line(state, keys)
    assert any('CUSTOM evade' in line for line in evade_lines(state, keys))
    assert any('CUSTOM focus_minions' in line for line in class_status_lines(state, keys))
    rule = SimpleNamespace(name='Full rule name', description='Full rule description '*20)
    theme = next(iter(DUNGEON_THEMES))
    rng = game.rng.getstate(), game.items.rng.getstate(), getstate()
    sections = {section.id: section for section in info_sections(state, selected_tier=7, selected_challenge=11,
        selected_theme=theme, trial_rules=(rule,), keymap=keys)}
    assert rule.description in sections['rules'].lines
    assert 'Selected Trial 11' in sections['location'].lines
    assert 'Selected theme: '+DUNGEON_THEMES[theme].name in sections['location'].lines
    assert rng == (game.rng.getstate(), game.items.rng.getstate(), getstate())


def test_all_skill_names_ranks_and_slot_states_remain_complete_in_info():
    state = Simulation('warrior', start='town').snapshot()
    first = next(skill for skill in state.skill_catalog if skill.id == state.skill_slots[0])
    name = 'Extremely long visible skill name '*20+'LAST CHARACTER'
    changed = replace(first, definition=replace(first.definition, name=name), remaining_cooldown=4.5)
    catalog = tuple(changed if skill.id == first.id else skill for skill in state.skill_catalog)
    state = replace(state, skill_catalog=catalog, skill_slots=(*state.skill_slots[:3], None))
    section = next(section for section in info_sections(state) if section.id == 'skills')
    text = '\n'.join(section.lines)
    assert name in text and f'rank {first.rank}' in text and 'Cooldown 4.5s' in text
    assert 'Slot 4' in text and 'Empty - bind in Skill gems' in text


def test_arbitrary_minimap_rect_preserves_cache_identity_until_view_or_size_changes():
    state = Simulation(start='town').snapshot()
    scene = SimpleNamespace(minimap_view=None, minimap_layer=None)
    canvas = pygame.Surface((1280, 720), pygame.SRCALPHA)
    area = pygame.Rect(1020, 90, 220, 140)
    canvas.fill((1, 2, 3, 255))
    clip = pygame.Rect(3, 4, 1250, 690)
    canvas.set_clip(clip)
    draw_minimap(canvas, state, scene, area=area)
    layer = scene.minimap_layer
    assert layer.get_size() == area.size and canvas.get_clip() == clip
    assert canvas.get_at((area.x-1, area.y)) == (1, 2, 3, 255)
    assert canvas.get_at((area.right, area.y)) == (1, 2, 3, 255)
    draw_minimap(canvas, state, scene, area=area.move(-500, 100))
    assert scene.minimap_layer is layer
    draw_minimap(canvas, state, scene, area=pygame.Rect(1000, 90, 240, 150))
    assert scene.minimap_layer is not layer
    layer = scene.minimap_layer
    draw_minimap(canvas, replace(state, map_view=replace(state.map_view, name='New map')), scene,
                 area=pygame.Rect(1000, 90, 240, 150))
    assert scene.minimap_layer is not layer


@pytest.mark.parametrize('area', [(10, 15, 220, 140), (410, 315, 95, 65), (30, 50, 310, 70)])
def test_rect_minimap_cached_and_direct_pixels_match_without_domain_mutation(area):
    game = Simulation(start='town'); state = game.snapshot()
    rng = game.rng.getstate(), game.items.rng.getstate()
    scene = SimpleNamespace(minimap_view=None, minimap_layer=None)
    cached, direct = pygame.Surface((1280, 720), pygame.SRCALPHA), pygame.Surface((1280, 720), pygame.SRCALPHA)
    for surface in (cached, direct): surface.fill((17, 20, 29, 80))
    draw_minimap(cached, state, scene, area)
    draw_minimap(direct, state, area=area)
    assert pygame.image.tobytes(cached, 'RGBA') == pygame.image.tobytes(direct, 'RGBA')
    assert game.snapshot() == state and rng == (game.rng.getstate(), game.items.rng.getstate())


@pytest.mark.parametrize('dimensions', [(4, 2), (2, 4)])
def test_rect_minimap_centers_tiles_and_dynamic_markers_within_outer_border(dimensions):
    width, height = dimensions
    view = MapView('Center fixture', 'town', width, height, 16,
        tuple(tuple(Tile.FLOOR for _ in range(width)) for _ in range(height)),
        frozenset(), frozenset((x, y) for y in range(height) for x in range(width)))
    state = Simulation(start='town').snapshot()
    state = replace(state, map_view=view, objects=(), enemies=(),
                    player=replace(state.player, position=(width*8, height*8)))
    area = pygame.Rect(20, 30, 102, 102)
    surface = pygame.Surface((160, 160))
    draw_minimap(surface, state, area=area)
    floor = [(x, y) for y in range(area.top, area.bottom) for x in range(area.left, area.right)
             if surface.get_at((x, y))[:3] == (40, 46, 60)]
    bounds = pygame.Rect(min(x for x, _ in floor), min(y for _, y in floor),
                        max(x for x, _ in floor)-min(x for x, _ in floor)+1,
                        max(y for _, y in floor)-min(y for _, y in floor)+1)
    assert bounds.center == area.center
    assert bounds.size == (width*25, height*25)
    assert surface.get_at(area.center)[:3] == (93, 210, 245)
    assert surface.get_at(area.topleft)[:3] == (65, 60, 70)


def test_entity_only_minimap_centers_world_without_changing_legacy_position():
    state = Simulation().snapshot()
    state = replace(state, map_view=None, width=400, height=200, enemies=(),
                    player=replace(state.player, position=(200, 100)))
    area = pygame.Rect(20, 30, 102, 102)
    canvas = pygame.Surface((500, 160))
    draw_minimap(canvas, state, area=area)
    assert canvas.get_at(area.center)[:3] == (93, 184, 218)
    draw_minimap(canvas, state)
    assert canvas.get_at((425, 73))[:3] == (93, 184, 218)


def test_switching_equal_size_legacy_and_centered_minimap_rebuilds_correct_geometry():
    state = Simulation(start='town').snapshot()
    scene = SimpleNamespace(minimap_view=None, minimap_layer=None)
    cached, direct = pygame.Surface((500, 200)), pygame.Surface((500, 200))
    draw_minimap(cached, state, scene, area=(20, 30, 95, 65))
    centered = scene.minimap_layer
    cached.fill((0, 0, 0))
    draw_minimap(cached, state, scene)
    draw_minimap(direct, state)
    assert scene.minimap_layer is not centered
    assert pygame.image.tobytes(cached, 'RGB') == pygame.image.tobytes(direct, 'RGB')
