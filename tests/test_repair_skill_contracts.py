"""Review regressions through legal builds, authoritative casts and visible UI facts."""
from random import Random

import pygame
import pytest

from scriptfall.game.commands import AllocateTalent, CastSkill, EquipSkill, LearnSkill, UpgradeSkill
from scriptfall.game.combat.actions import prepare_skill
from scriptfall.game.combat.effects import StatusEffect
from scriptfall.game.items.sets import EQUIPMENT_SETS, generate_set_piece
from scriptfall.game.models import Entity
from scriptfall.game.progression import Progression, XP_TABLE
from scriptfall.game.simulation import Simulation
from scriptfall.game.stats import CharacterStats, Stats, StatModifier
from scriptfall.ui.bindings import GameKeys
from scriptfall.ui.builds import BuildPanel, skill_detail_lines
from scriptfall.ui.hud import slot_status


def learn(game, skill, rank, slot):
    commands = [] if skill in game.skills.ranks else [LearnSkill(skill)]
    commands += [UpgradeSkill(skill)] * (rank - game.skills.ranks.get(skill, 1))
    commands.append(EquipSkill(skill, slot))
    for command in commands:
        game.commands.submit(command)
    game.flush_management()
    game.skills.validate_build()
    assert game.skills.ranks[skill] == rank and game.skills.slots[slot] == skill


def sweep_build(rank, proportional):
    game = Simulation('martial_artist', seed=123, start='town', progression=Progression(40))
    learn(game, 'turning_sweep', rank, 0)
    learn(game, 'spirit_discipline', 5, 1)
    if proportional:
        learn(game, 'burst_discipline', 5, 2)
        rng = Random(120)
        for piece in EQUIPMENT_SETS['returninghand'].pieces:
            item = generate_set_piece('returninghand', piece.id, 40, rng)
            game.items.inventory.add(item)
            game.items.equipment.equip(game.items.inventory, item.id)
        game.player.stats.set_equipment_modifiers(game.items.equipment.modifiers())
        game.sync_powers()
    for node in ('flowing_flurry', 'sweeping_arc', 'complete_flow'):
        game.commands.submit(AllocateTalent('martial_artist.flow.' + node))
    game.flush_management()
    game.skills.mechanics.flow = 3
    game.skills.mechanics.flow_remaining = 3
    return game


@pytest.mark.parametrize('rank', (2, 4, 9))
@pytest.mark.parametrize('proportional', (False, True))
def test_next_rank_candidate_matches_legal_upgrade_and_payment_without_preview_mutation(rank, proportional):
    original = sweep_build(rank, proportional)
    before = original.snapshot(), original.rng.getstate(), original.items.equipment.items()
    preview = next(v for v in original.skills.catalog_views(original.player, original.powers, original.sets)
                   if v.id == 'turning_sweep').next_effective_definition
    assert before == (original.snapshot(), original.rng.getstate(), original.items.equipment.items())
    upgraded = sweep_build(rank, proportional)
    upgraded.commands.submit(UpgradeSkill('turning_sweep'))
    upgraded.flush_management()
    # Legal build changes reset transient Flow; compare the same cast context.
    upgraded.skills.mechanics.flow = 3
    upgraded.skills.mechanics.flow_remaining = 3
    prepared = prepare_skill(upgraded.skills.definition('turning_sweep'), upgraded.player,
                             upgraded.skills, upgraded.powers, upgraded.sets)
    assert preview.resource_cost == pytest.approx(prepared.resource_cost)
    target = upgraded.enemies[0]
    upgraded.player.x, upgraded.player.y = target.x - 15, target.y
    balance = upgraded.player.stats.resource
    upgraded._cast(CastSkill('turning_sweep', target_id=target.id))
    assert upgraded.skills.action_sequence == 1
    assert balance - upgraded.player.stats.resource == pytest.approx(preview.resource_cost)
    assert original.skills.ranks['turning_sweep'] == rank


@pytest.mark.parametrize('end_level', (3, 8))
def test_level_unlocks_full_catalog_without_learning_or_duplicate_notices(end_level):
    game = Simulation('knight', start='town', progression=Progression(2))
    before = dict(game.skills.ranks)
    game.grant_xp(sum(XP_TABLE[1:end_level-1]), 'review')
    facts = [dict(e.data) for e in game.events.views() if e.type == 'skill_unlocked']
    expected = {'judgment'} if end_level == 3 else {'judgment', 'sanctuary', 'resolve_wave'}
    assert {row['skill_id'] for row in facts} == expected
    assert len(facts) == len(expected)
    assert all(row['learned'] is False for row in facts)
    assert game.skills.ranks == before
    assert 'Learn:' in game.level_notice
    game.snapshot()
    game.grant_xp(0, 'review')
    assert facts == [dict(e.data) for e in game.events.views() if e.type == 'skill_unlocked']


@pytest.mark.parametrize('class_id,skill,reason', (
    ('assassin', 'prepared_dart', 'owned preparing Mark'),
    ('rogue', 'finisher', 'Combo Points'),
    ('martial_artist', 'spirit_burst', 'Flow'),
))
def test_hud_preserves_authoritative_precondition_and_actual_rejection(class_id, skill, reason):
    game = Simulation(class_id, start='town', progression=Progression(8))
    learn(game, skill, 1, 0)
    state = game.snapshot()
    view = next(v for v in state.skill_catalog if v.id == skill)
    assert reason in view.preview_reason
    assert slot_status(view, state) == view.preview_reason
    game._cast(CastSkill(skill, target_id=game.enemies[0].id))
    assert game.events.views()[-1].data['message'] == view.preview_reason


def test_hud_resource_and_cooldown_keep_their_priority():
    game = Simulation('mage', start='town')
    game.player.stats.resource = 0
    state = game.snapshot()
    view = next(v for v in state.skill_catalog if v.id == 'fireball')
    assert slot_status(view, state) == 'Need 5 Mana'
    game.skills.cooldowns['fireball'] = .4
    state = game.snapshot()
    view = next(v for v in state.skill_catalog if v.id == 'fireball')
    assert slot_status(view, state) == 'Cooldown 0.4s'


@pytest.mark.parametrize('terrain', (False, True))
@pytest.mark.parametrize('distance', (80, 140))
def test_perception_contract_preserves_targeting_direction_and_hidden_observations(terrain, distance):
    game = Simulation('ranger', start='town', progression=Progression(40))
    learn(game, 'aimed_shot', 1, 0)
    learn(game, 'piercing_shot', 1, 1)
    if not terrain:
        game.world.terrain = None
        game.world.kind = 'training'
    game.player.x, game.player.y = 80, 100
    target = Entity(501, 'Probe', 80 + distance, 100, CharacterStats(Stats(max_health=1e6)))
    game.enemies = [target]
    visible = not terrain or distance <= 112
    assert bool(game.snapshot().enemies) == visible
    game._cast(CastSkill('aimed_shot', target_id=target.id))
    if visible:
        assert target.hp < target.max_hp
    else:
        assert target.hp == target.max_hp
        assert 'alive and visible' in game.events.views()[-1].data['message']
        assert game.events.views()[-1].target_id is None
    hp = target.hp
    game._cast(CastSkill('piercing_shot', direction=(1, 0)))
    assert (target.hp < hp) == visible
    assert game.events.views()[-1].type in ('skill_cast', 'enemy_damaged')
    assert bool(game.snapshot().enemies) == visible


def test_skill_details_explain_theoretical_range_without_hidden_world_data():
    pygame.font.init()
    game = Simulation('ranger', start='town', progression=Progression(40))
    view = next(v for v in game.snapshot().skill_catalog if v.id == 'aimed_shot')
    text = ' '.join(skill_detail_lines(view, pygame.font.Font(None, 14), 232))
    assert 'theoretical' in text and '112' in text
    assert 'without terrain' in text and 'Direction casts' in text


@pytest.mark.parametrize('effect_id,expected', (
    ('', 1), ('war_cry', 1.35), ('shrine_power', 1.35),
    ('power:test', 1), ('mobility_armor', 1), ('passive:test', 1),
))
def test_heavy_strike_documented_buff_sources_preserve_damage(effect_id, expected):
    game = Simulation('warrior', start='town', progression=Progression(8))
    learn(game, 'heavy_strike', 1, 0)
    if effect_id:
        game.player.effects.append(StatusEffect(effect_id, 5, 0, 5, 1, (StatModifier('attack_power', flat=10),)))
    target = game.enemies[0]
    assert game.skills.mechanics.target_factor(target, [target], game.skills,
        game.skills.definition('heavy_strike'), game.player) == pytest.approx(expected)


def test_build_navigation_repeats_through_game_keys_but_purchase_stays_single_press():
    game = Simulation('warrior', start='town', progression=Progression(8))
    panel = BuildPanel(open=True)
    keys = GameKeys()
    commands = []
    def route(code, repeat=False):
        event = pygame.event.Event(pygame.KEYDOWN, key=code, mod=0, repeat=repeat)
        if keys.press(event, movement_enabled=False):
            panel.handle(event, game.snapshot(), commands.append)
    route(pygame.K_DOWN)
    route(pygame.K_DOWN, True)
    assert panel.selected == 2
    route(pygame.K_PAGEDOWN)
    route(pygame.K_PAGEDOWN, True)
    assert panel.detail_scroll == 10
    route(pygame.K_RETURN)
    route(pygame.K_RETURN, True)
    assert len(commands) == 1
