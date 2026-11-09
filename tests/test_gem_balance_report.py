"""Measurement regressions: setup actions and delayed damage must not inflate scores."""
import pytest
from math import pi

from tools.gem_balance import combat_measurement, combat_matrix, definition_facts, support_board
from scriptfall.game.gems import BRIDGE_ID
from scriptfall.game.skills import SKILLS


def test_measurements_separate_initial_hits_and_completed_damage_over_time():
    burn = combat_measurement('warrior')
    trap = combat_measurement('rogue')
    assert (burn['immediate_damage'], burn['delayed_damage']) == pytest.approx((95, 36))
    assert (trap['immediate_damage'], trap['delayed_damage']) == pytest.approx((0, 193))
    assert trap['observation_seconds'] >= 4.5
    assert trap['player_hit_events'] == 5  # One armed burst and four poison ticks.


def test_flow_measurement_excludes_the_real_generator_cast_from_damage_and_cost():
    row = combat_measurement('martial_artist')
    assert row['setup'] and row['player_hit_events'] == 1
    assert row['total_damage'] == pytest.approx(108)
    assert row['resource_spent'] == pytest.approx(18)
    assert {p['gem_id'] for p in row['layout']['placements']} == {'jab', 'thunder_relay'}


def test_summon_measurement_uses_real_summon_center_with_concentrated_radius():
    row = combat_measurement('summoner', support='focus_link', targets=4)
    assert row['setup'][0]['summon_position'] != (100, 100)
    assert row['targets_hit'] == row['player_hit_events'] == 4
    assert row['total_damage'] == pytest.approx(500)
    assert row['resource_spent'] == pytest.approx(21)


def test_cross_class_support_measurement_pays_for_a_real_adjacent_prism():
    board = support_board('assassin', 'veil_needle', 'fork_link')
    assert BRIDGE_ID in {p.gem_id for p in board.placements}
    assert board.links('veil_needle') == ('fork_link',)
    assert not board.remove(BRIDGE_ID).links('veil_needle')


def test_matrix_retains_failed_cases_without_silently_reducing_coverage(monkeypatch):
    def fail(class_id, **case):
        raise RuntimeError('controlled fixture failure')
    monkeypatch.setattr('tools.gem_balance.combat_measurement', fail)
    rows = combat_matrix()
    assert {row['class_id'] for row in rows} == {
        'warrior', 'ranger', 'mage', 'rogue', 'martial_artist',
        'summoner', 'knight', 'barbarian', 'assassin'}
    assert all(row['status'] == 'failed' and 'controlled fixture failure' in row['error'] for row in rows)


def test_geometric_report_distinguishes_ring_area_from_a_direction_sector():
    ring = definition_facts(SKILLS['rime_halo'])
    cone = definition_facts(SKILLS['crater_fist'])
    assert ring['radial_area_per_center'] == pytest.approx(pi * (48 ** 2 - 24 ** 2))
    assert ring['direction_sector_area'] is None
    assert cone['radial_area_per_center'] is None
    assert cone['direction_sector_area'] == pytest.approx(pi * 40 ** 2 / 3)
