"""Matched-work costs require complete, comparable and internally consistent receipts."""
from copy import deepcopy

import pytest

from tools.compare_runtime_work import ABBA, METRICS, PHASES, compare, sample
from tools.density_scenarios import THEMES


@pytest.fixture
def receipts():
    runs = []
    for side in ABBA:
        source = ('a' if side == 'baseline' else 'b') * 64
        rows = []
        for theme in THEMES:
            raw = {p: [.001] * (100 if p.startswith('callback') else 600) for p in PHASES}
            rows.append(dict(theme=theme, states=['c' * 64], raw_seconds=raw,
                summaries={p: dict(samples=len(values), max_ms=1.0, **{m: 1.0 for m in METRICS})
                           for p, values in raw.items()}))
        runs.append(dict(receipt_version=1, side=side, source_sha256=source,
            source_sha256_before=source, tool_sha256='d' * 64, ticks=600,
            python='same-python', platform='same-platform', cpu_clock='thread_time', results=rows))
    return runs


@pytest.mark.parametrize('change,passed', [('none', True), ('cost', False), ('state', False)])
def test_matched_work_gate_requires_both_cost_and_state_agreement(receipts, change, passed):
    for run in receipts:
        if run['side'] != 'candidate':
            continue
        row = run['results'][0]
        if change == 'cost':
            row['raw_seconds']['callback_cpu'] = [.0012] * 100
            row['summaries']['callback_cpu'] = dict(samples=100, max_ms=1.2, **{m: 1.2 for m in METRICS})
        if change == 'state':
            row['states'] = ['e' * 64]
    result = compare(receipts, 10)
    assert (result['status'] == 'passed') is passed


def test_multiple_complete_abba_cycles_and_distinct_revision_sides(receipts):
    assert compare(receipts + deepcopy(receipts), 10)['status'] == 'passed'


@pytest.mark.parametrize('field,value', [
    ('receipt_version', None), ('ticks', 1200), ('ticks', True),
    ('source_sha256_before', 'e' * 64), ('source_sha256', 'invalid'),
    ('tool_sha256', 'e' * 64), ('python', 'other-python'), ('platform', 'other-host'),
    ('cpu_clock', 'process_time'), ('results', []), ('side', 'baseline'),
])
def test_incomparable_metadata_is_rejected(receipts, field, value):
    receipts[1][field] = value
    with pytest.raises(ValueError, match='Invalid runtime-work receipt'):
        compare(receipts, 10)


def test_changing_source_within_one_side_is_rejected(receipts):
    receipts[3]['source_sha256'] = receipts[3]['source_sha256_before'] = 'f' * 64
    with pytest.raises(ValueError, match='source changed within baseline'):
        compare(receipts, 10)


@pytest.mark.parametrize('case', ['empty_states', 'bad_state', 'theme', 'missing_raw', 'missing_summary',
                                 'sample_count', 'short_samples', 'extra_scenario', 'summary_mismatch'])
def test_incomplete_or_inconsistent_work_is_rejected(receipts, case):
    for run in receipts:
        row = run['results'][0]
        if case == 'empty_states':
            row['states'] = []
        elif case == 'bad_state':
            row['states'] = ['not-a-hash']
        elif case == 'theme':
            row['theme'] = 'other-scenario'
        elif case == 'missing_raw':
            row['raw_seconds'] = {}
        elif case == 'missing_summary':
            row['summaries'] = {}
        elif case == 'sample_count':
            row['summaries']['simulation_cpu']['samples'] = 599
        elif case == 'short_samples':
            row['raw_seconds']['simulation_cpu'].pop()
        elif case == 'extra_scenario':
            run['results'].append(deepcopy(row))
        elif case == 'summary_mismatch':
            row['summaries']['simulation_cpu']['p99_ms'] = 1.01
    with pytest.raises(ValueError, match='Invalid runtime-work receipt'):
        compare(receipts, 10)


@pytest.mark.parametrize('value', [float('nan'), float('inf'), -1.0, True, '1'])
@pytest.mark.parametrize('location', ['raw', 'later_metric', 'threshold'])
def test_invalid_numbers_cannot_pass_the_gate(receipts, location, value):
    threshold = 10
    if location == 'threshold':
        threshold = value
    else:
        for run in receipts:
            if run['side'] == 'candidate':
                row = run['results'][-1]
                if location == 'raw':
                    row['raw_seconds']['simulation_cpu'][-1] = value
                else:
                    row['summaries']['simulation_cpu']['p99_ms'] = value
    with pytest.raises(ValueError, match='Invalid runtime-work receipt'):
        compare(receipts, threshold)


@pytest.mark.parametrize('count', [0, 1, 3, 5])
def test_incomplete_abba_cycles_are_rejected(receipts, count):
    with pytest.raises(ValueError, match='complete ABBA'):
        compare((receipts * 2)[:count], 10)


def test_source_change_during_sampling_leaves_no_receipt(tmp_path, monkeypatch):
    from tools import source_identity
    identities = iter(['a' * 64, 'b' * 64])
    monkeypatch.setattr(source_identity, 'source_identity', lambda _: {'sha256': next(identities)})
    output = tmp_path/'receipt.json'
    with pytest.raises(ValueError, match='changed while sampling'):
        sample(output, 600)
    assert not output.exists()


def test_cross_generation_gate_only_projects_declared_board_additions():
    from tools.compare_runtime_work import state_checkpoints

    old_view = dict(slot=0, definition={'damage': 7}, next_rank=None, effective_definition=None,
                    next_effective_definition=None)
    legacy = dict(skills=[old_view], skill_catalog=[old_view], skill_slots=['slash', None, None, None],
                  player={'hp': 100})
    new_view = dict(old_view, socketed=True, definition={'damage': 7, 'extra_projectiles': 0})
    candidate = dict(legacy, skills=[new_view], skill_catalog=[new_view],
                     gem_board={'auto_cast': False, 'placements': [{'gem_id': 'slash'}]})
    kind, legacy_full, legacy_compat = state_checkpoints(legacy, 42)
    new_kind, new_full, new_compat = state_checkpoints(candidate, 42)
    assert (kind, new_kind) == ('legacy-slots', 'gem-board')
    assert legacy_full == legacy_compat == new_compat and legacy_full != new_full
    for changed_state, rng in ((dict(candidate, player={'hp': 99}), 42),
                               (dict(candidate, new_unrecognized_fact=True), 42), (candidate, 43)):
        assert state_checkpoints(changed_state, rng)[2] != new_compat
    for board in (dict(candidate['gem_board'], auto_cast=True),
                  dict(candidate['gem_board'], placements=[{'gem_id': 'swift_link'}])):
        with pytest.raises(ValueError, match='legacy comparison'):
            state_checkpoints(dict(candidate, gem_board=board), 42)


def test_expansion_projection_requires_unused_unowned_catalog_entries():
    from scriptfall.game.skills import EXPANSION_ACTIVES
    from tools.compare_runtime_work import state_checkpoints

    old = dict(slot=0, rank=1, remaining_cooldown=0, definition={'id': 'slash', 'damage': 7},
               next_rank=None, effective_definition=None, next_effective_definition=None)
    legacy = dict(class_id='warrior', skills=[old], skill_catalog=[old],
                  skill_slots=['slash', None, None, None])
    historical = dict(old, socketed=True, definition=dict(old['definition'],
                          extra_projectiles=0, close_range=0, inner_radius_ratio=0))
    new_id = EXPANSION_ACTIVES['warrior']
    unused = dict(historical, slot=None, rank=0, socketed=False,
                  definition=dict(historical['definition'], id=new_id))
    board = dict(auto_cast=False, placements=[{'gem_id': 'slash'}], stock=[['swift_link', 2]])
    current = dict(legacy, skills=[historical], skill_catalog=[historical, unused], gem_board=board)
    _, old_full, _ = state_checkpoints(legacy, 42)
    _, full, compatibility = state_checkpoints(current, 42)
    assert full != old_full and compatibility == old_full

    for change in ({'rank': 1}, {'slot': 1}, {'socketed': True}, {'remaining_cooldown': .5}):
        with pytest.raises(ValueError, match='unused expansion'):
            state_checkpoints(dict(current, skill_catalog=[historical, dict(unused, **change)]), 42)
    with pytest.raises(ValueError, match='owned expansion'):
        state_checkpoints(dict(current, gem_board=dict(board, stock=[(new_id, 1)])), 42)
    found = dict(current, gem_board=dict(board, stock=[(new_id, 1)]))
    _, found_full, found_combat = state_checkpoints(found, 42, observed_loot={new_id: 1})
    assert found_full != full and found_combat == old_full
    with pytest.raises(ValueError, match='owned expansion'):
        state_checkpoints(found, 42, observed_loot={new_id: 2})
    with pytest.raises(ValueError, match='crafted expansion loot'):
        crafted = dict(found['gem_board'], variant_stock=[(new_id, 'compact', 1)])
        state_checkpoints(dict(found, gem_board=crafted), 42, observed_loot={new_id: 1})
    with pytest.raises(ValueError, match='reshaped expansion mastery'):
        state_checkpoints(dict(current, gem_board=dict(board, mastery_shapes=[(new_id, 'compact')])), 42)
    with pytest.raises(ValueError, match='socketed expansion'):
        state_checkpoints(dict(current, skills=[historical, unused]), 42)
    with pytest.raises(ValueError, match='different class'):
        state_checkpoints(dict(current, class_id='ranger'), 42)
    for field in ('close_range', 'inner_radius_ratio'):
        altered = dict(historical, definition=dict(historical['definition'], **{field: .5}))
        with pytest.raises(ValueError, match='unchanged historical targeting'):
            state_checkpoints(dict(current, skill_catalog=[altered, unused]), 42)
    unknown = dict(unused, definition=dict(unused['definition'], id='unrecognized_added_skill'))
    assert state_checkpoints(dict(current, skill_catalog=[historical, unknown]), 42)[2] != old_full


def test_full_board_changes_still_fail_same_generation_and_within_side(receipts):
    for run in receipts:
        run.update(receipt_version=2, layout='gem-board' if run['side'] == 'candidate' else 'legacy-slots')
        for row in run['results']:
            row['rc2_states'] = list(row['states'])
            if run['side'] == 'candidate':
                row['states'] = ['f' * 64]

    result = compare(receipts, 10)
    assert result['status'] == 'passed'
    assert result['comparisons'][0]['state_comparison'] == 'rc2-compatible'

    changed = deepcopy(receipts)
    changed[2]['results'][0]['states'] = ['e' * 64]
    assert compare(changed, 10)['status'] == 'failed'

    for run in receipts:
        run['layout'] = 'gem-board'
    result = compare(receipts, 10)
    assert result['status'] == 'failed' and result['comparisons'][0]['state_comparison'] == 'full'


def test_expansion_tracking_requires_a_new_dungeon_kill_and_an_untouched_build():
    from dataclasses import replace
    from tools.compare_runtime_work import FixtureExpansionLoot
    from tools.density_scenarios import initialize
    from scriptfall.game.skills import EXPANSION_ACTIVES

    game = initialize('warrior_defensive', 15)
    tracking = FixtureExpansionLoot(game)
    key = EXPANSION_ACTIVES['warrior']
    board = game.skills.board
    game.skills.set_board(replace(board, stock=board.stock + ((key, 1),)))
    assert tracking.stock() == {}
    with pytest.raises(ValueError, match='dungeon kill'):
        FixtureExpansionLoot(game)
    with pytest.raises(ValueError, match='dungeon kill'):
        tracking.observe(game)

    game.world.kind = 'dungeon'
    game.emit('enemy_died', 0, 20)
    tracking.observe(game)
    assert tracking.stock() == {key: 1}
    game.skills.ranks[key] = 1
    with pytest.raises(ValueError, match='used an expansion skill'):
        tracking.observe(game)
    del game.skills.ranks[key]
    game.skills.set_board(board)
    with pytest.raises(ValueError, match='spent expansion loot'):
        tracking.observe(game)


def test_expansion_reports_are_validated_and_reproduced_separately(receipts):
    from scriptfall.game.skills import EXPANSION_ACTIVES
    from tools.compare_runtime_work import validate_expansion_loot

    key = EXPANSION_ACTIVES['warrior']
    for run in receipts:
        candidate = run['side'] == 'candidate'
        run.update(receipt_version=3, layout='gem-board' if candidate else 'legacy-slots')
        for row in run['results']:
            row['rc2_states'] = list(row['states'])
            row['expansion_loot'] = [{}, {key: 1} if candidate else {}]
            if candidate:
                row['states'] = ['f' * 64]
    result = compare(receipts, 10)
    comparison = result['comparisons'][0]
    assert result['status'] == 'passed' and comparison['state_comparison'] == 'RC2-compatible combat'
    assert comparison['expansion_loot'] == dict(baseline=[{}, {}], candidate=[{}, {key: 1}])
    assert comparison['expansion_loot_reproducible']
    receipts[2]['results'][0]['expansion_loot'][-1][key] = 2
    assert compare(receipts, 10)['status'] == 'failed'
    for invalid in ([{key: 1}, {key: 1}], [{}, {'other_skill': 1}], [{}, {key: True}], [{}]):
        with pytest.raises(ValueError, match='expansion loot'):
            validate_expansion_loot(invalid, 1, 'gem-board')
    with pytest.raises(ValueError, match='decreased'):
        validate_expansion_loot([{}, {key: 1}, {}], 2, 'gem-board')
    with pytest.raises(ValueError, match='unexpected expansion loot'):
        validate_expansion_loot([{}, {key: 1}], 1, 'legacy-slots')
