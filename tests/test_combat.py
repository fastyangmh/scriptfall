"""Headless tests of combat rules, targeting and the public command boundary."""
from dataclasses import FrozenInstanceError
from math import hypot
from pathlib import Path
from random import Random

import pytest
import scriptfall
from scriptfall.game.classes import CLASSES
from scriptfall.game.commands import Attack, CastSkill
from scriptfall.game.combat.damage import DamageRequest, calculate_damage
from scriptfall.game.combat.targeting import select_targets
from scriptfall.game.simulation import STEP, Simulation
from scriptfall.game.skills import DamageType, SKILLS
from scriptfall.game.stats import CharacterStats, StatModifier, Stats, calculate_stats
from scriptfall.scripting.api import PlayerAPI, WorldAPI
from scriptfall.scripting.runtime import ScriptRuntime
from scriptfall.ui.input import skill_slot


def setup_arena(class_id: str, positions: tuple[tuple[float, float], ...]) -> Simulation:
    game = Simulation(class_id, seed=123)
    game.player.x, game.player.y = 100, 100
    game.player.stats.recalculate((StatModifier('critical_chance', percent=-1),))
    for enemy, (x, y) in zip(game.enemies, positions):
        enemy.x, enemy.y = x, y
        enemy.stats.recalculate((StatModifier('movement_speed', percent=-1),))
    game.enemies = game.enemies[:len(positions)]
    return game


def test_skill_views_stay_fresh_after_build_level_and_cooldown_changes():
    from scriptfall.game.commands import UpgradeSkill, UnequipSkill, EquipSkill, RespecSkills
    from scriptfall.game.skills import SkillView, rank_requirement, rank_point_cost

    for class_id in CLASSES:
        book = Simulation(class_id, start='town').skills

        def check():
            expected = tuple(SkillView(book.definition(s), book.cooldowns.get(s, 0),
                book.level >= SKILLS[s].unlock_level, book.ranks.get(s, 0),
                book.slots.index(s) if s in book.slots else None,
                book._rank_definition(s, book.ranks.get(s, 0) + 1)
                if book.ranks.get(s, 0) < SKILLS[s].max_rank else None,
                socketed=s in book.equipped_ids, next_rank_level=rank_requirement(SKILLS[s], book.ranks.get(s, 0)+1),
                next_rank_cost=rank_point_cost(book.ranks.get(s, 0)+1),
                upgrade_reason=(f'Requires level {rank_requirement(SKILLS[s], book.ranks.get(s, 0)+1)}'
                    if book.level < rank_requirement(SKILLS[s],book.ranks.get(s,0)+1) else
                    'Insufficient skill points' if book.skill_points < rank_point_cost(book.ranks.get(s,0)+1) else ''))
                for s in book.catalog)
            assert book.catalog_views() == expected
            assert book.views() == tuple(next(v for v in expected if v.id == s)
                for s in book.equipped_ids)

        old = book.catalog_views()
        check()
        first = book.skill_ids[0]
        book.cooldowns[first] = 1.25
        check()
        book.advance(.25)
        check()
        assert old[0].remaining_cooldown == 0
        book.execute(UpgradeSkill(first), in_town=True)
        check()
        assert old[0].rank == 1
        book.execute(UnequipSkill(0), in_town=True)
        check()
        book.execute(EquipSkill(first, 3), in_town=True)
        check()
        book.execute(RespecSkills(), in_town=True)
        check()
        book.level = 10
        check()
        book.cooldowns.clear()
        check()


@pytest.mark.parametrize('class_id,health,resource,speed,primary,skills', [
    ('warrior', 100, 60, 85, 'strength', ('slash', 'whirlwind')),
    ('ranger', 85, 80, 100, 'dexterity', ('basic_shot', 'multishot')),
    ('mage', 70, 100, 85, 'intelligence', ('fireball', 'frost_nova')),
])
def test_classes(class_id, health, resource, speed, primary, skills):
    game = Simulation(class_id)
    definition = CLASSES[class_id]
    assert definition.primary_stat == primary
    assert game.player.max_hp == health
    assert game.player.stats.resource == resource
    assert game.player.speed == speed
    assert tuple(s.id for s in game.snapshot().skills) == skills
    assert game.player.damage == 15


def test_stat_derivation_and_future_modifiers():
    base = Stats(strength=10, attack_power=10, movement_speed=80)
    result = calculate_stats(base, 'strength', (
        StatModifier('strength', flat=10, percent=0.5),
        StatModifier('attack_power', flat=5, percent=0.2),
        StatModifier('movement_speed', percent=0.1),
    ))
    assert result.strength == 30
    assert result.attack_power == 36  # (10 + 5 + 30 * 0.5) * 1.2
    assert result.movement_speed == 88
    assert base.attack_power == 10


def test_stat_cache_distinguishes_base_primary_and_modifiers():
    base = Stats(strength=10, dexterity=20)
    modifiers = (StatModifier('strength', flat=4),)
    assert calculate_stats(base, 'strength', modifiers).attack_power == 12
    assert calculate_stats(base, 'dexterity', modifiers).attack_power == 15
    assert calculate_stats(base, 'strength', (StatModifier('strength', flat=8),)).attack_power == 14
    assert calculate_stats(Stats(strength=20), 'strength', modifiers).attack_power == 17
    assert calculate_stats(base, 'strength', modifiers).attack_power == 12
    for _ in range(2):
        with pytest.raises(ValueError, match='Unknown stat'):
            calculate_stats(base, 'strength', (StatModifier('unknown'),))


def test_vitals_clamp_after_recalculation():
    stats = CharacterStats(Stats(max_health=100, max_resource=50))
    stats.recalculate((StatModifier('max_health', flat=-60), StatModifier('max_resource', flat=-40)))
    assert stats.health == 40
    assert stats.resource == 10
    stats.recalculate(())
    assert stats.health == 40  # Recalculation does not heal.
    assert stats.resource == 10


@pytest.mark.parametrize('modifier', [StatModifier('bogus'), StatModifier('armor', flat=float('nan'))])
def test_invalid_modifiers_rejected(modifier):
    with pytest.raises(ValueError):
        calculate_stats(Stats(), 'strength', (modifier,))


def test_stat_limits():
    result = calculate_stats(Stats(), 'strength', (
        StatModifier('critical_chance', flat=5), StatModifier('armor', flat=-100),
        StatModifier('attack_speed', percent=-2), StatModifier('max_health', flat=-100),
    ))
    assert result.critical_chance == 1
    assert result.armor == 0
    assert result.attack_speed == 0.1
    assert result.max_health == 1


@pytest.mark.parametrize('damage_type,expected', [(DamageType.PHYSICAL, 10), (DamageType.FIRE, 20), (DamageType.COLD, 20)])
def test_damage_pipeline(damage_type, expected):
    event = calculate_damage(DamageRequest(0, 1, damage_type, 5, 1.5),
                             Stats(attack_power=10), Stats(armor=100), Random(0))
    assert event.amount == expected
    assert not event.critical
    assert event.damage_type == damage_type


def test_crit_determinism_and_multiplier():
    attacker = Stats(attack_power=10, critical_chance=0.5, critical_damage=2)
    request = DamageRequest(0, 1, DamageType.FIRE, 0)
    first = calculate_damage(request, attacker, Stats(), Random(1))
    repeat = calculate_damage(request, attacker, Stats(), Random(1))
    assert first == repeat
    assert first.critical and first.amount == 20
    other = calculate_damage(request, attacker, Stats(), Random(0))
    assert not other.critical and other.amount == 10


def test_cooldown_consumption_rejection_and_simulation_time():
    game = setup_arena('warrior', ((125, 100),))
    game.commands.submit(CastSkill('whirlwind'))
    game.tick()
    assert game.player.stats.resource == 40
    assert game.skills.cooldowns['whirlwind'] == 3
    hp = game.enemies[0].hp
    game.commands.submit(CastSkill('whirlwind'))
    game.tick()
    assert game.enemies[0].hp == hp
    assert 'cooldown' in game.logs[-1]
    for _ in range(178):
        game.tick()
    assert game.skills.cooldowns['whirlwind'] == pytest.approx(STEP)
    game.tick()
    assert PlayerAPI(game.snapshot, game.commands.submit).skill_ready('whirlwind')
    assert game.player.stats.resource == pytest.approx(55)


def test_attack_speed_changes_skill_cooldown():
    game = setup_arena('warrior', ((110, 100),))
    game.player.stats.recalculate((StatModifier('attack_speed', flat=1),))
    game.commands.submit(CastSkill('slash', 1))
    game.tick()
    assert game.skills.cooldowns['slash'] == 0.3


def test_insufficient_resource_no_cost_no_damage_no_cooldown():
    game = setup_arena('mage', ((140, 100),))
    game.player.stats.resource = 0
    game.commands.submit(CastSkill('frost_nova'))
    game.tick()
    assert game.enemies[0].hp == 40
    assert game.player.stats.resource == pytest.approx(10 * STEP)
    assert 'insufficient resource' in game.logs[-1]
    assert 'frost_nova' not in game.skills.cooldowns


@pytest.mark.parametrize('command,message', [
    (CastSkill('slash', 1), 'out of range'),
    (CastSkill('slash', 999), 'invalid target'),
    (CastSkill('slash'), 'target required'),
    (CastSkill('fireball', 1), 'unlearned'),
    (CastSkill('slash', 1, position=(100, 100)), 'ambiguous'),
    (CastSkill('slash', direction=(1, 0)), 'unsupported'),
])
def test_cast_rejections_leave_state_unchanged(command, message):
    game = setup_arena('warrior', ((200, 100),))
    game.commands.submit(command)
    game.tick()
    assert game.enemies[0].hp == 40
    assert not game.skills.cooldowns
    assert game.player.stats.resource == 60
    assert message in game.logs[-1]


def test_dead_actor_and_target_rejected():
    game = setup_arena('mage', ((140, 100),))
    game.enemies[0].hp = 0
    game.commands.submit(CastSkill('fireball', 1))
    game.tick()
    assert 'invalid target' in game.logs[-1]
    game.player.hp = 0
    game.commands.submit(CastSkill('frost_nova'))
    game.tick()
    assert 'player is dead' in game.logs[-1]
    assert not game.skills.cooldowns


def test_whirlwind_multiple_targets_and_radius():
    game = setup_arena('warrior', ((125, 100), (100, 140), (146, 100)))
    game.commands.submit(CastSkill('whirlwind'))
    game.tick()
    assert [e.hp for e in game.enemies] == [17.5, 17.5, 40]
    assert len(game.damage_events) == 2


def test_multishot_cone_direction_and_range():
    game = setup_arena('ranger', ((130, 100), (130, 110), (80, 100)))
    game.commands.submit(CastSkill('multishot', direction=(10, 0)))
    game.tick()
    assert [e.hp for e in game.enemies] == [28, 28, 40]
    game.enemies[0].x = 261
    selected = select_targets(SKILLS['multishot'], CastSkill('multishot', direction=(1, 0)),
                              game.player, game.enemies)
    assert [e.id for e in selected] == [2]
    aimed = select_targets(SKILLS['multishot'], CastSkill('multishot', target_id=2),
                           game.player, game.enemies)
    assert [e.id for e in aimed] == [2]


@pytest.mark.parametrize('direction', [(0, 0), (float('nan'), 1), (float('inf'), 0)])
def test_bad_directions_rejected(direction):
    game = setup_arena('ranger', ((130, 100),))
    game.commands.submit(CastSkill('multishot', direction=direction))
    game.tick()
    assert 'invalid direction' in game.logs[-1]
    assert game.enemies[0].hp == 40
    assert game.player.stats.resource == 80


@pytest.mark.parametrize('magnitude', [1e308, 1.7e308, 5e-324])
def test_cone_cast_keeps_aim_and_hits_for_extreme_finite_directions(magnitude):
    def hit_points(scale):
        game = setup_arena('ranger', ((120, 120), (85, 85)))
        game.commands.submit(CastSkill('multishot', direction=(scale, scale)))
        game.tick()
        return tuple(e.hp for e in game.enemies)

    assert hit_points(magnitude) == hit_points(1.0) == (28, 40)


def test_fireball_single_and_position_splash():
    game = setup_arena('mage', ((140, 100), (150, 100), (160, 100)))
    game.commands.submit(CastSkill('fireball', target_id=1))
    game.tick()
    assert [e.hp for e in game.enemies] == [25, 25, 40]
    game.skills.cooldowns.clear()
    game.commands.submit(CastSkill('fireball', position=(155, 100)))
    game.tick()
    assert [e.hp for e in game.enemies] == [25, 10, 25]


@pytest.mark.parametrize('position,reason', [((float('nan'), 0), 'invalid position'), ((300, 100), 'out of range')])
def test_fireball_position_rejected(position, reason):
    game = setup_arena('mage', ((140, 100),))
    game.commands.submit(CastSkill('fireball', position=position))
    game.tick()
    assert reason in game.logs[-1]
    assert game.player.stats.resource == 100
    assert game.enemies[0].hp == 40


def test_frost_nova_aoe_self_effect_and_expiration():
    game = setup_arena('mage', ((140, 100), (100, 145), (156, 100)))
    game.commands.submit(CastSkill('frost_nova', target_self=True))
    game.tick()
    assert [e.hp for e in game.enemies] == [28, 28, 40]
    effect = game.enemies[0].effects[0]
    assert (effect.id, effect.source, effect.duration, effect.remaining) == ('frost_slow', 0, 2, 2)
    frozen = game.snapshot().enemies[0].effects[0]
    with pytest.raises(FrozenInstanceError):
        frozen.remaining = 0
    game.enemies[0].stats.recalculate(())
    before = game.enemies[0].x
    game.tick()
    assert before - game.enemies[0].x == pytest.approx(24 * 0.4 * STEP)
    assert frozen.remaining == 2
    for _ in range(119):
        game.tick()
    assert not game.enemies[0].effects
    assert game.enemies[0].hp == 28
    before = hypot(game.enemies[0].x - game.player.x, game.enemies[0].y - game.player.y)
    game.tick()
    after = hypot(game.enemies[0].x - game.player.x, game.enemies[0].y - game.player.y)
    assert before - after == pytest.approx(24 * STEP)


def test_slow_refresh_does_not_stack():
    game = setup_arena('mage', ((140, 100),))
    game.commands.submit(CastSkill('frost_nova'))
    game.tick()
    game.skills.cooldowns.clear()
    game.commands.submit(CastSkill('frost_nova'))
    game.tick()
    assert len(game.enemies[0].effects) == 1
    assert game.enemies[0].effects[0].remaining == 2


@pytest.mark.parametrize('class_id', ['warrior', 'ranger', 'mage'])
def test_manual_api_equivalent_skills_and_immutable_views(class_id):
    game = setup_arena(class_id, ((110, 100),))
    player = PlayerAPI(game.snapshot, game.commands.submit)
    world = WorldAPI(game.snapshot)
    assert player.class_name == CLASSES[class_id].name
    assert player.resource_name == CLASSES[class_id].resource_name
    assert player.resource == player.max_resource
    primary, secondary = player.skills()
    enemy = world.nearest_enemy()
    player.cast(primary.id, enemy)
    assert game.commands.drain() == (skill_slot(game.snapshot(), 0),)
    if class_id == 'ranger':
        player.cast(secondary.id, direction=(10, 0))
        manual = skill_slot(game.snapshot(), 1, aim=(110, 100))
    else:
        player.cast(secondary.id)
        manual = skill_slot(game.snapshot(), 1)
    assert game.commands.drain() == (manual,)
    assert world.enemies_in_range(5) == ()
    assert world.enemies_in_range(10) == (enemy,)
    assert not player.skill_ready('unknown')
    with pytest.raises(ValueError):
        player.cooldown('unknown')
    with pytest.raises(FrozenInstanceError):
        primary.definition.damage = 100
    player.cast(primary.id, enemy)
    game.tick()
    assert not player.skill_ready(primary.id)
    assert player.cooldown(primary.id) == 0.6
    assert primary.remaining_cooldown == 0


def test_manual_position_and_self_match_api():
    game = Simulation('mage')
    player = PlayerAPI(game.snapshot, game.commands.submit)
    player.cast('fireball', position=(100, 100))
    player.cast('frost_nova', target_self=True)
    assert game.commands.drain() == (skill_slot(game.snapshot(), 0, (100, 100)),
                                     skill_slot(game.snapshot(), 1, (100, 100)))


@pytest.mark.parametrize('class_id', ['warrior', 'ranger', 'mage'])
def test_basic_attack_and_explicit_cast_share_cooldown(class_id):
    game = setup_arena(class_id, ((110, 100),))
    primary = game.skills.skill_ids[0]
    game.commands.submit(CastSkill(primary, 1))
    game.commands.submit(Attack(1))
    game.tick()
    assert game.enemies[0].hp == 25
    assert len([e for e in game.damage_events if e.source_id == 0]) == 1


@pytest.mark.parametrize('class_id', ['warrior', 'ranger', 'mage'])
def test_public_example_script_defeats_room(class_id):
    game = Simulation(class_id, seed=123)
    scriptfall.bind(game)
    runtime = ScriptRuntime(Path('scripts/player.py'), game.logs.append)
    for tick in range(1800):
        if tick % 6 == 0:
            runtime.update()
        game.tick()
    assert not game.snapshot().enemies
    assert game.player.hp > 0
    assert not any('rejected' in message for message in game.logs)
    assert not any('Error:' in message for message in game.logs)
    assert game.player.stats.resource >= 0


def test_combat_seed_replays_identically():
    games = [Simulation('ranger', seed=42) for _ in range(2)]
    for game in games:
        for _ in range(1200):
            enemy = WorldAPI(game.snapshot).nearest_enemy()
            if enemy:
                game.commands.submit(Attack(enemy.id))
            game.tick()
    assert games[0].snapshot() == games[1].snapshot()
    assert games[0].damage_events == games[1].damage_events


def test_persistent_basic_attack_resource_failure_is_logged():
    game = setup_arena('mage', ((140, 100),))
    game.player.stats.resource = 0
    game.commands.submit(Attack(1))
    game.tick()
    assert 'insufficient resource' in game.logs[-1]
    assert game.enemies[0].hp == 40
    count = len(game.logs)
    game.tick()
    assert len(game.logs) == count  # Persistent rejection does not flood the log.
