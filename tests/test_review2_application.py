"""Seed acceptance stays consistent across startup, saved characters and Trial previews."""
import sys

import pygame
import pytest

from scriptfall.application import Application
from scriptfall.game.dungeon.mutators import select, views
from scriptfall.game.progression import Progression
from scriptfall.game.seeds import MIN_SEED, MAX_SEED
from scriptfall.game.simulation import Simulation
from scriptfall.persistence import PersistenceError
from scriptfall.ui import app
from scriptfall.ui.launch_options import launch_parser


@pytest.mark.parametrize('seed', (False, True, MIN_SEED - 1, MAX_SEED + 1, 1.5, '7'))
@pytest.mark.parametrize('existing', (False, True))
def test_invalid_seed_override_rejects_before_opening_or_changing_save(tmp_path, monkeypatch,
                                                                    seed, existing):
    path = tmp_path / 'character.sqlite'
    if existing:
        character = Application.open(path, seed=7, log=lambda _: None)
        assert character.close()
    before = path.read_bytes() if existing else None

    def unexpected_database(*args, **kwargs):
        pytest.fail('Invalid launch options must reject before opening a database')

    monkeypatch.setattr('scriptfall.application.Database', unexpected_database)
    with pytest.raises(PersistenceError, match='seed'):
        Application.open(path, seed=seed, log=lambda _: None)
    assert (path.read_bytes() if path.exists() else None) == before


@pytest.mark.parametrize('seed', (MIN_SEED, -1, 0, MAX_SEED))
def test_supported_seed_override_survives_restart_and_reload(tmp_path, seed):
    path = tmp_path / 'character.sqlite'
    character = Application.open(path, seed=7, log=lambda _: None)
    identity = character.state.character_id
    assert character.state.seed == character.simulation.seed == 7
    assert character.close()

    override = Application.open(path, character_id=identity, seed=seed, log=lambda _: None)
    try:
        assert override.state.seed == override.simulation.seed == seed
        override.restart()
        assert override.state.seed == override.simulation.seed == seed
    finally:
        assert override.close()
    restored = Application.open(path, character_id=identity, log=lambda _: None)
    try:
        assert restored.state.seed == restored.simulation.seed == seed
    finally:
        assert restored.close()


@pytest.mark.parametrize('seed', (MIN_SEED, 0, MAX_SEED))
def test_cli_accepts_the_exact_supported_integer_boundaries(seed):
    assert launch_parser().parse_args([f'--seed={seed}']).seed == seed


@pytest.mark.parametrize('seed', (str(MIN_SEED - 1), str(MAX_SEED + 1), '1.5', 'True'))
def test_invalid_cli_seed_exits_before_sdl_save_import_or_recovery(tmp_path, monkeypatch, capsys, seed):
    monkeypatch.setattr(sys, 'argv', ['scriptfall', '--user-data', str(tmp_path),
                                    '--new', f'--seed={seed}'])
    monkeypatch.setattr(app, 'configure_logging', lambda paths: None)

    def forbidden(*args, **kwargs):
        pytest.fail('Invalid CLI seed must exit before opening game or recovery')

    monkeypatch.setattr(app.Application, 'open', forbidden)
    monkeypatch.setattr(app.UserPaths, 'import_save', forbidden)
    monkeypatch.setattr(app.pygame.display, 'init', forbidden)
    monkeypatch.setattr(app, 'recovery', forbidden)
    with pytest.raises(SystemExit) as failure:
        app.main()
    assert failure.value.code == 2
    assert '--seed' in capsys.readouterr().err
    assert not tuple(tmp_path.iterdir())


def trial_fixture():
    game = Simulation(seed=MAX_SEED, start='town', progression=Progression(20))
    # Initialized unlocked fixture: the next implicit run crosses the seed boundary.
    game.world.run = 1
    game.world.normal_completed.add(7)
    entrance = next(obj for obj in game.world.objects.values() if obj.kind == 'entrance')
    game.player.x, game.player.y = game.world.terrain.center(entrance.cell)
    return game


def test_main_hud_trial_preview_matches_the_actual_wrapped_entry(monkeypatch, tmp_path):
    from tests.support.controls import host, tap

    game = trial_fixture()
    previews = []
    original_draw = app.GameScreen.draw

    def draw(screen, state, *args, **kwargs):
        if kwargs.get('selected_challenge') and state.map_kind == 'town':
            previews.append(kwargs['trial_rules'])
        return original_draw(screen, state, *args, **kwargs)

    monkeypatch.setattr(app.GameScreen, 'draw', draw)
    host(monkeypatch, tmp_path, game, [[], tap(pygame.K_n), [], tap(pygame.K_e), []])
    assert previews and all(rules == views(select(MIN_SEED, 7, 1)) for rules in previews)
    assert game.world.kind == 'dungeon'
    assert game.world.layout.seed == MIN_SEED and game.world.layout.challenge == 1
    assert views(game.world.mutator_ids) == previews[-1]


def test_embedded_trial_preview_renders_the_same_wrapped_rules_without_advancing_time():
    game = trial_fixture()
    before, rng = game.snapshot(), game.rng.getstate()
    expected = views(select(MIN_SEED, 7, 1))
    assert expected != views(select(MAX_SEED + 1, 7, 1))
    pygame.font.init()
    rendered = []

    class RecordingFont:
        def __init__(self):
            self.font = pygame.font.Font(None, 12)

        def render(self, text, *args, **kwargs):
            rendered.append(text)
            return self.font.render(text, *args, **kwargs)

        def __getattr__(self, name):
            return getattr(self.font, name)

    try:
        app.draw(pygame.Surface((480, 270)), game, RecordingFont(), False, False,
                 selected_challenge=1, state=before)
        for rule in expected:
            assert f'{rule.name} [{rule.challenge}]' in rendered
        assert not any(text.startswith('Ironclad [') for text in rendered)
        assert game.snapshot() == before and game.rng.getstate() == rng
    finally:
        pygame.quit()
