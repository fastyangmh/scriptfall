"""Phase 5: paid mobility ranks change authoritative cooldowns, not geometry."""
from dataclasses import replace
import pytest
from scriptfall.game.commands import CastSkill, UpgradeSkill
from scriptfall.game.combat.actions import cast_skill
from scriptfall.game.combat.targeting import CastRejected
from scriptfall.game.dungeon.maps import Tile, TileMap
from scriptfall.game.models import Entity
from scriptfall.game.progression import Progression
from scriptfall.game.simulation import Simulation
from scriptfall.game.skills import SKILLS
from scriptfall.game.stats import CharacterStats, Stats, StatModifier
from scriptfall.scripting.api import PlayerAPI
from scriptfall.ui.builds import BuildPanel
from scriptfall.ui.input import skill_slot

CASES = [('ranger', 'dash', 4), ('mage', 'teleport', 5), ('rogue', 'shadowstep', 5)]


def arena(cls, skill, rank):
    game = Simulation(cls, seed=7, start='town', progression=Progression(20, 0))
    for _ in range(rank - 1):
        game.skills.execute(UpgradeSkill(skill), in_town=True)
    x, y = game.player.view().position
    game.enemies = [Entity(1, 'Target', x + 16, y, CharacterStats(Stats(max_health=10000, movement_speed=0)))]
    return game


def cast(game, command):
    return cast_skill(command, game.player, game._visible_enemies(), game.skills,
                      game.rng, game._prepare_skill_movement, game.powers)


@pytest.mark.parametrize('cls,skill,base', CASES)
def test_paid_rank_two_resolves_through_ui_api_and_cast(cls, skill, base):
    runs = []
    for rank in (1, 2, 2):
        game = arena(cls, skill, rank)
        api = PlayerAPI(game.snapshot, game.commands.submit)
        view = next(s for s in api.available_skills() if s.id == skill)
        expected = base * (1 if rank == 1 else .975)
        assert view.cooldown == pytest.approx(expected)
        assert f'cooldown {expected:g}s' in BuildPanel.facts(view.definition)[1]
        if rank == 1:
            assert view.next_rank.cooldown == pytest.approx(base * .975)
            assert f'cooldown {base * .975:g}s' in BuildPanel.facts(view.next_rank)[1]
        # Both public controls produce the same authoritative command.
        target = game.enemies[0].view()
        if skill == 'shadowstep':
            api.cast(skill, target)
        else:
            api.cast(skill, position=target.position)
        public = game.commands.drain()[0]
        manual = skill_slot(game.snapshot(), view.slot, None if skill == 'shadowstep' else target.position)
        assert public == manual
        # Exercise final CDR/attack-speed resolution too.
        game.player.stats.set_equipment_modifiers((StatModifier('cooldown_reduction', flat=.2),
                                                   StatModifier('attack_speed', percent=.25)))
        resolved = game.skills.mechanics.prepare(game.powers.prepare(view.definition, game.player), game.skills)
        before = game.player.stats.resource
        cast(game, public)
        assert before - game.player.stats.resource == pytest.approx(resolved.resource_cost)
        assert game.skills.cooldowns[skill] == pytest.approx(expected * .8 / 1.25)
        assert game.player.view().position != (target.position[0] - 16, target.position[1])
        after = game.player.view().position, game.player.stats.resource, dict(game.skills.cooldowns)
        with pytest.raises(CastRejected, match='cooldown'):
            cast(game, manual)
        assert after == (game.player.view().position, game.player.stats.resource, dict(game.skills.cooldowns))
        runs.append(after)
    assert runs[0][2][skill] > runs[1][2][skill]
    assert runs[1] == runs[2]  # exact deterministic replay


@pytest.mark.parametrize('cls,skill,base', CASES)
def test_mobility_rank_table_preserves_three_to_five(cls, skill, base):
    definitions = [SKILLS[skill].at_rank(r) for r in range(1, 6)]
    assert [d.cooldown for d in definitions] == pytest.approx([base*f for f in (1, .975, .95, .9, .85)])
    for a, b in zip(definitions, definitions[1:]):
        assert a.cooldown > b.cooldown
    assert replace(definitions[1], cooldown=base) == definitions[0]
    for rank in (3, 4, 5):
        legacy = replace(SKILLS[skill], rank_cooldown=(1, 1, .95, .9, .85)).at_rank(rank)
        assert replace(definitions[rank-1], rank_cooldown=legacy.rank_cooldown) == legacy


@pytest.mark.parametrize('cls,skill,base', CASES)
@pytest.mark.parametrize('rank', (2, 3, 5))
def test_ranked_mobility_invalid_geometry_and_resource_reject_atomically(cls, skill, base, rank):
    game = arena(cls, skill, rank)
    terrain = game.world.terrain
    rows = [list(row) for row in terrain.tiles]
    rows[8][12] = Tile.WALL
    game.world.terrain = TileMap(terrain.width, terrain.height, terrain.tile_size, tuple(tuple(r) for r in rows))
    game.enemies[0].x, game.enemies[0].y = terrain.center((12, 8))
    command = CastSkill(skill, target_id=1) if skill == 'shadowstep' else CastSkill(skill, position=terrain.center((12, 8)))
    before = game.player.view().position, game.player.stats.resource, dict(game.skills.cooldowns)
    with pytest.raises(CastRejected):
        cast(game, command)
    assert before == (game.player.view().position, game.player.stats.resource, dict(game.skills.cooldowns))
    game.player.stats.resource = 0
    with pytest.raises(CastRejected, match='resource'):
        cast(game, command)
    assert game.player.view().position == before[0] and not game.skills.cooldowns
