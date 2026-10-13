"""Encounter regressions from the current world/endgame review."""
import pytest

from scriptfall.game.dungeon.generation import MonsterPlacement
from scriptfall.game.dungeon.maps import Tile, TileMap
from scriptfall.game.monsters.spawning import spawn_monster
from scriptfall.game.simulation import Simulation


def elite_arena(affix):
    game = Simulation(start='town')
    terrain = TileMap(64, 12, 16, ((Tile.FLOOR,) * 64,) * 12)
    game.world.terrain = terrain
    game.world.kind = 'dungeon'
    game.world.objects.clear()
    game.world.discovered = {(x, y) for x in range(64) for y in range(12)}
    game.world.changed()
    enemy = spawn_monster(101, MonsterPlacement('skeleton', (7, 6), 0,
                                               elite_modifiers=(affix,)), terrain)
    enemy.cooldown = 100
    game.enemies = [enemy]
    game.player.x, game.player.y = 104, 104
    return game, enemy


def advance(game, ticks):
    for _ in range(ticks):
        game.tick()


def status(enemy, name):
    return next((effect for effect in enemy.effects if effect.id == name), None)


@pytest.mark.parametrize('affix,duration', [('warden', 2), ('pursuer', 3)])
def test_committed_elite_warning_finishes_on_time_after_return_to_idle(affix, duration):
    game, enemy = elite_arena(affix)
    advance(game, 180)
    assert status(enemy, affix + '_warning').remaining == 1
    brain = game.ai.brains[enemy.id]

    # The source is already at home and goes idle on the first escaped tick.
    # Its warning still has an absolute simulation-time deadline.
    game.player.x = 800
    rng = game.rng.getstate()
    advance(game, 59)
    assert brain.state == 'idle'
    assert status(enemy, affix + '_warning') is not None
    assert status(enemy, affix + '_active') is None
    advance(game, 1)
    assert status(enemy, affix + '_warning') is None
    assert status(enemy, affix + '_active').remaining == duration
    assert game.rng.getstate() == rng

    advance(game, duration * 60)
    assert status(enemy, affix + '_active') is None
    advance(game, 600)
    assert not enemy.effects

    # Re-entry cannot replay an old warning's delayed protection/speed burst.
    game.player.x = 104
    advance(game, 60)
    assert not enemy.effects


@pytest.mark.parametrize('affix', ['warden', 'pursuer'])
def test_reentering_mid_warning_preserves_its_original_deadline(affix):
    game, enemy = elite_arena(affix)
    advance(game, 180)
    game.player.x = 800
    advance(game, 30)
    game.player.x = 104
    assert status(enemy, affix + '_warning').remaining == pytest.approx(.5)
    advance(game, 29)
    assert status(enemy, affix + '_warning') is not None
    assert status(enemy, affix + '_active') is None
    advance(game, 1)
    assert status(enemy, affix + '_warning') is None
    assert status(enemy, affix + '_active') is not None


@pytest.mark.parametrize('affix', ['warden', 'pursuer'])
def test_unengaged_idle_elite_does_not_start_a_warning_or_advance_acquisition(affix):
    game, enemy = elite_arena(affix)
    game.player.x = 800
    advance(game, 600)
    assert not enemy.effects
    assert getattr(game.ai.brains[enemy.id], affix + '_timer') == 3
    game.player.x = 104
    advance(game, 179)
    assert not enemy.effects
    advance(game, 1)
    assert status(enemy, affix + '_warning').remaining == 1
