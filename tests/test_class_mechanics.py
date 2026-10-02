"""Rogue/Martial Artist mechanics, combat boundaries and public integration."""
from dataclasses import FrozenInstanceError, replace
from pathlib import Path
from random import Random
import json
import sqlite3
import pytest
import pygame
import scriptfall
from scriptfall.application import Application
from scriptfall.game.classes import CLASSES
from scriptfall.game.dungeon.maps import Tile, TileMap
from scriptfall.game.combat.actions import cast_skill
from scriptfall.game.combat.targeting import CastRejected
from scriptfall.game.commands import (CastSkill, LearnSkill, UpgradeSkill, EquipSkill, UnequipSkill,
    RespecSkills, EquipItem, SalvageItem, ApplyLegendaryPower, EnterDungeon, Attack)
from scriptfall.game.items.generation import generate_item
from scriptfall.game.items.models import Rarity
from scriptfall.game.items.powers import LEGENDARY_POWERS
from scriptfall.game.models import Entity
from scriptfall.game.progression import Progression
from scriptfall.game.skills import SKILLS, CLASS_PASSIVES
from scriptfall.game.simulation import Simulation
from scriptfall.game.stats import CharacterStats, Stats
from scriptfall.persistence.mappers import logical_snapshot, restore
from scriptfall.persistence.migrations import CURRENT_VERSION
from scriptfall.scripting.api import PlayerAPI
from scriptfall.scripting.runtime import ScriptRuntime
from scriptfall.scripting.runner import run_dungeon
from scriptfall.ui.builds import BuildPanel
from scriptfall.ui.input import skill_slot
from tools.starter_measurements import BUILDS, measure
from tools.balance_report import benchmark_state, campaign

NEW_CLASSES = ('rogue', 'martial_artist')
NEW_ACTIVES = tuple(s for c in NEW_CLASSES for s in CLASSES[c].skills)
NEW_PASSIVES = tuple(s for c in NEW_CLASSES for s in CLASS_PASSIVES[c] if s != 'endurance')
NEW_POWERS = tuple(p.id for p in LEGENDARY_POWERS.values() if p.class_id in NEW_CLASSES)


def arena(class_id, *, count=1):
    game = Simulation(class_id, seed=5, progression=Progression(20, 0))
    game.player.x, game.player.y = 100, 100
    game.enemies = [Entity(i + 1, 'Target', 116, 100 + i * 8,
        CharacterStats(Stats(max_health=10000, movement_speed=0, attack_power=10))) for i in range(count)]
    return game


def select(game, skills):
    for slot, id in enumerate(skills):
        if id not in game.skills.ranks:
            game.skills.execute(LearnSkill(id), in_town=True)
        game.skills.execute(EquipSkill(id, slot), in_town=True)
    game.sync_effect_stats()


def cast(game, id, **kwargs):
    game.skills.cooldowns.clear()
    return cast_skill(CastSkill(id, **kwargs), game.player, game._visible_enemies(), game.skills,
        game.rng, game._prepare_skill_movement, game.powers, prepare_placement=game._validate_skill_placement)


@pytest.mark.parametrize('class_id', NEW_CLASSES)
def test_class_roster_resource_growth_and_four_slot_creation(class_id):
    game = Simulation(class_id, start='town')
    definition = CLASSES[class_id]
    assert len(definition.skills) == 6 and len(definition.active_skills) == 8 and len(definition.passives) == 10
    assert len(game.skills.slots) == 4 and game.skills.skill_points == 2
    assert definition.description and definition.growth and definition.mechanic_cap == 3
    before = game.player.stats.derived
    game.player.stats.resource = 0
    game.tick(.1)
    assert game.player.stats.resource == pytest.approx(definition.resource_regeneration * .1)
    game.grant_xp(100, 'fixture')
    assert game.player.stats.derived.dexterity == before.dexterity + 3
    assert game.player.max_hp > before.max_health
    assert game.class_definition.resource_name == ('Energy' if class_id == 'rogue' else 'Spirit')


@pytest.mark.parametrize('id', NEW_ACTIVES)
@pytest.mark.parametrize('rank', range(1, 6))
def test_every_ranked_active_uses_authoritative_cast(id, rank):
    class_id = next(c for c in NEW_CLASSES if id in CLASSES[c].skills)
    game = arena(class_id)
    select(game, (id,))
    for _ in range(rank - 1):
        game.skills.execute(UpgradeSkill(id), in_town=True)
    game.skills.mechanics.combo_points = game.skills.mechanics.max_combo_points
    game.skills.mechanics.flow = game.skills.mechanics.max_flow
    skill = game.skills.definition(id)
    kwargs = {'target_id': 1} if skill.targeting == 'single' else {'position': (116, 100)} if skill.targeting == 'position' else {}
    before = game.player.stats.resource
    events = cast(game, id, **kwargs)
    if skill.damage_multiplier and not skill.trap_lifetime:
        assert len(events) == skill.hits and all(e.amount > 0 for e in events)
    elif skill.trap_lifetime:
        assert not events and len(game.skills.mechanics.traps) == 1
    elif skill.counter_window:
        assert any(e.id == 'counter_ready' and e.remaining == skill.counter_window for e in game.player.effects)
    assert game.skills.cooldowns[id] > 0
    assert game.player.stats.resource <= game.player.stats.derived.max_resource
    if skill.resource_cost and not skill.resource_gain:
        assert game.player.stats.resource <= before
    game.skills.validate_build()


@pytest.mark.parametrize('id', NEW_PASSIVES)
def test_every_passive_uses_points_ranks_respec_and_equipped_hooks(id):
    class_id = next(c for c in NEW_CLASSES if id in CLASS_PASSIVES[c])
    game = Simulation(class_id, start='town', progression=Progression(10, 0))
    game.skills.execute(LearnSkill(id), in_town=True)
    for _ in range(4):
        game.skills.execute(UpgradeSkill(id), in_town=True)
    assert game.skills.skill_points == 15 and game.skills.ranks[id] == 5
    select(game, (id,))
    d = game.skills.definition(id)
    assert d.passive_modifiers or d.passive_hook
    if d.passive_hook:
        assert game.skills.mechanics.value(game.skills, d.passive_hook) == d.passive_value
        game.skills.execute(UnequipSkill(0), in_town=True)
        assert game.skills.mechanics.value(game.skills, d.passive_hook) == 0
    with pytest.raises(ValueError, match='requires level 21'):
        game.skills.execute(UpgradeSkill(id), in_town=True)
    game.skills.execute(RespecSkills(), in_town=True)
    assert id not in game.skills.ranks and game.skills.skill_points == 20


def test_combo_cap_spend_and_rejected_cast_atomicity():
    game = arena('rogue')
    select(game, ('quick_strike', 'finisher'))
    api = PlayerAPI(game.snapshot, game.commands.submit)
    assert not api.skill_ready('finisher')
    before = game.player.stats.resource
    with pytest.raises(CastRejected, match='Combo'):
        cast(game, 'finisher', target_id=1)
    assert game.player.stats.resource == before
    for _ in range(5):
        cast(game, 'quick_strike', target_id=1)
    assert api.combo_points == api.max_combo_points == 3
    with pytest.raises(CastRejected):
        cast(game, 'finisher', target_id=999)
    assert api.combo_points == 3
    events = cast(game, 'finisher', target_id=1)
    assert api.combo_points == 0 and events[0].amount >= game.player.damage * .8 * 3.25
    with pytest.raises(AttributeError):
        api.combo_points = 3


def test_poison_refresh_one_stack_final_tick_no_crit_or_rng_consumption():
    game = arena('rogue')
    select(game, ('poison_blade',))
    cast(game, 'poison_blade', target_id=1)
    game.tick(.1)
    phase = game.enemies[0].effects[0].tick_remaining
    cast(game, 'poison_blade', target_id=1)
    poison = game.enemies[0].effects[0]
    assert len(game.enemies[0].effects) == 1 and poison.tick_remaining == phase
    assert poison.remaining == 4
    # Stop enemy incoming hits to isolate the periodic damage RNG contract.
    game.enemies[0].reach = 0
    rng = game.rng.getstate()
    hp = game.enemies[0].hp
    for _ in range(40): game.tick(.1)
    assert game.enemies[0].hp == pytest.approx(hp - 4 * poison.tick_damage)
    assert game.rng.getstate() == rng and not game.enemies[0].effects
    assert all(not e.critical for e in game.damage_events)


def test_poison_passives_duration_and_refund_require_prior_poison():
    game = arena('rogue')
    select(game, ('poison_blade', 'venom_mastery', 'toxic_momentum', 'quick_strike'))
    before = game.player.stats.resource
    cast(game, 'poison_blade', target_id=1)
    assert game.player.stats.resource == before - 14
    assert game.enemies[0].effects[0].duration == pytest.approx(4.4)
    before = game.player.stats.resource
    cast(game, 'quick_strike', target_id=1)
    assert game.player.stats.resource == before - 4 + 1
    for _ in range(4): game.skills.execute(UpgradeSkill('toxic_momentum'), in_town=True)
    before = game.player.stats.resource
    cast(game, 'quick_strike', target_id=1)
    assert game.player.stats.resource == before - 4 + 2  # half-cost cap, even at rank 5


def test_traps_arming_cap_finite_lifetime_and_area_damage():
    game = arena('rogue', count=3)
    select(game, ('poison_trap', 'prepared_traps'))
    for _ in range(3):
        game.player.stats.resource = 70
        cast(game, 'poison_trap', position=(116, 100))
    assert len(game.skills.mechanics.traps) == 2
    hp = game.enemies[0].hp
    for _ in range(4): game.tick(.1)
    assert game.enemies[0].hp == hp
    game.tick(.1)
    assert not game.skills.mechanics.traps
    assert all(e.hp < e.max_hp and e.effects for e in game.enemies)
    game.player.stats.resource = 70
    cast(game, 'poison_trap', position=(50, 100))
    game.enemies.clear()
    for _ in range(70): game.tick(.1)
    assert not game.skills.mechanics.traps


@pytest.mark.parametrize('class_id,skill', [('rogue','shadowstep'), ('martial_artist','dash_strike')])
def test_mobility_rejects_walls_undiscovered_and_far_targets_atomically(class_id, skill):
    game = Simulation(class_id, start='town', progression=Progression(10, 0))
    select(game, (skill,))
    # Destination intersects a wall; no mutation of the movement code.
    terrain = game.world.terrain
    rows = [list(row) for row in terrain.tiles]
    rows[8][12] = Tile.WALL
    game.world.terrain = TileMap(terrain.width, terrain.height, terrain.tile_size, tuple(tuple(r) for r in rows))
    game.enemies = [Entity(1, 'Target', 200, 136, CharacterStats(Stats()))]
    before = game.player.view(), game.player.stats.resource
    with pytest.raises(CastRejected):
        cast(game, skill, target_id=1)
    assert (game.player.view(), game.player.stats.resource) == before
    assert skill not in game.skills.cooldowns


def test_trap_invalid_placement_and_hidden_enemy_does_not_trigger():
    game = Simulation('rogue', start='town', progression=Progression(10, 0))
    select(game, ('poison_trap',))
    terrain = game.world.terrain
    rows = [list(row) for row in terrain.tiles]
    rows[8][12] = Tile.WALL
    game.world.terrain = TileMap(terrain.width, terrain.height, terrain.tile_size, tuple(tuple(r) for r in rows))
    with pytest.raises(CastRejected):
        cast(game, 'poison_trap', position=(200, 136))
    assert not game.skills.mechanics.traps
    pos = (game.player.x, game.player.y)
    cast(game, 'poison_trap', position=pos)
    # Behind invalid geometry, deliberately inside the radius for fog regression.
    game.enemies = [Entity(1, 'Hidden', 200, 136, CharacterStats(Stats()))]
    for _ in range(10): game.tick(.1)
    assert not any(e.type == 'trap_triggered' for e in game.events.views())


def test_flow_sequence_repeat_maintenance_spender_expiry_and_spirit():
    game = arena('martial_artist')
    select(game, ('jab', 'roundhouse', 'spirit_burst', 'flowing_form'))
    game.player.stats.resource = 0
    cast(game, 'jab', target_id=1)
    assert game.skills.mechanics.flow == 1 and game.player.stats.resource == 9
    cast(game, 'jab', target_id=1)
    assert game.skills.mechanics.flow == 1 and game.player.stats.resource == 16
    cast(game, 'roundhouse')
    cast(game, 'jab', target_id=1)
    assert game.skills.mechanics.flow == 3
    game.player.stats.resource = 60
    cast(game, 'spirit_burst')
    assert game.skills.mechanics.flow == 0
    cast(game, 'jab', target_id=1)
    assert game.skills.mechanics.flow_remaining == pytest.approx(2.8)
    game.enemies.clear()
    for _ in range(28): game.tick(.1)
    assert game.skills.mechanics.flow == 0
    assert game.skills.mechanics.last_technique == ''


def test_empty_area_cast_does_not_generate_flow_or_spirit():
    game = arena('martial_artist')
    game.enemies.clear()
    before = game.player.stats.resource
    cast(game, 'roundhouse')
    assert game.skills.mechanics.flow == 0
    assert game.player.stats.resource == before - 10


def test_counter_single_window_mitigation_reaction_and_expiry():
    game = arena('martial_artist')
    select(game, ('counter', 'iron_counter'))
    cast(game, 'counter')
    enemy = game.enemies[0]
    enemy.stats.recalculate(())
    game.player.stats.recalculate(())
    enemy_hp = enemy.hp
    event = game.enemy_damage(enemy, 'physical')
    assert event.amount == pytest.approx(10 * .35 * 100 / (100 + game.player.stats.derived.armor))
    assert enemy.hp < enemy_hp and not any(e.id == 'counter_ready' for e in game.player.effects)
    event = game.enemy_damage(enemy, 'physical')
    assert event.amount == pytest.approx(10 * 100 / (100 + game.player.stats.derived.armor))
    cast(game, 'counter')
    enemy.reach = 0
    for _ in range(11): game.tick(.1)
    assert not any(e.id == 'counter_ready' for e in game.player.effects)


@pytest.mark.parametrize('id', NEW_POWERS)
def test_new_powers_extraction_application_and_exact_database_roundtrip(tmp_path, id):
    power = LEGENDARY_POWERS[id]
    app = Application.open(tmp_path/'game.db', class_id=power.class_id, log=lambda _: None)
    game = app.simulation
    item = generate_item('copper_ring', Rarity.LEGENDARY, 20, Random(5), class_id=power.class_id, power_weights=((id, 1),))
    game.items.inventory.add(item)
    app.simulation.player.x, app.simulation.player.y = (120, 104)
    game.commands.submit(SalvageItem(item.id)); app.tick()
    assert id in game.crafting.unlocked
    target = generate_item('iron_sword', Rarity.LEGENDARY, 20, Random(6), class_id=power.class_id)
    # Guarantee a different power so application actually spends its material.
    other = next(p for p in NEW_POWERS if p != id and LEGENDARY_POWERS[p].class_id == power.class_id)
    target = replace(target, legendary_power_id=other)
    game.items.inventory.add(target)
    game.commands.submit(ApplyLegendaryPower(target.id, id)); app.tick()
    assert game.items.inventory.get(target.id).legendary_power_id == id
    game.commands.submit(EquipItem(target.id)); app.tick()
    before = logical_snapshot(app.capture())
    app.close()
    loaded = Application.open(tmp_path/'game.db', log=lambda _: None)
    assert logical_snapshot(loaded.capture()) == before
    assert any(p.id == id for p in loaded.simulation.powers.active)
    loaded.close()


@pytest.mark.parametrize('name', BUILDS)
def test_six_public_build_measurements_replay_and_use_identity(name):
    kwargs = dict(group=name in ('rogue_trap','martial_spirit'), reactive=name == 'martial_counter')
    first = measure(name, **kwargs)
    assert first == measure(name, **kwargs) and first['hits'] > 0 and first['duration'] == 10
    required = {'rogue_crit':'combo_spent','rogue_poison':'poison_applications','rogue_trap':'trap_triggers',
        'martial_flurry':'multihit_count','martial_counter':'counters_triggered','martial_spirit':'flow_consumed'}[name]
    assert first[required] > 0


@pytest.mark.parametrize('class_id', NEW_CLASSES)
def test_public_api_and_manual_skill_slot_parity_and_panel_scroll(class_id, monkeypatch):
    monkeypatch.setenv('SDL_VIDEODRIVER','dummy')
    pygame.display.init(); pygame.font.init()
    try:
        game = arena(class_id)
        api = PlayerAPI(game.snapshot, game.commands.submit)
        select(game, (game.skills.skill_ids[0],))
        api.cast(game.skills.skill_ids[0], game.enemies[0].view())
        assert game.commands.drain() == (skill_slot(game.snapshot(), 0),)
        panel = BuildPanel(open=True, selected=len(game.skills.catalog)-1)
        panel.draw(pygame.Surface((480,270)), game.snapshot(), pygame.font.Font(None,12))
        assert panel.scroll > 0 and panel.selected == len(game.skills.catalog)-1
        with pytest.raises(AttributeError): api.flow = 3
        with pytest.raises(FrozenInstanceError): api.available_skills()[0].rank = 99
    finally:
        pygame.quit()


@pytest.mark.parametrize('class_id', NEW_CLASSES)
def test_create_build_equipment_script_save_quit_reload(tmp_path, class_id):
    app = Application.open(tmp_path/'save.db', class_id=class_id, log=lambda _: None)
    passive = CLASS_PASSIVES[class_id][0]
    api = PlayerAPI(app.simulation.snapshot, app.simulation.commands.submit)
    api.learn_skill(passive); api.upgrade_skill(passive); api.equip_skill(passive,3)
    app.tick()
    item = generate_item('iron_sword', Rarity.COMMON, 1, Random(1))
    app.simulation.items.inventory.add(item)
    api.equip(item.id); app.tick()
    personal = tmp_path/'personal.py'
    personal.write_bytes(b'# retained personal strategy\r\ndef update(): pass\r\n')
    before = logical_snapshot(app.capture())
    app.close()
    loaded = Application.open(tmp_path/'save.db', log=lambda _: None)
    assert logical_snapshot(loaded.capture()) == before
    assert loaded.simulation.skills.ranks[passive] == 2 and loaded.simulation.skills.slots[3] == passive
    assert personal.read_bytes() == b'# retained personal strategy\r\ndef update(): pass\r\n'
    with sqlite3.connect(tmp_path/'save.db') as db:
        assert db.execute('SELECT version FROM schema_version').fetchone()[0] == CURRENT_VERSION
    loaded.close()


@pytest.mark.parametrize('name', BUILDS)
def test_each_strategy_clears_normal_dungeon_from_valid_build(name):
    class_id, power = BUILDS[name]
    result = run_dungeon(class_id, 123, starting_state=benchmark_state(class_id,power),
        script=Path('scripts/examples')/(name+'_starter.py'))
    assert result.completed, result.events[-15:]
    assert not any('Traceback' in e for e in result.events)


@pytest.mark.parametrize('class_id', NEW_CLASSES)
@pytest.mark.parametrize('theme', ('ashen_catacombs','infernal_crypt'))
def test_new_classes_complete_abyss_trial_with_shared_rules(class_id, theme):
    result, game = campaign(class_id, theme)
    assert result['completed'], (result, tuple(game.logs)[-15:])
    assert game.world.challenges_completed == {1}


@pytest.mark.parametrize('id', NEW_POWERS)
def test_power_preparation_has_concrete_tag_or_counter_effect(id):
    power = LEGENDARY_POWERS[id]
    game = arena(power.class_id)
    item = generate_item('copper_ring', Rarity.LEGENDARY, 20, Random(9), class_id=power.class_id, power_weights=((id, 1),))
    game.items.inventory.add(item)
    game.items.execute(EquipItem(item.id, 'ring_1'), game.player)
    game.sync_powers()
    skill_id = power.skill_id or next(s for s in CLASSES[power.class_id].skills if power.required_tag in SKILLS[s].tags)
    original = SKILLS[skill_id]
    prepared = game.powers.prepare(original, game.player)
    if power.hook == 'tag_damage':
        assert prepared.damage_multiplier == pytest.approx(original.damage_multiplier * (1 + power.value))
    elif power.hook == 'poison_duration':
        assert prepared.poison_duration == original.poison_duration + 2
    elif power.hook == 'extra_hit':
        assert prepared.hits == original.hits + 1
    elif power.hook == 'trap_radius':
        assert prepared.area_of_effect == original.area_of_effect + 12
        assert prepared.trap_lifetime == original.trap_lifetime + 2
    elif power.hook == 'prime':
        select(game, (skill_id,))
        cast(game, skill_id, **({'target_id': 1} if original.targeting == 'single' else {}))
        assert any(e.id == 'power:' + id for e in game.player.effects)
    else:
        select(game, ('counter',))
        cast(game, 'counter')
        game.sync_effect_stats()
        assert any(e.id == 'power:' + id for e in game.player.effects)
        assert game.player.stats.derived.armor >= game.player.stats.base.armor + 20


@pytest.mark.parametrize('class_id', NEW_CLASSES)
@pytest.mark.parametrize('seed', (7,123))
def test_fresh_new_class_campaign_progresses_without_benchmark_equipment(class_id, seed):
    result = run_dungeon(class_id, seed, script=Path('scripts/examples/08_full_bot.py'))
    assert result.completed and result.level > 1, result.events[-15:]


def test_conditional_isolation_mobility_multihit_and_efficiency_passives():
    rogue = arena('rogue')
    select(rogue, ('quick_strike','opportunist','shadowstep','elusive_steps'))
    assert rogue.skills.mechanics.target_factor(rogue.enemies[0],rogue.enemies,rogue.skills) == 1.06
    other = Entity(2,'Neighbor',120,100,CharacterStats(Stats()))
    assert rogue.skills.mechanics.target_factor(rogue.enemies[0],[*rogue.enemies,other],rogue.skills) == 1
    cast(rogue,'shadowstep',target_id=1); rogue.sync_effect_stats()
    assert any(e.id == 'mobility_passive' for e in rogue.player.effects)
    rogue.skills.execute(UnequipSkill(3),in_town=True)
    rogue.reset_mechanics(); rogue.sync_effect_stats()
    assert not any(e.id == 'mobility_passive' for e in rogue.player.effects)
    martial = arena('martial_artist')
    select(martial,('jab','flurry','thousand_hands','spirit_discipline'))
    martial.player.stats.resource = 0
    cast(martial,'jab',target_id=1)
    assert martial.player.stats.resource == 10
    martial.player.stats.resource = 30
    cast(martial,'flurry',target_id=1)
    assert martial.player.stats.resource == pytest.approx(30-18+2+1.5)


def test_trap_views_and_status_views_are_detached_and_frozen():
    game = arena('rogue')
    select(game,('poison_trap','poison_blade'))
    api = PlayerAPI(game.snapshot,game.commands.submit)
    cast(game,'poison_trap',position=(116,100))
    view = api.traps()[0]
    with pytest.raises(FrozenInstanceError): view.remaining = 100
    cast(game,'poison_blade',target_id=1)
    effect = game.snapshot().enemies[0].effects[0]
    assert effect.tick_damage > 0 and effect.tick_interval == 1
    with pytest.raises(FrozenInstanceError): effect.tick_damage = 100
    game.tick(.1)
    assert view.remaining == 6 and effect.remaining == 4
