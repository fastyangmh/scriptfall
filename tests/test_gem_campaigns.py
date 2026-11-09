"""The earned-play policy uses legal board edits and preserves build evidence."""
from dataclasses import replace

import pytest

import scriptfall
from scriptfall.game.progression import Progression
from scriptfall.game.simulation import Simulation
from scriptfall.game.skills import EXPANSION_ACTIVES
from tools.gem_campaigns import GemPolicy
from tools import natural_progression


@pytest.mark.parametrize('class_id,skill_id', EXPANSION_ACTIVES.items())
def test_campaign_arrangement_learns_and_links_without_replacing_starters(class_id, skill_id):
    game = Simulation(class_id, seed=123, progression=Progression(level=10), start='town')
    scriptfall.bind(game)
    policy = GemPolicy(class_id, 'gems')
    starters = game.skills.board.placed_skills
    points = game.skills.skill_points
    stock = game.skills.board.stock
    for _ in range(100):
        arranging = policy._arrange()
        game.flush_management()
        if not arranging:
            break
    else:
        pytest.fail('The board planner did not terminate')
    board = game.skills.board
    assert set(starters) < set(board.placed_skills)
    assert game.skills.ranks[skill_id] == 1
    assert game.skills.skill_points == points - 1
    assert 'swift_link' in board.links(skill_id)
    assert board.stock == stock
    assert not game.events.count('gem_board_rejected')
    assert not game.events.count('build_rejected')
    assert game.progression.level == 10 and game.economy.wallet.gold == 0


def test_campaign_roundtrip_rejects_changed_gem_board(monkeypatch):
    original_open = natural_progression.Application.open
    calls = 0

    def open_character(*args, **kwargs):
        nonlocal calls
        app = original_open(*args, **kwargs)
        calls += 1
        if calls == 2:
            app.state = replace(app.state, gem_board=replace(app.state.gem_board,
                auto_cast=not app.state.gem_board.auto_cast))
        return app

    monkeypatch.setattr(natural_progression.Application, 'open', open_character)
    result = natural_progression.campaign(('mage', 'general', 123, False, 24))
    assert result['error'] is None
    assert result['roundtrip'] is False
    assert result['final']['gem_board']['auto_cast'] is True


def test_summoner_campaign_respects_hidden_minion_positions(monkeypatch):
    from types import SimpleNamespace
    from scriptfall.game.skills import SKILLS
    from tools import gem_campaigns

    policy = GemPolicy('summoner', 'gems')
    hidden = SimpleNamespace(position=None)
    skill = SKILLS['lantern_concord']
    monkeypatch.setattr(gem_campaigns.player, 'minions', lambda: (hidden,))
    monkeypatch.setattr(gem_campaigns.player, 'skill_ready', lambda _: True)
    monkeypatch.setattr(gem_campaigns.player, 'equipped_skills', lambda: (
        SimpleNamespace(id=skill.id, definition=skill, effective_definition=skill),))
    game = Simulation('summoner', seed=123)
    scriptfall.bind(game)
    assert policy._cast_expansion(SimpleNamespace(position=(game.player.x, game.player.y))) is False
    assert not game.commands.pending()


def test_campaign_rejects_unsuccessful_save_even_when_existing_data_roundtrips(monkeypatch):
    monkeypatch.setattr(natural_progression.Application, 'save', lambda *args, **kwargs: False)
    result = natural_progression.campaign(('mage', 'general', 123, False, 1))
    assert result['save_succeeded'] is False
    assert result['roundtrip'] is False


def test_retained_campaign_save_is_a_loadable_copy_with_origin(tmp_path):
    import json
    from hashlib import sha256

    retained = tmp_path / 'earned'
    result = natural_progression.campaign(('mage', 'gems', 123, False, 24, False, str(retained)))
    assert result['roundtrip'] is True
    origin = json.loads((retained / 'origin.json').read_text())
    assert origin == result['save_export']
    assert origin['sha256'] == sha256((retained / 'scriptfall.db').read_bytes()).hexdigest()
    copied = natural_progression.Application.open(retained / 'scriptfall.db', log=lambda _: None)
    try:
        assert copied.state.character_id == origin['character_id']
        assert copied.state.level == result['final']['level']
        assert copied.state.gem_board.to_dict() == result['final']['gem_board']
    finally:
        copied.close()
    assert (retained / 'player.py').read_bytes() == natural_progression.Path(origin['canonical_script']).read_bytes()


@pytest.mark.parametrize('goal', ['--journey', '--require-endgame'])
@pytest.mark.parametrize('casts', [0, 1])
def test_gem_campaign_completion_requires_an_actual_expansion_cast(tmp_path, monkeypatch, goal, casts):
    from tools import source_identity

    result = dict(class_id='mage', policy='gems',
        final=dict(level=40, journey_complete=True), checkpoints=[], town_checkpoints=[],
        runs=[], error=None, roundtrip=True, stop_reason=None, wall_seconds=0,
        journey_roundtrip=True, gem_coverage=dict(casts=casts))

    class Pool:
        def __init__(self, **kwargs): pass
        def __enter__(self): return self
        def __exit__(self, *args): pass
        def map(self, function, tasks): return [result]

    monkeypatch.setattr(natural_progression, 'ProcessPoolExecutor', Pool)
    monkeypatch.setattr(natural_progression, 'validate_receipt', lambda result: None)
    monkeypatch.setattr(source_identity, 'source_identity', lambda root: {'sha256': 'fixed test fixture'})
    monkeypatch.setattr('sys.argv', ['natural_progression', '--output', str(tmp_path / 'run'),
        '--classes', 'mage', '--arms', 'gems', goal])
    if casts:
        natural_progression.main()
    else:
        with pytest.raises(SystemExit, match='retained campaign failures'):
            natural_progression.main()
    assert (tmp_path / 'run/mage-gems.json').is_file()
