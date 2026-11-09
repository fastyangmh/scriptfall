"""Reproducible gem economics and controlled single-cast combat measurements.

Definition coefficients are not sustained DPS. Combat fixtures have no equipment,
passives, critical hits, enemy armor, or resource starvation. They establish
mechanical tradeoffs, not campaign difficulty or subjective build quality.
"""
import argparse
from collections import Counter
from dataclasses import asdict, replace
import json
from math import acos, ceil, pi
from pathlib import Path

from scriptfall.game.classes import CLASSES
from scriptfall.game.commands import CastSkill, LearnSkill, UpgradeSkill
from scriptfall.game.combat.effects import StatusEffect
from scriptfall.game.gems import BOARD_SIZE, BRIDGE_ID, SUPPORTS, GemBoard, gem_shape, gem_tags
from scriptfall.game.models import Entity
from scriptfall.game.progression import Progression
from scriptfall.game.simulation import Simulation
from scriptfall.game.skills import EXPANSION_ACTIVES, SKILLS, Targeting
from scriptfall.game.stats import CharacterStats, Stats
from tools.source_identity import environment_identity, source_identity

RANKS = (1, 5, 10)
VARIANTS = ('base', 'bent', 'compact', 'bulky')
ROOT = Path(__file__).resolve().parents[1]


def _placements(board, gem_id, learned):
    for rotation in range(4):
        for y in range(BOARD_SIZE):
            for x in range(BOARD_SIZE):
                try:
                    yield board.place(gem_id, x, y, rotation, learned=learned)
                except ValueError:
                    continue


def support_board(class_id, skill_id, support=None):
    """An initialized inventory, arranged by ordinary ownership/placement rules."""
    board = GemBoard.from_legacy(class_id, (skill_id,))
    if support is None:
        return board
    needs_prism = SUPPORTS[support].class_id not in (None, class_id)
    stock = {support: 1, **({BRIDGE_ID: 1} if needs_prism else {})}
    board = replace(board, stock=tuple(stock.items()))
    for linked in _placements(board, support, (skill_id,)):
        if not needs_prism:
            if support in linked.links(skill_id):
                return linked
        else:
            for bridged in _placements(linked, BRIDGE_ID, (skill_id,)):
                if support in bridged.links(skill_id):
                    return bridged
    raise ValueError(f'No linked fixture for {class_id}/{skill_id}/{support}')


def compatible_supports(skill_id):
    tags = gem_tags(skill_id)
    return tuple(key for key, support in SUPPORTS.items()
                 if key != BRIDGE_ID and support.required_tag in tags)


def _footprint(board):
    return sum(len(board.shape(p.gem_id, p.rotation)) for p in board.placements)


def definition_facts(skill):
    """Keep conditions visible instead of collapsing every skill into a DPS score."""
    direct = (skill.damage + 100 * skill.damage_multiplier) * skill.hits
    return dict(cooldown=skill.cooldown, resource_cost=skill.resource_cost,
                nominal_direct_damage_at_100_attack=direct,
                targeting=skill.targeting, range=skill.range,
                outer_radius=skill.area_of_effect,
                inner_radius=skill.area_of_effect * skill.inner_radius_ratio,
                radial_area_per_center=(pi * skill.area_of_effect ** 2 * (1 - skill.inner_radius_ratio ** 2)
                                        if skill.area_of_effect and skill.targeting != Targeting.DIRECTION else None),
                direction_sector_area=(acos(skill.cone_cosine) * skill.range ** 2
                                       if skill.targeting == Targeting.DIRECTION else None),
                cone_cosine=skill.cone_cosine if skill.targeting == Targeting.DIRECTION else None,
                hits=skill.hits, chain_jumps=skill.chain_jumps,
                extra_projectiles=skill.extra_projectiles,
                burn_duration=skill.burn_duration, burn_per_second_at_100_attack=100 * skill.burn_multiplier,
                poison_duration=skill.poison_duration, poison_per_second_at_100_attack=100 * skill.poison_multiplier,
                requires_flow=skill.flow_spender, requires_combo=skill.combo_spender,
                required_status=skill.required_status, status_bonus=skill.status_bonus,
                close_range=skill.close_range, spacing_threshold=skill.spacing_threshold,
                summon_type=skill.summon_type, summon_power=skill.summon_power,
                resource_gain=skill.resource_gain, resource_restore=skill.resource_restore,
                movement_distance=skill.movement_distance, slow_duration=skill.slow_duration,
                slow_multiplier=skill.slow_multiplier, buff_duration=skill.buff_duration,
                buff_modifiers=[asdict(m) for m in skill.buff_modifiers],
                trap_lifetime=skill.trap_lifetime, guard_duration=skill.guard_duration,
                zone_duration=skill.zone_duration, counter_window=skill.counter_window,
                passive_hook=skill.passive_hook, passive_value=skill.passive_value,
                passive_modifiers=[asdict(m) for m in skill.passive_modifiers])


def catalog_measurements():
    owners = {}
    for class_id, definition in CLASSES.items():
        for skill_id in (*definition.active_skills, *definition.passives):
            owners.setdefault(skill_id, []).append(class_id)
    result = []
    for skill_id, classes in sorted(owners.items()):
        skill = SKILLS[skill_id]
        links = []
        for support in compatible_supports(skill_id):
            board = support_board(classes[0], skill_id, support)
            links.append(dict(support=support, uses_prism=any(p.gem_id == BRIDGE_ID for p in board.placements),
                              occupied_cells=_footprint(board), layout=board.layout_dict(),
                              ranks={str(rank): definition_facts(board.effective(skill.at_rank(rank)))
                                     for rank in RANKS}))
        result.append(dict(skill_id=skill_id, name=skill.name, classes=classes, category=skill.category,
                           tags=sorted(gem_tags(skill_id)), unlock_level=skill.unlock_level,
                           cells={variant: len(gem_shape(skill_id, variant=variant)) for variant in VARIANTS},
                           ranks={str(rank): definition_facts(skill.at_rank(rank)) for rank in RANKS},
                           single_supports=links))
    return result


def _learn(game, skill_id, rank):
    if skill_id not in game.skills.ranks:
        game.skills.execute(LearnSkill(skill_id), in_town=True)
    while game.skills.ranks[skill_id] < rank:
        game.skills.execute(UpgradeSkill(skill_id), in_town=True)


def _extra_skill(board, skill_id, learned):
    return next(_placements(board, skill_id, learned))


def _target_positions(skill, *, count, condition):
    # Ring and trap targets adapt to the linked footprint. Report the positions;
    # this isolates hit economics and does not pretend to measure encounter density.
    if skill.id == 'rime_halo':
        r = skill.area_of_effect * .75
        offsets = ((r, 0), (0, r), (-r, 0), (0, -r))
    elif skill.id == 'vesper_ring':
        r = skill.area_of_effect * .75
        offsets = ((60 + r, 0), (60, r), (60 - r, 0), (60, -r))
    elif skill.id == 'gall_bloom':
        r = skill.area_of_effect * .5
        offsets = ((20, 0), (20 + r, 0), (20, r), (20 - r, 0))
    elif skill.id == 'lantern_concord':
        offsets = ((20, 0), (25, 0), (20, 5), (15, 0))
    elif skill.id == 'veil_needle':
        distance = 15 if condition == 'close' else 40
        offsets = ((distance, 0), (distance + 5, 0), (distance + 10, 0), (distance + 15, 0))
    elif skill.id == 'crater_fist':
        distance = 15 if condition == 'close' else 30
        offsets = ((distance, 0), (distance, 5), (distance, -5), (distance + 5, 0))
    else:
        offsets = ((18, 0), (48, 0), (78, 0), (108, 0))
    return tuple((100 + x, 100 + y) for x, y in offsets[:count])


def combat_measurement(class_id, *, rank=1, support=None, targets=1, condition='ordinary'):
    """One accepted cast, then ordinary ticks until its delayed damage expires."""
    skill_id = EXPANSION_ACTIVES[class_id]
    game = Simulation(class_id, seed=63, progression=Progression(40))
    _learn(game, skill_id, rank)
    board = support_board(class_id, skill_id, support)
    companion = 'jab' if class_id == 'martial_artist' else 'summon_guard' if class_id == 'summoner' else None
    if companion:
        board = _extra_skill(board, companion, game.skills.ranks)
    game.skills.set_board(board)
    game.player.x, game.player.y = 100, 100
    game.player.stats = CharacterStats(Stats(max_health=10000, max_resource=1000,
                                           attack_power=100, movement_speed=0))
    skill = game.skills.definition(skill_id)
    positions = _target_positions(skill, count=targets, condition=condition)
    game.enemies = [Entity(i, f'Target {i}', *position,
                           CharacterStats(Stats(max_health=100000, attack_power=0, movement_speed=0)), reach=0)
                    for i, position in enumerate(positions, 1)]
    setup = []
    if class_id == 'martial_artist':
        game._command(CastSkill('jab', target_id=1))
        if game.skills.mechanics.flow != 1:
            raise RuntimeError('The fixture did not earn Flow with Jab')
        setup.append('One successful Jab generates one Flow; Jab damage/cost excluded below')
    elif class_id == 'summoner':
        game._command(CastSkill('summon_guard'))
        if len(game.minions.owned) != 1:
            raise RuntimeError('The fixture did not summon a guard')
        minion = game.minions.owned[0]
        radius = skill.area_of_effect * .5
        positions = tuple((minion.actor.x + x, minion.actor.y + y)
                          for x, y in ((radius, 0), (0, radius), (-radius, 0), (0, -radius))[:targets])
        for enemy, position in zip(game.enemies, positions):
            enemy.x, enemy.y = position
        setup.append(dict(action='One successful summon_guard; summon cost excluded below',
                          summon_position=(minion.actor.x, minion.actor.y)))
    if condition == 'slowed':
        for enemy in game.enemies:
            enemy.effects.append(StatusEffect('frost_slow', 10, 0, 10, .65))
        setup.append('Initialized frost_slow status, not a free combat action')
    resource_before = game.player.stats.resource
    health_before = {enemy.id: enemy.hp for enemy in game.enemies}
    damage_start = len(game.damage_events)
    selectors = {}
    if skill.targeting == Targeting.SINGLE:
        selectors['target_id'] = 1
    elif skill.targeting == Targeting.DIRECTION:
        selectors['direction'] = (1, 0)
    elif skill.targeting == Targeting.POSITION:
        selectors['position'] = (160, 100) if skill_id == 'vesper_ring' else (120, 100)
    previous_casts = game.events.count('skill_cast')
    game._command(CastSkill(skill_id, **selectors))
    if game.events.count('skill_cast') != previous_casts + 1:
        raise RuntimeError(f'{skill_id} was not cast: {tuple(game.logs)[-1:]}')
    cost = resource_before - game.player.stats.resource
    cooldown = game.skills.cooldowns[skill_id]
    immediate = sum(health_before[e.id] - e.hp for e in game.enemies)
    duration = max(skill.burn_duration, skill.poison_duration)
    ticks = ceil((duration + (.6 if skill.trap_lifetime else 0)) / .1) + 2 if duration else 0
    for _ in range(ticks):
        game.tick(.1)
    hits = tuple(event for event in list(game.damage_events)[damage_start:] if event.source_id == 0)
    damage_by_target = {e.id: health_before[e.id] - e.hp for e in game.enemies}
    total = sum(damage_by_target.values())
    if total <= 0 or any(event.critical for event in hits):
        raise RuntimeError(f'Invalid controlled damage result for {skill_id}')
    return dict(class_id=class_id, skill_id=skill_id, rank=rank, support=support,
                condition=condition, target_count=targets, target_positions=positions,
                setup=setup, layout=board.layout_dict(), occupied_cells=_footprint(board),
                resource_spent=cost, cooldown=cooldown, immediate_damage=immediate,
                delayed_damage=total-immediate, total_damage=total,
                damage_per_resource=total / cost if cost else None,
                targets_hit=sum(value > 0 for value in damage_by_target.values()),
                damage_by_target=damage_by_target, player_hit_events=len(hits),
                observation_seconds=ticks * .1, status='passed')


def combat_matrix():
    rows = []
    def measure(class_id, **case):
        try:
            rows.append(combat_measurement(class_id, **case))
        except Exception as error:
            rows.append(dict(class_id=class_id, skill_id=EXPANSION_ACTIVES[class_id],
                             **case, status='failed', error=f'{type(error).__name__}: {error}'))

    for class_id, skill_id in EXPANSION_ACTIVES.items():
        for rank in (1, 10):
            for support in (None, *compatible_supports(skill_id)):
                for targets in (1, 4):
                    measure(class_id, rank=rank, support=support, targets=targets)
            for condition in (('slowed',) if class_id == 'ranger' else
                              ('close',) if class_id in ('barbarian', 'assassin') else ()):
                for targets in (1, 4):
                    measure(class_id, rank=rank, targets=targets, condition=condition)
    return rows


def report():
    before = source_identity(ROOT)
    catalog = catalog_measurements()
    combat = combat_matrix()
    after = source_identity(ROOT)
    return dict(schema_version=1, fixture=dict(
                    level=40, attack_power=100, critical_chance=0, armor=0, enemy_health=100000,
                    initial_resource=1000, seed=63, simulation_step=.1,
                    equipment='none', passives='none', talents='none',
                    positioning='targets inside the linked area, explicit positions retained',
                    scope='initialized single casts; not sustained DPS, natural progression or human balance acceptance'),
                environment=environment_identity(ROOT), source_identity=before,
                final_source_identity=after, source_unchanged=before == after,
                counts=dict(skills=len(catalog), categories=dict(Counter(row['category'] for row in catalog)),
                            single_support_layouts=sum(len(row['single_supports']) for row in catalog),
                            combat_cases=len(combat), failed_cases=sum(row['status'] != 'passed' for row in combat)),
                catalog=catalog,
                support_catalog=[dict(gem_id=key, **asdict(support),
                                      cells={variant: len(gem_shape(key, variant=variant)) for variant in VARIANTS})
                                 for key, support in SUPPORTS.items()], combat=combat,
                status=('source_changed' if before != after else
                        'failed' if any(row['status'] != 'passed' for row in combat) else 'passed'))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path, help='New JSON receipt under build/validation/')
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Output already exists; retain earlier measurements')
    args.output.parent.mkdir(parents=True, exist_ok=True)
    result = report()
    with args.output.open('x') as stream:
        json.dump(result, stream, indent=2)
        stream.write('\n')
    print(json.dumps(dict(status=result['status'], counts=result['counts'], output=str(args.output))))
    return 0 if result['status'] == 'passed' else 1


if __name__ == '__main__':
    raise SystemExit(main())
